# Instalação

Esta página diz como instalar a Forja, como ela instala as ferramentas externas de que depende, o que fica por sua conta, e como atualizar e remover. Os comandos estão em [comandos.md](comandos.md); as pastas e variáveis, em [ambiente.md](ambiente.md).

## O que precisa existir antes

| Item | Quem instala | Observação |
| --- | --- | --- |
| Python 3.12 ou mais | você (ou o `uv`, que baixa o Python que o pacote exige) | o pacote declara `requires-python >= 3.12` |
| `uv` (ou `pipx`) | você | instala o comando `forja` num ambiente isolado |
| `git` | você | a Forja não instala o git; `forja doctor` verifica |
| CLI do agente (por exemplo `claude`, `codex`, `cursor`, `grok`) | você | a Forja não instala a CLI nem faz o login; veja [clis.md](clis.md) |
| Rede | | necessária só na instalação das ferramentas e na instalação da própria Forja |

## Plataformas

| Plataforma | `forja instalar` | O resto |
| --- | --- | --- |
| Windows x64 | instala as ferramentas | suportado |
| Linux x64 | instala as ferramentas | não suportado: a Forja não é testada no Linux |
| macOS, ou Windows e Linux de outra arquitetura (por exemplo ARM) | não instala nada | `forja doctor` funciona; as ferramentas ficam por sua conta |

O manifesto da Forja traz arquivos para `windows-x64` e `linux-x64`, e só para eles. Em qualquer outra plataforma, `forja instalar` imprime `Nesta plataforma a Forja não instala ferramentas (...)` e sai com código `2`. Quem roda só `forja` nessa plataforma não recebe a oferta de instalação: a Forja segue sem instalar. Nesse caso, instale gitleaks, osv-scanner, jscpd, Semgrep e as ferramentas das suas linguagens pelos meios de cada uma, de modo que fiquem no `PATH`; `forja doctor` diz o que falta e onde buscar.

## Instalar a Forja

O pacote se chama `forja` e declara o comando `forja`. A forma de instalação descrita aqui parte de uma cópia do repositório:

```bash
# Na pasta da cópia do repositório da Forja.
uv tool install .
```

```bash
# Alternativa com pipx.
pipx install .
```

O comando `forja` passa a existir no diretório de executáveis do `uv` (ou do `pipx`). Se o shell não o achar, rode `uv tool update-shell` e abra um terminal novo. Para conferir:

```bash
forja --help      # lista os comandos
forja doctor      # verifica o ambiente (veja abaixo)
```

O pacote traz consigo as bibliotecas Python que usa, entre elas `ruff` e `lizard`; esses dois não precisam de instalação à parte. O `forja doctor` os lista como `(vem com a Forja)`.

## Verificar o ambiente: `forja doctor`

```bash
# Dentro do repositório que a Forja vai tratar.
forja doctor
forja doctor --cli codex                    # prova a CLI codex em vez da padrão
forja doctor --semgrep-config regras/       # inclui o Semgrep na verificação
```

O `doctor` só lê e diz o que falta; não instala nada. Cada item sai numa linha:

```text
[ok ] git: git no PATH
[FALTA] gitleaks: gitleaks ausente
        -> rode `forja instalar` ou instale seguindo https://github.com/gitleaks/gitleaks (as instruções de instalação estão no README)
```

- `[ok ]` indica item presente. `[FALTA]` indica item ausente, e a linha seguinte, com `->`, diz o que fazer.
- Quando a ferramenta foi encontrada na pasta de ferramentas da Forja, o detalhe diz `instalado pela Forja` e mostra o caminho; quando veio do sistema, diz `no PATH`.
- Sempre aparecem: `git`, `ruff`, `lizard`, `gitleaks`, `jscpd`, `disco` (espaço livre) e a CLI do agente. Esta última passa por uma prova de vida: a Forja pede à CLI uma tarefa pequena de teste, então a CLI precisa estar instalada e com login feito.
- Dentro de um repositório entram também `repositório limpo` e, conforme as linguagens detectadas, `pytest no repositório` e `mypy` (Python), `go` e `golangci-lint`, `node` com `prettier` e `eslint`, `dotnet`, `java` com `maven` ou `gradle`, mais `google-java-format` e `pmd`. O `semgrep` entra com `--semgrep-config` ou quando o repositório tem `.semgrep.yml` ou `.semgrep/`.
- `mypy`, `golangci-lint`, `prettier`, `eslint`, `google-java-format`, `pmd` e as CLIs de agente além da escolhida são opcionais: aparecem, mas não contam para o resultado. Sem o `golangci-lint`, o `lint` de um projeto Go fica inconclusivo, e com a política padrão a tarefa para (veja `gates/tipos.md`). O mesmo acontece num projeto Java que não declara formatador ou linter, sem o `google-java-format` ou sem o `pmd`, e num projeto JavaScript ou TypeScript que não depende do Prettier ou do ESLint, sem os da Forja.
- `prettier` e `eslint`, no `doctor`, são só os que a Forja instala. Um `prettier` ou `eslint` instalado para todos os projetos (`npm install -g`) não conta: é um lançador, sem as regras que acompanham o da Forja. O projeto que depende deles não precisa de nenhum dos dois.
- A saída termina em `Tudo pronto.` ou em `N item(ns) a resolver.`

![Verificação do ambiente no terminal](imagens/terminal-doctor.png)

Verificação do ambiente num repositório limpo (`forja doctor`).

Código de saída: `0` se nenhum item obrigatório falta; `1` caso contrário. Detalhes e um exemplo completo em [comandos.md](comandos.md).

## Instalar as ferramentas: `forja instalar`

```bash
# Dentro do repositório alvo: as ferramentas das linguagens dele entram junto.
forja instalar
```

O comando instala o que falta e mostra o andamento de cada ferramenta (nome, para que serve, versão, origem, tamanho e etapa), com um resumo no fim. Ele não tem argumentos próprios.

![Ajuda de forja instalar no terminal](imagens/terminal-instalar-ajuda.png)

Ajuda do comando de instalação (`forja instalar --help`).

### O que é instalado

A versão de cada ferramenta é a do manifesto que acompanha a sua versão da Forja. O manifesto também fixa, por plataforma, a URL de origem, o tamanho e o checksum.

Para toda execução:

| Ferramenta | Para que serve | Formato do download |
| --- | --- | --- |
| `gitleaks` | segredos no código e no histórico | arquivo compactado |
| `osv-scanner` | vulnerabilidades conhecidas nas dependências | executável único |
| `jscpd` | código duplicado | arquivo compactado |
| `semgrep` | análise estática de segurança (SAST) | pacote Python (wheel) em ambiente virtual próprio |

Por linguagem, só quando ela é detectada no repositório:

| Linguagem | Ferramentas |
| --- | --- |
| Python | `mypy` e `cosmic-ray` (o cosmic-ray, que faz o teste de mutação). Cada um é um pacote Python num ambiente virtual próprio |
| Go | `go`, `golangci-lint` |
| JavaScript e TypeScript | `node`; `stryker-js` (o StrykerJS com os executores de Vitest e de Jest, que faz o teste de mutação); `prettier` e `eslint`, o formato e o lint do projeto que não depende deles. Os três são pacotes do npm, cada um numa pasta própria |
| C# | `dotnet-sdk` (o SDK do .NET 10) e `stryker-net` (o Stryker.NET, que faz o teste de mutação; um pacote NuGet que o `dotnet` executa e que pede o runtime do .NET 10) |
| Java | `jdk` (Temurin), `maven` se o repositório usa Maven, `gradle` se usa Gradle, `google-java-format` (executável único) e `pmd`, o formato e o lint do projeto que não declara os seus; `pit` (o PIT com o plugin dele para o JUnit 5, seis arquivos `.jar`), que faz o teste de mutação |

Regras:

- Uma ferramenta que já está no `PATH` vale e não é instalada de novo.
- Uma ferramenta já instalada por inteiro pela Forja, na versão do manifesto, também não é baixada de novo. Rodar `forja instalar` outra vez é seguro e, com tudo no lugar, imprime `Nada a instalar: as ferramentas da Forja já estão no lugar.` e sai com `0`.
- As ferramentas são instaladas uma depois da outra. Se uma falha, a Forja tenta as seguintes. A mensagem de falha diz `rode forja instalar de novo; se persistir, instale <ferramenta> à mão`.
- Código de saída: `0` se todas ficaram no lugar; `1` se alguma falhou; `2` em plataforma sem suporte.

### Verificação de integridade

Cada arquivo baixado tem o tamanho e o checksum (SHA-256 ou SHA-512, conforme a ferramenta) conferidos contra o manifesto antes de ser aberto. O download é interrompido se a origem anuncia ou envia mais bytes que o tamanho do manifesto. Arquivos compactados que tentam escrever fora da pasta de destino são recusados.

Uma ferramenta fica instalada por inteiro ou não fica: o marcador `.forja-installed` é gravado por último, e uma falha em qualquer etapa remove o que foi feito. Não sobra instalação pela metade.

Exceção a observar: `semgrep`, `mypy` e `cosmic-ray` vêm como pacotes Python. A Forja confere o checksum do pacote principal, mas o `pip` que o instala resolve as dependências dele sem checksum do manifesto. Essa instalação cria um ambiente virtual com o Python que roda a Forja e precisa de acesso ao índice de pacotes (PyPI, ou o índice que o seu ambiente configurar para o `pip`). O `cosmic-ray` traz 27 pacotes dessa forma, e um deles (`yattag`) é construído a partir do código-fonte na instalação.

O `stryker-js`, o `prettier` e o `eslint` vêm como pacotes do npm, e aqui todos são conferidos. A Forja traz um arquivo de travas (`package-lock.json`) com o endereço e o checksum SHA-512 de cada um dos pacotes, e instala com `npm ci --ignore-scripts`: o npm instala só o que o arquivo de travas diz, confere cada pacote contra o checksum dele e não roda script de instalação de nenhum. Antes disso a Forja baixa o pacote principal, confere o tamanho e o checksum dele contra o manifesto, e confere que o arquivo de travas aponta para esse mesmo pacote com esse mesmo checksum. O `npm` usado é o do `node` que a Forja instalou ou, sem ele, o do `PATH`; a instalação precisa de acesso ao registro do npm. O que a Forja traz para cada uma dessas ferramentas (o arquivo de travas e, no `eslint`, as regras) entra no marcador da instalação: quando uma versão nova da Forja muda algum desses arquivos, a ferramenta é instalada de novo.

O `pit` vem como arquivos `.jar` do Maven Central, e todos são conferidos. O manifesto traz o `.jar` da linha de comando do PIT. A Forja traz também uma lista (`jars.json`) com o endereço, o tamanho e o checksum SHA-256 de cada um dos outros cinco: o PIT, o plugin do JUnit 5 e as duas bibliotecas Apache Commons que o relatório dele usa. Ela mesma baixa cada um, sem o Maven e sem o Gradle, e só o põe na pasta depois de conferir. O Maven Central publica o SHA-256 dos arquivos do PIT; dos dois da Apache Commons publica só o SHA-1, e o SHA-256 da lista foi tirado dos arquivos cujo SHA-1 conferiu com o de lá. A lista entra no marcador da instalação, como o arquivo de travas do npm.

O `stryker-net` vem como um pacote do NuGet (`.nupkg`), conferido por tamanho e checksum SHA-512 contra o manifesto. A Forja mesma o abre na pasta dela, sem `dotnet tool install`, e o `dotnet` do `PATH` executa o que está lá. Esse `dotnet` precisa ter o runtime do .NET 10: o `dotnet-sdk` que a Forja instala tem. Com um `dotnet` seu, mais antigo e sem esse runtime, o Stryker.NET não inicia e o gate de mutação fica inconclusivo em projeto C#.

### Onde ficam

Em `<pasta de dados da Forja>\tools\<ferramenta>\<versão>\`. A pasta de dados é `FORJA_HOME`, se definida; senão `%LOCALAPPDATA%\forja` no Windows e `~/.local/share/forja` no Linux.

```bash
# Instala as ferramentas num disco com espaço.
export FORJA_HOME=/d/forja-dados
forja instalar
```

Nada é instalado fora dessa pasta, não é preciso administrador e o `PATH` do sistema não muda. A Forja põe a pasta de cada ferramenta na frente do `PATH` dos processos que ela mesma lança. A exceção são `semgrep`, `mypy` e `cosmic-ray`: a pasta deles entra no fim do `PATH`, para o `python` do ambiente virtual não esconder o do seu projeto.

### Instalação durante uma execução

Quem roda só `forja` (ou um verbo, como `forja refatorar`) vê, antes da confirmação, a linha `Faltam ferramentas: <nome> <versão>, .... Instalação em <pasta>.`. Confirmar a execução confirma também a instalação. Se a instalação falha, a execução não começa.

Sem terminal (CI) ou com `--config`, a Forja não instala por conta própria. Ela instala só se o `execucao.toml` tiver `instalar_ferramentas = true`; sem isso, avisa e segue sem instalar. Veja [execucao-toml.md](execucao-toml.md).

## O que continua por sua conta

- **git**, **a CLI do agente** e o **login** dela.
- Em Windows e Linux x64, as ferramentas de linguagem que a Forja instala (`go`, `node`, `dotnet-sdk`, `jdk`, `maven`, `gradle`) são opcionais: você pode usar as suas, desde que estejam no `PATH`. `golangci-lint`, `mypy`, `google-java-format` e `pmd` também. O `stryker-js`, o `prettier`, o `eslint`, o `pit`, o `stryker-net` e o `cosmic-ray` são a exceção: a Forja só usa o que ela mesma instalou, na versão do manifesto, e um `stryker`, um `prettier`, um `eslint`, um PIT, um `dotnet-stryker` ou um `cosmic-ray` seu não é usado.
- Em outras plataformas, todas as ferramentas externas: gitleaks, osv-scanner, jscpd, Semgrep, mais `go`, `node`, `dotnet`, JDK e Maven ou Gradle conforme as linguagens dos seus repositórios.
- O ambiente do projeto alvo: o `pytest` precisa importar no Python do repositório (`forja doctor` confere), e as dependências de teste de cada linguagem são do projeto.
- Em repositório Java com `gradlew`, o `doctor` usa o wrapper do repositório e não pede o `gradle`.

## Atualizar

A Forja, a partir de uma cópia atualizada do repositório:

```bash
git pull                              # traz o código novo
uv tool install --reinstall .         # reinstala o comando forja
```

As ferramentas externas têm versão fixada no manifesto da Forja. Uma versão nova da Forja pode trazer versões novas delas; `forja instalar` instala as novas ao lado das antigas, e nada é apagado.

## Remover

A Forja não apaga nada por conta própria.

```bash
uv tool uninstall forja       # remove o comando forja (com pipx: pipx uninstall forja)
```

Para remover o que ela guardou, apague as pastas à mão:

| Pasta | Conteúdo |
| --- | --- |
| `<pasta de dados>\tools` | só as ferramentas instaladas por `forja instalar` |
| `<pasta de dados>` inteira | também execuções, travas e relatórios |
| `<pasta do perfil>` (`FORJA_CONFIG_HOME`) | `config.toml` e o cache das provas de vida |

As pastas padrão e as variáveis que as mudam estão em [ambiente.md](ambiente.md). As branches e os arquivos que a Forja criou nos seus repositórios (`forja-run/<id>`, `docs\mudancas\`) ficam; remova-os com o git, se quiser.
