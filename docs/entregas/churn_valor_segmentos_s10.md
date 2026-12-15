# Churn e valor por segmento

Complemento da [frente de valor](valor_priorizacao_s5.md) e dos
[retratos comportamentais](personas_s5.md), referente à [issue #27](https://github.com/leonardomoraesmendes/vitaliza/issues/27).

## Duas populações diferentes

Os segmentos descrevem os 14.753 pagantes no corte de 30/09/2026.
O churn de setembro tem outro denominador: 714 expirações entre 14.319
pagantes no início do mês, ou 4,99%. São referências da preparação oficial;
a execução local deve reproduzi-las antes de gerar os resultados.

A renovação desligada, a contribuição da carteira e a taxa histórica de
churn medem fatos distintos. Unir os segmentos do corte ao painel de setembro
não permite distribuir corretamente o churn entre os quatro grupos. Quem saiu
pode não ter segmento no corte, e quem saiu e voltou pode estar nos dois retratos.
Além disso, a segmentação atual usa o comportamento de setembro.

## Complemento executável

Com o data room no computador, primeiro execute a preparação, a frente financeira
e a clusterização descritas no README. O complemento usa as três saídas dessas etapas
e dispensa a reprodução histórica das personas:

```sh
python src/preparar_diagnostico_s5.py
python src/valor_priorizacao_s5.py
python src/clusterizacao_s5.py --k 4
python src/churn_valor_segmentos_s10.py
```

Em `dados/saidas/s5_churn_valor/` serão gerados:

| Arquivo | Conteúdo |
| --- | --- |
| `valor_renovacao_por_segmento.csv` | População, renovação desligada, líquido, custo e contribuição por grupo |
| `conciliacao_churn_setembro.csv` | Coorte inicial, expirações e cobertura dos rótulos no corte |
| `renovacao_desligada.svg` | Renovação desligada por segmento, em percentual |
| `participacao_contribuicao.svg` | Participação de cada segmento na contribuição mensal |
| `Churn_valor_segmentos.md` | Tabela, um parágrafo por segmento e limite da leitura do churn |
| `validacao.json` | Conciliações e integridade das entradas locais |

O programa interrompe a geração se os tamanhos, a proxy líquida ou o churn
global divergirem das referências. Também rejeita chaves repetidas, cobertura
incompleta e divergências entre o valor e a segmentação. Não estima ROI nem
recomenda contato a partir apenas do risco ou da contribuição.

## Condição para fechar a análise

A validação com o data room permanece pendente. Os testes sintéticos verificam
as regras de conciliação e os casos de saída e retorno, sem conferir resultados
da Vitaliza.

O churn por segmento fica sem preenchimento até existir uma segmentação de toda
a coorte inicial construída com informações anteriores a setembro. Essa extensão
exige documentar a correspondência dos grupos históricos com os retratos atuais.
Não substituir o campo por score médio, renovação desligada ou taxa calculada
somente sobre quem permaneceu na carteira final.
