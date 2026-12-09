# Regras do trabalho na Forja

Mandam sobre qualquer plano ou nota anterior.

A construção da Forja terminou e ela caminha para a V1. O trabalho agora são as melhorias da avaliação técnica de 11/11/2026, feita pelo Fable 5.2 e guardada em [AVALIACAO.md](AVALIACAO.md) (P0 a P4, itens 1 a 40). O `decisions.tsv` conduz esse trabalho: registra as decisões e as tarefas a completar, que são as linhas com `result` igual a `open` que nenhuma linha posterior fechou. Não há mais documento de Especificação.

**O [DIARIO.md](DIARIO.md) está congelado (dono, 25/11/2026).** Ele não recebe mais entradas. Serve de referência para o detalhe e o critério de pronto das tarefas migradas, que a coluna `evidence` do log aponta por linha. O registro segue a seção "Registro de decisões" das regras globais.

1. **Ler o log antes de começar.** As tarefas a completar estão no `decisions.tsv`; o item em si está na `AVALIACAO.md`. Cada execução de trabalho termina com o log atualizado: uma linha fecha a tarefa concluída e uma linha `open` abre a que ficou por fazer.
2. **Referências do dono são seguidas como estão.** Repositórios e bibliografia que o dono indicou não são reinterpretados, não servem de "inspiração" nem são reescritos. Para mutação, por decisão do dono em 16/11/2026: a verdade é o que o Google aplica e descreve em [State of Mutation Testing at Google](https://storage.googleapis.com/gweb-research2023-media/pubtools/4203.pdf) e em [Mutation Testing](https://testing.googleblog.com/2021/04/mutation-testing.html), e a execução é da ferramenta especializada de cada linguagem. O `unclebob/mutator` deixou de ser a referência.
3. **Ler a referência por inteiro antes de implementar.** Nada de construir a partir de leitura parcial.
4. **Não inventar escopo.** Sem calibração extra, validação extra, leitores, formatos ou linguagens que ninguém pediu. Fazer só o que o item da avaliação e o dono pediram.
5. **Não inventar perguntas.** Perguntar só quando a avaliação, o diário e as referências não respondem. Caso contrário, decidir e seguir.
6. **Sem rodeios.** Sem retomar o que já foi decidido, sem listar alternativas que não serão feitas. Menos sessões, menos custo.
7. **Os pilares da Forja valem igual para todas as linguagens, frameworks e sistemas operacionais do requisito básico.** Processo, qualidade, assertividade e usabilidade não mudam de uma linguagem para outra. Cada linguagem, framework e sistema tem particularidades, e é a Forja que as absorve: nenhuma melhoria de gate, de desempenho ou de comportamento é proposta ou entregue só para uma linguagem, nem "por enquanto". Se uma delas não comporta a técnica, o trabalho é achar o equivalente nela antes de entregar para qualquer outra.
8. **Commit, envio ao remoto e ida de uma branch a outra são do dono.** Esta regra manda sobre os playbooks das regras globais: eles param antes do commit.
9. **As decisões do dono que valem e o modo de rodar nesta máquina** estão no diário versionado em `990ad54`. Leia com `git show 990ad54:DIARIO.md`, linhas 29 a 64 e 705 a 745. Elas não se reabrem nem se perguntam de novo.
