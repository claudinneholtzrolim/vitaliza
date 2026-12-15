# Valor e priorização da S5

A análise estima o valor mensal equivalente da carteira de **14.753 pagantes ativos em 30/09/2026**. A proxy usa a última cobrança aprovada, desconta a taxa do método de pagamento e divide as cobranças anuais por 12. Para estimar a contribuição equivalente, desconta R$ 4,20 por pagante ao mês.

| Medida mensal | Valor |
| --- | ---: |
| Proxy líquida | R$ 405.539,32 |
| Custo de servir | R$ 61.962,60 |
| Contribuição equivalente | R$ 343.576,72 |

A base financeira tem uma linha por pagante. A integração com os segmentos cobre toda a base, com correspondência de um para um. A abertura dos valores e a leitura comportamental ficam no [documento de personas](personas_s5.md).

## Uso na priorização

As tabelas por plano, canal e engajamento descrevem a carteira. Os cenários de equilíbrio mostram quanto um contato ou uma oferta precisaria aumentar a retenção para cobrir seus custos. A decisão de priorização individual depende da elegibilidade, do risco, do efeito incremental estimado, do custo real da geração de mensagens e da capacidade do CRM. O experimento de agosto testou push e e-mail. O efeito de WhatsApp ou atendimento de CS requer evidência específica.

## Reprodução

Com o data room e o ambiente configurados conforme o [README](../../README.md), execute na raiz do repositório:

```sh
python src/preparar_diagnostico_s5.py
python src/valor_priorizacao_s5.py
python -m unittest discover -s tests -v
```

Para juntar valor e personas, gere primeiro os segmentos conforme a [clusterização](clusterizacao_s5.md) e os perfis conforme as [personas](personas_s5.md). Em seguida, execute:

```sh
python src/complementar_entregas_personas_s5.py
python src/exportar_valor_s5.py
```

| Artefato local | Conteúdo |
| --- | --- |
| `dados/saidas/s5_valor_priorizacao/John_Valor_Priorizacao_S5.md` e PDF | Relatório financeiro |
| `dados/saidas/s5_valor_priorizacao/sintese_para_relatorio.md` | Síntese financeira |
| `dados/saidas/s5_valor_priorizacao/valor_por_plano_canal.csv` e `valor_por_plano_engajamento.csv` | Valores por plano, canal e engajamento |
| `dados/saidas/s5_valor_priorizacao/cenarios_equilibrio.csv` e `capacidade_orcamento.csv` | Cenários e restrições do CRM |
| `dados/saidas/s5_valor_priorizacao/filtros.csv` e `qualidade_financeira.csv` | Filtros e conciliação |
| `dados/processados/s5_valor_priorizacao/base_valor_corte.csv` | Base financeira no corte |
| `dados/processados/s5_integracao_personas/base_valor_personas_corte.csv` | Base integrada por pagante |

Os arquivos em `dados/` são locais. Os critérios estão em [decisões](../../decisoes.md), e os [testes de valor](../../tests/test_valor_priorizacao_s5.py) verificam os cálculos.
