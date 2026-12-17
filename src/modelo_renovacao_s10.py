"""Modelo de saída em 60 dias e avaliação em cortes temporais fixos."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.tree import DecisionTreeClassifier


FEATURES_BASE = ("mensal", "loja", "idade_log", "uso_log", "anual_perto")
FEATURES_RENOVACAO = FEATURES_BASE + (
    "desligada_mensal", "desligada_anual_perto", "desligada_anual_longe",
)
EVENTOS_DESLIGADA = ("renovacao_automatica_desligada", "cancelamento_web")
EVENTOS_RENOVACAO = EVENTOS_DESLIGADA + ("assinatura_iniciada", "renovacao_automatica_religada")


def renovacao_desligada(quadro, eventos, corte):
    """Último evento relevante do período vigente, disponível estritamente antes do corte."""
    anteriores = eventos.loc[
        eventos.ts.lt(corte) & eventos.evento.isin(EVENTOS_RENOVACAO),
        ["user_id", "ts", "evento"],
    ]
    ultimo = anteriores.sort_values("ts", kind="stable").drop_duplicates("user_id", keep="last")
    ultimo = ultimo.set_index("user_id")
    mesmo_periodo = quadro.user_id.map(ultimo.ts).ge(quadro.inicio_ts)
    return mesmo_periodo & quadro.user_id.map(ultimo.evento).isin(EVENTOS_DESLIGADA)


def matriz(quadro, variaveis):
    return np.column_stack([np.ones(len(quadro)), quadro[list(variaveis)].to_numpy(float)])


def ajustar_logistica(treino, variaveis):
    x = matriz(treino, variaveis)
    y = treino.saiu.to_numpy(float)
    pesos = np.zeros(x.shape[1])
    penalidade = np.eye(len(pesos))
    for _ in range(50):
        p = 1 / (1 + np.exp(-x @ pesos))
        passo = np.linalg.solve(x.T @ ((p * (1 - p))[:, None] * x) + penalidade,
                                x.T @ (y - p) - pesos)
        pesos += passo
        if np.max(np.abs(passo)) < 1e-8:
            return pesos
    raise RuntimeError("A regressão logística não convergiu")


def pontuar_logistica(quadro, variaveis, pesos):
    return 1 / (1 + np.exp(-matriz(quadro, variaveis) @ pesos))


def metricas(real, scores, limiar):
    real = np.asarray(real, dtype=bool)
    alertas = np.asarray(scores) >= limiar
    vp = int(np.count_nonzero(real & alertas))
    fp = int(np.count_nonzero(~real & alertas))
    fn = int(np.count_nonzero(real & ~alertas))
    vn = int(np.count_nonzero(~real & ~alertas))
    return dict(n=len(real), saidas=vp + fn, alertas=vp + fp,
                auc=float(roc_auc_score(real, scores)) if vp + fn and fp + vn else None,
                precisao=vp / (vp + fp) if vp + fp else None,
                recall=vp / (vp + fn) if vp + fn else None,
                matriz_confusao=dict(vp=vp, fp=fp, fn=fn, vn=vn))


def avaliar(teste, scores_val, scores_teste, y_val):
    limiar = float(np.quantile(scores_val, .8))
    renovam = ~teste.desligada.to_numpy()
    mensais_renovam = renovam & teste.mensal.to_numpy()
    return dict(limiar=limiar, validacao=metricas(y_val, scores_val, limiar),
                teste=metricas(teste.saiu, scores_teste, limiar),
                renovam=metricas(teste.saiu[renovam], scores_teste[renovam], limiar),
                mensais_renovam=metricas(teste.saiu[mensais_renovam],
                                         scores_teste[mensais_renovam], limiar))


def comparar_modelos(treino, validacao, teste, pesos_base, pesos_renovacao):
    base = avaliar(teste, pontuar_logistica(validacao, FEATURES_BASE, pesos_base),
                   pontuar_logistica(teste, FEATURES_BASE, pesos_base), validacao.saiu)
    scores = pontuar_logistica(teste, FEATURES_RENOVACAO, pesos_renovacao)
    renovacao = avaliar(teste, pontuar_logistica(validacao, FEATURES_RENOVACAO, pesos_renovacao),
                        scores, validacao.saiu)

    comparacoes = {}
    colunas = list(FEATURES_RENOVACAO)
    alternativas = {
        "arvore": DecisionTreeClassifier(max_depth=4, min_samples_leaf=100, random_state=53),
        "boosting": HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15,
                                                   min_samples_leaf=100, early_stopping=False,
                                                   random_state=53),
    }
    for nome, estimador in alternativas.items():
        estimador.fit(treino[colunas], treino.saiu)
        comparacoes[nome] = avaliar(teste, estimador.predict_proba(validacao[colunas])[:, 1],
                                    estimador.predict_proba(teste[colunas])[:, 1], validacao.saiu)

    importancia = {}
    for variavel in FEATURES_RENOVACAO:
        restantes = tuple(c for c in FEATURES_RENOVACAO if c != variavel)
        pesos = ajustar_logistica(treino, restantes)
        auc_sem = roc_auc_score(teste.saiu, pontuar_logistica(teste, restantes, pesos))
        importancia[variavel] = float(renovacao["teste"]["auc"] - auc_sem)

    vencimento = np.select([teste.mensal, teste.anual_perto],
                           ["mensal", "anual_perto"], default="anual_longe")
    estratos = teste.assign(vencimento=vencimento, score=scores)
    erros = []
    for (desligada, plano), grupo in estratos.groupby(["desligada", "vencimento"]):
        erros.append(dict(desligada=bool(desligada), plano=plano,
                          **metricas(grupo.saiu, grupo.score, renovacao["limiar"])))

    return dict(logistica_base=base, logistica_renovacao=renovacao, **comparacoes,
                coeficientes=dict(zip(("intercepto", *FEATURES_RENOVACAO), pesos_renovacao)),
                importancia_queda_auc=importancia, erros_por_estrato=erros)
