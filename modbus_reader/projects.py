"""Projekte (z.B. pro Kunde/Baustelle) mit ihren Geräten.

Jedes Projekt ist ein Ordner in Dokumente\\ModbusReader\\Projekte mit
``projekt.json`` und ``aufzeichnungen.sqlite``.
"""
from __future__ import annotations

import json
import re
import shutil
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .paths import projects_dir


@dataclass
class Device:
    name: str
    host: str
    port: int = 502
    unit_id: int = 1
    profile: str = ""        # Dateiname des Profils
    notes: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])


@dataclass
class Project:
    name: str
    customer: str = ""
    notes: str = ""
    devices: list[Device] = field(default_factory=list)
    folder: str = ""          # Ordnername, nicht gespeichert

    @property
    def path(self) -> Path:
        return projects_dir() / self.folder

    @property
    def recordings_db(self) -> Path:
        return self.path / "aufzeichnungen.sqlite"

    def device(self, key: str) -> Device | None:
        for d in self.devices:
            if d.id == key or d.name == key:
                return d
        return None

    def save(self) -> None:
        if not self.folder:
            self.folder = _unique_folder(self.name)
        self.path.mkdir(parents=True, exist_ok=True)
        data = {"name": self.name, "customer": self.customer, "notes": self.notes,
                "devices": [asdict(d) for d in self.devices]}
        (self.path / "projekt.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _unique_folder(name: str) -> str:
    base = re.sub(r"[^A-Za-z0-9ÄÖÜäöüß_\-. ]+", "_", name).strip() or "Projekt"
    folder, i = base, 2
    while (projects_dir() / folder).exists():
        folder = f"{base} ({i})"
        i += 1
    return folder


def list_projects() -> list[Project]:
    out = []
    for d in sorted(projects_dir().iterdir()):
        f = d / "projekt.json"
        if not f.exists():
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            devices = []
            for x in data.get("devices", []):
                devices.append(Device(**{k: v for k, v in x.items() if k in Device.__dataclass_fields__}))
            out.append(Project(name=data.get("name", d.name), customer=data.get("customer", ""),
                               notes=data.get("notes", ""), devices=devices, folder=d.name))
        except Exception:
            continue
    return sorted(out, key=lambda p: p.name.lower())


def find_project(key: str) -> Project | None:
    for p in list_projects():
        if p.name == key or p.folder == key:
            return p
    return None


def delete_project(project: Project) -> None:
    if project.folder and project.path.exists():
        shutil.rmtree(project.path)
