"""A mutant the tests let live goes back to the test author once; what still lives after that is
approved and told in the summary, with what the author said of it."""

from pathlib import Path

import pytest

from forja.core.artifacts.llm_output import NotUseful
from forja.core.artifacts.models import Producer
from forja.core.events import EventLog
from forja.core.gates import CheckRun, Finding, FindingKind, Rejected
from forja.core.gates.effects import decide_effect
from forja.core.states import AttemptState, ExecutionState, Level, StageState, TaskState
from forja.orchestrator.phases import SUMMARY_NAME
from forja.orchestrator.task_cycle import alive_targets
from tests.orchestrator.fakes import (
    ALIVE,
    BLOCKING,
    PASSED,
    STILL_ALIVE,
    UNTESTED,
    ScriptedAgent,
    ScriptedMeasurer,
    ScriptedPlanner,
)
from tests.orchestrator.harness import MemoryWorld

CODE = {"src/a.py": "def f():\n    return 1\n"}
TESTS = {"tests/test_b.py": "def test_b():\n    assert True\n"}
MORE_TESTS = {"tests/test_c.py": "def test_c():\n    assert True\n"}


@pytest.fixture
def world(tmp_path: Path) -> MemoryWorld:
    return MemoryWorld(tmp_path)


def run(
    world: MemoryWorld, measurer: ScriptedMeasurer, author: ScriptedAgent
) -> tuple[ExecutionState, EventLog, ScriptedAgent]:
    implementer = ScriptedAgent(edits=[CODE])
    outcome, log = world.run(
        measurer=measurer,
        agent=implementer,
        agents={Producer.TEST_AUTHOR: author},
        planner=ScriptedPlanner(),
    )
    return outcome.state, log, implementer


def summary(world: MemoryWorld) -> str:
    return (world.run_dir / SUMMARY_NAME).read_text(encoding="utf-8")


def test_a_live_mutant_goes_to_the_test_author_with_the_finding_and_how_to_answer_it(
    world: MemoryWorld,
) -> None:
    author = ScriptedAgent(edits=[TESTS])
    measurer = ScriptedMeasurer(verdicts=(ALIVE, PASSED))

    state, log, implementer = run(world, measurer, author)

    assert state is ExecutionState.DELIVERED
    assert log.state.children_of(Level.STAGE, "t1") == ["t1-s", "t1-t2"]
    assert log.state.state_of(Level.ATTEMPT, "t1-a1") is AttemptState.REJECTED
    assert log.state.state_of(Level.STAGE, "t1-s") is StageState.COMMITTED
    assert log.state.state_of(Level.TASK, "t1") is TaskState.INTEGRATED
    assert len(implementer.seen) == 1  # the implementer is not asked again
    told = author.seen[0].previous_rejection
    assert told is not None
    assert told.startswith("Returned to the test author. The tests run the new code")
    assert "change not noticed (survived): - -> + [src/a.py:2]" in told
    assert '"not_useful"' in told
    # the code the mutant is of is committed for the author to see, and the tests after it
    assert {"src/a.py", "tests/test_b.py"} <= set(world.memory.tip(world.workspace.run_branch).tree)


def test_only_the_attempt_after_the_mutants_were_handed_over_is_judged_as_charged(
    world: MemoryWorld,
) -> None:
    measurer = ScriptedMeasurer(verdicts=(ALIVE, PASSED))
    author = ScriptedAgent(edits=[TESTS])

    _, _, implementer = run(world, measurer, author)

    assert implementer.seen[0].charged is False
    assert author.seen[0].charged is True


def test_a_mutant_that_still_lives_is_approved_and_told_in_the_summary(
    world: MemoryWorld,
) -> None:
    author = ScriptedAgent(edits=[TESTS])

    state, log, _ = run(world, ScriptedMeasurer(verdicts=(ALIVE, STILL_ALIVE)), author)

    assert state is ExecutionState.DELIVERED
    assert log.state.state_of(Level.ATTEMPT, "t1-t2a1") is AttemptState.COMMITTED
    assert log.state.state_of(Level.TASK, "t1") is TaskState.INTEGRATED
    text = summary(world)
    assert "## Mutantes vivos" in text
    assert (
        "- `src/a.py:2` (change not noticed (survived): - -> +); tarefa `t1`, tentativa "
        "`t1-t2a1`. O autor de testes não escreveu teste que o mate nem disse por quê."
    ) in text
    assert text.index("## Tarefas bloqueadas") < text.index("## Mutantes vivos")
    assert text.index("## Mutantes vivos") < text.index("## Diário de bordo")


def test_what_the_test_author_says_of_a_mutant_it_leaves_alive_goes_to_the_summary(
    world: MemoryWorld,
) -> None:
    said = (
        NotUseful(target="src/a.py:2", reason="the sign only shows in a log line"),
        NotUseful(target="src/a.py:9", reason="about a mutant that does not live"),
    )
    author = ScriptedAgent(edits=[TESTS], not_useful=said)

    run(world, ScriptedMeasurer(verdicts=(ALIVE, STILL_ALIVE)), author)

    text = summary(world)
    assert (
        "tentativa `t1-t2a1`. O autor de testes respondeu que não é útil: "
        "the sign only shows in a log line"
    ) in text
    assert "src/a.py:9" not in text


def test_a_reason_of_many_lines_reaches_the_summary_on_one_and_cut(world: MemoryWorld) -> None:
    """The reason is text of the agent: it cannot pass for a heading of the summary."""
    forged = "no test\n\n## Tarefas bloqueadas\n\nNenhuma.\n- `x`\t" + "long " * 200
    author = ScriptedAgent(
        edits=[TESTS], not_useful=(NotUseful(target="src/a.py:2", reason=forged),)
    )

    run(world, ScriptedMeasurer(verdicts=(ALIVE, STILL_ALIVE)), author)

    text = summary(world)
    (line,) = [found for found in text.splitlines() if "não é útil" in found]
    assert "não é útil: no test ## Tarefas bloqueadas Nenhuma. - `x` long long" in line
    assert text.count("\n## Tarefas bloqueadas\n") == 1
    assert len(line.split("não é útil: ")[1]) == 500


def test_without_a_live_mutant_the_summary_has_no_section_for_them(world: MemoryWorld) -> None:
    run(world, ScriptedMeasurer(verdicts=(ALIVE, PASSED)), ScriptedAgent(edits=[TESTS]))

    assert "Mutantes vivos" not in summary(world)


def test_mutants_found_only_by_the_extra_stage_are_handed_to_its_next_attempt(
    world: MemoryWorld,
) -> None:
    """The implementer's lines had no test. The test author covers them, and only then is there
    a mutant to live: that attempt is rejected with the findings, and the next one is the one
    judged as charged."""
    author = ScriptedAgent(edits=[TESTS, MORE_TESTS])
    measurer = ScriptedMeasurer(verdicts=(UNTESTED, ALIVE, STILL_ALIVE))

    state, log, _ = run(world, measurer, author)

    assert state is ExecutionState.DELIVERED
    assert log.state.children_of(Level.ATTEMPT, "t1-t2") == ["t1-t2a1", "t1-t2a2"]
    assert log.state.state_of(Level.ATTEMPT, "t1-t2a1") is AttemptState.REJECTED
    assert log.state.state_of(Level.ATTEMPT, "t1-t2a2") is AttemptState.COMMITTED
    assert [seen.charged for seen in author.seen] == [False, True]
    first, second = (seen.previous_rejection or "" for seen in author.seen)
    assert first.startswith("Returned to the test author: the new code has lines no test runs")
    assert second.startswith("The tests run the new code and do not notice")
    assert "[src/a.py:2]" in second
    assert "`t1-t2a2`" in summary(world)


def test_a_live_mutant_found_with_something_else_is_not_sent_to_the_test_author() -> None:
    kinds = (FindingKind.LIVE_MUTANT, FindingKind.UNTESTED_LINE)
    findings = tuple(Finding(message="m", target=f"a.py:{n}", kind=k) for n, k in enumerate(kinds))
    mixed = Rejected(findings=findings)
    alone = Rejected(findings=findings[:1])
    approved = STILL_ALIVE.runs[0]

    def targets(result: Rejected) -> list[str]:
        return alive_targets(
            CheckRun("mutation", 7, BLOCKING, result, decide_effect(BLOCKING, result))
        )

    assert targets(mixed) == []
    assert targets(alone) == ["a.py:0"]
    assert alive_targets(approved) == []
