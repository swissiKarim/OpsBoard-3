# scenario-id: US-01/SC-2
import json
import subprocess
import sys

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
)

print(json.dumps({
    "exit_code": result.returncode,
    "stdout": result.stdout.strip(),
    "stderr": result.stderr.strip(),
}))
