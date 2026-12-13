"""A campanha de 10/08/2026 mudou o uso que alimenta o K-Means? (issue #20)

Compara os quatro grupos sorteados de `campanha_ago26.csv` pela alocação original
(todos os 14.120), antes e depois de 10/08, só até o corte de 30/09/2026.

Uso, na raiz do repositório, depois da preparação de John e da clusterização de Leo:
    .venv/bin/python src/preparar_diagnostico_s5.py
    .venv/bin/python src/clusterizacao_s5.py --k 4
    .venv/bin/python src/campanha_segmentos_s5.py

Entradas: dados/brutos/campanha_ago26.csv, atividades.parquet, uso_mensal.csv;
          dados/processados/s5_leo/segmentos.csv.
Saídas agregadas (sem dado individual) em saidas/s5/campanha_segmentos/;
uso por assinante em dados/processados/s5_campanha/ (fora do Git).
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preparar_diagnostico_s5 import CUT, clean_activities  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BRUTOS = ROOT / "dados/brutos"
SEGMENTOS = ROOT / "dados/processados/s5_leo/segmentos.csv"
SAIDA = ROOT / "saidas/s5/campanha_segmentos"
PROCESSADOS = ROOT / "dados/processados/s5_campanha"  # por assinante, fora do Git

INICIO_JANELA = pd.Timestamp("2026-07-03")  # início da janela de 90 dias do K-Means
CAMPANHA = pd.Timestamp("2026-08-10")
DIAS_ANTES = (CAMPANHA - INICIO_JANELA).days  # 03/07 a 09/08 = 38 dias
DIAS_DEPOIS = (CUT - CAMPANHA).days  # 10/08 a 30/09 = 52 dias
GRUPOS = ["controle", "desafio", "cupom", "conteudo"]
TRATADOS = GRUPOS[1:]
N_BOOT = 1000
SEMENTE = 42
TOTAL_SORTEADOS = 14120


def carregar_campanha() -> tuple[pd.DataFrame, list[dict]]:
    camp = pd.read_csv(BRUTOS / "campanha_ago26.csv", usecols=["user_id", "grupo"])
    ponte = [{"etapa": "sorteados em campanha_ago26.csv", "linhas": len(camp)}]
    if len(camp) != TOTAL_SORTEADOS or not camp.user_id.is_unique:
        raise ValueError("A campanha não tem 14.120 sorteados únicos.")
    if set(camp.grupo) != set(GRUPOS):
        raise ValueError("Grupo fora do dicionário.")
    seg = pd.read_csv(SEGMENTOS, usecols=["user_id", "segmento"])
    camp = camp.merge(seg, on="user_id", how="left", validate="one_to_one")
    camp["pagante_no_corte"] = camp.segmento.notna()
    ponte.append({"etapa": "com segmento (pagantes no corte)", "linhas": int(camp.pagante_no_corte.sum())})
    ponte.append({"etapa": "sem segmento (deixaram de pagar até o corte)", "linhas": int((~camp.pagante_no_corte).sum())})
    return camp, ponte


def bootstrap_did(dif: pd.DataFrame, coluna: str, rng: np.random.Generator) -> pd.DataFrame:
    """Diferença em diferença (grupo − controle) com IC 95% por bootstrap dentro de cada grupo."""
    valores = {g: dif.loc[dif.grupo.eq(g), coluna].dropna().to_numpy() for g in GRUPOS}
    linhas = []
    for g in TRATADOS:
        est = valores[g].mean() - valores["controle"].mean()
        boot = np.empty(N_BOOT)
        for i in range(N_BOOT):
            a = rng.choice(valores[g], len(valores[g]))
            c = rng.choice(valores["controle"], len(valores["controle"]))
            boot[i] = a.mean() - c.mean()
        lo, hi = np.percentile(boot, [2.5, 97.5])
        linhas.append({"variavel": coluna, "grupo": g, "efeito_vs_controle": est, "ic95_inf": lo, "ic95_sup": hi})
    return pd.DataFrame(linhas)


def uso_por_grupo(camp: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    ativ = pd.read_parquet(BRUTOS / "atividades.parquet", columns=[
        "atividade_id", "user_id", "inicio", "origem", "tipo", "duracao_min", "ritmo_min_km", "distancia_km"])
    limpas, filtros = clean_activities(ativ)
    limpas = limpas.loc[~limpas.duracao_invalida & limpas.user_id.isin(camp.user_id)]
    limpas = limpas.loc[limpas.ts.ge(INICIO_JANELA) & limpas.ts.lt(CUT)].copy()
    filtros["treinos_validos_sorteados_na_janela"] = len(limpas)
    limpas["periodo"] = np.where(limpas.ts.lt(CAMPANHA), "antes", "depois")
    limpas["dia"] = limpas.ts.dt.normalize()
    agg = limpas.groupby(["user_id", "periodo"]).agg(
        treinos=("atividade_id", "size"), minutos=("duracao_min", "sum"),
        dias_ativos=("dia", "nunique"), video=("video", "sum")).unstack("periodo", fill_value=0)
    base = camp[["user_id", "grupo"]].set_index("user_id")
    por_30 = {"antes": 30 / DIAS_ANTES, "depois": 30 / DIAS_DEPOIS}
    for var in ["treinos", "minutos", "dias_ativos"]:
        for per in ["antes", "depois"]:
            col = agg[(var, per)] if (var, per) in agg.columns else 0
            base[f"{var}_{per}"] = pd.Series(col).reindex(base.index).fillna(0) * por_30[per]
    for per in ["antes", "depois"]:
        t = agg[("treinos", per)].reindex(base.index)
        base[f"proporcao_video_{per}"] = agg[("video", per)].reindex(base.index).div(t.where(t > 0))

    uso = pd.read_csv(BRUTOS / "uso_mensal.csv", usecols=["user_id", "mes", "sessoes_app"])
    uso = uso.loc[uso.user_id.isin(base.index) & uso.mes.isin(["2026-07", "2026-09"])]
    sess = uso.pivot_table(index="user_id", columns="mes", values="sessoes_app", aggfunc="sum")
    base["sessoes_app_antes"] = sess.get("2026-07").reindex(base.index).fillna(0)
    base["sessoes_app_depois"] = sess.get("2026-09").reindex(base.index).fillna(0)

    variaveis = ["treinos", "minutos", "dias_ativos", "proporcao_video", "sessoes_app"]
    for v in variaveis:
        base[f"{v}_dif"] = base[f"{v}_depois"] - base[f"{v}_antes"]
    base = base.reset_index()

    medias = base.groupby("grupo")[[f"{v}_{p}" for v in variaveis for p in ("antes", "depois")]].mean()
    medias = medias.reindex(GRUPOS)
    medias.insert(0, "sorteados", base.groupby("grupo").size().reindex(GRUPOS))
    rng = np.random.default_rng(SEMENTE)
    efeitos = pd.concat([bootstrap_did(base, f"{v}_dif", rng) for v in variaveis], ignore_index=True)
    efeitos["variavel"] = efeitos.variavel.str.removesuffix("_dif")
    PROCESSADOS.mkdir(parents=True, exist_ok=True)
    base.to_csv(PROCESSADOS / "uso_por_assinante.csv", index=False, float_format="%.4f")
    return medias, efeitos, filtros


def segmentos_por_grupo(camp: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    camp = camp.copy()
    camp["situacao"] = camp.segmento.map(lambda s: f"segmento {int(s)}" if pd.notna(s) else "sem segmento")
    contagem = pd.crosstab(camp.grupo, camp.situacao).reindex(GRUPOS)
    contagem["total"] = contagem.sum(axis=1)
    so_seg = contagem.drop(columns=["sem segmento", "total"])
    chi_seg = chi2_contingency(so_seg.to_numpy())
    chi_tudo = chi2_contingency(contagem.drop(columns="total").to_numpy())
    linhas = []
    for col in contagem.columns.drop("total"):
        pc = contagem.loc["controle", col] / contagem.loc["controle", "total"]
        nc = contagem.loc["controle", "total"]
        for g in TRATADOS:
            n = contagem.loc[g, "total"]
            pg = contagem.loc[g, col] / n
            se = np.sqrt(pg * (1 - pg) / n + pc * (1 - pc) / nc)
            d = (pg - pc) * 100
            linhas.append({"situacao": col, "grupo": g, "pct_grupo": pg * 100, "pct_controle": pc * 100,
                           "dif_pp": d, "ic95_inf": d - 196 * se, "ic95_sup": d + 196 * se})
    testes = {"qui2_segmentos_entre_pagantes": {"estatistica": chi_seg.statistic, "gl": chi_seg.dof, "p": chi_seg.pvalue},
              "qui2_incluindo_sem_segmento": {"estatistica": chi_tudo.statistic, "gl": chi_tudo.dof, "p": chi_tudo.pvalue}}
    return contagem, pd.DataFrame(linhas), testes


def main(passos=("ponte", "uso", "segmentos")):
    SAIDA.mkdir(parents=True, exist_ok=True)
    camp, ponte = carregar_campanha()
    resumo = {"ponte": ponte}
    pd.DataFrame(ponte).to_csv(SAIDA / "ponte_linhas.csv", index=False)
    print(pd.DataFrame(ponte).to_string(index=False))
    print(camp.groupby("grupo").size().reindex(GRUPOS).to_string())
    if "uso" in passos:
        medias, efeitos, filtros = uso_por_grupo(camp)
        medias.to_csv(SAIDA / "uso_por_grupo.csv", float_format="%.4f")
        efeitos.to_csv(SAIDA / "efeito_uso_vs_controle.csv", index=False, float_format="%.4f")
        resumo["filtros_atividades"] = filtros
        print(medias.round(2).T.to_string()); print(efeitos.round(3).to_string(index=False))
    if "segmentos" in passos:
        contagem, difs, testes = segmentos_por_grupo(camp)
        contagem.to_csv(SAIDA / "segmentos_por_grupo.csv")
        difs.to_csv(SAIDA / "segmentos_dif_vs_controle.csv", index=False, float_format="%.4f")
        resumo["testes"] = testes
        print(contagem.to_string()); print(difs.round(2).to_string(index=False)); print(testes)
    (SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
