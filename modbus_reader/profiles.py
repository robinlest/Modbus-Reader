"""Geräteprofile: welche Register-Adresse welchen Wert enthält.

Ein Profil ist eine JSON-Datei. Mitgelieferte Profile liegen im Ordner
``profiles`` der App, eigene in ``Dokumente\\ModbusReader\\Profile``.
Ein eigenes Profil mit gleichem Dateinamen ersetzt das mitgelieferte.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .decode import TYPE_SIZES, register_count
from .paths import builtin_profiles_dir, user_profiles_dir

TABLES = {
    "holding": "Holding-Register (4xxxx, lesen/schreiben)",
    "input": "Input-Register (3xxxx, nur lesen)",
    "coil": "Coils (0xxxx, Bit lesen/schreiben)",
    "discrete": "Discrete Inputs (1xxxx, Bit nur lesen)",
}


@dataclass
class Point:
    name: str
    address: int
    table: str = "holding"
    type: str = "uint16"
    count: int | None = None          # nur für Text (Anzahl Register)
    scale: float = 1.0                # Faktor, z.B. 0.1
    offset: float = 0.0
    unit: str = ""
    word_order: str = "big"           # big = ABCD (Standard), little = CDAB
    byte_order: str = "big"
    description: str = ""
    writable: bool = False

    def reg_count(self) -> int:
        if self.table in ("coil", "discrete"):
            return 1
        return register_count(self.type, self.count)

    @classmethod
    def from_dict(cls, d: dict) -> "Point":
        if "name" not in d or "address" not in d:
            raise ValueError("Jeder Datenpunkt braucht 'name' und 'address'.")
        p = cls(name=str(d["name"]), address=int(d["address"]))
        for k in ("table", "type", "unit", "word_order", "byte_order", "description"):
            if k in d and d[k] is not None:
                setattr(p, k, str(d[k]))
        if d.get("count") is not None:
            p.count = int(d["count"])
        if d.get("scale") is not None:
            p.scale = float(d["scale"])
        if d.get("offset") is not None:
            p.offset = float(d["offset"])
        p.writable = bool(d.get("writable", False))
        if p.table not in TABLES:
            raise ValueError(f"Unbekannte Tabelle '{p.table}' bei '{p.name}'.")
        if p.type not in TYPE_SIZES:
            raise ValueError(f"Unbekannter Datentyp '{p.type}' bei '{p.name}'.")
        if p.word_order not in ("big", "little") or p.byte_order not in ("big", "little"):
            raise ValueError(f"word_order/byte_order muss 'big' oder 'little' sein ('{p.name}').")
        return p

    def to_dict(self) -> dict:
        d = asdict(self)
        if d["count"] is None:
            d.pop("count")
        return d


@dataclass
class Profile:
    name: str
    manufacturer: str = ""
    model: str = ""
    notes: str = ""
    # Wird von jeder Adresse abgezogen. Steht im Handbuch z.B. "40001" für
    # das erste Holding-Register, trägt man hier 40001 ein (oder 1 bei
    # 1-basierter Zählung). Bei Protokoll-Adressen (0-basiert): 0.
    address_offset: int = 0
    default_port: int = 502
    default_unit_id: int = 1
    points: list[Point] = field(default_factory=list)
    file_name: str = ""               # nicht gespeichert
    builtin: bool = False             # nicht gespeichert

    def protocol_address(self, p: Point) -> int:
        return p.address - self.address_offset

    @classmethod
    def from_dict(cls, d: dict, file_name: str = "") -> "Profile":
        prof = cls(name=str(d.get("name") or file_name or "Unbenannt"))
        prof.manufacturer = str(d.get("manufacturer", ""))
        prof.model = str(d.get("model", ""))
        prof.notes = str(d.get("notes", ""))
        prof.address_offset = int(d.get("address_offset", 0))
        prof.default_port = int(d.get("default_port", 502))
        prof.default_unit_id = int(d.get("default_unit_id", 1))
        prof.points = [Point.from_dict(p) for p in d.get("points", [])]
        names = [p.name for p in prof.points]
        dup = {n for n in names if names.count(n) > 1}
        if dup:
            raise ValueError(f"Doppelte Namen im Profil: {', '.join(sorted(dup))}")
        prof.file_name = file_name
        return prof

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "manufacturer": self.manufacturer,
            "model": self.model,
            "notes": self.notes,
            "address_offset": self.address_offset,
            "default_port": self.default_port,
            "default_unit_id": self.default_unit_id,
            "points": [p.to_dict() for p in self.points],
        }


def safe_file_name(name: str) -> str:
    base = re.sub(r"[^A-Za-z0-9ÄÖÜäöüß_\-. ]+", "_", name).strip().replace(" ", "_")
    base = base or "Profil"
    return base if base.lower().endswith(".json") else base + ".json"


def list_profiles() -> list[Profile]:
    found: dict[str, Profile] = {}
    for folder, builtin in ((builtin_profiles_dir(), True), (user_profiles_dir(), False)):
        if not folder.exists():
            continue
        for f in sorted(folder.glob("*.json")):
            try:
                prof = Profile.from_dict(json.loads(f.read_text(encoding="utf-8")), f.name)
            except Exception:
                continue
            prof.builtin = builtin
            found[f.name] = prof
    return sorted(found.values(), key=lambda p: p.name.lower())


def load_profile(file_name: str) -> Profile:
    for folder, builtin in ((user_profiles_dir(), False), (builtin_profiles_dir(), True)):
        f = folder / file_name
        if f.exists():
            prof = Profile.from_dict(json.loads(f.read_text(encoding="utf-8")), f.name)
            prof.builtin = builtin
            return prof
    raise FileNotFoundError(f"Profil '{file_name}' nicht gefunden.")


def save_profile(prof: Profile, file_name: str | None = None) -> str:
    """Speichert ein Profil im Benutzerordner und gibt den Dateinamen zurück."""
    fname = safe_file_name(file_name or prof.file_name or prof.name)
    path: Path = user_profiles_dir() / fname
    path.write_text(json.dumps(prof.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    prof.file_name = fname
    prof.builtin = False
    return fname


def delete_profile(file_name: str) -> None:
    path = user_profiles_dir() / file_name
    if path.exists():
        path.unlink()
