# A campanha de 10/08 e os segmentos

**Sim, a campanha mudou o uso, mas pouco.** O grupo desafio passou a treinar mais que o controle depois de 10/08: +0,32 dia ativo a cada 30 dias (IC 95%: +0,14 a +0,49) e +18 minutos (+6 a +30). Cupom e conteúdo subiram cerca de +0,2 dia ativo, com treinos e minutos sem diferença distinguível de zero. A proporção de vídeo não mudou em nenhum grupo. Entre os pagantes no corte, a distribuição dos segmentos difere entre os grupos (qui-quadrado 17,1, 9 g.l., p = 0,047): o desafio tem 2,5 p.p. a menos no segmento 0, o menos ativo (IC 95%: −4,3 a −0,6). O cupom tem 1,9 p.p. a menos de sorteados que deixaram de pagar até o corte (−3,2 a −0,6). O efeito existe dentro da janela de 90 dias que alimenta o K-Means, mas é pequeno perto das diferenças entre segmentos, então os segmentos continuam descrevendo a carteira. Com 15 comparações por tabela, cerca de uma pode cruzar o zero por acaso; o achado mais robusto é o do desafio, que aparece nas quatro variáveis de volume.

## Ponte de linhas

| Etapa | Linhas |
|---|---:|
| Sorteados em `campanha_ago26.csv` | 14.120 |
| Com segmento (pagantes no corte) | 12.862 |
| Sem segmento (deixaram de pagar até o corte) | 1.258 |

Grupos: controle 3.579, desafio 3.515, cupom 3.472, conteúdo 3.554 (soma 14.120). Todos são comparados pela alocação original; quem deixou de pagar continua no seu grupo, com o uso que teve.

## Uso por grupo, antes e depois de 10/08

Média por sorteado, por 30 dias. Antes = 03/07 a 09/08 (38 dias); depois = 10/08 a 30/09 (52 dias). Treinos de `atividades.parquet` com as regras do `decisoes.md` (Garmin −3h, sem cópias do app, duração positiva); sessões do app de `uso_mensal.csv`, julho contra setembro.

| Variável | Controle | Desafio | Cupom | Conteúdo |
|---|---:|---:|---:|---:|
| Treinos, antes → depois | 8,18 → 8,40 | 8,13 → 8,69 | 8,15 → 8,56 | 8,13 → 8,55 |
| Minutos, antes → depois | 382 → 391 | 380 → 407 | 381 → 398 | 377 → 395 |
| Dias ativos, antes → depois | 6,67 → 6,71 | 6,63 → 7,00 | 6,64 → 6,90 | 6,64 → 6,89 |
| Proporção de vídeo, antes → depois | 0,46 → 0,46 | 0,47 → 0,46 | 0,46 → 0,45 | 0,46 → 0,46 |
| Sessões do app, jul → set | 8,16 → 8,33 | 8,00 → 8,53 | 8,07 → 8,42 | 7,98 → 8,16 |

Antes da campanha, os quatro grupos têm o mesmo uso, como esperado num sorteio.

**Efeito contra o controle** (mudança do grupo − mudança do controle; IC 95% por bootstrap, 1.000 reamostragens):

| Variável | Desafio | Cupom | Conteúdo |
|---|---|---|---|
| Treinos | +0,34 (+0,12 a +0,56) | +0,20 (−0,04 a +0,43) | +0,20 (−0,04 a +0,43) |
| Minutos | +18,2 (+6,5 a +29,9) | +8,2 (−2,8 a +19,7) | +9,5 (−3,6 a +22,4) |
| Dias ativos | +0,32 (+0,14 a +0,49) | +0,21 (+0,06 a +0,36) | +0,20 (+0,01 a +0,38) |
| Proporção de vídeo | 0,00 (−0,01 a +0,01) | 0,00 (−0,01 a +0,01) | 0,00 (−0,01 a +0,01) |
| Sessões do app | +0,36 (+0,05 a +0,65) | +0,19 (−0,12 a +0,50) | +0,01 (−0,31 a +0,31) |

## Segmentos por grupo

Segmentos numerados como no código (`clusterizacao_s5.py --k 4`; 0 é o menos ativo). Percentual sobre os sorteados de cada grupo.

| Situação no corte | Controle | Desafio | Cupom | Conteúdo |
|---|---:|---:|---:|---:|
| Segmento 0 | 20,8% (743) | 18,3% (643) | 20,1% (698) | 19,0% (675) |
| Segmento 1 | 29,6% (1.061) | 31,3% (1.100) | 29,4% (1.020) | 30,1% (1.071) |
| Segmento 2 | 32,7% (1.171) | 33,9% (1.191) | 35,0% (1.215) | 33,1% (1.178) |
| Segmento 3 | 7,0% (252) | 7,8% (275) | 7,6% (264) | 8,6% (305) |
| Sem segmento (saiu) | 9,8% (352) | 8,7% (306) | 7,9% (275) | 9,1% (325) |

**Diferença contra o controle, em p.p. (IC 95%):**

| Situação | Desafio | Cupom | Conteúdo |
|---|---|---|---|
| Segmento 0 | −2,5 (−4,3 a −0,6) | −0,7 (−2,5 a +1,2) | −1,8 (−3,6 a +0,1) |
| Segmento 1 | +1,6 (−0,5 a +3,8) | −0,3 (−2,4 a +1,9) | +0,5 (−1,6 a +2,6) |
| Segmento 2 | +1,2 (−1,0 a +3,4) | +2,3 (+0,1 a +4,5) | +0,4 (−1,8 a +2,6) |
| Segmento 3 | +0,8 (−0,4 a +2,0) | +0,6 (−0,7 a +1,8) | +1,5 (+0,3 a +2,8) |
| Sem segmento (saiu) | −1,1 (−2,5 a +0,2) | −1,9 (−3,2 a −0,6) | −0,7 (−2,1 a +0,7) |

Qui-quadrado entre os quatro segmentos, só pagantes: 17,1 (9 g.l., p = 0,047). Incluindo quem saiu: 25,5 (12 g.l., p = 0,013).

## Reprodução

```sh
.venv/bin/python src/preparar_diagnostico_s5.py
.venv/bin/python src/clusterizacao_s5.py --k 4
.venv/bin/python src/campanha_segmentos_s5.py
```
