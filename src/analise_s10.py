"""Proposta S10 sobre a preparação e personas oficiais do case V1.
Execute primeiro src/reproduzir_entrega_s5.py. Não publica dados individuais.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from math import sqrt
ROOT = Path(__file__).resolve().parents[1]
out = ROOT/'dados/saidas/s10'
perfis_out = ROOT/'dados/processados/s10'
out.mkdir(parents=True,exist_ok=True)
perfis_out.mkdir(parents=True,exist_ok=True)
repo = ROOT
from preparar_diagnostico_s5 import build_intervals, timestamps, money_cents, FEES
from modelo_renovacao_s10 import (
    FEATURES_BASE, FEATURES_RENOVACAO, ajustar_logistica, comparar_modelos,
    pontuar_logistica, renovacao_desligada,
)
raw = ROOT/'dados/brutos'
def read(name, **kw):
    return pd.read_csv(raw/(name+'.csv'), low_memory=False, **kw)
users = read('usuarios',usecols=['user_id','email'])
internal = users.loc[users.email.str.strip().str.lower().str.endswith('@vitaliza.com.br',na=False),'user_id']
events = read('eventos_assinatura')
events['ts'] = timestamps(events.data_hora)
events = events.loc[~events.user_id.isin(internal) & (events.ts < '2026-10-01')]
subs = read('assinaturas')
periods = build_intervals(subs.loc[~subs.user_id.isin(internal)],events)
usage = read('uso_mensal',usecols=['user_id','mes','atividades'])
def snapshot(day):
    t = pd.Timestamp(day)
    f = periods.loc[(periods.inicio_ts<t) & (periods.fim_ts.isna() | (periods.fim_ts>=t))].copy()
    f = f.merge(usage.loc[usage.mes==str(t.to_period('M') - 1),['user_id','atividades']],how='left',validate='one_to_one')
    f['atividades'] = f.atividades.fillna(0)
    age = (t-f.inicio_ts).dt.days
    # Proxy de proximidade do aniversário anual; não é a data contratual.
    f['anual_perto'] = (f.plano=='anual') & (age%365>=305)
    f['idade_log'] = np.log1p(age)
    f['uso_log'] = np.log1p(f.atividades)
    f['mensal'] = f.plano=='mensal'
    f['loja'] = f.canal_cobranca.isin(['app_store','google_play'])
    f['desligada'] = renovacao_desligada(f, events, t)
    f['desligada_mensal'] = f.desligada & f.mensal
    f['desligada_anual_perto'] = f.desligada & f.anual_perto
    f['desligada_anual_longe'] = f.desligada & f.plano.eq('anual') & ~f.anual_perto
    f['saiu'] = f.fim_ts.lt(t+pd.Timedelta(days=60))
    return f
train = pd.concat([snapshot(t) for t in pd.date_range('2025-03-01','2026-03-01',freq='2MS')])
w = ajustar_logistica(train, FEATURES_BASE)
w_renovacao = ajustar_logistica(train, FEATURES_RENOVACAO)

def score(f):
    return pontuar_logistica(f, FEATURES_BASE, w)

val=snapshot('2026-05-01')
cut=float(np.quantile(score(val),.80))
def evaluate(f, scores, flag):
    truth=f.saiu.to_numpy()
    tp=int((flag & truth).sum())
    pos=int(truth.sum())
    neg=len(f)-pos
    ranks=pd.Series(scores).rank().to_numpy()
    return dict(n=len(f),saidas=pos,alertas=int(flag.sum()),acertos=tp,precisao=tp/int(flag.sum()),recall=tp/pos,auc=float((ranks[truth].sum()-pos*(pos+1)/2)/(pos*neg)))

def evaluate_logistic(f):
    scores = score(f)
    return evaluate(f, scores, scores >= cut)

def comparar_ofertas(convites, contribuicao_mensal, campanha):
    desconto_por_plano = {'mensal': 35.91, 'anual': 25.00}  # Enunciado V1, seção 03.
    por_plano = {plano: int(convites.plano.eq(plano).sum()) for plano in desconto_por_plano}
    tratados = len(convites)
    if sum(por_plano.values()) != tratados:
        raise ValueError('Cada convite precisa ter um plano com custo de desconto definido')

    preparacao = 400.00
    email = 0.01
    ia = 0.02
    meses = 3
    custo_base = preparacao + tratados * (email + ia)
    desconto_integral = sum(por_plano[plano] * valor for plano, valor in desconto_por_plano.items())
    cenarios = []
    for oferta, taxas in [('desafio', (0.0,)), ('cupom', (0.0, 0.1, 1.0))]:
        efeito = campanha[oferta]['efeito']
        beneficio = tratados * efeito * contribuicao_mensal * meses
        for taxa in taxas:
            # Varia apenas o custo; resgate e resposta na coorte futura não foram observados.
            desconto = taxa * desconto_integral
            custo = custo_base + desconto
            saldo = beneficio - custo
            cenarios.append(dict(oferta=oferta, taxa_resgate=taxa, efeito_30d=efeito,
                                 beneficio=beneficio, desconto=desconto, custo=custo,
                                 saldo=saldo, roi=saldo / custo))
    return dict(tratados=tratados, tratados_por_plano=por_plano, desconto_por_plano=desconto_por_plano,
                preparo=preparacao, email_por_tratado=email, ia_por_tratado=ia, custo_base=custo_base,
                contribuicao_mensal=contribuicao_mensal, meses_adicionais=meses, cenarios=cenarios)

test_population = snapshot('2026-08-01')
test = evaluate_logistic(test_population)
# Referência binária com as mesmas informações disponíveis no início do teste.
renewal_rule = (test_population.mensal | test_population.anual_perto).to_numpy()
renewal_test = evaluate(test_population, renewal_rule.astype(int), renewal_rule)
f=snapshot('2026-10-01')
modelo = comparar_modelos(train, val, test_population, w, w_renovacao)
risco = f[['user_id', 'desligada', 'mensal', 'plano', 'anual_perto', 'atividades']].copy()
risco['score'] = pontuar_logistica(f, FEATURES_RENOVACAO, w_renovacao)
assert len(risco) == 14753 and risco.user_id.is_unique
# O piloto da versão anterior continua reproduzível até a integração da #57.
f['score']=score(f)
personas=pd.read_csv(repo/'dados/processados/s5_integracao_personas/base_valor_personas_corte.csv',usecols=['user_id','persona','liquido_equivalente_mes','contribuicao_equivalente_mes'])
f=f.merge(personas,validate='one_to_one',on='user_id')
contexto_pessoa=pd.read_csv(repo/'dados/processados/s5_integracao_personas/base_valor_personas_corte.csv',usecols=['user_id','tempo_assinatura_dias'])
f=f.merge(contexto_pessoa,on='user_id',validate='one_to_one')
assert len(f)==len(personas)==14753
camp=read('campanha_ago26')
assert len(camp)==14120 and camp.user_id.is_unique
start=pd.Timestamp('2026-08-10 10:00')
ended=periods.loc[periods.fim_ts.between(start,start+pd.Timedelta(days=30),inclusive='left'),'user_id']
camp['saiu']=camp.user_id.isin(ended)
arms=camp.groupby('grupo').saiu.agg(['sum','count','mean']).to_dict('index')
for a in arms.values():
    q=arms['controle']; a['efeito']=q['mean']-a['mean']
    se=sqrt(q['mean']*(1-q['mean'])/q['count']+a['mean']*(1-a['mean'])/a['count'])
    a['lo']=a['efeito']-1.96*se; a['hi']=a['efeito']+1.96*se
f['elegivel']=(f.score>=cut)&(f.persona=='Novatos')
target=f.loc[f.elegivel]
people=[]
for name,g in f.groupby('persona'):
    people.append(dict(nome=name,n=len(g),alertas=int((g.score>=cut).sum()),risco=g.score.mean(),contrib=g.contribuicao_equivalente_mes.mean()))
# Última cobrança aprovada antes de cada expiração da coorte que abriu setembro.
sept=snapshot('2026-09-01')
loss=sept.loc[sept.fim_ts<'2026-10-01',['user_id','fim_ts','plano']]
payments=read('pagamentos')
payments=payments.loc[payments.status.eq('aprovado')].merge(loss,on='user_id')
payments['ts']=timestamps(payments.data_hora)
payments['centavos']=money_cents(payments.valor)
last=(payments.loc[payments.ts<payments.fim_ts].sort_values(['ts','pagamento_id'])
      .drop_duplicates(['user_id','ts','centavos']).drop_duplicates('user_id',keep='last'))
assert len(last)==len(loss)==714 and last.metodo.map(FEES).notna().all()
lost_net=(last.centavos/100/np.where(last.plano=='anual',12,1)*(1-last.metodo.map(FEES))).sum()
report=dict(status='Proposta técnica sobre case V1; revisão humana e deliberação conjunta pendentes',novatos_elegiveis_90_dias_ou_mais=int(target.tempo_assinatura_dias.ge(90).sum()),novatos_elegiveis_menos_90_dias=int(target.tempo_assinatura_dias.lt(90).sum()),corte=cut,validacao=evaluate_logistic(val),teste=test,treino=len(train),campanha=arms,personas=people,elegiveis=len(target),liquido=target.liquido_equivalente_mes.mean(),contrib=target.contribuicao_equivalente_mes.mean(),coeficientes=dict(zip(('intercepto', *FEATURES_BASE),w)),perda_set=len(loss), liquido_perdido_set=float(lost_net))
report['teste_regra_vencimento'] = dict(
    data_corte='2026-08-01',
    horizonte_dias=60,
    regra='Plano mensal ou plano anual a até 60 dias do aniversário aproximado',
    **renewal_test,
)
# Chaves de demonstração sem identificação comercial.
f=f.sort_values('user_id').reset_index(drop=True)
f['perfil_id']=['V%05d'%i for i in range(1,len(f)+1)]
# Sorteio demonstrativo reproduzível. Uma implantação deve verificar elegibilidade no dia.
f['grupo']='Fora do piloto'
idx=f.index[f.elegivel].to_numpy()
f.loc[idx,'grupo']='Controle'
f.loc[np.random.default_rng(20260930).permutation(idx)[:len(idx)//2],'grupo']='Convite'
report['comparacao_ofertas'] = comparar_ofertas(f.loc[f.grupo.eq('Convite')], report['contrib'], arms)
(out / 'modelo_renovacao.json').write_text(
    json.dumps(modelo, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
risco.to_csv(perfis_out / 'risco_modelo.csv', index=False, encoding='utf-8')
(out/'resultados.json').write_text(json.dumps(report,indent=2,ensure_ascii=False), encoding="utf-8")
f[['grupo','perfil_id','persona','plano','score','atividades','tempo_assinatura_dias','elegivel']].to_csv(perfis_out/'perfis.csv',index=False,float_format='%.9f')
(perfis_out/'mapeamento_ids_RESTRITO.csv').write_text(f[['perfil_id','user_id']].to_csv(index=False), encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
