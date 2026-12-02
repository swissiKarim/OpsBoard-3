"""Root conftest — install runtime deps into .deps/ before test collection."""
import importlib
import subprocess
import sys
from pathlib import Path

_DEPS_DIR = Path(__file__).parent / ".deps"


def _install_requirements():
    req = Path(__file__).parent / "requirements.txt"
    if not req.exists():
        return

    # Always ensure .deps is on sys.path first
    deps_str = str(_DEPS_DIR)
    if deps_str not in sys.path:
        sys.path.insert(0, deps_str)

    # Check if fastapi is already importable (either system or .deps)
    try:
        import fastapi  # noqa: F401
        return
    except ImportError:
        pass

    # Install into .deps/ — always works regardless of system pip policy
    _DEPS_DIR.mkdir(exist_ok=True)
    subprocess.run(
        [
            sys.executable, "-m", "pip", "install",
            "-r", str(req),
            "--target", deps_str,
            "-q",
        ],
        check=False,
    )
    importlib.invalidate_caches()


_install_requirements()
