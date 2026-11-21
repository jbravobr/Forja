# Diário de bordo

Registro do trabalho sobre a Forja. Os números dos itens vêm da avaliação técnica de 11/11/2026 (P0 a P4, itens 1 a 40), guardada em [AVALIACAO.md](AVALIACAO.md).

O diário guarda só o que está aberto: o que não foi concluído, o que falta decidir e as discussões em aberto. Ficam também as decisões do dono que continuam valendo, para não serem perguntadas de novo, e o que é preciso para rodar nesta máquina. O que foi entregue e verificado sai, e o texto fica no histórico do git. Cada sessão acrescenta a sua entrada no fim; quando o trabalho dela é entregue, a entrada sai e só o que ficou aberto passa para as seções abaixo.

**Onde está o texto que saiu** (limpeza de 17/11/2026, a pedido do dono):

- `git show 939174f:DIARIO.md`: as entradas de 16 e 17/11/2026 — a mudança de referência da mutação, as nove tarefas da fila da mutação, o formato e o lint próprios, a falta de memória de 16/11 e a decisão sobre linha sem teste. Com elas, as medições, as provas, as verificações e as decisões tomadas dentro de cada tarefa.
- `git show 927a809:DIARIO.md`: as 28 entradas de 11/11 a 15/11/2026.
- `%LOCALAPPDATA%\forja-fase4\cobertura\tarefa1\DIARIO-antes-da-limpeza-20261117.md`: o diário inteiro como estava antes desta limpeza. É o único lugar com a entrada completa da tarefa 1 da fila da cobertura, que não estava em commit nenhum.

**Entregue, sem entrada neste diário:** a primeira leva do P0 e os itens 11 a 29 e 31 a 41 da avaliação (o 41 foi acrescentado depois: o gate de mutação mais rápido); a leva de desempenho da mutação, encerrada em 15/11; o agente rodar testes e lint em todas as linguagens; o projeto só de JavaScript; o formato e o lint próprios em Java e em TypeScript e JavaScript; a fila da mutação, nove tarefas, fechada em `916c52e`. O que desses trabalhos ficou por fazer está nas seções abaixo.

## Estado em 21/11/2026

- **Onde se trabalha:** no worktree `.claude/worktrees/mutacao-nova-abordagem`, branch `mutacao-nova-abordagem`. "Todo o trabalho é sob a branch mutacao-nova-abordagem" (dono, 21/11). O checkout principal (`C:\Users\jbrav\source\forja`) está em `correcoes-p0`, e o `DIARIO.md` de lá é o de `939174f`, velho: o diário que vale é este. `correcoes-p0` está em `939174f`, e `mutacao-nova-abordagem` à frente dela. Conferir branch e worktree antes de começar: em 16/11 uma sessão trabalhou em `correcoes-p0` por engano e pagou trabalho duas vezes.
- **Commitado a pedido do dono, em 17/11/2026:** as tarefas 1 a 5 da fila da cobertura num commit só, `f761c68` (38 arquivos), e o diário no commit seguinte. Um commit por tarefa pedia separar trechos misturados nos mesmos arquivos, e os estados do meio não seriam os verificados.
- **Commitado a pedido do dono, em 21/11/2026:** a tarefa 6 da fila da cobertura em `cbde45d` (`tests/languages/java/test_pit_runs.py` e `docs/guia/gates/mutacao.md`), e este diário no commit seguinte. `mutacao-nova-abordagem` fica quatro commits à frente de `correcoes-p0`. A árvore do worktree ficou limpa.
- **Remoto, conferido em 21/11 pelas referências locais, sem `fetch`:** nada foi enviado desde 16/11. `origin/correcoes-p0` está em `e6be960`, 34 commits atrás; `origin/mutacao-nova-abordagem` em `a1f39cf`, 34 atrás depois dos dois commits de 21/11; `main` em `699d936`.
- **Em andamento:** a fila da cobertura. A tarefa 4 (Jest) mostrou perda no projeto pequeno, a fila parou e o dono a aceitou na mesma sessão (decisão 11). As tarefas 5 (Go), 6 (Java) e 7 (C#) foram entregues como prova: o perfil do `go test`, o relatório do JaCoCo e o do coverlet já traziam o arquivo, e `src` não mudou. **A tarefa 8 (o fecho) está escrita, verificada e commitada (`f7658c3`):** a suíte completa com `slow` passou (11206 aprovados), medido antes e depois sem perda. Com ela a fila da cobertura está pronta; ficam os pontos 27 a 29 de "Abertos para o dono".
- **Commitado a pedido do dono, em 21/11/2026 ("Commitar agora"):** a tarefa 8 em `f7658c3` (dois arquivos de `src`, seis de teste e `docs/guia/gates/mutacao.md`), e este diário no commit seguinte. `mutacao-nova-abordagem` fica oito commits à frente de `correcoes-p0`.
- **Em andamento desde 21/11:** a fila do suporte por linguagem, item 1 (instalar dependência nova nas seis linguagens). O dono decidiu quem escreve a trava (decisão 12). O plano, com sete tarefas, está em "Fila da dependência nova", commitado a pedido do dono ("commite") no commit seguinte a `0b22d7b`. Nada de `src` mudou ainda.
- **Commitado a pedido do dono, em 21/11/2026 ("commite e siga para a proxima tarefa"):** a tarefa 7 da fila da cobertura em `a64f20f` (`tests/languages/csharp/test_mutation.py` e `docs/guia/gates/mutacao.md`), e este diário no commit seguinte. `mutacao-nova-abordagem` fica seis commits à frente de `correcoes-p0`.
- **O engano de branch se repetiu em 21/11.** A sessão da tarefa 7 começou no checkout principal, leu o `DIARIO.md` velho de lá e reescreveu a tarefa 1 em `correcoes-p0`: trabalho pago duas vezes, percebido só ao achar `forja-fase4\cobertura\tarefa1` a `tarefa6` já existentes. Nada foi commitado. O dono mandou descartar; o classificador de permissões recusou o `git restore .`, e **o checkout principal ficou com 36 arquivos modificados e 2 novos, sem commit**, até o dono rodar o descarte (`git restore .` e apagar `src/forja/checks/coverage_gate.py` e `tests/checks/test_coverage_gate.py`, em `C:\Users\jbrav\source\forja`). O aviso do item acima não bastou: a sessão só lê este diário depois de já estar no worktree certo.
- **Queda de luz em 17/11, entre 20:27 e 20:54,** com as tarefas 1 a 4 sem commit. Nada se perdeu: os 39 arquivos mexidos foram conferidos (nenhum vazio, nenhum byte nulo), o `git fsck` saiu limpo, não havia processo órfão, e a suíte rápida deu o mesmo resultado de antes da queda.
- **Depois dela:** a fila do suporte por linguagem e o que o dono decidiu em 14/11, em "A fazer".

## Decisões do dono que valem

Não se reabrem nem se perguntam de novo.

**Mutação (16 e 17/11/2026)**

1. **A verdade é o que o Google aplica e descreve** (regra 2 do `CLAUDE.md`), e a execução é da ferramenta de cada linguagem: Stryker.NET (C#), StrykerJS (TypeScript e JavaScript), PIT (Java) e cosmic-ray (Python). Go fica no motor da Forja, com as regras do Google; o `ooze` não entra. Onde há ferramenta, o motor da Forja não gera nem roda mutante: da Forja fica a política em volta (dizer as linhas do diff, ler o relatório, um por linha e sete por arquivo, tirar o nó árido, dar o veredito). Confirmado em 17/11.
2. **Não há nota de mutação.** A chave `min_score` é recusada: "não usamos mais o indicador". O veredito é pelo mutante vivo: em `blocking`, a tentativa volta ao autor de testes uma vez, com os achados; o que continuar vivo vai para o resumo e não bloqueia. Em `observation`, só o relatório.
3. **Um mutante por linha e sete por arquivo.** Vale no que roda em Go e em Python; nas outras quatro a ferramenta roda os mutantes das linhas do diff e a Forja mostra um por linha e sete por arquivo. **O sorteio fica** ("mantenho o sorteio", 17/11), sabendo que esconde linha fraca: no projeto gerado de Python, 38 de 400 sementes não pegam nenhuma das três funções que os testes só chamam.
4. **O autor de testes pode responder "não útil" a um achado, com o motivo.** O achado não é cobrado de novo e vai para o resumo; o dono lê e decide o que vira regra de nó árido.
5. **A perda de tempo no projeto pequeno está aceita** em Jest, Vitest, C# e Python. É o custo fixo de partida da ferramenta.
6. **"PIT inteiramente aceito".** Ficam como limites dele: não tem mutador de conector lógico, só remove chamada de método e roda a classe inteira do arquivo mexido. Todo mutador que o PIT liga por padrão roda, com os três de retorno.
7. **`src/forja/mutation/sites.py:61`: "Sem supressão".** É um mutante equivalente (`==` por `>=` em `_change`). Quando a semente o sorteia, `scripts/mutate.py` termina em 3 por causa dele; com a semente `65a10414` isso acontece. Não é defeito novo.
8. **`scripts/mutate.py` só muta o diff,** e a conferência de máquina ocupada saiu dele ("OK", 17/11).
9. **Linha e arquivo sem teste são da cobertura, não da mutação:** "Arquivos sem testes ou linhas não testadas deveriam ser travadas sobre o mandate de Code Coverange e não mutação. Só pode ser mutado o que possui teste." E a reprovação por mutação vem da ferramenta, ou da saída dela analisada pela Forja, seguindo os artigos do Google. É o que a fila da cobertura entrega.
10. **Todas as ADRs saíram.** O gate `adr` do produto, que cobra registro de decisão no repositório do usuário, não mudou.
11. **A perda fixa da cobertura com o Jest está aceita, tirando os `*.config.*`** (17/11, resposta à pergunta da tarefa 4 da fila da cobertura: "Aceitar, tirando os *.config.*"). O Jest sobe um grupo de processos para olhar os arquivos não carregados; no projeto pequeno o gate fica cerca de 0,3 s mais lento por execução.

**Dependência nova (21/11/2026)**

12. **A trava é escrita pela ferramenta da linguagem.** Quando a tentativa acrescenta uma dependência, o passo de instalação da Forja roda a ferramenta do ecossistema (`go`, `npm`, `dotnet`, Gradle), ela atualiza a trava que o projeto já tem, e a trava entra no commit da tentativa. Python fica como está: o `pip` não tem trava, e `uv.lock` e `poetry.lock` são de ferramentas que a Forja não roda; a diferença fica registrada. Resposta do dono à pergunta "Quem escreve a trava quando a tentativa acrescenta uma dependência?": "Ferramenta da linguagem".

**Anteriores (14 e 15/11/2026)**

- **Ferramenta nova:** o ecossistema oficial da Microsoft para o .NET é de código aberto, e nenhuma ferramenta oficial dele fica fora da Forja. Antes de incluir uma ferramenta nova, a licença é conferida no GitHub; se é de código aberto e a ferramenta é necessária, entra sempre.
- **Suportar uma linguagem é usar as ferramentas do ecossistema dela:** o `dotnet` para C#, o Maven e o Gradle para Java, e assim por diante. Python é só a linguagem em que a Forja é escrita. Peças da Forja em Java, C# e JavaScript, postas na execução dos testes, fazem parte desse suporte.
- **Teste segue complexidade, não tamanho, e o esforço segue Pareto.** São pilares do dono para como se testa; os gates da Forja não mudam por causa deles agora.
- **Overlay de links: não fazer. CRAP pelo `crapper`: não trocar.** O `lizard` e a fração de linhas ficam.
- **Desempenho da mutação:** ficam recusados encurtar o tempo-limite e pular a reconferência, e toda mudança entra com medição antes e depois e com comparação de vereditos. A leva de desempenho está encerrada: a escolha dos testes da linha e as medições que faltavam só voltam se o dono reabrir.

**Condução**

- Commit, envio ao remoto e ida de uma branch a outra são do dono.
- **Medição com perda para a fila e volta ao dono.** Cada tarefa de uma fila é medida antes de a seguinte começar.
- **Modo manual só para a parte que roda ferramenta recém-baixada,** quando o classificador de permissões a recusar.

## Fila da cobertura (pronta e commitada)

**Propósito:** a linha acrescentada que nenhum teste executa e o arquivo de produção que nenhum teste carrega passam a ser travados por uma verificação de cobertura, e o gate de mutação só muta o que tem teste, igual nas seis linguagens.

**Pronto quando:** a verificação nova reprova a linha executável acrescentada sem teste e o arquivo mexido que nenhum teste carrega, nas seis linguagens, provado com a ferramenta de cobertura de verdade de cada uma; `checks/mutation.py` não tem mais achado de linha sem teste; o planejador (`protects`, `weak_nets`) soma as duas verificações; o guia diz o que cada uma faz; a suíte completa com `slow` passa; medido antes e depois.

Uma tarefa por sessão, na ordem, com orçamento declarado e um processo pesado de cada vez.

| # | Tarefa | Pronto quando | Estado |
| --- | --- | --- | --- |
| 1 | **A verificação `coverage` no núcleo:** política, `specs`, medidor, guia. Passa para ela a regra do arquivo que o relatório conhece. A mutação fica só com o caso do arquivo fora do relatório, até a tarefa de cada linguagem. | os casos de linha sem teste das seis linguagens reprovam pela verificação nova; medido antes e depois | escrita e verificada, commit `f761c68` |
| 2 | **Python:** o relatório do `coverage.py` traz o arquivo que nenhum teste importa. | provado com a ferramenta de verdade; o caso sai da mutação em Python | escrita e verificada, commit `f761c68` |
| 3 | **JavaScript e TypeScript com Vitest.** | o mesmo | escrita e verificada, commit `f761c68` |
| 4 | **JavaScript e TypeScript com Jest.** | o mesmo | escrita e verificada, commit `f761c68`; perda de 0,3 s no projeto pequeno, aceita pelo dono |
| 5 | **Go.** | o mesmo, ou a prova de que o perfil já traz o arquivo | provado e verificado, commit `f761c68`; `src` não mudou |
| 6 | **Java, com Maven e com Gradle.** | o mesmo, para o JaCoCo | provado e verificado, commit `cbde45d`; `src` não mudou |
| 7 | **C#.** | o mesmo, para o coverlet | provado e verificado, commit `a64f20f`; `src` não mudou |
| 8 | **Fecho:** saem `makeable`, `unreached`, `Untested` e o uso das regras de Go para dizer linha sem teste; a suíte completa com `slow`. | a leva pronta | escrita e verificada, commit `f7658c3` |

**Como ficou, nas seis linguagens:** o relatório de cobertura traz o arquivo de produção que nenhum teste carrega, com o mecanismo de cada ferramenta (em Python, o `source` do `coverage.py`; com o Vitest, o `coverage.include`; com o Jest, o `collectCoverageFrom`; em Go, o `-coverpkg=./...` que o adaptador já passava; em Java e em C#, nada: o JaCoCo e o coverlet já fazem o relatório do que foi compilado). `coverage` reprova a linha acrescentada sem teste; `mutation` só faz mutante na linha de um arquivo que o relatório traz e que ele não dá como não executada, e não tem achado de linha sem teste. Do arquivo que o relatório não traz ninguém cobra a linha nova (ponto 28).

### Tarefa 1: escrita e verificada, commit `f761c68`

A partir de `939174f`. A linha acrescentada que nenhum teste executa, num arquivo que o relatório de cobertura conhece, é travada pela verificação `coverage`, no gate 7, antes de `mutation`. O que mudou está no código e no guia (`docs/guia/gates/mutacao.md`, `docs/guia/gates/README.md` e `docs/guia/forja-toml.md`).

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` e `mypy`: limpos, 687 arquivos.
- Suíte rápida, `-n 8`: 10835 aprovados e 41 pulados. Depois dela entraram a correção de um teste `slow` de aceitação e um teste rápido novo (`test_a_check_is_not_changed_after_it_is_made`); a suíte rápida inteira não rodou de novo.
- As seis linguagens reprovam a linha sem teste pela verificação nova, com a ferramenta de cobertura de verdade: `coverage.py`, o perfil do `go test`, o JaCoCo com Maven e com Gradle, o coverlet, e a cobertura do Vitest e do Jest.
- Testes `slow` de `tests/checks`, `tests/orchestrator`, `tests/cli` e `tests/mutation`: 219 aprovados.
- Mutação da própria Forja sobre as linhas da tarefa, semente `382e1100`: 20 mutantes, um vivo (`checks/coverage_gate.py:45`), tratado com o teste novo; a segunda rodada, só nesse arquivo, saiu sem vivo.
- Medido antes e depois em Python e em Go, projeto pequeno e gerado: sem perda, vereditos iguais. Java, C#, JavaScript e TypeScript não foram medidos. Os números estão em `%LOCALAPPDATA%\forja-fase4\cobertura\tarefa1\resultados.jsonl`.

**Pontos para o dono, sem resposta:**

1. **O comportamento padrão de todo projeto mudou.** A tentativa que acrescenta uma linha executável sem teste é reprovada e volta ao autor de testes. Antes isso só acontecia com a mutação promovida a bloqueio; em observação, que é o padrão dela, a linha só aparecia no relatório.
2. **O arquivo que nenhum teste carrega ainda só trava com a mutação promovida.** Fecha nas tarefas 2 a 7.
3. **Com `coverage` em observação e `mutation` em bloqueio, um mutante pode aparecer em código sem teste.** A mutação tira as linhas que o relatório dá como não executadas; a linha de continuação de um comando de várias linhas e a linha de assinatura não estão nesse conjunto. No padrão não acontece: `coverage` reprova antes e a mutação não roda. Não provado com ferramenta de verdade.

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **As seis decisões do esboço entraram como estavam,** e o dono as recebeu sem falar delas: verificação `coverage`, no gate 7, antes de `mutation`; modo padrão `blocking`; a regra é linha a linha (toda linha executável acrescentada precisa de um teste que a execute, árida ou não), sem percentual; o mesmo achado (`FindingKind.UNTESTED_LINE`), que vai ao autor de testes pelo caminho de sempre; o relatório trazer todo arquivo de produção, que é das tarefas 2 a 7; a cobertura medida uma vez por tentativa e dividida entre `coverage`, `mutation` e `crap`.
2. **`on_inconclusive` padrão `premise`,** como `mutation` e `crap`: cobertura que não pôde ser medida não é linha sem teste.
3. **A classe fica em `checks/coverage_gate.py`;** `checks/coverage.py` continua sendo quem roda a ferramenta.
4. **O texto do achado é `no test runs this new line; a test for it is needed`.** O do caso que ficou na mutação continua com `before mutation` no fim.
5. **A mutação tira as linhas que o relatório diz que nenhum teste executou** (`with_a_test`), e não fica só com as que ele diz cobertas: o `coverage.py` só marca a primeira linha de um comando de várias linhas.
6. **Em Go, num arquivo que o relatório conhece, as regras do motor deixaram de dizer linha sem teste.** Só o relatório diz.
7. **A cobertura que não pôde ser medida não é medida de novo para a verificação seguinte** (`CoverageShare.undecided`). No planejador (`weak_nets`) ela rodava uma vez por função; agora, uma por projeto.
8. **`weak_nets` pergunta primeiro à cobertura e depois à mutação.** Função com linha sem teste é fraca sem rodar mutante.
9. **Nos testes da Forja que montam o medidor, `coverage` entra em observação,** como `mutation` já entrava. O padrão do registro é `blocking`, conferido em `tests/checks/test_pieces.py` e no teste do guia.
10. **Na tela, a verificação aparece como `cobert.`,** e o gate 7 continua com o nome `mutacao`.

**Não rodou:** a suíte completa com `slow`, que é do fecho; os `slow` de `tests/languages` fora dos sete arquivos de mutação; `forja` pelo executável com `[checks.coverage]` no `forja.toml`; a retomada de uma execução cuja política congelada não tem `coverage`.

**Não provado com ferramenta de verdade:** o ponto 3 acima; a mutação sem as linhas sem teste nas quatro linguagens de ferramenta (em Go foi provada).

**Achados fora da tarefa, não tratados:**

- `checks.mutation.commands` e `checks.coverage.commands` não existem: `run_coverage` lê `commands` dos valores da verificação que mede primeiro, e nenhuma das três declara a chave. O comando de cobertura do projeto não tem como ser trocado por verificação.
- Em Go o achado de linha sem teste vem em duas linhas (`calc.go:8` e `calc.go:9`): o perfil conta a chave que fecha a função no mesmo bloco do corpo. Já era assim.

### Tarefa 2: escrita e verificada, commit `f761c68`

Sobre a árvore da tarefa 1, sem commit entre as duas. O relatório do `coverage.py` passou a trazer o módulo que nenhum teste importa, com todas as linhas de código como não executadas, e a verificação `coverage` reprova cada uma. Mudou um arquivo de `src`: `languages/python/coverage_driver.py` passa `source` ao `coverage.py`. `checks/mutation.py` não mudou.

Orçamento declarado: 2 h, 8 núcleos na suíte rápida e 4 nos `slow`, cerca de 1,5 milhão de tokens. As execuções longas somaram cerca de 1 h 15: a suíte rápida duas vezes (4 min 33 s e 5 min), os `slow` de 18 min 10 s, quatro rodadas de `test_real_languages.py` (duas cortadas pelo limite, de 8 e de 9 min, e duas inteiras, de 11 min cada) e quatro de medição. O arquivo `test_real_languages.py` sozinho leva 11 min com `-n 4`: o limite dele é de 15 min para cima. O tempo de relógio e os tokens não foram medidos. Nenhum agente.

**Como o `coverage.py` acha o arquivo, lido no código da versão 7.16.2** (`inorout.py`, `files.py`, `control.py`): com `source`, depois da medição ele percorre cada pasta dada e marca como medido, sem linha executada, todo `.py` que pode ser importado: o que está no topo da pasta ou numa pasta com `__init__.py`. Uma pasta sem `__init__.py` é cortada com tudo o que tem dentro. O `omit` do projeto continua valendo. O lançador lê o `source` que o projeto declara (`get_option("run:source")`) e grava a soma dele com as pastas da Forja (`set_option`), antes de a medição começar.

**Respostas do dono aos três pontos da entrega, na mesma sessão (17/11):**

1. **A pasta sem `__init__.py`: "OK".** Li como limite aceito, com a opção `include_namespace_packages` desligada. A leitura é minha. O módulo novo numa pasta assim, que nenhum teste carrega, continua fora do relatório. Enquanto a tarefa 8 não chega, quem o acusa ainda é `mutation`, pelo cosmic-ray (`makeable`), e só com a mutação promovida a bloqueio. Depois da tarefa 8, ninguém.
2. **O módulo que nenhum teste carrega reprova em toda linha executável: "me parece perigoso".** Expliquei, e a regra ficou como está; o dono não a mudou. Um teste que importe o módulo executa as linhas de `import`, de constante e de `def`, e sobram as de corpo de função. Ficaram duas perguntas abertas, em "Abertos para o dono", pontos 23 e 24.
3. **O `source` do projeto: "vamos seguir com a sua recomendação".** A recomendação era somar em vez de substituir. Feito: o lançador nunca mede menos do que o projeto pede.

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` (688 arquivos) e `mypy` (687): limpos, no código final.
- Suíte rápida, `-n 8`, no código final: 10838 aprovados e 41 pulados, em 301 s.
- Com o `coverage.py` de verdade, dois testes rápidos novos em `tests/languages/python/test_adapter.py`. O primeiro: o relatório traz o módulo não importado de um pacote na raiz, o da raiz do projeto e o de `src` (pelo `PYTHONPATH` que o adaptador põe); não traz o de uma pasta sem `__init__.py`. O segundo: com `source = ["../shared"]` na configuração do projeto, a pasta de fora continua medida e o módulo não importado do projeto continua vindo.
- Pelo gate, com o `coverage.py` e o cosmic-ray de verdade (`tests/languages/python/test_mutation.py`, 9 aprovados no código final): o módulo novo que nenhum teste importa reprova por `coverage`, nas linhas 4 (o `def`) e 5; `mutation` aprova o mesmo módulo, sem mutante.
- Testes `slow` no código final, `-n 4`: `tests/languages/python` (9), `tests/checks/test_acceptance_3b.py` (3) e `tests/checks/test_real_languages.py` (26, em 658 s), cada conjunto sozinho e depois os três juntos (38 aprovados em 683 s).
- **Uma falha que não se repetiu.** A primeira rodada dos três conjuntos juntos mostrou uma falha no 24º teste e foi cortada pelo limite de 8 minutos, antes do resumo: o teste não ficou identificado. Nas rodadas seguintes, com os conjuntos separados e juntos de novo, nenhum falhou. A causa não foi achada.
- Testes `slow` de `tests/checks`, `tests/orchestrator`, `tests/cli`, `tests/mutation` e `tests/languages/python`, `-n 4`: 228 aprovados em 1090 s, com a primeira versão do lançador, a que substituía o `source` do projeto. Depois da troca pela soma, desse conjunto só rodaram os 38 acima.
- Medido antes e depois, uma execução de cada vez, sem processo de Python, Java, .NET ou Node vivo antes. "Antes" é a árvore do começo da tarefa (`tarefa2\antes`). As rodadas 1 e 2 são da primeira versão do lançador, e as 3 e 4, do código final; nas pares o "depois" rodou primeiro. Sem perda, vereditos iguais nas quatro:

| Projeto | Antes (rodadas 1 a 4) | Depois (rodadas 1 a 4) | Veredito |
| --- | --- | --- | --- |
| Python, pequeno | 8,47 / 8,30 / 8,94 / 8,68 | 8,22 / 8,22 / 8,60 / 8,60 | igual: aprovado, e rejeitado em `mod.py:6`, `- -> *` |
| Python, gerado | 6,59 / 6,58 / 6,83 / 6,93 | 6,59 / 6,65 / 6,83 / 6,89 | igual: aprovado |

Os dois projetos medidos não têm `.venv` nem `node_modules` dentro da pasta. O custo da procura num projeto que os tem não foi medido; pelo código lido, as duas pastas são cortadas no primeiro nível, por não terem `__init__.py`.

**O que mudou de comportamento, dito ao dono:**

1. **Num módulo que nenhum teste carrega, toda linha executável reprova,** também a do `def`, a do `import` e a da constante. Antes só reprovavam as linhas em que o cosmic-ray listava mutante, e só com a mutação em bloqueio.
2. **O relatório passa a trazer todo `.py` importável do projeto que nenhum teste executou,** não só os da tentativa. O adaptador de Python dá como produção tudo o que não é teste nem fixture (`languages/python/adapter.py`, `classify`): `setup.py`, `noxfile.py`, `__main__.py` e os scripts da raiz entram, e uma tentativa que acrescenta linha num deles é reprovada.
3. **O que vai ao autor de testes é cortado em `UNTESTED_LIMIT`** (`orchestrator/task_cycle.py`, `untested_targets`); o relatório leva todos os achados.

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **O mecanismo é o do próprio `coverage.py` (`source`),** e não uma lista de arquivos passada pela Forja: o contrato dos adaptadores e `run_coverage` não mudaram.
2. **As pastas que a Forja soma são a pasta do projeto e o que o `PYTHONPATH` aponta dentro dela.** O adaptador já põe `src` no `PYTHONPATH` quando a pasta existe; o lançador lê dali, sem conhecer o nome `src`. As pastas que só o `pythonpath` do `pytest.ini` nomeia não entram.
3. **Com `source`, o `coverage.py` só mede o que está nessas pastas e ignora o `include` do projeto,** com um aviso (`include-ignored`). O `source_pkgs` e o `omit` do projeto continuam valendo: um arquivo que o projeto põe em `omit` fica fora do relatório, e `coverage` não o julga.
4. **"O caso sai da mutação em Python" foi lido como comportamento, não como código:** o módulo não importado chega a `mutation` com as linhas dadas como não executadas, e ela não faz mutante nelas. `makeable` e `Untested` continuam em `checks/mutation.py`, para o arquivo fora do relatório (a pasta sem `__init__.py`), e saem na tarefa 8, como o plano diz.

**Não rodou:** a suíte completa com `slow` (é do fecho); os `slow` de `tests/languages` das outras linguagens, que a tarefa não tocou; `scripts/mutate.py`, porque o único arquivo de `src` que a tarefa mudou é o lançador, fora do alcance dele ("Mutação da própria Forja", abaixo), e as linhas da tarefa 1 já tinham sido mutadas; execução com agente real.

**Não provado com ferramenta de verdade:** projeto com `.venv` dentro da pasta; projeto com `omit`, `include` ou `source_pkgs` na configuração do `coverage.py`, ou com um nome de pacote em `source`; projeto abaixo da raiz do repositório; `coverage.py` mais antigo que o 7.16.2; o módulo não importado com um comando de várias linhas, em que as linhas de continuação não vêm como não executadas e `mutation` ainda pode fazer mutante (ponto 3 da tarefa 1).

### Tarefa 3: escrita e verificada, commit `f761c68`

Na mesma sessão da tarefa 2, a pedido do dono ("continue"), sobre a árvore dela. O relatório do Vitest passou a trazer o arquivo que nenhum teste importa, com o código dele como não executado, e a verificação `coverage` reprova cada linha. Mudou um arquivo de `src`: `languages/typescript/adapter.py` acrescenta `--coverage.include=**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}` ao comando de cobertura do Vitest. O Jest não mudou: é a tarefa 4.

Orçamento declarado: 1 h 30, 8 núcleos na suíte rápida e 4 nos `slow`, cerca de 1 milhão de tokens. As execuções longas somaram cerca de 25 min (a suíte rápida, 4 min 38 s; os `slow`, 12 min 20 s e 1 min 24 s; duas rodadas de medição). O tempo de relógio e os tokens não foram medidos. Nenhum agente.

**Como o Vitest trata o `include`, lido no código da versão 5.1.0** (a que a Forja instala ao lado do StrykerJS; `dist/chunks`):

- Sem `coverage.include`, o relatório só tem os arquivos que os testes carregam (`getUntestedFiles` devolve vazio). Com ele, o Vitest procura os arquivos que casam, a partir da raiz do projeto, e acrescenta os não carregados.
- A opção da linha de comando toma o lugar da do `vitest.config`, também nas listas (`vitest:config:cli`: "we want to OVERRIDE options"). Não há como somar pela linha de comando.
- O `coverage.exclude` do projeto continua valendo, porque a Forja não o passa. O Vitest acrescenta por conta própria os arquivos de teste, os de configuração, os de `setupFiles` e `node_modules`. O padrão de `exclude` é vazio: `dist`, `build` e `coverage` não saem sozinhos.

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` (688 arquivos) e `mypy` (687): limpos, no código final.
- Suíte rápida, `-n 8`, no código final: 10838 aprovados e 41 pulados, em 279 s.
- Pelo gate, com o Vitest 5.0.5 de verdade (`tests/languages/typescript/test_mutation.py`, 7 aprovados): o arquivo novo que nenhum teste importa reprova por `coverage` em `other.ts:2` (o `return`); um `types.d.ts` ao lado, só de tipos, não dá achado nem quebra a medição; `mutation` aprova o mesmo arquivo, sem mutante vivo.
- Testes `slow` de `tests/languages/typescript`, `tests/checks/test_real_languages.py` e `tests/checks/test_acceptance_3b.py`, `-n 4`: 76 aprovados e 1 pulado, em 740 s. O pulado é de `test_own_real.py:232`, por desenho ("the compiler says it in TypeScript, and typescript-eslint leaves it to it").
- Medido antes e depois, duas rodadas, ordem invertida na segunda, uma execução de cada vez, máquina parada. "Antes" é a árvore do começo da tarefa (`cobertura\tarefa3\antes`). Sem perda, vereditos iguais:

| Projeto | Antes | Depois | Veredito |
| --- | --- | --- | --- |
| Vitest, pequeno | 7,95 / 7,91 | 8,30 / 7,89 | igual: aprovado, e rejeitado em `calc.ts:6`, `a - b -> a + b` |
| Vitest, gerado | 8,70 / 8,56 | 8,57 / 8,99 | igual: rejeitado, os mesmos sete mutantes vivos |

Nos dois projetos medidos todo script é carregado por algum teste: o `include` não acrescenta arquivo nenhum ali. O custo num projeto com muitos arquivos que nenhum teste carrega não foi medido; o Vitest transforma cada um deles para dizer quais linhas têm código.

**Pontos para o dono, sem resposta:**

1. **O `coverage.include` do projeto é substituído, não somado.** Em Python o dono escolheu somar (tarefa 2, resposta 3); no Vitest a linha de comando não soma. O padrão da Forja cobre todo script dentro da raiz do projeto, então o que se perde do que o projeto pediu é o arquivo de fora da raiz (com `allowExternal`) e o de outra extensão (`.vue`, `.svelte`), que a Forja não julga. Somar pede ler o `vitest.config` ou passar um arquivo de configuração da Forja por cima do do projeto. Não fiz.
2. **`dist`, `build` e `coverage` dentro do projeto entram no relatório,** como não executados, se o projeto não os exclui. Na cópia de trabalho de uma tentativa essas pastas só existem se estão no git. Não provado nem medido.
3. **A linha do `function` não reprova, e em Python a do `def` reprova.** O relatório do Vitest dá como código só os comandos; a linha de assinatura não está nele. Um arquivo novo sem teste dá um achado por comando.
4. **Os dois pontos abertos da tarefa 2 valem aqui também** ("Abertos para o dono", 23 e 24): o script de produção que teste nenhum importa por natureza, e o comentário que tira a linha da cobertura (no Vitest, `/* v8 ignore */` e `/* istanbul ignore */`; não conferi no código nem rodando).

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **O mecanismo é o do próprio Vitest (`coverage.include`), pela linha de comando.** O contrato dos adaptadores não mudou.
2. **O padrão é o das extensões que o adaptador já trata como script** (`_SCRIPT_SUFFIXES`), num padrão só, com chaves.
3. **A Forja não passa `coverage.exclude`:** passar tiraria o do projeto.

**Não rodou:** a suíte completa com `slow` (é do fecho); os `slow` das outras linguagens; `scripts/mutate.py`, porque a tarefa mudou duas linhas de `src` (uma constante e um argumento) e a rodada leva cerca de 20 min. Essas duas linhas ficam sem mutação.

**Não provado com ferramenta de verdade:** Vitest mais antigo que o 5.0.5 (de memória, não conferido: até o 3 havia a opção `coverage.all`); projeto com `coverage.include` ou `coverage.exclude` no `vitest.config`; projeto com `dist` ou `build` dentro; projeto de JavaScript puro com Vitest e arquivo não importado; projeto abaixo da raiz do repositório; o provedor `istanbul` no lugar do `v8`.

### Tarefa 4: escrita e verificada, commit `f761c68`

Em 17/11, sessão nova, sobre a árvore da tarefa 3, sem commit entre elas. O relatório do Jest passou a trazer o arquivo que nenhum teste importa, com o código dele como não executado, e a verificação `coverage` reprova cada linha. Mudou um arquivo de `src`: `languages/typescript/adapter.py` acrescenta ao comando de cobertura do Jest `--collectCoverageFrom=**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}`, o mesmo padrão do Vitest, e `--collectCoverageFrom=!**/*.config.*`. `checks/mutation.py` não mudou.

Orçamento declarado: 1 h 30, 8 núcleos na suíte rápida e 4 nos `slow`, cerca de 1 milhão de tokens. As execuções longas somaram cerca de 50 min, por causa da segunda volta depois da decisão do dono: os `slow` do Jest (1 min 31 s), a suíte rápida duas vezes (5 min 2 s e 4 min 59 s), os `slow` duas vezes (12 min 27 s e 12 min 19 s), quatro rodadas de medição e o Jest sozinho (nove execuções). O tempo de relógio e os tokens não foram medidos. Nenhum agente.

**A perda medida e a decisão do dono.** A primeira versão passava só o primeiro padrão. No projeto pequeno o gate ficou cerca de 0,7 s mais lento por execução (rodadas 1 e 2), a fila parou e o caso foi ao dono. Resposta, na mesma sessão: **"Aceitar, tirando os *.config.*"** (decisão 11). O segundo padrão entrou, e as rodadas 3 e 4 são do código final: a perda ficou em cerca de 0,3 s.

Uma execução de cada vez, máquina parada, ordem invertida nas rodadas pares. "Antes" é a árvore do começo da tarefa (`cobertura\tarefa4\antes`). Vereditos iguais nas oito execuções de cada projeto:

| Projeto | Antes (rodadas 1 a 4) | Depois, primeira versão (1 e 2) | Depois, código final (3 e 4) | Veredito |
| --- | --- | --- | --- | --- |
| Jest, pequeno, caso aprovado | 8,67 (a primeira execução da sessão) / 6,66 / 6,76 / 6,80 | 7,38 / 7,41 | 7,11 / 7,09 | igual: aprovado |
| Jest, pequeno, caso rejeitado | 6,49 / 6,74 / 6,79 / 6,76 | 7,31 / 7,44 | 7,03 / 7,02 | igual: rejeitado em `calc.ts:6`, `a - b -> a + b` |
| Jest, gerado | 25,31 / 23,44 / 25,27 / 23,41 | 24,11 / 23,61 | 23,83 / 23,95 | igual: rejeitado, os mesmos sete mutantes vivos |

No gerado a diferença some no ruído. Antes da rodada 3 havia dois processos `python` vivos, que saíram sozinhos antes de eu ler a linha de comando deles; a medição só começou com nenhum vivo. De quem eram não foi achado.

**A causa, lida no código do Jest 30.5.2 e medida com o Jest sozinho** no projeto pequeno (três rodadas, as três variantes em sequência, depois de uma rodada de aquecimento): sem a opção, 1,34 / 1,34 / 1,35 s; com ela, 1,87 / 1,82 / 1,85 s; com ela e com um segundo padrão que tira os arquivos de configuração (`--collectCoverageFrom=!**/*.config.*`), 1,61 / 1,59 / 1,63 s. São duas parcelas de cerca de 0,25 s:

- **O Jest sobe um grupo de processos para olhar os arquivos não carregados** (`CoverageReporter._addUntestedFiles`), sempre que algum arquivo casa com o padrão e `maxWorkers` é maior que 1, mesmo quando todos já foram carregados. É custo fixo do mecanismo.
- **O `jest.config.js` casa com o primeiro padrão,** nenhum teste o carrega, e o Jest o instrumentava. A Forja não o julga (`classify` dá os `*.config.*` como configuração de ferramenta). É a parcela que o segundo padrão tirou.

No gate a diferença medida é maior que a do Jest sozinho (0,7 s contra 0,5 s na primeira versão); a diferença entre as duas não foi explicada.

**Como o Jest trata o `collectCoverageFrom`, lido no código da versão 30.5.2** (`@jest/reporters`, `@jest/transform`, `jest-config`, `jest-runtime`, `jest-haste-map`):

- Sem a opção, o relatório só tem os arquivos que os testes carregam (`shouldInstrument`). Com ela, o Jest procura no mapa de arquivos dele os que casam com o padrão, a partir do `rootDir`, e acrescenta os não carregados com o código como não executado.
- O mapa de arquivos só tem o que está nas pastas de `roots`, com as extensões de `moduleFileExtensions`, fora `node_modules` e o que `modulePathIgnorePatterns` tira.
- Ficam fora, mesmo casando: os arquivos de teste (`testMatch`, `testRegex`), o que `coveragePathIgnorePatterns` tira, os de `setupFiles`, `setupFilesAfterEnv`, `globalSetup` e `globalTeardown`, as pastas `__mocks__` e os `.json`. Um arquivo com `/* istanbul ignore file */` também (comentário no código do `CoverageWorker`; é o ponto 24 de "Abertos para o dono").
- A opção da linha de comando toma o lugar da do `jest.config` (`setFromArgv`). Repetida, vira lista; um padrão com `!` na frente tira arquivos.
- O arquivo que o Jest não consegue transformar dá uma mensagem de erro e a execução segue (`Failed to collect coverage from`). Não rodei esse caso.

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` (688 arquivos) e `mypy` (687): limpos, no código final.
- Suíte rápida, `-n 8`, no código final: 10838 aprovados e 41 pulados, em 299 s.
- Pelo gate, com o Jest 30.5.2 de verdade (`tests/languages/typescript/test_jest_mutation.py`, 6 testes, no código final): o arquivo novo que nenhum teste importa reprova por `coverage` em `other.ts:1` (o `export function`) e em `other.ts:2` (o `return`); um `types.d.ts` ao lado, só de tipos, não dá achado nem quebra a medição; `mutation` aprova o mesmo arquivo, sem mutante vivo.
- Testes `slow` de `tests/languages/typescript`, `tests/checks/test_real_languages.py` e `tests/checks/test_acceptance_3b.py`, `-n 4`, no código final: 78 aprovados e 1 pulado, em 739 s. O pulado é o mesmo da tarefa 3, por desenho.

**Pontos para o dono, sem resposta:**

1. **Um arquivo de produção com `.config.` no nome fica fora do relatório do Jest** (`app.config.ts`, por exemplo). A Forja já não o dava como produção (`classify`), então `coverage` não o julgava. Como o Vitest trata um arquivo assim não foi conferido.
2. **A linha do `export function` reprova com o Jest e não reprova com o Vitest.** O relatório do Jest (instrumentação do istanbul, depois do `ts-jest`) conta a exportação como código; o do Vitest (`v8`) só os comandos de dentro. Um arquivo novo sem teste dá, com o Jest, um achado a mais por função exportada. Está dito no guia. Em Python a linha do `def` também reprova (tarefa 2).
3. **O `collectCoverageFrom` do projeto é substituído, não somado,** como o `coverage.include` do Vitest (ponto 1 da tarefa 3). A linha de comando do Jest aceita mais de um padrão, mas somar pede ler o `jest.config`. Não fiz.
4. **`dist`, `build` e `coverage` dentro do projeto entram no relatório** se estão nas pastas de `roots` e o projeto não os tira, como no Vitest (ponto 2 da tarefa 3). A Forja não os julga (`_SKIPPED_DIRECTORIES`); o custo de instrumentá-los não foi medido.
5. **Os pontos 23 e 24 de "Abertos para o dono" valem aqui também.**

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **O mecanismo é o do próprio Jest (`collectCoverageFrom`), pela linha de comando,** com o mesmo padrão do Vitest (`_EVERY_SCRIPT`). O contrato dos adaptadores não mudou.
2. **A Forja não passa `coveragePathIgnorePatterns`:** passar tiraria o do projeto.
3. **"O caso sai da mutação" foi lido como comportamento,** como na tarefa 2: o arquivo não importado chega a `mutation` com as linhas dadas como não executadas, e ela não faz mutante nelas. `unreached` continua em `checks/mutation.py`, para o arquivo que o projeto tira da cobertura, e sai na tarefa 8.

**Não rodou:** a suíte completa com `slow` (é do fecho); os `slow` das outras linguagens; `scripts/mutate.py`, porque a tarefa mudou três linhas de `src` (uma constante e dois argumentos) e a rodada leva cerca de 20 min. Essas linhas ficam sem mutação.

**Não provado com ferramenta de verdade:** Jest mais antigo que o 30.5.2; projeto com `collectCoverageFrom`, `coveragePathIgnorePatterns`, `roots` ou `projects` no `jest.config`; o provedor `v8` no lugar do padrão (`babel`); projeto de JavaScript puro com Jest e arquivo não importado; projeto com `dist` ou `build` dentro; projeto com muitos arquivos que nenhum teste carrega (o Jest instrumenta cada um); arquivo que o Jest não consegue transformar; projeto abaixo da raiz do repositório.

### Tarefa 5: provada e verificada, commit `f761c68`

Em 17/11, sessão nova depois da queda de luz, sobre a árvore da tarefa 4, sem commit entre elas. O plano dava duas saídas para Go, e valeu a segunda: **o perfil do `go test` já traz o arquivo que nenhum teste executa.** Nenhum arquivo de `src` mudou. Mudaram `tests/languages/go/test_mutation.py` (oito testes `slow` novos) e o guia (`docs/guia/gates/mutacao.md`).

Orçamento declarado: 1 h 30, 8 núcleos na suíte rápida e 4 nos `slow`, cerca de 1 milhão de tokens. As execuções longas somaram cerca de 8 min: uma sonda duas vezes (88 s e 55 s), os testes de Go (98 s) e a suíte rápida (253 s). O tempo de relógio e os tokens não foram medidos. Nenhum agente.

**O que o perfil traz, provado com o `go test` 1.27.4 de verdade,** pelo comando do adaptador (`go test -count=1 -json -coverpkg=./... -coverprofile=.forja-cover.out ./...`), em três módulos montados para a prova (`cobertura\tarefa5\prova`):

- **Traz, com os comandos como não executados:** o arquivo novo de um pacote que tem testes e que nenhum teste chama; o pacote sem arquivo de teste, também o de pasta mais funda (`internal/deep`); o `main` de `cmd/app`; o pacote de um módulo sem teste nenhum (o `go test` termina em 0 e escreve o perfil); o pacote que o único pacote com teste não importa.
- **Não traz:** o arquivo que o `go test` não compila nesta máquina, pelo nome (`plat_linux.go`) ou por `//go:build integration`; o arquivo só de declarações (`const`, `var`, `type`), que não tem comando.

**Pelo gate, com o Go de verdade** (`tests/languages/go/test_mutation.py`, 23 aprovados em 98 s, `-n 4`):

- O arquivo novo que nenhum teste executa reprova por `coverage`, nas linhas 4 (o `return`) e 5 (a chave que fecha), num pacote com testes (`other.go`), num pacote sem arquivo de teste (`lone/lone.go`) e num módulo sem teste nenhum. A linha do `func` não reprova.
- `mutation` aprova os mesmos arquivos, sem mutante.
- O arquivo que o build deixa de fora (`tagged.go`, com `//go:build integration`, e `calc_plan9.go`) é aprovado por `coverage`, que não o julga. `mutation` ainda o reprova pelas regras do motor (`tagged.go:6`, `before mutation`), só com a mutação em bloqueio. É o que a tarefa 8 tira.
- O arquivo só de declarações é aprovado pelas duas (visto na sonda, sem teste próprio).

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` (688 arquivos) e `mypy` (687): limpos.
- Suíte rápida, `-n 8`: 10838 aprovados e 41 pulados, em 253 s. É o mesmo resultado da tarefa 4, de antes da queda de luz.

**Não medido, e por quê:** nenhuma linha de `src` mudou, e o comando de cobertura de Go é o mesmo de antes da tarefa. Não há "antes" e "depois" a comparar.

**Pontos para o dono, sem resposta:**

1. **O arquivo que o build não compila fica fora do relatório,** como o módulo de Python em pasta sem `__init__.py` (resposta 1 da tarefa 2: "OK"). O `go test` só mede o que compila, e não achei nele opção que meça o resto. Enquanto a tarefa 8 não chega, quem acusa a linha nova desse arquivo é `mutation`, só em bloqueio. Depois da tarefa 8, ninguém. Tratei como o mesmo limite aceito em Python; a leitura é minha.
2. **O `main` e o pacote sem teste reprovam em todo comando,** em qualquer tentativa que lhes acrescente linha. É o ponto 23 de "Abertos para o dono" em Go: o `func main()` de `cmd/app/main.go` é código que teste nenhum chama por natureza.
3. **O ponto 24 (o comentário que tira a linha da cobertura) não tem equivalente no `go test`,** até onde sei: de memória, não conferido na documentação.

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **A tarefa foi entregue como prova, sem mudança em `src`.** O mecanismo é o `-coverpkg=./...`, que o adaptador já passava.
2. **Os testes novos fixam também o limite:** `coverage` não julga o arquivo fora do build, e `mutation` ainda o acusa. O segundo teste muda na tarefa 8.
3. **"O caso sai da mutação" foi lido como comportamento,** como nas tarefas 2 e 4. As regras do motor continuam dizendo linha sem teste do arquivo fora do relatório, e saem na tarefa 8.

**Não rodou:** a suíte completa com `slow` (é do fecho); os `slow` fora de `tests/languages/go/test_mutation.py`, que a tarefa não tocou; `scripts/mutate.py`, porque nenhuma linha de `src` mudou.

**Não provado com ferramenta de verdade:** Go mais antigo que o 1.27.4 (de memória, não conferido: o pacote sem arquivo de teste só entra no perfil de um módulo sem teste nenhum a partir do Go 1.22); projeto com `go.work` ou com outro módulo numa subpasta, que o `./...` não atravessa; arquivo com `cgo`; a restrição de build ligada pelo `GOFLAGS` do usuário (`-tags`), que a Forja deixa passar no ambiente; projeto abaixo da raiz do repositório.

### Tarefa 6: provada e verificada, commit `cbde45d`

Em 21/11, sessão nova, sobre `8dc454e`, com plano aprovado pelo dono antes de começar. O plano dava três saídas para Java, e valeu a primeira: **o relatório do JaCoCo já traz a classe que nenhum teste carrega,** com Maven e com Gradle. Nenhum arquivo de `src` mudou. Mudaram `tests/languages/java/test_pit_runs.py` (cinco testes `slow` novos, cada um nas duas ferramentas, e o parâmetro `tests` em `judge`) e o guia (`docs/guia/gates/mutacao.md`, seção "O arquivo que o relatório não traz").

Orçamento declarado: 1 h 30, 8 núcleos na suíte rápida e 4 nos `slow`, cerca de 1 milhão de tokens. As execuções longas somaram cerca de 9 min: seis execuções da prova (de 1 s a 12 s cada), os `slow` de Java duas vezes (58 s e 88 s), duas sondas (12 s cada), o `mypy` e a suíte rápida (245 s). O tempo de relógio e os tokens não foram medidos. Dois agentes de leitura, em paralelo, antes do plano (60 mil e 55 mil tokens); nenhum que edita.

**O que o relatório traz, provado com o JaCoCo de verdade,** pelos comandos do adaptador (`mvn -B -ntp clean <jacoco 0.8.13>:prepare-agent test <jacoco>:report`, com o Maven 3.10.1 e o Surefire 3.6.1; `gradle --console plain --continue -I coverage.init.gradle cleanTest test jacocoTestReport`, com o Gradle 9.9.1), JDK 21, JUnit 5.10.2, em três projetos montados para a prova (`cobertura\tarefa6\prova`). Igual nas duas ferramentas, linha a linha:

- **Traz, com as linhas como não executadas:** a classe nova de um pacote que tem testes (`Other.java`) e a de um pacote sem classe de teste (`lone/Lone.java`), cada uma nas linhas 3 (o `class`) e 5 (o `return`). A linha de assinatura do método não vem.
- **Traz sem linha nenhuma:** a interface só de métodos abstratos.
- **Não traz:** o arquivo que o build deixa de fora da compilação (`excludes` do `maven-compiler-plugin`; `sourceSets.main.java.exclude` no Gradle) e o `package-info.java` sem anotação.
- **Não escreve o relatório no projeto sem teste nenhum,** e termina em 0. O Maven diz `Skipping JaCoCo execution due to missing execution data file.`; o Gradle, `Task :jacocoTestReport SKIPPED`.
- **A linha do `class` de `Calc.java` vem como não executada** (`mi=3, ci=0`) com o teste chamando `Calc.add`: é o construtor que o compilador escreve, e nenhum teste cria um `Calc`.

**Pelo gate, com o JaCoCo e o PIT de verdade** (`tests/languages/java/test_pit_runs.py`, com Gradle e com Maven):

- As duas classes novas que nenhum teste carrega reprovam por `coverage`, nas linhas 3 e 5 de cada uma. `mutation` aprova as mesmas classes, sem mutante.
- No projeto sem teste nenhum, `coverage` fica inconclusivo (`tool_failed`, `the report cannot be read`).
- O arquivo que o build deixa de fora é aprovado por `coverage`, que não o julga, e por `mutation`: o PIT só faz mutante nas classes compiladas.

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` (688 arquivos) e `mypy` (687): limpos, no código final.
- `slow` de `tests/languages/java/test_pit_runs.py` e `tests/languages/java/test_mutation.py`, `-n 4`, no código final: 25 aprovados, nenhum pulado, em 88 s.
- Suíte rápida, `-n 8`, no código final: 10838 aprovados e 41 pulados, em 245 s. É o mesmo resultado da tarefa 5.
- Fim da sessão: nenhum processo de Java, Gradle, Maven, Python, Node ou .NET vivo.

**Não medido, e por quê:** nenhuma linha de `src` mudou, e os comandos de cobertura de Java são os de antes da tarefa.

**Pontos para o dono, sem resposta:**

1. **Uma classe nova só de métodos estáticos reprova na linha do `class`, mesmo com todos os métodos testados.** Provado pelo gate numa sonda, com Maven e com Gradle: `Util.java`, com `sub` conferido por um teste, deu `Util.java:3`, `no test runs this new line`. A sonda não ficou como teste. Vale desde a tarefa 1, em toda classe nova sem construtor declarado que nenhum teste instancia. As saídas que o autor de testes tem hoje: um teste que cria o objeto, ou um construtor privado na classe (de memória, não conferido: o JaCoCo tira do relatório o construtor privado vazio). Está dito no guia. Falta decidir se a Forja deixa de cobrar essa linha. É o ponto 25 de "Abertos para o dono".
2. **No projeto sem teste nenhum, `coverage` fica inconclusivo em Java, e em Go reprova.** Com o `on_inconclusive` padrão (`premise`) a tarefa segue e a linha nova não é cobrada. Não achei no plugin do Maven nem na tarefa do Gradle opção que escreva o relatório sem os dados da execução; vi só a mensagem de cada um, não a documentação. Em Python, com o Vitest e com o Jest esse projeto não foi provado.
3. **Do arquivo que o build não compila ninguém cobra a linha nova, já hoje,** nem `mutation` em bloqueio. Em Python e em Go quem ainda acusa o arquivo fora do relatório é `mutation`, até a tarefa 8. Tratei como o mesmo limite aceito em Python (resposta 1 da tarefa 2: "OK"); a leitura é minha.
4. **O ponto 23 vale aqui** (a classe do `main`, que teste nenhum carrega por natureza). **O ponto 24 não foi conferido em Java:** de memória, o JaCoCo tira do relatório o que traz uma anotação de nome `Generated`.

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **A tarefa foi entregue como prova, sem mudança em `src`.** O JaCoCo faz o relatório das classes que o build compilou.
2. **Os testes novos estão em `test_pit_runs.py`,** que já roda com as duas ferramentas, e não em `test_mutation.py`, que é só de Maven.
3. **Os testes fixam também os dois limites:** o projeto sem teste nenhum (inconclusivo) e o arquivo fora da compilação (aprovado pelas duas verificações). Mudam se o dono decidir os pontos 2 e 3.
4. **"O caso sai da mutação" foi lido como comportamento,** como nas tarefas 2, 4 e 5. `unreached` continua em `checks/mutation.py` e sai na tarefa 8.

**Não rodou:** a suíte completa com `slow` (é do fecho); os `slow` fora dos dois arquivos de Java, que a tarefa não tocou; `scripts/mutate.py`, porque nenhuma linha de `src` mudou.

**Não provado com ferramenta de verdade:** o arquivo não carregado num projeto de JUnit 4; projeto de vários módulos, com `build.gradle.kts` ou com o `gradlew` do repositório; projeto que declara o JaCoCo no build com `excludes` próprios; `enum`, `record`, classe aninhada, classe anônima e lambda num arquivo que nenhum teste carrega; o `package-info.java` com anotação; a versão do JaCoCo que o Gradle traz, que a Forja não fixa (não conferi qual veio); projeto abaixo da raiz do repositório.

### Tarefa 7: provada e verificada, commit `a64f20f`

Em 21/11, na mesma sessão que começou no checkout errado (em "Estado"), depois de o dono mandar seguir: "Siga com 1 e continue para a tarefa 7". Sobre `20d239d`, no worktree. Valeu a mesma saída de Java: **o relatório do coverlet já traz a classe que nenhum teste carrega.** Nenhum arquivo de `src` mudou. Mudaram `tests/languages/csharp/test_mutation.py` (sete testes `slow` novos, o parâmetro `tests` em `judge` e duas funções que montam a solução e a classe) e o guia (`docs/guia/gates/mutacao.md`, seção "O arquivo que o relatório não traz").

Orçamento declarado para a tarefa 7: 1 h 30, 8 núcleos na suíte rápida e 4 nos `slow`, cerca de 1 milhão de tokens. As execuções longas somaram cerca de 8 min: três execuções da prova e duas sondas (de 10 s a 30 s cada), os `slow` de C# (48 s), o `mypy` e a suíte rápida (266 s). O tempo de relógio e os tokens não foram medidos. Um agente de busca (a página do coverlet, 17 mil tokens); nenhum que edita. **O que a sessão gastou antes, refazendo a tarefa 1 no checkout errado, não está nesse orçamento:** o declarado lá era 5 h e 2,5 milhões de tokens, com cinco rodadas parciais da suíte rápida e uma inteira.

**O que o relatório traz, provado com o coverlet de verdade** (`coverlet.collector` 6.0.2, .NET SDK da máquina, xUnit 2.9.2, `net9.0`), pelo plano do adaptador (`dotnet test Calc.sln --nologo --logger console;verbosity=normal --collect:XPlat Code Coverage --results-directory .forja-coverage`), em três soluções montadas para a prova (`cobertura\tarefa7\prova`):

- **Traz, com as linhas como não executadas:** a classe nova do projeto que os testes usam (`Other.cs`, linhas 6, 7 e 8: a chave que abre o corpo, o `return` e a chave que fecha); a classe com campo e método de instância (`Names.cs`: a linha do inicializador do campo e as três do método); a propriedade automática e o membro de expressão (`Point.cs`, linhas 5 e 7); e a classe de um projeto que o projeto de testes referencia e nenhum teste usa (`Idle/Unused.cs`). A linha de assinatura do método não vem.
- **Não traz:** a interface (`IShape.cs`) e a classe só de constantes (`Limits.cs`), que não têm comando; o arquivo que o projeto tira da compilação (`<Compile Remove="Excluded.cs" />`); e o projeto da solução que o projeto de testes não referencia (`Lone`), que o `dotnet test` nem constrói: a saída só mostra `Calc`, `Idle` e `Calc.Tests`.
- **Não escreve relatório na solução sem projeto de teste,** e termina em 0.

**A sonda do `IncludeDirectory`.** A página do coverlet (`Documentation/VSTestIntegration.md`) descreve a opção assim: "Explicitly set which directories to include in code coverage analysis." Rodei duas vezes na solução com testes, com a opção na linha de comando (`-- DataCollectionRunSettings.DataCollectors.DataCollector.Configuration.IncludeDirectory=<pasta>`). Sem construir a solução antes, o `Lone.dll` não existe e nada muda. Depois de um `dotnet build Calc.sln`, com a pasta de saída do `Lone`, o relatório trouxe `Lone/Alone.cs` com as linhas como não executadas. A página não diz que assemblies o coverlet mede por padrão; o que vi é o que está acima. É o ponto 27 de "Abertos para o dono".

**Pelo gate, com o coverlet e o Stryker.NET de verdade** (`tests/languages/csharp/test_mutation.py`, 13 aprovados, nenhum pulado, em 48 s, `-n 4`):

- A classe nova que nenhum teste carrega e a do projeto referenciado que nenhum teste usa reprovam por `coverage`, nas linhas 6, 7 e 8 de cada uma; a interface, no mesmo teste, não dá achado. `mutation` aprova os mesmos arquivos, sem mutante.
- O projeto que os testes não referenciam é aprovado por `coverage`, que não o julga, e por `mutation`.
- O arquivo que o projeto tira da compilação é aprovado pelas duas.
- Na solução sem projeto de teste, `coverage` fica inconclusivo (`tool_failed`, `the report cannot be read`).

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` (688 arquivos) e `mypy` (687): limpos, no código final.
- Suíte rápida, `-n 8`, no código final: 10838 aprovados e 41 pulados, em 266 s. É o mesmo resultado da tarefa 6.
- Fim da sessão: `dotnet build-server shutdown` rodado, nenhum processo de .NET, Java, Node ou Python vivo.

**Não medido, e por quê:** nenhuma linha de `src` mudou, e o comando de cobertura de C# é o de antes da tarefa.

**Pontos para o dono, sem resposta:**

1. **O projeto que o projeto de testes não referencia fica fora do relatório, e o coverlet tem como trazê-lo.** Em Go o pacote que nenhum teste importa entra (`-coverpkg=./...`); em C# o equivalente existe (`IncludeDirectory`) e não está ligado. É o ponto 27.
2. **Um método novo sem teste dá três achados em C#** (as duas chaves e o comando), dois em Go e um com o Vitest. É o relatório de cada ferramenta; a Forja não junta as linhas.
3. **Na solução sem projeto de teste, `coverage` fica inconclusivo,** como em Java. Entra no ponto 26.
4. **O ponto 23 vale aqui** (o `Program.cs`, que teste nenhum carrega por natureza). **O ponto 24 em C#:** o adaptador declara `ExcludeFromCodeCoverage` em `suppressions` (`languages/csharp/adapter.py`, linha 140), com o comentário "what switches off the analysers in a region or a member, and the coverage of a member". Não conferi se é dali que o gate de escopo tira o que recusa em linha nova, nem rodei o caso.

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **A tarefa foi entregue como prova, sem mudança em `src`.** O coverlet faz o relatório dos assemblies dos projetos que o projeto de testes referencia.
2. **O `IncludeDirectory` não foi ligado.** Pede construir a solução inteira antes da cobertura e o adaptador saber a pasta de saída de cada projeto, e esbarra no ponto 18, que está sem decisão.
3. **Os testes fixam também os três limites:** o projeto não referenciado e o arquivo fora da compilação (aprovados pelas duas verificações) e a solução sem projeto de teste (inconclusivo). Mudam se o dono decidir os pontos 26 e 27.
4. **"O caso sai da mutação" foi lido como comportamento,** como nas tarefas 2, 4, 5 e 6. `unreached` continua em `checks/mutation.py` e sai na tarefa 8.
5. **Os testes julgam pela solução da raiz,** como os que já existiam no arquivo. Pelo caminho do medidor, o arquivo de `src/Calc` fica com o `.csproj` da biblioteca (ponto 18), e esse caminho não foi rodado.

**Não rodou:** a suíte completa com `slow` (é do fecho); os `slow` fora de `tests/languages/csharp/test_mutation.py`, que a tarefa não tocou; `scripts/mutate.py`, porque nenhuma linha de `src` mudou.

**Não provado com ferramenta de verdade:** NUnit, MSTest e TUnit (só xUnit v2); `coverlet.msbuild` no lugar do coletor; projeto sem `coverlet.collector`, que o adaptador diz ficar sem relatório; solução com mais de um projeto de teste; projeto com `.runsettings` próprio ou com `Exclude`, `ExcludeByFile` ou `ExcludeByAttribute`; `record`, `struct`, classe parcial, classe aninhada, lambda e método `async` num arquivo que nenhum teste carrega; mais de um `TargetFramework`; solução `.slnx`; o `IncludeDirectory` com a pasta de saída que a Forja usa (`%LOCALAPPDATA%\forja\dotnet\<id>\bin`); projeto abaixo da raiz do repositório.

### Tarefa 8, o fecho: escrita e verificada, commit `f7658c3`

Em 21/11, na mesma sessão da tarefa 7, depois do commit dela ("commite e siga para a proxima tarefa"), sobre `e65df65`, no worktree. `checks/mutation.py` deixou de ter achado de linha sem teste. Mudaram dois arquivos de `src` (`checks/mutation.py` e `mutation/tool.py`), seis de teste e o guia (`docs/guia/gates/mutacao.md`): 142 linhas a mais e 400 a menos, contado o diário.

Orçamento declarado: 3 h, 8 núcleos na suíte rápida e 4 nos `slow`, cerca de 1,5 milhão de tokens. As execuções longas somaram cerca de 1 h 10: a suíte rápida (285 s) e uma parte dela (140 s), a suíte completa (2346 s), quatro rodadas de medição, a mutação da própria Forja (cerca de 11 min) e o `mypy` duas vezes. O tempo de relógio e os tokens não foram medidos. Nenhum agente. **A sessão já passava de 500 mil tokens de contexto quando a tarefa começou** (medido pelo `/context` do dono): o dono mandou seguir sem `/clear`.

**O que saiu, conferido no código:**

- **De `checks/mutation.py`:** `build_mutants` (as regras do motor de Go dizendo linha sem teste), `untested_lines`, `Untested`, `_stop_at_untested`, `_untested`, `_unprotected` e o texto `before mutation`. `_alive_by_the_tool` e `_alive_of_the_chosen` deixaram de receber a cobertura. `_mutant` só faz mutante de lugar que um teste executa.
- **De `mutation/tool.py`:** `makeable` e `unreached`.
- **Do guia:** a seção "Linha sem teste em arquivo que a cobertura não viu", com a tabela de quem dizia a linha sem teste. No lugar ficou uma seção curta, "Linha sem teste".

**Verificado, para o commit não pedir nova rodada:**

- `ruff check .`, `ruff format --check src tests scripts/mutate.py` (688 arquivos) e `mypy` (687): limpos, no código final.
- **Suíte completa com `slow`, `-n 4`,** com as ferramentas da Forja e o JDK no `PATH`, no código final: **11206 aprovados e 42 pulados, em 2346 s.** Não conferi quais são os 42. Nenhum arquivo de `src` nem de `tests` mudou depois dela.
- Suíte rápida, `-n 8`, antes do último ajuste de teste: 10822 aprovados, 41 pulados e 1 falha, num auxiliar de `tests/checks/test_mutation_method.py` que perguntava por `p.go` num projeto de Python. Corrigido o auxiliar; a rápida inteira não rodou de novo sozinha, rodou dentro da completa.
- Mutação da própria Forja pelo método, `scripts/mutate.py --max-workers 4`, com limite de tempo forçado, semente `b19e92f1`: 31 linhas mudadas em dois arquivos, 3 mutantes, todos mortos, código de saída 0. Log em `cobertura\tarefa8\mutate.log`.
- Fim da sessão: nenhum processo de Python, .NET, Java ou Node vivo.

**Medido antes e depois,** quatro rodadas, uma execução de cada vez, sem processo de ferramenta vivo antes. "Antes" é a árvore de `e65df65` (`cobertura\tarefa8\antes`). Nas rodadas pares o "depois" rodou primeiro. O gate 7 inteiro (`coverage` e depois `mutation`), em segundos:

| Projeto | Antes (rodadas 1 a 4) | Depois (rodadas 1 a 4) | Veredito |
| --- | --- | --- | --- |
| Python, pequeno, caso aprovado | 4,35 / 4,49 / 4,38 / 4,25 | 4,42 / 4,30 / 4,58 / 4,25 | igual: aprovado |
| Python, pequeno, caso rejeitado | 4,27 / 4,13 / 4,36 / 4,13 | 4,39 / 4,20 / 4,13 / 4,16 | igual: rejeitado em `mod.py:6`, `- -> *` |
| Python, gerado | 6,69 / 7,00 / 6,71 / 6,94 | 6,66 / 6,83 / 6,60 / 6,87 | igual: aprovado |
| Go, pequeno, caso aprovado | 2,59 / 2,53 / 2,64 / 2,64 | 2,53 / 2,54 / 2,56 / 2,55 | igual: aprovado |
| Go, pequeno, caso rejeitado | 3,76 / 3,77 / 3,72 / 3,94 | 3,76 / 3,70 / 3,80 / 3,76 | igual: rejeitado em `calc.go:8` |
| Go, gerado | 4,98 / 4,97 / 4,99 / 5,05 | 7,42 / 5,11 / 5,17 / 4,99 | igual: rejeitado em `calc.go:54` e `calc.go:81` |

**Sem perda.** O 7,42 do Go gerado na rodada 1 não se repetiu nas outras três; a causa não foi achada, e por ele rodei as rodadas 3 e 4. Java, C#, JavaScript e TypeScript não foram medidos: o caminho deles só muda no arquivo fora do relatório de cobertura, que deixou de ir à ferramenta.

**O que mudou de comportamento, para o dono:**

1. **Do arquivo que o relatório de cobertura não traz ninguém mais cobra a linha nova,** em nenhuma linguagem e em nenhum modo. Antes, com a mutação promovida a bloqueio, quem fazia os mutantes acusava a linha. É o ponto 28.
2. **Esse arquivo deixou de ganhar mutante,** também quando tem teste: é o caso do script que o projeto tira da cobertura (`omit`, `coverage.exclude`, `coveragePathIgnorePatterns`) e que os testes executam. Antes a ferramenta rodava nele, e o mutante que um teste matava passava.
3. **No planejador, a função de um arquivo que o relatório não traz deixou de ser "fraca".** `coverage` não tem linha dele para acusar e `mutation.protects` responde que protege, sem mutante. Antes `weak_nets` a dava como fraca, e o planejador pedia testes antes da refatoração. É o ponto 29.

**Decisões tomadas dentro da tarefa, para o dono vetar:**

1. **O arquivo que o relatório não traz não ganha mutante.** Li assim a decisão 9 ("Só pode ser mutado o que possui teste") e o artigo (só a linha coberta do diff ganha mutante): sem relatório, nada diz que um teste executa a linha. A outra saída era continuar mandando o arquivo à ferramenta e contar o mutante vivo dele como mutante vivo; em Go isso não existe, porque o motor só faz mutante em lugar coberto, e as seis linguagens ficariam diferentes.
2. **As linhas que o relatório não lista num arquivo que ele traz continuam indo à mutação** (a linha de continuação de um comando, a de assinatura), como desde a tarefa 1 (`with_a_test`).
3. **`Mutant.covered` ficou no modelo do executor,** sempre verdadeiro no que o gate faz. É do executor, que o `scripts/mutate.py` também usa; não mexi.
4. **Os testes de `build_mutants` passaram a `chosen_mutants`** (as linhas que contam para um lugar, o arquivo que as regras não leem, o nome do mutante), e os de `makeable` e `unreached` saíram com as funções.
5. **O teste de Go do arquivo fora do build virou:** `mutation` aprova os dois arquivos (`tagged.go` e `calc_plan9.go`), como `coverage`.

**Não rodou:** `forja` pelo executável; execução com agente real; Linux e macOS. A medição de Java, C#, JavaScript e TypeScript.

**Não provado com ferramenta de verdade, depois do fecho:** o módulo de Python em pasta sem `__init__.py` e o script que o projeto tira da cobertura com o Vitest e com o Jest (aprovados pelas duas verificações, pelo código; não há teste com a ferramenta de verdade para eles). Em Go, em Java e em C# o arquivo fora do relatório tem teste com a ferramenta de verdade, e passou na suíte completa.

**Achados fora da tarefa, não tratados:**

- O comentário de abertura de `mutation/tool.py` ainda diz que a ferramenta roda "every mutant of the classes they are in" para o PIT; não conferi se continua certo.
- `docs/guia/gates/mutacao.md` tem mais de 800 linhas e junta os gates 7 e 8; `coverage` não tem página própria.

## Fila da dependência nova (plano de 21/11/2026; nada implementado)

É o item 1 da fila do suporte por linguagem: instalar dependência nova só existe para PyPI.

**Propósito.** A tentativa que acrescenta uma dependência ao manifesto passa pelo mesmo caminho nas seis linguagens: o agente pode editar só as dependências do manifesto; o nome novo é conferido no registro antes de qualquer download; a Forja instala com a ferramenta da linguagem, antes dos outros gates; a trava que o projeto já tem é atualizada pela ferramenta e entra no commit (decisão 12); o que impedir isso reprova a tentativa com o motivo.

**O que existe hoje.** Lido por mim:

- `checks/dependency_install.py` só olha manifesto de PyPI (`ECOSYSTEM`, `python_manifests`), e o único instalador é `run_python.install` (`cli/session.py:484`), que roda `pip install` no ambiente virtual da execução (`languages/python/environment.py`).
- Só o adaptador de Python tem `only_dependencies_changed` e `declared_requirements` (`languages/python/manifest.py`). Sem `only_dependencies_changed` o gate de escopo recusa toda edição de manifesto (`checks/new_dependency.py:74`, `checks/scope.py:131`): fora de Python o agente não pode declarar dependência.
- A instalação roda antes do gate de escopo (`orchestrator/measurer.py:780`). Em Python isso não instala o que não deve porque o `pip` só recebe os requisitos simples do registro.
- O agente não commita: a Forja lê a mudança na árvore de trabalho e, aprovada a tentativa, commita tudo com `stage_all` (`orchestrator/workspace_git.py:427`). O que o instalador escrever na worktree entra nesse commit.

Apontado pelo agente de leitura, não conferido por mim:

- Os cinco ecossistemas já têm consulta ao registro (`checks/registries.py:135`) e leitura do manifesto: `go.mod`; `pom.xml` e `build.gradle(.kts)` em notação de texto (catálogo de versões não é lido); `.csproj`, `.props` e `packages.config`; `package.json`.
- Nenhum comando de gate usa opção de trabalhar sem rede. Maven, Gradle e `dotnet` baixam sozinhos no build e nos testes, com o ambiente reduzido dos gates, que não leva proxy nem certificados.
- JavaScript e TypeScript: o `node_modules` da worktree é um link para o do repositório (`core/dependencies.py:42`, `orchestrator/workspace_git.py:527`); nada instala o pacote novo.

**O contrato, que a tarefa 1 fixa e as outras seguem.**

1. Nada é instalado para um manifesto cuja edição não é só de dependência; o gate de escopo reprova depois. É preciso porque `go`, `mvn`, Gradle, `dotnet` e `npm` leem o manifesto inteiro.
2. O nome novo é conferido no registro antes (`unproven_dependencies`, que já serve aos cinco).
3. O instalador é do adaptador de cada linguagem, capacidade fora do `Protocol`, como `declared_dependencies`. A Forja o roda com o ambiente de instalação (proxy, certificados e as variáveis do ecossistema) e com limite de tempo.
4. A trava é escrita pela ferramenta, na worktree, e entra no commit da etapa. O agente continua sem poder editá-la. A trava que a Forja escreveu não pode ser tomada por edição do agente quando a mesma worktree é julgada de novo (retomada).
5. Instalador que falha reprova a tentativa, com as últimas linhas da saída dele.
6. O ambiente do repositório não é tocado. Os caches do usuário (módulos de Go, `~/.m2`, `~/.gradle`, pacotes do NuGet, cache do npm) são os que o build já usa hoje.

**As tarefas,** uma por vez, cada uma numa sessão:

| # | Tarefa | Critério de pronto |
|---|---|---|
| 1 | **Contrato.** `dependency_install` deixa de ser só de PyPI; instalador por ecossistema; os itens 1 e 4 do contrato. | Python com os mesmos vereditos; suíte rápida e os testes de Python. |
| 2 | **Go.** `go.mod`: só linhas `require`. Comando que baixa e escreve o `go.sum`. | Teste `slow` com módulo de verdade: instala, o `go.sum` muda, o build passa; nome inventado e edição fora de `require` não instalam. |
| 3 | **Java com Maven.** `pom.xml`: só `<dependency>` em `<dependencies>`. `dependency:resolve`. | O mesmo, mais o reator com módulo irmão. |
| 4 | **Java com Gradle.** `build.gradle(.kts)`: só linha de dependência em notação de texto. `gradle.lockfile` quando o projeto tem. | O mesmo, com e sem trava. |
| 5 | **C#.** `PackageReference` e `PackageVersion`. `dotnet restore`; `packages.lock.json` quando o projeto tem. | O mesmo, com e sem trava. |
| 6 | **JavaScript e TypeScript,** pelo `npm`. `package.json`: só as seções de dependência, com pacote do registro. `node_modules` próprio da worktree; `package-lock.json`. | O mesmo, num projeto de JavaScript e num de TypeScript; o `node_modules` do repositório igual antes e depois. |
| 7 | **Fecho.** Guia (`gates/seguranca-e-dependencias.md`, `ambiente.md`, `gates/README.md`), suíte completa com `slow`, mutação da Forja no diff. | A leva pronta. |

**Verificação e medição de cada tarefa.** `ruff`, `mypy`, suíte rápida e os testes `slow` da linguagem. Medido antes e depois, na mesma sessão e com a ordem invertida: o tempo do julgamento de uma tentativa sem dependência nova, que não pode piorar; e o tempo do passo com uma dependência nova, que é custo novo e fica registrado. Perda para a fila.

**Decisões minhas, para o dono vetar.**

- **JavaScript e TypeScript: a worktree ganha um `node_modules` próprio (cópia) na primeira dependência nova.** Instalar pelo link mudaria o `node_modules` do repositório, e em Python o ambiente do repositório não é tocado. O custo da cópia é medido na tarefa 6.
- **Só `npm`.** A Forja só roda `npm` hoje. Projeto com `yarn.lock`, `pnpm-lock.yaml` ou `bun.lock` continua com a edição do manifesto recusada.
- **Os scripts de instalação dos pacotes rodam,** como no `pip`: é o limite já escrito no guia ("Instalar executa código do pacote"). O `npm install` roda também os scripts do próprio projeto (não confirmado na documentação). A outra saída é `--ignore-scripts`, que quebra pacote com passo nativo.
- **Maven, Gradle e C# ganham um passo de download** antes dos gates, embora o build baixe sozinho: é o passo que leva proxy e certificados, e o motivo da reprovação passa a ser o da instalação.
- **Gradle: o catálogo de versões (`libs.versions.toml`) continua fora.** A Forja não o lê hoje; dependência declarada por ele segue recusada.

**O que a documentação diz e não diz.** Lido por agentes de leitura em 21/11, não conferido por mim nas páginas. O que ela não diz é provado por sonda dentro da tarefa.

- **Go** (`go.dev/ref/mod`): sem `-mod`, vale `-mod=readonly`, e o `go` acusa erro em vez de mudar o `go.mod`. `go mod tidy` acrescenta as entradas que faltam no `go.sum` e tira o `require` do módulo que nenhum pacote importa: não serve antes de o código importar o módulo. A referência não diz se `go mod download` e `go get` escrevem o `go.sum`. `-modfile` troca o `go.mod` e o `go.sum` por outros.
- **Maven** (plugin de dependência 3.11.0): `dependency:resolve` resolve as dependências do projeto; `dependency:go-offline`, também as dos plugins. As páginas não dizem se artefato que falta falha o build, nem o que acontece com módulo irmão não instalado. Não mencionam trava. Proxy: `settings.xml`; variáveis lidas: `MAVEN_OPTS`, `MAVEN_ARGS`.
- **Gradle** (9.9.2): não há tarefa nomeada que resolva tudo sem compilar; `dependencies` mostra as configurações de um projeto, e a página não diz se a dependência que não resolve falha a execução. `gradle.lockfile` fica na raiz de cada projeto; `--write-locks` cria ou regrava o estado; a trava não é escrita se o build falha. A página da verificação de dependências veio vazia.
- **.NET:** `dotnet build` e `dotnet test` restauram sozinhos. O projeto entra na trava por `RestorePackagesWithLockFile` ou por ter um `packages.lock.json`; o `restore` a atualiza quando as dependências mudam, e `--locked-mode` falha nesse caso. Variáveis: `NUGET_PACKAGES`, `NUGET_HTTP_CACHE_PATH`, `http_proxy`, `no_proxy`. Os arquivos `build/<id>.props` e `.targets` do pacote são avaliados no build.
- **npm:** as seis páginas vieram vazias ao leitor. A documentação vem junto com o `npm` instalado; é lida na tarefa 6.

**Orçamento.** A fase de plano gastou uma sessão de leitura: um agente de leitura no código e cinco na documentação (cerca de 360 mil tokens de subagente, pelo que os agentes relataram). Cada tarefa declara o seu ao começar; a estimativa é de uma a duas horas e a suíte com quatro núcleos.

## Abertos para o dono

### Pontos sem resposta

Da fila da mutação:

1. **As decisões tomadas dentro das tarefas 1 a 9, "para o dono vetar".** O diário não registra veto a nenhuma. Estão no código e no guia (`docs/guia/gates/mutacao.md`); o texto de cada uma está em `939174f`.
2. **C#: com um `dotnet` do usuário sem o runtime do .NET 10, o Stryker.NET não inicia,** e o gate de mutação fica inconclusivo. A Forja não instala o SDK dela quando já há um `dotnet` no `PATH`. Não há runtime à parte no manifesto nem conferência no `doctor`. Está dito no guia de instalação. O caso não foi provado.
3. **O `dotnet-coverage` saiu do manifesto de ferramentas.** Quem já o instalou fica com a pasta em `tools`, sem uso.
4. **O limite de tempo por mutante não é o mesmo nas ferramentas:** `timeout-ratio` 10 no Stryker.NET e `timeoutFactor` 10 no StrykerJS (o padrão dele é 1,5); no PIT, o padrão da ferramenta.
5. **Python: o contrato dos adaptadores ganhou um passo para o cosmic-ray,** com o contrato congelado: `mutants` e `timeout` no pedido, o nome (`id`) e o estado "ainda não rodou" no mutante lido, e `lists_mutants` no adaptador.
6. **As 27 dependências do cosmic-ray não têm checksum da Forja,** e uma delas (`yattag`) é construída do código-fonte na instalação. As outras três ferramentas de mutação têm tudo travado. É o "Item 2, resto" de "A fazer".
7. **Não há remoção de comando em Python.** O cosmic-ray só tem o laço `for` de zero voltas, contado como SBR. No Google, 72% dos mutantes são dessa família.
8. **Uma função passa a ser "fraca" com um mutante vivo, e o sorteio muda a cada execução.** O planejador pede testes antes da refatoração quando `protects` diz que a rede é fraca; conforme a semente, a etapa do autor de testes entra ou não.
9. **A cobertura de Python deixou de anotar os testes de cada linha.** O dono não comentou.

Do formato e do lint próprios em Java e em TypeScript e JavaScript (16/11):

10. **O primeiro commit `style:` de uma execução reescreve o projeto inteiro** (`measurer.py`, `format_worktree`): num projeto Java sem Spotless, todos os `.java` no estilo do Google; num projeto sem Prettier, todos os scripts, com as correções automáticas das regras recomendadas do ESLint. É o que já acontece em Python com o ruff. O Prettier da Forja recebe só os scripts: o README e o `package.json` ficam como estão.
11. **As regras padrão são escolha minha:** `quickstart.xml` no PMD; `recommended` do `@eslint/js` e do `typescript-eslint` no ESLint, com os globais de Node, navegador, Jest e Vitest; o estilo padrão do `google-java-format` e do Prettier. Por que não o Spotless: sem declaração no build ele não roda. Por que só o PMD: o Checkstyle pede um conjunto de regras que o projeto não escolheu, e o SpotBugs lê o projeto compilado.
12. **A falta da ferramenta da Forja deixa o gate inconclusivo,** e com a política padrão a tarefa para, como em Go sem o `golangci-lint`. Vale para o formato também.
13. **`prettier` e `eslint` globais não contam,** só os que a Forja instala.
14. **O PMD pesa 134 MB** no download e 142 MB instalado.
15. **A fachada do agente diz "não se aplica"** quando falta a ferramenta da Forja, e o gate diz inconclusivo.

Do suporte por linguagem e do agente:

16. **A CLI do agente não recebe o ambiente das ferramentas** (`JAVA_HOME`, `GOPATH`, `GOROOT`, `DOTNET_ROOT`, `NUGET_PACKAGES`, `MAVEN_HOME` e as demais que os adaptadores pedem para os gates). Sugestão, não implementada: a Forja acrescentar ao ambiente da CLI, para todas as CLIs, as variáveis que os adaptadores das linguagens do repositório declaram. `FORJA_AGENT_PYTHON` só passa pelo Claude Code, e a mesma sugestão resolve os dois.
17. **Projeto dentro de projeto da mesma linguagem roda mais de uma vez,** nos gates e na fachada: a `.sln` e cada `.csproj`, os módulos do Maven e a raiz de um monorepo de JavaScript.
18. **C#: achar o projeto de teste.** Proposta levada em 17/11, sem decisão. Hoje `find_projects` cria um projeto por pasta com `.sln` ou `.csproj`, e `owner_of` entrega o arquivo ao mais fundo: `src/Calc/Calc.cs` fica com o `.csproj` da biblioteca, onde não há teste. A proposta: (1) a solução manda, e os `.csproj` que ela lista deixam de ser projetos próprios; (2) sem solução, projeto de teste é o que declara o pacote de um dos quatro frameworks, `Microsoft.NET.Test.Sdk`, `Sdk="MSTest.Sdk"` ou `<IsTestProject>true</IsTestProject>`, e o dono de um arquivo de produção é o projeto de teste que referencia a biblioteca dele por `ProjectReference`; (3) de reserva, `dotnet msbuild X.csproj -getProperty:IsTestProject`, que só responde certo depois do `restore`. É o lado de C# do ponto 17.
19. O `build` de JavaScript pelo `node --check`, com o limite do JSX em arquivo `.js`.
20. Projeto de JavaScript com outro executor de testes (mocha, `node:test`) continua recusado.
21. `forja criar` não tem modelo de JavaScript.
22. **O padrão de um worker por núcleo,** dado o custo de memória medido na leva de desempenho.

Da fila da cobertura, tarefa 2 (17/11):

23. **O arquivo de produção que teste nenhum importa por natureza** (`setup.py`, `noxfile.py`, `__main__.py`, script de migração, módulo que abre conexão ao ser importado): com `coverage` em bloqueio, a tentativa que acrescenta linha nele é reprovada toda vez. As saídas de hoje são o `omit` na configuração do `coverage.py` do projeto e `[checks.coverage]` em observação. Falta decidir o que a Forja faz com ele.
24. **`# pragma: no cover` numa linha nova tira a linha do relatório,** e `coverage` não a cobra. Não achei em `src` nada que procure esse comentário: o agente pode escapar da verificação com ele. Vale desde a tarefa 1. Não provado rodando, e não conferi as exclusões que as ferramentas de cobertura das outras linguagens aceitam. Falta decidir se reprova.

Da fila da cobertura, tarefa 6 (21/11):

25. **Java: a linha do `class` de uma classe nova sem construtor declarado reprova enquanto nenhum teste cria um objeto dela,** mesmo com todos os métodos testados (a classe só de métodos estáticos). O JaCoCo põe nessa linha o construtor que o compilador escreve. Provado pelo gate numa sonda, com Maven e com Gradle; vale desde a tarefa 1. Falta decidir se a Forja deixa de cobrar essa linha.
26. **Projeto sem teste nenhum: em Java e em C# `coverage` fica inconclusivo e a tarefa segue; em Go reprova.** Em Python, com o Vitest e com o Jest o caso não foi provado. Falta decidir se a cobertura que não pôde ser medida por não haver teste nenhum reprova.

Da fila da cobertura, tarefa 7 (21/11):

27. **C#: o projeto da solução que o projeto de testes não referencia fica fora do relatório do coverlet,** e a linha nova dele ninguém cobra. O `dotnet test` da solução não o constrói. O coverlet tem a opção `IncludeDirectory`; numa sonda, com a solução construída antes e a pasta de saída do projeto nessa opção, o relatório trouxe o arquivo com as linhas como não executadas. Ligar pede três coisas: construir a solução inteira antes da cobertura; o adaptador saber a pasta de saída de cada projeto (com a Forja ela fica em `%LOCALAPPDATA%\forja\dotnet\<id>\bin\<projeto>\<configuração>`, visto na saída do build, e muda com a configuração e com o número de `TargetFramework`); e o ponto 18, porque hoje o arquivo desse projeto fica com o `.csproj` dele, onde o `dotnet test` não tem teste (não rodei esse caminho). Recomendo decidir junto com o ponto 18. Falta decidir se a Forja liga.

Da fila da cobertura, tarefa 8 (21/11):

28. **Do arquivo que o relatório de cobertura não traz ninguém cobra a linha nova,** em nenhuma linguagem: `coverage` não o julga e, desde o fecho, `mutation` não faz mutante nele. São o módulo de Python em pasta sem `__init__.py` que nenhum teste carrega (limite que o dono aceitou na tarefa 2: "OK"), o arquivo que o build não compila (Go, Java, C#), o projeto de C# que o de testes não referencia (ponto 27) e o arquivo que o próprio projeto tira da cobertura (`omit`, `coverage.exclude`, `coveragePathIgnorePatterns`, `ExcludeByFile`). No último caso basta a configuração do projeto para um arquivo sair das duas verificações; não conferi se o gate de escopo deixa uma tentativa mexer nessa configuração. Falta decidir se a Forja acusa a linha nova de um arquivo de produção que o relatório não traz, e como.
29. **O planejador não dá mais como fraca a função de um arquivo que o relatório não traz.** Antes do fecho `weak_nets` a dava como fraca, pela mutação. Falta decidir se a função de que nada foi medido entra como fraca.

### Para discutir depois de fechadas as demandas deste diário

Pedido do dono em 17/11/2026. Saíram da leitura de dois artigos da Anthropic: "Claude Managed Agents" e "Building verification loops in Claude Code with skills". Os artigos e o mapa de como a Forja instrui e confere os agentes foram lidos por agentes de leitura; nada foi conferido por mim no código, e nenhuma mudança foi feita.

1. **Fechar o laço que a Forja já tem.** Dois defeitos sem correção: em `observation` o achado de um gate não chega a ninguém (`PipelineOutcome.reports` não tem quem o leia em `src`, e a mutação nasce em observação); e a etapa extra do autor de testes recebe a instrução de que todo teste declarado tem de falhar (`agent_runner.py`, `_instructions`), quando ali ele tem de passar.
2. **O agente rodar, antes de entregar, o que o gate vai rodar.** A fachada (`forja agente testar|lint|medir`) não tem a cobertura das linhas novas nem a mutação. Hoje o agente só sabe da linha sem teste ou do mutante vivo quando perde uma das três tentativas.
3. **Um avaliador independente com rubrica, em observação.** Outro agente, sem o contexto de quem escreveu, lê o diff, os critérios e as alegações: alegação que a evidência citada não sustenta, teste que não confere o critério que diz conferir, mudança além do pedido dentro dos arquivos permitidos. Seria o primeiro gate com modelo: custa tokens e não é determinístico.

## A fazer

**Fila do suporte por linguagem,** depois da fila da cobertura:

1. Instalar dependência nova só existe para PyPI (`checks/dependency_install.py`). O plano está em "Fila da dependência nova"; a próxima é a tarefa 1 dela, o contrato.
2. `red_green` só reconhece o erro do próprio teste em Python.

**Decidido pelo dono, com mudança em `src`:**

- **Item 5 (14/11):** ligar `authorize()`; ligar o `SentPackageStore` (gravar o pacote enviado ao agente); artefato inválido refaz a etapa sozinho.
- **Item 12 (14/11):** exigir a mutação da função para aprovar a etapa de caracterização. Hoje a etapa é aprovada quando os testes passam. A decisão foi tomada quando havia nota; sem nota, o que ela pode pedir é que nenhum mutante escolhido da função viva (`MutationCheck.protects`). Essa leitura é minha.
- **Item 6, resto (14/11):** lista de permissão de opções por subcomando na fachada de git e `protocol.ext.allow=never`.
- **Item 2, resto (14/11):** o `pip` resolve as dependências do wheel do Semgrep e do `cosmic-ray` sem `--require-hashes`; pede um arquivo de travas com hashes por plataforma, gerado com rede.
- **Item 34 (14/11):** rodar a própria Forja sobre as 21 funções com CCN acima de 15 (`prepare`, CCN 48, primeiro), o que entrega também o E2E com agente real. A versão fica `0.0.0` até essa primeira execução com agente real.
- **Item 30 (CI):** adiado. Até haver GitHub, a suíte completa com `slow` na ponta fecha cada leva.
- **C#: os quatro frameworks de teste entram no requisito básico** (xUnit, NUnit, MSTest e TUnit). Decisão de 17/11; a resposta foi "sim" a uma pergunta de duas opções, e a leitura de que vale a primeira (os quatro) é minha. Nada foi implementado. O que o código mostra:
  - Servem a qualquer framework que rode sobre o VSTest, em tese: `dotnet test`, a cobertura por `--collect:XPlat Code Coverage` e a leitura do resultado pelo `--logger console` (`languages/csharp/adapter.py`).
  - São só do xUnit: a parada no primeiro teste que falha (`injection/forja.targets` grava `xunit.runner.json`), o modelo de projeto novo (`languages/csharp/template.py`) e a instrução de teste de propriedades (`FsCheck.Xunit`).
  - Provado em execução de verdade: só xUnit v2.
  - Não conferido na documentação de cada um: o TUnit roda só sobre a Microsoft.Testing.Platform e não usa o pacote `Microsoft.NET.Test.Sdk`; o xUnit v3 e o MSTest podem rodar sobre ela. Se for assim, as três peças do VSTest não servem ao TUnit, e falta provar se o Stryker.NET 5.1.0 roda um projeto desses.

## Não provado e não rodado

**Em nenhuma entrada rodou:** execução com agente real, e com ela o caminho de `blocking` de ponta a ponta com uma CLI de verdade; `forja instalar`, `forja doctor` e `forja` pelo executável (também com um `forja.toml` que traga `min_score`); Linux e macOS.

**Suíte completa com `slow`:** a última rodada inteira é a do fecho da fila da cobertura, em 21/11/2026, no código final da tarefa 8: 11206 aprovados e 42 pulados, em 2346 s, com `-n 4`. A anterior era a da tarefa 9 da fila da mutação (11163 aprovados e 42 pulados).

**Não provado com a ferramenta de verdade:**

- **StrykerJS:** um projeto com Vitest mais antigo que o que a Forja instala ao lado dele (5.1.0); a mensagem do gate quando a instalação antiga do `stryker-js`, sem Vitest, encontra um projeto com Vitest.
- **PIT com Gradle:** projeto de vários módulos, com `build.gradle.kts`, com o wrapper do repositório (`gradlew`) ou sem o lançador do JUnit declarado; o custo de uma classe grande com poucas linhas mexidas.
- **PIT com Maven:** projeto de vários módulos; pastas fora do padrão; o `dependency:get` do lançador da JUnit Platform; repositório local do Maven fora de `~/.m2`.
- **Stryker.NET:** solução com mais de um projeto de teste ou mais de um projeto mutado; solução `.slnx`; NUnit e MSTest (só xUnit); projeto de .NET Framework; arquivo com fim de linha do Windows ou com marca de codificação numa execução de verdade.
- **cosmic-ray:** projeto abaixo da raiz do repositório; projeto sem a pasta `src`; testes que não são do `pytest`; mais de uma cópia trabalhando ao mesmo tempo com mais de sete mutantes; arquivo com fim de linha do Windows; Python do projeto diferente do 3.12.
- **`scripts/mutate.py`:** arquivo novo que o git não conhece e uma supressão que case com um mutante do cosmic-ray só rodaram com o git e o cosmic-ray de mentira.
- **O projeto sem ferramenta de mutação** (JavaScript ou TypeScript sem Vitest nem Jest), que deixa o gate inconclusivo.

**Mutação da própria Forja:** as mudanças anteriores à tarefa 9 da fila da mutação entraram, em parte, sem mutação dos arquivos tocados. A lista está em `939174f`, em "Mutações e verificações que não rodaram". Não há mais como cumpri-la: o script só muta o diff (decisão 8). Ficam fora do alcance do script, por não serem Python ou por só rodarem em teste `slow`: `languages/java/PitMaven.java`, `stryker_forja.config.mjs`, `languages/python/cosmic_ray_driver.py` e `languages/python/coverage_driver.py`.

**Não conferido:**

- O efeito do defeito do Gradle (o projeto recebia uma instância do adaptador que não tinha visto o manifesto) nos gates de uma execução real, e um teste do pipeline que registre os adaptadores com fábrica, como a sessão faz.
- Quantas entradas do `mutation-suppressions.toml` deixaram de casar: elas trazem o texto da alteração como o motor o escrevia (`1 -> 0`), e o cosmic-ray não escreve igual (`1 -> 2`).
- `tests/languages/test_templates.py::test_the_java_project_passes_its_test` falhou na rodada `slow` da tarefa 8, sem `JAVA_HOME` no comando; na suíte completa da tarefa 9, com `JAVA_HOME`, não falhou, e não foi conferido se rodou ou foi pulado.
- A primeira tentativa de baixar o `google-java-format` pelo instalador falhou com `CERTIFICATE_VERIFY_FAILED` no endereço para onde o GitHub redireciona; a segunda, um minuto depois, passou.

## Defeitos e limites conhecidos, sem correção

**Mutação**

- **Go, remoção de comando:** tirar o comando que faz um laço andar (`i++` num `for` sem cláusula) ou esvaziar o corpo de um `for` sem condição dá um mutante que não termina. Ele morre por tempo, depois de dez vezes a duração da base (no mínimo 2 s), e é julgado de novo sozinho.
- **Go, `mutation/removal.py`:** o pacote usado só num parâmetro de tipo (`func F[T pkg.C]()`) não é visto como uso, e `.parent` no tree-sitter custa a profundidade do nó.
- **Java com Maven:** num projeto que troca as pastas padrão no `pom.xml` (`target/classes`, `target/test-classes`, `src/main/java`), o PIT não acha as classes, não faz mutante, e o gate aprova. A cobertura da Forja supõe as mesmas pastas.
- **Java:** uma segunda classe de primeiro nível no mesmo arquivo fica sem mutante.
- **Java:** a linha `class` de uma classe nova que nenhum teste instancia reprova como linha sem teste; o JaCoCo põe ali o construtor implícito.
- Um mutante vivo em `languages/java/adapter.py`, em `_left_to_the_forja` (`False -> True`), do formato e do lint próprios.
- O formato `TEST_LINES_JSON` tem leitor e testes, e nada em `src` o escreve (`core/reports/test_lines.py`, `readers.py`). Os adaptadores de Python, Java, C# e TypeScript recusam o pedido de rodar testes escolhidos (`request.tests`).
- `Site.function` e `MutantResult.function` ainda falam em nome qualificado; em Go é só o nome da função ou do método. `MutationCheck.language` tem `"python"` como padrão (`checks/mutation.py:500`). O comentário de abertura de `mutation/executor.py` ainda cita o `unclebob/mutator`. Conferidos em 17/11.
- A pasta `java-probe` ficou com o nome da sonda que saiu; guarda as listas de arquivos do formato e do lint próprios.

**Ferramentas e instalação**

- O `doctor` não lista o `stryker-js`, o `pit`, o `stryker-net` nem o `cosmic-ray`. Ele ainda lista o `golangci-lint` como opcional, e a falta dele faz parar a tarefa de Go na política padrão (item 26).
- Quem não rodar `forja instalar` depois de atualizar a Forja fica com o `stryker-js` antigo e o gate inconclusivo num projeto com Vitest (`stryker-js ended with <código>`).
- Os checkouts dividem `%LOCALAPPDATA%\forja\tools`: um `forja instalar` rodado de um código mais antigo troca a instalação.
- `%LOCALAPPDATA%\forja\dotnet` tinha 960 pastas e 3,1 GB em 17/11: uma pasta de `obj` e `bin` por cópia de trabalho, que nada apaga. A cobertura, o build e os testes continuam acrescentando.
- Um PMD 6 no `PATH` é tomado pelo da Forja e o lint fica inconclusivo. O `google-java-format` não formata o projeto inteiro quando a lista de arquivos não cabe na linha de comando e algum caminho tem espaço. O `tool_info` de Java ainda diz `spotless` e `checkstyle, pmd, spotbugs` para o projeto que não os declara.
- O JaCoCo do Gradle não tem versão fixada pela Forja (veio a 0.8.15); o do Maven é 0.8.13.
- Com `--bail`, o Vitest escreve `not ok <arquivo>` para os arquivos que não rodaram. Como o leitor da Forja trata essa linha não foi conferido.

**Gates e política**

- `thresholds.javascript` é aceito, mas os gates que medem pelo adaptador leem `typescript`; num projeto de JavaScript o limite vale em `thresholds.typescript`.
- O gate de escopo não procura teste pulado em TypeScript (`it.skip`), Java (`@Disabled`), C# (`Skip =`) e Python (`pytest.mark.skip`).
- Item 3: senha só de letras entre aspas em código continua sem máscara. A regra que a pegava acusou 4 falsos positivos no próprio código da Forja e saiu.
- Item 14: `EvidenceStore` e `GateDecisionStore` existem em `core` e nada os usa. O merge da tarefa não é validado (`merge` não está entre os tipos de commit). Queda entre o commit e a nota deixa o commit sem nota, e a reconciliação dá a etapa por feita. Com mais de uma tarefa ao mesmo tempo, um agente que escrevesse em `refs/notes/commits` não seria notado. As notas não acompanham o `git push` da branch; o guia diz como publicá-las.
- A regra do projeto só de JavaScript não é igual à do TypeScript: com `tsconfig.json` o projeto é achado mesmo sem executor de testes, e então a base é recusada.
- Na fachada do agente, o caminho dado restringe os testes só em Python. Os outros adaptadores recusam filtro por arquivo, e a fachada roda o projeto inteiro.
- Não rodou pela fachada do agente: o lint com o ESLint, o Checkstyle, o PMD e o SpotBugs que o projeto declara.
- Apontado pelas leituras do suporte por linguagem (15/11), não conferido:
  - `LINT_FIX` não é oferecido em Java (`languages/java/adapter.py`); a normalização do lint é pulada.
  - A semente dos testes de propriedade só é fixada em Python e em Go.
  - A instrução de teste de propriedades para TypeScript e JavaScript só cita o `@fast-check/vitest` (`orchestrator/properties_brief.py`); um projeto com Jest não tem instrução própria.
  - `doc_drift` só confere comandos de `make` e de `npm`, `yarn`, `pnpm` e `bun` (`checks/doc_drift.py`).
  - A auditoria de dependências não lê `go.sum`, `build.gradle` nem `.csproj` (`checks/dependency_audit.py`).
  - `new_dependency` fica inconclusivo em Go (o registro não dá idade nem uso) e não tem downloads em Maven.
  - Os descartáveis do gate de escopo são os de Python e `node_modules`; `target/`, `bin/` e `obj/` não estão na lista (`checks/scope.py`).
  - Não há modelo de projeto com Gradle. O gate `e2e` só tem teste com ferramenta de verdade em Python.

**A própria Forja**

- Não passa nos próprios testes em Python 3.13: o teste de painéis (`tests/ui/test_panels_exact.py`).
- No Python 3.14, o coverage perde testes por linha com o núcleo padrão: uma linha executada por dois testes aparece com um só; com `COVERAGE_CORE=ctrace` aparecem os dois. Provado no Linux. Só `scripts/mutate.py` escolhe testes por esse dado, e a Forja roda em 3.12.
- Item 40, resto: `ruff format --check .` acusa `scripts/capturas/terminal.py` e um bloco de código de `docs/guia/documentacao-gerada.md`.
- A suíte depende da ordem de coleta: o `conftest.py` de `tests/core/locking` importa o fixture `repo` do `conftest.py` de `tests/core/idempotency`, e isso só funciona na ordem dos nomes.
- Com 24 processos, teste de tempo deixa de ser estável.
- `toolchain/install.py`, linhas 255 e 331 em 16/11 (os ramos de quando o sistema não é o Windows: `bin/python` e o `chmod` do executável): nenhum teste passa por elas nesta máquina.

## Linux, WSL e macOS

- `tests/mutation/test_mutate_script.py::test_each_line_gets_the_test_files_that_ran_it` falhava no Linux desde `8b61fbe`: comparava um caminho com barra invertida com um caminho com barra. O teste ainda existe; não foi conferido depois da reescrita do script na tarefa 9 da fila da mutação.
- A suíte inteira nunca rodou no Linux. O WSL tinha Python 3.10, e a Forja não importava lá.
- macOS nunca foi provado: não há máquina.
- Não rodaram no Linux as ferramentas que a Forja instala: StrykerJS, PIT, Stryker.NET, cosmic-ray, `google-java-format`, PMD, Prettier e ESLint. O executável de Linux do `google-java-format` foi baixado e o hash conferido; não foi executado.
- O teste que guarda as travas do npm aceita pacote com script de instalação quando ele é de um sistema em que a Forja não instala nada. O único caso é o `fsevents`, só de macOS.

## Pull request 1

- Segue aberto no GitHub até `correcoes-p0` chegar a `main`.
- Falta a prova de vida com o Cursor 2026.11 de verdade, para conferir as partes 2 e 3.
- Os quatro testes que o autor viu falhar no Linux em `main` (`test_snapshot.py`, `test_repository.py`, `test_adapter.py` de Python, `test_e2e.py`) não foram investigados.
- O texto do pedido continua repetido em seis lugares (`GENERIC_PROBE` e os cinco adaptadores), com `.forja-agent` escrito à mão em vez de `AGENT_DIR`. A contagem de linhas do `editToolCall` é aproximada: `streamContent` é contado inteiro como linhas adicionadas, zero removidas.

## Como rodar nesta máquina

**Comandos**

- **O shell volta sozinho para o checkout principal entre um comando e outro:** todo comando começa com `cd` para o worktree, ou roda com `uv run --directory <worktree>` e `git -C <worktree>`, que foi o que a tarefa 7 da cobertura usou.
- **Verificação:** `uv run ruff check .`, `uv run ruff format --check src tests scripts/mutate.py`, `uv run mypy`, `uv run pytest -q -m "not slow" -n 8 -p no:cacheprovider`, a mesma linha sem `-m "not slow"` e com `-n 4`, e `uv run python scripts/mutate.py --max-workers 4`. Um passo por comando, com limite de tempo.
- **Java:** antes de rodar testes, definir `JAVA_HOME` como `C:\Program Files\Eclipse Adoptium\jdk-21.0.13.9-hotspot` e pôr o `bin` dele na frente do `PATH`, só no comando. Sem isso os testes de Java falham.
- **`scripts/mutate.py`:** muta só as linhas mudadas desde o `HEAD` (ou desde `--base <commit>`), pelo cosmic-ray da Forja e pelo método; um arquivo dado na linha de comando só restringe. Rodar antes do commit, ou com `--base` depois dele. Imprime a semente, e `--seed <semente>` repete a escolha. Termina em 3 com mutante vivo. A cobertura por teste leva cerca de 7 minutos. `--reuse-coverage` só vale enquanto nem os testes nem as linhas do arquivo-fonte mudaram desde a cobertura.
- **`--max-workers 4` no `scripts/mutate.py`:** é a condição em que a memória foi medida (pico de 22,7 GB comprometidos). Com oito, a máquina ficou sem memória em 16/11, e o que a esgotou não foi achado.
- **As ferramentas da Forja estão em `%LOCALAPPDATA%\forja\tools`,** e os testes `slow` que as usam são pulados sem elas no `PATH`: `google-java-format\2.0.0`, `pmd\7.29.0\pmd-bin-7.29.0\bin`, `prettier\3.10.1\node_modules\prettier\bin`, `eslint\10.15.0\node_modules\eslint\bin`, `stryker-js\10.1.1\node_modules\@stryker-mutator\core\bin`, `pit\1.30.2`, `stryker-net\5.1.0\tools\net10.0\any` e `cosmic-ray\8.9.0\Scripts`.
- **Para rodar a suíte com as ferramentas e o JDK no `PATH`:** `suite.ps1 -minutos <n> -nome <log> -pytest "<argumentos>"`, em `%LOCALAPPDATA%\forja-fase4\cobertura\tarefa1` e, igual, em `cobertura\tarefa2`, `cobertura\tarefa3`, `cobertura\tarefa4`, `cobertura\tarefa5`, `cobertura\tarefa6`, `cobertura\tarefa7` e `cobertura\tarefa8` (o log fica ao lado do script). Os argumentos são separados por espaço: uma expressão de `-k` ou de `-m` com espaço não passa. `mutar.ps1`, na mesma pasta, é o que rodou o `scripts/mutate.py` nas duas últimas tarefas.
- **A ferramenta de shell corta em 10 minutos o comando em primeiro plano:** acima disso, em segundo plano.
- **Mudar a versão de uma ferramenta npm** é mudar o `package.json` em `src/forja/toolchain/npm/<nome>`, refazer as travas (`npm install --package-lock-only --ignore-scripts`) e pôr no manifesto o tamanho e o `dist.integrity` do pacote, em hexadecimal.

**Medição**

- Quem coordena mede, uma execução de cada vez, máquina parada. "Antes" e "depois" na mesma sessão, o "antes" numa árvore à parte, e a ordem invertida entre as rodadas: na tarefa 9 da mutação a ordem das execuções deu até 0,6 s de diferença.
- **Gradle:** conferir antes que não há daemon vivo (`Get-Process java`); com um vivo o tempo cai para menos da metade.
- **C#:** desligar antes os servidores de build (`dotnet build-server shutdown`).
- **Os medidores,** em `%LOCALAPPDATA%\forja-fase4`: `go\medir.py`, `typescript\tarefa3\medir.py` (Jest), `typescript\tarefa4\medir.py` (Vitest), `java\tarefa5\medir.py` (Gradle), `java\tarefa6\medir.py` (Maven), `csharp\tarefa7\medir.py`, `python\tarefa8\medir.py`, e os da cobertura, `cobertura\tarefa1\medir.py` (Python) e `medir_go.py`, e `cobertura\tarefa2\medir.ps1 <rodada> -ordem antes,depois`, que roda o de Python nas duas árvores, e `cobertura\tarefa3\medir.ps1`, igual, para o Vitest (usa os pacotes de `typescript\pkg-vitest` e o StrykerJS de `typescript\tarefa4\tools`), e `cobertura\tarefa4\medir.ps1`, igual, para o Jest (pacotes de `typescript\pkg-jest`). Os projetos são os da fase 4 da leva de desempenho: o pequeno (um caso aprovado e um rejeitado) e o gerado (12 funções novas, 300 testes em 30 arquivos, três funções só chamadas).

**Cuidados que custaram tempo**

- Não editar `src` nem `tests` enquanto a suíte roda na mesma árvore.
- Gravar pela ferramenta de escrita todo texto com barra invertida ou muitas aspas, não por script embutido no shell. O classificador de permissões recusou comando de shell com `heredoc` ou com `git` junto de variável de ambiente.
- Cortar a saída dos comandos (`tail`, `grep`) antes de ler.
- O `sed -i` do Git Bash troca o fim de linha do arquivo inteiro (CRLF por LF); o git não mostra diferença, por causa do `autocrlf`.
- Um daemon do Gradle segura aberta a saída que herda: um `subprocess.run` com pipe ficou 13 minutos preso depois de o PIT terminar. Gravar a saída em arquivo.
- O `dotnet` deixa vivos um nó do MSBuild e o servidor do compilador depois de cada build; `dotnet build-server shutdown` os encerra.
- Arquivo criado por sessão de administrador nasce com dono `BUILTIN\Administrators`. É o caso dos arquivos novos da tarefa 5 da mutação no worktree, de `tools\pit` e da pasta `forja-fase4\java\tarefa5`.
- O classificador do modo automático recusou executar binário recém-baixado duas vezes (o `google-java-format` e o PIT); o Stryker.NET e o cosmic-ray rodaram sem recusa.
- O leitor de PDF da sessão não funciona nesta máquina (falta o `pdftoppm`). O texto do artigo do Google está em `%LOCALAPPDATA%\forja-fase4\python\tarefa8\artigo\4203.txt`.

**A máquina**

- Arquivo de paginação fixo de 64 GB em `C:` (limite de memória comprometida de 95,2 GB) e ProBalance do Process Lasso desligado, os dois desde 16/11, a pedido do dono. As medições de antes disso foram feitas com o ProBalance ligado.
- A máquina ficou sem memória três vezes em três dias (14, 15 e 16/11). Na terceira, um comando só, com paralelismo por dentro, bastou. A causa não foi achada.
- Sem explicação: o log do Windows tem cinco desligamentos sem encerramento limpo (Kernel-Power 41), três em 13/11, um em 09/11 e um em 24/10, sem aviso de memória nesses dias.
- **Checkout de verificação:** `%LOCALAPPDATA%\forja-verif` é um worktree do git, destacado, em `c8e25a7`, com ambiente próprio em Python 3.12 (`uv sync --python 3.12`). Serve para rodar sem travar a árvore principal: `git -C <caminho> checkout --detach <commit>`. Para removê-lo: `git worktree remove`.
- **WSL:** só tinha Python. Go, JDK 21, Maven, Gradle, Node e .NET estão em `~/forja-fase3/tools` (1,7 GB, sem `sudo`) e entram no PATH com `. ~/forja-fase3/env.sh`.

## Material fora do repositório e lixo em disco

Nada foi apagado nem conferido.

- `%LOCALAPPDATA%\forja-fase4`: os medidores, as provas de cada ferramenta, os resultados e as árvores `antes` das tarefas da fila da mutação e da cobertura, uma pasta por linguagem e por tarefa. Em uso: `cobertura\tarefa1`, `cobertura\tarefa2` (a árvore `antes`, `medir.ps1`, `medir.py`, `suite.ps1`, `resultados.jsonl` e os logs `py-mutation` e `slow-checks`), `cobertura\tarefa3` (o mesmo, com os logs `ts-vitest`, `slow-ts` e `slow-ts-rs`), `cobertura\tarefa4` (o mesmo, com os logs `ts-jest`, `slow-ts` e `slow-ts-2`), `cobertura\tarefa5` (`montar.py` e `provar.ps1 -modulo <nome>`, que montam e rodam os três módulos de Go da prova em `prova`; `suite.ps1`; os logs `sonda` e `go-mutation`; sem árvore `antes`, porque nada foi medido), `cobertura\tarefa6` (`montar.py`, que monta os três projetos de Java da prova em `prova`; `provar.ps1 -projeto <nome> -ferramenta maven|gradle`, que roda o comando de cobertura do adaptador com limite de tempo e mostra o relatório pelo `ler.py`; `suite.ps1`; os logs `prova-*`, `java-pit-1`, `java-sonda`, `java-sonda-2` e `java-mutation`; sem árvore `antes`), `cobertura\tarefa7` (`montar.py`, que monta as três soluções de C# da prova em `prova`; `provar.py <pasta> [minutos]`, rodado com `uv run --directory <worktree> python`, que roda o plano de cobertura do adaptador com limite de tempo e mostra o relatório cru e como a Forja o lê; `suite.ps1`; os logs `prova-*`, `sonda-build`, `sonda-include-directory` e `cs-mutation`; sem árvore `antes`; as pastas `bin` e `obj` das duas sondas ficaram dentro de `prova\com-teste`), `cobertura\tarefa8` (a árvore `antes`, de `e65df65`; `medir.ps1 <rodada> -ordem antes,depois`, que roda `medir.py` e `medir_go.py` nas duas árvores; `resultados.jsonl`, com as quatro rodadas; `suite.ps1` e o log `completa`; `mutar.ps1` e `mutate.log`) e os medidores listados acima.
- `%LOCALAPPDATA%\forja-fase3` e `~/forja-fase3` no WSL (1,7 GB; desfaz com `rm -rf ~/forja-fase3`): o material e as ferramentas do levantamento da fase 3 da leva de desempenho, que está encerrada.
- `%TEMP%`: 40 pastas `forja-fase4-jest-*` em 17/11 (o medidor do Jest deixa a pasta de cada caso, com o `.git` dentro; 12 são da tarefa 4 da cobertura), e pastas `forja-mutants-*`, `forja-canary-*`, `forja-fase4-*`, `forja-tarefa4-*` a `forja-tarefa8-*`, `forja-t5-mvn` e dez `forja-captura-*` (pelo nome, de `scripts/capturas/terminal.py`).
- `.metrics/mutate`, neste worktree e em `forja-verif`: o `scripts/mutate.py` não os lê nem os escreve mais. A pasta é ignorada pelo git e pode ser apagada.
- `%LOCALAPPDATA%\forja\dotnet`: 3,1 GB de `obj` e `bin` (em "Defeitos e limites").
- `prolasso.ini.bak-20261116`, na pasta do perfil do Process Lasso: a configuração de antes de o ProBalance ser desligado.
