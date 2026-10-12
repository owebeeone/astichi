"""Existing canonical output cases exercise all marker families via artifacts."""

from __future__ import annotations

from pathlib import Path
import os
import subprocess
import sys

import pytest

from tests.versioned_test_harness import (
    actual_results_dir, data_golden_dir, data_gold_src_dir, discover_golden_cases,
)

ROOT = Path(__file__).resolve().parents[1]
CASES = discover_golden_cases(ROOT)


@pytest.fixture(autouse=True)
def _astichi_lower_engine_matrix(monkeypatch):
    # Own explicit backend pairs; avoid duplicating the global legacy matrix.
    monkeypatch.setenv("ASTICHI_LOWER_ENGINE", "python")


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("producer,consumer", (("python","python"),("python","native-rust"),("native-rust","python"),("native-rust","native-rust")))
@pytest.mark.skipif(sys.version_info[:2] not in ((3, 12), (3, 13), (3, 14)),
                    reason="compiled-template v1 intentionally supports CPython 3.12–3.14 only")
def test_artifact_resources_match_canonical_source(case, producer, consumer):
    actual = actual_results_dir(ROOT, runtime_version=sys.version_info[:2]) / "artifact-goldens" / f"{producer}-to-{consumer}"
    pre, materialized = actual / "pre_materialized" / case, actual / "materialized" / case
    pre.parent.mkdir(parents=True, exist_ok=True)
    materialized.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH="src", ARTIFACT_PRODUCER=producer, ARTIFACT_CONSUMER=consumer)
    result = subprocess.run([sys.executable, "tests/artifact_golden_runner.py",
        str(data_gold_src_dir(ROOT) / case), str(pre), str(materialized)],
        cwd=ROOT, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "first/second-load source fragment calls=0" in result.stdout
    assert "native source parser calls=0" in result.stdout
    # Reuse the original source-mode expectations and fixture validation, rather
    # than create a second artifact-only success oracle.
    assert materialized.read_text() == (data_golden_dir(ROOT, phase="materialized") / case).read_text()
    def normalized(path):
        return "\n".join(line for line in path.read_text().splitlines()
                         if not line.startswith("# astichi-provenance: "))
    assert normalized(pre) == normalized(data_golden_dir(ROOT, phase="pre_materialized") / case)
