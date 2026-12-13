# Vitaliza — entrega parcial da semana 5

Grupo 01. Corte analítico: **30/09/2026**, limite exclusivo de dados temporais **01/10/2026, Brasília**. A Vitaliza e sua base são fictícias, conforme o enunciado.

## Materiais para leitura

- [Apresentação executiva, três slides](../../saidas/s5/Vitaliza_S5_Executivo_v2.pptx).
- [Relatório executivo, cinco páginas](../../saidas/s5/Vitaliza_S5_Relatorio_Executivo.pdf).
- [Quatro cartões de persona](../../saidas/s5/Vitaliza_S5_Cartoes_Personas.pdf).
- [Segmentação](clusterizacao_s5.md), [qualidade dos dados](qualidade_metodologia_s5.md), [valor e priorização](valor_priorizacao_s5.md) e [validação e limites](revisao_final_s5.md).

## Diagnóstico

A base fecha com 14.753 pagantes. Em janeiro–setembro, o churn agregado passa de 5,61% em 2025 para 6,61% em 2026. O mensal passa de 9,14% para 10,86%; o anual, de 2,45% para 3,32%. A maior participação do anual atenua a alta, em vez de explicá-la. As taxas comparáveis são perdas / exposições usuário-mês. Não são taxas de pessoas distintas durante todo o período.

Baixo uso anterior se associa a maior saída posterior. Reajuste de preço e problemas de produto motivam hipóteses adicionais. As análises não identificam uma causa isolada nem comprovam que estimular treino reduzirá churn. BI e detalhe dos treinos continuam identificados separadamente devido às diferenças de registro.

## Segmentos e personas

| Persona de trabalho | Segmento | Pessoas | % da base | Renovação desligada |
|---|---|---:|---:|---:|
| Adormecidos | Distantes | 2.783 | 18,9% | 57,5% |
| Rotina em casa | Engajados em casa | 4.315 | 29,2% | 7,6% |
| Rua e ritmo | Engajados ao ar livre | 4.793 | 32,5% | 4,8% |
| Novatos | Recém-chegados | 2.862 | 19,4% | 3,3% |
| Total | | **14.753** | **100,0%** | |

A segmentação usa oito dimensões observadas, sem desfecho de saída. Silhueta próxima de 0,169: baixa separação entre grupos. A estabilidade de reamostragem é alta, sem demonstrar estabilidade longitudinal. Nomes descrevem tendências, sem substituir medidas individuais. Vídeo não comprova localização; 492 Novatos têm 90 dias ou mais de assinatura. Renovação desligada é sinal observado, não expiração ou probabilidade calibrada.

Por delegação expressa de John para revisar e resolver a S5, os quatro nomes são adotados como rótulos de trabalho e não há subdivisão adicional de Adormecidos nesta entrega. Hipóteses de ação ficam para teste; nenhum contato foi realizado. A decisão não atribui uma assinatura autoral adicional aos colegas.

## Qualidade e valor

Todos os 14.753 pagantes são mantidos. Há 759 sem treino em 90 dias, 177 sem treino observado em 2026 e 58 alertas exploratórios de volume/duração. Nenhum desses fatos gera exclusão automática. Atividade anterior ao pagamento é possível no freemium.

| Persona | Proxy líquida mensal | Custo de servir mensal | Contribuição equivalente mensal |
|---|---:|---:|---:|
| Adormecidos | R$ 63.337,65 | R$ 11.688,60 | R$ 51.649,05 |
| Rotina em casa | R$ 122.295,46 | R$ 18.123,00 | R$ 104.172,46 |
| Rua e ritmo | R$ 134.466,95 | R$ 20.130,60 | R$ 114.336,35 |
| Novatos | R$ 85.439,26 | R$ 12.020,40 | R$ 73.418,86 |
| Total | **R$ 405.539,32** | **R$ 61.962,60** | **R$ 343.576,72** |

Proxy: última cobrança aprovada, anual /12, após taxa do método. Contribuição desconta R$ 4,20/pagante/mês. Sem estornos/chargebacks, LTV, perda garantida ou retorno causal de contato. Rua e ritmo concentra valor total; Adormecidos concentra renovação desligada. Os recortes motivam investigação, sem ordenar uma fila operacional.

## Reprodução

Preparar o data room conforme o README, em `dados/brutos/`, sem versioná-lo. As dependências estão em `requirements.txt`, e o ambiente segue a seção "Ambiente" do README.

```sh
python -m pip install -r requirements.txt
python src/reproduzir_entrega_s5.py
```

O comando gera as bases, a análise financeira, a segmentação e os perfis, e executa os testes. Use um clone com o histórico completo para que os conferidores encontrem o commit de referência.

Para regenerar os PDFs, execute `python src/exportar_pacote_s5.py`. O PPTX é editável.

As bases individuais, amostras, textos de cadastro e relatórios de comparação ficam em `dados/`, ignorado no Git. O pacote público contém apenas documentos agregados, código e testes. Não se publica a lista de pessoas de cada segmento.
