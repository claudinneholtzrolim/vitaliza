# Retorno por grupo de risco

Proposta da issue #50, ainda sem decisão do grupo. Gerado por `python src/retorno_grupos_s5.py`; as tabelas estão em `saidas/s5/retorno_grupos/`.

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
- **Empate** = custo ÷ (tratados × (valor de quem fica − mês grátis, quando houver)): o ganho mínimo, em pontos, para a ação se pagar. No atendimento, R$ 210,57 − R$ 25 = R$ 185,57 por anual que religa, por isso 11,6 pontos.

| Ação | Grupo | Tratados | Custo | Empata com | Efeito zero | Efeito de 30 dias | Efeito de 52 dias |
|---|---|---:|---:|---:|---:|---:|---:|
| Desafio, e-mail e push | Ligada, em risco | 1.564 | R$ 447 | 0,3 p.p. | −R$ 447 | +R$ 3.037 | +R$ 6.824 |
| Convite para voltar, WhatsApp | Desligada, vence depois | 1.395 | R$ 986 | 0,3 p.p. | −R$ 986 | +R$ 1.552 | +R$ 1.552 |
| Atendimento e 1 mês grátis | Desligada, vence em breve (anual) | 150 | R$ 3.242 | 11,6 p.p. | −R$ 3.242 | −R$ 3.242 | −R$ 3.242 |
| Cupom de 30%, resgate de 10% | Ligada, em risco | 300 | R$ 1.086 | — | −R$ 1.086 | +R$ 18 | +R$ 1.209 |
| Cupom de 30%, resgate de 100% | Ligada, em risco | 300 | R$ 10.782 | — | −R$ 10.782 | −R$ 9.678 | −R$ 8.487 |

Os ganhos são os da campanha de agosto, com os grupos de risco montados em 01/08/2026, a mesma data do teste do modelo (decisão da #50): 2,3 pontos para o desafio e 3,8 para o cupom em 30 dias. Com os grupos de 10/08, só com informação anterior ao envio, seriam 3,7 e 5,1. São recortes feitos depois do sorteio: hipóteses a testar. O WhatsApp usa o ganho de religação visto em e-mail e push (0,9 ponto), porque o canal não foi testado. O atendimento não tem efeito medido; por isso aparece só como custo.

## Teto

| Item | Valor | Limite | Uso |
|---|---:|---:|---:|
| Custo do mês sem o cupom | R$ 8.286 | R$ 40.000 | 21% |
| Custo do mês com o cupom no pior caso | R$ 19.068 | R$ 40.000 | 48% |

O teto conta o mês grátis de todos os 150 atendidos (R$ 3.750), e não só de quem religar, como decidido na #50.
| Mensagens de WhatsApp | 1.395 | 1.500 | 93% |
| Atendimentos humanos | 150 | 300 | 50% |

## Taxa de alerta por sexo, idade e região

| Perfil | Pagantes no corte | Alerta no corte | Saída em 60 dias no teste | Saídas capturadas no teste |
|---|---:|---:|---:|---:|
| Feminino | 7.348 | 18,9% | 10,4% | 70,7% |
| Masculino | 6.705 | 18,7% | 10,5% | 71,2% |
| Sem resposta | 700 | 19,0% | 10,3% | 76,5% |
| Até 29 anos | 448 | 17,4% | 11,3% | 80,0% |
| 30 a 39 | 3.108 | 19,7% | 11,0% | 71,3% |
| 40 a 49 | 4.787 | 19,0% | 10,4% | 69,3% |
| 50 a 59 | 3.397 | 18,5% | 10,0% | 71,5% |
| 60 ou mais | 2.202 | 17,9% | 10,5% | 69,9% |
| Sem data de nascimento | 811 | 19,1% | 10,3% | 79,7% |
| Nordeste | 1.297 | 18,5% | 10,3% | 71,7% |
| Centro-Oeste | 1.207 | 17,6% | 11,5% | 67,6% |
| Sudeste | 9.982 | 19,0% | 10,4% | 71,2% |
| Sul | 2.267 | 19,0% | 10,2% | 73,1% |

O alerta fica entre 17,4% e 19,7% em todos os perfis, e o modelo captura parcela parecida das saídas em cada um. O modelo não usa sexo, idade nem região, e o alerta não se concentra em nenhum desses grupos. Não há pagantes da região Norte na base. A faixa até 29 anos e quem não informou a data são grupos pequenos; neles a diferença de saídas capturadas é ruído.

## Notas

- **Atendimento:** o custo é R$ 3.242: R$ 400 + 150 × R$ 18,02, mais o mês grátis esperado de quem religaria sem contato (150 × 3,7% × R$ 25 ≈ R$ 139; 7 de 189 no controle de agosto). No teto, o mês grátis conta para todos os atendidos.
- Os ganhos de agosto ficam como hipóteses; o WhatsApp é cenário, porque o ganho de 0,9 ponto tem intervalo de −2,7 a 4,4.
- Quando o arquivo de grupos do passo 4 existir, as contagens passam a vir dele.
