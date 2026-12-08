"""Test that scripts/check-lint.sh exits 0 (all app modules compile cleanly)."""
import subprocess
import sys


def test_check_lint_exits_zero():
    result = subprocess.run(
        ["sh", "scripts/check-lint.sh"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"check-lint.sh exited {result.returncode}\n"
        f"stdout: {result.stdout}\n"
        f"stderr: {result.stderr}"
    )
