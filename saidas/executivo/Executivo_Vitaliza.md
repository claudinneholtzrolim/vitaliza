# Vitaliza: quem são os assinantes e o que muda

Dados até 30/09/2026.

## 1. A base no corte

**A Vitaliza tinha 14.753 assinantes pagantes em 30/09/2026, e a perda mensal piorou cerca de um ponto em 2026.** São 8.478 no plano anual e 6.275 no mensal; as contas de teste da própria empresa ficam fora. O churn mensal médio passou de 5,62% em 2025 para 6,62% de janeiro a setembro de 2026. O pico foi abril de 2026: 1.154 saídas entre 14.237 pagantes (8,11%). Em setembro, saíram 714 de 14.319 (4,99%).

![Churn mensal, jan/2025 a set/2026](graficos/01_churn_mensal.svg)

Quem não treinou no mês anterior saiu mais: 11,2% contra 4,0% entre quem fez oito treinos ou mais (2026). É uma associação, não a causa da saída; mesmo assim, uso em queda é o sinal mais claro disponível para agir cedo.

![Churn em 2026 pelo uso no mês anterior](graficos/02_churn_uso_anterior.svg)

**Os números resistem às três dúvidas de qualidade em aberto.** Há 296 chargebacks e 292 assinaturas encerradas por chargeback: 4 pessoas seguem pagando depois da contestação. Encerrá-las levaria a base a 14.749, sem mudar o faturamento histórico. As 42 assinaturas que começam antes do cadastro são todas de contas de teste, que já não contam. E os 189 anuais vindos de influenciador renovam a preço cheio, o que soma R$ 11.340 brutos por ano (R$ 10.096,92 líquidos) à projeção.

## 2. O que a exploração mostrou

**Antes de agrupar, foi preciso limpar o uso registrado.** 9.383 treinos apareciam duas vezes (relógio e cópia no app) e 1.941 cobranças aprovadas estavam duplicadas. Entre os 14.753 pagantes, 759 não treinaram nos 90 dias anteriores ao corte e 2.784 assinavam havia menos de 90 dias; por isso a frequência é medida em relação ao tempo de assinatura dentro da janela.

**Cada ajuste nas variáveis corrige uma distorção que mudaria os grupos.** Contadas em dias, as contas novas parecem menos ativas (mediana de 13 contra 22 dias ativos); medidas pelo tempo que tiveram, são mais ativas (0,32 contra 0,24 do período). Pelo mesmo motivo, a tendência de quem tem menos de 60 dias fica neutra: 88% delas sairiam positivas, contra 43% das demais. As variáveis de cauda longa passam por logaritmo (a assimetria de minutos por treino cai de 8,8 para 2,3), e os extremos são limitados nos percentis 1 e 99, sem remover ninguém.

Os chamados de suporte ficam fora do agrupamento: 96,1% dos pagantes não abriram nenhum em 90 dias. Incluídos, eles criariam um grupo só de quem abriu chamado (579 pessoas) e desmontariam os segmentos (concordância de 0,43 com os atuais). Chamado continua servindo para descrever os segmentos.

## 3. Quatro segmentos

**A carteira se divide em quatro padrões de uso: dois engajados, que se distinguem pelo meio de treino, um de quem quase não treina e um de quem acabou de chegar.**

| Segmento | Pagantes | Dias ativos em 90 (mediana) | Treinos por vídeo (mediana) | Tempo de assinatura (mediana) | Sem treino em 90 dias |
|---|---:|---:|---:|---:|---:|
| **Distantes**: treinam pouco ou nada | 2.783 (18,9%) | 2 | 17% | 338 dias | 27,3% |
| **Engajados em vídeo**: treinam cerca de duas vezes por semana, principalmente por vídeo | 4.315 (29,2%) | 24 | 86% | 334 dias | 0,0% |
| **Engajados ao ar livre**: treinam cerca de duas vezes por semana, principalmente ao ar livre | 4.793 (32,5%) | 26 | 19% | 361 dias | 0,0% |
| **Recém-chegados**: assinantes recentes | 2.862 (19,4%) | 14 | 27% | 38 dias | 0,0% |

![Pagantes e dias ativos por segmento](graficos/03_segmentos.svg)

Os grupos se repetem quase iguais quando os dados são reamostrados (concordância média de 0,99 em 1), mas as fronteiras entre eles são suaves (silhueta de 0,17). Eles descrevem tendências da carteira, não tipos fechados de pessoa; vídeo indica o meio de treino, não que a pessoa treina em casa.

**Quem são, pelo que fazem e pelo que disseram no cadastro:**

- **Distantes:** corrida e caminhada são os treinos mais comuns; 52,6% treinam mais de manhã. 91,8% estão no plano anual e a mediana de assinatura é de 338 dias. No cadastro, o tema mais citado é desempenho (31,5% das respostas com conteúdo).
- **Engajados em vídeo:** força e HIIT são os treinos mais comuns; 50,2% treinam mais no fim do dia. 51,7% estão no plano anual e a mediana de assinatura é de 334 dias. No cadastro, o tema mais citado é saúde clínica (27,0% das respostas com conteúdo).
- **Engajados ao ar livre:** corrida e caminhada são os treinos mais comuns; 51,1% treinam mais no fim do dia. 53,5% estão no plano anual e a mediana de assinatura é de 361 dias. No cadastro, o tema mais citado é desempenho (26,4% das respostas com conteúdo).
- **Recém-chegados:** corrida e caminhada são os treinos mais comuns; 48,3% treinam mais no fim do dia. 39,4% estão no plano anual e a mediana de assinatura é de 38 dias. No cadastro, o tema mais citado é desempenho (24,0% das respostas com conteúdo).

Os Recém-chegados vêm mais de influenciadores (26,7%, contra 14,2% a 15,1% nos demais), e 82,8% deles assinam há menos de 90 dias.

**A campanha de agosto mexeu pouco nesse retrato.** O grupo do desafio passou a treinar 0,31 dia a mais a cada 30 dias que o controle (IC 95%: 0,14 a 0,48) e terminou com −2,5 p.p. entre os Distantes (−4,3 a −0,6). O cupom teve −1,9 p.p. de saídas até o corte (−3,2 a −0,6). São efeitos pequenos perto das diferenças entre segmentos, então os segmentos continuam valendo.

## 4. O que cada segmento muda para a Vitaliza

> **Pendente (#24):** implicações para produto, conteúdo e comunicação em cada segmento, cada uma ligada a um número do retrato.

## 5. Churn e valor por segmento

**Os Distantes concentram a saída e a renovação desligada; os engajados concentram o valor.** Em setembro, 10,4% dos Distantes saíram, mais que o dobro da média (5,0%), e 57% dos que restaram estavam com a renovação desligada no corte. Os dois grupos engajados somam 64% da contribuição mensal.

| Segmento | Churn em setembro | Renovação desligada no corte | Contribuição por mês | Parte da contribuição |
|---|---:|---:|---:|---:|
| **Distantes** | 10,4% (302 de 2.895) | 57,5% (1.599) | R$ 51.649 | 15,0% |
| **Engajados em vídeo** | 3,7% (158 de 4.229) | 7,6% (329) | R$ 104.172 | 30,3% |
| **Engajados ao ar livre** | 3,0% (140 de 4.601) | 4,8% (228) | R$ 114.336 | 33,3% |
| **Recém-chegados** | 4,4% (114 de 2.594) | 3,3% (94) | R$ 73.419 | 21,4% |
| **Total** | 4,99% (714 de 14.319) | 15,3% (2.250) | R$ 343.577 | 100,0% |

![Churn de setembro por segmento](graficos/04_churn_segmento.svg)

O segmento de setembro usa só o comportamento até 31/08, para não classificar quem saiu pelo que fez depois. A contribuição desconta as taxas de canal e o custo de servir de R$ 4,20 por pessoa.

**Prever quem vai sair já funciona; saber o que faz a pessoa ficar ainda não.** Um modelo simples identificou 971 das 1.469 saídas de agosto e setembro com 3.112 alertas (AUC de 0,87). Mas, na campanha de agosto, a taxa de saída em 30 dias do desafio (5,15%) não se distinguiu da do controle (5,45%). Prever o risco não mostra que um contato evita a saída.

## 6. O que fazer agora

- **Acompanhar o uso como sinal de risco.** Quem treina menos sai mais, nos dois planos; o uso registrado é o sinal mais barato para agir cedo.
- **Testar antes de escalar.** A campanha de agosto mudou pouco o uso e não teve efeito claro na saída. Uma nova ação de retenção precisa de grupo de controle e de uma medida de efeito, não só de risco.

> **Pendente (#24):** ações concretas por segmento, com o dado que sustenta cada uma.
