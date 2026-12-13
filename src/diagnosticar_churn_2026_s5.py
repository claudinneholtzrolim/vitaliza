"""Reconstrói e concilia o churn mensal da S5 (issue #25)."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from preparar_diagnostico_s5 import CUT, active_at, build_intervals, historical_panel, rates, timestamps

ROOT = Path(__file__).resolve().parents[1]
USO = ["user_id", "mes", "atividades", "minutos", "sessoes_app"]
CHAVE_MENSAL = ["mes", "user_id"]
CAMPOS_PAINEL = CHAVE_MENSAL + ["plano", "canal_cobranca", "inicio_ts", "fim_ts", "saiu_mes"]


def reconstruir_painel(brutos: Path) -> tuple[pd.DataFrame, pd.DataFrame, set, pd.DataFrame]:
    filtros = []

    def registrar(fonte, etapa, dados):
        filtros.append((fonte, etapa, len(dados)))

    usuarios = pd.read_csv(brutos / "usuarios.csv", usecols=["user_id", "email"])
    registrar("usuarios.csv", "bruto", usuarios)
    teste = usuarios.email.str.strip().str.lower().str.endswith("@vitaliza.com.br", na=False)
    contas_teste = set(usuarios.loc[teste, "user_id"])
    registrar("usuarios.csv", "sem contas de teste", usuarios.loc[~teste])

    assinaturas = pd.read_csv(
        brutos / "assinaturas.csv", usecols=["user_id", "inicio", "plano_atual", "canal_cobranca"]
    )
    registrar("assinaturas.csv", "bruto", assinaturas)
    assinaturas = assinaturas.loc[~assinaturas.user_id.isin(contas_teste)]
    registrar("assinaturas.csv", "sem contas de teste", assinaturas)

    eventos = pd.read_csv(
        brutos / "eventos_assinatura.csv",
        usecols=["user_id", "data_hora", "evento", "plano", "canal_cobranca"],
    )
    registrar("eventos_assinatura.csv", "bruto", eventos)
    eventos = eventos.loc[~eventos.user_id.isin(contas_teste)].copy()
    registrar("eventos_assinatura.csv", "sem contas de teste", eventos)
    eventos["ts"] = timestamps(eventos.data_hora)
    if eventos.ts.isna().any():
        raise ValueError("Há eventos de assinatura com data inválida.")
    eventos = eventos.loc[eventos.ts.lt(CUT)]
    registrar("eventos_assinatura.csv", "até 30/09/2026 em Brasília", eventos)

    uso = pd.read_csv(brutos / "uso_mensal.csv", usecols=USO)
    registrar("uso_mensal.csv", "bruto", uso)
    uso = uso.loc[~uso.user_id.isin(contas_teste)]
    registrar("uso_mensal.csv", "sem contas de teste", uso)
    uso = uso.loc[uso.mes.between("2025-01", "2026-09")]
    registrar("uso_mensal.csv", "dentro da cobertura", uso)

    intervalos = build_intervals(assinaturas, eventos)
    registrar("intervalos", "períodos pagos reconstruídos", intervalos)
    registrar("intervalos", "ativos ao fim de 30/09/2026", active_at(intervalos, CUT))
    painel = historical_panel(intervalos, uso)
    if painel.duplicated(CHAVE_MENSAL).any():
        raise ValueError("Há mais de uma assinatura ativa por conta e mês.")
    registrar("painel mensal", "pagantes ativos no início de cada mês", painel)
    return painel, intervalos, contas_teste, pd.DataFrame(filtros, columns=["fonte", "etapa", "linhas"])


def conferir_painel(painel: pd.DataFrame, caminho: Path) -> None:
    referencia = pd.read_parquet(caminho, columns=CAMPOS_PAINEL)
    pd.testing.assert_frame_equal(
        painel[CAMPOS_PAINEL].sort_values(CHAVE_MENSAL).reset_index(drop=True),
        referencia.sort_values(CHAVE_MENSAL).reset_index(drop=True),
        check_dtype=False,
    )


def serie_mensal(painel: pd.DataFrame) -> pd.DataFrame:
    mensal = rates(painel, ["mes"])
    indices = mensal.set_index("mes")
    if indices.loc[["2025-01", "2026-04", "2026-09"], "expostos"].tolist() != [8540, 14237, 14319]:
        raise ValueError("As bases de janeiro/2025, abril/2026 ou setembro/2026 divergem do enunciado.")
    if indices.loc["2026-04", "perdas"] != 1154:
        raise ValueError("As perdas de abril/2026 divergem do enunciado.")
    medias = mensal.groupby(mensal.mes.str[:4]).churn_pct.mean()
    if medias.round(1).to_dict() != {"2025": 5.6, "2026": 6.6}:
        raise ValueError("As médias mensais divergem do enunciado.")
    return mensal


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dados-brutos", type=Path, default=ROOT / "dados/brutos")
    parser.add_argument("--painel-referencia", type=Path,
                        default=ROOT / "dados/processados/s5_john/painel_churn_mensal.parquet")
    parser.add_argument("--saida", type=Path, default=ROOT / "saidas/s5/churn_2026")
    args = parser.parse_args()

    painel, _, _, filtros = reconstruir_painel(args.dados_brutos)
    conferir_painel(painel, args.painel_referencia)
    mensal = serie_mensal(painel)
    args.saida.mkdir(parents=True, exist_ok=True)
    mensal.to_csv(args.saida / "churn_mensal.csv", index=False, float_format="%.6f")
    filtros.to_csv(args.saida / "filtros_base.csv", index=False)
    print(mensal.groupby(mensal.mes.str[:4]).churn_pct.mean().to_string())


if __name__ == "__main__":
    main()
