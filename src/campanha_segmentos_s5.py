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


def main(passos=("ponte",)):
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
    (SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2, default=float))


if __name__ == "__main__":
    main()
