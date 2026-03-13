"""Auto-redirect Python invocations in this project to the local .venv.

This file is imported automatically by Python's site initialization when
running from this project directory. It ensures commands like:
  python.exe -m pip install -r requirements.txt
  python.exe main.py
use .venv\Scripts\python.exe even if global Python appears first in PATH.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


_REDIRECT_GUARD = "RT_DD_VENV_REDIRECTED"


def _should_redirect(current_exe: Path, venv_exe: Path) -> bool:
    if os.environ.get(_REDIRECT_GUARD) == "1":
        return False
    if not venv_exe.exists():
        return False
    try:
        if current_exe.resolve() == venv_exe.resolve():
            return False
    except OSError:
        pass
    return True


def _redirect_to_venv() -> None:
    project_root = Path(__file__).resolve().parent
    venv_exe = project_root / ".venv" / "Scripts" / "python.exe"
    current_exe = Path(sys.executable)

    if not _should_redirect(current_exe, venv_exe):
        return

    os.environ[_REDIRECT_GUARD] = "1"
    os.execv(str(venv_exe), [str(venv_exe), *sys.argv])


_redirect_to_venv()
