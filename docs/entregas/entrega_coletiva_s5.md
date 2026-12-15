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

São 14.753 pagantes em quatro segmentos. A descrição de cada um, com os limites de leitura, está em
[personas](personas_s5.md).

A segmentação usa oito dimensões observadas, sem desfecho de saída. Silhueta próxima de 0,169: baixa separação entre grupos. A estabilidade de reamostragem é alta, sem demonstrar estabilidade longitudinal. Nomes descrevem tendências, sem substituir medidas individuais. Renovação desligada é sinal observado, não expiração ou probabilidade calibrada.

Os quatro nomes são rótulos de trabalho, sem subdivisão dos Adormecidos. A decisão do grupo sobre nomes e subdivisão está pendente ([issue 15](https://github.com/leonardomoraesmendes/vitaliza/issues/15)). Hipóteses de ação ficam para teste; nenhum contato foi realizado.

## Qualidade e valor

Todos os 14.753 pagantes são mantidos. Há 759 sem treino em 90 dias, 177 sem treino observado em 2026 e 58 alertas exploratórios de volume/duração. Nenhum desses fatos gera exclusão automática. Atividade anterior ao pagamento é possível no freemium.

No total, a proxy líquida mensal é de **R$ 405.539,32**, o custo de servir de **R$ 61.962,60** e a
contribuição equivalente de **R$ 343.576,72**. A abertura por persona está em [personas](personas_s5.md).

Proxy: última cobrança aprovada, anual /12, após taxa do método. Contribuição desconta R$ 4,20/pagante/mês. Sem estornos/chargebacks, LTV, perda garantida ou retorno causal de contato. Os recortes motivam investigação, sem ordenar uma fila operacional.

## Reprodução

Preparar o data room conforme o README, em `dados/brutos/`, sem versioná-lo. As dependências estão em `requirements.txt`, e o ambiente segue a seção "Ambiente" do README.

```sh
python -m pip install -r requirements.txt
python src/reproduzir_entrega_s5.py
```

O comando gera as bases, a análise financeira, a segmentação e os perfis, e executa os testes. Use um clone com o histórico completo para que os conferidores encontrem o commit de referência.

Para regenerar os PDFs, execute `python src/exportar_pacote_s5.py`. O PPTX é editável.

As bases individuais, amostras, textos de cadastro e relatórios de comparação ficam em `dados/`, ignorado no Git. O pacote público contém apenas documentos agregados, código e testes. Não se publica a lista de pessoas de cada segmento.
