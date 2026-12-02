# scenario-id: US-01/SC-2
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
    [
        sys.executable,
        "-c",
        (
            "from app.database import engine, Base; from app import models; "
            "Base.metadata.create_all(bind=engine); "
            "from sqlalchemy import inspect; "
            "ins = inspect(engine); "
            "tables = ins.get_table_names(); "
            "assert 'services' in tables; "
            "assert 'incidents' in tables; "
            "assert 'timeline_entries' in tables; "
            "print('models ok')"
        ),
    ],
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
