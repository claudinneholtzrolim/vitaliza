"""Onde o Ward e o K-Means divergem — issue #17.

Mesma amostra (6.000 pessoas, semente 42), mesmo k (4) e mesmas variáveis padronizadas do ARI
de 0,63 publicado por src/clusterizacao_s5.py. Nada do agrupamento muda: este script só expõe
quem muda de grupo, entre quais segmentos e quão perto da fronteira estava, e mede quanto
esse resultado depende da amostra sorteada (30 sementes, de 0 a 29).

Entrada: dados/processados/s5_leo/segmentos.csv (rótulos do K-Means) e as bases de
dados/processados/s5_john/, lidas pelas funções de src/clusterizacao_s5.py.

Saídas (fora do Git), em dados/saidas/s5_leo/:
- ward_kmeans_tabela_cruzada.csv: K-Means × Ward, com totais
- ward_kmeans_fluxos.csv: cada par de segmentos com troca, com a direção mais próxima do centro
- ward_kmeans_perfil.csv: medianas das oito variáveis, escala original, de quem fica e de quem muda
- ward_kmeans_sensibilidade.csv: ARI, concordância e trocas vídeo ↔ ar livre por semente
- ward_kmeans_resumo.json: ARI, concordância, teste de fronteira e faixa entre sementes

Uso: python src/divergencia_ward_kmeans_s5.py
"""
from __future__ import annotations

import json
from math import comb

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import adjusted_rand_score

from clusterizacao_s5 import PROCESSADOS, SAIDAS, SEMENTE, VARIAVEIS, carregar, padronizar, preparar

K = 4
N_AMOSTRA = 6000
# Nomes decididos na issue #15 (chave do código → nome).
NOMES = {0: "Distantes", 1: "Engajados em vídeo", 2: "Engajados ao ar livre", 3: "Recém-chegados"}
SEMENTES_SENSIBILIDADE = range(30)


def ari_da_tabela(tabela: np.ndarray) -> float:
    """ARI calculado só a partir da tabela cruzada (Hubert e Arabie, 1985)."""
    n = int(tabela.sum())
    soma_celulas = sum(comb(int(v), 2) for v in tabela.ravel())
    soma_linhas = sum(comb(int(v), 2) for v in tabela.sum(axis=1))
    soma_colunas = sum(comb(int(v), 2) for v in tabela.sum(axis=0))
    esperado = soma_linhas * soma_colunas / comb(n, 2)
    maximo = (soma_linhas + soma_colunas) / 2
    return (soma_celulas - esperado) / (maximo - esperado)


def alinhar(referencia: np.ndarray, outro: np.ndarray, k: int) -> np.ndarray:
    """Renumera os grupos de `outro` para maximizar a concordância com `referencia`.

    Só muda o número de cada grupo do Ward; a partição, e portanto o ARI, é a mesma.
    """
    tabela = pd.crosstab(referencia, outro).reindex(index=range(k), columns=range(k), fill_value=0).to_numpy()
    linhas, colunas = linear_sum_assignment(-tabela)
    mapa = {int(c): int(r) for r, c in zip(linhas, colunas)}
    return np.vectorize(mapa.get)(outro)


def comparar_amostra(z: np.ndarray, kmeans: np.ndarray, semente: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sorteio de comparar_ward() em clusterizacao_s5.py: índices, K-Means e Ward alinhado."""
    idx = np.random.default_rng(semente).choice(len(z), size=N_AMOSTRA, replace=False)
    ward = AgglomerativeClustering(n_clusters=K, linkage="ward").fit_predict(z[idx])
    return idx, kmeans[idx], alinhar(kmeans[idx], ward, K)


def sensibilidade(z: np.ndarray, kmeans: np.ndarray, sementes=SEMENTES_SENSIBILIDADE) -> pd.DataFrame:
    """Repete a comparação em outras amostras de 6.000. O alinhamento não muda o ARI."""
    linhas = []
    for s in sementes:
        _, km, ward = comparar_amostra(z, kmeans, s)
        linhas.append({
            "semente": s, "ari": adjusted_rand_score(km, ward), "mesmo_grupo_pct": (km == ward).mean() * 100,
            "trocas_video_ar_livre": int((((km == 1) & (ward == 2)) | ((km == 2) & (ward == 1))).sum()),
        })
    return pd.DataFrame(linhas)


def main():
    base, contexto = carregar()
    f, x, _ = preparar(base, contexto)
    z = padronizar(x)

    segmentos = pd.read_csv(PROCESSADOS / "segmentos.csv", usecols=["user_id", "segmento"])
    assert segmentos.user_id.tolist() == f.user_id.tolist(), "segmentos.csv fora da ordem da base"
    kmeans = segmentos.segmento.to_numpy()
    assert set(kmeans) == set(range(K))

    idx, km, ward = comparar_amostra(z, kmeans, SEMENTE)
    ari = adjusted_rand_score(km, ward)
    tabela = pd.crosstab(km, ward).reindex(index=range(K), columns=range(K), fill_value=0)
    assert tabela.to_numpy().sum() == N_AMOSTRA
    assert abs(ari_da_tabela(tabela.to_numpy()) - ari) < 1e-12
    assert round(ari, 2) == 0.63, f"ARI {ari:.3f} não reproduz o publicado (0,63)"

    # Fronteira: distância ao centro do próprio segmento K-Means ÷ distância ao segundo centro mais
    # próximo. Perto de 1 = pessoa no meio do caminho entre dois segmentos.
    centros = pd.DataFrame(z).groupby(kmeans).mean().to_numpy()
    dist = np.linalg.norm(z[idx][:, None, :] - centros[None, :, :], axis=2)
    proprio = dist[np.arange(N_AMOSTRA), km]
    dist_outros = dist.copy()
    dist_outros[np.arange(N_AMOSTRA), km] = np.inf
    segundo = dist_outros.argmin(axis=1)
    razao = proprio / dist_outros.min(axis=1)

    a = f.iloc[idx].reset_index(drop=True).assign(
        kmeans=km, ward=ward, muda=km != ward, segundo_centro=segundo, razao_fronteira=razao)

    a["ward_igual_segundo_centro"] = a.ward == a.segundo_centro
    fluxos = (a[a.muda].groupby(["kmeans", "ward"])
              .agg(pessoas=("user_id", "size"),
                   ward_igual_segundo_centro_pct=("ward_igual_segundo_centro", "mean"),
                   razao_fronteira_mediana=("razao_fronteira", "median"))
              .reset_index())
    fluxos["ward_igual_segundo_centro_pct"] *= 100
    fluxos["pct_da_amostra"] = fluxos.pessoas / N_AMOSTRA * 100
    fluxos["pct_do_segmento_kmeans"] = fluxos.pessoas / fluxos.kmeans.map(tabela.sum(axis=1)) * 100
    fluxos.insert(1, "de", fluxos.kmeans.map(NOMES))
    fluxos.insert(3, "para_ward", fluxos.ward.map(NOMES))
    fluxos = fluxos.sort_values("pessoas", ascending=False)

    # Perfil na escala original: por segmento K-Means, quem fica e cada destino de quem muda.
    a["grupo"] = np.where(a.muda, "muda para " + a.ward.map(NOMES), "fica")
    perfil = (a.groupby(["kmeans", "grupo"])[list(VARIAVEIS) + ["razao_fronteira"]].median()
              .join(a.groupby(["kmeans", "grupo"]).size().rename("pessoas")))
    perfil = perfil.reset_index()
    perfil.insert(1, "segmento_kmeans", perfil.kmeans.map(NOMES))

    rotulada = tabela.rename(index=NOMES, columns=NOMES)
    rotulada.index.name, rotulada.columns.name = "kmeans", "ward"
    rotulada["total"] = rotulada.sum(axis=1)
    rotulada.loc["total"] = rotulada.sum()

    sens = sensibilidade(z, kmeans)
    assert abs(sens.set_index("semente").ari.get(SEMENTE, ari) - ari) < 1e-12

    fica, muda = a[~a.muda], a[a.muda]
    resumo = {
        "amostra": N_AMOSTRA, "semente": SEMENTE, "k": K,
        "ari": round(ari, 4), "ari_da_tabela": round(ari_da_tabela(tabela.to_numpy()), 4),
        "mesmo_grupo": int((~a.muda).sum()), "mesmo_grupo_pct": round((~a.muda).mean() * 100, 1),
        "mudam": int(a.muda.sum()),
        "razao_fronteira_mediana_fica": round(fica.razao_fronteira.median(), 3),
        "razao_fronteira_mediana_muda": round(muda.razao_fronteira.median(), 3),
        "mudam_para_segundo_centro_pct": round((muda.ward == muda.segundo_centro).mean() * 100, 1),
        "mudam_com_razao_acima_0_8_pct": round((muda.razao_fronteira > .8).mean() * 100, 1),
        "ficam_com_razao_acima_0_8_pct": round((fica.razao_fronteira > .8).mean() * 100, 1),
        "trocas_video_ar_livre": int(((km == 1) & (ward == 2)).sum() + ((km == 2) & (ward == 1)).sum()),
        "sensibilidade_sementes": f"{min(SEMENTES_SENSIBILIDADE)} a {max(SEMENTES_SENSIBILIDADE)}",
        **{f"sensibilidade_{c}_{nome}": round(float(getattr(sens[c], func)()), 3)
           for c in ["ari", "mesmo_grupo_pct", "trocas_video_ar_livre"]
           for nome, func in [("min", "min"), ("mediana", "median"), ("max", "max")]},
        "sensibilidade_ari_abaixo_do_publicado_pct": round((sens.ari < ari).mean() * 100, 1),
    }

    SAIDAS.mkdir(parents=True, exist_ok=True)
    rotulada.to_csv(SAIDAS / "ward_kmeans_tabela_cruzada.csv", encoding="utf-8")
    fluxos.to_csv(SAIDAS / "ward_kmeans_fluxos.csv", index=False, encoding="utf-8")
    perfil.to_csv(SAIDAS / "ward_kmeans_perfil.csv", index=False, encoding="utf-8")
    sens.to_csv(SAIDAS / "ward_kmeans_sensibilidade.csv", index=False, encoding="utf-8")
    (SAIDAS / "ward_kmeans_resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")

    pd.set_option("display.width", 250)
    print(rotulada.to_string(), "\n")
    print(fluxos.round(2).to_string(index=False), "\n")
    print(perfil.round(3).to_string(index=False), "\n")
    print(json.dumps(resumo, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
