"""Reconstrói o churn mensal da S5 e testa suas hipóteses de alta (issue #25)."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from preparar_diagnostico_s5 import (
    CUT, active_at, build_intervals, historical_panel, money_cents, rates, svg_plot, timestamps,
)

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


def serie_coorte_preco(painel: pd.DataFrame, ano: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    grupos = painel.loc[painel.mes.eq(f"{ano}-01"), ["user_id", "plano"]]
    grupos = grupos.rename(columns={"plano": "grupo"})
    coorte = painel.loc[painel.mes.between(f"{ano}-01", f"{ano}-04")].merge(
        grupos, on="user_id", validate="many_to_one"
    )
    if not coorte.plano.eq(coorte.grupo).all():
        raise ValueError("Houve troca de plano na coorte do reajuste; revisar a elegibilidade.")
    return coorte, rates(coorte, ["mes", "grupo"])


def cobrancas_reajuste(
    brutos: Path, contas_teste: set, coorte: pd.DataFrame
) -> tuple[pd.DataFrame, list[int]]:
    pagamentos = pd.read_csv(
        brutos / "pagamentos.csv",
        usecols=["pagamento_id", "user_id", "data_hora", "valor", "status"],
        dtype={"valor": "string"},
    )
    if pagamentos.pagamento_id.isna().any() or not pagamentos.pagamento_id.is_unique:
        raise ValueError("Identificadores de cobrança ausentes ou duplicados.")
    pagamentos["ts"] = timestamps(pagamentos.data_hora)
    pagamentos["centavos"] = money_cents(pagamentos.valor)
    if pagamentos[["user_id", "ts", "centavos", "status"]].isna().any().any():
        raise ValueError("Há cobranças sem conta, data, valor ou status.")
    elegiveis = pagamentos.loc[~pagamentos.user_id.isin(contas_teste) & pagamentos.ts.lt(CUT)]
    aprovadas = elegiveis.loc[elegiveis.status.eq("aprovado")]
    if aprovadas.centavos.le(0).any():
        raise ValueError("Há cobranças aprovadas com valor não positivo.")
    unicas = aprovadas.drop_duplicates(["user_id", "ts", "centavos"])
    unicas = unicas.assign(mes=unicas.ts.dt.strftime("%Y-%m"))
    vinculadas = unicas.merge(coorte[["user_id", "mes", "grupo"]],
                             on=["user_id", "mes"], validate="many_to_one")
    valores = vinculadas.groupby(["mes", "grupo", "centavos"]).size().rename("cobrancas").reset_index()
    return valores, [len(pagamentos), len(elegiveis), len(aprovadas), len(unicas), len(vinculadas)]


def numero(valor: float, casas: int = 2) -> str:
    return f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


def taxa_mes(serie: pd.DataFrame, ordem: list[str]) -> pd.DataFrame:
    return serie.pivot(index="mes", columns="grupo", values="churn_pct").reindex(columns=ordem)


def analisar_reajuste(
    painel: pd.DataFrame, brutos: Path, contas_teste: set, saida: Path
) -> None:
    coorte, serie = serie_coorte_preco(painel, "2026")
    _, placebo = serie_coorte_preco(painel, "2025")
    ordem = ["mensal", "anual"]
    taxas = taxa_mes(serie, ordem)
    gap = taxas.mensal - taxas.anual
    antes = taxas.iloc[:2].mean()
    marco = taxas.loc["2026-03"]
    mudanca = marco - antes
    diferenca = mudanca.mensal - mudanca.anual
    abril = gap.loc["2026-04"] - gap.iloc[:2].mean()

    taxas_placebo = taxa_mes(placebo, ordem)
    gap_placebo = taxas_placebo.mensal - taxas_placebo.anual
    marco_placebo = gap_placebo.loc["2025-03"] - gap_placebo.iloc[:2].mean()

    valores, filtros = cobrancas_reajuste(brutos, contas_teste, coorte)
    mensal = valores.loc[valores.grupo.eq("mensal")]
    pre = mensal.loc[mensal.mes.le("2026-02")].groupby("centavos").cobrancas.sum()
    pos = mensal.loc[mensal.mes.eq("2026-03")].set_index("centavos").cobrancas
    anual = valores.loc[valores.grupo.eq("anual")]
    if set(pre.index) != {3490} or set(pos.index) != {3490, 3990} or set(anual.centavos) != {23990, 29990}:
        raise ValueError("A distribuição de preços observada difere da descrita no relatório.")

    linhas = []
    for mes, rotulo in zip(taxas.index, ["Janeiro", "Fevereiro", "Março", "Abril"], strict=True):
        dados = serie.loc[serie.mes.eq(mes)].set_index("grupo")
        celulas = [
            f"{numero(dados.loc[g, 'churn_pct'])}% "
            f"({numero(dados.loc[g, 'perdas'], 0)} / {numero(dados.loc[g, 'expostos'], 0)})"
            for g in ordem
        ]
        linhas.append(f"| {rotulo} | {' | '.join(celulas)} | {numero(gap.loc[mes])} p.p. |")
    tabela = "\n".join(linhas)

    svg_plot(
        saida / "reajuste.svg", "Churn por plano antes e depois do reajuste",
        ["Jan", "Fev", "Mar · reajuste em 1º/3", "Abr"],
        {"Mensal": taxas.mensal.tolist(), "Anual": taxas.anual.tolist()},
        line=True, subtitle="Churn mensal (%) · coorte ativa em 1º de janeiro de 2026",
    )

    (saida / "reajuste.md").write_text(f"""# O reajuste de março e o churn

**Inconclusivo.** Em março, o churn do mensal subiu **{numero(diferenca)} p.p. a mais** que o do anual em relação à média de janeiro e fevereiro. O movimento é compatível com pressão do reajuste. Antes do reajuste, a diferença entre os planos já tinha recuado {numero(gap.iloc[0] - gap.iloc[1])} p.p. de janeiro para fevereiro. Os calendários de renovação também são distintos, o que impede atribuir ao preço uma parcela da alta de 2026.

| Mês de 2026 | Mensal (perdas / ativos) | Anual (perdas / ativos) | Diferença mensal − anual |
| --- | ---: | ---: | ---: |
{tabela}

![Churn mensal por plano de janeiro a abril, com o reajuste em março](reajuste.svg)

A diferença compara a alta de {numero(mudanca.mensal)} p.p. no mensal com a alta de {numero(mudanca.anual)} p.p. no anual. Repetindo a comparação na coorte de janeiro de 2025, a diferença de março foi {numero(marco_placebo)} p.p. Em abril de 2026, a diferença frente à mesma base prévia chegou a {numero(abril)} p.p. Abril também contém a mudança observada no app.

**Como a exposição foi definida.** O grupo vem do plano em 1º de janeiro de cada ano. A cada mês, o denominador inclui os membros da coorte que ainda estavam ativos na abertura. Assim, saídas anteriores à primeira cobrança nova entram no churn do mensal. A referência prévia é a média simples das taxas de janeiro e fevereiro. Março é a janela principal por anteceder a mudança observada no app.

**Conferência das cobranças.** Entre os membros do mensal ativos no início de cada mês, as {numero(pre.loc[3490], 0)} cobranças aprovadas de janeiro e fevereiro foram de R$ 34,90. Em março, {numero(pos.loc[3990], 0)} de {numero(pos.sum(), 0)} ({numero(pos.loc[3990] / pos.sum() * 100)}%) foram de R$ 39,90. O anual registrou R$ 299,90 e R$ 239,90 com cupom em toda a janela. Das {numero(filtros[0], 0)} linhas brutas de pagamentos, {numero(filtros[1], 0)} ficaram após o corte temporal e a exclusão de testes, {numero(filtros[2], 0)} tinham status aprovado, {numero(filtros[3], 0)} permaneceram após deduplicação e {numero(filtros[4], 0)} se vincularam à coorte de janeiro a abril no mês da cobrança. Os valores foram normalizados para centavos e os horários para Brasília.
""", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dados-brutos", type=Path, default=ROOT / "dados/brutos")
    parser.add_argument("--painel-referencia", type=Path,
                        default=ROOT / "dados/processados/s5_john/painel_churn_mensal.parquet")
    parser.add_argument("--saida", type=Path, default=ROOT / "saidas/s5/churn_2026")
    args = parser.parse_args()

    painel, _, contas_teste, filtros = reconstruir_painel(args.dados_brutos)
    conferir_painel(painel, args.painel_referencia)
    mensal = serie_mensal(painel)
    args.saida.mkdir(parents=True, exist_ok=True)
    mensal.to_csv(args.saida / "churn_mensal.csv", index=False, float_format="%.6f")
    filtros.to_csv(args.saida / "filtros_base.csv", index=False)
    analisar_reajuste(painel, args.dados_brutos, contas_teste, args.saida)
    print(mensal.groupby(mensal.mes.str[:4]).churn_pct.mean().to_string())


if __name__ == "__main__":
    main()
