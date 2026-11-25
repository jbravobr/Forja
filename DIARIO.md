# Diário de bordo: tarefas a completar

## Fila da dependência nova

Instalar dependência nova nas cinco linguagens que faltam (Python já instala pelo contrato de `checks/dependency_install.py`). Uma tarefa por vez, nesta ordem. Em cada uma o adaptador ganha `only_dependencies_changed`, `install_plan` (o comando da ferramenta) e `lock_files` (a trava do manifesto). Cada uma fecha com `ruff`, `mypy`, a suíte rápida, os testes `slow` da linguagem e a medição antes e depois sem perda (`%LOCALAPPDATA%\forja-fase4\dependencia\tarefa1\medir.ps1` é o medidor de Python).

1. **Go.** Antes, no núcleo: nada é instalado para o manifesto cuja trava a tentativa mexeu (a ferramenta lê a trava antes de o gate de escopo reprovar); e o log do instalador planejado (`PlannedInstaller`) não é sobrescrito quando a sessão é retomada (a numeração recomeça a cada processo). `go.mod`: o agente edita só linhas `require`. Achar por sonda o comando que baixa o módulo e escreve o `go.sum` (`go mod tidy` não serve: tira o `require` que nenhum pacote importa). Pronto com teste `slow` com módulo de verdade: instala, o `go.sum` muda e o build passa; nome inventado e edição fora de `require` não instalam.
2. **Java com Maven.** `pom.xml`: o agente edita só `<dependency>` em `<dependencies>`. Download por `dependency:resolve`, com proxy e certificados. Pronto com o mesmo teste, mais o reator com módulo irmão.
3. **Java com Gradle.** `build.gradle` e `build.gradle.kts`: o agente edita só linha de dependência em notação de texto. Achar por sonda o comando que resolve tudo sem compilar. `gradle.lockfile` atualizado quando o projeto tem. Pronto com o mesmo teste, com e sem trava.
4. **C#.** O agente edita só `PackageReference` e `PackageVersion`. Download por `dotnet restore`; `packages.lock.json` atualizado quando o projeto tem. Pronto com o mesmo teste, com e sem trava.
5. **JavaScript e TypeScript, pelo `npm`.** `package.json`: o agente edita só as seções de dependência, com pacote do registro. A worktree ganha um `node_modules` próprio na primeira dependência nova; `package-lock.json` atualizado quando o projeto tem. Ler antes a documentação que vem com o `npm`. Pronto com o mesmo teste num projeto de JavaScript e num de TypeScript, com o `node_modules` do repositório igual antes e depois e o custo da cópia medido.
6. **Fecho.** Guia (`docs/guia/gates/seguranca-e-dependencias.md`, `docs/guia/ambiente.md`, `docs/guia/gates/README.md`), suíte completa com `slow` e mutação da Forja no diff.

## Suporte por linguagem

- `red_green` reconhecer o erro do próprio teste nas seis linguagens. Hoje só reconhece em Python (`checks/red_green.py`).

## Decididas pelo dono, com mudança em `src`

- **Item 5:** ligar `authorize()`; ligar o `SentPackageStore` (gravar o pacote enviado ao agente); artefato inválido refaz a etapa sozinho.
- **Item 12:** exigir a mutação da função para aprovar a etapa de caracterização: nenhum mutante escolhido da função vivo (`MutationCheck.protects`).
- **Item 6, resto:** lista de permissão de opções por subcomando na fachada de git e `protocol.ext.allow=never`.
- **Item 2, resto:** arquivo de travas com hashes por plataforma para as dependências do wheel do Semgrep e do `cosmic-ray`, instaladas com `--require-hashes`.
- **Item 34:** rodar a própria Forja sobre as 21 funções com CCN acima de 15 (`prepare`, CCN 48, primeiro), o que entrega também o E2E com agente real. A versão fica `0.0.0` até lá.
- **C#:** os quatro frameworks de teste no requisito básico (xUnit, NUnit, MSTest e TUnit). Hoje só o xUnit v2 está provado.
- **Item 30 (CI):** quando houver GitHub.

## Outras

- **Do dono:** descartar o trabalho duplicado no checkout principal (`C:\Users\jbrav\source\forja`, branch `correcoes-p0`): `git restore .` e `git clean -f src/forja/checks/coverage_gate.py tests/checks/test_coverage_gate.py`.
- **Do dono:** commit do contrato da dependência nova, que está sem commit na worktree `mutacao-nova-abordagem` (junto com `CLAUDE.md` e `DIARIO.md`).
- **`test_real_languages` com 4 workers:** achar por que `test_a_repair_goes_through_every_gate_and_is_delivered[csharp-in-svc]` e `test_an_implementer_that_touches_the_frozen_tests_is_sent_back[gradle-in-svc]` reprovam com "A base já não está verde (build does not compile)" na rodada `slow` com `-n 4` e passam sozinhos.
- **Pull request 1:** prova de vida com o Cursor 2026.11 de verdade, para conferir as partes 2 e 3.
- **Discutir com o dono, depois de fechadas as tarefas acima** (pedido dele em 17/11): fechar o laço que a Forja já tem; o agente rodar, antes de entregar, o que o gate vai rodar; um avaliador independente com rubrica, em observação.
