# Vitaliza — Grupo 01

Case do Módulo 2 (Inteli). Análise de assinaturas e pagamentos da Vitaliza.

## Estrutura

| Pasta | Conteúdo | Regra |
|---|---|---|
| `docs/` | Enunciado e dicionário de dados: PDFs oficiais e versões `.md` (`enunciado.md`, `dicionario_dados.md`) | Ler os `.md` antes de qualquer análise; em caso de dúvida, o PDF prevalece |
| `dados/brutos/` | Os 12 arquivos originais e `heatmaps_90d/` | **Só leitura. Nunca editar, sobrescrever ou apagar.** |
| `dados/processados/` | Tabelas intermediárias do grupo | Sempre geradas por código em `src/` ou `notebooks/` |
| `notebooks/` | Exploração e análises | |
| `src/` | Código reutilizável (limpeza, métricas) | |
| `saidas/` | Gráficos, tabelas finais, apresentações | |

## Como pedir uma análise

Todo pedido tem cinco partes. Se faltar alguma, pergunte antes de começar.

```
Pergunta:      a pergunta de negócio, com data/período explícito
Arquivos:      quais arquivos de dados/brutos/ usar (dicionário em docs/)
Regras:        filtros obrigatórios, o que não pode ser alterado
Saída:         o que entregar (número, tabela de filtros, código em notebooks/)
Pronto quando: o critério de conferência (ex.: soma por plano e canal bate com o total)
```

**Antes de rodar, mostre o plano e espere a aprovação.**

Ao entregar, confira antes de afirmar:
- O número bate com a referência do enunciado ou do dicionário, quando houver?
- Qual armadilha conhecida poderia distorcer o resultado, e ela foi tratada?
- Três registros do resultado conferidos à mão, de preferência contra uma fonte independente.
- Tabela de filtros com as linhas restantes após cada passo.

Exemplo (`notebooks/01_pagantes_ativos.ipynb`):

```
Pergunta: quantos assinantes pagantes ativos a Vitaliza tinha no corte, 30/09/2026?
Arquivos: dados/brutos/assinaturas.csv e dados/brutos/usuarios.csv, com o dicionário em docs/.
Regras: contas de teste (e-mail @vitaliza.com.br) não contam; mostre as linhas depois de cada
filtro; não altere nada em dados/brutos/.
Saída: o número, a tabela de filtros e o código em notebooks/.
Pronto quando: a soma por plano e por canal bate com o total.
```

## Ambiente

Python 3.12 a 3.14, ambiente virtual em `.venv`, criado e ativado conforme a seção "Ambiente" do README (os comandos de criar e ativar diferem entre macOS/Linux e Windows). Na documentação, escreva os comandos como `python ...`, supondo o ambiente ativado, para valerem em qualquer sistema; nunca `.venv/bin/...`. O agente, que abre um shell novo a cada comando, chama o Python do ambiente pelo caminho (`.venv/bin/python` no macOS e Linux, `.venv\Scripts\python.exe` no Windows). Instalação: `python -m pip install -r requirements.txt`; reprodução completa: `python src/reproduzir_entrega_s10.py`. Notebooks leem de `../dados/brutos/`. Todo arquivo de texto é lido e gravado com `encoding="utf-8"` (o padrão do Windows é cp1252); `python .github/scripts/verificar_codificacao.py` confere.

## Fluxo no Git

Quem opera o Git é o agente; quem aprova cada passo é o integrante. A `main` é protegida: nada de commit direto. Toda mudança entra por pull request com 1 aprovação e com a verificação de higiene aprovada.

### Começar uma tarefa

1. Toda tarefa nasce de uma issue no GitHub, escrita no modelo de cinco partes (template **Tarefa**). Se o integrante não indicar a issue, pergunte qual é antes de começar.
2. Rode `git status`. Se houver mudança não commitada, mostre ao integrante e pergunte o que fazer com ela.
3. `git switch main && git pull`, depois `git switch -c <nome>/<numero-da-issue>-<assunto>` (ex.: `kiril/21-personas-pelas-pessoas`). Uma issue, uma branch, um PR.

### Durante a tarefa

- Mostre o plano em passos e espere a aprovação (ver "Como pedir uma análise"). **Faça um commit ao fim de cada passo aprovado**, nunca um commit único no final.
- Antes de cada commit: limpe as saídas dos notebooks, rode `python3 .github/scripts/verificar_higiene.py`, mostre o `git diff --stat` e o trecho relevante do diff ao integrante e espere o ok.
- Adicione arquivos pelo nome (`git add caminho/do/arquivo`). Nunca use `git add -A`, `git add .` ou `git commit -a`.
- Mensagem de commit: uma linha no presente, dizendo o que mudou. Ex.: "Testa o efeito do reajuste de 01/03 no churn". Nada de "update", "ajustes" ou "wip".
- Edite só arquivos da frente do integrante (ver "Donos das frentes"). Se outra frente precisar de mudança, abra uma issue para o dono ou comente no PR dele; não altere o arquivo.
- Para trazer o que entrou na `main`: `git fetch origin && git merge origin/main`. Em conflito, pare e mostre ao integrante. Nunca use `git push --force`, `git rebase` em branch já publicada nem `git reset --hard`.

### Abrir o PR

- `git push -u origin <branch>` e `gh pr create`, preenchendo o template com `Closes #<issue>`. Se o PR passar de ~400 linhas fora de arquivos gerados, proponha dividir.
- Os três números conferidos à mão no template são do integrante. Se ele não os informou, deixe o campo em branco para ele preencher.
- Nunca faça merge e nunca aprove PR.

### Revisar o PR de um colega

O integrante pede `/revisar-pr <n>` no Claude Code, ou, em outro agente, "Revise o PR #<n> seguindo a seção 'Revisar o PR de um colega' do AGENTS.md". O agente roda o código do PR com os dados brutos locais, compara os resultados com a `main` e escreve um rascunho de comentário. A revisão é do integrante: ele lê o rascunho, completa com o que conferiu e decide entre aprovar e pedir mudanças, no GitHub. O agente nunca roda `gh pr review --approve` nem `--request-changes`, e só publica o comentário depois que o integrante aprovar o texto.

Convenções do roteiro:

- `P` é a pasta da revisão, `dados/revisao/pr-<n>-<sha curto do PR>/`, fora do Git. Uma nova rodada, depois de correções do autor, tem outro sha e, portanto, outra pasta.
- `python` é o Python do ambiente virtual. O agente abre um shell novo a cada comando, onde a ativação não vale: use o caminho, `.venv/bin/python` no macOS e Linux ou `.venv\Scripts\python.exe` no Windows.
- Todos os comandos rodam na raiz do repositório.

1. **Ler antes de rodar.** `gh pr view <n>`, `gh pr diff <n>` e a issue do `Closes #`, com o "Pronto quando". Mostre ao integrante, em tópicos curtos: o que o PR muda; o que você vai rodar; e alertas, se houver (apaga arquivos, escreve fora de `dados/processados/`, `dados/saidas/` e `saidas/`, mexe em `dados/brutos/`, acessa a rede, instala pacote novo, depende de arquivo gerado por outro script, ou a tabela de números do PR está vazia). Espere o ok.
2. **Preparar.** `git status --short --untracked-files=no` precisa sair vazio; se não sair, mostre e pergunte. Anote a branch atual para voltar a ela. Rode `git switch main`, `git pull` e `python .github/scripts/conferir_saidas.py preparar P`. Esse comando copia o script para `P`, onde ele continua disponível depois de trocar de branch, e grava os hashes de `dados/brutos/`.
3. **Referência na `main`.** `python -m pip install -r requirements.txt` e `python src/reproduzir_entrega_s10.py` (cerca de um minuto). Depois, `python P/conferir_saidas.py fotografar P/main` e `git restore saidas/`, para descartar os arquivos versionados que a reprodução regenera. PR só de documentação pula este passo e o 5.
4. **Checagens do PR.**
   - Rode `gh pr checkout <n>`, `python -m pip install -r requirements.txt`, `python .github/scripts/verificar_higiene.py`, `python -m compileall -q src app tests`, `python -m unittest discover -s tests` e `gh pr checks <n>`.
   - Confira se o PR parte da `main` atual: `git merge-base --is-ancestor origin/main HEAD`. Se não partir, a comparação mistura o efeito do PR com o atraso da branch. Diga isso no comentário e sugira ao autor `git merge origin/main`.
5. **Rodar o PR e comparar.**
   - Rode a mesma reprodução do passo 3.
   - Rode também os scripts de `src/` que o PR cria ou altera e que a reprodução não chama (compare `gh pr diff <n> --name-only` com a lista de `src/reproduzir_entrega_s5.py` e `src/reproduzir_entrega_s10.py`). Eles rodam depois da reprodução, que gera os arquivos de `dados/processados/` de que costumam depender.
   - Logo depois, rode `git status --short saidas/`. Arquivo versionado que o PR traz e que sai diferente do que está no PR é achado: o resultado publicado não é o que o código gera.
   - Notebooks alterados rodam com `jupyter nbconvert --to notebook --execute --output-dir P/notebooks <notebook>`, para o arquivo versionado continuar sem saída.
   - Por fim, `python P/conferir_saidas.py fotografar P/pr` e `python P/conferir_saidas.py comparar P/main P/pr --saida P/comparacao.md`. O comando termina com código 1 quando há diferença ou arquivo novo; isso não é erro de execução.
   - Leia o relatório da comparação assim. Toda diferença precisa estar explicada no PR, na issue ou em `decisoes.md`; diferença sem explicação é achado. "Equivalente" é formato, metadado de PDF ou ruído na sétima casa, não mudança. "Só em pr" são as saídas novas do PR.
6. **Conferir o conteúdo.**
   - **Números conferidos à mão.** Recalcule os três números da tabela do PR a partir de `dados/brutos/`, com código seu, independente do código do PR, e diga se batem. Tabela vazia é achado, porque esses números são do autor. Nesse caso, recalcule três números centrais da conclusão e diga quais escolheu.
   - **Independência.** Ela vale também para as armadilhas. Se o PR usa uma regra que é armadilha conhecida, como o plano tirado de `assinaturas.csv`, que é um retrato de 01/10/2026, confira a regra por outro caminho.
   - **Armadilhas** deste arquivo que valem para o que o PR toca: status, fuso, formato de valor, duplicadas, contas de teste, corte de 30/09/2026.
   - **Registro e escrita.** Decisões de tratamento estão em `decisoes.md`? Os arquivos são só da frente do autor (`CODEOWNERS`)? Os textos seguem "Escrita dos documentos"?
   - **Pronto quando** da issue, item por item.
7. **Fechar.**
   - Rode `python P/conferir_saidas.py brutos --conferir P/brutos.json`. Se `dados/brutos/` mudou, é achado bloqueante.
   - Rode `git restore saidas/` e volte à `main`. Rode a reprodução de novo, para `dados/processados/` e `dados/saidas/` voltarem ao estado da `main` e não ficarem com o resultado do PR. Depois volte à branch anotada no passo 2.
   - Avise o integrante que a branch local criada pelo `gh pr checkout` ficou e que ele pode apagá-la. Não apague sem o ok dele.
8. **Rascunho do comentário** em `P/comentario.md`. Use só números agregados: nunca `user_id`, e-mail ou lista de pessoas, porque o repositório é público.

   ```markdown
   ## Revisão local do PR #<n> (commit <sha curto>)

   Ambiente: <sistema>, Python <versão>, dados brutos intactos antes e depois. PR atualizado com a `main`: <sim/não>.

   | Checagem | Resultado |
   |---|---|
   | Higiene, compilação e testes | ... |
   | Reprodução e scripts do PR | ... |
   | Saídas versionadas do PR reproduzidas | ... |
   | Comparação com a `main` | <n> idênticos, <n> equivalentes, <n> com diferença, <n> novos |
   | CI | ... |

   **Diferenças em relação à `main`:** cada uma, com a explicação encontrada ou "sem explicação".
   **Números conferidos à mão:** os três, recalculados, e se batem.
   **Armadilhas, decisões, frente e escrita:** o que foi conferido e o que falta.
   **Achados:** bloqueantes primeiro, depois sugestões, com `arquivo:linha`.
   **Pronto quando:** item por item, atendido ou não.
   ```

   Mostre o rascunho ao integrante. Com o ok ao texto, publique com `gh pr comment <n> --body-file P/comentario.md`. Aprovar ou pedir mudanças é com ele, na aba "Files changed" do PR.

### Repositório público

O repositório é **público** (a proteção da `main` só funciona em repositório público no plano gratuito). Por isso, notebooks sobem **sem saídas** (`jupyter nbconvert --clear-output --inplace notebooks/*.ipynb`) e nada de `dados/` entra no Git. A verificação de higiene, que roda no PR e localmente, recusa notebook com saída, arquivo em `dados/`, `.zip` e arquivo acima de 5 MB.

## Donos das frentes

Cada frente tem um dono e um revisor. O `.github/CODEOWNERS` aplica esse mapa: mudança numa frente precisa da aprovação do dono ou do revisor dela. Arquivos coletivos (README, `AGENTS.md`, `decisoes.md`, executivo, deck, `docs/`) podem ser aprovados por qualquer integrante.

| Frente | Dono | Revisor | Arquivos principais |
|---|---|---|---|
| Qualidade, exploração e clusterização | Leonardo | Kiril | notebooks 01 a 06 e 08, `src/clusterizacao_s5.py`, `src/exploracao_assinantes_s5.py`, `saidas/s10/anexos/exploracao/` |
| Personas | Kiril | Leonardo | scripts e testes de personas, `docs/entregas/personas_s5.md` e conferências de personas |
| Checagens de qualidade | Claudinne | John | `src/checagens_qualidade_s5.py`, `docs/entregas/qualidade_*_s5.md` |
| Preparação, diagnóstico, valor e modelo | John | Claudinne | `src/preparar_diagnostico_s5.py`, `src/valor_priorizacao_s5.py`, notebooks 07 e 09, `app/`, `src/*_s10.py`, `docs/entregas/*_s10.md` |

## Escrita dos documentos

Documentos são para quem lê os achados, não um registro da sessão do agente.

- Não narre a sessão nem o processo ("nesta conversa", "o acesso exigiu", "por solicitação de").
- Não ponha ressalva de autoria nos parágrafos: a autoria está no histórico do Git.
- Hashes, contagem de verificações e seções de "entropia editorial" não entram em documento de leitura; ficam no código e nos testes.
- Não registre como decisão do grupo algo que o grupo não decidiu. Decisão do grupo tem data e registro em `decisoes.md`; sem isso, escreva "pendente" e pergunte.
- Não afirme nada sobre submissão no Adalove ou situação da entrega no curso.
- Antes de criar um documento, procure se já existe um sobre o tema e edite esse. Um documento por tema.
- Ressalva só quando muda a leitura do número, uma vez, onde ela importa.
- Segmentos: use os nomes decididos pelo grupo e registrados em `decisoes.md`. Enquanto não houver, use as chaves do código e pergunte.
- No executivo: achado, gráfico e implicação para a Vitaliza. Método e processo vão para anexo.

## Regras de trabalho

- O bruto nunca é editado. Toda limpeza gera um arquivo novo em `dados/processados/`, a partir de código versionado.
- Toda decisão de tratamento de dados (corrigir, remover ou marcar) vai para a tabela de `decisoes.md`, com dimensão de qualidade, critério e linhas afetadas.
- Ler CSVs com parser de verdade (pandas/csv), nunca `awk -F,` — há campos com vírgula entre aspas.
- Números entregues sempre com a ponte do valor bruto até o final, etapa por etapa.
- Quando o significado de uma coluna não estiver claro, consulte o dicionário e diga o que não encontrou, em vez de supor.

## Qualidade de dados: as cinco dimensões

Toda análise exploratória de um arquivo passa pelas cinco dimensões **antes** de qualquer conclusão. Cada problema encontrado é classificado numa dimensão e registrado em `decisoes.md`.

| Dimensão | Pergunta | Como medir | Exemplo já encontrado |
|---|---|---|---|
| **Completude** | Quanto falta, e o vazio é opcional ou é problema? | Por coluna: nulos, textos só com espaços e **pseudo-vazios** (preenchidos sem conteúdo, como `nada`, `.`, `x`, `ok`), cada um separado. Cruzar com o que o dicionário marca como opcional. | `onboarding.csv`: `objetivo_texto` 8,6% nulo, mais respostas sem conteúdo; `nivel` e `dias_por_semana` com vazios sem serem opcionais |
| **Validade** | O valor está no formato e no domínio esperados? | Tipo, formato (data, número, e-mail), domínio de categorias contra o dicionário, faixas plausíveis | `valor` em dois formatos (`34.90` e `"R$ 34,90"`); `dias_por_semana` como `3`, `3x`, `3 vezes`; `plano_atual` com `cortesia`, fora do dicionário; 999 treinos com distância incompatível com duração ÷ ritmo |
| **Consistência** | O mesmo fato bate entre colunas e entre arquivos? | Regras entre colunas (início ≤ fim), totais entre arquivos, mesma categoria escrita igual | `tipo` em português e inglês (`corrida`/`run`), inglês só no app desde 15/04/2026; estorno de R$ 299,90 sobre cobrança de R$ 239,90; assinatura iniciada antes do cadastro; 292 × 296 chargebacks |
| **Unicidade** | Há uma linha por entidade, como o dicionário promete? | Duplicatas na chave declarada (`user_id`, `*_id`) e duplicatas exatas de linha | 1.941 cobranças aprovadas duplicadas em `pagamentos.csv`; 9.383 treinos em dobro em `atividades.parquet` (relógio + cópia no app), visíveis só depois de corrigir o fuso do garmin |
| **Temporalidade** | As datas estão no fuso certo, em ordem e dentro do corte? | Fuso por origem, datas futuras ao corte (30/09/2026), cobertura do período, eventos fora de ordem | Lojas em UTC (`Z`) e site em Brasília; `uso_mensal.csv`: mês sem treino é linha ausente em 2025 e linha zerada em 2026 (média cai de 265 para 118 min só por isso); nenhuma análise usa dado posterior ao corte |

Regras:
- Meça cada dimensão com números (linhas e %), nunca só "parece ok".
- Separe o que é **característica do dado** (vazio opcional, ausência de heatmap para quem não treinou) do que é **problema** (vazio em campo obrigatório, formato inválido).
- Achado de qualidade não é corrigido em `dados/brutos/`: o tratamento acontece em código e vai para `dados/processados/`.

## Armadilhas conhecidas em `pagamentos.csv`

1. `status` tem `aprovado`, `recusado`, `estornado`, `chargeback` — faturamento usa só `aprovado`.
2. `data_hora` mistura UTC (`...Z`) e horário local sem fuso. Converter tudo para Brasília (UTC−3) antes de agrupar por mês.
3. `valor` mistura `34.90` e `"R$ 34,90"`.
4. Há cobranças duplicadas: mesmo `user_id` + `data_hora` + `valor`, ambas aprovadas. Manter uma.
5. Líquido = bruto − taxas de canal: lojas 15%, cartão 3,5%, Pix 0,99% (enunciado, seção 03).

## Outras armadilhas

- `assinaturas.csv` é um retrato de 01/10/2026, não histórico. Para a situação numa data passada, usar `eventos_assinatura.csv` (desde 01/07/2024).
- **Contas de teste** (e-mail `@vitaliza.com.br` em `usuarios.csv`) nunca contam: 14.813 ativas − 60 de teste = 14.753 pagantes. Normalizar o e-mail (`strip().lower()`) antes de testar o domínio — há 959 e-mails com maiúsculas ou espaços. Hoje as 60 coincidem com `plano_atual == 'cortesia'`, mas o critério é o e-mail.
- `eventos_assinatura.csv` também mistura fusos: lojas em UTC (`Z`), site em horário de Brasília.
- `atividades.parquet`: `inicio` não tem sufixo de fuso. Garmin grava em UTC (subtrair 3h); app e Apple Health em Brasília.
- Dados com data só podem ser usados até o corte da análise (30/09/2026) — risco de vazamento no modelo.
- Heatmaps só existem para quem era pagante na data e treinou ao ar livre; ausência de imagem é informação, não dado faltante.

## Premissas de negócio (enunciado, seção 03)

Custo de servir R$ 4,20/mês; CAC R$ 118; CRM: WhatsApp R$ 0,40 (teto 1.500/mês), CS R$ 18 (teto 300/mês), e-mail R$ 0,01, push grátis (1/semana); orçamento CRM R$ 40.000/mês incluindo descontos e custo de IA generativa.
