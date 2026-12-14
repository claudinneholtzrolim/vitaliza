"""Três pendências de qualidade de dados da S5 (issue #19, frente de Claudinne).

1. 292 chargebacks em assinaturas.csv contra 296 em pagamentos.csv.
2. 42 assinaturas com início anterior ao cadastro.
3. 189 assinantes do anual por influenciador ainda em R$ 239,90 depois do primeiro ano.

Lê só dados/brutos/ e não altera nada lá. Uso, na raiz do repositório:
    .venv/bin/python src/pendencias_qualidade_s5.py

Saídas (fora do Git, em dados/processados/s5_pendencias/):
    chargebacks_divergentes.csv, assinaturas_antes_cadastro.csv,
    anual_influenciador_239.csv e resumo.json (também impresso na tela).
"""
from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BRUTOS = ROOT / "dados/brutos"
SAIDA = ROOT / "dados/processados/s5_pendencias"
CORTE = pd.Timestamp("2026-10-01")  # exclusivo: dados até 30/09/2026
TAXA = {"app_store": 0.15, "google_play": 0.15, "web_cartao": 0.035, "web_pix": 0.0099}
PRECO_CUPOM, PRECO_CHEIO = 239.90, 299.90


def valor_num(s: pd.Series) -> pd.Series:
    """`34.90` e `"R$ 34,90"` viram número."""
    s = s.astype(str).str.replace("R$", "", regex=False).str.strip()
    br = s.str.contains(",")
    s = s.where(~br, s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    return s.astype(float)


def para_brasilia(s: pd.Series) -> pd.Series:
    """Sufixo Z = UTC (−3h); sem sufixo = já em Brasília."""
    z = s.str.endswith("Z")
    t = pd.to_datetime(s.str.rstrip("Z"), format="mixed")
    return t.where(~z, t - pd.Timedelta(hours=3))


def carregar():
    a = pd.read_csv(BRUTOS / "assinaturas.csv")
    u = pd.read_csv(BRUTOS / "usuarios.csv")
    p = pd.read_csv(BRUTOS / "pagamentos.csv", dtype=str)
    e = pd.read_csv(BRUTOS / "eventos_assinatura.csv")
    p["v"] = valor_num(p.valor)
    p["t"] = para_brasilia(p.data_hora)
    e["t"] = para_brasilia(e.data_hora)
    u["teste"] = u.email.str.strip().str.lower().str.endswith("@vitaliza.com.br")
    return a, u, p, e


def aprovados(p):
    ap = p[(p.status == "aprovado") & (p.t < CORTE)]
    return ap.drop_duplicates(["user_id", "data_hora", "valor"]).sort_values("t")


def pagantes(a, u):
    at = a[a.status_atual == "ativa"].merge(u[["user_id", "teste", "canal_aquisicao"]], on="user_id")
    return at[~at.teste]


def pendencia_chargeback(a, u, p, e):
    cb = p[p.status == "chargeback"].sort_values("t")
    fim_cb = set(a.loc[a.motivo_fim == "chargeback", "user_id"])
    div = cb[~cb.user_id.isin(fim_cb)].copy()
    ap = aprovados(p)
    linhas = []
    for _, r in div.iterrows():
        ass = a[a.user_id == r.user_id].iloc[0]
        cob = ap[ap.user_id == r.user_id]
        inicio = pd.Timestamp(ass.inicio)
        mesmo_dia = cob[cob.t.dt.normalize() == r.t.normalize()]
        depois = cob[cob.t > r.t]
        depois_mesmo_dia = depois[depois.t.dt.normalize() == r.t.normalize()]
        ev = e[e.user_id == r.user_id]
        linhas.append({
            "user_id": r.user_id, "pagamento_id": r.pagamento_id, "data_chargeback": r.t,
            "valor_chargeback": r.v, "metodo_chargeback": r.metodo,
            "assinatura_id": ass.assinatura_id, "plano": ass.plano_atual,
            "canal_assinatura": ass.canal_cobranca, "inicio": ass.inicio,
            "status_atual": ass.status_atual,
            "dias_inicio_ate_chargeback": (r.t.normalize() - inicio).days,
            # Aprovadas no mesmo dia do chargeback, antes ou depois dele. A ligação com a
            # contestação é hipótese: os dados não dizem qual cobrança foi contestada.
            "aprovado_mesmo_dia_do_chargeback": float(mesmo_dia.v.sum()),
            "cobrancas_aprovadas_depois": int(len(depois)),
            "valor_aprovado_depois": float(depois.v.sum()),
            "valor_aprovado_depois_mesmo_dia": float(depois_mesmo_dia.v.sum()),
            "valor_aprovado_depois_dias_seguintes": float(depois.v.sum() - depois_mesmo_dia.v.sum()),
            "renovacoes_depois": int(((ev.evento == "renovacao") & (ev.t > r.t)).sum()),
            "teste": bool(u.loc[u.user_id == r.user_id, "teste"].iloc[0]),
        })
    d = pd.DataFrame(linhas)
    pag = pagantes(a, u)
    res = {
        "chargebacks_pagamentos": int(len(cb)),
        "chargebacks_eventos": int((e.evento == "chargeback").sum()),
        "assinaturas_fim_chargeback": int(len(fim_cb)),
        "divergentes": int(len(d)),
        "divergentes_ativos_pagantes": int(d.user_id.isin(pag.user_id).sum()),
        "valor_chargeback_divergentes": round(float(-d.valor_chargeback.sum()), 2),
        "valor_aprovado_mesmo_dia_do_chargeback": round(float(d.aprovado_mesmo_dia_do_chargeback.sum()), 2),
        # Regra para ajuste de receita recorrente, se adotado: cobranças aprovadas depois do
        # horário do chargeback até 30/09/2026. O faturamento histórico não muda.
        "valor_aprovado_depois_divergentes": round(float(d.valor_aprovado_depois.sum()), 2),
        "valor_aprovado_depois_mesmo_dia": round(float(d.valor_aprovado_depois_mesmo_dia.sum()), 2),
        "valor_aprovado_depois_dias_seguintes": round(float(d.valor_aprovado_depois_dias_seguintes.sum()), 2),
        "pagantes_alternativa_A_manter": int(len(pag)),
        "pagantes_alternativa_B_encerrar": int(len(pag) - d.user_id.isin(pag.user_id).sum()),
    }
    return d, res


def pendencia_antes_cadastro(a, u, p, e):
    x = a.merge(u[["user_id", "data_cadastro", "teste", "canal_aquisicao"]], on="user_id")
    x["cad"] = pd.to_datetime(x.data_cadastro, format="mixed")
    f = x[pd.to_datetime(x.inicio) < x.cad.dt.normalize()].copy()
    f["dias_antes"] = (f.cad.dt.normalize() - pd.to_datetime(f.inicio)).dt.days
    teste = x[x.teste]
    res = {
        "assinaturas_antes_cadastro": int(len(f)),
        "das_quais_conta_teste": int(f.teste.sum()),
        "das_quais_plano_cortesia_canal_interno": int(((f.plano_atual == "cortesia") & (f.canal_cobranca == "interno")).sum()),
        "inicio_unico": sorted(f.inicio.unique().tolist()),
        "contas_teste_total": int(len(teste)),
        "contas_teste_inicio": sorted(teste.inicio.unique().tolist()),
        "contas_teste_cadastradas_depois_do_lote": int((teste.cad.dt.normalize() > pd.Timestamp("2025-01-10")).sum()),
        "dias_antes_min": int(f.dias_antes.min()), "dias_antes_max": int(f.dias_antes.max()),
        "pagamentos_dessas_contas": int(p.user_id.isin(f.user_id).sum()),
        "eventos_dessas_contas": int(e.user_id.isin(f.user_id).sum()),
        "efeito_pagantes": 0, "efeito_receita_reais": 0.0,
    }
    cols = ["assinatura_id", "user_id", "plano_atual", "canal_cobranca", "inicio", "data_cadastro", "dias_antes", "teste"]
    return f[cols], res


def pendencia_influenciador(a, u, p, e):
    ap = aprovados(p)
    anual = ap[ap.v > 100].copy()  # cobranças anuais (239,90 ou 299,90)
    anual["n"] = anual.groupby("user_id").cumcount() + 1
    anual = anual.merge(u[["user_id", "canal_aquisicao"]], on="user_id")
    inf = anual[anual.canal_aquisicao == "influenciador"]
    # transição da 1ª para a 2ª cobrança anual de quem entrou pelo cupom
    primeira = inf[(inf.n == 1) & (inf.v.round(2) == PRECO_CUPOM)].user_id
    segunda = inf[(inf.n == 2) & inf.user_id.isin(primeira)]
    cupom_2a = segunda.loc[segunda.v.round(2) == PRECO_CUPOM, "user_id"]
    terceira = inf[(inf.n == 3) & inf.user_id.isin(primeira)]
    pag = pagantes(a, u)
    an = pag[pag.plano_atual == "anual"].set_index("user_id")
    ult = anual.groupby("user_id").tail(1).set_index("user_id")
    an = an.join(ult[["v", "t", "n"]])
    an["tempo_assinatura_dias"] = (pd.Timestamp("2026-09-30") - pd.to_datetime(an.inicio)).dt.days
    sel = an[(an.v.round(2) == PRECO_CUPOM) & (an.tempo_assinatura_dias > 365)].copy()
    sel["taxa"] = sel.canal_cobranca.map(TAXA)
    dif_bruta = PRECO_CHEIO - PRECO_CUPOM
    sel["diferenca_liquida_ano"] = dif_bruta * (1 - sel.taxa)
    res = {
        "selecionados": int(len(sel)),
        "canal_aquisicao": sel.canal_aquisicao.value_counts().to_dict(),
        "ordem_da_ultima_cobranca": {int(k): int(v) for k, v in sel.n.value_counts().items()},
        "cobrancas_239_fora_influenciador": int(((anual.v.round(2) == PRECO_CUPOM) & (anual.canal_aquisicao != "influenciador")).sum()),
        "influenciador_cupom_com_2a_cobranca": int(len(segunda)),
        "2a_cobranca_239_90": int((segunda.v.round(2) == PRECO_CUPOM).sum()),
        "2a_cobranca_299_90": int((segunda.v.round(2) == PRECO_CHEIO).sum()),
        # 3ª cobrança: todas as contas de influenciador (inclui quem começou a preço cheio)
        "3a_cobranca_todas_239_90": int(((inf.n == 3) & (inf.v.round(2) == PRECO_CUPOM)).sum()),
        "3a_cobranca_todas_299_90": int(((inf.n == 3) & (inf.v.round(2) == PRECO_CHEIO)).sum()),
        "3a_cobranca_comecou_preco_cheio": int(((inf.n == 3) & ~inf.user_id.isin(primeira)).sum()),
        # Recorte que sustenta a projeção: começou com cupom e chegou à 3ª cobrança
        "comecou_cupom_com_3a_cobranca": int(len(terceira)),
        "comecou_cupom_cupom_na_2a": int(terceira.user_id.isin(cupom_2a).sum()),
        "comecou_cupom_3a_239_90": int((terceira.v.round(2) == PRECO_CUPOM).sum()),
        "comecou_cupom_3a_299_90": int((terceira.v.round(2) == PRECO_CHEIO).sum()),
        "cupom_na_2a_e_3a_299_90": int((terceira.user_id.isin(cupom_2a) & (terceira.v.round(2) == PRECO_CHEIO)).sum()),
        "diferenca_bruta_ano_reais": round(len(sel) * dif_bruta, 2),
        "diferenca_liquida_ano_reais": round(float(sel.diferenca_liquida_ano.sum()), 2),
        "por_canal_cobranca": sel.canal_cobranca.value_counts().to_dict(),
    }
    cols = ["assinatura_id", "canal_cobranca", "inicio", "tempo_assinatura_dias", "v", "t", "n", "diferenca_liquida_ano"]
    return sel[cols].reset_index().rename(columns={"v": "ultima_cobranca", "t": "data_ultima_cobranca", "n": "ordem_cobranca_anual"}), res


PENDENCIAS = [
    # (chave no resumo, função, arquivo de saída)
    ("chargebacks", pendencia_chargeback, "chargebacks_divergentes.csv"),
    ("antes_do_cadastro", pendencia_antes_cadastro, "assinaturas_antes_cadastro.csv"),
    ("anual_influenciador", pendencia_influenciador, "anual_influenciador_239.csv"),
]


def main():
    a, u, p, e = carregar()
    SAIDA.mkdir(parents=True, exist_ok=True)
    resumo = {}
    for chave, funcao, arquivo in PENDENCIAS:
        linhas, res = funcao(a, u, p, e)
        linhas.to_csv(SAIDA / arquivo, index=False)
        resumo[chave] = res
        print(f"\n== {chave}")
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
    (SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
