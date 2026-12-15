# Churn e valor por segmento

Complemento da [frente de valor](valor_priorizacao_s5.md) e dos
[retratos comportamentais](personas_s5.md), referente à [issue #27](https://github.com/leonardomoraesmendes/vitaliza/issues/27).

## Duas populações diferentes

O churn de setembro foi de **4,99%** (714 expirações entre 14.319 pagantes).
O denominador é a coorte ativa em 01/09. A renovação desligada e a contribuição
equivalente descrevem os 14.753 pagantes no corte de 30/09, com renovação
observada no retrato de 01/10.

| Segmento pela informação até 31/08 | Pagantes em 01/09 | Expirações | Churn |
| --- | ---: | ---: | ---: |
| Distantes | 2.895 | 302 | 10,43% |
| Engajados em vídeo | 4.229 | 158 | 3,74% |
| Engajados ao ar livre | 4.601 | 140 | 3,04% |
| Recém-chegados | 2.594 | 114 | 4,39% |
| **Total** | **14.319** | **714** | **4,99%** |

No fim do mês, 2.250 pagantes estavam com a renovação desligada, incluindo
1.599 Distantes. A contribuição mensal equivalente da carteira foi de
**R$ 343.576,72**, após taxas e custo de servir. Os dados descrevem a carteira
e o churn observado. O retorno de um contato depende do seu efeito incremental.

## Como o segmento histórico foi reconstruído

1. A coorte inicial vem do painel de assinaturas, reconstruído com eventos, sem
   contas de teste. O tempo de assinatura é o do período vigente na abertura.
2. As oito variáveis da segmentação original são recalculadas para a abertura.
   Treinos, posts e novos seguidores entram até 31/08, em Brasília. O horário
   Garmin é corrigido antes do corte, e a deduplicação só usa treinos que já
   estavam no período. A recência de quem ainda não tinha treino observado em
   2026 usa 243 dias, o limite da cobertura até a abertura.
3. O K-means de quatro grupos é ajustado na coorte inicial com o mesmo método de
   preparação e escala. Treinos, atividade social e tempo de assinatura entram
   no agrupamento. Plano, renovação, valor e expiração ficam para a leitura dos
   resultados. As expirações entram após a atribuição dos segmentos.
4. Os nomes seguem os perfis do [registro de decisões](../../decisoes.md#nomes-dos-segmentos-15--13122026).
   Primeiro vem a menor frequência mediana de treino (Distantes), depois a maior
   proporção mediana de vídeo entre os restantes (Engajados em vídeo). Entre os
   dois restantes, o menor tempo mediano de assinatura identifica os
   Recém-chegados. O quarto grupo corresponde aos Engajados ao ar livre.
   A mesma regra recupera os quatro rótulos publicados na carteira final.

Na reconstrução de 01/09, as medianas de frequência dos Distantes e da proporção de vídeo dos
Engajados em vídeo foram 2,2% e 85,7%, respectivamente. Os Recém-chegados tinham
38 dias de assinatura, ante 358 no grupo ao ar livre, cujo vídeo representava
19,2% dos treinos na mediana. Entre os 13.605 pagantes presentes nas duas datas,
11.536 (84,8%) mantiveram o nome do segmento. A matriz de correspondência inclui
quem saiu da carteira e permite conferir as mudanças de grupo.

## Complemento executável

Com o data room no computador, execute a preparação, a frente financeira,
a clusterização e o complemento:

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
| `churn_setembro_por_segmento.csv` | Pagantes iniciais, expirações e taxa por segmento reconstruído |
| `conciliacao_churn_setembro.csv` | Ponte entre a coorte inicial e a carteira final |
| `perfil_historico.csv`, `correspondencia_setembro.csv` | Evidências dos perfis históricos e matriz de transição |
| `churn_setembro.svg` | Churn por segmento |
| `renovacao_desligada.svg` | Renovação desligada por segmento, em percentual |
| `participacao_contribuicao.svg` | Participação de cada segmento na contribuição mensal |
| `Churn_valor_segmentos.md` | Tabela e interpretação dos indicadores por segmento |
| `validacao.json` | Filtros, tratamentos e conciliação das entradas locais |

O programa verifica os tamanhos, a proxy líquida e o churn global antes de gravar
as saídas agregadas. O cruzamento de valor e segmento exige chaves únicas e
cobertura da carteira inteira. A coorte histórica exige um segmento para cada
pagante inicial, inclusive para quem expira durante o mês.
