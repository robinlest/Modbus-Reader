"""Einstellungen der App (als JSON in Dokumente\\ModbusReader)."""
from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass

from .paths import settings_file


@dataclass
class Settings:
    # Sprache der Oberfläche: "" = Systemsprache, "de" oder "en"
    language: str = ""
    # Schreiben in Geräte ist standardmäßig gesperrt
    write_enabled: bool = False
    # Optionale KI-Schnittstelle (MCP), standardmäßig aus
    mcp_enabled: bool = False
    mcp_port: int = 8502
    # Modbus-Verbindung
    timeout_s: float = 2.0
    default_poll_s: float = 2.0
    last_subnet: str = ""


_lock = threading.Lock()
_current: Settings | None = None


def load() -> Settings:
    global _current
    with _lock:
        if _current is None:
            s = Settings()
            path = settings_file()
            if path.exists():
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    for k, v in data.items():
                        if hasattr(s, k):
                            setattr(s, k, v)
                except Exception:
                    pass
            _current = s
        return _current


def save(s: Settings) -> None:
    global _current
    with _lock:
        _current = s
        settings_file().write_text(json.dumps(asdict(s), indent=2), encoding="utf-8")
