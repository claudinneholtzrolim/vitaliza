"""Segmenta a coorte de abertura de setembro com dados disponíveis em agosto."""
from pathlib import Path

import pandas as pd

from clusterizacao_s5 import ajustar, padronizar, preparar
from preparar_diagnostico_s5 import clean_activities, timestamps

CORTE = pd.Timestamp("2026-09-01")
INICIO_TREINOS = pd.Timestamp("2026-01-01")
RECENCIA_SEM_TREINO = (CORTE - INICIO_TREINOS).days
FONTES = ("usuarios.csv", "atividades.parquet", "feed_posts.csv", "amizades.csv")
PERFIL = ["taxa_dias_ativos_90d", "proporcao_video_90d", "tempo_assinatura_dias"]


def variaveis_historicas(coorte, usuarios, treinos, posts, amizades):
    """Reconstrói as entradas do K-means no limite exclusivo de 01/09, em Brasília."""
    ids = coorte.user_id
    usuarios = usuarios.set_index("user_id")
    if not usuarios.index.is_unique:
        raise ValueError("Cadastro com chaves duplicadas")
    cadastro = ids.map(timestamps(usuarios.data_cadastro))
    emails = ids.map(usuarios.email).str.strip().str.lower()
    if (cadastro.isna() | cadastro.ge(CORTE) | emails.isna()
            | emails.str.endswith("@vitaliza.com.br")).any():
        raise ValueError("Cadastro ausente, posterior ao corte ou de teste na coorte histórica")

    treinos, filtros = clean_activities(treinos[treinos.user_id.isin(ids)], corte_historico=CORTE)
    validos = treinos.loc[~treinos.duracao_invalida]
    janela90 = CORTE - pd.Timedelta(days=90)
    janela30 = CORTE - pd.Timedelta(days=30)
    janela60 = CORTE - pd.Timedelta(days=60)
    recentes = validos.loc[validos.ts.ge(janela90)].assign(dia=lambda d: d.ts.dt.normalize())
    uso = recentes.groupby("user_id").agg(treinos_90d=("atividade_id", "size"),
        minutos_90d=("duracao_min", "sum"), dias_ativos_90d=("dia", "nunique"),
        treinos_video=("video", "sum"))
    base = coorte[["user_id", "tempo_assinatura_dias"]].join(uso, on="user_id", validate="one_to_one")
    base[uso.columns] = base[uso.columns].fillna(0)
    base["proporcao_video_90d"] = base.pop("treinos_video") / base.treinos_90d.where(base.treinos_90d.gt(0))
    atuais = validos.loc[validos.ts.ge(janela30)].groupby("user_id").size()
    anteriores = validos.loc[validos.ts.ge(janela60) & validos.ts.lt(janela30)].groupby("user_id").size()
    base["variacao_treinos_tratados_30d"] = ids.map(atuais).fillna(0) - ids.map(anteriores).fillna(0)
    recencia = (CORTE - ids.map(validos.groupby("user_id").ts.max())).dt.total_seconds().div(86400).round(2)
    base["sem_treino_observado_2026"] = recencia.isna().astype(int)
    base["dias_desde_ultimo_treino_2026"] = recencia.fillna(RECENCIA_SEM_TREINO)

    publicados = posts[timestamps(posts.data_hora).between(janela90, CORTE, inclusive="left")]
    seguindo = amizades[timestamps(amizades.desde).lt(CORTE)]
    base["posts_90d"] = ids.map(publicados.groupby("user_id").size()).fillna(0)
    base["seguidores_corte"] = ids.map(seguindo.groupby("seguido_id").size()).fillna(0)
    contexto = coorte[["user_id"]].assign(tempo_cadastro_dias=(CORTE - cadastro).dt.days)
    return base, contexto, filtros


def perfis_equivalentes(perfil):
    """Vincula rótulos arbitrários do K-means aos perfis comportamentais do grupo."""
    distante = perfil[PERFIL[0]].idxmin()
    restantes = perfil.drop(distante)
    video = restantes[PERFIL[1]].idxmax()
    restantes = restantes.drop(video)
    novo = restantes[PERFIL[2]].idxmin()
    ar_livre = restantes.drop(novo).index.item()
    return {distante: 0, video: 1, ar_livre: 2, novo: 3}


def segmentar(coorte, bruto: Path):
    base, contexto, filtros = variaveis_historicas(
        coorte.sort_values("user_id").reset_index(drop=True),
        pd.read_csv(bruto / "usuarios.csv", usecols=["user_id", "data_cadastro", "email"]),
        pd.read_parquet(bruto / "atividades.parquet"),
        pd.read_csv(bruto / "feed_posts.csv", usecols=["user_id", "data_hora"]),
        pd.read_csv(bruto / "amizades.csv", usecols=["seguido_id", "desde"]),
    )
    descritor, x, tratamentos = preparar(base, contexto)
    sem_treino = int(descritor.sem_treino_2026.sum())
    recencia = next(t for t in tratamentos if t["variavel"] == "recencia_dias")
    recencia.update(regra=f"sem treino observado até o corte: {RECENCIA_SEM_TREINO} dias (limite inferior)",
                    linhas=sem_treino)
    grupos = ajustar(padronizar(x), k=4)
    perfil = descritor.assign(grupo=grupos).groupby("grupo")[PERFIL].median()
    if len(perfil) != 4 or perfil.isna().any().any():
        raise ValueError("Quatro perfis interpretáveis são necessários para a correspondência histórica")
    nomes = perfis_equivalentes(perfil)
    rotulos = descritor[["user_id"]].assign(segmento=pd.Series(grupos).map(nomes))
    perfil = perfil.rename(index=nomes).sort_index().rename_axis("segmento").reset_index()
    filtros.update(pagantes_com_segmento=len(rotulos), sem_treino_90d=int(descritor.sem_treino_90d.sum()),
                   sem_treino_em_2026=sem_treino)
    return rotulos, perfil, filtros, tratamentos
