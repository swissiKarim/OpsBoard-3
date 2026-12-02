# scenario-id: US-14/SC-5
"""SC-5: Running seed command twice exits 0 without duplicating data."""
import json
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[4]
deps = str(root / ".deps")
env = os.environ.copy()
python_path = env.get("PYTHONPATH", "")
env["PYTHONPATH"] = f"{deps}:{python_path}" if python_path else deps

# First run
subprocess.run(
    [sys.executable, "-m", "app.seed"],
    check=False,
    capture_output=True,
    text=True,
    env=env,
    cwd=str(root),
)

# Second run — must also exit 0
result = subprocess.run(
    [sys.executable, "-m", "app.seed"],
    check=False,
    capture_output=True,
    text=True,
    env=env,
    cwd=str(root),
)

print(json.dumps({
    "exit_code": result.returncode,
    "stdout": result.stdout.strip(),
    "stderr": result.stderr.strip(),
}))
