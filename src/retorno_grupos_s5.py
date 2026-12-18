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
ENVIO = pd.Timestamp("2026-08-10 10:00")  # campanha de agosto (campanha_ago26.csv)
GRUPOS_MODELO_CAMPANHA = pd.Timestamp("2026-08-01")  # data do teste do modelo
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
    "custo_por_resgate_cupom": 35.91,
    "meses_valor_quem_fica": 3,
    "meses_valor_quem_religa_anual": 12,
    "teto_crm_mes": 40_000.00,
    "teto_whatsapp_mes": 1_500,
    "teto_atendimento_mes": 300,
    "controle_desafio": 0.10,
    "amostra_cupom": 300,
    "tratados_atendimento": 150,
    "fracao_tratada_whatsapp": 0.90,  # 90% tratados, 10% controle
}
CENARIOS = ["zero", "30 dias", "52 dias"]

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


def classificar(f, pontuar, limiar):
    """Os cinco grupos de risco da issue 50, nesta ordem."""
    f["alerta"] = pontuar(f) >= limiar
    vence_breve = f.desligada & (f.mensal | f.anual_perto)
    vence_depois = f.desligada & ~vence_breve
    nao_acordar = ~f.desligada & (f.plano == "anual") & (f.atividades == 0) & ~f.anual_perto
    em_risco = ~f.desligada & ~nao_acordar & f.alerta
    f["grupo"] = np.select([vence_breve, vence_depois, nao_acordar, em_risco], GRUPOS[:4], GRUPOS[4])
    return f


def grupos_de_risco(eventos, periodos, uso):
    pontuar, limiar = ajustar_modelo(eventos, periodos, uso)
    f = classificar(retrato(CORTE, eventos, periodos, uso), pontuar, limiar)
    assert len(f) == PAGANTES and f.user_id.is_unique
    return f, limiar, pontuar


def diferenca(tratado, controle):
    """Ganho do tratado sobre o controle, em pontos, com intervalo de 95% (aproximação normal)."""
    p1, p0 = tratado.mean(), controle.mean()
    erro = np.sqrt(p1 * (1 - p1) / len(tratado) + p0 * (1 - p0) / len(controle))
    return 100 * (p1 - p0), 100 * (p1 - p0 - 1.96 * erro), 100 * (p1 - p0 + 1.96 * erro)


def ganhos_agosto(eventos, periodos, uso, pontuar, limiar):
    """Ganhos da campanha de 10/08 sobre o controle, que viram os efeitos dos cenários.

    "Em risco" depende do modelo e usa os grupos de 01/08, a data do teste do modelo.
    Os grupos de renovação desligada não dependem do modelo e usam o estado no envio
    (10/08, 10h), só com eventos anteriores a ele.
    """
    camp = pd.read_csv(BRUTOS / "campanha_ago26.csv", usecols=["user_id", "grupo"], encoding="utf-8").rename(columns={"grupo": "grupo_campanha"})
    linhas = []
    risco = classificar(retrato(GRUPOS_MODELO_CAMPANHA, eventos, periodos, uso), pontuar, limiar)
    risco = risco.loc[risco.grupo == GRUPOS[3]].merge(camp, on="user_id")
    fim = {"30 dias": ENVIO.normalize() + pd.Timedelta(days=30), "52 dias": CORTE}
    for cenario, limite in fim.items():
        fica = risco.fim_ts.isna() | (risco.fim_ts >= limite)
        controle = fica[risco.grupo_campanha == "controle"]
        for braco in ["desafio", "cupom"]:
            ganho, inf, sup = diferenca(fica[risco.grupo_campanha == braco], controle)
            linhas.append(dict(acao=braco, grupo=GRUPOS[3], data_grupos="01/08/2026", metrica=f"permanência, {cenario}",
                               cenario=cenario, tratados=int((risco.grupo_campanha == braco).sum()),
                               controle=len(controle), ganho_pp=ganho, ic95_inf=inf, ic95_sup=sup))
    envio = retrato(ENVIO, eventos, periodos, uso)
    religou = envio.user_id.isin(eventos.loc[(eventos.evento == "renovacao_automatica_religada") & (eventos.ts >= ENVIO), "user_id"])
    envio = envio.assign(religou=religou).merge(camp, on="user_id")
    depois = envio.loc[envio.desligada & ~(envio.mensal | envio.anual_perto)]
    ganho, inf, sup = diferenca(depois.religou[depois.grupo_campanha == "desafio"], depois.religou[depois.grupo_campanha == "controle"])
    for cenario in ["30 dias", "52 dias"]:
        linhas.append(dict(acao="whatsapp", grupo=GRUPOS[1], data_grupos="10/08/2026, 10h", metrica="religação até 30/09 (desafio por e-mail e push)",
                           cenario=cenario, tratados=int((depois.grupo_campanha == "desafio").sum()),
                           controle=int((depois.grupo_campanha == "controle").sum()), ganho_pp=ganho, ic95_inf=inf, ic95_sup=sup))
    anual_breve = envio.loc[envio.desligada & envio.anual_perto & (envio.grupo_campanha == "controle")]
    sem_contato = dict(religaram=int(anual_breve.religou.sum()), anuais_no_controle=len(anual_breve),
                       taxa=anual_breve.religou.mean())
    return pd.DataFrame(linhas), sem_contato


def efeitos(ganhos):
    """Ganho por ação e cenário, em pontos. Atendimento não tem efeito medido: zero nos três cenários."""
    tabela = {acao: {"zero": 0.0} for acao in ["desafio", "cupom", "whatsapp", "atendimento"]}
    for linha in ganhos.itertuples():
        tabela[linha.acao][linha.cenario] = linha.ganho_pp
    tabela["atendimento"].update({"30 dias": 0.0, "52 dias": 0.0})
    return tabela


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
    faixa = pd.cut(idade, FAIXAS, right=False, labels=ROTULOS_FAIXAS).astype(object)
    # Idade fora de 14 a 90 anos (anos 1900 e 2031) é inválida (decisoes.md, 07/11): fica numa linha própria.
    faixa = faixa.where(idade.between(14, 90) | idade.isna(), "fora de 14 a 90 anos")
    f["faixa_idade"] = faixa.fillna("sem data")
    f["regiao"] = f.uf.str.strip().str.upper().map({uf: r for r, ufs in REGIOES.items() for uf in ufs}).fillna("sem UF")
    sexo = f.sexo.str.strip().str.lower().str[0].map({"f": "feminino", "m": "masculino"})
    f["sexo"] = sexo.fillna("sem resposta")  # F, Fem e feminino são a mesma resposta
    return f


def wilson(acertos, total):
    """Intervalo de 95% de Wilson para uma proporção, em %."""
    if total == 0:
        return np.nan, np.nan
    z, p = 1.96, acertos / total
    centro = (p + z * z / (2 * total)) / (1 + z * z / total)
    meia = z * np.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return 100 * (centro - meia), 100 * (centro + meia)


def alerta_por_perfil(f_corte, teste, usuarios):
    """Taxa de alerta no corte e, no teste de 01/08, saída real, precisão e saídas capturadas por perfil."""
    corte = perfil(f_corte, usuarios, CORTE)
    teste = perfil(teste, usuarios, "2026-08-01")
    linhas = []
    ordens = {"sexo": ["feminino", "masculino", "sem resposta"], "faixa_idade": ROTULOS_FAIXAS + ["sem data", "fora de 14 a 90 anos"],
              "regiao": list(REGIOES) + ["sem UF"]}
    for dimensao, ordem in ordens.items():
        for valor in ordem:
            g = corte.loc[corte[dimensao] == valor]
            if g.empty:
                continue
            t = teste.loc[teste[dimensao] == valor]
            saidas, capturadas = int(t.saiu.sum()), int((t.alerta & t.saiu).sum())
            inf, sup = wilson(capturadas, saidas)
            linhas.append(dict(
                dimensao=dimensao, valor=valor, pagantes_corte=len(g), alerta_corte_pct=100 * g.alerta.mean(),
                ativos_teste=len(t), alerta_teste_pct=100 * t.alerta.mean(), saida_60d_teste_pct=100 * t.saiu.mean(),
                precisao_teste_pct=100 * (t.alerta & t.saiu).sum() / max(t.alerta.sum(), 1),
                saidas_capturadas_teste_pct=100 * capturadas / max(saidas, 1),
                saidas_capturadas_ic95_inf=inf, saidas_capturadas_ic95_sup=sup,
            ))
    tabela = pd.DataFrame(linhas)
    for dimensao, g in tabela.groupby("dimensao"):
        assert g.pagantes_corte.sum() == PAGANTES, dimensao
    return tabela


def payback(custo, fluxos):
    """Meses até a soma das contribuições mensais cobrir o custo; cada fluxo dura o seu horizonte.

    `fluxos` é uma lista de (contribuição por mês, meses). Sem cobrir o custo no horizonte, devolve NaN.
    """
    acumulado, mes = 0.0, 0.0
    for fim in sorted({m for _, m in fluxos}):
        por_mes = sum(r for r, m in fluxos if m >= fim and r > 0)
        if por_mes > 0 and acumulado + por_mes * (fim - mes) >= custo:
            return mes + (custo - acumulado) / por_mes
        acumulado += por_mes * (fim - mes)
        mes = fim
    return np.nan


def acoes(contagem, f, valor, efeito, religacao_sem_contato):
    """Uma linha por ação, com o público, o custo e o valor de cada pessoa que fica, em fórmula aberta."""
    p = PREMISSAS
    risco = contagem[GRUPOS[3]]
    breve = f.loc[f.grupo == GRUPOS[0]]
    depois = contagem[GRUPOS[1]]
    em_risco_valor = valor.loc[f.grupo == GRUPOS[3]].mean()
    anual_breve_valor = valor.loc[(f.grupo == GRUPOS[0]) & (f.plano == "anual")].mean()
    anual_depois_valor = valor.loc[f.grupo == GRUPOS[1]].mean()
    desafio = risco - round(risco * p["controle_desafio"]) - p["amostra_cupom"]
    whatsapp = round(depois * p["fracao_tratada_whatsapp"])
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
                 p["atendimento_por_tratado"] + p["ia_por_tratado"] + religacao_sem_contato * p["mes_gratis"]),
             formula_custo="preparação + tratados × (atendimento + IA + religação sem contato × mês grátis)",
             valor_por_quem_fica=p["meses_valor_quem_religa_anual"] * anual_breve_valor,
             formula_valor="12 × contribuição mensal média dos anuais do grupo", custo_por_quem_fica=p["mes_gratis"]),
    ]
    tabela = pd.DataFrame(linhas)
    tabela["empata_com_pp"] = 100 * tabela.custo_fixo / (tabela.tratados * (tabela.valor_por_quem_fica - tabela.custo_por_quem_fica))
    meses = tabela.formula_valor.str.startswith("12").map({True: 12, False: 3})
    for cenario in CENARIOS:
        ganho = tabela.acao.map(lambda a: efeito[a][cenario]) / 100
        tabela[f"resultado_{cenario}"] = tabela.tratados * ganho * (tabela.valor_por_quem_fica - tabela.custo_por_quem_fica) - tabela.custo_fixo
        tabela[f"contribuicao_mensal_retida_{cenario}"] = tabela.tratados * ganho * tabela.valor_por_quem_fica / meses
    total = {"acao": "total sem o cupom", "custo_fixo": tabela.custo_fixo.sum(), "tratados": tabela.tratados.sum()}
    for cenario in CENARIOS:
        total[f"resultado_{cenario}"] = tabela[f"resultado_{cenario}"].sum()
        total[f"contribuicao_mensal_retida_{cenario}"] = tabela[f"contribuicao_mensal_retida_{cenario}"].sum()
    fluxos = {cenario: list(zip(tabela[f"contribuicao_mensal_retida_{cenario}"], meses)) for cenario in ["30 dias", "52 dias"]}
    tabela = pd.concat([tabela, pd.DataFrame([total])], ignore_index=True)
    for cenario in ["30 dias", "52 dias"]:
        # Payback de uma rodada: meses até a contribuição acumulada cobrir o custo, com cada ação
        # rendendo só no seu horizonte (3 meses na permanência, 12 na religação do anual).
        acao = [payback(c, [(r, m)]) for c, (r, m) in zip(tabela.custo_fixo[:-1], fluxos[cenario])]
        tabela[f"payback_meses_{cenario}"] = acao + [payback(tabela.custo_fixo.iloc[-1], fluxos[cenario])]
    cupom = []
    for resgate in [0.10, 1.00]:
        custo = p["amostra_cupom"] * (p["email_por_tratado"] + p["ia_por_tratado"] + resgate * p["custo_por_resgate_cupom"])
        linha = dict(acao=f"cupom, resgate de {resgate:.0%}", grupo=GRUPOS[3], canal="e-mail e push", tratados=p["amostra_cupom"],
                     custo_fixo=custo, formula_custo="tratados × (e-mail + IA + resgate × custo por resgate); preparação no desafio",
                     valor_por_quem_fica=p["meses_valor_quem_fica"] * em_risco_valor,
                     formula_valor="3 × contribuição mensal média do grupo", custo_por_quem_fica=0.0, empata_com_pp=np.nan)
        for cenario in CENARIOS:
            linha[f"resultado_{cenario}"] = p["amostra_cupom"] * efeito["cupom"][cenario] / 100 * linha["valor_por_quem_fica"] - custo
        cupom.append(linha)
    return pd.concat([tabela, pd.DataFrame(cupom)], ignore_index=True)


def teto(tabela, religacao_sem_contato):
    p = PREMISSAS
    # Decisão de 16/12 (decisoes.md, #50): o teto conta o mês grátis de todos os atendidos, não só o esperado.
    # O custo do atendimento já conta o mês grátis esperado de quem religaria sem contato; aqui vai o restante.
    mes_gratis = p["tratados_atendimento"] * p["mes_gratis"] * (1 - religacao_sem_contato)
    sem_cupom = tabela.loc[tabela.acao == "total sem o cupom", "custo_fixo"].iloc[0] + mes_gratis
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


def resumo_teste(teste, limiar):
    """Desempenho do modelo no teste de 01/08/2026: o que o executivo cita."""
    postos = teste.score.rank()
    positivos, negativos = int(teste.saiu.sum()), int((~teste.saiu).sum())
    auc = (postos[teste.saiu].sum() - positivos * (positivos + 1) / 2) / (positivos * negativos)
    capturadas = int((teste.alerta & teste.saiu).sum())
    return pd.DataFrame([dict(data_teste="2026-08-01", ativos=len(teste), saidas_60d=positivos, alertas=int(teste.alerta.sum()),
                              saidas_capturadas=capturadas, precisao=capturadas / teste.alerta.sum(), recall=capturadas / positivos,
                              auc=auc, limiar=limiar)])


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
    ganhos, sem_contato = ganhos_agosto(eventos, periodos, uso, pontuar, limiar)
    ganhos.to_csv(SAIDA / "ganhos_agosto.csv", index=False, encoding="utf-8", float_format="%.2f")
    tabela = acoes(contagem, f, valor, efeitos(ganhos), sem_contato["taxa"])
    tabela.to_csv(SAIDA / "retorno_por_acao.csv", index=False, encoding="utf-8", float_format="%.2f")
    teto(tabela, sem_contato["taxa"]).to_csv(SAIDA / "teto.csv", index=False, encoding="utf-8", float_format="%.2f")
    extras = [{"premissa": "religacao_sem_contato",
               "valor": f"{sem_contato['religaram']}/{sem_contato['anuais_no_controle']}"},
              {"premissa": "limiar_do_modelo_pct", "valor": round(100 * limiar, 1)}]
    pd.DataFrame([{"premissa": k, "valor": v} for k, v in PREMISSAS.items()] + extras
                 ).to_csv(SAIDA / "premissas.csv", index=False, encoding="utf-8")
    teste = retrato("2026-08-01", eventos, periodos, uso)
    teste["score"] = pontuar(teste)
    teste["alerta"] = teste.score >= limiar
    resumo_teste(teste, limiar).to_csv(SAIDA / "modelo_teste.csv", index=False, encoding="utf-8", float_format="%.4f")
    alerta = alerta_por_perfil(f, teste, usuarios)
    alerta.to_csv(SAIDA / "alerta_por_perfil.csv", index=False, encoding="utf-8", float_format="%.1f")
    print(alerta.round(1).to_string(index=False))
    print(grupos.to_string(index=False))
    print(ganhos.round(2).to_string(index=False))
    print(sem_contato)
    print(tabela[["acao", "tratados", "custo_fixo", "empata_com_pp", "resultado_zero", "resultado_30 dias", "resultado_52 dias",
                  "payback_meses_30 dias", "payback_meses_52 dias"]].round(2).to_string(index=False))
    print(teto(tabela, sem_contato["taxa"]).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
