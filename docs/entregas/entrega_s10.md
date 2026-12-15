# Entrega S10 — proposta sobre o case V1

A S10 usa o [enunciado V1](../enunciado.md) e o retrato de 14.753 pagantes ativos em 30/09/2026. A análise compara formas de prever a saída e simula o resultado econômico de diferentes ofertas. A escolha do público e da intervenção segue [pendente](revisao_conjunta_s10.md).

## Leitura

- [Executivo de duas páginas](../../saidas/s10/Executivo_Vitaliza.pdf): achados sobre os assinantes e implicações condicionais.
- [Deck de seis slides](../../saidas/s10/Board_Vitaliza.pdf) e [HTML com notas](../../saidas/s10/Board_Vitaliza.html).
- [Método e comparação de ofertas](../../saidas/s10/anexos/Metodo_e_evidencias.pdf), [planilha de ROI do desafio](../../saidas/s10/anexos/ROI_Vitaliza.xlsx) e [agregados](../../saidas/s10/anexos/resultados_agregados.json).
- [Histogramas](../../saidas/s10/anexos/exploracao/Exploracao_visual.html), [cotovelo](../../saidas/s10/anexos/exploracao/cotovelo.svg), [silhueta](../../saidas/s10/anexos/exploracao/silhueta.svg) e [centros](../../saidas/s10/anexos/exploracao/centros.svg).
- [Evidências de validação](validacao_tecnica_s10.md) e [decisões pendentes](revisao_conjunta_s10.md).
- [Referências das sugestões de Kiril](conferencia_sugestoes_kiril_s10.md), [Anexo A](anexo_a_decisoes_s10.md) e [Anexo B](anexo_b_ia_s10.md).

## Reproduzir e conferir

Seguir o README para instalar requirements.txt e obter os originais autorizados. Executar `python src/reproduzir_entrega_s10.py`; isso refaz as frentes da S5, os testes, a análise S10 e os documentos. Os notebooks 08 e 09 apresentam o raciocínio e são publicados sem saídas, conforme AGENTS.md. Tabelas e gráficos agregados são publicados separadamente. Dados individuais e o mapeamento dos códigos do aplicativo ficam em dados/, fora do Git.

Execute `python app/app_vitaliza.py` para abrir o app com os perfis gerados. A API local usa `VITALIZA_LLM_URL` e `VITALIZA_LLM_MODELO`. O app gera rascunhos para o grupo Convite a partir de persona, risco, uso e tempo de assinatura. O texto deve omitir o score e evitar promessas de resultado.

## Comparação com a regra de vencimento

No teste de 01/08/2026, foram avaliadas as mesmas 14.032 pessoas, com 1.469 expirações em 60 dias. A regra sinaliza todo plano mensal e todo plano anual a até 60 dias do aniversário aproximado.

| Método | Alertas | Expirações entre os alertas | Precisão | Recall | AUC ROC |
|---|---:|---:|---:|---:|---:|
| Regra de vencimento | 7.092 | 1.459 | 20,57% | 99,32% | 0,7724 |
| Regressão logística, limiar de 20,67% | 3.112 | 971 | 31,20% | 66,10% | 0,8718 |

A regressão ordenou melhor o risco pela AUC. No limiar atual, concentrou mais expirações por alerta e cobriu uma parcela menor das 1.469 expirações. Para igualar o volume, um sorteio uniforme de 3.112 entre os 7.092 alertas empatados da regra capturaria em média cerca de 640 expirações (3.112 × 1.459 ÷ 7.092), ante as 971 da regressão. Essa comparação mede previsão. A escolha de contato ainda exige avaliar o valor esperado da intervenção. A janela de desfecho se sobrepõe à campanha de 10/08, então as métricas descrevem a população sob as condições observadas no período. [Resultados agregados](../../saidas/s10/anexos/resultados_agregados.json)

A regra de vencimento abrangeu quase todas as expirações. O modelo ajuda a ordenar o risco quando há capacidade para contatar apenas parte da base. Para os anuais, o aniversário aproxima a data de renovação.

Os 736 alertas em Distantes e os 736 em Recém-chegados são uma coincidência de contagem. A recontagem dos 14.753 perfis distintos, pelo mesmo limiar, produziu 736 de 2.783 Distantes (26,4%) e 736 de 2.862 Recém-chegados (25,7%). A regra do piloto aplica o filtro de persona Recém-chegados depois do limiar.

## Limites materiais

A silhueta baixa impede tratar os segmentos como tipos naturais de pessoas. Dos 736 elegíveis herdados, 75 já têm pelo menos 90 dias. Previsão de saída, resposta ao contato e valor financeiro são medidas distintas. Efeito de agosto em outra coorte, custos e horizonte de três meses continuam hipóteses. Comparações adicionais de modelos, calibração e ganho de texto/imagem não estão demonstrados por este complemento.

O método compara desafio e cupom nos mesmos 368 convites simulados. Para o cupom, o desconto do V1 entra conforme o plano. Variamos a taxa de resgate em 0%, 10% e 100% mantendo o efeito pontual de agosto fixo. A taxa real de resgate não foi observada, e os intervalos dos braços tratados incluem zero. As contas supõem três meses adicionais de contribuição. [Método e cenários](../../saidas/s10/anexos/Metodo_e_evidencias.md)
