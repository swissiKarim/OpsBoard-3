"""Test that scripts/check-health.sh exits 0."""
import subprocess
import sys


def test_check_health_script_exits_zero():
    result = subprocess.run(
        ["sh", "scripts/check-health.sh"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"check-health.sh exited {result.returncode}\n"
        f"stdout: {result.stdout}\n"
        f"stderr: {result.stderr}"
    )
