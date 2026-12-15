# Validação e limites da entrega S5

O recorte reúne **14.753 pagantes ativos em 30/09/2026**. O [resumo da entrega](entrega_coletiva_s5.md) reúne os achados e indica como reproduzir a análise.

| Tema | Evidência | O que limita a leitura |
| --- | --- | --- |
| Qualidade da base | As verificações mantêm os 14.753 pagantes. As regras e os filtros estão em [qualidade dos dados](qualidade_metodologia_s5.md) e em [decisões](../../decisoes.md). | Ausência de treino e divergências entre fontes exigem tratamento conforme a variável. |
| Segmentação | O K-Means separa a base em quatro grupos com oito dimensões de comportamento. O churn ficou fora do agrupamento. | A silhueta baixa indica que os limites entre grupos são pouco nítidos. A estabilidade por reamostragem mede a consistência no mesmo recorte. |
| Integração com valor | As bases de assinantes, segmentos e valor têm correspondência de um para um no corte. | A contribuição equivalente descreve a carteira. A priorização de contatos exige risco, efeito incremental e custo. |
| Motivações em texto | A classificação por palavras-chave reproduz os totais agregados apresentados nas [personas](personas_s5.md). | As categorias descrevem temas mencionados. A motivação atual de cada pessoa exige outra evidência. |

Os conferidores da S5 usam as mesmas definições de negócio. A concordância entre cálculos é uma verificação de implementação. As regras de cálculo estão na [clusterização](clusterizacao_s5.md), nas [personas](personas_s5.md) e em [valor e priorização](valor_priorizacao_s5.md).
