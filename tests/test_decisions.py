from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from shutil import copy

import pytest

from quantlab.research.decisions import Decision, append_decision, history

DEMO = Path("presentation/fixtures/results")


def decision(kind="archive", **kwargs):
    return Decision(
        hypothesis="demo_momentum",
        runId="00000000-0000-0000-0000-000000000004",
        version=1,
        previous=0,
        author="Researcher",
        at=datetime.now(UTC),
        kind=kind,
        reason=kwargs.pop("reason", "Sample too short"),
        **kwargs,
    )


@pytest.mark.parametrize("kind", ["archive", "paper_candidate", "data_review"])
def test_simple_decision(kind):
    assert decision(kind).kind == kind


def test_decision_requirements():
    for kind in ("research_further", "monitor"):
        with pytest.raises(ValueError):
            decision(kind)
    with pytest.raises(ValueError):
        decision(reason="  ")
    assert decision("monitor", condition="One more year").condition
    assert decision("research_further", idea="demo_pairs").idea


def test_single_writer_and_references(tmp_path):
    copy(DEMO / "hypotheses.parquet", tmp_path)
    folder = tmp_path / "demo_momentum"
    folder.mkdir()
    copy(DEMO / folder.name / "run.parquet", folder)
    entry = decision()
    append_decision(tmp_path, entry, check=True)
    with pytest.raises(ValueError, match="Unknown"):
        append_decision(tmp_path, decision("research_further", idea="absent"))
    with pytest.raises(ValueError, match="reference"):
        append_decision(tmp_path, entry.model_copy(update={"runId": "old"}))
    assert history(tmp_path, folder.name) == []
    with ThreadPoolExecutor(2) as pool:
        writes = [pool.submit(append_decision, tmp_path, entry) for _ in range(2)]
    assert sum(isinstance(w.exception(), ValueError) for w in writes) == 1
    assert history(tmp_path, folder.name) == [entry]
    with pytest.raises(ValueError, match="Version conflict"):
        append_decision(tmp_path, entry)
