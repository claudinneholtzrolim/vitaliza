"""Gera o relatório executivo do grupo a partir das saídas agregadas das frentes.

Uso: python src/executivo.py (depois de python src/reproduzir_entrega_s10.py).
Saída: saidas/executivo/Executivo_Vitaliza.md.
Todo número vem de um arquivo de origem; nenhum é digitado no texto.
"""
from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAIDA = ROOT / "saidas" / "executivo"
JOHN = ROOT / "dados" / "saidas" / "s5_john"
LEO = ROOT / "dados" / "saidas" / "s5_leo"
EXPLORACAO = ROOT / "dados" / "saidas" / "s5_exploracao"
VALOR = ROOT / "dados" / "saidas" / "s5_valor_priorizacao"
PENDENCIAS = ROOT / "dados" / "processados" / "s5_pendencias" / "resumo.json"
CAMPANHA = ROOT / "saidas" / "s5" / "campanha_segmentos"
S10 = ROOT / "saidas" / "s10" / "anexos" / "resultados_agregados.json"

# Nomes decididos pelo grupo na issue 15 (tabela em decisoes.md). As chaves do código não mudam.
SEGMENTOS = {
    0: ("Distantes", "treinam pouco ou nada"),
    1: ("Engajados em vídeo", "treinam cerca de duas vezes por semana, principalmente por vídeo"),
    2: ("Engajados ao ar livre", "treinam cerca de duas vezes por semana, principalmente ao ar livre"),
    3: ("Recém-chegados", "assinantes recentes"),
}


def br(valor, casas=0):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def pct(valor, casas=1):
    return br(valor, casas) + "%"


def pp(valor, casas=1):
    sinal = "+" if valor > 0 else "−" if valor < 0 else ""
    return sinal + br(abs(valor), casas) + " p.p."


def reais(valor, casas=0):
    return "R$ " + br(valor, casas)


def ler_json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8"))


def pendente(issue, texto):
    return f"> **Pendente (#{issue}):** {texto}"


def carregar():
    d = {}
    filtros = pd.read_csv(JOHN / "filtros.csv", encoding="utf-8")
    linha = lambda fonte, etapa: int(filtros.query("fonte == @fonte and etapa == @etapa").linhas.iloc[0])
    d["pagantes"] = linha("base_integrada", "pagantes ativos no corte pelos eventos; conciliados ao retrato")
    d["treinos_duplicados"] = linha("atividades", "bruto") - linha("atividades", "linhas_sem_copias_no_corte")
    d["cobrancas_duplicadas"] = linha("pagamentos", "aprovados sem testes e no corte") - linha("pagamentos", "deduplicar user_id + instante + valor")
    d["contas_teste"] = linha("usuarios", "bruto") - linha("usuarios", "excluir contas de teste")

    base = pd.read_csv(JOHN / "base_corte_resumo.csv", encoding="utf-8")
    d["por_plano"] = base.groupby("plano").assinantes.sum().to_dict()

    mensal = pd.read_csv(JOHN / "churn_mensal.csv", encoding="utf-8").set_index("mes")
    d["churn_mensal"] = mensal
    ano = pd.read_csv(JOHN / "churn_por_ano.csv", encoding="utf-8").set_index("ano")
    d["churn_2025"] = ano.loc[2025, "media_mensal_simples_pct"]
    d["churn_2026"] = ano.loc[2026, "media_mensal_simples_pct"]
    uso = pd.read_csv(JOHN / "churn_uso_anterior.csv", encoding="utf-8").query("ano == 2026").set_index("faixa_uso_anterior")
    d["churn_sem_treino"] = uso.loc["0 treinos", "churn_pct"]
    d["churn_8_treinos"] = uso.loc["8+ treinos", "churn_pct"]

    d["pendencias"] = ler_json(PENDENCIAS)
    d["exploracao"] = ler_json(EXPLORACAO / "exploracao_resumo.json")
    d["cluster"] = ler_json(LEO / "resumo.json")
    d["perfil"] = pd.read_csv(LEO / "perfil_segmentos.csv", encoding="utf-8").set_index("segmento")
    d["s10"] = ler_json(S10)

    d["campanha"] = None
    if (CAMPANHA / "efeito_uso_vs_controle.csv").exists():
        d["campanha"] = {
            "uso": pd.read_csv(CAMPANHA / "efeito_uso_vs_controle.csv", encoding="utf-8").set_index(["variavel", "grupo"]),
            "segmentos": pd.read_csv(CAMPANHA / "segmentos_dif_vs_controle.csv", encoding="utf-8").set_index(["situacao", "grupo"]),
        }
    return d


def secao_base(d):
    m = d["churn_mensal"]
    p = d["pendencias"]
    cb, ac, inf = p["chargebacks"], p["antes_do_cadastro"], p["anual_influenciador"]
    pico = m.churn_pct.idxmax()
    pico_nome = {"2026-04": "abril de 2026"}.get(pico, pico)
    linhas = [
        "## 1. A base no corte",
        f"**A Vitaliza tinha {br(d['pagantes'])} assinantes pagantes em 30/09/2026, e a perda mensal piorou cerca de um ponto em 2026.** "
        f"São {br(d['por_plano']['anual'])} no plano anual e {br(d['por_plano']['mensal'])} no mensal; as contas de teste da própria empresa ficam fora. "
        f"O churn mensal médio passou de {pct(d['churn_2025'], 2)} em 2025 para {pct(d['churn_2026'], 2)} de janeiro a setembro de 2026. "
        f"O pico foi {pico_nome}: {br(m.loc[pico, 'perdas'])} saídas entre {br(m.loc[pico, 'expostos'])} pagantes ({pct(m.loc[pico, 'churn_pct'], 2)}). "
        f"Em setembro, saíram {br(m.loc['2026-09', 'perdas'])} de {br(m.loc['2026-09', 'expostos'])} ({pct(m.loc['2026-09', 'churn_pct'], 2)}).",
        f"Quem não treinou no mês anterior saiu mais: {pct(d['churn_sem_treino'])} contra {pct(d['churn_8_treinos'])} entre quem fez oito treinos ou mais (2026). "
        "É uma associação, não a causa da saída; mesmo assim, uso em queda é o sinal mais claro disponível para agir cedo.",
        "**Os números resistem às três dúvidas de qualidade em aberto.** "
        f"Há {br(cb['chargebacks_pagamentos'])} chargebacks e {br(cb['assinaturas_fim_chargeback'])} assinaturas encerradas por chargeback: "
        f"{br(cb['divergentes_ativos_pagantes'])} pessoas seguem pagando depois da contestação. Encerrá-las levaria a base a {br(cb['pagantes_alternativa_B_encerrar'])}, sem mudar o faturamento histórico. "
        f"As {br(ac['assinaturas_antes_cadastro'])} assinaturas que começam antes do cadastro são todas de contas de teste, que já não contam. "
        f"E os {br(inf['selecionados'])} anuais vindos de influenciador renovam a preço cheio, o que soma {reais(inf['diferenca_bruta_ano_reais'])} brutos por ano "
        f"({reais(inf['diferenca_liquida_ano_reais'], 2)} líquidos) à projeção.",
    ]
    return linhas


def secao_exploracao(d):
    e = d["exploracao"]
    return [
        "## 2. O que a exploração mostrou",
        f"**Antes de agrupar, foi preciso limpar o uso registrado.** {br(d['treinos_duplicados'])} treinos apareciam duas vezes (relógio e cópia no app) "
        f"e {br(d['cobrancas_duplicadas'])} cobranças aprovadas estavam duplicadas. "
        f"Entre os {br(e['pessoas'])} pagantes, {br(e['sem_treino_90d'])} não treinaram nos 90 dias anteriores ao corte e "
        f"{br(e['exposicao_menor_90'])} assinavam havia menos de 90 dias; por isso a frequência é medida em relação ao tempo de assinatura dentro da janela.",
        pendente(16, "distribuição das oito variáveis do agrupamento e o motivo de cada tratamento (log, corte nos extremos, ajuste pela exposição)."),
    ]


def secao_segmentos(d):
    perfil, c = d["perfil"], d["cluster"]
    linhas = [
        "## 3. Quatro segmentos",
        "**A carteira se divide em quatro padrões de uso: dois engajados, que se distinguem pelo meio de treino, um de quem quase não treina e um de quem acabou de chegar.**",
    ]
    tabela = [
        "| Segmento | Pagantes | Dias ativos em 90 (mediana) | Treinos por vídeo (mediana) | Tempo de assinatura (mediana) | Sem treino em 90 dias |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for chave, (nome, descricao) in SEGMENTOS.items():
        s = perfil.loc[chave]
        tabela.append(
            f"| **{nome}**: {descricao} | {br(s.assinantes)} ({pct(s.pct_base)}) | {br(s.dias_ativos_90d_mediana)} | {pct(100 * s.proporcao_video_mediana, 0)} "
            f"| {br(s.tempo_assinatura_dias_mediana)} dias | {pct(s.sem_treino_90d_pct)} |"
        )
    linhas.append("\n".join(tabela))
    linhas.append(
        f"Os grupos se repetem quase iguais quando os dados são reamostrados (concordância média de {br(c['ari_medio'], 2)} em 1), "
        f"mas as fronteiras entre eles são suaves (silhueta de {br(c['silhueta'], 2)}). "
        "Eles descrevem tendências da carteira, não tipos fechados de pessoa; vídeo indica o meio de treino, não que a pessoa treina em casa."
    )
    linhas.append(pendente(23, "retrato de cada segmento a partir das pessoas (onboarding, objetivos, atividade social)."))

    camp = d["campanha"]
    if camp is None:
        linhas.append(pendente(20, "efeito da campanha de 10/08/2026 sobre o uso e sobre os segmentos."))
    else:
        uso, seg = camp["uso"], camp["segmentos"]
        dias = uso.loc[("dias_ativos", "desafio")]
        s0 = seg.loc[("segmento 0", "desafio")]
        saida = seg.loc[("sem segmento", "cupom")]
        linhas.append(
            "**A campanha de agosto mexeu pouco nesse retrato.** "
            f"O grupo do desafio passou a treinar {br(dias.efeito_vs_controle, 2)} dia a mais a cada 30 dias que o controle "
            f"(IC 95%: {br(dias.ic95_inf, 2)} a {br(dias.ic95_sup, 2)}) e terminou com {pp(s0.dif_pp)} entre os {SEGMENTOS[0][0]} "
            f"({br(s0.ic95_inf, 1)} a {br(s0.ic95_sup, 1)}). O cupom teve {pp(saida.dif_pp)} de saídas até o corte "
            f"({br(saida.ic95_inf, 1)} a {br(saida.ic95_sup, 1)}). São efeitos pequenos perto das diferenças entre segmentos, então os segmentos continuam valendo."
        )
    return linhas


def secao_implicacoes(d):
    return [
        "## 4. O que cada segmento muda para a Vitaliza",
        pendente(24, "implicações para produto, conteúdo e comunicação em cada segmento, cada uma ligada a um número do retrato."),
    ]


def secao_churn_valor(d):
    s10 = d["s10"]
    camp = s10["campanha"]
    des, ctl = camp["desafio"], camp["controle"]
    teste = s10["teste"]
    return [
        "## 5. Churn e valor por segmento",
        pendente(27, "churn, renovação desligada e contribuição por segmento, com os totais batendo com os pagantes e com o churn de setembro."),
        "**Prever quem vai sair já funciona; saber o que faz a pessoa ficar ainda não.** "
        f"Um modelo simples identificou {br(teste['acertos'])} das {br(teste['saidas'])} saídas de agosto e setembro com {br(teste['alertas'])} alertas "
        f"(AUC de {br(teste['auc'], 2)}). Mas, na campanha de agosto, a taxa de saída em 30 dias do desafio ({pct(100 * des['mean'], 2)}) "
        f"não se distinguiu da do controle ({pct(100 * ctl['mean'], 2)}). Prever o risco não mostra que um contato evita a saída.",
    ]


def secao_acao(d):
    return [
        "## 6. O que fazer agora",
        "\n".join([
            "- **Acompanhar o uso como sinal de risco.** Quem treina menos sai mais, nos dois planos; o uso registrado é o sinal mais barato para agir cedo.",
            "- **Testar antes de escalar.** A campanha de agosto mudou pouco o uso e não teve efeito claro na saída. Uma nova ação de retenção precisa de grupo de controle e de uma medida de efeito, não só de risco.",
        ]),
        pendente(24, "ações concretas por segmento, com o dado que sustenta cada uma."),
    ]


def montar(d):
    partes = [
        "# Vitaliza: quem são os assinantes e o que muda",
        "Dados até 30/09/2026.",
    ]
    for secao in (secao_base, secao_exploracao, secao_segmentos, secao_implicacoes, secao_churn_valor, secao_acao):
        partes.extend(secao(d))
    return "\n\n".join(partes) + "\n"


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "Executivo_Vitaliza.md").write_text(montar(carregar()), encoding="utf-8")
    print(f"Executivo gravado em {SAIDA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
