# kognita/paths.py
"""Where Kognita keeps its database and settings.

Running from source, the files stay in the project folder, as before.

In a PyInstaller build, ``__file__`` points into the bundle: a temporary folder
that is deleted when a one-file build exits, or the install folder, which is often
read-only (Program Files). Files written there were lost on restart, so a frozen
build keeps them in the user's data folder instead, next to the logs:
``%APPDATA%\\Kognita`` on Windows, ``~/.local/share/kognita`` elsewhere.
"""

import logging
import os
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def is_frozen() -> bool:
    """True when running from a PyInstaller (or similar) bundle."""
    return bool(getattr(sys, "frozen", False))


def user_data_dir() -> Path:
    """The per-user folder for Kognita's data, created if needed."""
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        folder = base / "Kognita"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
        folder = base / "kognita"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def data_dir() -> Path:
    """Folder for the database and config: the project folder from source, the user folder when frozen."""
    return user_data_dir() if is_frozen() else PROJECT_ROOT


def data_file(name: str) -> Path:
    """Path of a data file. A copy left next to an older build is moved over once."""
    target = data_dir() / name
    if is_frozen() and not target.exists():
        for legacy in (PROJECT_ROOT / name, Path(sys.executable).resolve().parent / name):
            if legacy.exists() and legacy != target:
                try:
                    shutil.copy2(legacy, target)
                    logging.info(f"'{legacy}' kopyalandı -> '{target}'")
                except OSError as e:
                    logging.warning(f"'{legacy}' taşınamadı: {e}")
                break
    return target
