"""The gate must never exit 0 after a step failed. A fake `uv` stands in for every step."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

CHECK = Path(__file__).resolve().parent.parent / "tools" / "check"
STEPS = [
    "sync --locked",
    "ruff format --check",
    "ruff check",
    "mypy",
    "install_cookcli.py",
    "pytest",
]
FAKE_UV = """#!/bin/sh
echo "$*" >> "$UV_LOG"
case "$*" in *"$FAIL_ON"*) exit 1 ;; esac
"""


def run_check(tmp_path: Path, *args: str, fail_on: str = "nothing") -> tuple[int, str]:
    """Run the gate from outside the repo; return its exit status and the fake's call log."""
    uv = tmp_path / "uv"
    uv.write_text(FAKE_UV)
    uv.chmod(0o755)
    log = tmp_path / "log"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "UV_LOG": str(log),
        "FAIL_ON": fail_on,
    }
    result = subprocess.run([CHECK, *args], cwd=tmp_path, env=env, check=False)
    return result.returncode, log.read_text()


@pytest.mark.parametrize(
    "args", [[], ["--smoke"], ["--offline"], ["--smoke", "--offline"]]
)
def test_runs_every_step(tmp_path: Path, args: list[str]) -> None:
    status, log = run_check(tmp_path, *args)
    assert status == 0
    assert all(step in log for step in STEPS)
    assert ("install_cookcli.py --offline" in log) == ("--offline" in args)


@pytest.mark.parametrize("step", STEPS)
def test_failing_step_fails_the_gate(tmp_path: Path, step: str) -> None:
    status, _ = run_check(tmp_path, fail_on=step)
    assert status != 0


def test_missing_uv_fails_the_gate(tmp_path: Path) -> None:
    for tool in ("bash", "dirname"):
        found = shutil.which(tool)
        assert found
        (tmp_path / tool).symlink_to(found)
    result = subprocess.run(
        [CHECK],
        env={"PATH": str(tmp_path)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "uv is not installed" in result.stderr
