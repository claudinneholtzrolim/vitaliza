# Método e evidências — Vitaliza V1

Proposta para revisão conjunta, 10/12/2026. Referência: main oficial 24bb9f6. O case V1 foi confirmado por John; não há troca de referência pendente.

## 1. Explorar antes de agrupar

Preparação oficial preservada: exclusão de contas de teste, reconstrução do histórico, normalização de fusos e deduplicação. Os 9.383 treinos duplicados são tratados pela regra existente. Nenhum arquivo bruto foi alterado.

As tabelas de exploração descrevem candidatas e oito dimensões com ausências, zeros, percentis, caudas e correlações. Frequência e posts consideram exposição ao cadastro; ausência de treino não vira automaticamente erro. Há 759 sem treino em 90 dias, 177 sem treino observado em 2026 e 1.938 com tendência incompleta. A taxa de dias ativos é dividida por min(90, dias desde cadastro + 1).

Fontes: notebook 08; src/exploracao_assinantes_s5.py; anexos/exploracao/variaveis_antes_do_kmeans.csv, categorias_assinantes.csv, redundancias.csv e tratamentos.csv. Histogramas completos em Exploracao_visual.html.

## 2. Pessoas e limites dos segmentos

| Segmento histórico | Pessoas | Comportamento observado | Limite de interpretação |
|---|---|---|---|
| Adormecidos | 2.783 | Mediana de 2 dias ativos/90 e 36,75 dias de recência | Pouco uso não prova rejeição ao contato |
| Rotina em casa | 4.315 | 24 dias ativos/90 e 85,7% de vídeo | Vídeo não demonstra localização |
| Rua e ritmo | 4.793 | 26 dias ativos/90 e 19,2% de vídeo | Nome não prova motivação |
| Novatos | 2.862 | 38 dias de assinatura e 32,4% de frequência relativa | 492 já têm ao menos 90 dias |

K-Means de Leonardo mantido: oito dimensões, imputação registrada, log, corte p1/p99 e padronização. k=4 combina estabilidade (ARI médio 0,990) e tamanho dos grupos; não maximiza a silhueta. Silhueta 0,169 indica separação fraca. Ward na amostra de 6.000 tem ARI 0,630 contra K-Means: há concordância parcial, não validação de uma verdade única. Nomes e subdivisões precisam de deliberação real.

Fontes: src/clusterizacao_s5.py; anexos/exploracao/personas_comportamento.csv, varredura_k.csv, centros_padronizados.csv e resumo.json. Gráficos: cotovelo.svg, silhueta.svg e centros.svg.

## 3. Saída como desdobramento

Em setembro, 714 dos 14.319 pagantes iniciais expiraram (4,99%); isso difere de renovação desligada e do churn médio de referência. Última cobrança aprovada anterior à expiração, líquida e mensalizada, soma R$20.797,77: valor associado, não receita futura perdida garantida.

A regressão usa sete cortes de março/2025 a março/2026 (84.633 observações pessoa-corte), validação maio/2026 e teste agosto/2026. Entradas: mensal, loja, log de tempo do vínculo, log de atividades do mês anterior e proximidade do aniversário anual (proxy). Mesma pessoa pode aparecer em mais de um corte; não tratar as linhas como clientes independentes.

O desfecho é expiração em 60 dias; o threshold herdado é o percentil 80 da validação (20,667%). No teste: 14.032 pessoas, 1.469 saídas, 3.112 alertas e 971 acertos; precisão 31,20%, recall 66,10% e AUC 0,8718. Isso mede previsão, não resposta ao contato. Calibração, custo dos erros e deterioração temporal exigem revisão antes de uso operacional.

A regra de vencimento (mensal ou anual a até 60 dias do aniversário aproximado) cobre 99,3% das expirações no teste, com AUC 0,7724. Limitada ao mesmo volume por sorteio entre seus alertas, a regra capturaria cerca de 640 expirações em média. Os 971 acertos da regressão mostram o ganho de ordenar o risco. A janela do teste de agosto se sobrepõe à campanha de 10/08.

Fonte executável: src/analise_s10.py; notebook 09; anexos/resultados_agregados.json.

## 4. Intervenção e economia condicionais

Campanha de agosto: denominador mantém todos os 14.120 alocados. Expirações em 30 dias a partir de 10/08/2026 10h. Controle 195/3.579 (5,45%); desafio 181/3.515 (5,15%). Ganho absoluto 0,299 p.p., intervalo de Wald 95% [-0,743; 1,342] p.p. Intervalos exploratórios sem ajuste por múltiplas comparações. Conferir a alocação original e possíveis diferenças de exposição. A ausência de efeito sobre o uso não foi demonstrada.

Coorte demonstrativa: Novatos com score acima do threshold, 736 elegíveis, 75 com ao menos 90 dias. Sorteio reproduzível 368/368, sem envio. Esse público, o threshold e a oferta continuam propostas. Não presumir que todo elegível está em onboarding.

Premissas comuns: R$ 400 de preparo, R$ 0,01 de e-mail e R$ 0,02 de IA por tratado. Benefício = tratados × efeito de agosto em 30 dias × contribuição média (R$ 31,3047/mês) × três meses adicionais. Saldo = benefício menos custo, e ROI = saldo dividido pelo custo. No desafio, o equilíbrio exige 1,189 p.p. de ganho.

O cupom teve 0,840 p.p. de ganho pontual em agosto (160/3.472 expirações). No convite simulado há 365 planos mensais e 3 anuais. Somamos o desconto nominal de R$ 35,91 por mensal e R$ 25,00 por anual que resgatar a oferta. O resgate efetivo não foi medido. A mesma taxa se aplica aos dois planos, com efeito histórico fixo nesta sensibilidade de custo.

| Cenário | Custo | Saldo central | ROI |
|---|---|---|---|
| Desafio, sem desconto | R$ 411,04 | R$ -307,67 | -74,85% |
| Cupom, 0% de resgate | R$ 411,04 | R$ -120,68 | -29,36% |
| Cupom, 10% de resgate | R$ 1.729,26 | R$ -1.438,89 | -83,21% |
| Cupom, 100% de resgate | R$ 13.593,19 | R$ -13.302,83 | -97,86% |

Mesmo a hipótese de custo zero de desconto deixa o cupom com saldo negativo no efeito pontual. O modelo transporta o efeito de 30 dias e pressupõe três meses de contribuição. O custo integral de tecnologia permanece pendente.

Fontes: enunciado V1, seção 03; resultados_agregados.json; ROI_Vitaliza.xlsx (desafio); notebook 09.

## 5. Decisões e revisão humana

Anexos A/B distinguem operação técnica, evidência automatizada e aceite humano. Este PR não produz commits dos colegas nem registra conferência humana inexistente. A sugestão de revisar juntos no sábado ainda não comprova reunião ou decisões realizadas.

Permanecem: nomes/subdivisões, interpretação final, público, threshold, oferta, custos, causas de divergências de chargeback/cadastro/preço e impacto da campanha no uso. Se for preciso confirmar um requisito de avaliação com o professor, registrar pergunta e resposta reais. Ver docs/entregas/revisao_conjunta_s10.md e conferencia_sugestoes_kiril_s10.md.
