# Evidências de validação da S10

| Evidência | Resultado | Limite |
| --- | --- | --- |
| Reprodução da versão revisada no [PR #13](https://github.com/leonardomoraesmendes/vitaliza/pull/13) | Os agregados e textos coincidiram com as saídas publicadas. O executivo, o deck e o método reproduziram texto e paginação de 2, 6 e 2 páginas. | A reprodução foi feita no macOS com Python 3.14.9. A [portabilidade](https://github.com/leonardomoraesmendes/vitaliza/pull/35) tem verificação própria. |
| Artefatos históricos da S5 | Os três arquivos arquivados foram conciliados com o [registro da S5](https://github.com/leonardomoraesmendes/vitaliza/pull/11). Os dois PDFs regenerados reproduziram o conteúdo de todas as páginas. | Os arquivos históricos registram o conteúdo daquela versão. |
| Interface do app | O teste HTTP local abriu o perfil e confirmou o bloqueio do grupo controle e de perfis fora do piloto. Um identificador inválido retornou 404. | O teste cobre acesso e geração simulada. O [guia da S10](entrega_s10.md#reproduzir-e-conferir) descreve as condições do app. |
| Geração de mensagem | Uma execução local de Qwen2.5-0.5B-Instruct Q4 produziu “Então, você gostaria de experimentar um desafio guiado de treino?”. | Uma mensagem mostra o funcionamento do fluxo. A utilidade da personalização exige avaliação com mais exemplos. |

Em 12/12/2026, Claudinne registrou conferências de churn, ROI, código e evidências no [PR #12](https://github.com/leonardomoraesmendes/vitaliza/pull/12#issuecomment-7657161979). No [PR #13](https://github.com/leonardomoraesmendes/vitaliza/pull/13#issuecomment-7657735286), conferiu a preservação da S5 e a comparação do modelo, pediu os cenários de cupom e solicitou a confirmação do complemento ao notebook 08 por Leonardo.
