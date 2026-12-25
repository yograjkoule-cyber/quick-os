"""Where Quick OS keeps its files.

Everything is saved in a "QuickOS_Data" folder right next to QuickOS.exe
(or next to main.py when running from source). That way your notes travel
with the USB pendrive. If that folder can't be written to (for example a
read-only drive), we fall back to %APPDATA%\\QuickOS on the current PC.
"""

import json
import os
import sys
from pathlib import Path

_data_dir = None


def app_dir() -> Path:
    if getattr(sys, "frozen", False):  # running as QuickOS.exe
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _is_writable(folder: Path) -> bool:
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def data_dir() -> Path:
    global _data_dir
    if _data_dir is None:
        override = os.environ.get("QUICKOS_DATA")   # used by the automatic tests
        folder = Path(override) if override else app_dir() / "QuickOS_Data"
        if not _is_writable(folder):
            folder = Path(os.environ.get("APPDATA", str(Path.home()))) / "QuickOS"
            folder.mkdir(parents=True, exist_ok=True)
        _data_dir = folder
    return _data_dir


def documents_dir() -> Path:
    folder = data_dir() / "Documents"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def apps_dir() -> Path:
    """Portable external apps folder right next to QuickOS.exe (or main.py)."""
    folder = app_dir() / "QuickOS_Apps"
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        folder = data_dir() / "Apps"
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def to_rel(path: Path) -> str:
    """Store paths relative to the data folder, so they still work if the
    pendrive gets a different drive letter on another PC."""
    try:
        return Path(path).resolve().relative_to(data_dir().resolve()).as_posix()
    except ValueError:
        return str(path)


def from_rel(text: str) -> Path:
    p = Path(text)
    return p if p.is_absolute() else data_dir() / p


def unique_path(path: Path) -> Path:
    """'Note.txt' -> 'Note (2).txt' if 'Note.txt' already exists."""
    if not path.exists():
        return path
    n = 2
    while True:
        candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def _settings_file() -> Path:
    return data_dir() / "settings.json"


def load_settings() -> dict:
    try:
        return json.loads(_settings_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(settings: dict) -> None:
    try:
        tmp = _settings_file().with_suffix(".tmp")
        tmp.write_text(json.dumps(settings, indent=2), encoding="utf-8")
        os.replace(tmp, _settings_file())
    except OSError:
        pass
