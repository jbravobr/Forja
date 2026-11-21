# Gates 7 e 8: mutação e métricas

Esta página descreve os dois gates que medem a qualidade do código que a tentativa escreveu: o gate 7 (`coverage` e `mutation`) e o gate 8 (`complexity`, `crap`, `pass_through`, `module_depth` e `duplication`). Para o índice dos gates, veja `README.md`. Para o formato do `forja.toml`, veja `..\forja-toml.md`. Na barra de gates da tela, o gate 7 aparece como `mutacao` e o gate 8 como `metricas` (veja `..\ambiente.md`).

## Resumo

| `<id>` | Gate | `mode` padrão | `on_inconclusive` padrão | O que mede | Chaves |
| --- | --- | --- | --- | --- | --- |
| `coverage` | 7 | `blocking` | `premise` | algum teste executa cada linha que a tentativa acrescentou | nenhuma |
| `mutation` | 7 | `observation` | `premise` | os testes percebem mudanças no código que a tentativa escreveu ou tocou | `limits.workers`, `limits.line_tests` |
| `complexity` | 8 | `blocking` | `premise` | nenhuma função nova ou piorada passa do limite de complexidade | `thresholds.max_ccn` |
| `crap` | 8 | `observation` | `premise` | função complexa e pouco coberta pelos testes | `thresholds.max_crap` |
| `pass_through` | 8 | `observation` | `premise` | função nova que só repassa os próprios argumentos | nenhuma |
| `module_depth` | 8 | `observation` | `premise` | módulo raso: mostra tanto quanto esconde | `thresholds.max_interface_ratio`, `thresholds.min_statements` |
| `duplication` | 8 | `observation` | `premise` | código duplicado novo | `limits.min_tokens`, `limits.min_lines` (veja `duplicacao.md`) |

`coverage` e `complexity` são as verificações desses gates que bloqueiam por padrão. As demais medem e reportam. Um gate falha se qualquer verificação dele falha.

### Como o modo decide o que acontece

| Resultado | `mode = "observation"` | `mode = "blocking"`, `on_inconclusive = "block"` | `mode = "blocking"`, `on_inconclusive = "premise"` |
| --- | --- | --- | --- |
| Aprovado ou não aplicável | passa | passa | passa |
| Reprovado | só aparece no relatório | reprova a tentativa; o motivo vai para a próxima | reprova a tentativa; o motivo vai para a próxima |
| Inconclusivo | só aparece no relatório | bloqueia a tarefa | segue adiante e declara a lacuna como suposição |

Promover uma verificação de `observation` a `blocking` exige a decisão registrada em `promotion` (data e motivo). A regra completa está em `..\forja-toml.md`, seção "Promoção".

### O que é "código da tentativa"

Todas as verificações olham só arquivos de produção. Arquivos de teste, fixtures e arquivos de configuração das ferramentas ficam de fora. Quem decide o que é produção é o adaptador de cada linguagem (por exemplo, em Python, `test_*.py`, `*_test.py`, `conftest.py` e pastas de teste são testes). Em repositório com mais de um projeto (várias linguagens ou várias pastas com manifesto), `coverage`, `mutation`, `complexity` e `crap` rodam uma vez por projeto, com os limites da linguagem dele, e o resultado é o conjunto delas.

## `coverage` (gate 7)

### O que mede

Se algum teste executa cada linha de código que a tentativa acrescentou ou modificou. É a parte do método do Google que vem antes dos mutantes: só ganha mutante a linha que tem teste, e a linha sem teste é assunto da cobertura, não da mutação.

A regra é linha a linha. Não há percentual de cobertura, nem do projeto nem da mudança: uma linha executável acrescentada que nenhum teste executa basta para reprovar. Vale também para linha de código árido (um log, por exemplo).

Quem diz que a linha é executável e que nenhum teste a executou é o relatório da ferramenta de cobertura da linguagem, o mesmo que `mutation` e `crap` usam. Linha em branco, comentário e assinatura não são executáveis e não contam.

### Quando roda

Em toda tentativa que acrescentou linhas em arquivo de produção de Python, Go, Java, C#, JavaScript ou TypeScript, antes de `mutation`. Sem linha acrescentada, o resultado é aprovado e a cobertura não é medida. A cobertura é medida uma vez por tentativa, e a mesma medição serve a `coverage`, a `mutation` e a `crap`.

### Ao falhar

Um achado por linha, com o arquivo e o número da linha:

```text
no test runs this new line; a test for it is needed
```

Em bloqueio, que é o padrão, a tentativa do agente de código volta ao autor de testes, que escreve os testes que faltam numa etapa extra (veja `e2e-e-dados-de-teste.md`), e `mutation` não chega a rodar nessa tentativa. A regra não é cobrada uma vez só, como o mutante vivo: reprova toda vez.

Em observação, o achado só aparece no relatório, e `mutation` roda sem as linhas que a cobertura acusou: nenhum mutante é feito em linha sem teste.

### O arquivo que o relatório não traz

O relatório de cobertura pode deixar um arquivo de fora quando nenhum teste o carrega: é o caso do módulo novo de Python numa pasta sem `__init__.py`, do script que o projeto tira da cobertura e do arquivo de Go que uma restrição de build tira da compilação. De um arquivo assim o relatório não diz quais linhas têm código, e `coverage` não o julga. Quem trava a linha nova desse arquivo ainda é `mutation` (veja "Linha sem teste em arquivo que a cobertura não viu"). Em Java fica de fora o arquivo que o build não compila, e em C# também, com o projeto que o projeto de testes não referencia; deles ninguém cobra a linha nova (abaixo).

Em Python o relatório traz o módulo que nenhum teste importa, com todas as linhas de código como não executadas, e `coverage` reprova cada uma delas, inclusive a linha do `def` e a do `import`. A Forja diz ao `coverage.py` de onde os módulos do projeto são importados: a pasta do projeto e o que o `PYTHONPATH` aponta dentro dela (a pasta `src`, quando existe). Essas pastas são somadas ao `source` que o projeto declara na configuração do `coverage.py`, que continua valendo, como o `omit`. O `coverage.py` só procura o arquivo que pode ser importado: o que está no topo de uma dessas pastas ou numa pasta com `__init__.py`. O arquivo novo que nenhum teste carrega e que está numa pasta sem `__init__.py` continua fora do relatório.

Em JavaScript e em TypeScript com Vitest o relatório traz o arquivo que nenhum teste importa, com o código dele como não executado, e `coverage` reprova cada linha. A Forja pede ao Vitest todos os scripts do projeto (`--coverage.include`, com as extensões `ts`, `tsx`, `mts`, `cts`, `js`, `jsx`, `mjs` e `cjs`). Na medição da Forja esse pedido toma o lugar do `coverage.include` do `vitest.config`; o `coverage.exclude` do projeto continua valendo, e um arquivo que ele exclui fica fora do relatório.

Com o Jest é igual: a Forja pede todos os scripts do projeto (`--collectCoverageFrom`, com as mesmas extensões), menos os arquivos de configuração das ferramentas (`*.config.*`), que não são código de produção. O pedido toma o lugar do `collectCoverageFrom` do `jest.config`. O `coveragePathIgnorePatterns` do projeto continua valendo, e um arquivo que ele tira fica fora do relatório, como o que está fora das pastas de `roots`. No arquivo que nenhum teste importa, o Jest conta como código também a linha do `export`, e o Vitest só os comandos de dentro das funções: com o Jest há um achado a mais por função exportada.

Em Go o relatório já traz o arquivo que nenhum teste executa, com os comandos dele como não executados, e `coverage` reprova cada linha. A Forja mede a cobertura sobre todos os pacotes do módulo (`go test -coverpkg=./... -coverprofile`), e o `go test` compila o pacote inteiro: entram o arquivo novo de um pacote que tem testes, o pacote sem arquivo de teste, o `main` e o módulo sem teste nenhum. O perfil conta a chave que fecha a função no mesmo bloco do corpo, então uma função sem teste dá um achado na linha do corpo e outro na da chave; a linha do `func` não reprova. Fica fora do relatório o arquivo que o `go test` não compila nesta máquina: o que tem o sistema ou a arquitetura no nome (`_linux.go`, `_arm64.go`) e o que uma linha `//go:build` tira. O arquivo só de declarações (`const`, `var`, `type`) também não aparece, porque não tem comando.

Em Java o relatório também já traz a classe que nenhum teste carrega, com as linhas dela como não executadas, e `coverage` reprova cada uma. O JaCoCo faz o relatório a partir das classes que o build compilou, e não das que os testes carregaram, com Maven (`jacoco:report`) e com Gradle (`jacocoTestReport`): entram a classe nova de um pacote que tem testes e a de um pacote sem classe de teste. O JaCoCo põe na linha do `class` o construtor que o compilador escreve quando a classe não declara nenhum, então uma classe nova sem teste dá um achado nessa linha e um por linha de comando; a linha de assinatura do método não reprova. A linha do `class` só conta como executada quando algum teste cria um objeto da classe: numa classe nova só de métodos estáticos ela reprova mesmo com os métodos testados. Ficam fora do relatório o arquivo que o build deixa de fora da compilação (um `exclude` do compilador no `pom.xml` ou no `sourceSets` do Gradle) e o `package-info.java` sem anotação, que não vira classe; a interface só de métodos abstratos aparece sem linha nenhuma. Do arquivo fora da compilação `mutation` também não cobra a linha nova: o PIT só faz mutante nas classes compiladas. Num projeto sem teste nenhum o JaCoCo não escreve o relatório, com o Maven e com o Gradle, e `coverage` fica inconclusivo.

Em C# o relatório também já traz a classe que nenhum teste carrega, com as linhas dela como não executadas, e `coverage` reprova cada uma. O coverlet faz o relatório dos assemblies dos projetos que o projeto de testes referencia, carregados por algum teste ou não: entram a classe nova do projeto que os testes usam e a de um projeto que eles referenciam e nunca usam. Num método com corpo entre chaves o coverlet conta a chave que abre, cada comando e a chave que fecha, então um método novo de um `return` sem teste dá três achados; a linha de assinatura não reprova. O inicializador de campo, a propriedade automática e o membro de expressão (`=>`) também contam como linha de código. Ficam fora do relatório o projeto da solução que o projeto de testes não referencia, que o `dotnet test` nem constrói, o arquivo que o projeto tira da compilação (`<Compile Remove="..." />`), a interface e a classe só de constantes, que não têm comando. Desses arquivos `mutation` também não cobra a linha nova: o Stryker.NET só faz mutante no que os projetos referenciados pelos testes compilam. Numa solução sem projeto de teste o coverlet não escreve o relatório, e `coverage` fica inconclusivo.

### Quando fica inconclusivo

| Situação | Resultado |
| --- | --- |
| a ferramenta de cobertura não executa, termina com erro ou não escreve o relatório | inconclusivo, com `coverage: ...` |
| a linguagem não tem cobertura disponível | não aplicável |

O padrão de `on_inconclusive` é `premise`: a tarefa segue e a lacuna é declarada. Quando a cobertura não pôde ser medida, `mutation` e `crap` recebem a mesma resposta, sem medir de novo.

### Chaves

| Chave | Tipo | Padrão | Efeito |
| --- | --- | --- | --- |
| `mode` | `blocking` ou `observation` | `blocking` | `observation` só reporta. Como `coverage` já bloqueia por padrão, voltar a observação não precisa de `promotion` |
| `on_inconclusive` | `block` ou `premise` | `premise` | o que fazer quando a cobertura não pôde ser medida |

```toml
# Só reporta a linha sem teste, sem reprovar a tentativa.
[checks.coverage]
mode = "observation"
```

## `mutation` (gate 7)

### O que mede

A Forja faz pequenas alterações no código que a tentativa tocou, uma por vez, e roda os testes depois de cada uma. Cada alteração é um mutante. Se algum teste falha, o mutante foi morto: os testes perceberam a mudança. Se todos passam, o mutante sobreviveu: a mudança passou despercebida, o que indica um teste fraco ou ausente.

Não há nota em nenhuma linguagem. O gate segue o método que o Google descreve: só as linhas da mudança, um mutante por linha e sete por arquivo, nenhum em código árido, e cada mutante vivo é um achado (veja "Go: o método do Google"). Um mutante que estoura o tempo conta como morto.

Quem faz e roda os mutantes muda com a linguagem:

| Linguagem | Quem faz e roda os mutantes | Seção |
| --- | --- | --- |
| Go | a própria Forja | "Go: o método do Google" |
| JavaScript e TypeScript | o StrykerJS | "JavaScript e TypeScript: o StrykerJS" |
| Java, com Maven ou com Gradle | o PIT | "Java: o PIT" |
| C# | o Stryker.NET | "C#: o Stryker.NET" |
| Python | o cosmic-ray | "Python: o cosmic-ray" |

### Que alterações a Forja faz, em Go

Esta tabela vale para Go, a única linguagem em que a Forja faz os mutantes. As alterações que cada ferramenta faz estão na seção dela.

| Categoria | Alteração |
| --- | --- |
| Aritmética | `+` por `-`, `-` por `+`, `*` por `/` |
| Comparação | `>` por `>=`, `>=` por `>`, `<` por `<=`, `<=` por `<` |
| Igualdade | `==` por `!=` e o inverso |
| Lógica | `&&` por `\|\|` e o inverso |
| Negação | `!` é removido; o `-` unário é removido |
| Booleano | `true` por `false` e o inverso |
| Constante | só `0` por `1` e `1` por `0` |

Regras gerais:

- Um operador só muda dentro de uma expressão binária.
- Texto de string e comentário nunca muda.
- Código fora de função nunca muda.
- `/` não muda; `*` vira `/`.

### Quando roda

A verificação só age se a tentativa acrescentou linhas em arquivo de produção de Python, Go, Java, C#, JavaScript ou TypeScript. JavaScript e TypeScript são tratados como uma família só. Sem linha acrescentada, o resultado é aprovado. O fluxo:

1. A Forja usa a cobertura de testes da linguagem, a mesma que `coverage` mediu, para saber quais linhas algum teste executa.
2. A linha acrescentada que o relatório de cobertura diz que nenhum teste executou fica de fora: não ganha mutante e não é achado desta verificação, é de `coverage`. Para o arquivo que o relatório não traz, veja "Linha sem teste em arquivo que a cobertura não viu".
3. Os mutantes das linhas da tentativa rodam em cópia descartável, pela ferramenta da linguagem ou, em Go, pela Forja. O repositório e a cópia de trabalho da tentativa nunca são alterados.

O resto desta seção vale para Go, onde a Forja roda os mutantes. Como cada ferramenta roda está na seção dela.

A Forja confirma que os testes passam numa cópia do projeto sem alteração; se falham, o resultado é inconclusivo. Depois cada mutante roda numa cópia: troca-se o arquivo, rodam-se os testes, restaura-se o arquivo.

#### Os testes da linha primeiro

Esta parte vem desligada. Sem pedido na política, a Forja roda o comando de testes para cada mutante (o do pacote do arquivo primeiro) e para no primeiro teste que falha. Para ligar:

```toml
[checks.mutation.limits]
line_tests = 1
```

Por que vem desligada: medida em projetos de testes rápidos, a escolha dos testes deixou a mutação mais lenta em Go, e em Python, em Java e em C# quando a Forja ainda rodava os mutantes deles. Cada mutante paga a partida da ferramenta de testes de qualquer jeito, e a escolha acrescenta uma execução que descobre os testes de cada linha e uma verificação inicial por conjunto de testes. O ganho esperado é em projeto cujos testes demoram, e ele ainda não foi medido. Ligar ou desligar não muda veredito, só o tempo.

Ligada, a Forja roda primeiro só os testes que executam as linhas do mutante, onde sabe quais são:

- um de cada vez, sem o paralelismo da ferramenta;
- na frente, o teste que matou o mesmo mutante na tentativa anterior;
- parando no primeiro teste que falha.

Morto por eles, o mutante está morto. O que sobrevive a eles ainda não conta como sobrevivente: é julgado de novo pelo comando inteiro antes de virar achado. Nenhum veredito depende da escolha dos testes; ela só muda o tempo.

Antes de julgar qualquer mutante, os testes escolhidos têm de passar sozinhos na cópia sem alteração. Um teste que só passa junto dos outros (porque depende do que outro teste deixou) falharia sozinho com qualquer código, e mataria o mutante sem motivo. Se os testes escolhidos não passam sozinhos, a Forja não os usa: o mutante é julgado só pelo comando inteiro.

Como a Forja sabe os testes de cada linha, em cada pilha:

| Pilha | De onde vêm os testes de cada linha | Unidade | Ordem pedida | Parada no primeiro que falha |
| --- | --- | --- | --- | --- |
| Go | de uma execução própria: um binário de teste por pacote e uma chamada por teste | a função de teste ou o subteste | os pacotes na ordem pedida; dentro do pacote, a ordem de declaração | `-failfast` |

As outras linguagens não estão na tabela, e a chave `line_tests` não muda nada nelas. O StrykerJS, o PIT e o Stryker.NET escolhem sozinhos os testes de cada mutante. O cosmic-ray, em Python, roda o comando de testes inteiro para cada mutante.

Nada do projeto é alterado. O que a Forja acrescenta entra pela linha de comando, por variável de ambiente ou por arquivo dela, fora do projeto. O que a execução própria grava fica em `.forja-test-lines/`, na pasta do projeto, e é apagado depois de lido.

Quando o mutante não tem testes escolhidos, vale o que vale com a chave desligada. Isso acontece se:

- o relatório não diz que teste executa a linha (uma linha executada só na carga do módulo, por exemplo);
- a execução própria falhou ou o relatório dela não pôde ser lido;
- os testes são tantos que não cabem numa linha de comando.

Nesses casos o mutante é julgado pelo comando inteiro. Ele é julgado antes pelos testes do pacote do seu arquivo (`go test` nesse pacote, no lugar de `./...`), e o sobrevivente do pacote é julgado pelo comando inteiro, porque a cobertura é medida sobre todos os pacotes e a linha pode ser exercitada só por teste de outro pacote.

O comando inteiro, quando roda para um mutante, também para no primeiro teste que falha: só interessa saber se algum falha. O paralelismo dele não muda.

Limites de tempo: cada comando que julga um mutante tem a sua verificação inicial na cópia sem alteração, que pode levar até 600 segundos. Mutantes julgados pelos mesmos testes, na mesma ordem, dividem a verificação inicial. As verificações iniciais dos testes escolhidos rodam lado a lado, uma em cada cópia. A do comando inteiro só roda se algum mutante precisar dele. Cada mutante tem como limite dez vezes a duração da verificação inicial do comando que o julga, nunca menos de 2 segundos. Estourar o limite mata o mutante.

Prioridade: a verificação inicial e os testes de cada mutante rodam na prioridade mais baixa do sistema (classe ociosa no Windows, `nice` 19 no Linux e no macOS), junto com tudo o que eles iniciam. A mutação usa todos os processadores, mas só o que o resto da máquina deixa livre: quem está no teclado vem primeiro. Com a máquina ocupada, a mutação demora mais.

Estouro de tempo com a máquina ocupada: um mutante que estoura o tempo ao lado dos outros é julgado de novo sozinho. Se estoura de novo, a Forja roda em seguida os testes na cópia sem alteração, com o mesmo limite. Se eles passam, o mutante está morto. Se nem eles terminam a tempo, quem está lento é a máquina, não o mutante: a Forja não conta o mutante como morto e o resultado é inconclusivo.

O comando de testes dos mutantes é o do adaptador da linguagem. Um comando de teste trocado em `[checks.tests.commands]` não vale para a mutação, e a mutação não aceita `commands`. A execução própria que acha os testes de cada linha também não aceita comando trocado: ela só funciona com as peças da Forja.

### Só o que a tentativa mexeu

A Forja não muta o projeto todo: em todas as linguagens só entram as linhas que a tentativa acrescentou ou modificou. O resto de uma função tocada não entra, e um mutante que já viveria numa linha antiga não é cobrado. A regra é de catraca, não de faxina: o gate cobra o que a tentativa mexeu, não a dívida antiga.

A Forja também não aproveita veredito de uma tentativa para a seguinte: cada tentativa vale por si, e todo mutante roda de novo. Em Go, com `limits.line_tests` ligado, a única coisa guardada entre tentativas da mesma execução é qual teste matou cada mutante, e ela só serve para pôr esse teste na frente da fila.

### Go: o método do Google

Em Go o gate faz o que o Google aplica e descreve em "State of Mutation Testing at Google" (Petrović e Ivanković, 2018) e em "Mutation Testing" (blog de testes do Google, 2021). Os mutantes continuam sendo feitos e rodados pela Forja; muda quais são feitos e o que o resultado quer dizer.

**Quais mutantes.** Só nas linhas que a tentativa acrescentou ou modificou, que algum teste executa e que não são áridas. O resto da função tocada não entra. Cada linha ganha no máximo um mutante, e cada arquivo no máximo sete: os mutantes de uma mesma linha quase sempre morrem ou vivem juntos, e um basta para dizer que o teste daquela linha é fraco.

Para cada linha, as famílias de operador são embaralhadas e a primeira que cabe na linha faz o mutante. As famílias são as cinco do Google: aritmética (AOR), comparação e igualdade (ROR), lógica (LCR), negação, booleano e constante (UOI), com as alterações da tabela acima, e a remoção de comando (SBR), descrita abaixo. O sorteio usa a identificação da execução e o texto da linha: a mesma execução sorteia o mesmo mutante para a mesma linha, mesmo que o arquivo mude em volta, e uma execução retomada sorteia o que já tinha sorteado.

**Remoção de comando (SBR).** O mutante é o arquivo sem um comando, ou com um bloco vazio. É a única família que cabe em quase toda linha: uma linha como `contador++` ou `fila.Guardar(item)` não tem operador para trocar, e só tirando o comando se sabe se algum teste olha para o que ele faz.

| O que sai | Como fica |
| --- | --- |
| um comando simples: chamada, atribuição, `x++`, `x--`, envio e recebimento em canal, `go`, `defer`, `break`, `continue`, `fallthrough` | a linha fica vazia |
| um comando composto inteiro: `if`, `for`, `switch`, `select`, com tudo o que tem dentro | a linha fica vazia |
| o bloco de um `if`, de um `else`, de um `for`, ou um bloco solto | `{}` no lugar. Conta como executado quando um teste executa o primeiro comando de dentro dele: a linha em que o bloco abre é a do `if`, que roda mesmo quando o bloco não roda |

O mutante de um comando fica na linha em que o comando começa, e só existe se essa linha é da tentativa. O corpo de uma função não é esvaziado.

Nunca sai, porque o que sobra não compila:

- `return`;
- declaração: `var`, `const`, `type` e `:=`;
- comando com rótulo, e o único salto para um rótulo (`break L`, `continue L`, `goto L`);
- a única leitura de uma variável da função (`v := f(); usar(v)`: sem `usar(v)`, Go recusa `v` com "declared and not used"). Vale para a variável do `for ... range`, para a do `switch v := x.(type)` e para a recebida num `select`. Escrever na variável (`v = 2`) não é leitura; `v++`, `v += 1` e `v.campo = 1` são;
- o único uso de um pacote importado;
- o comando com que uma função que devolve valor tem de terminar: o último e, descendo pelos ramos dele, o último de cada um (`if ... { return a } else { panic(b) }`).

Um mutante que não compila morreria pela compilação, com qualquer teste, e ocuparia o único mutante da linha. Por isso não é feito. A Forja decide isso pelo nome, sem resolver tipos: quando um nome é chave de um literal de struct e também variável, pode fazer um mutante que não compila (ele morre e nada é cobrado) ou deixar de fazer um que compilaria.

Também não sai o comando que só reserva memória ou só diz quanto tempo: `buf = make([]byte, 0, n)`, `espera = 20 * time.Second`, `<-time.After(espera)`, `t = time.NewTimer(espera)`. O comando que cria um erro sai: sem `err = errors.New("...")` ou sem `panic("...")` o erro deixa de existir, e isso um teste confere.

**Código árido.** É o código em que um mutante vivo não diz nada sobre os testes, porque ninguém escreveria um teste bom para ele. Ali nenhum mutante é feito, de nenhuma família: o comando árido não sai, e o comando composto árido não sai nem tem o bloco esvaziado:

| Árido em Go | Exemplo |
| --- | --- |
| linha de log: chamada a `log`, `slog`, `klog`, `glog` ou a uma variável ou campo de nome `log` ou `logger`, quando o nome do que é chamado começa por `Print`, `Debug`, `Info`, `Warn`, `Error` ou `Trace` | `log.Printf("%d", a+b)`, `s.logger.Infow(...)`, `klog.Warningf(...)` |
| escrita na saída padrão | `fmt.Println(...)`, `fmt.Printf(...)`, `println(...)` |
| definição de flag, com o valor padrão | `flag.Bool("dry", true, "...")` |
| tempo: espera, prazo, temporizador e toda conta com uma unidade de tempo | `time.Sleep(...)`, `context.WithTimeout(...)`, `time.NewTimer(...)`, `20 * time.Second` |
| reserva de memória | `make([]T, n+2)`, `runtime.KeepAlive(x)` |
| texto de erro | os argumentos de `errors.New`, de `fmt.Errorf` e de `panic`. O texto não muda; o comando que cria o erro pode sair |
| consulta a cache | `if v, ok := cache[k]; ok { return v }`, inteiro |
| comando composto só com código árido | um `if`, `for`, `switch` ou `case` cujo corpo só tem código árido é árido inteiro, com a condição; vale também para o corpo vazio |

Duas alterações ficam de fora mesmo em código que não é árido: comparar `len(x)` com `0` nunca vira uma comparação sempre verdadeira ou nunca verdadeira (`len(x) > 0` não vira `len(x) >= 0`).

O que não é árido:

- `log.Fatal` e `log.Panic`, que encerram o programa;
- outra chamada a algo de nome `log` (`log.Append(...)` pode ser o log de um livro-razão, que é o que o código faz);
- um método só pelo nome: `tarefa.SetDeadline(...)` e `arvore.Grow(...)` ganham mutante, porque a Forja não sabe de que tipo são;
- a função escrita dentro de código árido: em `log.Print(func() int { return a + b }())`, o `a + b` ganha mutante;
- a condição de um `if` cujo corpo faz alguma coisa além de registrar;
- a declaração de variável: `x := a + b` ganha mutante no `+`, e só não é removida;
- `fmt.Sprintf` e `fmt.Fprintln`.

As regras são por nome, sem resolver tipos nem importações: uma variável chamada `logger` que não seja um registrador perde os mutantes das chamadas `Info`, `Error` e semelhantes.

**O veredito.** A linha acrescentada que nenhum teste executa não ganha mutante: é de `coverage`. Cada mutante vivo é um achado `change not noticed (survived): <alteração>`, com arquivo e linha. A alteração é `<original> -> <mutante>` para a troca de um operador, `delete <comando>` para um comando removido (de um comando de várias linhas aparece a primeira, com `...`) e `empty the block` para um bloco esvaziado. Não há nota: um mutante vivo basta.

| Modo | O que acontece com um mutante vivo |
| --- | --- |
| `observation` | o achado só aparece no relatório |
| `blocking`, na primeira vez na tarefa | a tentativa é guardada num commit e vai ao autor de testes, com os achados |
| `blocking`, depois que o autor de testes respondeu | a tentativa é aprovada; o que continua vivo vai para o resumo da execução, na seção "Mutantes vivos" |

Os achados são cobrados uma vez por tarefa. Cobrar sempre travaria a tarefa num mutante que nenhum teste consegue matar (um mutante equivalente ao código original).

**"Não é útil".** O autor de testes pode responder a um achado sem escrever teste, quando nenhum teste bom perceberia a mudança. Ele diz isso na resposta, com o motivo:

```json
{"not_useful": [{"target": "calc.go:8", "reason": "o sinal só aparece numa linha de log"}]}
```

O resumo mostra cada mutante que ficou vivo com o motivo dado, ou diz que o autor de testes não respondeu. É a leitura dessa lista que mostra que regra de código árido falta.

### JavaScript e TypeScript: o StrykerJS

Num projeto de JavaScript ou TypeScript, quem faz e roda os mutantes é o StrykerJS 10.1.1, com o executor de testes dele para o Vitest ou para o Jest, conforme o que o projeto usa. A Forja o instala na pasta dela (`forja instalar`). O projeto não precisa depender do StrykerJS, e nada é gravado nele: nem pacote, nem arquivo de configuração, nem relatório.

O método e o veredito são os de Go: só as linhas da tentativa, nenhum achado em código árido, um por linha e sete por arquivo, sem nota, achado cobrado uma vez por tarefa e a resposta "não é útil". Vale igual com o Vitest e com o Jest. Num projeto que depende dos dois, os testes rodam com o Vitest, e os mutantes também.

**Como roda.**

1. A Forja usa a cobertura da tentativa e deixa de fora as linhas sem teste, que são de `coverage`, como nas outras linguagens.
2. A Forja faz uma cópia da cópia de trabalho da tentativa numa pasta temporária, com os pacotes instalados ligados nela, e roda o StrykerJS dentro dessa cópia. A configuração é a da Forja (`stryker_forja.config.mjs`, que fica dentro da Forja), e as linhas da tentativa vão como faixas `arquivo:primeira-última`, uma por sequência de linhas seguidas.
3. O StrykerJS roda os testes uma vez sem mutante, anotando que testes executam cada mutante, e depois roda cada mutante só com os testes dele. Todos os mutantes entram no código de uma vez e um é ligado por execução, sem compilar de novo.
4. A Forja lê o relatório do StrykerJS e apaga a cópia.

O StrykerJS altera os arquivos da cópia e os restaura ao fim. A cópia de trabalho da tentativa e o repositório não são tocados.

**Quais mutantes rodam e quais aparecem.** O StrykerJS faz todo mutante que cabe inteiro numa faixa de linhas da tentativa, e pode fazer vários na mesma linha. A Forja não escolhe o que roda; escolhe o que mostra. Dos mutantes vivos, tirados os de código árido, aparecem um por linha e sete por arquivo, pelo mesmo sorteio de Go.

Conta como vivo o mutante com que todos os testes passaram (`survived`) e o mutante que nenhum teste executa (`uncovered`). Num arquivo que o relatório de cobertura conhece, o segundo caso só acontece em linha que algum teste executa, porque a linha sem teste fica de fora dos mutantes (é de `coverage`): é, por exemplo, o lado direito de um `a || b` que nunca chega a ser avaliado. Num arquivo que o relatório não traz, o mutante que nenhum teste matou é linha sem teste, e não mutante vivo (veja "Linha sem teste em arquivo que a cobertura não viu"). Num arquivo que nenhum teste importa, o StrykerJS diz `survived` do mutante, e não `uncovered`: os dois contam.

As famílias são as cinco do Google. O que o StrykerJS tem além delas fica desligado.

| Família | Mutadores do StrykerJS | Exemplos |
| --- | --- | --- |
| AOR | `ArithmeticOperator`, `AssignmentOperator` | `a + b` por `a - b`, `a * b` por `a / b`, `a += b` por `a -= b` |
| ROR | `EqualityOperator`, `ConditionalExpression` | `a < b` por `a <= b` e por `a >= b`, `a === b` por `a !== b`; a condição de um `if` por `true` e por `false` |
| LCR | `LogicalOperator`, `AssignmentOperator` em `&&=`, `\|\|=` e `??=` | `a && b` por `a \|\| b`, `a ?? b` por `a && b` |
| UOI | `BooleanLiteral`, `UnaryOperator`, `UpdateOperator` | `true` por `false`, `!a` por `a`, `-a` por `+a`, `a++` por `a--` |
| SBR | `BlockStatement`, `CallExpression`, `ConditionalExpression` num `case` | um bloco por `{}`; o comando que é só uma chamada, removido; `throw new Erro(...)`, removido; os comandos de um `case`, removidos |

Desligados: `StringLiteral`, `ArrayDeclaration`, `ObjectLiteral`, `Regex`, `MethodExpression`, `OptionalChaining` e `ArrowFunction`.

**O que o StrykerJS não faz, diante do método.**

- Na remoção de comando, ele só tira bloco, chamada e `throw new`. Uma atribuição, um `x++` e um `if` inteiro não saem. A chamada só é removida quando não há outro mutante dentro dela.
- Um mutante só é feito se cabe inteiro nas linhas da tentativa. Um bloco só é esvaziado quando todas as linhas dele são da tentativa; em Go basta a linha em que ele começa.
- Um arquivo cujo nome tem `*`, `?`, `[`, `]`, `{`, `}`, `!`, `+(` ou `@(` é lido pelo StrykerJS como padrão, e ele recusa padrão com faixa de linhas. O gate fica inconclusivo. É o caso de `app/[id]/page.ts`, das rotas do Next.js.
- O limite de tempo de cada mutante é do StrykerJS: dez vezes o tempo que os testes dele levam sem mutante, mais 5 segundos. O mutante que estoura conta como morto. A conferência de máquina ocupada, que a Forja faz onde roda os mutantes, não existe aqui.

**Com o Vitest.**

- O Vitest que roda os testes é o do projeto. O executor de Vitest do StrykerJS só carrega com um Vitest ao lado dele, e por isso a Forja instala um junto com o StrykerJS; ele não roda os testes de projeto nenhum.
- O StrykerJS roda os testes no `pool` `threads` do Vitest, um arquivo de cada vez em cada executor, qualquer que seja o `pool` que o projeto configura. O resto da configuração do projeto (`vitest.config.*` ou `vite.config.*`) vale como está.
- A cada execução o StrykerJS escreve um arquivo `stryker-setup-<n>.js` na pasta em que roda. Essa pasta é a cópia, e o arquivo some com ela.

**Código árido.** As regras são as do artigo, na forma de JavaScript e TypeScript. Um mutante vivo em código árido não vira achado.

| Árido em JavaScript e TypeScript | Exemplo |
| --- | --- |
| linha de log e saída padrão: qualquer chamada a `console`; chamada a uma variável ou campo de nome `log` ou `logger`, quando o nome do que é chamado começa por `log`, `debug`, `info`, `warn`, `error` ou `trace`; `process.stdout.write` e `process.stderr.write` | `console.log("soma", a + b)`, `this.logger.info(...)`, `logger.errorOnce(...)` |
| `assert` | `assert(a > b)`, `assert.equal(a, b)` |
| espaço de nomes do Closure | `goog.require(...)`, `goog.provide(...)`, `goog.module(...)`, `module.register(...)` |
| tempo: os argumentos de `setTimeout` e de `setInterval`, e o comando que só inicia o temporizador | `setTimeout(tique, n * 1000)` |
| texto de erro: os argumentos de `new` de algo cujo nome termina em `Error` ou `Exception`. O texto não muda; o `throw` pode sair | `throw new RangeError("fora: " + n)` |
| valor padrão de parâmetro | `function f(a, ligado = false)` |
| definição de campo de classe | `class A { ligado = true; }` |
| consulta a cache | `if (cache.has(k)) return cache.get(k);` e `if (k in cache) return cache[k];`, inteiros |
| conferência de módulo principal | `if (require.main === module) { ... }`, inteiro |
| comando composto só com código árido | um `if`, laço, `switch`, `case` ou `try` cujo corpo só tem código árido é árido inteiro, com a condição; vale para o corpo vazio. O `break` que fecha um `case` não conta |
| corpo de função | o corpo de uma função, de um método ou de uma função seta não é esvaziado |

Uma alteração fica de fora mesmo em código que não é árido: comparar `.length` ou `.size` com `0` nunca vira uma comparação sempre verdadeira ou nunca verdadeira (`xs.length > 0` não vira `xs.length >= 0`).

O que não é árido:

- outra chamada a algo de nome `log` (`log.append(...)`) e um método `log` de outra coisa (`razao.log(...)`);
- a função escrita dentro de código árido: em `console.log(xs.map((x) => x + 1))`, o `x + 1` é código como outro qualquer, e o mesmo vale para a função passada a `setTimeout` e para a função que é o valor de um campo de classe;
- `relogio.setTimeout(...)`: só o `setTimeout` e o `setInterval` globais são temporizadores;
- a condição de um `if` cujo corpo faz alguma coisa além de registrar.

As regras são por nome, sem resolver tipos nem importações, como em Go. O StrykerJS não faz mutante em importação nem em tipo, e nunca troca `==` por `===`: as regras do artigo para esses três casos já valem por ele.

**O veredito.** É o de Go, com os mesmos textos de achado: `change not noticed (survived): a - b -> a + b`, `delete <comando>`, `empty the block`. Para o mutante que nenhum teste executa, o texto é `change not noticed (uncovered): ...`. Não há nota.

**Sem o StrykerJS.** Se ele não está instalado, o gate fica inconclusivo: nada mais roda os mutantes de um projeto de JavaScript ou TypeScript. `forja instalar` o instala quando o repositório tem JavaScript ou TypeScript. Um `stryker` que você tenha instalado por conta própria não é usado: a Forja roda a versão do manifesto dela, que tem os executores de Vitest e de Jest ao lado.

### Java: o PIT

Num projeto Java, que o Maven ou o Gradle constrói, quem faz e roda os mutantes é o PIT 1.30.2. A Forja o instala na pasta dela (`forja instalar`): seis arquivos `.jar`, com o plugin dele para o JUnit 5. O projeto não precisa declarar o PIT, e nada é gravado nele: nem plugin, nem dependência, nem relatório.

O método e o veredito são os de Go: só as linhas da tentativa, nenhum achado em código árido, um por linha e sete por arquivo, sem nota, achado cobrado uma vez por tarefa e a resposta "não é útil".

**Como roda.**

1. A Forja usa a cobertura da tentativa e deixa de fora as linhas sem teste, que são de `coverage`, como nas outras linguagens.
2. A Forja faz uma cópia da cópia de trabalho da tentativa numa pasta temporária e inicia o PIT nela, a partir do build do projeto, que é quem sabe compilar e qual é o classpath dos testes.
   - Com Gradle: roda o Gradle do projeto com um script de inicialização dela (`-I`). O script acrescenta ao build a tarefa `forjaMutation`, que compila o projeto e os testes e inicia o PIT.
   - Com Maven: roda um lançador dela (`PitMaven.java`, um arquivo que o `java` executa direto). O lançador manda o Maven compilar (`test-compile`) e escrever o classpath das dependências de teste (`maven-dependency-plugin:build-classpath`, chamado pelo nome completo), e depois inicia o PIT. O `pom.xml` não precisa de nada.
3. O PIT roda os testes uma vez sem mutante, anotando que testes executam cada linha, e depois roda cada mutante só com os testes da linha dele. Ele altera a classe compilada, em memória, sem compilar de novo.
4. A Forja lê o relatório do PIT (`mutations.xml`) e apaga a cópia.

Com o JUnit 5 (a JUnit Platform no classpath dos testes), o PIT roda com o plugin dele para o JUnit 5. Com o JUnit 4, roda sozinho, sem o plugin. O plugin precisa do lançador da JUnit Platform. No Maven o lançador não é dependência do projeto (é o Surefire que o traz): a Forja usa o que está no repositório local do Maven, na versão da plataforma do projeto, e pede ao Maven que o baixe se ele não está lá.

**Quais mutantes rodam e quais aparecem.** O PIT altera a classe compilada e não aceita uma lista de linhas: a Forja diz a ele as classes dos arquivos que a tentativa mexeu, e ele roda todos os mutantes dessas classes. Dos mutantes vivos, a Forja fica com os das linhas da tentativa, tira os de código árido e mostra um por linha e sete por arquivo, pelo mesmo sorteio de Go. Numa classe grande, mexer em poucas linhas custa os mutantes da classe inteira.

Conta como vivo o mutante com que todos os testes passaram (`SURVIVED`) e o mutante que nenhum teste executa (`NO_COVERAGE`).

| Família | Mutadores do PIT | Exemplos |
| --- | --- | --- |
| AOR | `MATH` | `a + b` por `a - b`, `a * b` por `a / b`, `a % b` por `a * b`, `a & b` por `a \| b` |
| ROR | `CONDITIONALS_BOUNDARY`, `NEGATE_CONDITIONALS`, `REMOVE_CONDITIONALS` | `a < b` por `a <= b`; `a == b` por `a != b`, `a < b` por `a >= b`; a condição por `true` e por `false` |
| LCR | nenhum | veja abaixo |
| UOI | `INCREMENTS`, `INVERT_NEGS`, `TRUE_RETURNS`, `FALSE_RETURNS` | `i++` por `i--`, `-a` por `a`; o valor booleano que um método devolve, por `true` e por `false` |
| SBR | `VOID_METHOD_CALLS`, `NON_VOID_METHOD_CALLS` | o comando que é só uma chamada, removido: `fila.guardar(item);`, `lista.add(item);` |
| nenhuma das cinco | `PRIMITIVE_RETURNS`, `EMPTY_RETURNS`, `NULL_RETURNS` | o valor que um método devolve, por `0`, por vazio (`""`, lista vazia, `Optional.empty()`) e por `null` |

Os três mutadores da última linha não são de nenhuma família do Google. Estão ligados porque são do conjunto que o próprio PIT liga por padrão, e todo mutador padrão do PIT roda. No sorteio de um por linha eles contam com UOI, ao lado de `TRUE_RETURNS` e `FALSE_RETURNS`.

Desligados: `INLINE_CONSTS` (constantes), `CONSTRUCTOR_CALLS` e os experimentais. Nenhum deles é do padrão do PIT.

**O texto do achado.** O PIT diz a linha de cada mutante e nunca a coluna. A Forja procura na linha o código em que o mutador age. Com um só lugar possível, o achado mostra a alteração como o código ficaria: `a - b -> a + b`, `a > b -> a >= b`, `a > b -> false`, `delete lista.add(item);`. Com dois lugares na mesma linha (duas comparações num `if`), nada diz em qual deles foi, e o achado mostra o comando da linha e a frase do PIT: `if (a > b && b >= 0) { ... -> changed conditional boundary`. O mesmo vale para a condição sem comparação (`if (pronto)`) e para o valor devolvido: `return a > 0; -> replaced boolean return with true`, `return a - b; -> replaced int return with 0`.

**O que o PIT não faz, diante do método.**

- Não aceita linhas: roda a classe inteira dos arquivos mexidos.
- Não tem mutador de conector lógico. Na classe compilada, `&&` e `\|\|` são saltos, um para cada condição; o que há é negar ou remover cada condição, que entra em ROR.
- Na remoção de comando, só tira chamada de método. Uma atribuição, um `x++` e um `if` inteiro não saem. A chamada que está dentro de uma expressão (`int n = lista.size() + 1`) tem o valor trocado por zero ou `null`, o que não é remoção de comando: esse mutante roda e não aparece.
- Só a classe que tem o nome do arquivo, e as que estão escritas dentro dela, são mutadas. Uma segunda classe de primeiro nível no mesmo arquivo fica de fora.
- O limite de tempo de cada mutante é do PIT: 1,25 vez o tempo que os testes dele levam sem mutante, mais 4 segundos. O mutante que estoura conta como morto. A conferência de máquina ocupada, que a Forja faz onde roda os mutantes, não existe aqui.
- O PIT evita fazer mutante em inicializador estático: esse código roda uma vez só por processo, e o mutante não teria efeito.

**Código árido.** As regras são as do artigo, na forma de Java. Um mutante vivo em código árido não vira achado.

| Árido em Java | Exemplo |
| --- | --- |
| linha de log: chamada a uma variável ou campo de nome `log` ou `logger`, em qualquer caixa, quando o nome do que é chamado começa por `log`, `trace`, `debug`, `info`, `warn`, `error`, `fatal`, `fine`, `config` ou `severe` | `LOG.info("soma " + (a + b))`, `this.logger.debug(...)`, `log.warning(...)` |
| saída padrão: qualquer chamada a `System.out` e a `System.err` | `System.out.println(a + b)` |
| `assert` | `assert a > b;` |
| tempo: `Thread.sleep` e o `sleep` de `TimeUnit` | `Thread.sleep(espera * 2)`, `TimeUnit.SECONDS.sleep(n)` |
| reserva de memória: os argumentos de `new` de `ArrayList`, `ArrayDeque`, `HashMap`, `HashSet`, `LinkedHashMap`, `LinkedHashSet`, `PriorityQueue`, `StringBuilder`, `StringBuffer` e `Vector` | `new ArrayList<>(n + 1)` |
| texto de erro: os argumentos de `new` de uma classe cujo nome termina em `Exception` ou `Error` | `throw new IllegalStateException("fora: " + (a - b))` |
| métodos de `Object` que costumam ser gerados | o corpo de `equals`, `hashCode`, `toString` e `clone` |
| módulo do Guice | o corpo de `configure` numa classe que estende `AbstractModule` ou `PrivateModule` |
| consulta a cache | `if (cache.containsKey(k)) { return cache.get(k); }`, inteiro |
| comando composto só com código árido | um `if`, laço, `switch`, `case`, `try`, `catch`, `finally` ou `synchronized` cujo corpo só tem código árido é árido inteiro, com a condição; vale para o corpo vazio. O `break` que fecha um `case` não conta |

Uma alteração fica de fora mesmo em código que não é árido: comparar `size()`, `length()` ou `.length` com `0` nunca vira uma comparação sempre verdadeira ou nunca verdadeira (`xs.size() > 0` não vira `xs.size() >= 0`).

O que não é árido:

- outra chamada a algo de nome `log` (`log.append(...)`) e um método `log` de outra coisa (`razao.log(...)`);
- `relogio.sleep(...)`: só o `sleep` de `Thread` e de `TimeUnit`;
- a função escrita dentro de código árido: em `LOG.info(() -> "n " + (a + b))`, o `a + b` é código como outro qualquer;
- a condição de um `if` cujo corpo faz alguma coisa além de registrar;
- o `throw`: o texto do erro não muda, mas a condição que leva a ele continua mutada.

As regras são por nome, sem resolver tipos nem importações, como em Go. O PIT também deixa de fazer mutante em linha que chama `java.util.logging`, Log4j, SLF4J ou Commons Logging, e a Forja pede a ele que pule `equals`, `hashCode`, `toString` e `clone`: isso só poupa tempo, porque o veredito sobre código árido é o das regras acima.

**O veredito.** É o de Go, com os mesmos textos de achado. Para o mutante que nenhum teste executa, o texto é `change not noticed (uncovered): ...`. Não há nota.

**Sem o PIT.** Se ele não está instalado, o gate fica inconclusivo: nada mais roda os mutantes de um projeto Java. `forja instalar` o instala quando o repositório tem Java. A Forja só usa o PIT que ela mesma instalou.

### C#: o Stryker.NET

Num projeto C#, quem faz e roda os mutantes é o Stryker.NET 5.1.0. A Forja o instala na pasta dela (`forja instalar`): o pacote da ferramenta, que o `dotnet` executa. Ele pede o runtime do .NET 10, qualquer que seja a versão do .NET que o projeto usa; o `dotnet-sdk` que a Forja instala o traz. O projeto não precisa declarar o Stryker.NET, e nada é gravado nele: nem ferramenta, nem arquivo de configuração, nem relatório.

O método e o veredito são os de Go: só as linhas da tentativa, nenhum achado em código árido, um por linha e sete por arquivo, sem nota, achado cobrado uma vez por tarefa e a resposta "não é útil".

**Como roda.**

1. A Forja usa a cobertura da tentativa e deixa de fora as linhas sem teste, que são de `coverage`, como nas outras linguagens.
2. A Forja faz uma cópia da cópia de trabalho da tentativa numa pasta temporária e roda o Stryker.NET dentro dela: na solução da raiz ou, quando a raiz tem um projeto só e nenhuma solução, a partir desse projeto, que tem de ser o de testes. A configuração é a da Forja (`stryker_forja.json`, que fica dentro da Forja), e as linhas da tentativa vão pela opção `--mutate`, um padrão por arquivo com as faixas de caracteres das linhas.
3. O Stryker.NET compila o projeto uma vez, com todos os mutantes dentro e nenhum ligado. Roda os testes uma vez assim, anotando que testes executam cada mutante, e depois liga um mutante por execução, só com os testes dele. Mutantes que nenhum teste em comum executa rodam na mesma sessão de testes.
4. A Forja lê o relatório do Stryker.NET e apaga a cópia. O que a compilação dele grava (`obj` e `bin`) fica numa pasta temporária fora da cópia, apagada junto.

**Quais mutantes rodam e quais aparecem.** O Stryker.NET faz todo mutante que cabe inteiro numa faixa de linhas da tentativa, e pode fazer vários na mesma linha. A Forja não escolhe o que roda; escolhe o que mostra. Dos mutantes vivos, tirados os de código árido, aparecem um por linha e sete por arquivo, pelo mesmo sorteio de Go.

Conta como vivo o mutante com que todos os testes passaram (`Survived`) e o mutante que nenhum teste executa (`NoCoverage`).

As famílias são as cinco do Google. O que o Stryker.NET tem além delas fica desligado.

| Família | Mutadores do Stryker.NET | Exemplos |
| --- | --- | --- |
| AOR | `Arithmetic`, `Bitwise`, `Assignment` | `a + b` por `a - b`, `a * b` por `a / b`, `a % b` por `a * b`; `a & b` por `a \| b`, `a << b` por `a >> b`; `a += b` por `a -= b` |
| ROR | `Equality`, `Conditional` | `a < b` por `a <= b` e por `a > b`, `a == b` por `a != b`, `is` por `is not`; a condição de `x ? a : b` por `true` e por `false` |
| LCR | `Logical`, `NullCoalescing`, `Assignment` em `??=` | `a && b` por `a \|\| b`, `and` por `or` num padrão; `a ?? b` por `b ?? a`, por `a` e por `b`; `a ??= b` por `a = b` |
| UOI | `Boolean`, `Unary`, `Update` | `true` por `false`, `!a` por `a`, a condição de um `if` ou de um `while` negada; `-a` por `+a`, `~a` por `a`; `a++` por `a--` |
| SBR | `Statement`, `Block` | o comando que é só uma expressão, removido: `fila.Guardar(item);`, `total++;`; `throw`, `break`, `continue`, `goto`, `yield` e o `return` sem valor, removidos; um bloco por `{}` |

Desligados: `String`, `StringMethod`, `Regex`, `Linq`, `Math`, `Initializer`, `CollectionExpression` e `Checked`.

**O texto do achado.** É o de Go e o do StrykerJS: `a - b -> a + b`, `delete total++;`, `empty the block`. A condição negada aparece como `a > 0 -> !(a > 0)`.

**O que o Stryker.NET não faz, diante do método.**

- Na remoção de comando, não tira declaração, comando com atribuição (`x = y;`, `x += y;`), `return` com valor, nem o `return`, o `break`, o `continue`, o `goto` e o `throw` que estão num `case`. Um `if` ou um laço inteiro não sai.
- Um bloco só é esvaziado quando não há outro mutante dentro dele, e nunca dentro de um `case`.
- Um mutante só é feito se cabe inteiro nas linhas da tentativa; em Go basta a linha em que ele começa.
- Não faz mutante em valor que tem de ser constante: o de um `const`, o de um `enum`, o valor padrão de um parâmetro.
- Um arquivo cujo nome tem `*`, `?`, `[`, `]`, `{`, `}` ou `!` seria lido pelo Stryker.NET como padrão. O gate fica inconclusivo.
- O limite de tempo de cada mutante é do Stryker.NET: dez vezes o tempo que os testes dele levam sem mutante, contada a partida da ferramenta de testes, mais 3 segundos. O mutante que estoura conta como morto. A conferência de máquina ocupada, que a Forja faz onde roda os mutantes, não existe aqui.
- Se algum teste falha sem mutante nenhum, o Stryker.NET para e o gate fica inconclusivo.

**Código árido.** As regras são as do artigo, na forma de C#. Um mutante vivo em código árido não vira achado.

| Árido em C# | Exemplo |
| --- | --- |
| linha de log: chamada a uma variável ou campo de nome `log` ou `logger`, em qualquer caixa, com ou sem `_` na frente, quando o nome do que é chamado começa por `Log`, `Trace`, `Debug`, `Info`, `Warn`, `Error`, `Fatal` ou `Verbose`. Vale com `?.` e com `!.` | `_logger.LogInformation("soma {S}", a + b)`, `Log.Warning(...)`, `this.logger?.Info(...)` |
| console: `Console.Write` e `Console.WriteLine`, também em `Console.Out` e em `Console.Error` | `Console.WriteLine(a + b)` |
| `Debug` e `Trace`, de `System.Diagnostics`: qualquer chamada. `Debug.Assert` é o `assert` de C# | `Debug.Assert(a > b)`, `Trace.WriteLine(a + b)` |
| tempo: `Thread.Sleep` e `Task.Delay` | `Thread.Sleep(espera * 2)`, `await Task.Delay(n)` |
| reserva de memória: os argumentos de `new` de `List`, `Dictionary`, `HashSet`, `Queue`, `Stack`, `SortedList`, `PriorityQueue` e `StringBuilder` | `new List<int>(n + 1)` |
| texto de erro: os argumentos de `new` de uma classe cujo nome termina em `Exception`. O texto não muda; o `throw` pode sair | `throw new ArgumentException("fora: " + (a - b))` |
| métodos de `Object` que costumam ser gerados | o corpo de `Equals`, `GetHashCode` e `ToString` |
| módulo de injeção de dependência | o corpo de `Load` numa classe que estende `Module` (Autofac) ou `NinjectModule` (Ninject) |
| consulta a cache | `if (cache.TryGetValue(k, out var v)) return v;` e `if (cache.ContainsKey(k)) return cache[k];`, inteiros |
| comando composto só com código árido | um `if`, laço, `switch`, `case`, `try`, `catch`, `finally`, `using` ou `lock` cujo corpo só tem código árido é árido inteiro, com a condição; vale para o corpo vazio. O `break` que fecha um `case` não conta |
| corpo de função | o corpo de um método, de um construtor, de um acessor de propriedade, de uma função local ou de uma função anônima não é esvaziado |

Uma alteração fica de fora mesmo em código que não é árido: comparar `.Count`, `.Length` ou `.Count()` com `0` nunca vira uma comparação sempre verdadeira ou nunca verdadeira (`xs.Count > 0` não vira `xs.Count >= 0` nem `xs.Count < 0`).

O que não é árido:

- outra chamada a algo de nome `log` (`log.Append(...)`) e um método `Log` de outra coisa (`razao.Log(...)`);
- `relogio.Sleep(...)`: só o `Sleep` de `Thread` e o `Delay` de `Task`;
- a função escrita dentro de código árido: em `_logger.LogDebug(xs.Select(x => x + 1))`, o `x + 1` é código como outro qualquer;
- a condição de um `if` cujo corpo faz alguma coisa além de registrar;
- o `throw`: o texto do erro não muda, mas o `throw` pode ser removido, e a condição que leva a ele continua mutada.

As regras são por nome, sem resolver tipos nem `using`, como em Go. O artigo não traz regras para C#: estas são as gerais dele e as que ele tem para outra linguagem onde C# tem a mesma coisa.

**O veredito.** É o de Go, com os mesmos textos de achado. Para o mutante que nenhum teste executa, o texto é `change not noticed (uncovered): ...`. Não há nota.

**Sem o Stryker.NET.** Se ele não está instalado, o gate fica inconclusivo: nada mais roda os mutantes de um projeto C#. `forja instalar` o instala quando o repositório tem C#. Um `dotnet-stryker` que você tenha instalado por conta própria não é usado: a Forja roda a versão do manifesto dela.

### Python: o cosmic-ray

Num projeto Python, quem faz e roda os mutantes é o cosmic-ray 8.9.0. A Forja o instala num ambiente virtual dela (`forja instalar`), separado do ambiente do projeto. O projeto não precisa depender do cosmic-ray, e nada é gravado nele: nem pacote, nem arquivo de configuração, nem sessão, nem relatório.

O método e o veredito são os de Go: só as linhas da tentativa, nenhum mutante em código árido, um por linha e sete por arquivo, sem nota, achado cobrado uma vez por tarefa e a resposta "não é útil".

**Como roda.** O cosmic-ray não escolhe os testes de um mutante, roda um mutante de cada vez e não aceita linhas: ele lista todo mutante que sabe fazer num arquivo e roda os que ficam na sessão dele. Por isso a Forja dá dois passos com ele.

1. A Forja usa a cobertura da tentativa e deixa de fora as linhas sem teste, que são de `coverage`, como nas outras linguagens.
2. A Forja faz uma cópia da cópia de trabalho da tentativa numa pasta temporária. Nela o cosmic-ray lista os mutantes dos arquivos que a tentativa mexeu (`cosmic-ray init`). Nenhum teste roda neste passo.
3. A Forja escolhe, entre os listados, os que vão rodar (veja "Quais mutantes rodam"). Se nenhum sobra, o gate aprova e nada mais roda.
4. A Forja roda os testes do projeto uma vez na cópia sem alteração. Eles têm de passar; se falham, o resultado é inconclusivo. O limite de cada mutante é dez vezes o tempo dessa execução, nunca menos de 2 segundos.
5. O cosmic-ray roda os mutantes escolhidos (`cosmic-ray exec`). Os outros ficam marcados na sessão como pulados, como os filtros do próprio cosmic-ray fazem. Para cada mutante ele escreve a alteração sobre o arquivo da cópia, roda o comando de testes inteiro, que para no primeiro teste que falha (`pytest -x`), e põe o arquivo de volta.
6. A Forja lê o que o cosmic-ray registrou de cada mutante (`cosmic-ray dump`) e apaga as cópias.

O paralelismo é da Forja: o cosmic-ray roda um mutante de cada vez, então a Forja faz tantas cópias quantas `limits.workers` permite (uma por processador, sem a chave), nunca mais cópias que mutantes, reparte os mutantes entre elas e roda um cosmic-ray em cada uma ao mesmo tempo.

**Quais mutantes rodam.** Aqui a escolha vale no que roda, como em Go, e não só no que aparece: rodam no máximo um mutante por linha e sete por arquivo. Entre os mutantes listados, a Forja fica com os que começam numa linha da tentativa, são de uma família do método e não estão em código árido, e sorteia como em Go. O cosmic-ray lista várias trocas para o mesmo operador (`+` por `-`, por `*`, por `/`); uma delas é sorteada, com a mesma semente.

As famílias são as cinco do Google.

| Família | Operadores do cosmic-ray | Exemplos |
| --- | --- | --- |
| AOR | `ReplaceBinaryOperator` | `+`, `-`, `*`, `/`, `//` e `%` trocados entre si; `**` por um deles; `\|`, `&` e `^` trocados entre si; `<<` por `>>` e o inverso |
| ROR | `ReplaceComparisonOperator` | `==`, `!=`, `<`, `<=`, `>` e `>=` trocados entre si; `is` por `is not` e o inverso |
| LCR | `ReplaceAndWithOr`, `ReplaceOrWithAnd` | `and` por `or` e o inverso |
| UOI | `ReplaceUnaryOperator`, `AddNot`, `ReplaceTrueWithFalse`, `ReplaceFalseWithTrue`, `NumberReplacer` | `-a` por `+a`, por `~a` e por `a`; `not a` por `a`; a condição de um `if`, de um `while` ou de `x if c else y` negada; `True` por `False`; um número mais um ou menos um (`10` por `11` e por `9`) |
| SBR | `ZeroIterationForLoop` | `for x in itens:` por `for x in []:`, que é o corpo do laço esvaziado |

Não rodam:

- a troca de um operador por outro de outra espécie: aritmético por operador de bits, comparação por `is`, qualquer um por `**`, um operador de bits por um deslocamento. Uma troca dessas costuma quebrar o tipo dos operandos ou não terminar, e aí qualquer teste que só execute a linha mata o mutante: a linha pareceria testada quando só foi executada;
- `break` por `continue` e o inverso, a classe de exceção de um `except`, a remoção de um decorador e os operadores que pedem o nome de uma variável na configuração: não são de nenhuma das cinco famílias.

**O texto do achado.** É o de Go: `+ -> -`, `10 -> 11`, `a > b -> not a > b`, `delete not` para o operador unário removido e `empty the block` para o laço de zero voltas.

**O que o cosmic-ray não faz, diante do método.**

- Não remove comando. Da família SBR só há o laço `for` de zero voltas: uma linha como `fila.guardar(item)` ou `total += 1` não ganha mutante de remoção. No `total += 1`, o que pode rodar é o número (`1` por `2` ou por `0`).
- Não escolhe os testes de cada mutante: roda o comando de testes inteiro para cada um. O custo de um mutante é o da suíte, até o primeiro teste que falha.
- Lista os mutantes do arquivo inteiro, e não só os das linhas da tentativa. Medido, o passo de listar levou 0,8 s num arquivo de 70 linhas e 2,2 s num de 1200 linhas.
- O limite de tempo de cada mutante é o que a Forja mediu, e o mutante que estoura conta como morto. A conferência de máquina ocupada, que a Forja faz onde roda os mutantes, não existe aqui.
- Só lê arquivos `.py`: um `.pyi` não ganha mutante.

**Código árido.** As regras são as do artigo, que traz três para Python (o teste de `__main__`, `print` e `assert`, e o valor padrão de argumento), mais as gerais dele e as que ele tem para outra linguagem onde Python tem a mesma coisa. Em código árido nenhum mutante é escolhido.

| Árido em Python | Exemplo |
| --- | --- |
| linha de log: chamada a `logging` ou a uma variável ou atributo de nome `log` ou `logger`, em qualquer caixa, com ou sem `_` na frente, quando o nome do que é chamado começa por `log`, `debug`, `info`, `warn`, `error`, `exception`, `critical` ou `fatal` | `log.info("soma %s", a + b)`, `self._logger.debug(...)`, `logging.warning(...)` |
| saída padrão: `print`, e `write` em `sys.stdout` e em `sys.stderr` | `print(a + b)` |
| `assert` | `assert a > b, "fora"` |
| tempo: `sleep`, sozinho ou de `time` ou de `asyncio` | `time.sleep(espera * 2)`, `await asyncio.sleep(n)` |
| definição de flag do programa: `DEFINE_...` de `flags` (absl) e `add_argument` (argparse) | `parser.add_argument("--n", default=10)` |
| `import` | `import json`, `from os import path` |
| valor padrão de parâmetro | o `10` de `def f(n=10):` e o de `lambda n=10: n` |
| texto de erro: os argumentos da chamada a uma classe cujo nome termina em `Error` ou em `Exception`. A condição que leva ao `raise` continua mutada | `raise ValueError("fora: %d" % (a - b))` |
| métodos que dizem o que um objeto é | o corpo de `__eq__`, `__hash__`, `__repr__` e `__str__` |
| o teste de programa principal | `if __name__ == "__main__":`, com a condição e o corpo |
| consulta a cache | `if chave in cache: return cache[chave]`, inteiro |
| comando composto só com código árido | um `if`, `elif`, `else`, `for`, `while`, `try`, `except`, `finally`, `with`, `match` ou `case` cujo corpo só tem código árido é árido inteiro, com a condição. O corpo que é só `pass` conta como vazio |

Duas alterações ficam de fora mesmo em código que não é árido:

- comparar `len(x)` com `0` nunca vira uma comparação sempre verdadeira ou nunca verdadeira: `len(x) > 0` não vira `len(x) >= 0` nem `len(x) < 0`, e o `0` não vira `-1`;
- na condição de um `while`, `<` não vira `!=`. É a regra do artigo para a condição do `for` de outras linguagens, que Python escreve com `while`.

O que não é árido:

- outra chamada a algo de nome `log` (`log.append(...)`) e um método `log` de outra coisa (`razao.log(...)`);
- `relogio.sleep(...)`: só o `sleep` sozinho, o de `time` e o de `asyncio`;
- a função escrita dentro de código árido: em `log.info(sorted(xs, key=lambda x: x + 1))`, o `x + 1` é código como outro qualquer;
- a condição de um `if` cujo corpo faz alguma coisa além de registrar;
- a atribuição: `n = a + b` ganha mutante no `+`.

As regras são por nome, sem resolver tipos nem `import`, como em Go.

**O veredito.** É o de Go, com os mesmos textos de achado. Não há nota.

**Sem o cosmic-ray.** Se ele não está instalado, o gate fica inconclusivo: nada mais roda os mutantes de um projeto Python. `forja instalar` o instala quando o repositório tem Python. Um `cosmic-ray` que você tenha instalado por conta própria, no ambiente do projeto ou em outro, não é usado: a Forja roda a versão do manifesto dela.

### Chaves

| Chave | Tipo | Padrão | Efeito |
| --- | --- | --- | --- |
| `mode` | `blocking` ou `observation` | `observation` | `blocking` exige `promotion` |
| `on_inconclusive` | `block` ou `premise` | `premise` | o que fazer quando a medição não pôde ser feita |
| `limits.workers` | inteiro maior que `0` | o número de processadores | quantos mutantes rodam em paralelo, no máximo. Cada trabalhador usa uma cópia do projeto, e nunca há mais trabalhadores que mutantes a rodar. Valor que não é inteiro positivo é ignorado. Com o StrykerJS, é o número de executores de teste dele; sem a chave, o StrykerJS decide (um a menos que o número de processadores, ou todos quando são até quatro). Com o PIT, é o número de processos de teste dele (`--threads`), nunca mais que as linhas da tentativa. Com o Stryker.NET, é o número de sessões de teste dele (`--concurrency`), nunca mais que as linhas da tentativa; sem a chave, o Stryker.NET decide (metade dos processadores). Com o cosmic-ray, é o número de cópias do projeto em que ele roda ao mesmo tempo, nunca mais que os mutantes escolhidos. |
| `limits.line_tests` | inteiro | `0` (desligado) | `1` ou mais liga "Os testes da linha primeiro". Não muda veredito, só o tempo. Só tem efeito em Go. |

```toml
# Torna a mutação bloqueante. Ela nasce em observação, então a promoção
# precisa de data e motivo. Sem os dois, o forja.toml é recusado.
[checks.mutation]
mode = "blocking"
on_inconclusive = "premise"   # se os testes não rodarem, segue com a lacuna declarada
promotion = { date = 2030-01-31, reason = "a suíte do repositório já mata mais de 90% dos mutantes" }

# Dois mutantes em paralelo, para uma máquina compartilhada ou com pouca memória.
[checks.mutation.limits]
workers = 2
```

O exemplo faz duas coisas independentes, e cada bloco pode ser usado sozinho. Sem `[checks.mutation]`, a mutação continua em observação. `workers` vale para o repositório todo.

Não há mais nota de mutação em nenhuma linguagem, e a chave `thresholds.<linguagem>.min_score` deixou de existir: um `forja.toml` que ainda a traz em `[checks.mutation]` é recusado, com o caminho da chave na mensagem. Apague a chave.

### Linha sem teste em arquivo que a cobertura não viu

A linha sem teste é de `coverage`, e `mutation` só faz mutante em linha que tem teste. Um caso ainda fica aqui: o arquivo que o relatório de cobertura não traz, porque nenhum teste o carrega. `coverage` não tem como julgá-lo, e quem diz que uma linha nova dele tem código e não tem teste é quem faz os mutantes. O resultado é reprovado, com um achado por linha, que traz o arquivo e o número da linha:

```text
no test runs this new line; a test for it is needed before mutation
```

Em observação, o achado só aparece no relatório. Em bloqueio, a tentativa volta ao agente com a lista de linhas. Como `mutation` nasce em observação, esse caso só trava a tentativa se a mutação foi promovida a bloqueio. Vale também para linha de código árido, e não é cobrada uma vez só, como o mutante vivo: reprova toda vez.

Quem diz que uma linha nova desse arquivo tem código e não tem teste:

| Linguagem | Quem diz | Quando |
| --- | --- | --- |
| Go, só no arquivo que uma restrição de build tira da compilação | a Forja: a linha em que as alterações da tabela de Go cabem | antes de qualquer mutante |
| Python, só no arquivo em pasta sem `__init__.py` | o cosmic-ray: a linha em que ele lista um mutante de uma das cinco famílias | depois de listar, antes de rodar qualquer mutante |
| JavaScript e TypeScript, só no arquivo que o projeto tira da cobertura; Java e C# | o StrykerJS, o PIT ou o Stryker.NET: a linha em que ele fez um mutante de uma das famílias e nenhum teste o matou (`uncovered` ou `survived`) | depois que a ferramenta rodou |

### Quando um mutante vive

Não há nota: o que acontece com um mutante vivo está em "Go: o método do Google", na parte "O veredito", e vale para as seis linguagens. Cada achado tem o formato `change not noticed (survived): <alteração>`, com arquivo e linha, e diz ao agente que teste falta: é uma mudança que nenhum teste percebe.

### Quando fica inconclusivo

| Situação | Mensagem |
| --- | --- |
| os testes falham na cópia sem alteração | `mutation: the tests do not pass on the unchanged copy` |
| o comando de testes não executa | `mutation: the tests could not run (<motivo>)` |
| um mutante estoura o tempo e os testes da cópia sem alteração também não terminam nesse tempo | `mutation: the tests could not run (the unchanged copy no longer passes in the time a mutant is given: the machine is too busy to tell a slow mutant from one that never ends)` |
| um mutante estoura o tempo e os testes da cópia sem alteração passam a falhar | `mutation: the tests do not pass on the unchanged copy` |
| a ferramenta de cobertura não executa, termina com erro ou não escreve o relatório | `coverage: ...` |
| projeto de JavaScript ou TypeScript, e o StrykerJS não está instalado | `mutation: stryker-js cannot run (StrykerJS is not installed (forja instalar))` |
| projeto de JavaScript ou TypeScript, e a tentativa mexeu num arquivo cujo nome o StrykerJS lê como padrão | `mutation: stryker-js cannot run (a file whose name StrykerJS would read as a pattern)` |
| o StrykerJS termina com erro (os testes falham sem mutante, por exemplo) | `mutation: stryker-js ended with <código>` |
| o StrykerJS não termina em uma hora | `mutation: <programa> timed out`, com o `node` que o roda |
| o relatório do StrykerJS não foi escrito ou não pôde ser lido | `mutation: the report of stryker-js cannot be read (<motivo>)` |
| projeto Java, e o PIT não está instalado | `mutation: pit cannot run (PIT is not installed (forja instalar))` |
| projeto Java, e um arquivo mexido não pôde ser lido ou tem um nome que não é o de uma classe | `mutation: pit cannot run (a file that cannot be read as the file of a class)` |
| o Maven, o Gradle ou o PIT termina com erro (o projeto não compila, os testes falham sem mutante) | `mutation: pit ended with <código>` |
| o PIT não termina em uma hora | `mutation: <programa> timed out`, com o `gradle` ou o `java` que o roda |
| o relatório do PIT não pôde ser lido | `mutation: the report of pit cannot be read (<motivo>)` |
| projeto C#, e o Stryker.NET não está instalado | `mutation: stryker-net cannot run (Stryker.NET is not installed (forja instalar))` |
| projeto C#, e a tentativa mexeu num arquivo cujo nome o Stryker.NET leria como padrão | `mutation: stryker-net cannot run (a file whose name Stryker.NET would read as a pattern)` |
| projeto C#, e um arquivo mexido não pôde ser lido como texto em UTF-8 | `mutation: stryker-net cannot run (a file that cannot be read as the compiler reads it)` |
| projeto C#, e as linhas da tentativa não cabem numa linha de comando | `mutation: stryker-net cannot run (the command line would not take these lines)` |
| o Stryker.NET termina com erro (o projeto não compila, um teste falha sem mutante, a pasta não é a de uma solução nem a de um projeto de testes) | `mutation: stryker-net ended with <código>` |
| o Stryker.NET não termina em uma hora | `mutation: <programa> timed out`, com o `dotnet` que o roda |
| o relatório do Stryker.NET não foi escrito ou não pôde ser lido | `mutation: the report of stryker-net cannot be read (<motivo>)` |
| projeto Python, e o cosmic-ray não está instalado | `mutation: cosmic-ray cannot run (cosmic-ray is not installed (forja instalar))` |
| projeto Python, e os mutantes escolhidos não cabem numa linha de comando | `mutation: cosmic-ray cannot run (the command line would not take these mutants)` |
| o cosmic-ray termina com erro (um arquivo mexido não é Python que ele consiga ler, por exemplo) | `mutation: cosmic-ray ended with <código>` |
| o cosmic-ray não diz o que os testes fizeram com um mutante que foi mandado rodar | `mutation: cosmic-ray gave no verdict on <n> of the <total> mutants it was told to run` |
| o cosmic-ray não termina em uma hora | `mutation: <programa> timed out`, com o `python` que o roda |
| o relatório do cosmic-ray não foi escrito ou não pôde ser lido | `mutation: the report of cosmic-ray cannot be read (<motivo>)` |
| projeto de Python, Java, C#, JavaScript ou TypeScript que nenhuma ferramenta de mutação serve (JavaScript sem Vitest nem Jest, por exemplo) | `mutation: nothing makes the mutants of this <linguagem> project` |
| a linguagem não tem cobertura disponível | não aplicável |

Em `observation`, o inconclusivo só aparece no relatório. Em `blocking`, `on_inconclusive` decide entre bloquear a tarefa (`block`) e seguir declarando a lacuna (`premise`).

## `complexity` (gate 8)

### O que mede

A complexidade ciclomática (CCN) de cada função, medida pelo `lizard`, que a Forja traz. Ela conta os caminhos independentes: cada `if`, laço, `case`, operador lógico e tratamento de exceção soma um. O `lizard` lê todas as linguagens da Forja, então a verificação não depende de adaptador.

### Quando roda

Em toda tentativa que alterou arquivo de produção. A verificação mede os arquivos alterados agora e a versão deles antes da tentativa. Uma função reprova só se as duas condições valem:

1. a CCN dela passa do limite;
2. ela é nova, ou a CCN dela ficou maior que antes.

O passivo antigo não reprova: uma função já complexa que a tentativa não piorou passa. Se a tentativa renomeia o arquivo, a comparação segue o arquivo pelo nome antigo. Métodos com o mesmo nome no mesmo arquivo contam pelo pior.

### Chaves

| Chave | Tipo | Padrão | Efeito |
| --- | --- | --- | --- |
| `mode` | `blocking` ou `observation` | `blocking` | afrouxar para `observation` não exige `promotion` |
| `on_inconclusive` | `block` ou `premise` | `premise` | se o `lizard` não rodar, a Forja segue e declara a lacuna |
| `thresholds.<linguagem>.max_ccn` | número maior que `0` | `15` | CCN máxima de uma função. A parte decimal é descartada. Valor zero ou negativo é ignorado e vale o padrão. |

O padrão `15` é o do próprio `lizard`.

```toml
# Python mais rígido que o padrão (15); TypeScript um pouco mais.
# As demais linguagens continuam em 15.
[checks.complexity.thresholds.python]
max_ccn = 10

[checks.complexity.thresholds.typescript]
max_ccn = 12

# Só reporta, sem reprovar a tentativa. Como complexity já bloqueia por
# padrão, voltar a observação não precisa de promotion.
[checks.complexity]
mode = "observation"
```

Os blocos de limiar valem em qualquer modo. O bloco `[checks.complexity]` é opcional: quem quer manter o bloqueio não o escreve.

### Ao falhar

O achado diz `function <nome> is too complex`, com a CCN medida e o limite, e aponta para o arquivo e a função. Em bloqueio, a tentativa volta ao agente com esse motivo.

## `crap` (gate 8)

### O que mede

O índice CRAP de cada função: a complexidade pesada pela falta de cobertura.

```text
CRAP = CCN^2 * (1 - cobertura)^3 + CCN
```

A cobertura é a fração das linhas executáveis da função que algum teste executa (de `0` a `1`). Um arquivo que a ferramenta de cobertura não viu conta como não testado. Uma função sem linha executável conta como totalmente coberta.

| CCN | Cobertura | CRAP |
| --- | --- | --- |
| 6 | 0% | 42,0 |
| 6 | 50% | 10,5 |
| 10 | 0% | 110,0 |
| 10 | 50% | 22,5 |
| 10 | 80% | 10,8 |
| 10 | 100% | 10,0 |

Com o limite padrão `30,0`, uma função de CCN 10 precisa de cerca de 42% de cobertura. Uma função de CCN até 5 nunca passa do limite, nem sem teste algum.

### Quando roda

Como `complexity`: em toda tentativa que alterou arquivo de produção, e só reprova função nova ou que ficou mais complexa que antes. O passivo antigo não reprova. A cobertura é cara, então a Forja só a mede se alguma função alterada passaria do limite mesmo sem nenhuma cobertura. Quando mede, é a mesma cobertura que `coverage` e a mutação usam, medida uma vez por tentativa.

### Chaves

| Chave | Tipo | Padrão | Efeito |
| --- | --- | --- | --- |
| `mode` | `blocking` ou `observation` | `observation` | `blocking` exige `promotion` |
| `on_inconclusive` | `block` ou `premise` | `premise` | o que fazer quando a medição não pôde ser feita |
| `thresholds.<linguagem>.max_crap` | número maior que `0` | `30.0` | CRAP máximo de uma função. Valor zero ou negativo é ignorado e vale o padrão. |

```toml
# Limite mais baixo para Go. As demais linguagens continuam em 30.0.
[checks.crap.thresholds.go]
max_crap = 20.0

# Torna o CRAP bloqueante.
[checks.crap]
mode = "blocking"
promotion = { date = 2030-01-31, reason = "a cobertura do repositório passou de 80%" }
```

### Ao falhar

O achado diz `function <nome> is complex and little tested`, com o CRAP medido (uma casa) e o limite, e aponta para o arquivo e a função. O remédio é escrever testes que executem a função ou reduzir a complexidade dela.

## `pass_through` (gate 8)

### O que mede

Função nova cujo corpo inteiro só chama outra função com os próprios parâmetros, sem alteração e na mesma ordem. Ela acrescenta um nome e um salto, e nada mais. A verificação existe para que dividir funções, para baixar a complexidade, não deixe um rastro de funções que só repassam trabalho.

Exemplo do que conta, em Python:

```python
def total(itens, desconto):
    return calcular_total(itens, desconto)
```

Não conta como repasse:

- função que faz qualquer coisa além da chamada (outro argumento, outra instrução, um valor calculado);
- um parâmetro passado fora de ordem, com outro nome ou como expressão;
- em Python, função com decorador, método especial (`__init__`, `__repr__` e semelhantes) e método de classe `Protocol`.

Em Python, o primeiro parâmetro `self` ou `cls` é desprezado na comparação, e uma docstring antes da chamada não impede que a função conte.

### Quando roda

Em toda tentativa que alterou arquivo de produção, nas seis linguagens. Só reprova função que passou a ser repasse nesta tentativa, comparada pelo nome qualificado com a versão do arquivo antes dela. Repasse que já existia não reprova.

### Chaves

Nenhum limiar nem limite. Só `mode` e `on_inconclusive`.

| Chave | Tipo | Padrão | Efeito |
| --- | --- | --- | --- |
| `mode` | `blocking` ou `observation` | `observation` | `blocking` exige `promotion` |
| `on_inconclusive` | `block` ou `premise` | `premise` | arquivo que não compila deixa o resultado inconclusivo |

```toml
# Repasse novo passa a reprovar a tentativa.
[checks.pass_through]
mode = "blocking"
promotion = { date = 2030-01-31, reason = "os repasses novos eram sempre removidos na revisão" }
```

### Ao falhar

O achado diz `function <nome> only passes its arguments on` e aponta para o arquivo e a função. A correção é chamar a função de destino direto ou dar à nova função uma razão de existir.

## `module_depth` (gate 8)

### O que mede

Um módulo bom esconde mais do que mostra. A profundidade é a razão entre a superfície pública do arquivo e o tamanho da implementação:

```text
razão = superfície / instruções
```

- Superfície: um ponto por nome público, mais um por parâmetro. Uma classe pública soma um ponto, mais os pontos dos métodos públicos dela.
- Instruções: o número de instruções do arquivo, sem contar `import`.
- Nome público: em Python, o que não começa com `_` (ou o que `__all__` lista, se existir); em Go, o que começa com maiúscula; em Java e C#, o que é `public`; em JavaScript e TypeScript, o que é exportado.

Razão acima do limite quer dizer módulo raso: a interface custa ao leitor quase tanto quanto o código atrás dela.

### Quando roda

Em toda tentativa que alterou arquivo de produção, nas seis linguagens. Um arquivo reprova só se as três condições valem:

1. tem pelo menos `min_statements` instruções (módulo pequeno é deixado em paz);
2. a razão dele passa de `max_interface_ratio`;
3. ele é novo, ou a razão dele ficou maior que antes.

### Chaves

| Chave | Tipo | Padrão | Efeito |
| --- | --- | --- | --- |
| `mode` | `blocking` ou `observation` | `observation` | `blocking` exige `promotion` |
| `on_inconclusive` | `block` ou `premise` | `premise` | arquivo que não compila deixa o resultado inconclusivo |
| `thresholds.<linguagem>.max_interface_ratio` | número maior que `0` | `1.0` | razão máxima entre superfície e instruções. Valor zero ou negativo é ignorado. |
| `thresholds.<linguagem>.min_statements` | número maior que `0` | `10` | módulo com menos instruções que isso é deixado em paz. Valor zero ou negativo é ignorado. |

Com os padrões, um módulo de 20 instruções e 25 pontos de superfície (razão 1,25) é raso. Com 40 instruções e os mesmos 25 pontos (razão 0,63), não.

```toml
# Java é prolixo: aceita uma razão maior e só olha arquivos com 20 instruções ou mais.
[checks.module_depth.thresholds.java]
max_interface_ratio = 1.5
min_statements = 20

# Python mais exigente, olhando até módulos pequenos.
[checks.module_depth.thresholds.python]
max_interface_ratio = 0.8
min_statements = 6
```

### Ao falhar

O achado diz `module shows about as much as it hides`, com a razão medida (duas casas) e o limite, e aponta para o arquivo. Para baixar a razão, esconda o que não precisa ser público ou ponha mais lógica atrás da mesma interface.

## `duplication` (gate 8)

Detecta código duplicado novo nos arquivos de produção alterados. Chaves: `limits.min_tokens` e `limits.min_lines`. A página própria é `duplicacao.md`.

## Resumo dos usos

| Quero | Configuração |
| --- | --- |
| mutação bloqueando | `[checks.mutation]` com `mode = "blocking"` e `promotion` |
| menos processos de mutação em paralelo | `[checks.mutation.limits]` com `workers` |
| limite de complexidade por linguagem | `[checks.complexity.thresholds.<linguagem>]` com `max_ccn` |
| complexidade só reportando | `[checks.complexity]` com `mode = "observation"` |
| CRAP bloqueando | `[checks.crap]` com `mode = "blocking"` e `promotion` |
| outro limite de CRAP | `[checks.crap.thresholds.<linguagem>]` com `max_crap` |
| repasse bloqueando | `[checks.pass_through]` com `mode = "blocking"` e `promotion` |
| outra tolerância a módulo raso | `[checks.module_depth.thresholds.<linguagem>]` com `max_interface_ratio` e `min_statements` |

Antes de pedir confirmação, a Forja resume a execução e lista cada modo, limite e promoção que o `forja.toml` mudou em relação aos padrões (veja `..\forja-toml.md`). Para conferir se as ferramentas estão presentes (`lizard`, cobertura de cada linguagem), use `forja doctor`; para instalar o que falta, `forja instalar` (veja `..\comandos.md`).
