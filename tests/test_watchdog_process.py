import os
import subprocess
import sys
from pathlib import Path


def test_process_watchdog_scenarios(tmp_path: Path) -> None:
    path = (
        Path(__file__).parents[1] / "experiments/session-33-watchdog-process/process_experiment.py"
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).parents[1])
    subprocess.run(
        [sys.executable, str(path), str(tmp_path / "trace.json")], check=True, timeout=30, env=env
    )
