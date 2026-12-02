"""Root conftest — ensure runtime dependencies are available before tests run."""
import subprocess
import sys
from pathlib import Path


def pytest_configure(config):
    """Install requirements before the test session starts (collection phase)."""
    req = Path(__file__).parent / "requirements.txt"
    if not req.exists():
        return

    # Try normal install first, fall back to --break-system-packages
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(req), "-q"],
        capture_output=True,
    )
    if result.returncode != 0:
        subprocess.run(
            [
                sys.executable, "-m", "pip", "install",
                "-r", str(req), "-q",
                "--break-system-packages",
            ],
            check=False,
        )
