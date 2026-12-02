# scenario-id: US-01/SC-3
import json
import os
import subprocess
import sys
from pathlib import Path

# Ensure .deps is on PYTHONPATH for the subprocess
root = Path(__file__).resolve().parents[4]
deps = str(root / ".deps")
env = os.environ.copy()
python_path = env.get("PYTHONPATH", "")
env["PYTHONPATH"] = f"{deps}:{python_path}" if python_path else deps

result = subprocess.run(
    [sys.executable, "-m", "pytest", "--tb=short", "-q"],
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
