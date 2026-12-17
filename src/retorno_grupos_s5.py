"""Retorno em um mês de operação por grupo de risco, com fórmulas abertas (passo 5 da issue 50).

Uso: python src/retorno_grupos_s5.py (depois de python src/reproduzir_entrega_s5.py).
Saída agregada em saidas/s5/retorno_grupos/; nenhuma linha por pessoa sai deste script.

Os grupos de risco seguem as regras da proposta da issue 50, na ordem em que estão lá,
com o modelo logístico atual somado à renovação desligada. Quando o arquivo de grupos do
passo 4 existir, `grupos_de_risco` passa a lê-lo; as contas do retorno não mudam.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from preparar_diagnostico_s5 import build_intervals, timestamps

ROOT = Path(__file__).resolve().parents[1]
BRUTOS = ROOT / "dados" / "brutos"
VALOR = ROOT / "dados" / "processados" / "s5_integracao_personas" / "base_valor_personas_corte.csv"
SAIDA = ROOT / "saidas" / "s5" / "retorno_grupos"
CORTE = pd.Timestamp("2026-10-01")  # pagantes ativos no fim de 30/09/2026
PAGANTES = 14_753

GRUPOS = [
    "Renovação desligada, vence em breve",
    "Renovação desligada, vence depois",
    "Não acordar",
    "Renovação ligada, em risco",
    "Demais",
]

# Premissas da issue 50 e do enunciado (seção 03). Valores em reais.
PREMISSAS = {
    "preparacao_por_acao": 400.00,
    "email_por_tratado": 0.01,
    "ia_por_tratado": 0.02,
    "whatsapp_por_tratado": 0.40,
    "atendimento_por_tratado": 18.00,
    "mes_gratis": 25.00,
    "religacao_sem_contato": 7 / 189,  # controle da campanha de agosto, anuais que vencem em breve
    "custo_por_resgate_cupom": 35.91,
    "meses_valor_quem_fica": 3,
    "meses_valor_quem_religa_anual": 12,
    "teto_crm_mes": 40_000.00,
    "teto_whatsapp_mes": 1_500,
    "teto_atendimento_mes": 300,
    "controle_desafio": 0.10,
    "amostra_cupom": 300,
    "tratados_atendimento": 150,
    "tratados_whatsapp": 0.90,
}

# Ganho sobre o controle na campanha de agosto, por grupo de risco (tabela da issue 50), em pontos.
# WhatsApp usa o ganho de religação do desafio em "vence depois" sem arredondar (0,875; a tabela mostra 0,9).
# O canal não foi testado; atendimento não tem efeito medido, por isso zero nos três cenários.
EFEITOS = {
    "desafio": {"zero": 0.0, "30 dias": 2.3, "52 dias": 4.8},
    "cupom": {"zero": 0.0, "30 dias": 3.8, "52 dias": 7.9},
    "whatsapp": {"zero": 0.0, "30 dias": 0.875, "52 dias": 0.875},
    "atendimento": {"zero": 0.0, "30 dias": 0.0, "52 dias": 0.0},
}

EVENTOS_RENOVACAO = ["assinatura_iniciada", "renovacao_automatica_desligada", "renovacao_automatica_religada", "cancelamento_web"]
FEATURES = ["mensal", "loja", "idade_log", "uso_log", "anual_perto",
            "desligada_mensal", "desligada_anual_perto", "desligada_anual_longe"]


def ler(nome, **kw):
    return pd.read_csv(BRUTOS / f"{nome}.csv", low_memory=False, encoding="utf-8", **kw)


def carregar_base():
    usuarios = ler("usuarios", usecols=["user_id", "email", "data_nascimento", "sexo", "uf"])
    teste = usuarios.email.str.strip().str.lower().str.endswith("@vitaliza.com.br", na=False)
    internos = usuarios.loc[teste, "user_id"]
    eventos = ler("eventos_assinatura")
    eventos["ts"] = timestamps(eventos.data_hora)
    eventos = eventos.loc[~eventos.user_id.isin(internos) & (eventos.ts < CORTE)]
    assinaturas = ler("assinaturas")
    periodos = build_intervals(assinaturas.loc[~assinaturas.user_id.isin(internos)], eventos)
    uso = ler("uso_mensal", usecols=["user_id", "mes", "atividades"])
    return usuarios.loc[~teste].drop(columns="email"), eventos, periodos, uso


def retrato(dia, eventos, periodos, uso):
    """Pagantes ativos em `dia`, com as variáveis do modelo e a renovação pelos eventos."""
    t = pd.Timestamp(dia)
    f = periodos.loc[(periodos.inicio_ts < t) & (periodos.fim_ts.isna() | (periodos.fim_ts >= t))].copy()
    mes = (t - pd.Timedelta(days=1)).strftime("%Y-%m")
    f = f.merge(uso.loc[uso.mes == mes, ["user_id", "atividades"]], how="left", validate="one_to_one")
    f["atividades"] = f.atividades.fillna(0)
    dias = (t - f.inicio_ts).dt.days
    f["anual_perto"] = (f.plano == "anual") & (dias % 365 >= 305)  # até 60 dias do aniversário
    f["idade_log"] = np.log1p(dias)
    f["uso_log"] = np.log1p(f.atividades)
    f["mensal"] = f.plano == "mensal"
    f["loja"] = f.canal_cobranca.isin(["app_store", "google_play"])
    f["saiu"] = f.fim_ts.lt(t + pd.Timedelta(days=60))
    # Último evento de renovação do período atual; o retrato de assinaturas.csv revelaria o futuro.
    ren = eventos.loc[eventos.evento.isin(EVENTOS_RENOVACAO) & (eventos.ts < t), ["user_id", "ts", "evento"]]
    ren = ren.merge(f[["user_id", "inicio_ts"]], on="user_id")
    ren = ren.loc[ren.ts >= ren.inicio_ts].sort_values(["user_id", "ts"], kind="stable").drop_duplicates("user_id", keep="last")
    desligou = ren.user_id[ren.evento.isin(["renovacao_automatica_desligada", "cancelamento_web"])]
    f["desligada"] = f.user_id.isin(desligou)
    f["desligada_mensal"] = f.desligada & f.mensal
    f["desligada_anual_perto"] = f.desligada & f.anual_perto
    f["desligada_anual_longe"] = f.desligada & (f.plano == "anual") & ~f.anual_perto
    return f


def matriz(f):
    return np.column_stack([np.ones(len(f)), f[FEATURES].to_numpy(float)])


def ajustar_modelo(eventos, periodos, uso):
    treino = pd.concat([retrato(t, eventos, periodos, uso) for t in pd.date_range("2025-03-01", "2026-03-01", freq="2MS")])
    x, y = matriz(treino), treino.saiu.to_numpy(float)
    w = np.zeros(x.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-x @ w))
        passo = np.linalg.solve(x.T @ ((p * (1 - p))[:, None] * x) + np.eye(len(w)), x.T @ (y - p) - w)
        w += passo
        if np.max(abs(passo)) < 1e-8:
            break
    pontuar = lambda f: 1 / (1 + np.exp(-matriz(f) @ w))
    limiar = float(np.quantile(pontuar(retrato("2026-05-01", eventos, periodos, uso)), 0.80))
    return pontuar, limiar


def grupos_de_risco(eventos, periodos, uso):
    pontuar, limiar = ajustar_modelo(eventos, periodos, uso)
    f = retrato(CORTE, eventos, periodos, uso)
    f["alerta"] = pontuar(f) >= limiar
    vence_breve = f.desligada & (f.mensal | f.anual_perto)
    vence_depois = f.desligada & ~vence_breve
    nao_acordar = ~f.desligada & (f.plano == "anual") & (f.atividades == 0) & ~f.anual_perto
    em_risco = ~f.desligada & ~nao_acordar & f.alerta
    f["grupo"] = np.select([vence_breve, vence_depois, nao_acordar, em_risco], GRUPOS[:4], GRUPOS[4])
    assert len(f) == PAGANTES and f.user_id.is_unique
    return f, limiar, pontuar


REGIOES = {
    "Norte": ["AC", "AM", "AP", "PA", "RO", "RR", "TO"],
    "Nordeste": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Centro-Oeste": ["DF", "GO", "MS", "MT"],
    "Sudeste": ["ES", "MG", "RJ", "SP"],
    "Sul": ["PR", "RS", "SC"],
}
FAIXAS = [0, 30, 40, 50, 60, 200]
ROTULOS_FAIXAS = ["até 29", "30 a 39", "40 a 49", "50 a 59", "60 ou mais"]


def perfil(f, usuarios, dia):
    f = f.merge(usuarios, on="user_id", how="left", validate="one_to_one")
    idade = (pd.Timestamp(dia) - pd.to_datetime(f.data_nascimento, errors="coerce")).dt.days / 365.25
    f["faixa_idade"] = pd.cut(idade, FAIXAS, right=False, labels=ROTULOS_FAIXAS).astype(object).fillna("sem data")
    f["regiao"] = f.uf.str.strip().str.upper().map({uf: r for r, ufs in REGIOES.items() for uf in ufs}).fillna("sem UF")
    sexo = f.sexo.str.strip().str.lower().str[0].map({"f": "feminino", "m": "masculino"})
    f["sexo"] = sexo.fillna("sem resposta")  # F, Fem e feminino são a mesma resposta
    return f


def alerta_por_perfil(f_corte, teste, usuarios):
    """Taxa de alerta no corte e, no teste de 01/08, saída real, precisão e saídas capturadas por perfil."""
    corte = perfil(f_corte, usuarios, CORTE)
    teste = perfil(teste, usuarios, "2026-08-01")
    linhas = []
    ordens = {"sexo": ["feminino", "masculino", "sem resposta"], "faixa_idade": ROTULOS_FAIXAS + ["sem data"],
              "regiao": list(REGIOES) + ["sem UF"]}
    for dimensao, ordem in ordens.items():
        for valor in ordem:
            g = corte.loc[corte[dimensao] == valor]
            if g.empty:
                continue
            t = teste.loc[teste[dimensao] == valor]
            linhas.append(dict(
                dimensao=dimensao, valor=valor, pagantes_corte=len(g), alerta_corte_pct=100 * g.alerta.mean(),
                ativos_teste=len(t), alerta_teste_pct=100 * t.alerta.mean(), saida_60d_teste_pct=100 * t.saiu.mean(),
                precisao_teste_pct=100 * (t.alerta & t.saiu).sum() / max(t.alerta.sum(), 1),
                saidas_capturadas_teste_pct=100 * (t.alerta & t.saiu).sum() / max(t.saiu.sum(), 1),
            ))
    tabela = pd.DataFrame(linhas)
    for dimensao, g in tabela.groupby("dimensao"):
        assert g.pagantes_corte.sum() == PAGANTES, dimensao
    return tabela


def acoes(contagem, f, valor):
    """Uma linha por ação, com o público, o custo e o valor de cada pessoa que fica, em fórmula aberta."""
    p = PREMISSAS
    risco = contagem[GRUPOS[3]]
    breve = f.loc[f.grupo == GRUPOS[0]]
    depois = contagem[GRUPOS[1]]
    em_risco_valor = valor.loc[f.grupo == GRUPOS[3]].mean()
    anual_breve_valor = valor.loc[(f.grupo == GRUPOS[0]) & (f.plano == "anual")].mean()
    anual_depois_valor = valor.loc[f.grupo == GRUPOS[1]].mean()
    desafio = risco - round(risco * p["controle_desafio"]) - p["amostra_cupom"]
    whatsapp = round(depois * p["tratados_whatsapp"])
    linhas = [
        dict(acao="desafio", grupo=GRUPOS[3], canal="e-mail e push", tratados=desafio,
             custo_fixo=p["preparacao_por_acao"] + desafio * (p["email_por_tratado"] + p["ia_por_tratado"]),
             formula_custo="preparação + tratados × (e-mail + IA)",
             valor_por_quem_fica=p["meses_valor_quem_fica"] * em_risco_valor,
             formula_valor="3 × contribuição mensal média do grupo", custo_por_quem_fica=0.0),
        dict(acao="whatsapp", grupo=GRUPOS[1], canal="WhatsApp", tratados=whatsapp,
             custo_fixo=p["preparacao_por_acao"] + whatsapp * (p["whatsapp_por_tratado"] + p["ia_por_tratado"]),
             formula_custo="preparação + tratados × (WhatsApp + IA)",
             valor_por_quem_fica=p["meses_valor_quem_religa_anual"] * anual_depois_valor,
             formula_valor="12 × contribuição mensal média do grupo (religação do anual)", custo_por_quem_fica=0.0),
        dict(acao="atendimento", grupo=GRUPOS[0] + " (anual)", canal="atendimento humano", tratados=p["tratados_atendimento"],
             custo_fixo=p["preparacao_por_acao"] + p["tratados_atendimento"] * (
                 p["atendimento_por_tratado"] + p["ia_por_tratado"] + p["religacao_sem_contato"] * p["mes_gratis"]),
             formula_custo="preparação + tratados × (atendimento + IA + religação sem contato × mês grátis)",
             valor_por_quem_fica=p["meses_valor_quem_religa_anual"] * anual_breve_valor,
             formula_valor="12 × contribuição mensal média dos anuais do grupo", custo_por_quem_fica=p["mes_gratis"]),
    ]
    tabela = pd.DataFrame(linhas)
    tabela["empata_com_pp"] = 100 * tabela.custo_fixo / (tabela.tratados * (tabela.valor_por_quem_fica - tabela.custo_por_quem_fica))
    for cenario in ["zero", "30 dias", "52 dias"]:
        ganho = tabela.acao.map(lambda a: EFEITOS[a][cenario]) / 100
        tabela[f"resultado_{cenario}"] = tabela.tratados * ganho * (tabela.valor_por_quem_fica - tabela.custo_por_quem_fica) - tabela.custo_fixo
    cupom = []
    for resgate in [0.10, 1.00]:
        custo = p["amostra_cupom"] * (p["email_por_tratado"] + p["ia_por_tratado"] + resgate * p["custo_por_resgate_cupom"])
        linha = dict(acao=f"cupom, resgate de {resgate:.0%}", grupo=GRUPOS[3], canal="e-mail e push", tratados=p["amostra_cupom"],
                     custo_fixo=custo, formula_custo="tratados × (e-mail + IA + resgate × custo por resgate); preparação no desafio",
                     valor_por_quem_fica=p["meses_valor_quem_fica"] * em_risco_valor,
                     formula_valor="3 × contribuição mensal média do grupo", custo_por_quem_fica=0.0, empata_com_pp=np.nan)
        for cenario in ["zero", "30 dias", "52 dias"]:
            linha[f"resultado_{cenario}"] = p["amostra_cupom"] * EFEITOS["cupom"][cenario] / 100 * linha["valor_por_quem_fica"] - custo
        cupom.append(linha)
    return pd.concat([tabela, pd.DataFrame(cupom)], ignore_index=True)


def teto(tabela):
    p = PREMISSAS
    # Decisão de 16/12 (decisoes.md, #50): o teto conta o mês grátis de todos os atendidos, não só o esperado.
    # O custo do atendimento já conta o mês grátis esperado de quem religaria sem contato; aqui vai o restante.
    mes_gratis = p["tratados_atendimento"] * p["mes_gratis"] * (1 - p["religacao_sem_contato"])
    sem_cupom = tabela.loc[~tabela.acao.str.startswith("cupom"), "custo_fixo"].sum() + mes_gratis
    cupom_max = tabela.loc[tabela.acao == "cupom, resgate de 100%", "custo_fixo"].iloc[0]
    trat = tabela.set_index("acao").tratados
    return pd.DataFrame([
        dict(item="custo do mês sem o cupom, com o mês grátis de todos os atendidos", valor=sem_cupom, limite=p["teto_crm_mes"], uso_pct=100 * sem_cupom / p["teto_crm_mes"]),
        dict(item="custo do mês com o cupom no pior caso", valor=sem_cupom + cupom_max, limite=p["teto_crm_mes"],
             uso_pct=100 * (sem_cupom + cupom_max) / p["teto_crm_mes"]),
        dict(item="mensagens de WhatsApp", valor=trat["whatsapp"], limite=p["teto_whatsapp_mes"], uso_pct=100 * trat["whatsapp"] / p["teto_whatsapp_mes"]),
        dict(item="atendimentos humanos", valor=trat["atendimento"], limite=p["teto_atendimento_mes"],
             uso_pct=100 * trat["atendimento"] / p["teto_atendimento_mes"]),
    ])


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    usuarios, eventos, periodos, uso = carregar_base()
    f, limiar, pontuar = grupos_de_risco(eventos, periodos, uso)
    valor = f[["user_id"]].merge(pd.read_csv(VALOR, usecols=["user_id", "contribuicao_equivalente_mes"], encoding="utf-8"),
                                 on="user_id", how="left", validate="one_to_one").contribuicao_equivalente_mes
    valor.index = f.index
    assert valor.notna().all()
    contagem = f.grupo.value_counts().reindex(GRUPOS)
    assert contagem.sum() == PAGANTES
    grupos = pd.DataFrame({"grupo": GRUPOS, "pessoas": contagem.values,
                           "contribuicao_mensal_media": [valor[f.grupo == g].mean() for g in GRUPOS]})
    grupos.to_csv(SAIDA / "grupos.csv", index=False, encoding="utf-8", float_format="%.2f")
    tabela = acoes(contagem, f, valor)
    tabela.to_csv(SAIDA / "retorno_por_acao.csv", index=False, encoding="utf-8", float_format="%.2f")
    teto(tabela).to_csv(SAIDA / "teto.csv", index=False, encoding="utf-8", float_format="%.2f")
    pd.DataFrame([{"premissa": k, "valor": v} for k, v in PREMISSAS.items()] + [{"premissa": "limiar_do_modelo", "valor": limiar}]
                 ).to_csv(SAIDA / "premissas.csv", index=False, encoding="utf-8")
    teste = retrato("2026-08-01", eventos, periodos, uso)
    teste["alerta"] = pontuar(teste) >= limiar
    alerta = alerta_por_perfil(f, teste, usuarios)
    alerta.to_csv(SAIDA / "alerta_por_perfil.csv", index=False, encoding="utf-8", float_format="%.1f")
    print(alerta.round(1).to_string(index=False))
    print(grupos.to_string(index=False))
    print(tabela[["acao", "tratados", "custo_fixo", "empata_com_pp", "resultado_zero", "resultado_30 dias", "resultado_52 dias"]].round(2).to_string(index=False))
    print(teto(tabela).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
