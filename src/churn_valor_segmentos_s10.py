"""Mede o churn de setembro e o valor da carteira final por segmento.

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
from segmentacao_historica_s10 import FONTES, PERFIL, perfis_equivalentes, segmentar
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
    }


def resumir_churn(coorte, historicos):
    chave_unica(coorte, "coorte inicial")
    chave_unica(historicos, "segmentação histórica")
    if set(coorte.user_id) != set(historicos.user_id):
        raise ValueError("A segmentação histórica precisa cobrir toda a coorte inicial")
    if set(historicos.segmento) != set(NOMES) or not coorte.saiu_mes.isin([0, 1]).all():
        raise ValueError("Segmentos históricos ou desfechos inválidos")
    base = historicos.merge(coorte[["user_id", "saiu_mes"]], on="user_id", validate="one_to_one")
    taxa = base.groupby("segmento").saiu_mes.agg(pagantes_inicio="size", expiracoes="sum")
    taxa["churn_setembro_pct"] = 100 * taxa.expiracoes / taxa.pagantes_inicio
    taxa["segmento_nome"] = taxa.index.map(NOMES)
    return taxa.reset_index()


def correspondencia(historicos, segmentos):
    pares = historicos.merge(segmentos[["user_id", "segmento"]], on="user_id", how="left",
                            validate="one_to_one", suffixes=("_inicio", "_corte"))
    destino = pares.segmento_corte.map(NOMES).fillna("Fora da carteira final")
    return pd.crosstab(pares.segmento_inicio.map(NOMES), destino).reindex(
        index=list(NOMES.values()), columns=[*NOMES.values(), "Fora da carteira final"], fill_value=0
    ).rename_axis(index="Segmento em 01/09", columns=None)


def relatorio(carteira, churn, setembro):
    tabela = churn.merge(carteira, on=["segmento", "segmento_nome"], validate="one_to_one")
    exibicao = tabela[["segmento_nome", "pagantes_inicio", "expiracoes", "churn_setembro_pct",
        "pagantes", "renovacao_desligada", "renovacao_desligada_pct", "contribuicao_equivalente_mes"]].copy()
    for col in exibicao.columns[1:]:
        exibicao[col] = exibicao[col].map(lambda v: fmt(v, 0 if col in {
            "pagantes_inicio", "expiracoes", "pagantes", "renovacao_desligada"} else 2))
    texto = ["# Churn e valor por segmento\n",
        f"Em setembro, {fmt(setembro['expiracoes_setembro'], 0)} dos "
        f"{fmt(setembro['pagantes_inicio_setembro'], 0)} pagantes iniciais expiraram "
        f"({fmt(setembro['churn_setembro_pct'])}%). A renovação e a contribuição descrevem a "
        f"carteira de {fmt(tabela.pagantes.sum(), 0)} pagantes no fim do mês.\n",
        md_table(exibicao, ["Segmento", "Pagantes em 01/09", "Expirações", "Churn (%)",
            "Pagantes no corte", "Renovação desligada", "Renovação desligada (%)", "Contribuição/mês (R$)"]),
        "\nO churn usa apenas o segmento reconstruído com dados até 31/08 em Brasília. "
        "A contribuição desconta taxas e R$ 4,20 por pessoa da mensalidade equivalente.\n",
        "![Churn por segmento](churn_setembro.svg)\n"]
    d, v, a, r = list(tabela.sort_values("segmento").itertuples())
    total = setembro["churn_setembro_pct"]
    texto.extend([
        f"**Distantes.** O grupo de menor frequência de treino teve churn de {fmt(d.churn_setembro_pct)}%, "
        f"ante {fmt(total)}% na coorte. No corte, {fmt(d.renovacao_desligada_pct)}% do grupo estavam com "
        "a renovação desligada.\n",
        f"**Engajados em vídeo.** O perfil com predominância de treinos em vídeo teve churn "
        f"de {fmt(v.churn_setembro_pct)}% e somou {fmt(v.participacao_contribuicao_pct)}% da contribuição "
        "mensal da carteira final.\n",
        f"**Engajados ao ar livre.** O grupo teve churn de {fmt(a.churn_setembro_pct)}% e concentrou "
        f"{fmt(a.participacao_contribuicao_pct)}% da contribuição mensal no corte.\n",
        f"**Recém-chegados.** O grupo de menor tempo de assinatura teve churn de {fmt(r.churn_setembro_pct)}% "
        f"e contribuição média de R$ {fmt(r.contribuicao_media_mes)} por pessoa no corte. Os pagantes "
        "que chegaram durante setembro só podem compor a carteira final.\n",
        "As taxas são descritivas. A composição por plano e a oportunidade de renovação podem influenciar "
        "a comparação entre grupos.\n",
        "![Renovação desligada por segmento](renovacao_desligada.svg)\n",
        "![Participação na contribuição mensal por segmento](participacao_contribuicao.svg)\n",
    ])
    return "\n".join(texto)


def main():
    paths = {
        "segmentos": ROOT / "dados/processados/s5_leo/segmentos.csv",
        "valor": ROOT / "dados/processados/s5_valor_priorizacao/base_valor_corte.csv",
        "painel": ROOT / "dados/processados/s5_john/painel_churn_mensal.parquet",
        **{nome: ROOT / "dados/brutos" / nome for nome in FONTES},
    }
    ausentes = [str(p.relative_to(ROOT)) for p in paths.values() if not p.is_file()]
    if ausentes:
        raise SystemExit("Entradas locais ausentes: " + ", ".join(ausentes))
    hashes = {nome: hashlib.sha256(p.read_bytes()).hexdigest() for nome, p in paths.items()}
    segmentos, valor = (pd.read_csv(paths[nome]) for nome in ["segmentos", "valor"])
    tabela = resumir_carteira(segmentos, valor)
    painel = pd.read_parquet(paths["painel"], columns=["user_id", "mes", "saiu_mes", "tempo_assinatura_dias"])
    setembro = conciliar_setembro(painel, segmentos)
    coorte = painel.loc[painel.mes.eq("2026-09")]
    if tabela.pagantes.sum() != 14753 or tabela.pagantes.tolist() != [2783, 4315, 4793, 2862]:
        raise ValueError("Tamanhos dos segmentos não conciliam com o corte")
    if (setembro["pagantes_inicio_setembro"], setembro["expiracoes_setembro"]) != (14319, 714):
        raise ValueError("Churn não reproduz 714 expirações entre 14.319 pagantes")
    if not np.allclose(tabela.liquido_equivalente_mes.sum(), 405539.32, rtol=0, atol=.01):
        raise ValueError("Proxy líquida não concilia com a referência financeira")
    if perfis_equivalentes(segmentos.groupby("segmento")[PERFIL].median()) != {k: k for k in NOMES}:
        raise ValueError("A regra de correspondência não reproduz os nomes da carteira final")
    historicos, perfil, filtros, tratamentos = segmentar(
        coorte[["user_id", "tempo_assinatura_dias"]], ROOT / "dados/brutos")
    churn = resumir_churn(coorte, historicos)
    matriz = correspondencia(historicos, segmentos)
    if (matriz.to_numpy().sum() != setembro["pagantes_inicio_setembro"]
            or matriz["Fora da carteira final"].sum() != setembro["inicio_sem_segmento_no_corte"]):
        raise ValueError("A correspondência entre os retratos não fecha")
    if hashes != {nome: hashlib.sha256(p.read_bytes()).hexdigest() for nome, p in paths.items()}:
        raise ValueError("Uma entrada mudou durante a execução")
    out = ROOT / "dados/saidas/s5_churn_valor"
    out.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(out / "valor_renovacao_por_segmento.csv", index=False)
    pd.DataFrame([setembro]).to_csv(out / "conciliacao_churn_setembro.csv", index=False)
    churn.to_csv(out / "churn_setembro_por_segmento.csv", index=False)
    perfil.assign(segmento_nome=perfil.segmento.map(NOMES)).to_csv(out / "perfil_historico.csv", index=False)
    matriz.to_csv(out / "correspondencia_setembro.csv")
    (out / "Churn_valor_segmentos.md").write_text(relatorio(tabela, churn, setembro), encoding="utf-8")
    for dados, coluna, arquivo, titulo, periodo in [
        (churn, "churn_setembro_pct", "churn_setembro.svg", "Churn de setembro por segmento", "Coorte de 01/09"),
        (tabela, "renovacao_desligada_pct", "renovacao_desligada.svg", "Renovação desligada por segmento", "Carteira no corte"),
        (tabela, "participacao_contribuicao_pct", "participacao_contribuicao.svg", "Participação na contribuição mensal", "Carteira no corte"),
    ]:
        svg_plot(out / arquivo, titulo, dados.segmento_nome,
                 {periodo: dados[coluna].tolist()}, subtitle="Percentual (%)")
    (out / "validacao.json").write_text(json.dumps({"sha256_entradas": hashes,
        "pagantes_corte": int(tabela.pagantes.sum()), **setembro,
        "filtros_treinos_e_coorte": filtros, "tratamentos_historicos": tratamentos}, indent=2,
        ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Churn por segmento, valor e renovação conciliados em {out.relative_to(ROOT)}.")


if __name__ == "__main__":
    main()
