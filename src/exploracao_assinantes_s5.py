"""Exploração dos assinantes antes do agrupamento. Exporta apenas agregados."""
from pathlib import Path
import json
import html
import numpy as np
import pandas as pd


def explorar(base, contexto, f, destino):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    linhas = []
    # Todas as candidatas numéricas são lidas; a chave nunca vira preditor.
    for origem, tabela in [("candidatas", base), ("dimensoes_com_exposicao", f)]:
        for col in tabela.select_dtypes(include="number"):
            s = tabela[col]
            q = s.quantile([.01, .25, .5, .75, .99])
            linhas.append(dict(origem=origem, variavel=col, pessoas=len(s), ausentes=int(s.isna().sum()),
                ausentes_pct=float(s.isna().mean()*100), zeros=int(s.eq(0).sum()), distintos=int(s.nunique()),
                minimo=float(s.min()), p01=float(q.loc[.01]), p25=float(q.loc[.25]), mediana=float(q.loc[.5]),
                p75=float(q.loc[.75]), p99=float(q.loc[.99]), maximo=float(s.max()), media=float(s.mean())))
    resumo = pd.DataFrame(linhas)
    resumo.to_csv(destino/'variaveis_antes_do_kmeans.csv', index=False)
    categorias = []
    for col in ['plano', 'canal_cobranca', 'nivel', 'dias_planejados_semana']:
        for categoria, n in contexto[col].astype('string').fillna('Não informado').value_counts().items():
            categorias.append(dict(variavel=col, categoria=categoria, pessoas=int(n), percentual=float(n/len(contexto)*100)))
    pd.DataFrame(categorias).to_csv(destino/'categorias_assinantes.csv', index=False)
    corr = base.drop(columns=['user_id']).select_dtypes(include='number').corr(method='spearman')
    corr.to_csv(destino/'correlacoes_candidatas.csv')
    correlacoes = []
    for i, a in enumerate(corr):
        for b in corr.columns[i+1:]:
            if abs(corr.loc[a,b]) >= .8:
                correlacoes.append(dict(variavel_a=a, variavel_b=b, spearman=float(corr.loc[a,b])))
    pd.DataFrame(correlacoes).to_csv(destino/'redundancias.csv', index=False)
    result=dict(pessoas=len(base),sem_treino_90d=int(f.sem_treino_90d.sum()),sem_treino_2026=int(f.sem_treino_2026.sum()),
        tendencia_incompleta=int(f.tendencia_incompleta.sum()),exposicao_menor_90=int(f.exposicao_dias.lt(90).sum()),
        variaveis_lidas=int(len(resumo)),pares_redundantes=len(correlacoes))
    (destino/'exploracao_resumo.json').write_text(json.dumps(result,ensure_ascii=False,indent=2), encoding="utf-8")
    return result


# ---------------------------------------------------------------------------
# Gráficos por variável do K-Means: a evidência que motivou cada tratamento.
# SVG escrito à mão; só agregados (contagens, percentis, medianas), nenhum registro individual.
# ---------------------------------------------------------------------------
LARGURA = 720
VERDE, LARANJA, CINZA, TEXTO, LIMITE = "#14684f", "#b5651d", "#6b6b6b", "#15382f", "#222222"
FAIXAS = 20            # faixas de mesma largura quando a variável é contínua
MAX_DISCRETOS = 30     # até aqui, uma barra por valor distinto
LARG_ESPECIAL, FOLGA = 46, 8   # barras fora da escala: "acima de p99", "ausente → valor"
ALT_PAINEL, ALT_LINHA = 150, 300


def _num(v, casas=None):
    """Número no formato brasileiro (vírgula decimal, ponto de milhar)."""
    if casas is None:
        casas = 0 if abs(v) >= 100 else 1 if abs(v) >= 10 else 2
    v = 0.0 if round(float(v), casas) == 0 else float(v)
    return f"{v:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _texto(x, y, s, tam=10.5, ancora="start", peso="normal", cor=TEXTO, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Arial, Helvetica, sans-serif" font-size="{tam}" '
            f'font-weight="{peso}" text-anchor="{ancora}" fill="{cor}"{extra}>{html.escape(s)}</text>')


def _bordas(valores, extras=()):
    """Bordas das faixas: uma por valor distinto se forem poucos; senão 20 de mesma largura.

    `extras` são valores (como p1/p99) que precisam caber no eixo.
    """
    u = np.unique(valores)
    lo, hi = min([u[0], *extras]), max([u[-1], *extras])
    if 1 < len(u) <= MAX_DISCRETOS:
        meio = (u[1:] + u[:-1]) / 2
        b = np.concatenate([[u[0] - (meio[0] - u[0])], meio, [u[-1] + (u[-1] - meio[-1])]])
        b[0], b[-1] = min(b[0], lo), max(b[-1], hi)
        return b, u[0], u[-1]
    return np.linspace(lo, hi, FAIXAS + 1), lo, hi


def _painel(x0, y0, titulo, notas, series, dominio, rotulo_x, larg=326, linhas=(),
            ausente=None, cauda_lo=None, cauda_hi=None):
    """Histograma de uma ou duas séries.

    series: lista de dict(valores, cor). Com duas séries a altura é % do grupo; com uma, pessoas.
    dominio: saída de _bordas. Valores fora das bordas vão para barras separadas (cauda_lo/cauda_hi,
    com o texto do rótulo); `ausente` = (n, linhas de rótulo) vira uma barra à parte.
    """
    bordas, vmin, vmax = dominio
    pct = len(series) > 1
    px0 = x0 + 54
    topo, base = y0 + 77, y0 + 77 + ALT_PAINEL
    cont = [np.histogram(s["valores"], bins=bordas)[0] for s in series]
    den = [len(s["valores"]) if pct else 1 for s in series]
    esp = []
    for lado, rot, fn in [("esq", cauda_lo, lambda v: int((v < bordas[0]).sum())),
                          ("dir", cauda_hi, lambda v: int((v > bordas[-1]).sum()))]:
        n = [fn(s["valores"]) for s in series]
        if rot and any(n):
            esp.append((lado, n, rot, "cauda"))
    if ausente:
        esp.append(("dir", [ausente[0]], ausente[1], "ausente"))
    n_esq = sum(e[0] == "esq" for e in esp)
    n_dir = len(esp) - n_esq
    xa = px0 + n_esq * (LARG_ESPECIAL + FOLGA)
    xb = px0 + (larg - 60) - n_dir * (LARG_ESPECIAL + FOLGA)
    def fx(v):
        return xa + (min(max(v, bordas[0]), bordas[-1]) - bordas[0]) / (bordas[-1] - bordas[0]) * (xb - xa)
    def altura_valor(n, i):
        return n / den[i] * 100 if pct else n
    ymax = max([altura_valor(c, i) for i, cs in enumerate(cont) for c in cs]
               + [altura_valor(n, i) for e in esp for i, n in enumerate(e[1])])
    def fy(v):
        return base - v / ymax * ALT_PAINEL
    out = [_texto(x0, y0 + 14, titulo, 13, peso="bold")]
    out += [_texto(x0, y0 + 30 + 13 * i, t) for i, t in enumerate(notas)]
    # eixo y: 0 e máximo, mais o rótulo da unidade
    fmt_y = (lambda v: _num(v, 1) + "%") if pct else (lambda v: _num(round(v), 0))
    out.append(f'<line x1="{px0:.1f}" y1="{topo:.1f}" x2="{px0:.1f}" y2="{base:.1f}" stroke="#888" stroke-width="1"/>')
    out.append(_texto(px0 - 4, topo + 4, fmt_y(ymax), 10, "end"))
    out.append(_texto(px0 - 4, base + 4, fmt_y(0), 10, "end"))
    rot_y = "% do grupo" if pct else "pessoas"
    out.append(_texto(x0 + 8, (topo + base) / 2, rot_y, 10, "middle", extra=f' transform="rotate(-90 {x0 + 8:.1f} {(topo + base) / 2:.1f})"'))
    # barras da escala
    ns = len(series)
    for k in range(len(bordas) - 1):
        xl, xr = fx(bordas[k]), fx(bordas[k + 1])
        w = max((xr - xl - 1) / ns, 0.5)
        for i, s in enumerate(series):
            h = base - fy(altura_valor(cont[i][k], i))
            if h > 0:
                out.append(f'<rect x="{xl + 0.5 + i * w:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{s["cor"]}"/>')
    # barras fora da escala, com a contagem em cima e o rótulo embaixo
    ie, idr = 0, 0
    for lado, ns_, rot, tipo in esp:
        if lado == "esq":
            xs = px0 + ie * (LARG_ESPECIAL + FOLGA); ie += 1
        else:
            xs = xb + FOLGA + idr * (LARG_ESPECIAL + FOLGA); idr += 1
        w = LARG_ESPECIAL / len(ns_) * 0.8
        for i, n in enumerate(ns_):
            cor = CINZA if tipo == "ausente" else series[i]["cor"]
            h = base - fy(altura_valor(n, i))
            if h > 0:
                out.append(f'<rect x="{xs + 0.1 * LARG_ESPECIAL + i * w:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{cor}"'
                           + ('' if tipo == "ausente" else ' fill-opacity="0.55"') + '/>')
            out.append(_texto(xs + 0.1 * LARG_ESPECIAL + (i + .5) * w, base - h - 3, _num(n, 0), 9.5, "middle"))
        for j, linha in enumerate(rot):
            out.append(_texto(xs + LARG_ESPECIAL / 2, base + 26 + 11 * j, linha, 9.5, "middle"))
    out.append(f'<line x1="{px0:.1f}" y1="{base:.1f}" x2="{xb:.1f}" y2="{base:.1f}" stroke="#888" stroke-width="1"/>')
    # extremidades do eixo x
    for v, lado in [(vmin, "start"), (vmax, "end")]:
        x = fx(v)
        ancora = lado if abs(x - (xa if lado == "start" else xb)) < 1 else "middle"
        out.append(_texto(x, base + 14, _num(v), 10, ancora))
    out.append(_texto((xa + xb) / 2, base + 26 + 11 * 3 + 6, rotulo_x, 10, "middle", cor="#444"))
    # limites do corte
    for v, nome in linhas:
        x = fx(v)
        out.append(f'<line x1="{x:.1f}" y1="{topo - 2:.1f}" x2="{x:.1f}" y2="{base:.1f}" stroke="{LIMITE}" stroke-width="1.5" stroke-dasharray="4 3"/>')
        # o rótulo aponta para fora da faixa central quando há espaço; senão, para dentro
        para_esquerda = x - xa > 62 if nome == "p1" else xb - x <= 62
        out.append(_texto(x + (-3 if para_esquerda else 3), topo - 5, f"{nome} = {_num(v)}", 10,
                          "end" if para_esquerda else "start", peso="bold"))
    return "\n".join(out)


def _figura(titulo, aria, paineis, linhas_de_paineis, legenda=(), legenda_em=None):
    """Moldura do SVG: título, legenda (quando há duas séries) e os painéis já posicionados.

    A legenda fica sob o título; `legenda_em` a leva para acima da linha de painéis indicada (0 = primeira).
    """
    topo = 62 if legenda and legenda_em is None else 44
    folga = 24 if legenda_em else 0
    altura = topo + linhas_de_paineis * ALT_LINHA + folga
    ly = 38 if legenda_em is None else topo + legenda_em * ALT_LINHA + folga - 20
    partes = [_texto(20, 26, titulo, 15, peso="bold")]
    x = 20
    for cor, nome in legenda:
        partes.append(f'<rect x="{x}" y="{ly}" width="12" height="12" fill="{cor}"/>')
        partes.append(_texto(x + 17, ly + 10, nome, 11))
        x += 17 + int(len(nome) * 5.8) + 24
    partes += paineis(topo)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{altura}" viewBox="0 0 {LARGURA} {altura}" '
            f'role="img" aria-label="{html.escape(aria, quote=True)}">\n<title>{html.escape(titulo)}</title>\n'
            f'<rect width="{LARGURA}" height="{altura}" fill="#ffffff"/>\n' + "\n".join(partes) + "\n</svg>\n")


def _x_antes_do_corte(f):
    """Variáveis do modelo depois de imputar e aplicar log1p, antes do corte p1/p99 (mesmos passos de preparar)."""
    from clusterizacao_s5 import LOG, RECENCIA_SEM_TREINO_2026, VARIAVEIS
    p = f[list(VARIAVEIS)].copy()
    p.loc[f.tendencia_incompleta.eq(1), "variacao_treinos_30d"] = 0
    p["recencia_dias"] = p.recencia_dias.fillna(RECENCIA_SEM_TREINO_2026)
    for c in ["min_por_treino_90d", "proporcao_video_90d"]:
        p[c] = p[c].fillna(p[c].median())
    p[LOG] = np.log1p(p[LOG])
    return p


def graficos_variaveis(f, x, decisoes, destino, chamados_svg=None):
    """Um SVG por variável do K-Means, tratamentos_evidencia.csv e a página Exploracao_visual.html."""
    from clusterizacao_s5 import LOG, RECENCIA_SEM_TREINO_2026, VARIAVEIS
    destino = Path(destino)
    pre = _x_antes_do_corte(f)
    curta = f.exposicao_dias.lt(90)
    incompleta = f.tendencia_incompleta.eq(1)
    def linhas_de(variavel, inicio):
        """Linhas afetadas, lidas do log de decisões de preparar()."""
        achadas = [d["linhas"] for d in decisoes if d["variavel"] == variavel and d["regra"].startswith(inicio)]
        assert len(achadas) == 1, (variavel, inicio)
        return achadas[0]

    # Limites do corte, como em preparar(); a conferência garante que o gráfico mostra o que o modelo usou.
    corte = {}
    for c in VARIAVEIS:
        lo, hi = pre[c].quantile([.01, .99])
        corte[c] = dict(p1=float(lo), p99=float(hi), abaixo=int((pre[c] < lo).sum()), acima=int((pre[c] > hi).sum()))
        assert np.allclose(pre[c].clip(lo, hi), x[c]), f"{c}: escala antes do corte difere de preparar()"
        assert corte[c]["abaixo"] + corte[c]["acima"] == linhas_de(c, "corte"), c
    ausentes = {c: int(f[c].isna().sum()) for c in ["recencia_dias", "min_por_treino_90d", "proporcao_video_90d"]}
    valor_imputado = {"recencia_dias": float(RECENCIA_SEM_TREINO_2026),
                      "min_por_treino_90d": float(f.min_por_treino_90d.median()),
                      "proporcao_video_90d": float(f.proporcao_video_90d.median())}
    for c in LOG:
        obs = f[c].dropna()
        corte[c].update(skew_antes=float(obs.skew()), skew_depois=float(np.log1p(obs).skew()))

    def rotulo_ausente(c):
        if c not in ausentes:
            return None
        if c == "recencia_dias":
            return (ausentes[c], ["ausente", f"→ {_num(valor_imputado[c], 0)}"])
        return (ausentes[c], ["ausente", f"→ {_num(valor_imputado[c])}", "(mediana)"])

    def notas_corte(c, com_ausentes):
        k = corte[c]
        notas = [f"cortadas: {_num(k['abaixo'], 0)} abaixo de p1 · {_num(k['acima'], 0)} acima de p99"]
        if com_ausentes:
            notas.append("limites calculados com os ausentes imputados")
        return notas

    def painel_modelo(c, x0, y0, rotulo, larg=326, extra_notas=()):
        k = corte[c]
        obs = pre[c][f[c].notna()] if c in ausentes else pre[c]
        dom = _bordas(obs, (k["p1"], k["p99"]))
        return _painel(x0, y0, "Escala usada pelo modelo" + (" (após log1p)" if c in LOG else ""),
                       list(extra_notas) + notas_corte(c, c in ausentes), [dict(valores=obs, cor=VERDE)],
                       dom, rotulo, larg=larg, linhas=[(k["p1"], "p1"), (k["p99"], "p99")],
                       ausente=rotulo_ausente(c))

    def painel_original(c, x0, y0):
        obs = f[c].dropna()
        p99 = float(obs.quantile(.99))
        notas = [f"assimetria (skew): {_num(corte[c]['skew_antes'])}", f"{_num(len(obs), 0)} pessoas observadas · mediana {_num(obs.median())}"]
        if c in ausentes:
            notas.append(f"{_num(ausentes[c], 0)} ausentes ficam fora deste histograma")
        return _painel(x0, y0, "Escala original (até p99)", notas, [dict(valores=obs, cor=VERDE)],
                       _bordas(obs[obs <= p99]), c + " (escala original)", cauda_hi=["acima de", "p99 =", _num(p99)])

    svgs, evid = {}, {}

    # --- as cinco variáveis com log1p: escala original × log1p ---
    for c in LOG:
        k = corte[c]
        aria = (f"Histogramas de {c}: escala original, com assimetria {_num(k['skew_antes'])}, e após log1p, com assimetria "
                f"{_num(k['skew_depois'])}; limites de corte p1 = {_num(k['p1'])} e p99 = {_num(k['p99'])}; "
                f"{k['abaixo']} pessoas cortadas abaixo e {k['acima']} acima"
                + (f"; {ausentes[c]} ausentes imputados com {_num(valor_imputado[c])}" if c in ausentes else ""))
        def paineis(t, c=c, k=k):
            notas = [f"assimetria (skew): {_num(k['skew_depois'])}"]
            return [painel_original(c, 20, t),
                    painel_modelo(c, 372, t, "ln(1 + valor), antes do corte", extra_notas=notas)]
        svgs[c] = _figura(f"{c} · {VARIAVEIS[c]}: por que log1p e corte p1/p99", aria, paineis, 1)

    # --- taxa por exposição: contagem bruta × taxa, por grupo de exposição ---
    def grupos(col):
        v = f[col]
        return [dict(valores=v[~curta], cor=VERDE), dict(valores=v[curta], cor=LARANJA)]
    legenda_exp = [(VERDE, f"exposição = 90 dias (n = {_num((~curta).sum(), 0)})"),
                   (LARANJA, f"exposição < 90 dias (n = {_num(curta.sum(), 0)})")]
    medidas_exp = {}
    for bruto, taxa in [("dias_ativos_90d", "taxa_dias_ativos_90d"), ("posts_90d", "posts_por_90d")]:
        medidas_exp[taxa] = dict(
            bruto_mediana_curta=float(f[bruto][curta].median()), bruto_mediana_cheia=float(f[bruto][~curta].median()),
            bruto_media_curta=float(f[bruto][curta].mean()), bruto_media_cheia=float(f[bruto][~curta].mean()),
            taxa_mediana_curta=float(f[taxa][curta].median()), taxa_mediana_cheia=float(f[taxa][~curta].median()),
            taxa_media_curta=float(f[taxa][curta].mean()), taxa_media_cheia=float(f[taxa][~curta].mean()))

    def paineis_exposicao(t, bruto, taxa, rot_bruto, rot_taxa, y_off=0, modelo=False):
        mm = medidas_exp[taxa]
        pb, pt = float(f[bruto].quantile(.99)), float(f[taxa].quantile(.99))
        notas_b = [f"mediana: {_num(mm['bruto_mediana_curta'])} (< 90) · {_num(mm['bruto_mediana_cheia'])} (= 90)",
                   f"média: {_num(mm['bruto_media_curta'])} (< 90) · {_num(mm['bruto_media_cheia'])} (= 90)"]
        notas_t = [f"mediana: {_num(mm['taxa_mediana_curta'])} (< 90) · {_num(mm['taxa_mediana_cheia'])} (= 90)",
                   f"média: {_num(mm['taxa_media_curta'])} (< 90) · {_num(mm['taxa_media_cheia'])} (= 90)"]
        esq = _painel(20, t + y_off, "Contagem bruta (sem ajuste)", notas_b, grupos(bruto),
                      _bordas(f[bruto] if modelo else f[bruto][f[bruto] <= pb]), rot_bruto,
                      cauda_hi=None if modelo else ["acima de", "p99 =", _num(pb)])
        if modelo:  # taxa na escala do modelo, com p1/p99
            k = corte[taxa]
            dir_ = _painel(372, t + y_off, "Taxa pela exposição (escala do modelo)", notas_t + notas_corte(taxa, False),
                           grupos(taxa), _bordas(f[taxa], (k["p1"], k["p99"])), rot_taxa,
                           linhas=[(k["p1"], "p1"), (k["p99"], "p99")])
        else:
            dir_ = _painel(372, t + y_off, "Taxa pela exposição (até p99)", notas_t, grupos(taxa),
                           _bordas(f[taxa][f[taxa] <= pt]), rot_taxa, cauda_hi=["acima de", "p99 =", _num(pt)])
        return [esq, dir_]

    c = "taxa_dias_ativos_90d"
    k, mm = corte[c], medidas_exp[c]
    aria = (f"Histogramas de dias ativos brutos e da taxa de dias ativos pela exposição, por grupo de exposição; mediana dos dias "
            f"ativos {_num(mm['bruto_mediana_curta'])} com exposição menor que 90 contra {_num(mm['bruto_mediana_cheia'])} com 90; "
            f"mediana da taxa {_num(mm['taxa_mediana_curta'])} contra {_num(mm['taxa_mediana_cheia'])}; "
            f"p1 = {_num(k['p1'])}, p99 = {_num(k['p99'])}; {k['abaixo']} abaixo e {k['acima']} acima")
    svgs[c] = _figura(f"{c} · {VARIAVEIS[c]}: contagem bruta × taxa pela exposição", aria,
                      lambda t: paineis_exposicao(t, "dias_ativos_90d", c, "dias ativos nos últimos 90 dias",
                                                  "dias ativos ÷ exposição", modelo=True), 1, legenda_exp)

    c = "posts_por_90d"
    k, mm = corte[c], medidas_exp[c]
    aria = (f"Histogramas de posts_por_90d: escala original com assimetria {_num(k['skew_antes'])}, após log1p com assimetria "
            f"{_num(k['skew_depois'])}, p1 = {_num(k['p1'])} e p99 = {_num(k['p99'])}, {k['abaixo']} abaixo e {k['acima']} acima; "
            f"e posts brutos contra posts por 90 dias por grupo de exposição: mediana bruta {_num(mm['bruto_mediana_curta'])} "
            f"(exposição menor que 90) contra {_num(mm['bruto_mediana_cheia'])}; mediana da taxa {_num(mm['taxa_mediana_curta'])} contra "
            f"{_num(mm['taxa_mediana_cheia'])}")
    def paineis_posts(t, c=c, k=k):
        notas = [f"assimetria (skew): {_num(k['skew_depois'])}"]
        return ([painel_original(c, 20, t), painel_modelo(c, 372, t, "ln(1 + valor), antes do corte", extra_notas=notas)]
                + paineis_exposicao(t, "posts_90d", c, "posts nos últimos 90 dias", "posts ÷ exposição × 90", y_off=ALT_LINHA + 24))
    svgs[c] = _figura(f"{c} · {VARIAVEIS[c]}: log1p, corte p1/p99 e taxa pela exposição", aria, paineis_posts, 2, legenda_exp, legenda_em=1)

    # --- tendência: contas com menos de 60 dias ---
    c = "variacao_treinos_30d"
    k = corte[c]
    v = f[c]
    pos_inc, pos_res = float((v[incompleta] > 0).mean() * 100), float((v[~incompleta] > 0).mean() * 100)
    med_inc, med_res = float(v[incompleta].median()), float(v[~incompleta].median())
    legenda_tend = [(VERDE, f"conta com 60 dias ou mais (n = {_num((~incompleta).sum(), 0)})"),
                    (LARANJA, f"conta com menos de 60 dias (n = {_num(incompleta.sum(), 0)})")]
    aria = (f"Histogramas de {c}: contas com menos de 60 dias saem positivas por construção ({_num(pos_inc, 1)}% positivas, "
            f"mediana {_num(med_inc)}) contra {_num(pos_res, 1)}% nas demais (mediana {_num(med_res)}); no modelo as {int(incompleta.sum())} "
            f"contas incompletas ficam em 0; p1 = {_num(k['p1'])}, p99 = {_num(k['p99'])}; {k['abaixo']} abaixo e {k['acima']} acima")
    def paineis_tendencia(t):
        orig = [dict(valores=v[~incompleta], cor=VERDE), dict(valores=v[incompleta], cor=LARANJA)]
        neutra = [dict(valores=pre[c][~incompleta], cor=VERDE), dict(valores=pre[c][incompleta], cor=LARANJA)]
        esq = _painel(20, t, "Como calculada (antes de neutralizar)",
                      [f"positivas: {_num(pos_inc, 1)}% (< 60 dias) · {_num(pos_res, 1)}% (≥ 60)",
                       f"mediana: {_num(med_inc)} (< 60 dias) · {_num(med_res)} (≥ 60)",
                       "janela anterior incompleta: sobe por construção"],
                      orig, _bordas(v), "treinos dos últimos 30 dias − 30 anteriores")
        dir_ = _painel(372, t, "Escala usada pelo modelo (neutra em 0)",
                       [f"{_num(incompleta.sum(), 0)} contas com menos de 60 dias valem 0"] + notas_corte(c, False),
                       neutra, _bordas(pre[c], (k["p1"], k["p99"])), "variação após neutralizar",
                       linhas=[(k["p1"], "p1"), (k["p99"], "p99")])
        return [esq, dir_]
    svgs[c] = _figura(f"{c} · {VARIAVEIS[c]}: contas novas saem positivas por construção", aria, paineis_tendencia, 1, legenda_tend)

    # --- proporção de vídeo: sem log, ausentes imputados pela mediana ---
    c = "proporcao_video_90d"
    k = corte[c]
    obs = f[c].dropna()
    aria = (f"Histograma de {c}: {len(obs)} pessoas observadas e {ausentes[c]} ausentes (sem treino em 90 dias) imputados com a "
            f"mediana {_num(valor_imputado[c])}; p1 = {_num(k['p1'])}, p99 = {_num(k['p99'])}; {k['abaixo']} abaixo e {k['acima']} acima")
    def paineis_video(t):
        return [painel_modelo(c, 20, t, "proporção de treinos em vídeo (0 a 1)", larg=680,
                              extra_notas=[f"{_num(len(obs), 0)} observadas · mediana {_num(obs.median())}"])]
    svgs[c] = _figura(f"{c} · {VARIAVEIS[c]}: ausentes viram a mediana, sem log", aria, paineis_video, 1)

    # --- seguidores e tempo de assinatura já saíram no laço do log ---
    assert set(svgs) == set(VARIAVEIS)

    # --- tabela de evidências: uma linha por tratamento, números vindos de f, x e das decisões ---
    linhas = []
    def add(var, trat, n, chave):
        linhas.append(dict(variavel=var, tratamento=trat, linhas_afetadas=int(n), numero_chave=chave,
                           arquivo_evidencia=f"variavel_{var}.svg"))
    for taxa in ["taxa_dias_ativos_90d", "posts_por_90d"]:
        mm = medidas_exp[taxa]
        add(taxa, "taxa pela exposição", linhas_de(taxa, "taxa"),
            f"mediana_bruta_exposicao_menor_90={mm['bruto_mediana_curta']:.3f}; mediana_bruta_exposicao_90={mm['bruto_mediana_cheia']:.3f}; "
            f"mediana_taxa_exposicao_menor_90={mm['taxa_mediana_curta']:.3f}; mediana_taxa_exposicao_90={mm['taxa_mediana_cheia']:.3f}")
    add("variacao_treinos_30d", "tendência neutra (0) com menos de 60 dias", linhas_de("variacao_treinos_30d", "conta com menos"),
        f"positivas_incompletas_pct={pos_inc:.2f}; positivas_demais_pct={pos_res:.2f}; mediana_incompletas={med_inc:.3f}; mediana_demais={med_res:.3f}")
    add("recencia_dias", "ausente = 273 dias (sem treino em 2026)", linhas_de("recencia_dias", "ausente"),
        f"valor_imputado={valor_imputado['recencia_dias']:.0f}; mediana_observada={f.recencia_dias.median():.3f}")
    for c in ["min_por_treino_90d", "proporcao_video_90d"]:
        add(c, "ausente = mediana (zero treino em 90d)", linhas_de(c, "ausente"),
            f"mediana_imputada={valor_imputado[c]:.3f}; mediana_antes={f[c].median():.3f}; mediana_depois={f[c].fillna(f[c].median()).median():.3f}")
    for c in LOG:
        add(c, "log1p", len(x), f"skew_antes={corte[c]['skew_antes']:.3f}; skew_depois={corte[c]['skew_depois']:.3f}")
    for c in VARIAVEIS:
        k = corte[c]
        add(c, "corte nos percentis 1 e 99" + (" após log1p" if c in LOG else ""), k["abaixo"] + k["acima"],
            f"p1={k['p1']:.3f}; p99={k['p99']:.3f}; abaixo_p1={k['abaixo']}; acima_p99={k['acima']}")
    pd.DataFrame(linhas).to_csv(destino / "tratamentos_evidencia.csv", index=False)

    for c, svg in svgs.items():
        (destino / f"variavel_{c}.svg").write_text(svg, encoding="utf-8")
    _escrever_pagina(destino, svgs, chamados_svg)
    return linhas


# ---------------------------------------------------------------------------
# Chamados de suporte (tickets_90d): evidência de por que ficam fora do K-Means.
# Diagnóstico: o modelo atual não muda; o cenário com chamados só mede a sensibilidade.
# ---------------------------------------------------------------------------
K_CHAMADOS, AMOSTRA_SILHUETA = 4, 6000


def _rotular(x, f, k):
    """padronizar + ajustar; grupos numerados pela taxa média de dias ativos (como em clusterizacao_s5.main)."""
    from clusterizacao_s5 import padronizar, ajustar
    z = padronizar(x)
    r = ajustar(z, k)
    ordem = pd.Series(f.taxa_dias_ativos_90d.values).groupby(r).mean().sort_values().index
    return z, pd.Series(r).map({a: b for b, a in enumerate(ordem)}).to_numpy()


def _barras_pct(x0, y0, titulo, notas, rotulos, valores, cor, rot_x, rot_y="% das pessoas", larg=326,
                anotacoes=(), referencia=None):
    """Barras de 0 a 100%. rotulos: lista de linhas por barra; anotacoes: texto acima do valor; referencia = (valor, texto)."""
    px0, topo = x0 + 54, y0 + 77
    base, xb = topo + ALT_PAINEL, x0 + larg - 6
    out = [_texto(x0, y0 + 14, titulo, 13, peso="bold")]
    out += [_texto(x0, y0 + 30 + 13 * i, t) for i, t in enumerate(notas)]
    out.append(f'<line x1="{px0}" y1="{topo}" x2="{px0}" y2="{base}" stroke="#888" stroke-width="1"/>')
    out.append(f'<line x1="{px0}" y1="{base}" x2="{xb}" y2="{base}" stroke="#888" stroke-width="1"/>')
    for v in (0, 50, 100):
        y = base - v / 100 * ALT_PAINEL
        out.append(_texto(px0 - 4, y + 4, f"{v}%", 10, "end"))
    mid = (topo + base) / 2
    out.append(_texto(x0 + 8, mid, rot_y, 10, "middle", extra=f' transform="rotate(-90 {x0 + 8:.1f} {mid:.1f})"'))
    passo = (xb - px0) / len(valores)
    for i, v in enumerate(valores):
        cx, h = px0 + (i + .5) * passo, v / 100 * ALT_PAINEL
        out.append(f'<rect x="{cx - passo * .3:.1f}" y="{base - h:.1f}" width="{passo * .6:.1f}" height="{h:.1f}" fill="{cor}"/>')
        topo_rot = max(h, referencia[0] / 100 * ALT_PAINEL) if referencia else h  # rótulo acima da linha de referência
        out.append(_texto(cx, base - topo_rot - (14 if anotacoes else 3), _num(v, 2 if v < 10 else 1) + "%", 10, "middle", peso="bold"))
        if anotacoes:
            out.append(_texto(cx, base - h - 3, anotacoes[i], 9.5, "middle", cor=CINZA))
        for j, linha in enumerate(rotulos[i]):
            out.append(_texto(cx, base + 14 + 11 * j, linha, 9.5, "middle"))
    if referencia:
        y = base - referencia[0] / 100 * ALT_PAINEL
        out.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{xb}" y2="{y:.1f}" stroke="{LIMITE}" stroke-width="1.5" stroke-dasharray="4 3"/>')
    out.append(_texto((px0 + xb) / 2, base + 14 + 11 * 2 + 14, rot_x, 10, "middle", cor="#444"))
    return "\n".join(out)


def evidencia_chamados(base, x, destino, f=None):
    """chamados_evidencia.csv (bloco, chave, valor) e chamados_tickets_90d.svg; devolve o SVG para a página."""
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    from clusterizacao_s5 import SEMENTE
    destino = Path(destino)
    t = base.tickets_90d
    assert t.notna().all() and len(t) == len(x) and (t >= 0).all()
    n_total = len(t)
    linhas = []
    def add(bloco, chave, valor):
        linhas.append(dict(bloco=bloco, chave=chave, valor=round(valor, 6) if isinstance(valor, float) else valor))

    # a) distribuição
    valores = sorted(t.unique())
    for v in valores:
        n = int((t == v).sum())
        add("distribuicao", f"tickets={v}|pessoas", n)
        add("distribuicao", f"tickets={v}|pct", n / n_total * 100)
    # b) z-score: padronização simples (StandardScaler, como padronizar) e após o corte p1/p99 de preparar()
    lo, hi = t.quantile([.01, .99])
    tc = t.clip(lo, hi)
    add("corte_p1_p99", "p1", float(lo))
    add("corte_p1_p99", "p99", float(hi))
    add("corte_p1_p99", "pessoas_alteradas", int((tc != t).sum()))
    z_sem, z_com = (t - t.mean()) / t.std(ddof=0), (tc - tc.mean()) / tc.std(ddof=0)
    for v in valores:
        add("z_score", f"tickets={v}|sem_corte", float(z_sem[t == v].iloc[0]))
        add("z_score", f"tickets={v}|apos_corte_p1_p99", float(z_com[t == v].iloc[0]))
    # c) Spearman com as oito variáveis tratadas
    rho = {c: float(t.corr(x[c], method="spearman")) for c in x}
    for c, v in rho.items():
        add("spearman", c, v)
    add("spearman", "maior_absoluto", max(abs(v) for v in rho.values()))
    # d) sensibilidade: K-Means atual × com tickets_90d como nona coluna (corte p1/p99, padronização, sem log)
    z0, r0 = _rotular(x, f, K_CHAMADOS)
    x1 = x.assign(tickets_90d=tc.to_numpy())
    z1, r1 = _rotular(x1, f, K_CHAMADOS)
    amostra = np.random.default_rng(SEMENTE).choice(n_total, size=AMOSTRA_SILHUETA, replace=False)
    add("sensibilidade", "k", K_CHAMADOS)
    add("sensibilidade", "ari_entre_cenarios", float(adjusted_rand_score(r0, r1)))
    com = (t > 0).to_numpy()
    pct_com = []
    for nome, z, r in [("base", z0, r0), ("com_chamados", z1, r1)]:
        add("sensibilidade", f"{nome}|silhueta_amostra_{AMOSTRA_SILHUETA}", float(silhouette_score(z[amostra], r[amostra])))
        for g in range(K_CHAMADOS):
            m = r == g
            add("sensibilidade", f"{nome}|grupo{g}|pessoas", int(m.sum()))
            add("sensibilidade", f"{nome}|grupo{g}|pct_base", float(m.mean() * 100))
            add("sensibilidade", f"{nome}|grupo{g}|pct_com_chamado", float(com[m].mean() * 100))
    pd.DataFrame(linhas, dtype=object).to_csv(destino / "chamados_evidencia.csv", index=False)

    # figura
    v = {(l["bloco"], l["chave"]): l["valor"] for l in linhas}
    pct = [v["distribuicao", f"tickets={a}|pct"] for a in valores]
    zs = [f"z = {_num(v['z_score', f'tickets={a}|sem_corte'])}" for a in valores]
    ari, sil0, sil1 = v["sensibilidade", "ari_entre_cenarios"], v["sensibilidade", f"base|silhueta_amostra_{AMOSTRA_SILHUETA}"], v["sensibilidade", f"com_chamados|silhueta_amostra_{AMOSTRA_SILHUETA}"]
    pg = [v["sensibilidade", f"com_chamados|grupo{g}|pct_com_chamado"] for g in range(K_CHAMADOS)]
    ng = [v["sensibilidade", f"com_chamados|grupo{g}|pessoas"] for g in range(K_CHAMADOS)]
    nb = " · ".join(_num(v["sensibilidade", f"base|grupo{g}|pessoas"], 0) for g in range(K_CHAMADOS))
    geral = float(com.mean() * 100)
    maior = v["spearman", "maior_absoluto"]
    aria = (f"Dois painéis sobre tickets_90d. Esquerda: distribuição, com " + "; ".join(f"{a} chamados em {_num(p, 2)}% (z = {_num(v['z_score', f'tickets={a}|sem_corte'])})" for a, p in zip(valores, pct))
            + f". Direita: com tickets_90d como nona variável do K-Means, a porcentagem de pessoas com ao menos um chamado em cada um dos {K_CHAMADOS} grupos é "
            + ", ".join(_num(p, 1) + "%" for p in pg) + f"; índice de Rand ajustado entre os cenários {_num(ari, 2)}.")
    def paineis(top):
        esq = _barras_pct(20, top, "Distribuição de tickets_90d",
                          [f"{_num(n_total, 0)} pessoas · Spearman máximo com as 8 variáveis: {_num(maior, 2)}",
                           f"corte p1/p99: p1 = {_num(lo)}, p99 = {_num(hi)}; {_num(v['corte_p1_p99', 'pessoas_alteradas'], 0)} pessoas alteradas"],
                          [[f"{a} chamado" + ("" if a == 1 else "s")] + [f"n = {_num(v['distribuicao', f'tickets={a}|pessoas'], 0)}"] for a in valores],
                          pct, VERDE, "chamados de suporte em 90 dias", anotacoes=zs)
        dir_ = _barras_pct(372, top, "Com chamados como 9ª variável (k = 4)",
                           [f"ARI entre os cenários = {_num(ari, 2)} · silhueta {_num(sil0, 3)} (base) e {_num(sil1, 3)} (com)",
                            f"tracejado = base toda: {_num(geral, 1)}% com chamado", f"tamanhos do cenário base: {nb}"],
                           [[f"grupo {g}", f"n = {_num(ng[g], 0)}"] for g in range(K_CHAMADOS)], pg, LARANJA,
                           "grupos do cenário com chamados", rot_y="% com ao menos 1 chamado",
                           referencia=(geral, ""))
        return [esq, dir_]
    svg = _figura("tickets_90d · chamados de suporte: distribuição e efeito no K-Means", aria, paineis, 1)
    (destino / "chamados_tickets_90d.svg").write_text(svg, encoding="utf-8")
    return svg


def _escrever_pagina(destino, svgs, chamados_svg=None):
    from clusterizacao_s5 import VARIAVEIS
    secoes = "".join(f"<section><h2>{html.escape(c)} ({html.escape(d)})</h2>{svgs[c]}</section>" for c, d in VARIAVEIS.items())
    if chamados_svg:
        secoes += f"<section><h2>Chamados: por que ficam fora</h2>{chamados_svg}</section>"
    pagina = ('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Exploração antes do K-Means</title>'
              '<style>body{font:17px/1.5 system-ui;max-width:780px;margin:40px auto;padding:20px;color:#15382f}'
              'main{display:grid;gap:25px}section{border:1px solid #bacabc;padding:16px}h2{font-size:19px;margin-top:0}svg{width:100%;height:auto}</style>'
              '<h1>Quem são os assinantes antes de agrupar?</h1>'
              '<p>Pagantes no corte de 30/09/2026. Para cada uma das oito variáveis do K-Means, a evidência que motivou o tratamento: '
              'distribuição antes e depois do log1p, limites de corte p1/p99 com o número de pessoas cortadas, ausentes e o valor imputado, '
              'e contagem bruta contra taxa pela exposição. Barras cinzas e rotuladas guardam o que está fora da escala do gráfico; nada é omitido. '
              'Números em tratamentos_evidencia.csv; estatísticas completas em variaveis_antes_do_kmeans.csv.</p><main>' + secoes + '</main>'
              '<p>Frequência usa dias de cadastro disponíveis; recência ausente não significa zero; vídeo não comprova treino em casa. '
              'Dados agregados, sem nomes ou IDs.</p></html>')
    (destino / "Exploracao_visual.html").write_text(pagina, encoding="utf-8")


def main():
    from clusterizacao_s5 import carregar, preparar, ROOT
    base, contexto = carregar()
    f, x, tratamentos = preparar(base, contexto)
    destino = ROOT / 'dados/saidas/s5_exploracao'
    resultado = explorar(base, contexto, f, destino)
    pd.DataFrame(tratamentos).to_csv(destino/'tratamentos.csv',index=False)
    chamados_svg = evidencia_chamados(base, x, destino, f)
    graficos_variaveis(f, x, tratamentos, destino, chamados_svg)
    x.corr(method='spearman').to_csv(destino/'correlacoes_apos_tratamento.csv')
    print(json.dumps(resultado,ensure_ascii=False,indent=2))
    return resultado


if __name__ == '__main__':
    main()
