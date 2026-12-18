# Retorno por grupo de risco

Passo 5 da issue #50, com as decisões de 16/12 registradas em `decisoes.md`. Para gerar: `python src/reproduzir_entrega_s5.py` e depois `python src/retorno_grupos_s5.py`; as tabelas ficam em `saidas/s5/retorno_grupos/`.

## Grupos de risco em 30/09/2026

| Grupo de risco | Pessoas | Contribuição mensal média |
|---|---:|---:|
| Renovação desligada, vence em breve | 705 | R$ 20,91 |
| Renovação desligada, vence depois | 1.550 | R$ 17,33 |
| Não acordar | 722 | R$ 17,41 |
| Renovação ligada, em risco | 2.071 | R$ 32,28 |
| Demais | 9.705 | R$ 22,93 |
| **Total** | **14.753** | |

As regras são as da issue #50, aplicadas nessa ordem. "Em risco" usa o modelo logístico com a renovação desligada e o limiar de 15,5%. No teste de 01/08/2026, esse modelo dá 2.640 alertas e 1.046 saídas apontadas entre 1.469.

## Retorno em um mês de operação

Fórmulas:

- **Custo** = preparação (R$ 400) + tratados × custo por pessoa do canal (e-mail R$ 0,01, WhatsApp R$ 0,40, atendimento R$ 18, IA R$ 0,02).
- **Valor de quem fica** = contribuição mensal média do grupo × 3 meses (permanência) ou × 12 meses (religação do anual).
- **Resultado** = tratados × ganho sobre o controle × (valor de quem fica − mês grátis, quando houver) − custo.
- **Empate** = custo ÷ (tratados × (valor de quem fica − mês grátis, quando houver)): o ganho mínimo, em pontos, para a ação se pagar.
- **Payback** = meses até a contribuição acumulada de quem fica por causa da ação cobrir o custo, numa única rodada. Cada ação rende só no seu horizonte: 3 meses na permanência, 12 na religação do anual.

| Ação | Grupo | Tratados | Custo | Empata com | Efeito zero | Efeito de 30 dias | Efeito de 52 dias |
|---|---|---:|---:|---:|---:|---:|---:|
| Desafio, e-mail e push | Ligada, em risco | 1.564 | R$ 447 | 0,3 p.p. | −R$ 447 | +R$ 2.795 | +R$ 6.756 |
| Convite para voltar, WhatsApp | Desligada, vence depois | 1.395 | R$ 986 | 0,3 p.p. | −R$ 986 | +R$ 1.552 | +R$ 1.552 |
| Atendimento e 1 mês grátis | Desligada, vence em breve (anual) | 150 | R$ 3.288 | 11,8 p.p. | −R$ 3.288 | −R$ 3.288 | −R$ 3.288 |
| **Total sem o cupom** | | **3.109** | **R$ 4.721** | | **−R$ 4.721** | **+R$ 1.060** | **+R$ 5.020** |
| Cupom de 30%, resgate de 10% | Ligada, em risco | 300 | R$ 1.086 | — | −R$ 1.086 | −R$ 25 | +R$ 1.172 |
| Cupom de 30%, resgate de 100% | Ligada, em risco | 300 | R$ 10.782 | — | −R$ 10.782 | −R$ 9.720 | −R$ 8.523 |

**Payback.** O desafio se paga em 0,4 mês com o efeito de 30 dias: R$ 447 de custo contra R$ 1.081 por mês de quem fica. O WhatsApp leva 4,7 meses, porque o valor da religação vem ao longo de 12 meses. O atendimento não se paga sem efeito medido. O total sem o cupom se paga em 7,0 meses com o efeito de 30 dias: nos 3 primeiros meses entram R$ 1.292 por mês (desafio e WhatsApp); depois, só os R$ 212 do WhatsApp. Com o efeito de 52 dias, se paga em 1,8 mês. Os resultados da tabela somam a contribuição de quem fica nesses mesmos horizontes, com o ganho observado em 30 ou 52 dias.

**Ganhos de agosto.** Saem do código (`saidas/s5/retorno_grupos/ganhos_agosto.csv`), sobre o controle da campanha de 10/08:

| Ação | Grupo e data dos grupos | Métrica | Ganho | Intervalo de 95% |
|---|---|---|---:|---:|
| Desafio | Ligada, em risco, 01/08 | permanência até 09/09 (30 dias) | +2,1 | −1,7 a 6,0 |
| Desafio | Ligada, em risco, 01/08 | permanência até 30/09 (52 dias) | +4,8 | −0,1 a 9,6 |
| Cupom | Ligada, em risco, 01/08 | permanência até 09/09 (30 dias) | +3,7 | −0,1 a 7,4 |
| Cupom | Ligada, em risco, 01/08 | permanência até 30/09 (52 dias) | +7,8 | 3,1 a 12,5 |
| WhatsApp (cenário) | Desligada, vence depois, 10/08 10h | religação até 30/09 com o desafio | +0,9 | −2,7 a 4,4 |

"Em risco" depende do modelo e usa os grupos de 01/08, a data do teste do modelo. Os grupos de renovação desligada não dependem do modelo e usam a situação no envio, só com eventos anteriores a ele. São recortes feitos depois do sorteio: hipóteses a testar. O WhatsApp usa o ganho de religação visto em e-mail e push (0,875 ponto), porque o canal não foi testado. O atendimento não tem efeito medido; por isso aparece só como custo.

## Teto

| Item | Valor | Limite | Uso |
|---|---:|---:|---:|
| Custo do mês sem o cupom | R$ 8.286 | R$ 40.000 | 21% |
| Custo do mês com o cupom no pior caso | R$ 19.068 | R$ 40.000 | 48% |
| Mensagens de WhatsApp | 1.395 | 1.500 | 93% |
| Atendimentos humanos | 150 | 300 | 50% |

O teto conta o mês grátis de todos os 150 atendidos (R$ 3.750), e não só de quem religar, como decidido na #50.

## Taxa de alerta por sexo, idade e região

| Perfil | Pagantes no corte | Alerta no corte | Saída em 60 dias no teste | Saídas capturadas no teste (intervalo de 95%) |
|---|---:|---:|---:|---:|
| Feminino | 7.348 | 18,9% | 10,4% | 70,7% (67,3 a 73,9) |
| Masculino | 6.705 | 18,7% | 10,5% | 71,2% (67,7 a 74,5) |
| Sexo sem resposta | 700 | 19,0% | 10,3% | 76,5% (65,1 a 85,0) |
| Até 29 anos | 448 | 17,4% | 11,3% | 80,0% (67,0 a 88,8) |
| 30 a 39 | 3.108 | 19,7% | 11,0% | 71,3% (66,1 a 75,9) |
| 40 a 49 | 4.787 | 19,0% | 10,4% | 69,3% (65,0 a 73,2) |
| 50 a 59 | 3.397 | 18,5% | 10,0% | 71,5% (66,3 a 76,2) |
| 60 ou mais | 2.116 | 18,1% | 10,5% | 71,0% (64,5 a 76,7) |
| Sem data de nascimento | 764 | 19,4% | 10,8% | 79,5% (69,2 a 87,0) |
| Idade fora de 14 a 90 anos | 133 | 15,0% | 8,1% | 50,0% (23,7 a 76,3) |
| Nordeste | 1.297 | 18,5% | 10,3% | 71,7% (63,3 a 78,8) |
| Centro-Oeste | 1.207 | 17,6% | 11,5% | 67,6% (59,4 a 74,9) |
| Sudeste | 9.982 | 19,0% | 10,4% | 71,2% (68,3 a 74,0) |
| Sul | 2.267 | 19,0% | 10,2% | 73,1% (66,8 a 78,5) |

O alerta fica entre 17,4% e 19,7% em todos os perfis de tamanho razoável. A parcela de saídas capturadas vai de 67,6% a 80,0%, e os intervalos se sobrepõem. O modelo não usa sexo, idade nem região, e o alerta não se concentra em nenhum desses grupos. Não há pagantes da região Norte na base. As 133 idades fora de 14 a 90 anos (ano de nascimento 1900 ou 2031, decisão de 07/11) ficam numa linha própria; são poucas pessoas, e por isso o intervalo é largo.

## Notas

- **Atendimento:** o custo é R$ 3.288: R$ 400 + 150 × R$ 18,02, mais o mês grátis esperado de quem religaria sem contato (150 × 4,9% × R$ 25 ≈ R$ 185). Os 4,9% são 7 dos 142 anuais do controle de agosto que estavam com a renovação desligada e a até 60 dias do aniversário. O atendimento é só para anuais, por isso a base são os anuais. No teto, o mês grátis conta para todos os atendidos.
- Os ganhos de agosto ficam como hipóteses; o WhatsApp é cenário, porque o ganho de 0,875 ponto tem intervalo de −2,7 a 4,4.
- Quando o arquivo de grupos do passo 4 existir, as contagens passam a vir dele.
