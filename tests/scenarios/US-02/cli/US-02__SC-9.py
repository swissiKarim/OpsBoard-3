# scenario-id: US-02/SC-9
"""SC-9: AC-6 — Unit tests for BR-01 through BR-04 pass with pytest."""
import json
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/test_business_rules.py", "-q", "--tb=short"],
    capture_output=True,
    text=True,
)

print(json.dumps({
    "exit_code": result.returncode,
    "stdout": result.stdout[-2000:] if result.stdout else "",
    "stderr": result.stderr[-500:] if result.stderr else "",
}))
