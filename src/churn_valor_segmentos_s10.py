"""Concilia valor por segmento e churn global, sem misturar as duas coortes.

Execute após preparação, valor e clusterização:
    python src/churn_valor_segmentos_s10.py
Saídas locais em dados/saidas/s5_churn_valor/. Não altera as entradas.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from preparar_diagnostico_s5 import svg_plot
from valor_priorizacao_s5 import fmt, md_table

ROOT = Path(__file__).resolve().parents[1]
NOMES = {0: "Distantes", 1: "Engajados em vídeo",
         2: "Engajados ao ar livre", 3: "Recém-chegados"}


def chave_unica(frame, fonte):
    if frame.user_id.isna().any() or not frame.user_id.is_unique:
        raise ValueError(f"Chave ausente ou duplicada em {fonte}")


def resumir_carteira(segmentos, valor):
    for nome, frame in [("segmentos", segmentos), ("valor", valor)]:
        chave_unica(frame, nome)
    if set(segmentos.user_id) != set(valor.user_id):
        raise ValueError("Cobertura financeira diferente da segmentação")
    if not segmentos.segmento.isin(NOMES).all():
        raise ValueError("Segmento ausente ou desconhecido")
    cols = ["bruto_equivalente_mes", "liquido_equivalente_mes",
            "custo_servir_mes", "contribuicao_equivalente_mes"]
    if not np.isfinite(valor[cols].to_numpy(dtype=float)).all():
        raise ValueError("Valor financeiro ausente ou não finito")
    off = "renovacao_desligada_retrato"
    if not valor[off].isin([0, 1]).all():
        raise ValueError("Estado da renovação ausente ou inválido")
    base = valor[["user_id", off, *cols]].merge(segmentos[["user_id", "segmento",
        "receita_liquida_mensal_equivalente_proxy", off]].rename(columns={
            "receita_liquida_mensal_equivalente_proxy": "liquido_segmento"}), on="user_id",
        validate="one_to_one", suffixes=("", "_segmento"))
    if not np.allclose(base.liquido_equivalente_mes,
                       base.liquido_segmento,
                       rtol=0, atol=1e-8):
        raise ValueError("Valor e segmentos usam proxies diferentes")
    if not base[off].eq(base[off + "_segmento"]).all():
        raise ValueError("Valor e segmentos usam estados de renovação diferentes")
    if not np.allclose(base.liquido_equivalente_mes - base.custo_servir_mes,
                       base.contribuicao_equivalente_mes, rtol=0, atol=1e-8):
        raise ValueError("A ponte entre líquido, custo e contribuição não fecha")
    grupos = base.groupby("segmento")
    tabela = grupos.agg(pagantes=("user_id", "size"),
                        renovacao_desligada=(off, "sum"))
    for col in cols:
        tabela[col] = grupos[col].sum()
    tabela["segmento_nome"] = tabela.index.map(NOMES)
    tabela["renovacao_desligada_pct"] = 100 * tabela.renovacao_desligada / tabela.pagantes
    tabela["contribuicao_media_mes"] = tabela.contribuicao_equivalente_mes / tabela.pagantes
    if tabela.contribuicao_equivalente_mes.sum() <= 0:
        raise ValueError("Contribuição total deve ser positiva para calcular participação")
    tabela["participacao_contribuicao_pct"] = (
        100 * tabela.contribuicao_equivalente_mes / tabela.contribuicao_equivalente_mes.sum())
    # Segmento observado no fim do mês não identifica o segmento antes da saída.
    tabela["churn_setembro_pct"] = float("nan")
    return tabela.reset_index()


def conciliar_setembro(painel, segmentos):
    inicio = painel.loc[painel.mes.eq("2026-09"), ["user_id", "saiu_mes"]].copy()
    chave_unica(inicio, "painel de setembro")
    chave_unica(segmentos, "segmentos")
    if inicio.empty or not inicio.saiu_mes.isin([0, 1]).all():
        raise ValueError("Coorte de setembro vazia ou desfecho inválido")
    atual = set(segmentos.user_id)
    perdas = int(inicio.saiu_mes.sum())
    sem_segmento = ~inicio.user_id.isin(atual)
    return {
        "pagantes_inicio_setembro": len(inicio), "expiracoes_setembro": perdas,
        "churn_setembro_pct": 100 * perdas / len(inicio),
        "presentes_inicio_e_corte": int((~sem_segmento).sum()),
        "inicio_sem_segmento_no_corte": int(sem_segmento.sum()),
        "expiracoes_sem_segmento_no_corte": int((inicio.saiu_mes & sem_segmento).sum()),
        "expiracoes_presentes_no_corte": int((inicio.saiu_mes & ~sem_segmento).sum()),
        "pagantes_corte_fora_coorte_inicial": int((~segmentos.user_id.isin(inicio.user_id)).sum()),
        "churn_por_segmento_disponivel": False,
    }


def relatorio(tabela, setembro):
    exibicao = tabela[["segmento_nome", "pagantes", "renovacao_desligada",
        "renovacao_desligada_pct", "contribuicao_media_mes", "contribuicao_equivalente_mes"]].copy()
    for col in exibicao.columns[3:]:
        exibicao[col] = exibicao[col].map(fmt)
    texto = ["# Valor e sinais de saída por segmento\n",
        "Carteira de 30/09/2026. A renovação desligada descreve o retrato de 01/10; "
        "não equivale a expiração nem a uma previsão de cancelamento.\n",
        md_table(exibicao, ["Segmento", "Pagantes", "Renovação desligada",
            "Renovação desligada (%)", "Contribuição média/mês (R$)", "Contribuição total/mês (R$)"]),
        "\nA contribuição desconta as taxas e o custo de servir da proxy líquida mensal. "
        "Não representa LTV, lucro contábil ou valor recuperável por campanha.\n"]
    for r in tabela.itertuples():
        texto.append(f"## {r.segmento_nome}\n\n"
            f"Os {fmt(r.pagantes, 0)} pagantes têm contribuição média de R$ {fmt(r.contribuicao_media_mes)} "
            f"por mês e total de R$ {fmt(r.contribuicao_equivalente_mes)}, "
            f"{fmt(r.participacao_contribuicao_pct)}% da carteira. "
            f"A renovação está desligada para {fmt(r.renovacao_desligada, 0)} "
            f"({fmt(r.renovacao_desligada_pct)}%). "
            "Esses indicadores complementam o retrato comportamental; a seleção de uma ação "
            "depende também de elegibilidade, efeito incremental, custo e capacidade.\n")
    texto.extend(["## Churn de setembro e limite da segmentação\n",
        f"Expiraram {setembro['expiracoes_setembro']} dos {setembro['pagantes_inicio_setembro']} "
        f"pagantes iniciais: {fmt(setembro['churn_setembro_pct'])}%. "
        "Esse denominador é diferente da carteira de 30/09.\n",
        f"Há {setembro['inicio_sem_segmento_no_corte']} pessoas da coorte inicial sem segmento no corte; "
        f"elas incluem {setembro['expiracoes_sem_segmento_no_corte']} das expirações. "
        f"Outras {setembro['expiracoes_presentes_no_corte']} expirações pertencem a pessoas presentes "
        "na carteira final. Um vínculo por pessoa não permite tratar esses dois retratos como "
        "a mesma população nem usar permanência no corte como desfecho de setembro.\n",
        "A taxa de churn por segmento fica sem preenchimento. Para estimá-la, é necessário "
        "segmentar toda a população inicial com informações anteriores a setembro, documentar "
        "a correspondência dos grupos e só depois observar as saídas. Aplicar os rótulos do fim "
        "do mês retroativamente seleciona sobreviventes e usa comportamento posterior ao início.\n"])
    return "\n".join(texto)


def main():
    paths = {
        "segmentos": ROOT / "dados/processados/s5_leo/segmentos.csv",
        "valor": ROOT / "dados/processados/s5_valor_priorizacao/base_valor_corte.csv",
        "painel": ROOT / "dados/processados/s5_john/painel_churn_mensal.parquet",
    }
    ausentes = [str(p.relative_to(ROOT)) for p in paths.values() if not p.is_file()]
    if ausentes:
        raise SystemExit("Entradas locais ausentes: " + ", ".join(ausentes))
    hashes = {nome: hashlib.sha256(p.read_bytes()).hexdigest() for nome, p in paths.items()}
    segmentos, valor = (pd.read_csv(paths[nome]) for nome in ["segmentos", "valor"])
    tabela = resumir_carteira(segmentos, valor)
    setembro = conciliar_setembro(pd.read_parquet(paths["painel"]), segmentos)
    if tabela.pagantes.sum() != 14753 or tabela.pagantes.tolist() != [2783, 4315, 4793, 2862]:
        raise ValueError("Tamanhos dos segmentos não conciliam com o corte")
    if (setembro["pagantes_inicio_setembro"], setembro["expiracoes_setembro"]) != (14319, 714):
        raise ValueError("Churn não reproduz 714 expirações entre 14.319 pagantes")
    if not np.allclose(tabela.liquido_equivalente_mes.sum(), 405539.32, rtol=0, atol=.01):
        raise ValueError("Proxy líquida não concilia com a referência financeira")
    out = ROOT / "dados/saidas/s5_churn_valor"
    out.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(out / "valor_renovacao_por_segmento.csv", index=False)
    pd.DataFrame([setembro]).to_csv(out / "conciliacao_churn_setembro.csv", index=False)
    (out / "Churn_valor_segmentos.md").write_text(relatorio(tabela, setembro), encoding="utf-8")
    for coluna, arquivo, titulo in [
        ("renovacao_desligada_pct", "renovacao_desligada.svg", "Renovação desligada por segmento"),
        ("participacao_contribuicao_pct", "participacao_contribuicao.svg", "Participação na contribuição mensal"),
    ]:
        svg_plot(out / arquivo, titulo, tabela.segmento_nome,
                 {"Carteira no corte": tabela[coluna].tolist()}, subtitle="Percentual (%)")
    if hashes != {nome: hashlib.sha256(p.read_bytes()).hexdigest() for nome, p in paths.items()}:
        raise ValueError("Uma entrada mudou durante a execução")
    (out / "validacao.json").write_text(json.dumps({"sha256_entradas": hashes,
        "pagantes_corte": int(tabela.pagantes.sum()), **setembro}, indent=2,
        ensure_ascii=False) + "\n", encoding="utf-8")
    print("Valor e renovação conciliados. Churn por segmento depende de segmentação anterior a setembro.")


if __name__ == "__main__":
    main()
