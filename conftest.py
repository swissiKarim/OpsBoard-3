"""Root conftest — ensure runtime dependencies are available before tests run."""
import subprocess
import sys
from pathlib import Path


def pytest_configure(config):
    """Install requirements before the test session starts."""
    req = Path(__file__).parent / "requirements.txt"
    if req.exists():
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(req), "-q", "--break-system-packages"],
            check=False,
        )
