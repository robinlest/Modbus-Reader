"""Speicherorte der App."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def data_root() -> Path:
    """Benutzerdaten: Dokumente\\ModbusReader (Projekte, eigene Profile, Einstellungen)."""
    override = os.environ.get("MODBUS_READER_HOME")
    if override:
        root = Path(override)
    else:
        root = Path.home() / "Documents" / "ModbusReader"
    root.mkdir(parents=True, exist_ok=True)
    return root


def projects_dir() -> Path:
    p = data_root() / "Projekte"
    p.mkdir(parents=True, exist_ok=True)
    return p


def user_profiles_dir() -> Path:
    p = data_root() / "Profile"
    p.mkdir(parents=True, exist_ok=True)
    return p


def builtin_profiles_dir() -> Path:
    """Mitgelieferte Profile (auch in der gepackten .exe)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "profiles"


def asset(name: str) -> Path:
    """Dateien aus dem Ordner 'assets' (z.B. Icon), auch in der gepackten .exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "assets" / name


def settings_file() -> Path:
    return data_root() / "einstellungen.json"
