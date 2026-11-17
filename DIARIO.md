# Diário de bordo

Registro das execuções de trabalho sobre a Forja: o que foi feito, o que foi verificado, o que se concluiu e onde houve dificuldade. Entradas em ordem cronológica. Os números dos itens vêm da avaliação técnica de 11/11/2026 (P0 a P4, itens 1 a 40), guardada em [AVALIACAO.md](AVALIACAO.md).

O diário guarda só o que ainda serve a quem vai trabalhar: o que está aberto, as decisões que valem e o que os commits não dizem. A entrada de trabalho entregue sai, e o texto dela fica no histórico do git. A última entrada diz como retomar.

## Entregue até 15/11/2026

As 28 entradas de 11/11 a 15/11/2026 saíram deste diário em 16/11: o trabalho delas está entregue e commitado em `correcoes-p0`. O texto está no histórico do git (`git show 927a809:DIARIO.md`). O que delas continua valendo está nas duas seções seguintes. Os títulos, na ordem:

- 11/11/2026 — avaliação técnica e primeira leva de correções (P0)
- 11 e 12/11/2026 — segunda sessão: avaliação recuperada, itens 21 a 23 e a suíte completa
- 12/11/2026 — itens 24 a 29 e 11
- 13/11/2026 — item 41: o gate de mutação mais rápido, com os mesmos vereditos
- 13/11/2026 — item 12: a refatoração começa pelos hotspots e escreve testes antes onde a rede é fraca
- 13/11/2026 — as três rodadas longas, uma de cada vez
- 13/11/2026 — os 24 mutantes abertos, o item 13 e duas decisões do dono
- 13/11/2026 — item 14: o commit da etapa diz o que a Forja mediu, e as métricas vão numa nota
- 13/11/2026 — item 15: token que a CLI não informou é desconhecido, não zero
- 13/11/2026 — itens 16 a 20, e as notas apagadas deixam de ser citadas
- 13/11/2026 — a mutação comparada com o `unclebob/mutator` e o `unclebob/crapper`, e a primeira parte do realinhamento
- 13/11/2026 — o resto do realinhamento da mutação com o `unclebob/mutator`
- 13/11/2026 — os três pontos de atenção tratados
- 13/11/2026 — itens 31 e 33 a 40
- 14/11/2026 — as decisões abertas do dono, o item 32 e o conflito de integração do item 33
- 14/11/2026 — o pull request 1: a prova de vida da CLI do Cursor 2026.11
- 14/11/2026 — o desempenho da mutação passa a ser o ponto central
- 14/11/2026 — plano da leva de desempenho da mutação
- 14/11/2026 — leva de desempenho, fases 0 e 1: a prioridade baixa aprova o que devia reprovar com a máquina toda ocupada
- 14/11/2026 — leva de desempenho, fase 1 fechada: o estouro de tempo só mata se a máquina não for a causa
- 15/11/2026 — leva de desempenho, fase 2: Go pelo pacote primeiro, e a base uma vez por comando no script
- 15/11/2026 — leva de desempenho, fase 3: filtro, parada, ordem e testes por linha nas sete pilhas
- 15/11/2026 — os pontos da fase 3 decididos, e o suporte por linguagem conferido por evidência
- 15/11/2026 — leva de desempenho, fase 4: os testes da linha primeiro nas seis linguagens; medido, só o Vitest ganha
- 15/11/2026 — a escolha dos testes da linha fica desligada por padrão
- 15/11/2026 — a leva de desempenho da mutação está encerrada
- 15/11/2026 — o agente roda os testes e o lint do projeto em todas as linguagens
- 15/11/2026 — um projeto só de JavaScript, sem `tsconfig.json`, é conduzido

## O que continua valendo das entradas de 11/11 a 15/11/2026

Texto das entradas de origem, com a data de cada uma.

### Decisões do dono

- **Ferramenta nova (15/11):** o ecossistema oficial da Microsoft para o .NET é de código aberto, e nenhuma ferramenta oficial dele fica fora da Forja. Antes de incluir uma ferramenta nova, a licença é conferida no GitHub; se é de código aberto e a ferramenta é necessária, entra sempre. Estava registrado como adendo no ADR 0037, que saiu com os outros em 16/11.
- **Suportar uma linguagem é usar as ferramentas do ecossistema dela (15/11):** a Forja precisa do `dotnet` para C#, do Maven e do Gradle para Java, e assim por diante. Python é só a linguagem em que a Forja é escrita. Peças da Forja em Java, C# e JavaScript, postas na execução dos testes, fazem parte desse suporte.
- **Teste segue complexidade, não tamanho, e o esforço segue Pareto (15/11).** São pilares do dono para como se testa. Os gates da Forja não mudam por causa deles agora.
- **Overlay de links: não fazer. CRAP pelo `crapper`: não trocar (14/11).** O `lizard` e a fração de linhas ficam. Com isso o histórico da mutação fica em JSON. Estava registrado no ADR 0021, que também saiu.
- **Leva de desempenho da mutação (14/11):** ficam recusados encurtar o tempo-limite e pular a reconferência, e toda mudança entra com medição antes e depois e com comparação de vereditos. A mesma decisão recusava amostrar mutantes e descartar mutante por heurística de equivalência; as decisões de 16/11 (um mutante por linha, sete por arquivo, nó árido) vieram depois e valem sobre esses dois pontos.
- **A leva de desempenho está encerrada (15/11).** Saíram da fila, sem serem feitas: a fase 5 do plano de 14/11 (no script: escolha por função de teste, e quem matou roda primeiro), as medições que faltavam da fase 4 (Maven, e o Jest no projeto gerado) e a medição num projeto de verdade, com testes que demoram. Só voltam se o dono reabrir a escolha dos testes da linha.

### Como rodar nesta máquina

- **Java:** antes de rodar testes, definir `JAVA_HOME` como `C:\Program Files\Eclipse Adoptium\jdk-21.0.13.9-hotspot` e pôr o `bin` dele na frente do `PATH`, só no comando. Sem isso os testes de Java falham.
- **Comandos de verificação:** `uv run ruff check .`, `uv run mypy`, `uv run pytest -q -m "not slow" -n auto -p no:cacheprovider`, a mesma linha sem `-m "not slow"` e `uv run python scripts/mutate.py`. As tarefas da fila da mutação rodaram a suíte rápida com `-n 8`.
- **`scripts/mutate.py` desde a tarefa 9 da fila da mutação:** muta só as linhas mudadas desde o `HEAD` (ou desde `--base <commit>`), pelo cosmic-ray da Forja e pelo método; um arquivo dado na linha de comando só restringe a esses arquivos. Rodar antes do commit, ou com `--base` depois dele. Imprime a semente; `--seed <semente>` repete a mesma escolha de mutantes.
- **`--reuse-coverage` do `scripts/mutate.py`** só vale enquanto nem os testes nem as linhas do arquivo-fonte mudaram desde a cobertura: com cobertura velha, um mutante pode ser dado como "linha sem teste" e não rodar.
- **Checkout de verificação:** `%LOCALAPPDATA%\forja-verif` é um worktree do git, destacado, com ambiente próprio em Python 3.12 (`uv sync --python 3.12`). Serve para rodar a mutação sem travar a árvore principal: `git -C <caminho> checkout --detach <commit>` e rodar lá. Para removê-lo: `git worktree remove`. Desde a tarefa 5 da fila da mutação está em `c8e25a7`.
- **WSL:** só tinha Python. Go, JDK 21, Maven, Gradle, Node e .NET estão em `~/forja-fase3/tools` (1,7 GB, sem `sudo`) e entram no PATH com `. ~/forja-fase3/env.sh`.
- **Cuidados que custaram tempo:** não editar `src` nem `tests` enquanto a suíte roda na mesma árvore; gravar pela ferramenta de escrita todo texto com barra invertida ou muitas aspas, não por script embutido no shell; cortar a saída dos comandos (`tail`, `grep`) antes de ler.

### Medições de referência: o "antes" da fase 4 da leva de desempenho

Da entrada de 15/11. As tarefas da fila da mutação comparam cada pilha com a coluna "antes". A coluna "depois" é a do código com a escolha dos testes da linha, que ficou desligada por padrão.

Rodadas minhas, uma execução de cada vez, máquina parada, `MutationCheck.evaluate` em segundos, duas rodadas. "Antes" é `c180ea5`. Pequeno: o projeto dos testes `slow` de mutação da pilha (um caso aprovado mais um rejeitado). Gerado: 12 funções novas com um `if` e dois retornos, 300 testes em 30 arquivos, 36 deles nas funções novas, três funções só chamadas.

| Pilha | Pequeno, antes | Pequeno, depois | Gerado, antes | Gerado, depois |
| --- | --- | --- | --- | --- |
| Python | 6,3 / 6,2 | 7,4 / 6,9 | 9,5 / 9,1 | 11,7 / 11,6 |
| Go | 6,0 / 5,8 | 9,9 / 10,0 | 11,1 / 11,2 | 26,0 / 26,4 |
| Vitest | 3,4 / 3,3 | 6,0 / 6,0 | 35,9 / 40,7 | 15,5 / 15,7 |
| Java, Gradle | 12,7 / 42,6 | 24,3 / 81,8 | 125,9 / 101,2 | 241,7 / 257,9 |
| C# | 25,2 / 24,3 | 43,5 / 43,1 | 36,0 / 38,2 | 179,2 / 190,7 |
| Jest | 12,4 | 19,2 | 356,3 | não medido |
| Java, Maven | não medido | não medido | não medido | não medido |

- Vereditos iguais antes e depois em todos os casos medidos, achado a achado.
- A medição parou no Jest gerado, a pedido do dono: tomava todos os núcleos. Uma prova do agente de TypeScript, com a máquina dividida, deu 204 s no Jest gerado depois da mudança; uma do agente de Java deu 190 s contra 30 s no Maven pequeno. Nenhuma das duas é medição.
- **No Gradle gerado, o código antigo deu veredito diferente entre as suas duas rodadas:** o mutante de `Calc.java:59` sobreviveu na primeira e contou como morto na segunda. O código novo deu o mesmo nas duas. A causa não foi investigada.

## Pendências abertas

A lista junta o que estava aberto nas entradas de 11/11 a 15/11/2026. Cada item está como a entrada de origem o escreveu; nenhum estado foi conferido de novo ao montar a lista. Onde um item cita uma daquelas entradas, o texto dela está em `927a809`. Os itens sobre o motor de mutação da Forja em Python, Java, C#, JavaScript e TypeScript foram revistos no fecho da fila da mutação (tarefa 9, em 17/11/2026): o motor saiu dessas linguagens, e o que mudou nesta lista está dito em cada item.

**Fila do suporte por linguagem** (da entrada de 15/11 sobre o suporte por linguagem; o agente rodar testes e lint em todas as linguagens, o JavaScript sem `tsconfig.json` e o formato e o lint em Java e em TypeScript sem ferramenta declarada estão feitos)

1. Instalar dependência nova só existe para PyPI.
2. `red_green` só reconhece o erro do próprio teste em Python.

**Decidido pelo dono em 14/11, a fazer, com mudança em `src`**

- Item 5: ligar `authorize()`; ligar o `SentPackageStore` (gravar o pacote enviado ao agente, ADR 0009); artefato inválido refaz a etapa sozinho.
- Item 12: exigir a nota de mutação da função para aprovar a etapa de caracterização. Hoje a etapa é aprovada quando os testes passam. Desde a tarefa 9 da fila da mutação não há nota em nenhuma linguagem: o que a decisão pode pedir hoje é que nenhum mutante escolhido da função viva (`MutationCheck.protects`). A decisão foi tomada com a nota; a leitura é minha.
- Item 6, resto: lista de permissão de opções por subcomando na fachada de git e `protocol.ext.allow=never`.
- Item 2, resto: o `pip` ainda resolve as dependências do wheel do Semgrep sem `--require-hashes`; pede um arquivo de travas com hashes por plataforma, gerado com rede. Desde a tarefa 8 da fila da mutação vale também para o wheel do `cosmic-ray`, que traz 27 pacotes assim.
- Item 34: rodar a própria Forja sobre as 21 funções com CCN acima de 15 (`prepare`, CCN 48, primeiro), o que entrega também o E2E com agente real. A versão fica `0.0.0` até essa primeira execução com agente real.
- Item 30 (CI): adiado. Até haver GitHub, a suíte completa com `slow` na ponta fecha cada leva; a última rodada inteira registrada é a do merge de `correcoes-p0` nesta branch, em 16/11 (10945 aprovados).

**Pontos para o dono**

- A CLI do agente não recebe o ambiente das ferramentas (`JAVA_HOME`, `GOPATH`, `GOROOT`, `DOTNET_ROOT`, `NUGET_PACKAGES`, `MAVEN_HOME` e as demais que os adaptadores pedem para os gates). Sugestão, não implementada: a Forja acrescentar ao ambiente da CLI, para todas as CLIs, as variáveis que os adaptadores das linguagens do repositório declaram.
- `FORJA_AGENT_PYTHON` só passa pelo Claude Code. A sugestão acima resolve os dois.
- Projeto dentro de projeto da mesma linguagem roda mais de uma vez, nos gates e na fachada: a `.sln` e cada `.csproj`, os módulos do Maven e a raiz de um monorepo de JavaScript.
- **C#: os quatro frameworks de teste entram no requisito básico** (xUnit, NUnit, MSTest e TUnit). Decisão do dono em 17/11/2026, na conversa depois da tarefa 7 da fila da mutação; a resposta foi "sim" a uma pergunta de duas opções, e a leitura de que vale a primeira (os quatro) é minha. Nada foi implementado. O que o código mostra hoje:
  - Servem a qualquer framework que rode sobre o VSTest, em tese: `dotnet test`, a cobertura por `--collect:XPlat Code Coverage` e a leitura do resultado pelo `--logger console` (`languages/csharp/adapter.py`).
  - São só do xUnit: a parada no primeiro teste que falha (`injection/forja.targets` grava `xunit.runner.json`), o modelo de projeto novo (`languages/csharp/template.py`) e a instrução de teste de propriedades (`FsCheck.Xunit`).
  - Provado em execução de verdade: só xUnit v2.
  - Não conferido na documentação de cada um: o TUnit roda só sobre a Microsoft.Testing.Platform e não usa o pacote `Microsoft.NET.Test.Sdk`; o xUnit v3 e o MSTest podem rodar sobre ela. Se for assim, as três peças do VSTest acima não servem ao TUnit, e falta provar se o Stryker.NET 5.1.0 roda um projeto desses.
- **C#: achar o projeto de teste.** Proposta levada ao dono em 17/11/2026, sem decisão e sem implementação. Conferido no código: `find_projects` cria um projeto por pasta com `.sln` ou `.csproj`, e `owner_of` entrega o arquivo ao mais fundo, então `src/Calc/Calc.cs` fica com o `.csproj` da biblioteca. A proposta: (1) a solução manda, e os `.csproj` que ela lista deixam de ser projetos próprios; (2) sem solução, projeto de teste é o que declara o pacote de um dos quatro frameworks, `Microsoft.NET.Test.Sdk`, `Sdk="MSTest.Sdk"` ou `<IsTestProject>true</IsTestProject>`, e o dono de um arquivo de produção é o projeto de teste que referencia a biblioteca dele por `ProjectReference`; (3) de reserva, `dotnet msbuild X.csproj -getProperty:IsTestProject`, que só responde certo depois do `restore`. É o lado de C# do item "projeto dentro de projeto", acima.
- O `build` de JavaScript pelo `node --check`, com o limite do JSX em arquivo `.js`.
- A regra do executor de testes: projeto de JavaScript com outro executor (mocha, `node:test`) continua recusado.
- `forja criar` não tem modelo de JavaScript.
- Os sete pontos da entrada de 16/11 sobre o formato e o lint em Java e em TypeScript e JavaScript: o primeiro commit `style:` reescreve o projeto inteiro, as regras padrão de cada linter, a falta da ferramenta como inconclusivo, o `prettier` e o `eslint` globais que não contam, o tamanho do PMD, a fachada e as rodadas com oito workers.

**Para discutir com o dono, depois de fechadas as demandas deste diário** (pedido do dono em 17/11/2026)

Saíram da leitura de dois artigos da Anthropic, a pedido do dono: "Claude Managed Agents" e "Building verification loops in Claude Code with skills". Os artigos foram lidos por agentes de leitura, e o mapa de como a Forja instrui e confere os agentes também; nada disso foi conferido por mim no código. Nenhuma mudança foi feita.

1. **Fechar o laço que a Forja já tem.** Dois defeitos registrados na entrada da tarefa 1 da fila da mutação, sem correção: em `observation` o achado de um gate não chega a ninguém (e a mutação nasce em observação), e a etapa extra do autor de testes recebe a instrução de que todo teste declarado tem de falhar, quando ali ele tem de passar.
2. **O agente rodar, antes de entregar, o que o gate vai rodar.** A fachada (`forja agente testar|lint|medir`) não tem a cobertura das linhas novas nem a mutação. Hoje o agente só sabe da linha sem teste ou do mutante vivo quando perde uma das três tentativas.
3. **Um avaliador independente com rubrica, em observação.** Outro agente, sem o contexto de quem escreveu, lê o diff, os critérios e as alegações: alegação que a evidência citada não sustenta, teste que não confere o critério que diz conferir, mudança além do pedido dentro dos arquivos permitidos. Seria o primeiro gate com modelo: custa tokens e não é determinístico.

**Mutações e verificações que não rodaram**

Esta lista é de quando o `scripts/mutate.py` rodava todo mutante de um arquivo. Desde a tarefa 9 da fila da mutação ele muta só as linhas de uma mudança: nenhum destes arquivos pode mais ser rodado inteiro, e o que a lista diz é que aquelas mudanças entraram sem mutação.

- Mutação dos arquivos de `src` da fase 4 da leva de desempenho.
- Mutação da chave `line_tests`: `checks/mutation.py`, `checks/specs.py` e `core/policy/config.py`.
- Mutação da fachada do agente: `cli/facade.py`, `cli/main.py` e `core/adapters/registry.py`.
- Mutação do JavaScript sem `tsconfig.json`: `languages/typescript/parsers.py`, `cli/detect.py` e `cli/prepare.py`. `languages/typescript/adapter.py` rodou inteiro nas tarefas 3 e 4 da fila da mutação.
- Mutação do que o pull request 1 mudou em `src`.
- Mutações antigas, da lista de 14/11: os `parsers.py` de C# e Java, `cli/session.py`, `cli/detect.py`, `testing/workspace.py`, `testing/repo.py`, e `languages/java/adapter.py` depois de `17d06c6`. `core/adapters/common.py` e `checks/mutation.py`, da mesma lista, rodaram sem sobrevivente na fase 1 da leva de desempenho.
- Mutação do que a tarefa 5 da fila da mutação mudou e não rodou: `cli/install.py`, `cli/session.py`, `core/reports/formats.py`, `core/reports/readers.py`, `core/reports/models.py`, `toolchain/manifest.py` e `languages/java/selection.py`.
- Um mutante vivo em `languages/java/adapter.py`, em `_left_to_the_forja` (`False -> True`, linha 210 depois da tarefa 6), do formato e do lint próprios; o arquivo rodou inteiro nas tarefas 5 e 6.
- Mutação do formato e do lint próprios (entrada de 16/11): `languages/java/parsers.py`, `checks/layout.py`, `cli/doctor.py`, `cli/install.py` e `cli/session.py`. Os dois `own.py`, `toolchain/install.py` e `languages/typescript/adapter.py` rodaram.
- Mutação do que a tarefa 7 da fila da mutação mudou e não rodou: `cli/install.py` e `cli/session.py`.
- O efeito do defeito do Gradle (o projeto recebia uma instância do adaptador que não tinha visto o manifesto) nos gates de uma execução real, e um teste do pipeline que registre os adaptadores com fábrica, como a sessão faz.

**Defeitos e limites conhecidos, sem correção**

- `thresholds.javascript` é aceito, mas os gates que medem pelo adaptador leem `typescript`; num projeto de JavaScript o limite vale em `thresholds.typescript`.
- O `doctor` não lista o `stryker-js`, o `pit`, o `stryker-net` nem o `cosmic-ray`.
- Limites do formato e do lint próprios (entrada de 16/11): um PMD 6 no `PATH` é tomado pelo da Forja e o lint fica inconclusivo; o `google-java-format` não formata o projeto inteiro quando a lista de arquivos não cabe na linha de comando e algum caminho tem espaço; o `tool_info` de Java ainda diz `spotless` e `checkstyle, pmd, spotbugs` para o projeto que não os declara.
- O gate de escopo não procura teste pulado em TypeScript (`it.skip`), Java (`@Disabled`), C# (`Skip =`) e Python (`pytest.mark.skip`).
- A Forja não passa nos próprios testes em Python 3.13: o teste de painéis (`tests/ui/test_panels_exact.py`).
- Item 40, resto: `ruff format --check .` acusa `scripts/capturas/terminal.py` e um bloco de código de `docs/guia/documentacao-gerada.md`; na fase 2 da leva de desempenho, acusava dois arquivos em `scripts/capturas`.
- Achados da fase 3 da leva de desempenho fora das três perguntas, registrados e não tratados:
  - **No Python 3.14, o coverage perde testes por linha** com o núcleo padrão: uma linha executada por dois testes aparece com um só; com `COVERAGE_CORE=ctrace` aparecem os dois. Provado no Linux. Hoje só `scripts/mutate.py` escolhe testes por esse dado, e a Forja roda em 3.12.
  - **O JaCoCo do Gradle não tem versão fixada** pela Forja (veio a 0.8.15); o do Maven é 0.8.13.
  - **Com `--bail`, o Vitest escreve `not ok <arquivo>` para os arquivos que não rodaram.** Como o leitor da Forja trata essa linha não foi conferido.
- Apontado pelas leituras do suporte por linguagem (15/11), não conferido:
  - `LINT_FIX` não é oferecido em Java (`languages/java/adapter.py:223-224`); a normalização do lint é pulada.
  - A semente dos testes de propriedade só é fixada em Python e em Go.
  - A instrução de teste de propriedades para TypeScript e JavaScript só cita o `@fast-check/vitest` (`orchestrator/properties_brief.py`); um projeto com Jest não tem instrução própria. Lido em 17/11/2026.
  - `doc_drift` só confere comandos de `make` e de `npm`, `yarn`, `pnpm` e `bun` (`checks/doc_drift.py:24`).
  - A auditoria de dependências não lê `go.sum`, `build.gradle` nem `.csproj` (`checks/dependency_audit.py:33-41`).
  - `new_dependency` fica inconclusivo em Go (o registro não dá idade nem uso) e não tem downloads em Maven.
  - Os descartáveis do gate de escopo são os de Python e `node_modules`; `target/`, `bin/` e `obj/` não estão na lista (`checks/scope.py:44-65`).
  - Não há modelo de projeto com Gradle. O gate `e2e` só tem teste com ferramenta de verdade em Python.

**Linux, WSL e macOS**

- `tests/mutation/test_mutate_script.py::test_each_line_gets_the_test_files_that_ran_it` falha no Linux desde `8b61fbe`: compara um caminho com barra invertida com um caminho com barra. Não é da leva de desempenho e não foi corrigido.
- Na fase 4, o WSL tinha Python 3.10 e a Forja não importava lá; só o driver de Go rodou. A suíte inteira nunca rodou no Linux.
- macOS nunca foi provado: não há máquina.
- O PIT e o StrykerJS da Forja não rodaram no Linux.
- O `google-java-format`, o PMD, o Prettier e o ESLint da Forja não rodaram no Linux. O executável de Linux do `google-java-format` foi baixado e o hash conferido; não foi executado.

**Pull request 1**

- Segue aberto no GitHub até `correcoes-p0` chegar a `main`.
- Falta a prova de vida com o Cursor 2026.11 de verdade, para conferir as partes 2 e 3.
- Os quatro testes que o autor viu falhar no Linux em `main` (`test_snapshot.py`, `test_repository.py`, `test_adapter.py` de Python, `test_e2e.py`) não foram investigados.

**Lixo em disco e material fora do repositório**

- Dez pastas `forja-captura-*` no `%TEMP%`. Pelo nome vêm de `scripts/capturas/terminal.py`; o conteúdo não foi conferido.
- `~/forja-fase3` no WSL (as ferramentas do levantamento, 1,7 GB; desfaz com `rm -rf ~/forja-fase3`) e `%LOCALAPPDATA%\forja-fase3` (o material do levantamento). Ficavam até a fase 4 ser decidida.
- `%LOCALAPPDATA%\forja-fase4`: os scripts de medição, `final.jsonl` e a árvore do "antes" da fase 4.

**Não conferido se ainda vale**

- Os históricos em `.metrics/mutate`, neste worktree e no checkout `%LOCALAPPDATA%\forja-verif`: desde a tarefa 9 da fila da mutação o `scripts/mutate.py` não os lê nem os escreve. A pasta é ignorada pelo git e pode ser apagada; não apaguei.
- Para o dono decidir, se quiser (fases 1 e 2 da leva de desempenho): o padrão de um worker por núcleo, dado o custo de memória medido; e se o script deve mostrar o teste que falhou na base.
- A diferença entre os 1477 s da fase 1 e os 2103 s da fase 2 em `measurer.py`, sem causa conferida. Uma hipótese, não conferida: a rodada da fase 1 pode ter sido feita ainda com o limite de 30 s por teste, quando o teste que estourava contava como morte e encerrava a execução mais cedo.
- O que está no GitHub: a entrada do pull request 1 diz que a branch foi enviada ao remoto, e as das fases 1 e 2 da leva de desempenho dizem que os commits estavam em `correcoes-p0`, só na máquina.

**Limites e restos que as entradas de 11/11 a 15/11 registravam fora desta lista** (trazidos em 16/11, ao tirar as entradas)

- Item 3: senha só de letras entre aspas em código continua sem máscara. A regra que a pegava acusou 4 falsos positivos no próprio código da Forja e saiu; ficou só a regra de arquivo de ambiente.
- Item 26: `forja doctor` ainda lista o `golangci-lint` como opcional, e a falta dele faz parar a tarefa de Go na política padrão.
- A suíte depende da ordem de coleta: o `conftest.py` de `tests/core/locking` importa o fixture `repo` do `conftest.py` de `tests/core/idempotency`, e isso só funciona na ordem dos nomes.
- Item 14: `EvidenceStore` e `GateDecisionStore` existem em `core` e nada os usa. O merge da tarefa não é validado (`merge` não está entre os tipos de commit). Queda entre o commit e a nota deixa o commit sem nota, e a reconciliação dá a etapa por feita. Com mais de uma tarefa ao mesmo tempo, um agente que escrevesse em `refs/notes/commits` não seria notado. As notas não acompanham o `git push` da branch; o guia diz como publicá-las.
- Pull request 1: o texto do pedido continua repetido em seis lugares (`GENERIC_PROBE` e os cinco adaptadores), com `.forja-agent` escrito à mão em vez de `AGENT_DIR`. A contagem de linhas do `editToolCall` é aproximada: `streamContent` é contado inteiro como linhas adicionadas, zero removidas.
- Com 24 processos, teste de tempo deixa de ser estável. Os dois que derrubaram a base na fase 1 da leva de desempenho dependiam de quanto tempo um processo leva para começar. Outros podem aparecer.
- Na fachada do agente, o caminho dado restringe os testes só em Python. Os outros adaptadores recusam filtro por arquivo, e a fachada roda o projeto inteiro.
- A regra do projeto só de JavaScript não é igual à do TypeScript: com `tsconfig.json` o projeto é achado mesmo sem executor de testes, e então a base é recusada.
- Não rodou: o lint com o ESLint, o Checkstyle, o PMD e o SpotBugs que o projeto declara, pela fachada do agente (o PMD e o ESLint da Forja rodaram por ela em 16/11, e os dois e o Prettier rodaram num projeto de JavaScript). A escolha dos testes da linha (`line_tests`) deixou de existir em JavaScript e TypeScript nas tarefas 3 e 4 da fila da mutação.

## 16/11/2026 — a mutação muda de referência: o método do Google e a ferramenta de cada linguagem

Sessão de decisão e leitura, no worktree `.claude/worktrees/mutacao-nova-abordagem`, branch `mutacao-nova-abordagem`, a partir de `e6be960`. Antes dela, `correcoes-p0` foi enviada ao remoto (`8b61fbe..e6be960`, 19 commits). Nenhum comportamento mudou: a sessão termina com as decisões e o plano, no fim desta entrada.

### Decisões do dono

1. **Todas as ADRs saem.** Estavam atrapalhando o julgamento.
2. **A mutação passa a ser feita pela ferramenta especializada de cada linguagem:** Stryker.NET (C#), StrykerJS (TypeScript e JavaScript), PIT (Java), `gtramontina/ooze` (Go) e, em Python, o `sixty-north/cosmic-ray`. A primeira escolha em Python era o mutmut; o dono o trocou na mesma sessão, depois de o levantamento mostrar que ele não roda no Windows.
3. **A verdade sobre teste de mutação é o que o Google aplica e descreve** em "State of Mutation Testing at Google" (Petrović e Ivanković, ICSE-SEIP 2018) e em "Mutation Testing" (blog de testes do Google, 12/04/2021). O `unclebob/mutator` deixou de ser a referência.

A decisão 1 está feita: a pasta `docs/adr` saiu, com as citações a ADR em `src`, em `scripts/mutate.py` e no guia. O gate `adr` do produto, que cobra registro de decisão no repositório do usuário, não mudou. A regra 2 do `CLAUDE.md` passou a dizer a decisão 3.

### O método do Google

- **Só o diff:** a linha acrescentada ou modificada, que algum teste executa e que não é árida.
- **No máximo um mutante por linha** (artigo e blog) **e sete por arquivo** (só o blog).
- **Operadores:** AOR (aritmético), LCR (conector lógico), ROR (relacional), UOI (unário) e SBR (remoção de comando ou bloco). O ABS foi desligado.
- **Qual operador na linha:** sorteado entre os que cabem (artigo); depois, o mais provável de sobreviver e de ser útil naquele contexto, pelo histórico (blog).
- **Nó árido:** regras escritas à mão por linguagem (log, definição de flag, `import`, tempo e prazo, reserva de memória, consulta a cache, `<` por `!=` em laço, `equals` e `hashCode`, mensagem de exceção, capacidade de `make`, `len(x) > 0`, `__main__`, `print`, valor padrão de argumento) e a regra transitiva: um comando composto é árido se todo o corpo dele é árido, com a condição junto. O Google tem centenas dessas regras; só o apêndice do artigo as mostra.
- **Testes:** só os que cobrem a linha mutada.
- **Não há nota de mutação.** O artigo diz que a taxa de mortos "is not the mutation score". O resultado é o mutante vivo mostrado na revisão de código, com "Please fix" e "Not useful".
- **Um por linha basta:** em mais de 90% dos casos todos os mutantes da linha morrem ou nenhum morre (blog).

O gate de hoje diverge em três pontos, antes de qualquer ferramenta: reprova por `min_score`, muta a função tocada inteira e roda todo sítio.

### As cinco ferramentas contra o método

Lido por seis agentes de leitura, um por ferramenta, a partir de resumos das páginas, não das páginas. Nada desta tabela e das notas abaixo dela foi conferido por mim nem provado com a ferramenta rodando; cada tarefa de ferramenta prova o que usa.

| Do método | Stryker.NET 5.1.0 | StrykerJS 10.1.1 | PIT 1.30.2 | `ooze` | cosmic-ray 8.9.0 |
| --- | --- | --- | --- | --- | --- |
| Só as linhas do diff | `mutate` com trecho por índice de caractere; `since` por git, granularidade não achada | `mutate arquivo:linha-linha` | não no código aberto, só por classe; por linha é do Arcmutate, comercial | não; só regex de arquivos a ignorar | sim: `cr-filter-git` (as linhas do diff contra uma branch) e `cr-filter-lines` (linhas dadas; está no código, não na documentação) |
| Um mutante por linha, limite por arquivo | não | não | não por linha; `CLASSLIMIT` por classe | não | não de fábrica; a sessão é um SQLite, e um filtro pode pular itens antes de rodar |
| Só os testes que cobrem a linha | `coverage-analysis perTest`, padrão | `perTest`, padrão | sim | não usa cobertura; o comando inteiro por mutante | não usa cobertura; o comando inteiro por mutante |
| Código árido | `ignore-methods` com curinga, comentário | plugin `ignorers` sobre a árvore sintática, comentário | `avoidCallsTo` (quatro bibliotecas de log por padrão), `excludedMethods` | nada | `cr-filter-pragma` e `cr-filter-operators`; nada para chamada de log |
| Mutante vivo legível por máquina | JSON (`mutation-testing-report-schema`) | o mesmo JSON | `mutations.xml` | só texto no console | a sessão em SQLite e `cosmic-ray dump`, JSON com um item por linha |
| Sem nota obrigatória | `break-at` 0 por padrão | `thresholds.break` nulo por padrão | limiares opcionais | limite mínimo 1,0 por padrão, ajustável | sim; a taxa é de um comando à parte (`cr-rate`) |
| Windows nativo | não dito na documentação atual | não dito | não dito; o plugin do Gradle tem build em Windows | CI com Windows 2025 | não dito; CI só em Linux; o encerramento por tempo usa `os.killpg`, com `proc.kill()` de reserva |
| Sem alterar o projeto | ferramenta global do `dotnet`; pede o runtime do .NET 10 | os plugins do executor de testes "locally in your project"; Node 22 ou mais | Maven por coordenadas, mas o plugin do JUnit 5 é dependência no `pom.xml`; há o executor de linha de comando, com o classpath montado por quem chama | um arquivo de teste e o `require` no módulo | instalado fora do projeto; a configuração é um TOML em qualquer pasta; muta os arquivos no lugar |

Mais sobre o `ooze`, lido no código por agente: copia o repositório inteiro para uma pasta temporária a cada mutante, não roda verificação inicial, não tem limite de tempo por mutante, os tipos do resultado ficam em `internal/` e as duas últimas tags (v0.3.1 e v0.3.0) estão retratadas no `go.mod`. Não tem operador unário nem remoção de comando.

Por que o mutmut saiu: o README oficial diz "if you want to run on windows, you must run inside WSL". O pull request 404 ("Windows support") é rascunho, com os limites de tempo desligados, e o autor parou o trabalho.

Mais sobre o cosmic-ray, lido no código por agente:

- Escreve a mutação no próprio arquivo e o restaura ao fim; a cópia de segurança fica só em memória, e um processo morto à força deixa o arquivo mutado. A documentação manda commitar antes.
- O distribuidor `local` roda um mutante de cada vez. Em paralelo só com o distribuidor `http`, um trabalhador por clone do git, e o clone só tem o que foi commitado.
- O limite de tempo é um número fixo de segundos na configuração. `cosmic-ray baseline` roda os testes sem mutação.
- `exec` retoma a sessão e pula o item que já tem resultado. Nada invalida um resultado quando o código muda.
- Não tem operador de remoção de comando; tem troca de operador binário, de comparação e unário, `and` por `or`, booleanos, número, `break` por `continue`, laço de zero voltas e remoção de decorador.
- A versão 8.9.0 e o último commit são de 10/11/2026. Licença MIT.

### Conclusões

- **Três ferramentas servem ao método, com lacunas:** Stryker.NET, StrykerJS e PIT escolhem os testes pela cobertura, não recompilam por mutante e dão relatório por mutante. São as três linguagens em que a mutação da Forja custa mais (Jest 356 s, Gradle 101 a 126 s e C# 36 s no projeto gerado da fase 4).
- **O `ooze` não serve como está.** Não tem nada do método: nem linha, nem cobertura, nem relatório, e custa mais por mutante que o gate de hoje em Go.
- **O cosmic-ray serve na escolha do mutante e não ajuda no tempo.** Restringe às linhas do diff, e a sessão em SQLite deixa a Forja pular itens antes de rodar: é a única das cinco em que "um por linha, sete por arquivo" pode valer no que roda. Mas roda o comando de testes inteiro por mutante, um de cada vez, sem cobertura, que é o que o gate de hoje já faz em Python, sem o paralelismo. O paralelismo e a escolha dos testes ficariam com a Forja. No Windows nada foi provado.
- **Nas outras quatro a escolha do mutante é da ferramenta.** Com elas, o "um por linha, sete por arquivo" só pode valer no que a Forja mostra, não no que roda.
- **O PIT de código aberto não restringe por linha.** A Forja teria de rodar as classes tocadas e ficar só com os mutantes das linhas do diff.
- **As decisões 2 e 3 se chocam nesses pontos,** e a escolha é do dono.

### Decisões do dono, depois do levantamento

Levei três pontos ao dono, cada um com uma recomendação, e ele mandou seguir as recomendações:

1. **Go fica no motor da Forja, com as regras do Google.** O `ooze` não entra.
2. **Sem nota, o veredito é pelo mutante vivo.** `min_score` sai. Em `blocking`, mutante vivo em linha do diff devolve a tentativa ao autor de testes uma vez, com os achados; o que continuar vivo na tentativa seguinte vai para o resumo como achado e não bloqueia. Bloquear sempre travaria em mutante equivalente. Em `observation`, como hoje, o achado só aparece no relatório.
3. **Um mutante por linha e sete por arquivo.** Vale no que roda onde a Forja escolhe o mutante (Go e Python). Em C#, JavaScript, TypeScript e Java a ferramenta roda os mutantes das linhas do diff, e a Forja mostra um por linha e sete por arquivo.

Antes de começar, o dono perguntou se o que determinou segue os artigos e se dá às linguagens a mutação adequada. A resposta: sim no essencial (só o diff, só linha coberta, sem nota, no fluxo de quem escreve, e o blog recomenda as ferramentas de código aberto), com três desvios e um risco.

- **Desvios:** um por linha só vale no que se mostra em quatro linguagens; a remoção de comando (SBR), 72% dos mutantes do Google, não existe igual em todas (o Stryker tem, o PIT só remove chamada de método, o cosmic-ray não tem); o PIT roda a classe tocada inteira.
- **Risco:** o nó árido é o centro do método, e a Forja só tem as regras do apêndice, sem o "Not useful" que levou o Google de 80% a 15% de achados inúteis. Quem recebe o achado na Forja é um agente, que tende a obedecer, e o blog avisa que matar mutante improdutivo gera teste frágil.
- **Python é o ponto fraco:** o cosmic-ray acerta a escolha do mutante e não traz capacidade de execução além da que o motor da Forja já tem.

Com isso, mais duas decisões:

4. **O autor de testes pode responder "não útil" a um achado, com o motivo,** em vez de escrever o teste. O achado respondido assim não é cobrado de novo e vai para o resumo com o motivo. O dono lê e decide o que vira regra nova de nó árido. É o equivalente do retorno dos desenvolvedores no Google.
5. **Python segue com o cosmic-ray.** A medição da tarefa 8 decide: com perda, a fila para e o caso volta ao dono.

### O plano

**Propósito:** o gate de mutação pelo método do Google, igual nas seis linguagens, executado pela ferramenta de cada uma (e pelo motor da Forja em Go), custando menos do que custa hoje.

**Pronto quando:** as seis linguagens estão no método, cada pilha provada no Windows e medida contra o que havia antes dela; a suíte completa com `slow` passa; o guia diz o que o gate faz. A branch `mutacao-nova-abordagem` só chega a `correcoes-p0` com as seis (regra 7).

**O contrato,** congelado enquanto houver tarefa aberta sobre ele:

- **O núcleo decide o método,** igual nas seis: as linhas candidatas (acrescentadas ou modificadas pela tentativa, cobertas, não áridas), um por linha e sete por arquivo, nenhuma nota, e o veredito da decisão 2.
- **Nó árido é decidido pela Forja,** sobre o tree-sitter que ela já tem para as seis linguagens, com as regras do apêndice do artigo: uma implementação, seis gramáticas. Vale antes de rodar onde a Forja escolhe o mutante, e sobre o achado nas demais. O mecanismo da ferramenta (`ignore-methods`, `avoidCallsTo`, `ignorers`) entra a mais, só para poupar tempo.
- **O "não útil" é do núcleo,** igual nas seis: o achado que o autor de testes recusa com motivo sai da cobrança e vai para o resumo. Por onde o agente responde é definido na tarefa 1, lendo como ele já declara premissas.
- **Operadores: as cinco famílias do Google** (AOR, LCR, ROR, UOI, SBR). O que a ferramenta tem a mais fica desligado; a família que ela não tem fica registrada como limite da linguagem.
- **O adaptador planeja o comando de mutação da ferramenta** (`Operation.MUTATION`, que já existe em `core/adapters/language.py` sem quem a planeje) e lê o relatório dela para um modelo comum: arquivo, linha, operador e estado.
- **Não muda:** linha acrescentada sem teste reprova; o que deixa o gate inconclusivo; a prioridade baixa; a guarda do estouro de tempo onde o motor é da Forja.

**A fila.** Uma tarefa por sessão, na ordem. Cada tarefa abre com o orçamento declarado (tempo, núcleos e tokens) e fecha medida, um processo pesado de cada vez. Medição com perda para a fila e volta ao dono.

| # | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **O método e o contrato no núcleo, com Go no motor da Forja:** as linhas do diff no lugar da função inteira, um mutante por linha e sete por arquivo, nó árido, sem nota, o veredito novo e o "não útil" do autor de testes. Go vem primeiro porque é a única linguagem que fica no motor. As outras pilhas não passam pelo motor com o método novo: ficam como estão, na branch, até a tarefa da ferramenta delas. | os casos `slow` de mutação de Go dão o veredito esperado (aprova a função conferida, acha o teste que só chama); medido antes e depois nos projetos de Go da fase 4 da leva de desempenho; guia |
| 2 | **Go: SBR no motor da Forja.** É a linguagem que fica no motor, e a remoção de comando é a família que falta nele. | o mesmo, para Go |
| 3 | **TypeScript e JavaScript com Jest: StrykerJS.** | a ferramenta provada no Windows no projeto de teste da pilha, sem alterar o projeto do usuário; os mesmos casos; medido contra o gate de hoje (o "antes" da fase 4); sai do motor o que só servia a essa pilha |
| 4 | **TypeScript e JavaScript com Vitest: StrykerJS.** | o mesmo |
| 5 | **Java com Gradle: PIT.** | o mesmo |
| 6 | **Java com Maven: PIT.** | o mesmo |
| 7 | **C#: Stryker.NET.** O runtime do .NET 10 entra no manifesto de ferramentas. | o mesmo |
| 8 | **Python: cosmic-ray.** O paralelismo e o limite de tempo são da Forja: uma sessão por cópia. | o mesmo |
| 9 | **Fecho:** sai do motor tudo o que não é de Go, conferido no código; a suíte completa com `slow`; a mutação da própria Forja (`scripts/mutate.py`) passa ao cosmic-ray e ao método. | a leva pronta |

**Andamento da fila em 16/11/2026:** tarefas 1 e 2 fechadas, com entrada abaixo. Tarefa 3 escrita e verificada, em `bc76b50`; o dono aceitou a perda dela no projeto pequeno. Tarefa 4 escrita e verificada, em `1115a43`: a entrada dela diz o que foi medido. A medição da tarefa 4 mostrou perda no projeto pequeno e ganho no gerado, como a da tarefa 3, e o dono aceitou a perda em 16/11/2026. Tarefa 5 escrita e verificada, em `4f1597f`: a medição dela mostrou ganho nos dois projetos. Tarefa 6 escrita e verificada, em `4179f94`: ganho nos dois projetos também. Tarefa 7 escrita e verificada em 17/11/2026, em `9caffc1`: a medição dela mostrou perda no projeto pequeno e ganho no gerado, e o dono aceitou a perda em 17/11/2026 (entrada da tarefa 7). Tarefa 8 escrita e verificada em 17/11/2026, em `2135d87`: a medição dela mostrou perda no projeto pequeno e, no gerado, um veredito diferente do de antes; o dono aceitou a perda e manteve o sorteio em 17/11/2026 (entrada da tarefa 8). Tarefa 9 (o fecho) escrita e verificada em 17/11/2026, em `916c52e`: a medição dela não mostrou perda (entrada da tarefa 9). A fila está fechada; a branch só chega a `correcoes-p0` por ordem do dono.

A ordem: a tarefa 1 põe o método e o contrato no núcleo e os prova com Go. Depois vêm as ferramentas, da pilha mais cara para a mais barata pelas medições que há (Jest 356 s, Gradle 101 a 126 s, C# 36 s, Python 9,5 s no projeto gerado da fase 4), com as duas pilhas da mesma ferramenta em seguida.

**Correção do plano, a pedido do dono.** A primeira versão desta fila aplicava o método novo nas seis linguagens ainda sobre o motor da Forja, e só depois trocava pelas ferramentas. O dono corrigiu: onde há ferramenta coerente com o método do Google, a mutação é da ferramenta, e o motor da Forja não gera nem roda mutante ali. O motor fica só em Go, adaptado aos artigos. O que continua da Forja nas seis linguagens é a política do gate, em volta da ferramenta: dizer as linhas do diff, ler o relatório, mostrar um por linha e sete por arquivo, tirar o nó árido e dar o veredito.

**O que cada tarefa de ferramenta prova antes de qualquer código,** porque o levantamento não provou: que roda no Windows; que roda sem alterar o projeto (os plugins do StrykerJS, o plugin do JUnit 5 do PIT, o PIT no Gradle por script de inicialização); a sintaxe que restringe às linhas; os campos do relatório.

**Decisão minha dentro do plano,** para o dono vetar se quiser: onde a Forja escolhe o mutante, o operador da linha é sorteado com semente fixa por execução. O artigo sorteia; a escolha pelo histórico, do blog, pede dados que a Forja não tem. A semente existe para a retomada de uma execução dar o mesmo resultado.

## 16/11/2026 — tarefa 1 da fila da mutação: o método do Google no núcleo, com Go no motor da Forja

Sessão nova, no worktree `.claude/worktrees/mutacao-nova-abordagem`, a partir de `a1f39cf`. Commits `36ad0be` e `7de8335` (a correção da revisão de segurança), na branch `mutacao-nova-abordagem`, só na máquina. Só Go mudou de comportamento. Python, Java, C#, JavaScript e TypeScript continuam com a nota e as regras de antes, até a tarefa da ferramenta de cada uma.

O que mudou está nos commits e no guia (`docs/guia/gates/mutacao.md`, seção "Go: o método do Google"). Esta entrada guarda o que eles não dizem.

### Decisões minhas dentro da tarefa, para o dono vetar

Leituras das referências:

1. **Declaração de variável em Go não é árida para os operadores.** O apêndice diz que `var` e `:=` são nós áridos, e a razão que dá é o erro de compilação quando o comando é removido. A mesma frase, em Java, cobre a declaração de método; se árido ali quisesse dizer "nada dentro muda", nenhum código Java seria mutado. Li como isenção da remoção de comando, que é da tarefa 2. `x := a + b` ganha mutante.
2. **`return` não é árido.** O artigo diz que o `return` nunca é removido e que a expressão dentro dele é mutada. Um `if` que só retorna continua com a condição mutada.
3. **`case` com corpo só árido é árido com a condição,** porque o artigo lista `case` entre os compostos. Um `switch` com um caso que só registra e outro que calcula perde só o primeiro.
4. **Corpo vazio é árido.** "Todo o corpo é árido" vale para corpo sem nada.
5. **`log.Fatal` e `log.Panic` não são áridos:** encerram o programa.
6. **Regras de outras linguagens valem no equivalente de Go** (regra 7): o `print` de Python virou `fmt.Print*` e `println`; a mensagem de exceção de Java virou os argumentos de `errors.New`, `fmt.Errorf` e `panic`. O texto do `panic` é árido como expressão, não como comando: a condição que leva a ele continua mutada.
7. **Tempo:** além de `time.Sleep`, dos temporizadores de `time` e de `context.WithTimeout` e `WithDeadline`, é árida toda conta com uma unidade de tempo (`20 * time.Second`), que é o exemplo do blog. A espera por serviço pronto (o `Wait` do gRPC) não entrou: não achei forma geral em Go, e ela só importa para a remoção de comando.
8. **`len(x)` contra `0`:** o artigo fala de trocar `>` por `<`. O motor troca `>` por `>=`; a regra ficou "nunca vira comparação sempre verdadeira ou nunca verdadeira", nos dois lados.
9. **`<` por `!=` em laço** não precisa de regra: o motor nunca faz essa troca.
10. **O log é reconhecido pelo nome** (`log`, `logger`, `slog`, `klog`, `glog`, em pacote, variável ou campo) e pelo começo do nome do que é chamado (`Print`, `Debug`, `Info`, `Warn`, `Error`, `Trace`). Um registrador com outro nome não é reconhecido, nem o que vem de uma chamada (`log.With(k).Print(...)`), nem `logger.Log(...)`.

Desenho:

11. **As famílias são as trocas que o motor já fazia,** classificadas: aritmética em AOR, comparação e igualdade em ROR, lógica em LCR, e negação, booleano e `0`/`1` em UOI. Cada família tem menos trocas que a do artigo (o AOR do artigo também troca `a + b` por `a`; o motor só troca o operador).
12. **As sete linhas de um arquivo são sorteadas** com a mesma semente. As referências não dizem como as sete são escolhidas.
13. **A semente é a identificação da execução,** e o sorteio usa o texto da linha, não o número. Assim o mutante mostrado ao autor de testes é o mesmo julgado depois da resposta, mesmo que o arquivo mude em volta.
14. **Só Go tem tabela de nó árido.** O mecanismo é um, e a tabela de cada uma das outras cinco gramáticas entra com a tarefa da ferramenta dela, onde pode ser provada.
15. **"Cobrado uma vez" é por tarefa.** Depois da primeira rejeição por mutante vivo, nenhuma tentativa da tarefa é reprovada por mutante vivo.
16. **A resposta `not_useful` é casada pelo alvo** (`arquivo:linha`, como o achado mostra). Resposta sobre o que não está vivo é ignorada. O motivo é cortado em 500 caracteres e, como as premissas, não passa pela redação.
17. **A linha árida sem teste continua reprovando,** porque o contrato diz que a regra da linha sem teste não muda. No método do Google a linha sem cobertura só não é mutada.
18. **`min_score` continua aceito para Go na política,** sem efeito. Sai no fecho da leva, com as outras linguagens.

### Medições

`MutationCheck.evaluate` em segundos, duas rodadas, uma execução de cada vez, máquina parada, com o medidor de Go da fase 4 da leva de desempenho (`%LOCALAPPDATA%\forja-fase4\go\medir.py`). "Antes" é `a1f39cf`.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (o dos testes `slow`: um caso aprovado, um rejeitado) | 5,50 / 5,43 | 5,50 / 5,36 | igual: aprovado, e rejeitado em `calc.go:8` |
| Gerado (12 funções novas, 300 testes em 30 arquivos) | 8,89 / 8,77 | 4,19 / 4,22 | rejeitado nos dois; antes 13 sobreviventes de 36 mutantes, depois 2 de 7 |

No gerado, os 2 vivos de depois (`calc.go:54` e `calc.go:81`) estão entre os 13 de antes, em duas das três funções que os testes só chamam. As rodadas rodaram no Python 3.13 que o `uv sync` pôs no worktree; o ambiente foi refeito em 3.12 depois.

### Conclusões

- **Sem perda de tempo, e ganho onde há mais de sete linhas:** igual no projeto pequeno, 2,1 vezes mais rápido no gerado.
- **Sete por arquivo esconde linha fraca.** No gerado, uma das três funções só chamadas não teve linha sorteada. É o método: o que se perde é o que o Google aceita perder para o achado caber na revisão. Outra semente sorteia outras linhas.
- **Mutante equivalente deixou de ser cobrado para sempre.** Antes, `a - 0` por `a + 0` baixava a nota em toda tentativa. Agora é cobrado uma vez, e o autor de testes pode responder que não é útil.
- **O contrato para as ferramentas está posto no núcleo:** um achado por mutante vivo com arquivo e linha, `LIVE_MUTANT`, `charged`, `Approved.notes`, `not_useful` e a seção do resumo não sabem de linguagem. O que cada tarefa de ferramenta traz é quem gera e roda os mutantes, e a tabela de nó árido da gramática.

### Achados fora da tarefa, não tratados

- **Em `observation`, o achado de um gate não chega a lugar nenhum que eu tenha achado.** `PipelineOutcome.reports` não tem quem o leia em `src`. O guia diz "só aparece no relatório". Vale para todo gate em observação, e a mutação nasce em observação.
- **A etapa extra do autor de testes recebe as instruções de quem escreve teste para um defeito** ("todo teste declarado tem de FALHAR no código de agora"), em `agent_runner.py`, `_instructions`. Na etapa extra o teste tem de passar. Já era assim na devolução por linha sem teste.

### Verificação

- Não rodou: a suíte completa com `slow`; os testes `slow` de mutação de Python, Java, C# e TypeScript (o caminho delas no gate não mudou, e a suíte rápida tem um teste que o afirma); a mutação dos outros arquivos de `src` tocados (`checks/mutation.py`, `checks/each.py`, `mutation/sites.py`, `mutation/model.py`, `orchestrator/task_cycle.py`, `orchestrator/summary.py`, `orchestrator/measurer.py`, `core/gates/models.py`, `core/artifacts/llm_output.py`); execução com agente real, e com ela o caminho de `blocking` de ponta a ponta com uma CLI de verdade; Linux e macOS.

## 16/11/2026 — tarefa 2 da fila da mutação: a remoção de comando (SBR) em Go, no motor da Forja

Sessão nova, no worktree `.claude/worktrees/mutacao-nova-abordagem`, a partir de `557f020`. Commit `e282378`, na branch `mutacao-nova-abordagem`, só na máquina, feito quando o dono pediu. Só Go mudou de comportamento. O contrato não mudou.

O que mudou está no commit e no guia (`docs/guia/gates/mutacao.md`, seção "Remoção de comando (SBR)"). Esta entrada guarda o que eles não dizem.

### Decisões minhas dentro da tarefa, para o dono vetar

Leituras das referências:

1. **O que Go não compila não vira mutante.** O apêndice tira `return`, declaração e rótulo pelo erro de compilação que a remoção causa, e diz o que Go tem de particular: "deleting the only statement using a variable in Go will result in a compilation error in the line declaring the variable". Ele usa isso para justificar a declaração árida, e não diz que deixa de apagar o único uso. Levei o princípio até lá: um mutante que não compila morre pela compilação, com qualquer teste, e ocupa o único mutante da linha. Sem essa regra, 9% das remoções possíveis nos pacotes medidos abaixo não compilariam.
2. **`panic(...)` e a atribuição de um erro saem.** Em Java o apêndice não apaga `throw` porque "can cause compilation errors". Em Go esse erro é o "missing return", que a regra do fim de função já cobre. Sem o `panic` ou sem `err = errors.New(...)` o erro deixa de existir, e isso um teste confere. O texto do erro continua árido (decisão 6 da tarefa 1).
3. **O comando que só reserva memória ou só diz quanto tempo não sai:** `buf = make(...)`, `espera = 20 * time.Second`, `<-time.After(d)`, `t = time.NewTimer(d)`, `time.AfterFunc(d, f)`, `ctx, stop = context.WithTimeout(...)`. O apêndice fala de apagar a linha tanto quanto de mudar o valor ("deleting this line or changing the allocation size"), e diz que mutação de tempo é evitada. Na tarefa 1 essas eram expressões áridas num comando que não era árido; agora o comando feito só delas também não sai. Um comando que faz mais alguma coisa sai (`a = len(make([]int, b))`).
4. **`break`, `continue` e `fallthrough` saem.** O apêndice não os exclui, e são comandos. Com rótulo, só quando há outro salto para o mesmo rótulo.
5. **O `if` ou o laço que tem um `return` dentro sai inteiro.** O `return` nunca é apagado como comando, e o apêndice diz que "both the if statement and its block can be fully removed by SBR"; o exemplo da consulta a cache é um `if` com `return` removido.
6. **O corpo de uma função não é esvaziado.** É da declaração, e declaração não é mutada. O `case` não tem bloco na gramática de Go: os comandos dele saem um a um.

Desenho:

7. **O mutante fica na linha em que o comando começa,** e só existe se essa linha é da tentativa. Um `if` cuja linha mudou sai com o corpo inteiro, mesmo que o corpo seja antigo.
8. **Na linha do `if`, o SBR é o `if` inteiro;** o bloco só é o mutante quando o `if` não pode sair. É a regra da tarefa 1: da família sorteada, o primeiro sítio da linha na ordem do arquivo. O caso comum é `x, err := f(); if err != nil { return err }`: tirar o `if` deixaria `err` sem leitura, e o que sai é o bloco.
9. **O bloco conta como executado pela linha do primeiro comando de dentro.** A linha em que ele abre é a do `if`, que o perfil de Go dá como executada mesmo quando o bloco não roda.
10. **A leitura das variáveis é por nome, com os escopos de Go e sem tipos.** Onde um nome é chave de um literal de struct e também variável, a conta erra. O erro custa um mutante: sai um que não compila (morre, e nada é cobrado), ou deixa de sair um que compilaria.
11. **O nome de um pacote importado sem apelido é procurado nos dois últimos trechos do caminho,** sem o que um nome não pode ter (`yaml` de `yaml.v3`, `multierror` de `go-multierror`, `chi` e `v5` de `chi/v5`). O último trecho de qualquer import vale antes do penúltimo de outro: `unicode` é o import desse caminho, e não o de `unicode/utf8`. O nome de verdade é o que o pacote declara, e a Forja não o lê.
12. **SBR só entra em `productive()`,** que é a lista do método. Em `discover()` mudaria a nota das outras cinco linguagens e a conta de linha sem teste, que o contrato diz que não muda.

### A prova de que o que sai compila

Um script copia pacotes da biblioteca padrão de Go 1.27.4 para um módulo próprio, tira um comando ou bloco de cada vez e roda `go build` do pacote. Dos 22 pacotes escolhidos, 17 compilam sozinhos fora da biblioteca; os outros 5 dependem de pacotes internos e ficaram de fora.

| O que foi tirado | Tentados | Compilam |
| --- | --- | --- |
| Sítios SBR que a Forja faz, 25 por pacote, de 8065 nos 17 pacotes | 425 | 425 |
| Remoções que a Forja recusa pelas regras de compilação, 25 por pacote, em 5 pacotes (`bufio`, `encoding/csv`, `text/scanner`, `go/scanner`, `flag`) | 115 | 0 |

Nesses 5 pacotes havia 1789 remoções possíveis pelo tipo do comando, e as regras de compilação recusaram 157 (9%). Os números da tabela são do código final.

### Medições

`MutationCheck.evaluate` em segundos, duas rodadas, uma execução de cada vez, máquina parada. "Antes" é `557f020`. Os dois primeiros projetos são os da fase 4 da leva de desempenho, com o mesmo medidor (`%LOCALAPPDATA%\forja-fase4\go\medir.py`). O terceiro é desta tarefa.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (um caso aprovado, um rejeitado) | 5,72 / 5,64 | 5,46 / 5,65 | igual: aprovado, e rejeitado em `calc.go:8` |
| Gerado (12 funções novas, 300 testes em 30 arquivos) | 4,54 / 4,31 | 4,29 / 4,30 | igual: rejeitado em `calc.go:54` e `calc.go:81` |
| Só comandos (12 funções novas de dois comandos, `s.sum += a` e `s.calls++`, 36 testes; os de três funções só chamam) | 0,83 / 0,78 | 4,00 / 3,80 | antes aprovado, sem nenhum mutante; depois rejeitado em `calc.go:20` |

### Conclusões

- **Sem perda nos projetos da fase 4:** mesmo tempo e mesmo veredito. Neles toda linha já tinha um operador para trocar, e o SBR só entrou no sorteio.
- **O terceiro projeto mostra o que o SBR é para:** um arquivo só de comandos era aprovado em menos de um segundo porque nenhum mutante era feito, com três funções que os testes só chamavam. Agora sete mutantes rodam e um deles vive. O tempo a mais é o desses sete mutantes, e o limite de sete por arquivo é o teto dele.
- **Sete por arquivo esconde linha fraca, como na tarefa 1.** No terceiro projeto, das seis linhas das três funções só chamadas, uma foi sorteada.
- **A regra de compilação é o que faz o SBR valer em Go.** Sem ela, uma em cada onze remoções morreria pela compilação e contaria como teste bom.
- **Custo conhecido, não tratado:** tirar o comando que faz um laço andar (`i++` num `for` sem cláusula) ou esvaziar o corpo de um `for` sem condição dá um mutante que não termina. Ele morre por tempo, depois de dez vezes a duração da base (no mínimo 2 s), e é julgado de novo sozinho. As referências não falam disso.

### Achados fora da tarefa, não tratados

- `scripts/mutate.py` acusa 2 sítios de `mutation/sites.py` em linhas que nenhum teste rápido executa. Estão em código que esta tarefa não tocou; não conferi quais são.
- A revisão independente de `mutation/removal.py`, por um agente de leitura, deixou dois pontos registrados e não tratados, de custo desprezível segundo o próprio agente: o pacote usado só num parâmetro de tipo (`func F[T pkg.C]()`) não é visto como uso, e `.parent` no tree-sitter custa a profundidade do nó.

### Verificação

- Não rodou: a suíte completa com `slow`; os testes `slow` de mutação das outras cinco linguagens (o caminho delas não mudou: `discover()` é o mesmo); `scripts/mutate.py` com `--mutate-all`; execução com agente real; Linux e macOS.

### Material fora do repositório

Em `%LOCALAPPDATA%\forja-fase4\go`, ao lado do medidor da fase 4: `tarefa2_medir_comandos.py` (o terceiro projeto), `tarefa2_compila.py` e `tarefa2_recusados.py` (a prova de compilação), `tarefa2_resultados.jsonl` e `tarefa2_compila.log`.

## 16/11/2026 — a máquina ficou sem memória no meio da tarefa 3, e o diário fica só com o que está aberto

Sessão de diagnóstico, sem mudança de código. A sessão da tarefa 3 parou às 10:33 sem resposta. Esta levantou o que houve, mudou duas configurações da máquina a pedido do dono e reescreveu o diário.

### O que houve

- Às 10:33:06 o Windows ficou sem memória virtual: o log do sistema tem "Out of Virtual Memory" e, nos serviços, "The paging file is too small for this operation to complete". O limite era de 51,2 GB: 31,2 GB de RAM e 20 GB de arquivo de paginação, em modo automático. Em 20 segundos caíram o Chrome, o OneDrive, o shell do Windows e o Process Lasso. O dono reiniciou a máquina às 10:34.
- O comando da tarefa 3 que rodava era `scripts/mutate.py --max-workers 8`, na fase de cobertura por teste: oito execuções da suíte rápida com `coverage` ao mesmo tempo. Ele terminou com `sqlite3.OperationalError: disk I/O error` em `target/coverage/python/.coverage.part-2`. Nenhum mutante tinha rodado.
- **O que consumiu a memória não foi achado.** O Windows não guarda o consumo por processo. A mesma fase tinha passado duas vezes na mesma sessão, em 298 s e em 250 s. Com a máquina em repouso e sem navegador, 16,8 GB já estavam comprometidos.
- **É a terceira vez em três dias,** pelo log do Windows e pelas transcrições das sessões: em 14/11 às 15:43, uma medição do gate com 24 workers junto com um job em segundo plano no `forja-verif`; em 15/11 às 19:03, quatro subagentes com build e teste em paralelo e uma medição na sessão principal; e esta.
- O Process Lasso, que o dono apontou como causa, não foi: nenhuma função de memória dele estava ligada, e ele caiu com os outros programas.

### O que mudou na máquina, a pedido do dono

- **Arquivo de paginação fixo de 64 GB em `C:`.** O limite de memória comprometida passa a cerca de 95 GB. Conferido depois do reinício das 11:50: o arquivo tem 64 GB alocados, o modo automático está desligado e o limite é de 95,2 GB.
- **ProBalance do Process Lasso desligado** (`OocOn=false` no `prolasso.ini` do perfil "Best Settings"; a cópia do arquivo anterior é `prolasso.ini.bak-20261116`, na mesma pasta). Em 11 horas ele tinha baixado a prioridade de processos 2188 vezes, quase todas em `python.exe`, `git.exe`, `dotnet.exe`, `go.exe`, `node.exe` e `java.exe`, no meio de testes e de medições. Conferido depois do reinício das 11:50: o Process Lasso regravou o arquivo e manteve `OocOn=false`, o log dele registrou "Configuration file loaded" e, em 105 linhas até as 12:27, nenhuma ação do ProBalance.

### Conclusões

- **Um comando só, com paralelismo por dentro, bastou para esgotar a memória.** As regras de um processo pesado de cada vez não cobrem esse caso.
- **As medições deste diário até aqui foram feitas com o ProBalance ligado,** mudando a prioridade dos processos de teste no meio da execução. Quanto isso pesou nos tempos não foi medido. Uma comparação com o "antes" medido em outro dia mistura as duas condições; a tarefa 3 mediu o "antes" e o "depois" do projeto pequeno na mesma sessão.
- **Sem explicação:** o log do Windows tem cinco desligamentos sem encerramento limpo (Kernel-Power 41), três em 13/11, um em 09/11 e um em 24/10, sem aviso de memória nesses dias.

### O que foi feito no diário

Decisão do dono: o diário não guarda entrada do que já foi entregue e não deixa dúvida para a sessão seguinte.

- **Saíram as 28 entradas de 11/11 a 15/11/2026** e a narrativa da primeira limpeza do diário. Ficou a lista dos títulos, em "Entregue até 15/11/2026".
- **O que essas entradas tinham e ainda vale ficou em "O que continua valendo":** seis decisões do dono, o que é preciso para rodar nesta máquina e a tabela do "antes" da fase 4, que o plano da fila da mutação cita. Um agente de leitura leu as 28 entradas por inteiro e apontou o que se perderia; os trechos apontados foram abertos por mim antes de entrar.
- **"Pendências abertas" virou seção própria.** Saiu dela "a pergunta dos pilares de teste contra o gate de mutação", que a decisão 3 da mudança de referência substituiu. Entraram os limites e restos que as entradas registravam fora da lista, num grupo novo. Os dois itens que mandavam ler uma entrada (os achados da fase 3 e os pontos das leituras do suporte por linguagem) passaram a trazer o texto.
- **Das entradas da mudança de referência e das tarefas 1 e 2 saiu o que está nos commits e no guia:** o orçamento, o que foi lido, as tabelas de arquivos mudados, a lista de testes novos, o passo a passo do veredito, a lista do que sai e do que não sai na remoção de comando, a revisão de segurança da tarefa 1, a revisão independente da tarefa 2, o que passou na verificação e as seções "Para retomar". Ficaram as decisões do dono, o método, a tabela das ferramentas, o plano, o contrato, a fila, as decisões para o dono vetar, a prova de compilação, as medições, as conclusões, os achados não tratados, o que não rodou e o material fora do repositório.
- O arquivo tinha 1779 linhas e ficou com 535. O texto cortado está em `927a809`.

### Verificação

Só este arquivo mudou nesta sessão. `ruff check .` no worktree, com as mudanças da tarefa 3 na árvore: limpo. Os testes não rodaram nesta sessão.

## 16/11/2026 — tarefa 3 da fila da mutação: JavaScript e TypeScript com Jest pelo StrykerJS

Duas sessões no worktree `.claude/worktrees/mutacao-nova-abordagem`, a partir de `927a809`. A primeira escreveu o código, os testes, o guia e as medições, das 09:08 às 10:33, e parou quando a máquina ficou sem memória (entrada anterior). A segunda, depois do reinício, conferiu as duas mudanças da máquina, repetiu a mutação da própria Forja e rodou a verificação. Commit `bc76b50`, na branch `mutacao-nova-abordagem`, só na máquina, feito quando o dono pediu. Só projeto de JavaScript ou TypeScript com Jest mudou de comportamento. O contrato não mudou.

O que mudou está no commit e no guia: `docs/guia/gates/mutacao.md`, seção "JavaScript e TypeScript com Jest: o StrykerJS", e `docs/guia/instalacao.md`. Esta entrada guarda o que eles não dizem.

### Ponto para o dono, antes da tarefa 4

A medição mostrou **perda no projeto pequeno de Jest** (13,4 s contra 10,4 s) e **ganho no projeto gerado** (22 s contra 356 s). O plano diz que medição com perda para a fila e volta ao dono. A primeira sessão seguiu sem levar o ponto, e a fila parou aqui até a decisão.

**Decisão do dono, em 16/11/2026: aceitar a perda.** A tarefa 4 (Vitest, com a mesma ferramenta) pode começar. A regra do plano não mudou: a medição de cada tarefa seguinte que mostrar perda para a fila e volta ao dono.

### Decisões tomadas dentro da tarefa, para o dono vetar

A sessão que as tomou parou antes de escrevê-las. Estão aqui como o guia e o código do commit as mostram. Os motivos que ela não deixou escritos não foram reconstituídos.

1. **O StrykerJS que roda é só o que a Forja instala:** a versão 10.1.1, com o executor de Jest, por `npm ci --ignore-scripts` sobre um arquivo de travas que a Forja traz. Um `stryker` do usuário no `PATH` não é usado. Sem o da Forja, o gate fica inconclusivo.
2. **O mutante que nenhum teste executa (`uncovered`) conta como vivo.** Só acontece em linha que algum teste executa, porque a linha sem teste reprova antes.
3. **Os mutadores do StrykerJS foram repartidos pelas cinco famílias,** e sete ficaram desligados: `StringLiteral`, `ArrayDeclaration`, `ObjectLiteral`, `Regex`, `MethodExpression`, `OptionalChaining` e `ArrowFunction`. A tabela está no guia.
4. **Arquivo cujo nome o StrykerJS lê como padrão deixa o gate inconclusivo** (`app/[id]/page.ts`, das rotas do Next.js): ele recusa padrão com faixa de linhas.
5. **O limite de tempo de cada mutante é o do StrykerJS, e o mutante que estoura conta como morto.** A conferência de máquina ocupada não existe ali; o contrato só a mantém onde o motor é da Forja.
6. **O StrykerJS inteiro tem uma hora para terminar e roda em prioridade baixa.**
7. **Os executores de teste do StrykerJS ficam limitados ao número de linhas da tentativa,** quando elas são menos que os processadores. Sem isso ele abria 23 executores para 2 mutantes.
8. **Comparar `.length` ou `.size` com `0` nunca vira comparação sempre verdadeira ou nunca verdadeira,** mesmo em código que não é árido.
9. **Projeto com Vitest, ou com Vitest e Jest juntos, continua no motor da Forja, com a nota,** até a tarefa 4.

### O que a primeira sessão relatou, não conferido de novo

- A instalação do StrykerJS fora do projeto levou 8,9 s, com a integridade conferida. Ela não traz o pacote `typescript`, que o StrykerJS pedia ao lado dele para reescrever o `tsconfig.json`.
- A mutação de `mutation/tool.py`, `core/reports/mutation_readers.py` e `checks/mutation_tool.py` teve 13 vivos na primeira passada, tratados; na segunda, todos os mutantes mortos. Esses três arquivos de `src` não mudaram depois disso.

### Medições

Feitas pela primeira sessão, antes do reinício, com o ProBalance do Process Lasso ainda ligado. Não foram repetidas. Do arquivo `%LOCALAPPDATA%\forja-fase4\typescript\tarefa3\resultados.jsonl`: segundos por projeto, com o medidor `medir.py` da mesma pasta, uma execução de cada vez. "Antes" é o código de `927a809`, numa árvore à parte.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (um caso aprovado, um rejeitado) | 10,45 / 10,42 | 13,81 / 13,44 | igual: aprovado, e rejeitado em `calc.ts:6` |
| Gerado | 356,3, da fase 4 da leva de desempenho; não medido de novo | 22,89 / 21,71 | rejeitado, com sete achados em `src/calc.ts` |

- A primeira rodada do "depois" no projeto pequeno (13,81) é de antes do limite de executores; a segunda (13,44), de depois.
- O "antes" e o "depois" do projeto pequeno são da mesma sessão. O "antes" do gerado é de 15/11.

### A memória na rodada que tinha caído

A rodada que esgotou a memória às 10:33 foi repetida com `--max-workers 4`, com a memória comprometida amostrada a cada 5 s.

- A fase de cobertura por teste levou 370 s, em quatro execuções da suíte rápida ao mesmo tempo.
- O pico de memória comprometida foi de 22,7 GB, contra 19,9 GB no começo da rodada. O limite agora é de 95,2 GB.
- O `python` não apareceu entre os quatro nomes de processo que mais comprometiam memória em nenhuma das 104 amostras; o maior foi o Chrome, com cerca de 3 GB.
- **O que esgotou a memória em 16/11 continua sem ser achado.** Com quatro execuções o caso não se repetiu. Com oito não foi tentado de novo.

### Conclusões

- **Ganho de 356 s para 22 s no projeto gerado,** a pilha mais cara das medições da fase 4.
- **Perda de cerca de 3 s no projeto pequeno** (1,5 s por julgamento). A primeira sessão a atribuiu ao custo fixo de partida do StrykerJS; a causa não foi isolada por medição.
- **Sai do motor o que só servia ao Jest:** `jest_linhas_reporter.cjs`, `jest_linhas_setup.cjs` e `jest_sequencer.cjs`. Com isso saíram de "Pendências abertas" os dois itens do Jest com `line_tests`.
- **Na remoção de comando o StrykerJS faz menos que o motor de Go:** só tira bloco, chamada e `throw new`. Está no guia, como limite da pilha.

### Achados fora da tarefa, não tratados

- `scripts/mutate.py` acusa 2 sítios de `toolchain/install.py` em linhas que nenhum teste executa. São as linhas 255 e 331, os ramos de quando o sistema não é o Windows (`bin/python` e o `chmod` do executável), do commit `91ab6c0`. Nesta máquina nenhum teste passa por elas.
- O `scripts/mutate.py` diz quantos sítios ficaram sem teste e não diz em que linhas. As duas acima saíram do `coverage report` sobre `target/coverage/python/.coverage`.

### Verificação

Tudo depois do reinício, no código do commit, um comando de cada vez.

- Mutação da própria Forja, `scripts/mutate.py --max-workers 4`: `mutation/arid.py` (129 mutantes), `mutation/executor.py` (24) e `core/reports/models.py` (17), em 527 s; `languages/typescript/adapter.py` (44) e `toolchain/install.py` (57), com `--reuse-coverage`, em 251 s. Todos os mutantes mortos.
- `uv run ruff check .`: limpo.
- `uv run mypy`: acusou `tests/checks/test_mutation_tool.py:206` (`mutation_tool.os` não é exportado); o teste passou a usar o `os` que já importava. Depois, limpo, em 669 arquivos.
- Suíte rápida, `-n 8`: 10530 aprovados e 41 pulados, em 235 s.
- Testes `slow` de `tests/languages/typescript`, com o StrykerJS de verdade: 31 aprovados, em 131 s.
- Não rodou: a suíte completa com `slow`; os testes `slow` das outras linguagens; a mutação dos outros arquivos de `src` que a tarefa mudou (`checks/mutation.py`, `checks/tooling.py`, `cli/session.py`, `core/adapters/language.py`, `core/adapters/scoped.py`, `core/reports/formats.py`, `core/reports/readers.py`, `mutation/sites.py` e `toolchain/manifest.py`); `scripts/mutate.py` com `--mutate-all`; execução com agente real; Linux e macOS.

### Material fora do repositório

- Em `%LOCALAPPDATA%\forja-fase4\typescript\tarefa3`: `medir.py`, `prova.py`, `prova_nome.py`, `prova_tempo.py`, `instalar.py`, `resultados.jsonl`, quatro relatórios do StrykerJS (`relatorio-*.json`), a árvore `antes` (o `src` e o `tests` de `927a809`) e as pastas `stryker`, `tools` e `lock`.
- Em `%TEMP%`: seis pastas `forja-mutants-*`, de 14/11 a 16/11 (uma é da rodada das 12:38 de 16/11), e as pastas `forja-fase4-jest-*` das medições, que a primeira sessão deixou e não foram conferidas agora.

## 16/11/2026 — formato e lint em Java e em TypeScript e JavaScript sem ferramenta declarada: feito em `correcoes-p0` por engano e trazido para esta branch

Primeiro item da fila do suporte por linguagem. O que mudou está nos commits e no guia (`docs/guia/gates/tipos.md`, `comandos.md` e `instalacao.md`). Esta entrada guarda o que eles não dizem. O texto longo da sessão está em `git show 3be17c4:DIARIO.md`.

### O engano de branch

- A sessão abriu no checkout principal, em `correcoes-p0`. O diário de lá não citava esta branch, e eu não listei branches nem worktrees antes de começar. "Leia o diário e continue" era o diário daqui.
- O trabalho ficou em cinco commits de `correcoes-p0`, só na máquina: `5a53480` (Java), `9f440d1` (injeção de argumento), `479fd4f` (TypeScript e JavaScript), `4543d93` (um teste) e `3be17c4` (o diário de lá).
- **Trabalho pago duas vezes:** lá eu escrevi um tipo `npm` para o instalador, sem saber que a tarefa 3 da fila da mutação já tinha escrito um aqui.
- O dono mandou trazer tudo para cá. Entrou pelo commit de merge que traz esta entrada, com conflito em nove arquivos. `correcoes-p0` continua com os cinco commits.
- **O prejuízo, medido:** o tipo `npm` descartado com 249 linhas de teste, e cerca de 1 h 07 min para validar, resolver os conflitos e verificar de novo. Em tokens não foi medido.

### Decisões do dono

- **O que o `CLAUDE.md` desta branch diz sobre mutação é a verdade para o tema,** e não se questiona: vale para as ferramentas com que a Forja conduz um projeto e para o desenvolvimento da própria Forja.
- **Um diário só, o desta branch.** O `DIARIO.md` de `correcoes-p0` virou um aviso que aponta para cá (`ae26b21`); o texto que estava lá fica no histórico (`git show 3be17c4:DIARIO.md`). Esse commit entrou aqui por um merge que mantém a árvore desta branch, para o diário não conflitar quando esta branch for para lá.
- **A perda da tarefa 3 da fila da mutação está aceita,** e a tarefa 4 pode começar (entrada da tarefa 3).
- **Modo manual só para a parte que roda ferramenta recém-baixada.** No modo automático o classificador de permissões recusou a execução do `google-java-format` baixado, e eu parei. O dono aprovou cada execução.

### O que ficou no merge

- **Um tipo `npm` só, o desta branch** (`_install_npm`, `_locked`, `_npm`). O meu saiu. Dele entraram duas coisas que o daqui não tinha: os outros arquivos que a Forja entrega para a ferramenta são copiados para a instalação (as regras do ESLint), e o marcador da instalação leva um checksum de tudo o que a Forja entrega para ela.
- **Efeito no StrykerJS:** o marcador de uma instalação anterior não tem esse checksum, e a ferramenta é instalada de novo uma vez. Daí em diante, mudar o arquivo de travas sem mudar a versão também reinstala.
- **Um lançador no `PATH` não vale por uma ferramenta de pacotes npm** (`cli/install.py`). Vale para as três; o `stryker-js` já se protegia pelo nome do executável.
- O adaptador de TypeScript recebe o StrykerJS, o Prettier e o ESLint da Forja; a operação de mutação não mudou.

### O que as ferramentas mostraram, rodando

- **`google-java-format` 2.0.0:** não aceita pasta, só arquivos; lê nomes de um arquivo (`@lista`) separados por espaço, e caminho com espaço quebra ali; não tem `--` para encerrar as opções.
- **PMD 7.29.0:** o formato `text` dá uma linha por achado e uma por arquivo que não leu; roda em Java 8 e em Java 21; sobre a raiz, entra em `target/`.
- **ESLint 10.15.0:** roda de fora do projeto com `--config`, e a configuração tem de ficar na pasta dos pacotes que importa. Por isso ela é copiada para a instalação, e não fica no pacote da Forja como a do StrykerJS.
- **A primeira tentativa de baixar pelo instalador falhou** com `CERTIFICATE_VERIFY_FAILED` no endereço para onde o GitHub redireciona; a segunda, um minuto depois, passou. Não investiguei.

### Conclusões

- **O commit `style:` do começo de toda execução reescreve o projeto inteiro** (`measurer.py`, `format_worktree`). Num projeto Java sem Spotless, a primeira execução reescreve todos os `.java` no estilo do Google; num projeto sem Prettier, todos os scripts. É o que já acontece em Python com o ruff. Eu tinha dito ao dono que só o arquivo tocado mudaria.
- **Por que não o Spotless:** sem declaração no `pom.xml` ou no `build.gradle` ele não roda, e não aceita pela linha de comando qual formatador usar.
- **Por que só o PMD:** o Checkstyle confere estilo e precisa de um conjunto de regras que o projeto não escolheu; o SpotBugs lê o projeto compilado. As regras iniciais do PMD rodaram sobre o código-fonte e apontaram defeito.
- **O Prettier da Forja, sobre o projeto inteiro, recebe só os scripts.** Sobre `.` ele reescreveria o README e o `package.json` de um projeto que nunca o escolheu. Provado: o README fora do formato fica como estava, e o `.prettierrc` do projeto é lido.
- **Um defeito meu, pego pela prova com a ferramenta:** a primeira configuração do ESLint só valia para JavaScript, e um `if` vazio num `.ts` passava. Os testes de unidade passavam todos.
- **Outro, pego pela revisão automática de segurança:** um arquivo chamado `--replace.java` ou `@x.java` seria lido pelo `google-java-format` como opção. Corrigido em `9f440d1`.

### Pontos para o dono

1. **O primeiro commit `style:` reescreve o projeto inteiro** em Java sem Spotless e em TypeScript ou JavaScript sem Prettier, e aplica as correções automáticas das regras recomendadas do ESLint (provada a de `no-extra-boolean-cast`; não levantei quais outras reescrevem código).
2. **As regras padrão são escolha minha:** `quickstart.xml` no PMD; `recommended` do `@eslint/js` e do `typescript-eslint` no ESLint, com os globais de Node, navegador, Jest e Vitest; o estilo padrão do `google-java-format` e do Prettier.
3. **A falta da ferramenta da Forja deixa o gate inconclusivo,** e com a política padrão a tarefa para, como em Go sem o `golangci-lint`. Vale agora para o formato também.
4. **`prettier` e `eslint` globais não contam,** só os que a Forja instala.
5. **O PMD pesa 134 MB** no download e 142 MB instalado. A licença é BSD de quatro cláusulas mais Apache 2.0, lida no arquivo que vem com ele.
6. **A fachada do agente diz "não se aplica"** quando falta a ferramenta da Forja, e o gate diz inconclusivo. Já era assim em Go sem o `golangci-lint`.
7. **Rodei `scripts/mutate.py --max-workers 8` duas vezes e a suíte completa com `-n 8`** em `correcoes-p0`, sem ter lido o aviso desta branch sobre a memória. Não houve incidente.

### Verificação

No worktree, com o merge resolvido e antes do commit dele, um comando de cada vez.

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` e `mypy` strict: limpos, 676 arquivos.
- Suíte rápida, `-n 8`: 10599 aprovados e 41 pulados, em 305 s.
- **Suíte completa com `slow`, `-n 8`, com o JDK 21 em `JAVA_HOME` e as cinco ferramentas da Forja no `PATH`: 10945 aprovados, 52 pulados, nenhuma falha, 32 min 37 s.** Os pulados: `dotnet-coverage`, `osv-scanner` e `semgrep` fora do `PATH`, os que pedem `FORJA_LIVE=1`, os que só valem em POSIX e o de `no-undef`, que não vale para TypeScript. Rodaram nela, com a ferramenta de verdade: o formato e o lint próprios em Java com Maven e com Gradle, em TypeScript e em JavaScript de módulos e de CommonJS; o reparo de ponta a ponta com formato e lint bloqueantes; e os testes do StrykerJS.
- `prettier`, `eslint` e `stryker-js` foram instalados pelo instalador desta branch, com o `npm ci` de verdade. `google-java-format` e `pmd` tinham sido instalados pelo instalador em `correcoes-p0`, com o mesmo código.
- Mutação da própria Forja, `scripts/mutate.py --max-workers 4`: `toolchain/install.py` (62 mutantes, 18 já mortos antes), `languages/typescript/adapter.py` (48), `languages/java/own.py` (12) e `languages/typescript/own.py` (5). Todos mortos. A cobertura por teste levou 428 s. Continuam os 2 sítios de `toolchain/install.py` em linha que nenhum teste roda nesta máquina (entrada da tarefa 3).
- Não rodou: a mutação dos outros arquivos de `src` do item (estão em "Pendências abertas"); Linux e macOS; execução com agente real; `forja instalar` e `forja doctor` pelo executável.

## 16/11/2026 — tarefa 4 da fila da mutação: JavaScript e TypeScript com Vitest pelo StrykerJS

Sessão nova, no worktree `.claude/worktrees/mutacao-nova-abordagem`, a partir de `d0fc0cb`. Commit `1115a43`, na branch `mutacao-nova-abordagem`, só na máquina, feito quando o dono pediu. Só projeto de JavaScript ou TypeScript com Vitest mudou de comportamento. O contrato não mudou.

O que mudou está no commit e no guia: `docs/guia/gates/mutacao.md`, seção "JavaScript e TypeScript: o StrykerJS", e `docs/guia/instalacao.md`. Esta entrada guarda o que eles não dizem.

### Ponto para o dono, antes da tarefa 5

A medição mostrou **perda no projeto pequeno de Vitest** (8,0 s contra 3,1 s) e **ganho no projeto gerado** (8,8 s contra 41 s). É o desenho da tarefa 3, com perda maior no pequeno. O plano diz que medição com perda para a fila e volta ao dono, e a decisão de 16/11 sobre a tarefa 3 manteve a regra para as tarefas seguintes. A fila parou aqui até a decisão.

**Decisão do dono, em 16/11/2026: aceitar a perda.** A tarefa 5 (Java com Gradle, PIT) pode começar. A regra do plano não mudou: a medição de cada tarefa seguinte que mostrar perda para a fila e volta ao dono.

A perda é o custo fixo de partida do StrykerJS, e não achei configuração que o baixe (medições abaixo).

### Decisões tomadas dentro da tarefa, para o dono vetar

1. **Um Vitest é instalado ao lado do StrykerJS.** O executor de Vitest dele importa `vitest/node` na carga, antes de procurar o Vitest do projeto, e sem um ao lado não carrega. O npm o traz sozinho, como dependência de par: Vitest 5.1.0, com Vite 8.3.8 e Rolldown 1.2.19. A instalação do `stryker-js` passou de 54 MB para 95 MB, e de 2 para 3 pacotes declarados (197 instalados no Windows).
2. **O Vitest que roda os testes é o do projeto.** É o que o código do executor faz (`vitest-wrapper`: procura a partir da pasta em que roda). Li no código; não provei com um projeto de Vitest mais antigo que o da Forja.
3. **Só o executor do projeto é carregado** (`plugins` na configuração da Forja). Por padrão o StrykerJS carrega todo plugin ao lado dele, e o de Vitest carregaria o Vitest num projeto de Jest. Vale para o Jest também.
4. **`vitest.related` desligado,** pelo motivo do `enableFindRelatedTests` do Jest na tarefa 3: a escolha por importação perde o teste que chega ao código por outro caminho, e a cobertura por teste já diz que testes rodar.
5. **Com Vitest e Jest no mesmo projeto, o StrykerJS roda com o Vitest,** que é quem roda os testes ali.
6. **O `pool` do Vitest fica o padrão do executor do StrykerJS (`threads`),** qualquer que seja o do projeto. Não mexi: é a ferramenta como ela é. Está no guia como particularidade.
7. **O filtro por teste e os testes de cada linha saíram do adaptador de TypeScript,** com `vitest_forja.config.mjs`, `vitest_linhas.mjs` e `vitest_setup.mjs`. Só o motor os pedia, e o motor não roda mais mutante de JavaScript nem de TypeScript. A chave `line_tests` não tem mais efeito nessas linguagens.
8. **As regras de TypeScript do motor (`mutation/sites.py`) ficam até a tarefa 9.** Ainda dizem que linha tem ponto de mutação, para a regra da linha sem teste.
9. **O teste que guarda as travas do npm passou a aceitar pacote com script de instalação quando ele é de um sistema em que a Forja não instala nada.** O único caso é o `fsevents`, opcional do Vite, só de macOS; o npm não o instala no Windows nem no Linux. Para os dois sistemas do manifesto a regra é a de antes: nenhum pacote com script.
10. **O projeto de TypeScript de `tests/checks/test_real_languages.py` recebe o StrykerJS da Forja,** como a sessão faz. Sem ele a mutação daquele pipeline ficaria inconclusiva.

### O que a ferramenta mostrou, rodando

- **Roda no Windows, de fora do projeto,** com as mesmas faixas `arquivo:primeira-última` e o mesmo relatório do Jest. O leitor do relatório e as regras de nó árido da tarefa 3 serviram sem mudança.
- **Deixou um `stryker-setup-1.js` na pasta em que roda,** nas provas com dois executores. Na Forja essa pasta é a cópia.
- **Quando nenhum teste executa nenhum mutante, o relatório diz `Survived`, com todos os testes rodados, e não `NoCoverage`.** Na Forja o caso não chega lá: a linha sem teste reprova antes.
- **O custo fixo:** no projeto pequeno, o StrykerJS sozinho levou 2,7 s com um executor e 2,9 s com dois ou com quatro, duas rodadas cada. Carregar todos os plugins ou só o de Vitest deu o mesmo tempo (2,7 s). `stryker --version` leva 0,7 s, e importar `vitest/node`, 0,2 s.

### Medições

`MutationCheck.evaluate` em segundos, duas rodadas, uma execução de cada vez, máquina parada, com o ProBalance do Process Lasso desligado. "Antes" é `d0fc0cb`, numa árvore à parte, e "antes" e "depois" são da mesma sessão. Medidor: `%LOCALAPPDATA%\forja-fase4\typescript\tarefa4\medir.py`, o da tarefa 3 com o Vitest.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (um caso aprovado, um rejeitado) | 3,17 / 3,03 | 8,24 / 7,82 | igual: aprovado, e rejeitado em `calc.ts:6` |
| Gerado (12 funções novas, 300 testes em 30 arquivos) | 39,94 / 42,10 | 9,00 / 8,50 | rejeitado nos dois; antes 13 sobreviventes e a nota, depois 7 achados |

- No gerado, os 7 achados de depois são as linhas 2, 3 e 5 de `src/calc.ts` (a função `f0`, em que somar ou subtrair zero dá o mesmo: mutantes equivalentes), 52 e 54 (`f7`) e 79 e 80 (`f11`). Antes, os 13 sobreviventes estavam nessas linhas e em mais cinco: 23, 24 e 26 (`f3`), 51 e 82; a linha 2 tinha dois. `f3`, `f7` e `f11` são as funções que os testes só chamam.
- O "antes" da fase 4 da leva de desempenho, de 15/11, era 3,4 / 3,3 no pequeno e 35,9 / 40,7 no gerado.

### Conclusões

- **Ganho de 4,7 vezes no projeto gerado** (41 s para 8,8 s).
- **Perda de 4,9 s no projeto pequeno,** 2,4 s por julgamento. O julgamento passou de 1,5 s para 3,9 s, e o StrykerJS sozinho leva 2,7 s dele. O número de executores não muda esse tempo.
- **A perda é maior que a do Jest** (1,5 s por julgamento) porque o "antes" do Vitest era mais rápido: era a pilha em que o motor da Forja custava menos.
- **Sete por arquivo esconde linha fraca, como em Go.** No gerado, das 9 linhas das três funções só chamadas aparecem 4, e `f3` não aparece. Três dos sete achados são mutantes equivalentes de `f0`, que o autor de testes pode responder como "não útil".
- **JavaScript e TypeScript estão inteiros no método,** com os dois executores de teste. Do motor só restam para elas as regras que dizem onde há ponto de mutação.

### Achados fora da tarefa, não tratados

- **A instalação antiga do `stryker-js` não serve a projeto com Vitest.** `forja instalar` a refaz sozinho, porque o marcador leva o checksum das travas. Quem não rodar `forja instalar` depois de atualizar a Forja fica com o gate inconclusivo (`stryker-js ended with <código>`). Não conferi a mensagem nesse caso.
- **O checkout `correcoes-p0` e esta branch dividem `%LOCALAPPDATA%\forja\tools`.** A instalação do `stryker-js` lá é agora a desta branch; um `forja instalar` rodado de `correcoes-p0` a troca de volta.

### Verificação

No worktree, um comando de cada vez.

- `uv run ruff check .`, `ruff format --check src tests scripts/mutate.py` e `uv run mypy`: limpos, 674 arquivos.
- Suíte rápida, `-n 8`: 10589 aprovados e 41 pulados, em 254 s.
- Testes `slow` de `tests/languages/typescript`, `-n 4`, com o StrykerJS, o Prettier e o ESLint da Forja no `PATH`: 44 aprovados e 1 pulado, em 76 s. Neles o StrykerJS roda de verdade com Vitest e com Jest, em TypeScript e em JavaScript, e no projeto do modelo `calc-tool`.
- `tests/checks/test_real_languages.py`, os casos de TypeScript e de JavaScript, `-n 4`: 10 aprovados, em 212 s.
- O `stryker-js` foi instalado duas vezes pelo instalador desta branch, com o `npm ci` de verdade: na pasta da tarefa (7,3 s) e em `%LOCALAPPDATA%\forja\tools`, onde o marcador antigo fez a instalação ser refeita.
- Mutação da própria Forja, `scripts/mutate.py --max-workers 4`: `languages/typescript/adapter.py`, o único arquivo Python de `src` que a tarefa mudou, 43 mutantes, todos mortos. A cobertura por teste levou 408 s, a cópia sem alteração 115 s e os mutantes 108 s.
- Não rodou: a suíte completa com `slow`; os testes `slow` das outras linguagens; a mutação de `stryker_forja.config.mjs`, que o `scripts/mutate.py` não lê; `forja instalar` pelo executável; execução com agente real; Linux e macOS.

### Material fora do repositório

- Em `%LOCALAPPDATA%\forja-fase4\typescript\tarefa4`: `prova.py`, `medir.py`, `instalar.py`, `resultados.jsonl`, `mutate.log`, cinco relatórios do StrykerJS (`relatorio-*.json`), a árvore `antes` (o `src` e o `tests` de `d0fc0cb`) e as pastas `pacote` (o código do executor de Vitest), `stryker` e `tools`.
- Em `%TEMP%`: as pastas `forja-fase4-vitest-*` e `forja-tarefa4-*` que as medições e as provas tenham deixado; não conferi.

### Para retomar

- **Onde se trabalha:** no worktree `.claude/worktrees/mutacao-nova-abordagem`, branch `mutacao-nova-abordagem`. O checkout principal está em `correcoes-p0`, e o `DIARIO.md` de lá só aponta para este. O shell volta sozinho para o checkout principal entre um comando e outro: todo comando começa com `cd` para o worktree.
- **A tarefa 5 da fila da mutação é a próxima:** Java com Gradle, pelo PIT. O dono aceitou a perda da tarefa 4 no projeto pequeno. Uma sessão nova serve, com o plano, esta entrada e o guia. O contrato continua congelado.
- **No `scripts/mutate.py`, usar `--max-workers 4`:** é a condição em que a memória foi medida. Com oito, o que a esgotou em 16/11 não foi achado.
- **Seguinte na fila do suporte por linguagem:** instalar dependência nova só existe para PyPI (`checks/dependency_install.py`).
- **Modo automático:** o classificador recusou, na sessão do formato e do lint, executar um binário recém-baixado. Se a prova de uma ferramenta nova for recusada de novo, o caminho é o modo manual só para aquela parte. Nesta sessão nada foi recusado.
- **As ferramentas da Forja estão instaladas** em `%LOCALAPPDATA%\forja\tools`. Os testes `slow` que as usam são pulados sem elas no `PATH`. Para rodá-los, pôr na frente do `PATH`, só no comando: `tools\google-java-format\2.0.0`, `tools\pmd\7.29.0\pmd-bin-7.29.0\bin`, `tools\prettier\3.10.1\node_modules\prettier\bin`, `tools\eslint\10.15.0\node_modules\eslint\bin` e `tools\stryker-js\10.1.1\node_modules\@stryker-mutator\core\bin`.
- **Mudar a versão de uma ferramenta npm** é mudar o `package.json` em `src/forja/toolchain/npm/<nome>`, refazer as travas (`npm install --package-lock-only --ignore-scripts`) e pôr no manifesto o tamanho e o `dist.integrity` do pacote, em hexadecimal. Acrescentar um pacote ao `stryker-js` sem mudar a versão dele, como nesta tarefa, é só o `package.json` e as travas.

## 16/11/2026 — tarefa 5 da fila da mutação: Java com Gradle pelo PIT

Sessão nova, aberta no checkout principal e conduzida no worktree `.claude/worktrees/mutacao-nova-abordagem`, a partir de `c8e25a7`. Commit `4f1597f`, na branch `mutacao-nova-abordagem`, só na máquina, feito quando o dono pediu. Só projeto Java que o Gradle constrói mudou de comportamento. Java com Maven continua no motor da Forja, com a nota, até a tarefa 6. O contrato não mudou.

O que mudou está no código e no guia: `docs/guia/gates/mutacao.md`, seção "Java com Gradle: o PIT", e `docs/guia/instalacao.md`. Esta entrada guarda o que eles não dizem.

Orçamento declarado: 4 h, 8 núcleos na suíte rápida e 4 no `scripts/mutate.py`, cerca de 2 milhões de tokens. O tempo ficou dentro; os tokens não foram medidos.

### A medição não mostrou perda

Ganho nos dois projetos (tabela abaixo). Pela regra do plano a fila segue, e a tarefa 6 (Java com Maven, PIT) é a próxima.

**Decisão do dono, em 16/11/2026: "O PIT é o melhor mutator para java existente, não vejo como ele poderia trazer menos qualidade. PIT inteiramente aceito."** Veio em resposta aos três pontos que levei: o PIT não tem mutador de conector lógico e só remove chamada de método; roda a classe inteira do arquivo mexido; e o SHA-256 dos dois jars da Apache Commons foi calculado aqui. Leitura minha: os três estão aceitos como limites do PIT, e nenhum deles volta a ser levado ao dono na tarefa 6. Perguntei se "inteiramente" incluía os três mutadores de retorno do padrão do PIT que eu tinha desligado.

**Decisão do dono, em seguida: ligar.** `PRIMITIVE_RETURNS`, `EMPTY_RETURNS` e `NULL_RETURNS` estão ligados. Com isso todo mutador que o PIT liga por padrão roda. Eles não são de nenhuma das cinco famílias do Google, e o contrato dizia que o que a ferramenta tem a mais fica desligado: em Java o contrato cede à decisão do dono. No sorteio de um por linha contam com UOI. O resto da lista (decisões 6 a 8) continua para o dono vetar.

### Decisões tomadas dentro da tarefa, para o dono vetar

Como o PIT entra:

1. **O PIT roda pela linha de comando dele, como uma tarefa que um script de inicialização da Forja acrescenta ao build** (`forjaMutation`, em `init_scripts/mutation.init.gradle`). Não usei o plugin de Gradle do PIT (`info.solidsoft.pitest`): ele é de terceiro e teria de ser baixado do portal de plugins a cada execução, sem checksum da Forja. O build só entra para compilar e para dizer o classpath dos testes.
2. **O PIT que roda é só o que a Forja instala.** Um PIT do usuário não é procurado, como no StrykerJS.
3. **Tipo novo no manifesto de ferramentas, `jar`,** para a ferramenta que são vários arquivos de um repositório Maven. O manifesto traz o `.jar` da linha de comando; os outros cinco estão numa lista que a Forja traz (`toolchain/jars/pit/jars.json`), cada um com tamanho e SHA-256. A Forja mesma baixa e confere cada um, sem Maven nem Gradle. A lista entra no marcador da instalação.
4. **O SHA-256 dos dois jars da Apache Commons foi calculado aqui.** O Maven Central publica SHA-256 dos quatro jars do PIT, e conferi os quatro. Do `commons-text` e do `commons-lang3` publica só SHA-1: o SHA-256 da lista é o dos arquivos cujo SHA-1 conferiu com o de lá.
5. **Licenças conferidas no GitHub,** como o dono pede para ferramenta nova: `hcoles/pitest`, `pitest/pitest-junit5-plugin`, `apache/commons-text` e `apache/commons-lang`, todas Apache-2.0.

O que roda e o que conta:

6. **Mutadores por família,** na tabela do guia. Ligados: `MATH`; `CONDITIONALS_BOUNDARY`, `NEGATE_CONDITIONALS` e `REMOVE_CONDITIONALS`; `INCREMENTS`, `INVERT_NEGS`, `TRUE_RETURNS` e `FALSE_RETURNS`; `VOID_METHOD_CALLS` e `NON_VOID_METHOD_CALLS`.
7. **`NON_VOID_METHOD_CALLS` não é do grupo padrão do PIT, e entrou.** Sem ele uma linha como `lista.add(item);` não ganha mutante nenhum. Só conta quando a chamada é o comando inteiro; a chamada dentro de uma expressão roda e não aparece.
8. **Os mutadores experimentais ficaram desligados.** Dois deles tirariam comando: `EXPERIMENTAL_MEMBER_VARIABLE` (a atribuição a um campo) e `REMOVE_INCREMENTS` (`i++`). Sem eles a remoção de comando em Java é só de chamada.
9. **`TRUE_RETURNS` e `FALSE_RETURNS` contam como UOI** (o valor booleano trocado). `PRIMITIVE_RETURNS`, `EMPTY_RETURNS` e `NULL_RETURNS` eu tinha desligado, por não serem de nenhuma das cinco famílias; o dono mandou ligar (acima). `INLINE_CONSTS` continua desligado: não é do padrão do PIT.
10. **Não há LCR em Java.** O PIT não tem mutador de conector lógico. Fica registrado como limite da linguagem.
11. **O mutante que nenhum teste executa (`NO_COVERAGE`) conta como vivo,** como no StrykerJS. `NON_VIABLE`, `MEMORY_ERROR` e `RUN_ERROR` ficam fora: não são veredito dos testes.
12. **O PIT recebe as classes dos arquivos mexidos, e não linhas.** A classe é a do nome do arquivo, com o pacote lido da declaração `package` do próprio arquivo, e as que estão escritas dentro dela. Uma segunda classe de primeiro nível no mesmo arquivo fica sem mutante.
13. **Um arquivo cujo nome não é nome de classe deixa o gate inconclusivo.** O nome vai para uma linha de comando que passa pelo `gradle.bat`; só entra o que é identificador de Java.
14. **Os testes são dados ao PIT pelo que há no topo das pastas de classes de teste** (`com.*`). Um `*` solto é trocado pelo `java.exe` do Windows pelos arquivos da pasta em que roda.
15. **PIT que termina bem sem escrever relatório é "nenhum mutante".** O script escreve então um relatório vazio. Li no código do PIT: sem mutante ele sai antes de iniciar os ouvintes que escrevem o relatório.
16. **O plugin do JUnit 5 só entra com a JUnit Platform no classpath dos testes.** Com JUnit 4 o PIT roda sozinho. Se o projeto não declara o `junit-platform-launcher`, o script o resolve na versão da plataforma do projeto; esse caminho não foi provado, porque o Gradle 9 já exige a declaração.
17. **As threads do PIT são os `workers` da política,** nunca mais que as linhas da tentativa; sem a chave, uma por processador.
18. **O PIT é a ferramenta de todo projeto de Gradle,** com JUnit 5 ou com JUnit 4.

Como o achado é localizado, sem coluna:

19. **O nó do mutante é procurado na linha, pelo que o mutador altera.** Com um lugar possível, o achado mostra a alteração como código (`a - b -> a + b`). Com mais de um, mostra o comando da linha e a frase do PIT: nada diz em qual deles foi, e o achado não adivinha. Sem nenhum lugar do tipo (a condição `if (pronto)`), vale o comando da linha.
20. **Um mutante está em código árido quando todo lugar possível dele é árido.**

A tabela de nó árido de Java (leituras das referências):

21. **Log pelo nome,** como em Go e em JavaScript: variável ou campo `log` ou `logger`, em qualquer caixa, e o nome do método começando por um nível do SLF4J, do Log4j ou do `java.util.logging`. `fatal` entrou: em Java ele só registra, não encerra o programa.
22. **`System.out` e `System.err` são o `print` de Python; o `assert` de Java é o `assert` de Python** (regra 7).
23. **Tempo: só `Thread.sleep` e o `sleep` de `TimeUnit`.** `Duration.of...`, `wait(...)` e prazos de bibliotecas não entraram: não achei forma geral.
24. **Reserva de memória: os argumentos de `new` de dez classes de coleção e de texto** (lista no guia). `ensureCapacity` não entrou: seria um método só pelo nome.
25. **Exceção: o texto é árido, o `throw` não.** O apêndice diz que apagar `throw` e `catch` dá erro de compilação e que a mensagem quase nunca é conferida. O PIT não apaga nenhum dos dois; a condição que leva ao `throw` continua mutada.
26. **Métodos de `Object` que costumam ser gerados:** qualquer método chamado `equals`, `hashCode`, `toString` ou `clone`, sem olhar os parâmetros.
27. **Guice: o corpo de `configure` numa classe que estende `AbstractModule` ou `PrivateModule`.** O apêndice diz "nós relacionados ao Guice" sem dizer quais; anotações e provedores não entraram.
28. **Consulta a cache: `if (m.containsKey(k)) { return m.get(k); }`.** A forma com `get` seguido de teste de `null` não entrou.
29. **Declaração não é árida para os operadores,** como na decisão 1 da tarefa 1: `int n = a + b;` ganha mutante.

O que saiu:

30. **O Gradle deixou de ter filtro por teste, parada no primeiro teste que falha e testes de cada linha:** `init_scripts/probe.init.gradle`, `selected_argv`, `lines_argv`, `runs_junit_platform` e `gradle_filter`. Só o motor os pedia. A chave `line_tests` não tem mais efeito num projeto de Gradle. As fontes da sonda ficam: o Maven as usa.
31. **As regras de Java do motor (`mutation/sites.py`) ficam até a tarefa 9,** como as de TypeScript: dizem que linha tem ponto de mutação, para a regra da linha sem teste.
32. **O projeto de Gradle de `tests/checks/test_real_languages.py` recebe o PIT da Forja.**

### O que a ferramenta mostrou, rodando

- **Roda no Windows, de fora do projeto.** No projeto de prova nada apareceu na pasta além de `build` e `.gradle`. Na Forja nem isso: ele roda na cópia.
- **O `mutations.xml` não tem coluna,** só linha, mutador e frase. Uma linha de log do `java.util.logging` não recebeu mutante nenhum (o filtro de log do PIT).
- **A página de mutadores do site está atrás do código.** Lista AOR, ROR, UOI, ABS, AOD, CRCR e OBBN, que não estão no jar 1.30.2, e põe `NEGATE_CONDITIONALS` no grupo padrão, onde ele não está mais.
- **O relatório XML precisa de `commons-text` e `commons-lang3`,** que nenhum jar do PIT traz. Com os seis jars rodou.
- **`calls++` num campo** dá três mutantes: a conta (`MATH`), a constante e a atribuição. `INCREMENTS` só age em variável local.
- **Um daemon do Gradle segura aberta a saída que herda.** A primeira prova ficou 13 minutos presa num `subprocess.run` com pipe, depois de o PIT ter terminado em 7 s; passou a gravar em arquivo.
- **Ao fim de cada execução pela Forja não fica daemon do Gradle vivo** (contei: nenhum processo `java`). Cada chamada do Gradle paga a partida de um daemon, e o gate faz duas: a cobertura e o PIT.

### Medições

`MutationCheck.evaluate` em segundos, duas rodadas, uma execução de cada vez, máquina parada, com o ProBalance desligado e nenhum daemon do Gradle vivo no começo de cada uma. "Antes" é `c8e25a7`, numa árvore à parte; "antes" e "depois" são da mesma sessão. Medidor: `%LOCALAPPDATA%\forja-fase4\java\tarefa5\medir.py`, os projetos da fase 4 da leva de desempenho.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (um caso aprovado, um rejeitado) | 44,04 / 41,34 | 30,40 / 29,80 | igual: aprovado, e rejeitado em `Calc.java:11` |
| Gerado (12 funções novas, 300 testes em 30 arquivos) | 127,42 / 145,74 | 18,66 / 18,20 | rejeitado nos dois; antes 13 sobreviventes e a nota, depois 7 achados |

- **O "depois" da tabela é o do código final, com os três mutadores de retorno ligados.** Antes de o dono mandar ligá-los a medição tinha dado 27,90 / 31,27 no pequeno e 18,36 / 19,20 no gerado: ligar não mudou o tempo. No pequeno o achado passou a ser `return a - b; -> replaced int return with 0`, na mesma linha; no gerado as sete linhas são as mesmas, e a 85 passou a mostrar o retorno.

- No gerado, os 7 achados de depois são as linhas 8 e 10 de `Calc.java` (a função `f0`, em que somar ou subtrair zero dá o mesmo: mutantes equivalentes), 28 e 31 (`f3`), 56 (`f7`) e 85 e 87 (`f11`). Antes, os 13 sobreviventes estavam nessas linhas e em mais cinco: 7 (dois), 29, 57, 59 e 84.
- O "antes" da fase 4, de 15/11, era 12,7 / 42,6 no pequeno e 125,9 / 101,2 no gerado. **O 12,7 e o 42,6 são o mesmo código com e sem um daemon do Gradle já vivo.** Num ensaio desta sessão, com um daemon que a prova tinha deixado vivo, o "depois" deu 12,4 s no pequeno e 8,0 s no gerado. Não é medição.
- Quebrei uma vez a regra de um passo por comando: as duas rodadas do "depois" no gerado saíram de um comando só, uma depois da outra.

### Conclusões

- **Ganho de 7 vezes no projeto gerado** (136 s para 19 s) **e de 1,4 vez no pequeno** (43 s para 30 s). É a primeira ferramenta da fila sem perda no projeto pequeno: o "antes" de Gradle já pagava a partida do Gradle a cada mutante.
- **No pequeno, o que sobra é quase todo partida do Gradle:** 14 a 16 s por julgamento, em duas chamadas. O PIT sozinho levou 1 s na prova.
- **Sete por arquivo esconde linha fraca, como nas outras pilhas.** No gerado, das 9 linhas das três funções só chamadas aparecem 5.
- **A remoção de comando em Java é a mais fraca das pilhas feitas:** só chamada de método.
- **Não medi o custo de rodar a classe inteira.** Nos dois projetos a classe mexida é quase toda da tentativa. Numa classe grande com poucas linhas mexidas o PIT roda todos os mutantes dela.
- **Java com Gradle está inteiro no método.** Do motor só restam para ele as regras que dizem onde há ponto de mutação.

### Achados fora da tarefa, não tratados

- **Esta sessão rodou como administrador, e por isso quatro testes `slow` de Maven falham nesta máquina:** os dois de `tests/languages/java/test_mutation.py` e os dois de Maven de `test_agent_facade.py`. A sonda de Java recusa o cache (`the probe's cache is not this user's`): a pasta `%LOCALAPPDATA%\forja\java-probe` foi criada por uma sessão comum e é de `jbrav`, e arquivo novo de sessão elevada nasce com dono `BUILTIN\Administrators`. Falham igual em `c8e25a7`. Os testes que dão à sonda uma pasta própria passam. A tarefa 6 tirou a sonda, e os quatro passaram a passar.
- **Pelo mesmo motivo, o que esta sessão criou tem dono `BUILTIN\Administrators`:** os arquivos novos do worktree, `%LOCALAPPDATA%\forja\tools\pit` e a pasta `tarefa5`.
- **A linha `class` de uma classe nova que nenhum teste instancia reprova como linha sem teste.** O JaCoCo põe ali o construtor implícito. Apareceu num teste meu com uma classe só de método estático.
- **`forja doctor` não lista o `pit`,** como não lista o `stryker-js`.

### Verificação

No worktree, um comando de cada vez, com a exceção dita em "Medições".

- `uv run ruff check .`, `ruff format --check src tests scripts/mutate.py` e `uv run mypy`: limpos, 679 arquivos no mypy.
- Suíte rápida, `-n 8`: 10710 aprovados e 41 pulados, em 275 s, no código final.
- Depois de ligar os três mutadores de retorno rodaram de novo o `ruff`, o `mypy`, a suíte rápida e os cinco casos de `test_pit_runs.py`. A mutação da própria Forja e os outros testes `slow` são de antes: a mudança foi de três linhas numa tabela, sem ponto de mutação.
- Testes `slow` de `tests/languages/java`, `-n 4`, com o JDK 21 e o PIT, o `google-java-format` e o PMD da Forja no `PATH`: 29 aprovados e 4 reprovados, em 53 s. Os 4 são os de Maven do cache da sonda (achado acima). Entre os aprovados, o PIT roda de verdade pelo Gradle em cinco casos (`test_pit_runs.py`): aprovado com o projeto deixado como estava, rejeitado com `a - b -> a + b`, comando removido achado e linha de log não, classe sem nenhum mutante, e projeto de JUnit 4.
- `tests/checks/test_real_languages.py`, os casos de Java com Maven e com Gradle, `-n 4`: 8 aprovados e 2 pulados, em 160 s. Rodou antes das simplificações que a mutação pediu em `mutation/tool.py` e `mutation/arid.py`; não repeti.
- O `pit` foi instalado pelo instalador desta branch em `%LOCALAPPDATA%\forja\tools`, com o download de verdade: seis jars, 1,2 s.
- Mutação da própria Forja, `scripts/mutate.py --max-workers 4`, em duas rodadas. A cobertura por teste levou 388 s e 363 s.
  - Primeira, em `mutation/tool.py`, `mutation/arid.py`, `core/reports/mutation_readers.py`, `languages/java/pit.py`, `toolchain/install.py`, `languages/java/adapter.py` e `languages/java/gradle.py`: 28 vivos, 27 deles em código desta tarefa. Em cada um, ou a condição era redundante e saiu, ou faltava o teste e foi escrito. `pit.py` (4 mutantes), `install.py` (67) e `gradle.py` (8) não tiveram vivo.
  - Segunda, nos quatro arquivos que mudaram depois: `tool.py` (85 mutantes), `arid.py` (184) e `mutation_readers.py` (23), todos mortos. `adapter.py` (67): 1 vivo, na linha 215 (`_left_to_the_forja`, `False -> True`), código do formato e do lint, anterior a esta tarefa.
  - Sítios em linha que nenhum teste roda: 2 em `toolchain/install.py` (os de fora do Windows, já registrados), 2 em `languages/java/adapter.py` (código anterior) e 1 em `arid.py` (o `else` na consulta a cache; escrevi o teste depois da rodada e não a repeti).
- Não rodou: a suíte completa com `slow`; os testes `slow` das outras linguagens; a mutação dos outros arquivos de `src` que a tarefa mudou (`cli/install.py`, `cli/session.py`, `core/reports/formats.py`, `core/reports/readers.py`, `core/reports/models.py`, `toolchain/manifest.py` e `languages/java/selection.py`); `forja instalar` pelo executável; execução com agente real; Linux e macOS.
- Não provado com o PIT: projeto de Gradle de vários módulos, com `build.gradle.kts`, com o wrapper do repositório (`gradlew`) ou sem o lançador do JUnit declarado; uma classe grande com poucas linhas mexidas.

### Material fora do repositório

- Em `%LOCALAPPDATA%\forja-fase4\java\tarefa5`: `prova.py` e `pit.init.gradle` (a prova, antes do código), `medir.py`, `rodar.ps1`, `instalar.py`, `resultados.jsonl`, `erro.log`, `mutate.log`, a árvore `antes` (o `src` e o `tests` de `c8e25a7`) e as pastas `pit` (jars, POMs e jars de fontes baixados), `jars` (os seis que rodam) e `fontes` (as fontes do PIT extraídas).
- Em `%TEMP%`: duas pastas `forja-tarefa5-*` da prova, `forja-t5-mvn` e as `forja-fase4-java-*` e `forja-mutants-*` que as medições e os testes tenham deixado; não conferi.
- O checkout `%LOCALAPPDATA%\forja-verif` ficou em `c8e25a7`.

### Para retomar

- **Onde se trabalha:** no worktree `.claude/worktrees/mutacao-nova-abordagem`. O checkout principal está em `correcoes-p0`, e o `DIARIO.md` de lá só aponta para este.
- A tarefa 6 foi feita na mesma sessão: a entrada seguinte.
- **O PIT da Forja está instalado** em `%LOCALAPPDATA%\forja\tools\pit\1.30.2`. Os testes `slow` que o usam (`tests/languages/java/test_pit_runs.py` e o caso de Gradle de `tests/checks/test_real_languages.py`) são pulados sem essa pasta no `PATH`.
- **Para medir Gradle, conferir antes que não há daemon vivo** (`Get-Process java`): com um vivo o tempo cai para menos da metade.
- **Prova de ferramenta nova pede o modo manual:** o classificador do modo automático recusou executar o PIT recém-baixado, e o dono liberou.
- O resto de "Para retomar" da entrada da tarefa 4 continua valendo.

## 17/11/2026 — tarefa 6 da fila da mutação: Java com Maven pelo PIT

Mesma sessão da tarefa 5, a pedido do dono ("commite e siga para a próxima tarefa"), a partir de `1823a32`. Commit `4179f94`, na branch `mutacao-nova-abordagem`, só na máquina, feito quando o dono pediu. O projeto Java que o Maven constrói passou ao PIT; com isso Java inteiro saiu do motor da Forja. O contrato não mudou.

O que mudou está no código e no guia: `docs/guia/gates/mutacao.md`, seção "Java: o PIT". Esta entrada guarda o que eles não dizem.

Orçamento declarado: 4 h, 8 núcleos na suíte rápida e 4 no `scripts/mutate.py`, cerca de 2 milhões de tokens. O tempo ficou dentro; os tokens não foram medidos. A sessão já vinha longa da tarefa 5, contra o "uma tarefa por sessão" do plano: foi ordem do dono.

### A medição não mostrou perda

Ganho nos dois projetos (tabela abaixo). A fila segue, e a tarefa 7 (C#, Stryker.NET) é a próxima.

### Decisões tomadas dentro da tarefa, para o dono vetar

1. **Ao lado do Maven o PIT é iniciado por um lançador da Forja,** `languages/java/PitMaven.java`: um arquivo só, que o `java` executa direto, sem compilar antes. Ele manda o Maven compilar (`test-compile`) e escrever o classpath das dependências de teste, e depois inicia a linha de comando do PIT com os jars que a Forja instalou. O `pom.xml` não é tocado.
2. **Não usei o `pitest-maven`.** Ele baixaria o PIT pelo Maven, sem o checksum da Forja, e o plugin do JUnit 5 teria de ser declarado no `pom.xml`. É a decisão 1 da tarefa 5, no Maven.
3. **O classpath vem do `maven-dependency-plugin` 3.8.1, chamado pelo nome completo,** como o JaCoCo. A versão é escolha minha. O Maven o baixa do Central na primeira vez, sem checksum da Forja, como baixa todo plugin dele.
4. **O lançador da JUnit Platform é procurado no repositório local do Maven,** ao lado do `junit-platform-engine` do projeto e na mesma versão. No Maven ele não é dependência do projeto: é o Surefire que o traz. Se não está lá, o lançador da Forja pede ao Maven que o baixe (`dependency:get`). Só o primeiro caminho foi provado: a cobertura roda antes e o Surefire já o deixou lá.
5. **As pastas são as do padrão do Maven:** `target/classes`, `target/test-classes` e `src/main/java`. Num projeto que as troca no `pom.xml` o PIT não acha as classes, não faz mutante, e o gate aprova. A cobertura da Forja já supõe as mesmas pastas.
6. **Quais mutadores e quais métodos ficam de fora está num lugar só,** `languages/java/pit.py`, para o Maven e para o Gradle. O script do Gradle passou a recebê-los pela linha de comando.
7. **A sonda de Java saiu inteira:** a pasta `languages/java/probe` (o lançador, o ouvinte, o leitor das linhas, os dois ordenadores e a parada), `probe.py` e `selection.py`. No adaptador saíram o filtro por teste, a parada no primeiro teste que falha, os testes de cada linha, o `selector` e as capacidades `TEST_FILTER_BY_TEST` e `TEST_LINES`. A chave `line_tests` não tem mais efeito em Java.
8. **A pasta `java-probe` continua, com o nome que tinha:** é onde ficam as listas de arquivos que o formato e o lint próprios escrevem.
9. **`thresholds.java.min_score` continua aceito na política,** sem efeito. Sai no fecho da leva.
10. **As regras de Java do motor (`mutation/sites.py`) ficam até a tarefa 9,** para a regra da linha sem teste.

### O que a ferramenta mostrou, rodando

- **Roda no Windows ao lado do Maven, com JUnit 5 e com JUnit 4:** 6,0 s no projeto de prova. Na pasta do projeto só apareceu `.forja-mutation`, que na Forja fica na cópia.
- **O `java` executa o lançador de um arquivo só e o lançador executa o `mvn.cmd`** sem nada no meio.
- **Com a sonda fora, os quatro testes `slow` de Maven que falhavam na sessão de administrador passam.**

### Medições

`MutationCheck.evaluate` em segundos, duas rodadas, uma execução de cada vez, máquina parada, com o ProBalance desligado. "Antes" é `1823a32`, numa árvore à parte, com uma pasta própria para o cache da sonda (a da Forja é recusada em sessão de administrador); "antes" e "depois" são da mesma sessão. Medidor: `%LOCALAPPDATA%\forja-fase4\java\tarefa6\medir.py`, os projetos da fase 4 da leva de desempenho. A fase 4 não tinha medido Maven.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (um caso aprovado, um rejeitado) | 23,12 / 22,31 | 18,07 / 19,03 | igual: aprovado, e rejeitado em `Calc.java:11` |
| Gerado (12 funções novas, 300 testes em 30 arquivos) | 59,51 / 57,63 | 12,79 / 12,96 | rejeitado nos dois; antes 13 sobreviventes e a nota, depois 7 achados |

- Os 7 achados de depois no gerado são os mesmos da tarefa 5, linha a linha e texto a texto: o PIT e a semente são os mesmos, só muda quem o inicia.

### Conclusões

- **Ganho de 4,5 vezes no projeto gerado** (59 s para 13 s) **e de 1,2 vez no pequeno** (23 s para 19 s).
- **O Maven sai mais barato que o Gradle com o mesmo PIT:** 9 s por julgamento contra 15 s no pequeno. O Maven não tem daemon para subir.
- **Java está inteiro no método, com as duas ferramentas de build.** Do motor só restam para ele as regras que dizem onde há ponto de mutação.
- **Das seis linguagens, quatro estão no método:** Go, JavaScript, TypeScript e Java. Faltam C# e Python.
- **O dono confirmou em 17/11/2026 quem roda os mutantes:** a ferramenta indicada para cada linguagem, com o método do Google em volta, e Go no motor da Forja, como decidido em 16/11. O lançador do Maven só dá a partida no PIT.

### Achados fora da tarefa, não tratados

- **O `PitMaven.java` não entra na mutação da própria Forja:** o `scripts/mutate.py` só lê Python. O que ele faz é coberto pelos testes `slow` com o PIT de verdade.
- **O nome `java-probe` da pasta de listas ficou sem a sonda que lhe deu o nome.**

### Verificação

No worktree, um comando de cada vez.

- `uv run ruff check .`, `ruff format --check src tests scripts/mutate.py` e `uv run mypy`: limpos, 676 arquivos no mypy.
- Suíte rápida, `-n 8`: 10690 aprovados e 41 pulados, em 332 s.
- Testes `slow` de `tests/languages/java`, `-n 4`, com o JDK 21 e o PIT, o `google-java-format` e o PMD da Forja no `PATH`: 31 aprovados, nenhum reprovado, em 78 s. Neles o PIT roda de verdade com Maven e com Gradle nos cinco casos de `test_pit_runs.py` (aprovado com o projeto intacto, rejeitado, comando removido e valor devolvido achados e linha de log não, classe sem mutante, JUnit 4) e nos três de `test_mutation.py`.
- `tests/checks/test_real_languages.py`, os casos de Java com Maven e com Gradle, `-n 4`, os dois com o PIT da Forja: 8 aprovados e 2 pulados, em 303 s.
- Mutação da própria Forja, `scripts/mutate.py --max-workers 4`: `languages/java/adapter.py` (53 mutantes), `languages/java/pit.py` (4), `languages/java/gradle.py` (8), `languages/java/own.py` (13) e `mutation/tool.py` (85). Um vivo, o de `_left_to_the_forja`, anterior à fila da mutação e já em "Pendências abertas". A cobertura por teste levou 392 s. Dois sítios de `adapter.py` em linha que nenhum teste roda, em código anterior.
- Não rodou: a suíte completa com `slow`; os testes `slow` das outras linguagens; `forja instalar` pelo executável; execução com agente real; Linux e macOS.
- Não provado com o PIT no Maven: projeto de vários módulos; pastas fora do padrão; o `dependency:get` do lançador da JUnit Platform; repositório local do Maven fora de `~/.m2`.

### Material fora do repositório

- Em `%LOCALAPPDATA%\forja-fase4\java\tarefa6`: `prova.py` e `PitMaven.java` (a prova, antes do código), `medir.py`, `rodar.ps1`, `resultados.jsonl`, `erro.log`, `mutate.log`, a pasta `cache` (a sonda do "antes") e a árvore `antes` (o `src` e o `tests` de `1823a32`).
- Em `%TEMP%`: duas pastas `forja-tarefa6-*` da prova e as `forja-fase4-java-*` e `forja-mutants-*` que as medições e os testes tenham deixado; não conferi.

### Para retomar

- **Onde se trabalha:** no worktree `.claude/worktrees/mutacao-nova-abordagem`. O checkout principal está em `correcoes-p0`, e o `DIARIO.md` de lá só aponta para este.
- A tarefa 7 foi feita em 17/11/2026: a entrada seguinte.
- **O PIT da Forja está instalado** em `%LOCALAPPDATA%\forja\tools\pit\1.30.2`. Os testes `slow` de Java que o usam são pulados sem essa pasta no `PATH`.
- **Para medir Gradle, conferir antes que não há daemon vivo** (`Get-Process java`).
- O resto de "Para retomar" da entrada da tarefa 4 continua valendo.

## 17/11/2026 — tarefa 7 da fila da mutação: C# pelo Stryker.NET

Sessão nova, aberta no checkout principal e levada ao worktree `.claude/worktrees/mutacao-nova-abordagem` a pedido do dono, a partir de `43ab21e`. **Sem commit: o dono não pediu.** As mudanças estão na árvore do worktree. Só projeto C# mudou de comportamento. O contrato não mudou.

O que mudou está no código e no guia: `docs/guia/gates/mutacao.md`, seção "C#: o Stryker.NET", e `docs/guia/instalacao.md`. Esta entrada guarda o que eles não dizem.

Orçamento declarado: 4 h, 8 núcleos na suíte rápida e 4 no `scripts/mutate.py`, cerca de 2 milhões de tokens. O tempo ficou dentro; os tokens não foram medidos.

### Ponto para o dono: a medição mostrou perda no projeto pequeno

**Perda no projeto pequeno** (32 s contra 20 s, 6 s por julgamento) **e ganho no projeto gerado** (21,7 s contra 26,2 s). É o desenho das tarefas 3 e 4. O plano diz que medição com perda para a fila e volta ao dono, e as decisões de 16/11 mantiveram a regra. A fila ficou parada até a decisão do dono.

**Decisão do dono, em 17/11/2026: aceitar a perda.** A tarefa 8 (Python, cosmic-ray) pode começar. A regra do plano não mudou: a medição de cada tarefa seguinte que mostrar perda para a fila e volta ao dono.

A perda é o custo fixo de partida do Stryker.NET: ele analisa os projetos, compila a solução e roda os testes uma vez antes do primeiro mutante. Não achei configuração que o baixe (abaixo, em "O que a ferramenta mostrou").

### Outros pontos para o dono

1. **Com um `dotnet` do usuário sem o runtime do .NET 10, o Stryker.NET não inicia,** e o gate de mutação fica inconclusivo em C#. A Forja não instala o SDK dela quando já há um `dotnet` no `PATH`. O plano dizia "o runtime do .NET 10 entra no manifesto de ferramentas": ele já estava lá, dentro do `dotnet-sdk` 10.0.403, desde 02/11. Não acrescentei um runtime à parte, nem conferência no `doctor`. Está dito no guia de instalação. Não provei o caso: esta máquina tem o runtime 10.0.15.
2. **O `dotnet-coverage` saiu do manifesto de ferramentas.** Só servia aos testes de cada linha, que o motor pedia. Quem já o instalou fica com a pasta em `tools`, sem uso.
3. **O `timeout-ratio` do Stryker.NET ficou em 10,** como o `timeoutFactor` do StrykerJS (o padrão dele é 1,5). No PIT ficou o padrão da ferramenta. A regra não é a mesma nas três.

### Decisões tomadas dentro da tarefa, para o dono vetar

Como o Stryker.NET entra:

1. **O Stryker.NET que roda é só o que a Forja instala:** a versão 5.1.0, o pacote `dotnet-stryker` do NuGet, que o `dotnet` executa (`Stryker.CLI.dll`). Um `dotnet-stryker` do usuário não é procurado. Sem o da Forja, o gate fica inconclusivo.
2. **Tamanho e SHA-512 conferidos com o catálogo do NuGet,** e a licença no GitHub (`stryker-mutator/stryker-net`, Apache-2.0).
3. **Um comando no `PATH` não vale por um pacote de ferramenta do .NET** (`cli/install.py`): o adaptador só acha o assembly. É a regra que já valia para os pacotes npm e para os jars.
4. **A configuração é um arquivo da Forja** (`languages/csharp/stryker_forja.json`), dado por `--config-file`. As linhas vão por `--mutate`, na linha de comando: um padrão por arquivo, com as faixas de caracteres.
5. **A faixa de uma linha vai do primeiro caractere dela ao fim dela,** contada como o compilador conta: em unidades de UTF-16 e sem a marca de codificação do começo do arquivo. Um arquivo que não é UTF-8 deixa o gate inconclusivo.
6. **O padrão começa por `**/`,** porque o Stryker.NET o casa contra o caminho completo do arquivo. Outro arquivo da solução com o mesmo final de caminho ganharia mutantes nas mesmas faixas; custa tempo, e a Forja só lê os do arquivo e das linhas da tentativa.
7. **Com solução na raiz, ela é dada por `--solution`. Com um projeto só, o Stryker.NET roda a partir dele,** e ele tem de ser o projeto de testes.
8. **O que a compilação do Stryker.NET grava vai para a pasta temporária da execução,** e some com ela. Os outros comandos do adaptador continuam gravando em `%LOCALAPPDATA%\forja\dotnet`.
9. **`break-on-initial-test-failure` ligado.** Sem ele o Stryker.NET segue adiante quando menos da metade dos testes falha sem mutante.
10. **`PROCESSOR_ARCHITECTURE` passou a entrar no ambiente de todo comando do adaptador de C#.** Sem ela o `dotnet --info` quebra, e é ali que o Stryker.NET lê onde está o SDK.
11. **Sem linhas, a mutação não é planejada,** como no PIT. O adaptador não dá a versão da ferramenta de mutação: no Stryker.NET `--version` é a versão do projeto para o painel dele.

O que roda e o que conta:

12. **As mutações por família,** na tabela do guia. Três leituras: `Bitwise` conta com AOR, como o `MATH` do PIT; `Conditional` (a condição de `x ? a : b`) conta com ROR, como o `ConditionalExpression` do StrykerJS; `NullCoalescing` e `??=` contam com LCR, como o `??` no StrykerJS.
13. **A condição negada (`Negate expression`) e `!a` por `a` contam com UOI.** É o grupo em que o próprio Stryker.NET as põe (`Boolean`).
14. **Desligados:** `String`, `StringMethod`, `Regex`, `Linq`, `Math`, `Initializer`, `CollectionExpression` e `Checked`. O nível de mutação ficou o padrão (`Standard`).
15. **O mutante que nenhum teste executa (`NoCoverage`) conta como vivo,** como nas outras ferramentas. `CompileError` e `Ignored` ficam fora.
16. **O relatório dá o nome da mudança, não o do mutador** (`Arithmetic mutation`, `AddAssignmentExpression to SubtractAssignmentExpression mutation`). A tabela de `forja.mutation.tool` foi tirada do código-fonte do Stryker.NET 5.1.0, mutador por mutador.

A tabela de nó árido de C# (o artigo não traz regras para C#):

17. **Log pelo nome,** como nas outras: variável ou campo `log` ou `logger`, em qualquer caixa, com ou sem `_`, e o nome do método começando por `Log`, `Trace`, `Debug`, `Info`, `Warn`, `Error`, `Fatal` ou `Verbose` (ILogger, Serilog, NLog, log4net). Vale com `?.` e com `!.`.
18. **`Console.Write*` é o `print` de Python.** `Debug` e `Trace`, de `System.Diagnostics`, são áridos em qualquer chamada: `Debug.Assert` é o `assert` de C#.
19. **Tempo: `Thread.Sleep` e `Task.Delay`.** `TimeSpan` e prazos de bibliotecas não entraram, como em Java.
20. **Reserva de memória: os argumentos de `new` de oito classes de coleção e de texto** (lista no guia).
21. **Exceção: o texto é árido, o `throw` não.** O Stryker.NET remove o `throw`, e isso é achado.
22. **Métodos de `Object`: `Equals`, `GetHashCode` e `ToString`.**
23. **O equivalente do módulo do Guice: o corpo de `Load` numa classe que estende `Module` (Autofac) ou `NinjectModule` (Ninject).** O registro de serviços do .NET (`ConfigureServices`) não entrou: não é uma classe de módulo, é um método com qualquer nome.
24. **Consulta a cache, nas duas formas de C#:** `TryGetValue` com `out` e `ContainsKey` com o índice.
25. **O corpo de um método, construtor, acessor, função local ou função anônima não é esvaziado,** como em Go e em JavaScript.
26. **Não há regra para o valor padrão de parâmetro:** o Stryker.NET não faz mutante em valor que tem de ser constante. Provado com `const`, `enum` e valor padrão.

O que saiu:

27. **O filtro por teste, a ordem dos testes e os testes de cada linha saíram do adaptador de C#,** com `ForjaOrder.cs`, `ForjaSnap.cs`, `runner-serial.json`, `runner-serial-stop.json`, `find_dotnet_coverage` e as capacidades `TEST_FILTER_BY_TEST` e `TEST_LINES`. Só o motor os pedia. A chave `line_tests` não tem mais efeito em C#.
28. **A parada no primeiro teste que falha ficou** (`runner-stop.json`): a fachada do agente a pede.
29. **As regras de C# do motor (`mutation/sites.py`) ficam até a tarefa 9,** para a regra da linha sem teste. `thresholds.csharp.min_score` continua aceito, sem efeito.
30. **O projeto de C# de `tests/checks/test_real_languages.py` recebe o Stryker.NET da Forja.**

### O que a ferramenta mostrou, rodando

- **Roda no Windows, de fora do projeto:** 11 a 14 s no projeto de prova. No projeto só apareceram `bin` e `obj`; com o ambiente da Forja, nem isso. Nenhum arquivo do projeto mudou.
- **As fases, no projeto de prova:** análise dos projetos 2 a 4 s, compilação 5 a 6 s, testes sem mutante 2 s, um mutante 2 s. Com 1 e com 5 sessões de teste o total foi 14,0 s e 11,4 s, e a diferença estava na análise (a primeira rodada vinha depois de desligar os servidores de build). As duas saíram de um comando só, contra a regra de um passo por comando. Não é medição.
- **O `mutate` com caminho a partir da raiz da solução não casa com nada:** todos os mutantes saem como `Ignored`, o código de saída é 0 e o relatório é escrito. O caminho é casado contra o completo ou contra o relativo ao projeto mutado.
- **No relatório o nome do arquivo é o caminho completo,** e o leitor que já existia o resolve.
- **Um bloco só é esvaziado quando não há outro mutante dentro dele** (`Removed by block already covered filter`).
- **Com mais da metade dos testes falhando sem mutante, sai com código 1 e não escreve relatório.** O mesmo quando o projeto não compila.
- **Deixa vivos um nó do MSBuild e o servidor do compilador** (`dotnet.exe` com `MSBuild.dll /nodeReuse:true` e com `VBCSCompiler.dll`), como todo `dotnet build`. Saem sozinhos depois de um tempo parados; `dotnet build-server shutdown` os encerra.
- **A troca da condição de `x ? a : b` vem com parênteses e espaços da ferramenta:** `(true?a + b :a - Step)`. O achado mostra o texto como ele vem.

### Medições

`MutationCheck.evaluate` em segundos, duas rodadas, uma execução de cada vez, máquina parada, com o ProBalance desligado e os servidores de build do `dotnet` desligados antes de cada execução (`dotnet build-server shutdown`). "Antes" é `43ab21e`, numa árvore à parte; "antes" e "depois" são da mesma sessão. Medidor: `%LOCALAPPDATA%\forja-fase4\csharp\tarefa7\medir.py`, os projetos da fase 4 da leva de desempenho.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (um caso aprovado, um rejeitado) | 21,38 / 18,97 | 32,89 / 31,47 | igual: aprovado, e rejeitado em `Calc.cs:12` |
| Gerado (12 funções novas, 300 testes em 30 arquivos) | 26,77 / 25,54 | 21,94 / 21,42 | rejeitado nos dois; antes 13 sobreviventes e a nota, depois 7 achados |

- No gerado, os 7 achados de depois são as linhas 7 e 9 de `Funcs.cs` (a função `F0`, em que somar ou subtrair zero dá o mesmo: mutantes equivalentes), 34 e 38 (`F3`), 70 e 72 (`F7`) e 106 (`F11`). Antes, os 13 sobreviventes estavam nessas linhas e em mais cinco: 11, 36, 74, 108 e 110; a linha 7 tinha dois.
- O "antes" da fase 4, de 15/11, era 25,2 / 24,3 no pequeno e 36,0 / 38,2 no gerado, com o ProBalance ligado e sem desligar os servidores de build.

### Conclusões

- **Perda de 12 s no projeto pequeno,** 6 s por julgamento (de 10 s para 16 s). **Ganho de 1,2 vez no gerado** (26,2 s para 21,7 s). É o menor ganho da fila: o "antes" de C# já era a segunda pilha mais barata.
- **A perda no pequeno é o custo fixo do Stryker.NET:** análise, compilação e os testes sem mutante levaram de 9 a 11 s no projeto de prova, antes do primeiro mutante. Quanto do tempo do gerado é custo fixo não foi medido.
- **Sete por arquivo esconde linha fraca, como nas outras pilhas.** No gerado, das 9 linhas das três funções só chamadas aparecem 5.
- **A remoção de comando do Stryker.NET é a mais larga das ferramentas da fila:** tira chamada, `x++`, `throw`, `break`, `continue` e `yield`. Só não tira atribuição, declaração e `return` com valor.
- **Das seis linguagens, cinco estão no método:** Go, JavaScript, TypeScript, Java e C#. Falta Python.

### Achados fora da tarefa, não tratados

- **`%LOCALAPPDATA%\forja\dotnet` tinha 960 pastas e 3,1 GB:** uma pasta de `obj` e `bin` por cópia de trabalho e por cópia de mutante, que nada apaga. O Stryker.NET não acrescenta a ela (decisão 8); a cobertura, o build e os testes continuam acrescentando.
- **`forja doctor` não lista o `stryker-net`,** como não lista o `stryker-js` nem o `pit`.
- **Não conferido: numa solução com a biblioteca e os testes em pastas próprias, o dono de `src/Calc/Calc.cs` para os gates é o projeto mais fundo,** o `.csproj` da biblioteca (`core/adapters/projects.py`, `owner_of`), e não a solução da raiz. Ali não há teste, e a cobertura, que roda antes da mutação, não teria relatório. É o item "projeto dentro de projeto" de "Pendências abertas", visto pelo lado da mutação. Os testes desta tarefa dão ao gate o adaptador da raiz.

### Verificação

No worktree, um comando de cada vez, com as exceções ditas acima.

- `uv run ruff check .`, `ruff format --check src tests scripts/mutate.py` e `uv run mypy`: limpos, 677 arquivos no mypy.
- Suíte rápida, `-n 8`, no código final: 10843 aprovados e 41 pulados, em 273 s.
- Testes `slow` de `tests/languages/csharp`, `-n 4`, com o Stryker.NET da Forja no `PATH`, no código final: 12 aprovados, em 46 s. Neles o Stryker.NET roda de verdade em cinco casos: aprovado com o projeto deixado como estava, rejeitado com `a - b -> a + b`, comando removido achado e linha do console não, arquivo cujo único mutante é o corpo de um método esvaziado, e o projeto do modelo `my-tool`.
- `tests/checks/test_real_languages.py`, os casos de C#, `-n 4`: 4 aprovados, em 195 s. Rodou antes das correções que a mutação pediu em `mutation/arid.py`; não repeti.
- O `stryker-net` foi instalado pelo instalador desta branch em `%LOCALAPPDATA%\forja\tools`, com o download de verdade: 228 arquivos, 90 MB, 1,7 s.
- Mutação da própria Forja, `scripts/mutate.py --max-workers 4`, com limite de tempo forçado, em três rodadas. A cobertura por teste levou 426 s, 411 s e 401 s.
  - Primeira rodada, em `languages/csharp/adapter.py` (26 mutantes), `languages/csharp/stryker.py` (16), `mutation/tool.py` (90) e `mutation/arid.py` (260): 7 vivos, todos nas regras de C# de `arid.py`. Em três a condição era redundante e saiu; para os outros quatro faltava o caso de teste, e ele foi escrito. Os outros três arquivos não tiveram vivo.
  - Segunda, em `arid.py` (253 mutantes): todos mortos. Um sítio em linha que nenhum teste rodava, o corpo do `finally` de C#; escrevi os dois casos de teste dele.
  - Terceira, em `arid.py`: todos mortos, e nenhum sítio em linha sem teste.
- Não rodou: a suíte completa com `slow`; os testes `slow` das outras linguagens; a mutação de `cli/install.py` e de `cli/session.py`; `forja instalar` pelo executável; execução com agente real; Linux e macOS.
- Não provado com o Stryker.NET: solução com mais de um projeto de teste ou mais de um projeto mutado; solução `.slnx`; NUnit e MSTest (só xUnit); projeto de .NET Framework; um `dotnet` sem o runtime do .NET 10; arquivo com fim de linha do Windows ou com marca de codificação numa execução de verdade (só nos testes do plano).

### Material fora do repositório

- Em `%LOCALAPPDATA%\forja-fase4\csharp\tarefa7`: `prova.py` e `forja-stryker.json` (a prova, antes do código), `arvore.py`, `arvore2.py` e `arvore.txt` (a gramática de C#), `instalar.py`, `medir.py`, `rodar.ps1`, `mutar.ps1`, `resultados.jsonl`, `erro.log`, `mutate.log`, a árvore `antes` (o `src` e o `tests` de `43ab21e`) e as pastas `docs` e `fontes` (a documentação e os fontes do Stryker.NET 5.1.0 lidos), `pacote` e `stryker` (o pacote baixado e extraído).
- Em `%TEMP%`: cerca de quinze pastas `forja-tarefa7-*` das provas, e as `forja-fase4-cs-*` e `forja-mutants-*` que as medições e os testes tenham deixado; não conferi.

### Para retomar

- **Onde se trabalha:** no worktree `.claude/worktrees/mutacao-nova-abordagem`. O checkout principal está em `correcoes-p0`, e o `DIARIO.md` de lá só aponta para este.
- **A tarefa 7 está em `9caffc1`,** commitada a pedido do dono em 17/11/2026.
- **A tarefa 8 da fila da mutação é a próxima:** Python, pelo cosmic-ray. O dono aceitou a perda da tarefa 7 no projeto pequeno. Uma sessão nova serve, com o plano, esta entrada e o guia. O contrato continua congelado.
- **O Stryker.NET da Forja está instalado** em `%LOCALAPPDATA%\forja\tools\stryker-net\5.1.0`. Os testes `slow` de C# que o usam são pulados sem `tools\stryker-net\5.1.0\tools\net10.0\any` no `PATH`.
- **Para medir C#, desligar antes os servidores de build** (`dotnet build-server shutdown`): com eles vivos a primeira compilação sai mais rápida.
- **Nesta sessão nada foi recusado pelo classificador de permissões:** o Stryker.NET recém-baixado rodou no modo em que a sessão estava.
- O resto de "Para retomar" das entradas das tarefas 4 e 6 continua valendo.

## 17/11/2026 — tarefa 8 da fila da mutação: Python pelo cosmic-ray

Sessão nova, no worktree `.claude/worktrees/mutacao-nova-abordagem`, a partir de `397db1e`. Commit `2135d87`, na branch `mutacao-nova-abordagem`, só na máquina, feito quando o dono pediu. Só projeto Python mudou de comportamento. Com isso as seis linguagens estão no método.

O que mudou está no código e no guia: `docs/guia/gates/mutacao.md`, seção "Python: o cosmic-ray", e `docs/guia/instalacao.md`. Esta entrada guarda o que eles não dizem.

Orçamento declarado: 4 h, 8 núcleos na suíte rápida e 4 no `scripts/mutate.py`, cerca de 2 milhões de tokens. O tempo ficou dentro; os tokens não foram medidos.

### Pontos para o dono: a fila parou aqui, e o dono decidiu

**Decisão do dono, em 17/11/2026: "aceito a perda e mantenho o sorteio".** Responde aos pontos 1 e 2. A tarefa 9 (o fecho) pode começar. Os pontos 3 a 6 foram mostrados junto e o dono não falou deles: continuam para ele vetar, como as decisões da lista seguinte.

1. **A medição mostrou perda no projeto pequeno** (8,1 s contra 5,5 s; 1,3 s por julgamento) **e ganho pequeno no gerado** (6,6 s contra 7,8 s). O plano e a decisão 5 de 16/11 dizem que, com perda, a fila para e o caso volta ao dono. A tarefa 9 não começou.
2. **No projeto gerado o veredito mudou: antes rejeitado, depois aprovado.** Com a semente do medidor, nenhuma das sete linhas sorteadas caiu nas três funções que os testes só chamam. Contei em 400 sementes, sem rodar teste nenhum: em 362 o sorteio pega alguma linha dessas funções, em 38 (9,5%) não pega nenhuma. É a decisão 3 de 16/11: em Go e em Python um por linha e sete por arquivo valem no que roda. Nas outras quatro linguagens a ferramenta roda os mutantes de todas as linhas e a Forja mostra sete: ali uma linha fraca sempre aparece. Em Go a mesma semente tinha achado duas das três funções (tarefa 1).
3. **O contrato ganhou um passo.** O cosmic-ray não aceita linhas, não escolhe testes e roda um mutante de cada vez; o caminho de uma execução e um relatório, das outras três ferramentas, não serve a ele. Entraram no pedido ao adaptador `mutants` (os nomes dos mutantes a rodar) e `timeout`; no mutante lido de um relatório, o nome (`id`) e o estado "ainda não rodou"; e o adaptador diz `lists_mutants`. O contrato estava congelado; não havia outro agente trabalhando nele.
4. **As dependências do cosmic-ray não têm checksum da Forja.** Ele é um wheel, como o `mypy` e o `semgrep`: a Forja confere o pacote dele, e o `pip` resolve os outros 27 sem checksum do manifesto. Um deles (`yattag`) é construído do código-fonte na instalação. As outras três ferramentas de mutação têm tudo travado. É o "Item 2, resto" de "Pendências abertas".
5. **Não há remoção de comando em Python.** O cosmic-ray só tem o laço `for` de zero voltas, que contei como SBR. No Google, 72% dos mutantes são dessa família.
6. **Uma função passa a ser "fraca" com um mutante vivo, e o sorteio muda a cada execução.** O planejador pede testes antes da refatoração quando `protects` diz que a rede é fraca. Com a nota, a função `label` das amostras de aceitação (18 ramos `n == i`, testada de 0 a 19) passava; pelo método, `n == 0` por `n <= 0` vive, a etapa do autor de testes entra, e conforme a semente ela entrava ou não. As amostras passaram a conferir um valor abaixo de zero (decisão 38).

### Decisões tomadas dentro da tarefa, para o dono vetar

Como o cosmic-ray entra:

1. **O cosmic-ray que roda é só o que a Forja instala:** a versão 8.9.0, num ambiente virtual dela. No manifesto o executável tem nome próprio (`forja-cosmic-ray`), para um `cosmic-ray` do usuário no `PATH` não contar como instalado; o adaptador acha o da Forja pela pasta de scripts cujo ambiente tem o marcador `.forja-installed`.
2. **Tamanho e SHA-256 conferidos com o JSON do PyPI e com o arquivo baixado,** e a licença no GitHub (`sixty-north/cosmic-ray`, MIT).
3. **Quem roda o cosmic-ray é um lançador da Forja** (`languages/python/cosmic_ray_driver.py`), executado pelo interpretador do ambiente do cosmic-ray, com `-I`. Ele só põe em ordem o que é do cosmic-ray: os comandos `init`, `exec` e `dump`, chamados pela entrada da linha de comando dele no mesmo processo, e a sessão marcada como os filtros dele marcam (`skipped`).
4. **Dois passos.** No primeiro o cosmic-ray lista os mutantes dos arquivos mexidos; a Forja escolhe; no segundo ele roda os escolhidos. A sessão da lista fica na pasta temporária, fora das cópias, e cada cópia trabalha numa cópia dela.
5. **O limite de tempo é medido pela Forja:** os testes rodam uma vez na cópia sem alteração, pelo mesmo comando que o motor usa, e o limite é dez vezes esse tempo, nunca menos de 2 s (as constantes do motor). Vai para o `timeout` do cosmic-ray. Não usei o `cosmic-ray baseline`.
6. **O paralelismo é da Forja:** tantas cópias quantas `limits.workers` permite (uma por processador, sem a chave), nunca mais que os mutantes, repartidos um a um.
7. **Um mutante mandado rodar que volta sem veredito deixa o gate inconclusivo** (pulado, `incompetent`, erro da ferramenta). Nas outras ferramentas o mutante sem veredito só fica de fora; aqui a Forja sabe quais mandou rodar.
8. **O mutante que estoura o tempo conta como morto.** O cosmic-ray o registra como `killed` com a saída `timeout`.
9. **O comando de testes é o do adaptador, com `-x`,** escrito com `shlex.join`: o cosmic-ray o divide como um shell POSIX.
10. **Onde nada diz qual é a pasta do usuário, o lançador diz que é a pasta do relatório.** O `parso`, com que o cosmic-ray lê o código, pergunta por ela ao ser carregado e quebra sem resposta.
11. **Sem linhas, sem pasta temporária ou sem limite de tempo, a mutação não é planejada.**

O que roda e o que conta:

12. **As trocas por família,** na tabela do guia. Um operador só é trocado por outro da mesma espécie: aritmético por aritmético, de bits por de bits, deslocamento pelo outro deslocamento, comparação por comparação, `is` por `is not`. Nunca por `**`. Uma troca de espécie costuma quebrar o tipo dos operandos ou não terminar, e aí qualquer teste que só execute a linha mata o mutante.
13. **`NumberReplacer` conta com UOI:** é o `a` por `a++` e por `a--` do artigo, num número. **`AddNot` também,** como a condição negada do Stryker.NET.
14. **`ZeroIterationForLoop` conta com SBR:** o corpo do laço deixa de rodar. O texto do achado é `empty the block`.
15. **Não rodam:** `break` por `continue` e o inverso, a classe de exceção de um `except`, a remoção de decorador e os dois operadores que pedem uma variável na configuração.
16. **Das várias trocas que o cosmic-ray lista para o mesmo operador, uma é sorteada,** com a semente e o texto da linha (`one_for_each_place`). O sorteio da linha e o das sete (`choose`) não mudaram.
17. **É candidato o mutante que começa numa linha da tentativa.** O filtro de linhas do próprio cosmic-ray aceita o que só encosta nela.
18. **O número que aparece no achado é calculado pela Forja** (`10 -> 11`), como o cosmic-ray o calcula. A lista dele não traz o texto do mutante.

A tabela de nó árido de Python (leituras das referências):

19. **As três do apêndice para Python:** `if __name__ == "__main__"`, `print` e `assert`, e o valor padrão de parâmetro.
20. **Log pelo nome,** como nas outras: `logging`, ou variável ou atributo `log` ou `logger`, em qualquer caixa, com ou sem `_`, e o nome do método começando por um nível do `logging`.
21. **Saída padrão:** além de `print`, `write` em `sys.stdout` e em `sys.stderr`.
22. **Tempo: `sleep` sozinho, de `time` e de `asyncio`.**
23. **Flag: `DEFINE_...` de `flags` (absl) e `add_argument` (argparse).** O `add_argument` vale só pelo nome do método, contra a regra das outras tabelas de não tomar um método só pelo nome.
24. **`import` é árido,** para a regra transitiva: um `if` ou um `try` que só importa não tem a condição mutada.
25. **Exceção: o texto é árido,** a chamada a uma classe cujo nome termina em `Error` ou em `Exception`. A condição que leva ao `raise` continua mutada.
26. **Métodos de objeto: `__eq__`, `__hash__`, `__repr__` e `__str__`.** Em Java o apêndice fala dos que "costumam ser gerados"; em Python são escritos à mão. Segui a regra 7 e o que foi feito em C#. É a regra de que tenho menos certeza.
27. **Consulta a cache: `if k in c: return c[k]`.** A forma com `get` e teste de `None` não entrou.
28. **`pass` é o corpo vazio.**
29. **`len(x)` contra `0`** nunca vira comparação sempre verdadeira ou nunca verdadeira, e o `0` não vira `-1`.
30. **Na condição de um `while`, `<` não vira `!=`.** O apêndice fala da condição do `for`; o cosmic-ray faz essa troca, e o laço de contador de Python é o `while`.
31. **Não há regra de reserva de memória:** não achei forma em Python.
32. **A fronteira é a `lambda`.** A função definida com `def` dentro de código árido é árida com ele.

O que saiu, e o que ficou:

33. **O filtro por nome de teste saiu do adaptador de Python,** com a capacidade `TEST_FILTER_BY_TEST`. Só o motor o pedia. A chave `line_tests` não tem mais efeito em Python.
34. **Os quatro testes `slow` do motor com um projeto Python** (`tests/checks/test_mutation.py`): três passaram a `tests/languages/python/test_mutation.py`, com o cosmic-ray; o quarto, dos testes da linha, saiu.
35. **O caminho da nota ficou sem linguagem que o use** (`_verdict`, `min_score`, a função tocada inteira, a nota do `MutationReport`). Sai na tarefa 9, com as regras de Python do motor (`mutation/sites.py`), que ainda dizem que linha tem ponto de mutação. `thresholds.python.min_score` continua aceito, sem efeito.
36. **O driver de cobertura de Python continua anotando os testes de cada linha.** Não conferi se alguém ainda lê esse dado fora do `scripts/mutate.py`, que tem a própria cobertura.
37. **O projeto Python dos testes de pipeline (`Scene(real=True)`) recebe o cosmic-ray da Forja** quando ele está no `PATH`.
38. **As amostras de `tests/acceptance/samples.py` e de `tests/cli/test_e2e.py` passaram a conferir um valor abaixo do primeiro ramo.** Com elas como estavam, cinco testes `slow` de execução inteira falhavam ou passavam conforme a semente, quando o cosmic-ray estava no `PATH`. O teste do limite da nota de `tests/checks/test_characterization.py` passou a afirmar que a nota da política não tem efeito.

### O que a ferramenta mostrou, rodando

- **Roda no Windows, de fora do projeto.** Nada apareceu na pasta do projeto, e o arquivo mutado voltou ao que era.
- **Cada partida do cosmic-ray custa cerca de 0,6 s** (`init` 0,77 s, `dump` 0,62 s num arquivo de 21 linhas). Vinte e um mutantes levaram 13,8 s: 0,66 s cada, que é o `pytest`.
- **Listar é rápido:** 0,8 s num arquivo de 70 linhas e 2,2 s num de 1200 (2057 mutantes). A documentação fala em 15 a 30 s por mil linhas.
- **Ele lista muito:** 68 mutantes num arquivo de 21 linhas, 408 no arquivo do projeto gerado (72 linhas), 264 deles de alguma família.
- **O limite de tempo funciona no Windows:** um laço que não termina foi morto em 3,6 s com limite de 3 s, o arquivo voltou e nenhum processo de teste sobrou. O levantamento de 16/11 apontava o `os.killpg`, que o Windows não tem.
- **No Windows o arquivo vem com barra invertida** (`src\sample\mod.py`), e o leitor que já existia resolve.
- **Sem `USERPROFILE` nem `LOCALAPPDATA` o `parso` não carrega** (`Could not determine home directory`). Com a pasta do relatório no lugar, alguma coisa cria `AppData` dentro dela; fica na cópia.
- **A instalação pelo instalador da Forja levou 17 s:** 3414 arquivos, 56 MB, 28 pacotes.

### Medições

`MutationCheck.evaluate` em segundos, duas rodadas, uma execução de cada vez, máquina parada, com o ProBalance desligado. "Antes" é `397db1e`, numa árvore à parte; "antes" e "depois" são da mesma sessão. Medidor: `%LOCALAPPDATA%\forja-fase4\python\tarefa8\medir.py`, os projetos da fase 4 da leva de desempenho.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Pequeno (um caso aprovado, um rejeitado) | 5,43 / 5,48 | 8,10 / 8,11 | igual: aprovado, e rejeitado em `mod.py:6`; antes `- -> +` e a nota, depois `- -> *` |
| Gerado (12 funções novas, 300 testes em 30 arquivos) | 7,77 / 7,74 | 6,66 / 6,58 | **diferente:** antes rejeitado, com 13 sobreviventes e a nota; depois aprovado |

- No gerado, as sete linhas sorteadas com a semente do medidor foram 9, 26, 28, 51, 52, 56 e 63, das funções `f1`, `f4`, `f8`, `f9` e `f10`. As três só chamadas são `f3`, `f7` e `f11` (linhas 19 a 22, 43 a 46 e 67 a 70).
- Os 13 sobreviventes de antes estavam nas linhas 2 (dois), 3 e 4 (`f0`, mutantes equivalentes), 20 a 22, 44 a 46 e 68 a 70.
- O "antes" da fase 4, de 15/11, era 6,3 / 6,2 no pequeno e 9,5 / 9,1 no gerado, com o ProBalance ligado.

### Conclusões

- **Perda de 2,7 s no projeto pequeno,** 1,3 s por julgamento (de 2,7 s para 4,1 s). **Ganho de 1,2 vez no gerado** (7,8 s para 6,6 s).
- **A perda é o custo fixo:** duas partidas do cosmic-ray (listar e rodar) e os testes na cópia sem alteração. Não medi cada parte dentro do gate.
- **O ganho no gerado vem de rodar 7 mutantes e não 36,** e não da ferramenta: ela roda o comando inteiro para cada mutante, como o motor fazia, e paga as duas partidas a mais.
- **Sete por arquivo esconde linha fraca, e aqui escondeu todas.** É o que o método aceita perder; em Python e em Go a perda é no que roda.
- **As seis linguagens estão no método.** Do motor só resta, fora de Go, o que diz que linha tem ponto de mutação e o caminho da nota, que ninguém mais usa.

### Achados fora da tarefa, não tratados

- **`forja doctor` não lista o `cosmic-ray`,** como não lista as outras três ferramentas de mutação.
- **O texto de `weak_nets` (`orchestrator/measurer.py`) ainda fala em nota abaixo do limite.**
- **`tests/languages/test_templates.py::test_the_java_project_passes_its_test` falhou na rodada `slow` desta sessão.** Não defini `JAVA_HOME` no comando; não conferi se é só isso.

Tratado, fora do que a tarefa pedia: o exemplo de `docs/guia/forja-toml.md` dava uma nota mínima de mutação para Go, que não tem nota desde a tarefa 1. Saiu, com a linha da tabela.

### Verificação

No worktree, um comando de cada vez.

- `uv run ruff check .`, `ruff format --check src tests scripts/mutate.py` e `uv run mypy`: limpos, 685 arquivos no mypy.
- Suíte rápida, `-n 8`, no código final: 11151 aprovados e 41 pulados, em 292 s.
- Testes `slow` que julgam um projeto Python, `-n 4`, com o cosmic-ray da Forja no `PATH`, no código final: 70 aprovados, em 159 s. São `tests/languages/python`, `tests/checks/test_real_measurer.py`, `test_real_run.py`, `test_characterization.py`, `test_acceptance_3b.py`, `tests/acceptance` e `tests/cli/test_e2e.py`.
  - Nos sete de `tests/languages/python` o cosmic-ray roda de verdade em cinco casos: aprovado com o projeto deixado como estava, rejeitado com a troca do `-`, linha de log não achada e valor devolvido achado, a lista num ambiente sem pasta do usuário, e os dois passos sem o gate (morto, vivo e morto por tempo).
  - Os de `tests/acceptance` e `test_e2e.py` tinham rodado três vezes seguidas depois da mudança das amostras, porque o sorteio muda a cada execução: 10 aprovados em cada uma.
- O `cosmic-ray` foi instalado pelo instalador desta branch em `%LOCALAPPDATA%\forja\tools`, com o download de verdade.
- Mutação da própria Forja, `scripts/mutate.py --max-workers 4`, com limite de tempo forçado, em duas rodadas. A cobertura por teste levou 449 s e 445 s.
  - Primeira, em `mutation/tool.py` (113 mutantes), `mutation/arid.py` (341), `mutation/choice.py` (4), `core/reports/mutation_readers.py` (58), `checks/mutation_tool.py` (35), `languages/python/cosmic_ray.py` (9) e `languages/python/adapter.py` (33): 16 vivos, todos em código desta tarefa, em `tool.py` (1), `arid.py` (5), `mutation_readers.py` (6) e `mutation_tool.py` (4). Em cinco a condição era redundante e saiu; para os outros faltava o caso de teste, e ele foi escrito. `choice.py`, `cosmic_ray.py` e `adapter.py` não tiveram vivo. Dois sítios de `arid.py` em linha que nenhum teste rodava, nas regras de Python; escrevi os casos.
  - Segunda, nos quatro arquivos que tinham vivo: todos mortos, e nenhum sítio em linha sem teste.
- Revisão independente do código novo, por um agente de leitura: um achado. Se uma das cópias do projeto não pudesse ser feita, as outras seguiam sendo copiadas enquanto a pasta temporária era apagada. Corrigido, com teste: todas terminam antes de a falha subir. O motor (`mutation/executor.py`) copia do mesmo jeito que o código corrigido copiava; não mexi nele.
- Não rodou: a suíte completa com `slow`; os testes `slow` das outras linguagens; a mutação de `checks/mutation.py`, `core/adapters/scoped.py`, `core/reports/models.py`, `core/reports/readers.py`, `core/reports/formats.py` e `cli/session.py`; a mutação do lançador, que o `scripts/mutate.py` roda sem os testes que o exercitam (são `slow`); `forja instalar` pelo executável; execução com agente real; Linux e macOS.
- Não provado com o cosmic-ray: projeto abaixo da raiz do repositório numa execução de verdade (só com a ferramenta de mentira); projeto sem a pasta `src`; testes que não são do `pytest`; mais de uma cópia trabalhando ao mesmo tempo numa execução de verdade com mais de sete mutantes; arquivo com fim de linha do Windows; Python do projeto diferente do 3.12.

### Material fora do repositório

- Em `%LOCALAPPDATA%\forja-fase4\python\tarefa8`: `prova.py` e `prova_tempo.py` (as provas, antes do código), `arvore.py` e `arvore.txt` (a gramática de Python), `escolha.py` e `taxa.py` (o sorteio no projeto gerado), `instalar.py`, `medir.py`, `mutar.ps1`, `texto_pdf.py`, `resultados.jsonl`, `erro.log`, `mutate.log`, a árvore `antes` (o `src` e o `tests` de `397db1e`) e as pastas `pacote` (o wheel e o código-fonte baixados), `fontes` (o código-fonte extraído, lido), `artigo` (o artigo do Google e o texto dele), `cr` (o ambiente da prova), `lista` e `env-prova`.
- Em `%TEMP%`: as pastas `forja-tarefa8-*` das provas e as `forja-fase4-py-*` e `forja-mutants-*` que as medições e os testes tenham deixado; não conferi.

### Para retomar

- **Onde se trabalha:** no worktree `.claude/worktrees/mutacao-nova-abordagem`. O checkout principal está em `correcoes-p0`, e o `DIARIO.md` de lá só aponta para este.
- **A tarefa 8 está em `2135d87`,** commitada a pedido do dono em 17/11/2026.
- **A tarefa 9 da fila da mutação é a próxima:** o fecho. O dono aceitou a perda da tarefa 8 no projeto pequeno e manteve o sorteio de um por linha e sete por arquivo no que roda. Uma sessão nova serve, com o plano, esta entrada e o guia.
- **O cosmic-ray da Forja está instalado** em `%LOCALAPPDATA%\forja\tools\cosmic-ray\8.9.0`. Os testes `slow` de Python que o usam são pulados sem `tools\cosmic-ray\8.9.0\Scripts` no `PATH`.
- **Nesta sessão nada foi recusado pelo classificador de permissões:** o cosmic-ray recém-baixado rodou no modo em que a sessão estava.
- **O leitor de PDF da sessão não funciona nesta máquina** (falta o `pdftoppm`). O texto do artigo do Google está em `tarefa8\artigo\4203.txt`.
- O resto de "Para retomar" das entradas das tarefas 4, 6 e 7 continua valendo.

## 17/11/2026 — tarefa 9 da fila da mutação: o fecho

Sessão nova, no worktree `.claude/worktrees/mutacao-nova-abordagem`, a partir de `4fbf002`. Commit `916c52e`, na branch `mutacao-nova-abordagem`, só na máquina, feito quando o dono pediu. Com esta tarefa a fila da mutação está fechada: as seis linguagens estão no método, o motor da Forja só serve Go, e a mutação da própria Forja usa o cosmic-ray e o método.

O que mudou está no código e no guia: `docs/guia/gates/mutacao.md` (as seções "Que alterações a Forja faz, em Go", "Chaves" e "Linha sem teste"), `docs/guia/forja-toml.md`, o `README.md` e o texto de abertura do `scripts/mutate.py`. Esta entrada guarda o que eles não dizem.

Orçamento declarado: 6 h, 8 núcleos na suíte rápida e 4 no `scripts/mutate.py` e nos testes `slow`, cerca de 3 milhões de tokens. O tempo não foi medido por relógio: as execuções longas somaram cerca de 1 h 40 (a suíte completa, 37 min; quatro suítes rápidas de 5 min; quatro rodadas de mutação; quatro de medição). Os tokens não foram medidos. Três agentes, um de cada vez no que edita: um de leitura (o mapa do que restava de não-Go, 173 mil tokens), um de busca (o blog do Google, que não veio; baixei a página e li o texto inteiro, como o artigo) e um de edição, só de testes (196 mil tokens).

### Pontos para o dono

**Decisões do dono, em 17/11/2026,** ponto a ponto, com as palavras dele entre aspas:

- **Ponto 1: "Sem supressão".** O mutante de `sites.py:61` não entra no `mutation-suppressions.toml`. O código não mudou: quando a semente o sorteia, o script termina em 3 com ele. A leitura de que o código fica como está é minha.
- **Ponto 2: "Sim, não usamos mais o indicador, aprendemos isto com o material lido do Google sobre mutação".** A chave `min_score` fica recusada.
- **Pontos 3, 4 e 6: "OK".**
- **Ponto 5: "Explique melhor".** Expliquei na conversa, com três saídas. A resposta do dono não escolheu nenhuma das três e deu a regra: "para todas as linguagens da Forja existe uma aplicação externa que trata o teste de mutação, logo reprovação deveriam vir ou destas ferramentas ou do output destas ferramentas e analisadas pela Forja, óbvio com a REGRA DE OURO que é seguir o que os artigos lidos e aprendidos do Google determinam". E em seguida: "Arquivos sem testes ou linhas não testadas deveriam ser travadas sobre o mandate de Code Coverange e não mutação. Só pode ser mutado o que possui teste." Feito no `scripts/mutate.py`; o gate do produto fica para a tarefa seguinte. Está tudo na entrada seguinte.
- **Ponto 7:** não foi comentado.
- **"commit, mas novamente a branch de trabalho era o outro Worktree existente, então novamente estamos com branches divergentes".** Commitei. Conferi as branches antes: `correcoes-p0` (`ae26b21`, o checkout principal, sem nada pendente) é ancestral de `mutacao-nova-abordagem`. Não há commit lá que falte aqui; ela está atrás, e um avanço rápido (`git merge --ff-only`) a traz para cá sem conflito. Não o fiz: o plano de 16/11 deixa a ida da branch a `correcoes-p0` com o dono, e perguntei.

1. **Um mutante vivo na própria Forja, que só uma pessoa pode suprimir.** `src/forja/mutation/sites.py:61`, função `_change`: `parent == "unary_expression"` por `parent >= "unary_expression"`. Em Go nenhum nó de nome posterior a `unary_expression` tem um `!` ou um `-` como filho direto, então nenhum teste distingue os dois: é um mutante equivalente. O `mutation-suppressions.toml` pede a aprovação de uma pessoa, e não escrevi a entrada. A que proponho: `file = "src/forja/mutation/sites.py"`, `function = "_change"`, `change = "== -> >="`, com esse motivo. Com a semente `65a10414` o script termina em 3 por causa dele.
2. **A chave `thresholds.<linguagem>.min_score` deixou de ser aceita.** O diário dizia que ela saía no fecho (decisão 18 da tarefa 1, decisão 9 da tarefa 6); o guia dizia que continuava aceita, para o `forja.toml` de antes não ser recusado. Segui o diário. Um `forja.toml` que a traz em `[checks.mutation]` passa a ser recusado, com o caminho da chave na mensagem.
3. **A regra da linha sem teste mudou de fonte em cinco linguagens** (decisões 1 a 3, abaixo). Num caso o achado muda de espécie: um arquivo que o relatório de cobertura não traz e cujos mutantes os testes matam deixa de reprovar como linha sem teste.
4. **O `scripts/mutate.py` só muta o diff.** Não há mais como rodar todos os mutantes de um arquivo, nem a rodada "antes de uma versão" (`--mutate-all`). É o método: sete por arquivo, nas linhas da mudança. A lista "Mutações e verificações que não rodaram", de "Pendências abertas", ficou sem como ser cumprida.
5. **Dois arquivos da Forja reprovam o script sempre que uma linha de código deles muda:** `languages/python/coverage_driver.py` e `languages/python/cosmic_ray_driver.py`. Rodam como script, em outro processo, só nos testes `slow`, e a cobertura por teste do script é a da suíte rápida. Nesta tarefa o `coverage_driver.py` mudou, e o script termina em 3 com `no test runs it, so no mutant can be judged (line(s) 36)`.
6. **A conferência de máquina ocupada saiu do `scripts/mutate.py`.** Era do motor (decisão do dono de 14/11: o estouro de tempo só mata se a máquina não for a causa). Com o cosmic-ray o mutante que estoura o limite conta como morto, como no gate de Python. O limite continua sendo dez vezes o tempo da cópia sem alteração, vezes o número de processos dela.
7. **A cobertura de Python deixou de anotar os testes de cada linha** (decisão 9). Era o ponto 36 da tarefa 8.

### Decisões tomadas dentro da tarefa, para o dono vetar

A linha sem teste, sem as regras do motor:

1. **Num arquivo que o relatório de cobertura conhece, nada mudou:** a linha executável que nenhum teste executou reprova, antes de qualquer mutante.
2. **Num arquivo que o relatório não traz, quem diz que a linha tem código é quem faz os mutantes.** Em Go, as regras do motor, como antes. Em Python, o cosmic-ray: a linha em que ele lista um mutante de uma família do método, em código árido ou não (`forja.mutation.tool.makeable`); com uma linha dessas, nenhum mutante roda. Em JavaScript, TypeScript, Java e C#, a ferramenta que já rodou: a linha em que ela fez um mutante de uma família que nenhum teste matou (`unreached`). Antes eram as regras do `unclebob/mutator` escritas para cada linguagem, que saíram.
3. **Nessas quatro linguagens a ferramenta roda antes de a linha sem teste reprovar,** quando o arquivo está fora do relatório de cobertura. Antes reprovava sem rodar mutante.
4. **Um mutante que um teste matou, num arquivo fora do relatório de cobertura, não é linha sem teste:** um teste chegou a ele. Antes toda linha com ponto de mutação de um arquivo desses reprovava, e nenhum teste escrito mudava isso.
5. **Projeto de linguagem que não é Go e que nenhuma ferramenta serve deixa o gate inconclusivo** (`mutation: nothing makes the mutants of this <linguagem> project`). Antes ia para o motor, pelo caminho da nota. Só acontece onde o adaptador não nomeia ferramenta: JavaScript ou TypeScript sem Vitest nem Jest.

O que saiu, conferido no código:

6. **De `mutation/sites.py`:** as regras de Python, Java, C#, JavaScript e TypeScript (`and`, `or`, `not`, `===`, `!==`, `??`, `?.`, `True` e `False`, os tipos de TypeScript, os nomes de função e de classe de cada linguagem), `function_spans` e `supports`. `discover` e `productive` recusam arquivo que não é Go. `tree`, que lê a árvore de qualquer linguagem para pôr nela o mutante de uma ferramenta, ficou.
7. **De `checks/mutation.py`:** `min_score`, os limites padrão, a função tocada inteira (`touched_functions`, `whole_functions`), `_verdict`, o ramo da nota em `protects` e o `selector` de `failed_test`, que nenhum adaptador tinha mais. `BY_THE_METHOD` virou `ON_THE_ENGINE`.
8. **`MutationReport.score`** (`core/reports/models.py`) e **`_drop_bytecode`** (`mutation/executor.py`): apagar o bytecode de Python em volta de um mutante só servia a projeto Python no motor.
9. **O driver de cobertura de Python não anota mais os testes de cada linha.** Só o caminho de `limits.line_tests` lia esse dado, e ele só existe em Go. O leitor do relatório continua entendendo os contextos do `coverage.py`.
10. **Ficou, por ser de Go:** `limits.line_tests`, o histórico de quem matou cada mutante, `AdapterRunner`, `judged_first`, `Mutant.first`, a operação `TEST_LINES`. O `AdapterRunner` também mede o limite de tempo do cosmic-ray.
11. **Ficou, sem ser do motor:** os adaptadores de Python, Java, C# e TypeScript recusam o pedido de rodar testes escolhidos (`request.tests`), e o formato `TEST_LINES_JSON` continua com leitor e sem quem o escreva em `src`. São do contrato dos adaptadores, não do motor; não mexi.
12. **As citações ao `unclebob/mutator` saíram do guia** nos quatro lugares em que ele ainda era dado como regra ou como comparação. Em comentários de `src` que não reescrevi, continuam.

O `scripts/mutate.py`:

13. **Usa as peças do gate, não uma cópia delas:** `forja.mutation.tool.chosen` e `makeable`, `cosmic_ray.list_argv` e `run_argv`, o leitor do relatório do cosmic-ray, `copy_of` e `added_lines`. O que é do script: a cobertura por teste, a escolha dos testes de cada mutante, o canário e as supressões.
14. **As linhas são as de `git diff --unified=0 <base> -- src`,** mais todas as linhas dos arquivos que o git ainda não conhece. `--base` é `HEAD` sem a opção. Arquivo dado na linha de comando só restringe.
15. **A semente é nova a cada execução, e é impressa;** `--seed` repete. O artigo sorteia. Com semente fixa, quem matasse os sete mutantes de um arquivo nunca veria os outros.
16. **Os testes de um mutante são os arquivos de teste que executam a linha dele,** e o cosmic-ray roda um comando de testes por execução: os mutantes julgados pelos mesmos arquivos vão juntos, uma execução por grupo, tantas ao mesmo tempo quantas `--max-workers` permite, cada uma numa cópia. É o "só os testes que cobrem a linha" do método, que o gate de Python não tem.
17. **O mutante que sobrevive aos testes da linha é julgado de novo por todos os testes do arquivo-fonte** antes de contar como vivo. Já era assim: a cobertura pode dar a linha ao teste errado.
18. **Saíram:** `--all`, `--mutate-all`, `--since-last-run` e o histórico em `.metrics/mutate`. O método não guarda veredito de uma execução para a seguinte.
19. **O nome da função de um mutante, que as supressões usam, é calculado pelo script com `ast`.** Fora de função, `<module>`: o cosmic-ray faz mutante em código de módulo, e o motor não fazia. As entradas de hoje do `mutation-suppressions.toml` trazem o texto da alteração como o motor o escrevia (`1 -> 0`); as que o cosmic-ray não escreve igual (`1 -> 2`) deixam de casar. Não conferi quantas.
20. **Um arquivo-fonte que nenhum teste rápido executa só reprova se o cosmic-ray pode fazer mutante nas linhas mexidas dele.** Antes reprovava sempre: mexer só no texto de abertura de um `__init__.py` reprovava.
21. **A linha mexida que nenhum teste executa é listada e não reprova,** como antes; agora o script diz quais são (era um achado da tarefa 3).

### O que a ferramenta mostrou, rodando

- **O StrykerJS diz `survived`, e não `uncovered`, do mutante de um arquivo que nenhum teste importa.** A primeira versão da regra da linha sem teste só contava `uncovered`, e num projeto de verdade, com Vitest, a tentativa saiu como mutante vivo. O teste com a ferramenta de verdade pegou; a regra passou a contar os dois (decisão 2). Os testes com ferramenta de mentira passavam.
- **O `coverage.py` e o Vitest deixam fora do relatório o arquivo que nenhum teste carrega.** Li nos adaptadores que nenhum dos dois é mandado incluir os arquivos não carregados; em Python e em TypeScript o teste com a ferramenta de verdade confirma o resultado.
- **O canário do script com o cosmic-ray leva 3 s:** uma listagem e duas execuções.
- **Vinte e dois mutantes, em doze execuções do cosmic-ray, levaram 35 s** com quatro cópias. A cobertura por teste levou 456 s e a cópia sem alteração 211 s (38 arquivos de teste): o custo de uma rodada é o de antes dos mutantes.

### Medições

`MutationCheck.evaluate` em segundos, quatro rodadas, uma execução de cada vez. "Antes" é `4fbf002`, numa árvore à parte; "antes" e "depois" são da mesma sessão. Nas rodadas 1 e 2 o "antes" rodou primeiro; nas 3 e 4, o "depois". Medidores: `medir.py` (Python) e `medir_go.py` (Go) em `%LOCALAPPDATA%\forja-fase4\python\tarefa9`, os das tarefas 8 e 2. Não conferi se o ProBalance estava ligado.

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Python, pequeno | 8,22 / 8,51 / 8,53 / 8,28 | 8,88 / 8,83 / 8,50 / 8,30 | igual: aprovado, e rejeitado em `mod.py:6`, `- -> *` |
| Python, gerado | 6,71 / 6,82 / 6,75 / 6,68 | 6,83 / 7,24 / 6,79 / 6,56 | igual: aprovado |
| Go, pequeno | 6,30 / 6,51 / 6,58 / 6,35 | 6,38 / 6,65 / 6,72 / 6,40 | igual: aprovado, e rejeitado em `calc.go:8` |
| Go, gerado | 5,40 / 5,04 / 5,24 / 5,16 | 5,13 / 5,39 / 5,21 / 5,09 | igual: rejeitado em `calc.go:54` e `calc.go:81` |

Java, C#, JavaScript e TypeScript não foram medidos: o caminho deles só muda quando o arquivo está fora do relatório de cobertura.

### Conclusões

- **Sem perda.** Nas duas primeiras rodadas o "depois" de Python saiu de 0,1 s a 0,6 s mais lento; com a ordem invertida a diferença some (até 0,1 s para os dois lados). Era a ordem das execuções.
- **A cobertura de Python sem os testes de cada linha não ficou mais rápida que se veja** nesses projetos.
- **O que falhou foi o que só a ferramenta de verdade mostra.** A regra nova passou em todos os testes com ferramenta de mentira e estava errada para o StrykerJS. Em Java e em C# ela continua provada só com ferramenta de mentira.
- **O método acha o que a rodada inteira achava, em menos mutantes, e muda com a semente.** A primeira semente matou os 22; a segunda achou dois vivos, um por falta de teste e um equivalente.
- **A fila da mutação está fechada.** Do plano de 16/11 falta só o que é do dono: levar a branch a `correcoes-p0`.

### Achados fora da tarefa, não tratados

- **O formato `TEST_LINES_JSON` tem leitor e testes, e nada em `src` o escreve** (`core/reports/test_lines.py`, `readers.py`).
- **`Site.function` e `MutantResult.function` ainda falam em nome qualificado;** em Go é só o nome da função ou do método.
- **Comentários de `mutation/executor.py` e de `mutation/model.py` ainda citam o `unclebob/mutator`.**
- **`MutationCheck.language` tem `"python"` como padrão,** de quando o motor era de Python.
- Continuam, da tarefa 8: `forja doctor` não lista as quatro ferramentas de mutação; `test_the_java_project_passes_its_test`, que tinha falhado lá, não falhou na suíte completa desta sessão, com `JAVA_HOME` definido (não conferi se rodou ou foi pulado).

### Verificação

No worktree, um comando de cada vez.

- `uv run ruff check .`, `ruff format --check src tests scripts/mutate.py` e `uv run mypy`: limpos no código final, 685 arquivos no mypy.
- Suíte rápida, `-n 8`, no código final: 10821 aprovados e 41 pulados, em 300 s.
- **Suíte completa com `slow`, `-n 4`,** com as ferramentas da Forja e o JDK no `PATH`: 11163 aprovados e 42 pulados, em 2209 s. Não conferi quais são os 42; a suíte rápida pula 41. **Rodou antes de três mudanças:** a regra passar a contar `survived` (`mutation/tool.py`), o script deixar de reprovar o arquivo sem teste que não tem o que mutar, e os dois testes novos com ferramenta de verdade. Depois delas rodaram a suíte rápida e os dois itens seguintes, não a completa.
- Testes de mutação com ferramenta de verdade das cinco pilhas (`tests/languages/{typescript,python,java,csharp,go}/test_mutation.py`), `-n 4`, no código final: 37 aprovados, nenhum pulado, em 88 s. Dois são novos: o módulo de Python que nenhum teste importa, com o cosmic-ray, e o arquivo de TypeScript que nenhum teste importa, com o StrykerJS e o Vitest.
- Os três testes `slow` do `scripts/mutate.py`, com o cosmic-ray de verdade: o canário, o comando de testes que falha sozinho (o canário reprova) e o mutante que nunca termina, morto pelo limite com o arquivo de volta ao que era.
- Mutação da própria Forja pelo script novo, `--max-workers 4`, com limite de tempo forçado, sobre as linhas desta tarefa (11 arquivos de `src`), em quatro rodadas:
  - Semente `fadaccdc`: 22 mutantes, todos mortos. Terminou em 3 por dois arquivos sem teste rápido, o `coverage_driver.py` e o `mutation/__init__.py`, que só teve o texto de abertura mexido; daí a decisão 20.
  - Semente `65a10414`, com a cobertura reaproveitada: 22 mutantes, 2 julgados de novo por todos os testes, 2 vivos. `mutation/tool.py:586` (`!=` por `<`, na comparação de nomes de arquivo de `unreached`): faltava o caso do arquivo de nome anterior, e ele foi escrito, com o mesmo para `makeable`. `mutation/sites.py:61`: o ponto 1 para o dono.
  - A mesma semente, só em `tool.py`: os 7 mortos.
  - Semente `e1a9964f`, em `tool.py` e `checks/mutation.py`, depois da última mudança de `src`: 14 mutantes, todos mortos.
- Trabalho do agente de edição: conferido pelo resultado (suíte, ruff e mypy) e pelo relatório dele; li por inteiro os casos novos de `tests/checks/test_mutation_method.py` que depois alterei, e não os outros arquivos que ele portou.
- Não rodou: a suíte completa depois das três mudanças ditas acima; a medição de Java, C#, JavaScript e TypeScript; `forja` pelo executável com um `forja.toml` que traga `min_score`; execução com agente real; Linux e macOS.
- Não provado com ferramenta de verdade: a linha sem teste em arquivo fora do relatório de cobertura em Java (PIT) e em C# (Stryker.NET), onde o JaCoCo e o coverlet trazem todas as classes; o mesmo com o Jest; o projeto sem ferramenta de mutação (decisão 5). O `scripts/mutate.py` com `--base` diferente de `HEAD`, com arquivo novo que o git não conhece e com uma supressão que case com um mutante do cosmic-ray só rodou nos testes, com o git e o cosmic-ray de mentira.

### Material fora do repositório

- Em `%LOCALAPPDATA%\forja-fase4\python\tarefa9`: `medir.py`, `medir_go.py`, `medir.ps1` e `resultados.jsonl` (a medição), `suite.ps1` (a suíte com as ferramentas no `PATH` e limite de tempo), `mutar.ps1`, `mutate.log` e `mutate-1.log` a `mutate-3.log` (as quatro rodadas de mutação), `completa.log`, `novos.log` e `pulados.log`, os `.err` de cada um e a árvore `antes` (o `src` e o `tests` de `4fbf002`).
- Na pasta temporária da sessão: a página do blog do Google e os scripts que usei para ler o texto dela e para cortar e juntar arquivos. Some com a sessão.
- Em `%TEMP%`: as pastas `forja-mutants-*`, `forja-canary-*` e `forja-fase4-*` que as rodadas tenham deixado; não conferi.

### Para retomar

- **Onde se trabalha:** no worktree `.claude/worktrees/mutacao-nova-abordagem`. O checkout principal está em `correcoes-p0`.
- **A tarefa 9 está em `916c52e`,** commitada a pedido do dono em 17/11/2026.
- **Para ver a mutação desta tarefa:** `scripts/mutate.py --base 4fbf002`.
- **Abertos para o dono:** os pontos 3 a 6 da entrada da tarefa 8, de que ele não falou. O ponto 5 foi decidido e a branch foi a `correcoes-p0`: entrada seguinte.
- **Seguinte:** a verificação de cobertura, da entrada seguinte. Depois dela, fora da mutação: a fila do suporte por linguagem (instalar dependência nova só existe para PyPI) e o que o dono decidiu em 14/11, em "Pendências abertas".
- **Para rodar a suíte com as ferramentas da Forja:** `suite.ps1 -minutos <n> -nome <log> -pytest "<argumentos>"`, na pasta `tarefa9`. Os argumentos são separados por espaço: uma expressão de `-k` ou de `-m` com espaço não passa.
- Nesta sessão nada foi recusado pelo classificador de permissões.
- O resto de "Para retomar" das entradas das tarefas 4, 6, 7 e 8 continua valendo.

## 17/11/2026 — decisão do dono: linha e arquivo sem teste são da cobertura, não da mutação

Mesma sessão da tarefa 9, depois do commit `916c52e`. Mudou o `scripts/mutate.py` e os testes dele: commit `3322cd3`, feito quando o dono pediu. O gate do produto não mudou: fica para a tarefa descrita no fim desta entrada.

### Decisão do dono

Respondendo ao ponto 5 da entrada da tarefa 9, em duas mensagens:

- "para todas as linguagens da Forja existe uma aplicação externa que trata o teste de mutação, logo reprovação deveriam vir ou destas ferramentas ou do output destas ferramentas e analisadas pela Forja, óbvio com a REGRA DE OURO que é seguir o que os artigos lidos e aprendidos do Google determinam".
- "Arquivos sem testes ou linhas não testadas deveriam ser travadas sobre o mandate de Code Coverange e não mutação. Só pode ser mutado o que possui teste."

É o que o artigo diz: só a linha do diff que é coberta e não é árida ganha mutante, e a cobertura do diff é mostrada à parte, na revisão de código.

### O que o código mostra

- **A Forja não tem verificação de cobertura.** `checks/coverage.py` só mede, para a mutação e para o CRAP; nenhuma classe de verificação julga a cobertura, e `checks/specs.py` não tem um `coverage`.
- **Quem trava a linha nova sem teste é só o gate de mutação** (`UNTESTED_LINE`, em `checks/mutation.py`), e o achado vai ao autor de testes pelo tipo dele (`orchestrator/task_cycle.py`, `untested_targets`).
- **A mutação nasce em `observation`.** Sem a promoção dela, a linha nova sem teste hoje só aparece no relatório.
- Não li por inteiro `core/gates`, o `measurer.py` nem a política: o plano abaixo é um esboço.

### Feito nesta sessão

- **No `scripts/mutate.py`, só um mutante reprova.** O arquivo-fonte que nenhum teste rápido executa não ganha mutante e é listado (`no test runs it (no mutant)`), como a linha mexida sem teste já era. A decisão 20 da entrada da tarefa 9 caiu, com a função que a servia; o cosmic-ray volta a não ser perguntado sobre arquivo sem teste.
- Com isso os dois lançadores (`coverage_driver.py` e `cosmic_ray_driver.py`) deixam de reprovar o script: o ponto 5 está fechado.

### Não feito, de propósito

**A linha sem teste continua no gate de mutação do produto.** Tirá-la agora deixaria a linha nova sem teste sem trava nenhuma, porque a verificação de cobertura não existe. As duas mudanças andam juntas. Até lá valem as decisões 1 a 5 da entrada da tarefa 9, que a tarefa seguinte desfaz (`makeable`, `unreached` e `Untested` saem).

### Verificação

- `ruff check .`, `ruff format --check` e `mypy`: limpos, 685 arquivos.
- Testes do script: 44 rápidos e os 3 `slow`, com o cosmic-ray de verdade, aprovados. A suíte rápida inteira e a completa não rodaram depois desta mudança, que só toca o script e o arquivo de teste dele.
- `scripts/mutate.py --max-workers 4 --base 4fbf002`, com cobertura nova (418 s) e limite de tempo forçado, semente `26521ed6`: 22 mutantes, todos mortos, código de saída 0. Os dois arquivos sem teste rápido saíram listados, sem reprovar. Log em `tarefa9\mutate.log`; o da rodada anterior passou a `mutate-4.log`.

### A tarefa seguinte: a verificação de cobertura

**Propósito:** a linha acrescentada que nenhum teste executa e o arquivo de produção que nenhum teste carrega passam a ser travados por uma verificação de cobertura, e o gate de mutação só muta o que tem teste, igual nas seis linguagens.

**Pronto quando:** a verificação nova reprova a linha executável acrescentada sem teste e o arquivo mexido que nenhum teste carrega, nas seis linguagens, provado com a ferramenta de cobertura de verdade de cada uma; `checks/mutation.py` não tem mais achado de linha sem teste; o planejador (`protects`, `weak_nets`) soma as duas verificações; o guia diz o que cada uma faz; a suíte completa com `slow` passa; medido antes e depois.

**Decisões minhas no esboço, para o dono vetar antes de a tarefa começar:**

1. **Nome e lugar:** verificação `coverage`, no gate 7, antes de `mutation`.
2. **Modo padrão `blocking`.** O dono disse "travadas"; hoje a regra só trava se a mutação foi promovida. Muda o comportamento padrão de todo projeto.
3. **A regra é a de hoje, linha a linha:** toda linha executável acrescentada precisa de um teste que a execute, árida ou não. Não é um percentual de cobertura do diff.
4. **O achado é o mesmo** (`FindingKind.UNTESTED_LINE`), e vai ao autor de testes como hoje.
5. **O relatório de cobertura tem de trazer todo arquivo de produção da tentativa, carregado ou não.** É o adaptador de cada linguagem que absorve isso. Hoje o `coverage.py` e o Vitest deixam de fora o arquivo que nenhum teste carrega (visto nesta sessão); Go, Java, C# e o Jest não foram conferidos.
6. **A cobertura continua medida uma vez por tentativa** e dividida entre `coverage`, `mutation` e `crap`.

**A fila, uma tarefa por sessão, na ordem, com as proteções de sempre:**

| # | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **A verificação `coverage` no núcleo:** política, `specs`, medidor, guia. Passa para ela a regra do arquivo que o relatório conhece. A mutação fica só com o caso do arquivo fora do relatório, até a tarefa de cada linguagem. | os casos de linha sem teste das seis linguagens reprovam pela verificação nova; medido antes e depois |
| 2 | **Python:** o relatório do `coverage.py` traz o arquivo que nenhum teste importa. | provado com a ferramenta de verdade; o caso sai da mutação em Python |
| 3 | **JavaScript e TypeScript com Vitest.** | o mesmo |
| 4 | **JavaScript e TypeScript com Jest.** | o mesmo |
| 5 | **Go.** | o mesmo, ou a prova de que o perfil já traz o arquivo |
| 6 | **Java, com Maven e com Gradle.** | o mesmo, para o JaCoCo |
| 7 | **C#.** | o mesmo, para o coverlet |
| 8 | **Fecho:** saem `makeable`, `unreached`, `Untested` e o uso das regras de Go para dizer linha sem teste; a suíte completa com `slow`. | a leva pronta |

A primeira sessão dessa fila começa lendo por inteiro `checks/coverage.py`, `core/gates`, a política e o `measurer.py`, e fecha este plano antes de escrever código.

### Para retomar

- **Commitado a pedido do dono, em 17/11/2026:** o script e os testes dele em `3322cd3`, e esta entrada no commit seguinte.
- **`correcoes-p0` foi avançada até a ponta desta branch,** por avanço rápido (`git merge --ff-only`), a pedido do dono, no mesmo dia. As duas branches apontam para o mesmo commit. Nada foi enviado ao remoto: `origin/correcoes-p0` e `origin/mutacao-nova-abordagem` continuam onde estavam.
- **A próxima sessão** é a tarefa 1 da fila acima. O dono recebeu as seis decisões do esboço e não falou delas: continuam para ele vetar.
