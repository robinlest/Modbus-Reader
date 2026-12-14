"""Optionale MCP-Schnittstelle für KI-Assistenten (z.B. Claude Code).

Läuft nur, wenn sie in den Einstellungen aktiviert ist, und nur auf
127.0.0.1 (von anderen Rechnern nicht erreichbar). Alle Zugriffe laufen
über die App und erscheinen im Protokoll. Schreibvorgänge müssen in der App
per Dialog bestätigt werden.
"""
from __future__ import annotations

import asyncio
import json
import threading
import time

import uvicorn
from mcp.server.mcpserver import MCPServer
from PySide6.QtCore import QObject, Signal, Slot

from . import profiles as prof_mod
from . import projects as proj_mod
from . import settings as settings_mod
from .client import ModbusError, get_connection, read_points
from .decode import TYPE_LABELS, decode, encode, format_value, interpretations
from .profiles import TABLES, Profile
from .recorder import Recorder

INSTRUCTIONS = """Modbus Reader: Desktop-App zum Auslesen von Modbus-TCP-Geräten
(PV-Wechselrichter, Speicher, Wärmepumpen, Wallboxen, Zähler) im Elektrohandwerk.
Der Benutzer ist Elektriker mit wenig Modbus-Erfahrung: erkläre verständlich.

Adressen sind Protokoll-Adressen (ab 0). Handbuch '40001' (Holding) = 0, '30001' (Input) = 0.
Wenn ein Wert unsinnig ist: Adresse ±1, andere Tabelle (holding/input), andere
Wortfolge (big=ABCD/little=CDAB) oder anderen Datentyp prüfen. read_registers
liefert alle Deutungen nebeneinander.
Gefundene Datenpunkte mit save_profile dauerhaft speichern. Schreiben nur, wenn der
Benutzer es ausdrücklich will; die App fragt ihn zusätzlich per Dialog."""


class Bridge(QObject):
    """Leitet Anfragen aus dem MCP-Thread sicher in den GUI-Thread."""
    log_requested = Signal(str, bool)
    confirm_requested = Signal(object)
    profile_saved = Signal(str)

    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.log_requested.connect(self._log)
        self.confirm_requested.connect(self._confirm)
        self.profile_saved.connect(self._profile_saved)

    @Slot(str)
    def _profile_saved(self, fname):
        self.mw.profile_saved(fname)

    @Slot(str, bool)
    def _log(self, msg, error):
        self.mw.log(f"[KI] {msg}", error=error)

    @Slot(object)
    def _confirm(self, req):
        try:
            req["ok"] = self.mw.confirm_write(*req["args"], source="MCP")
        finally:
            req["event"].set()


def _check_table(table: str):
    if table not in TABLES:
        raise ValueError(f"table muss eines von {list(TABLES)} sein")


def build_server(bridge: Bridge) -> MCPServer:
    srv = MCPServer("modbus-reader", instructions=INSTRUCTIONS)

    def log(msg, error=False):
        bridge.log_requested.emit(msg, error)

    async def blocking(fn, *a):
        return await asyncio.to_thread(fn, *a)

    @srv.tool()
    async def app_status() -> dict:
        """Status der App: ob Schreiben erlaubt ist, Datenordner, Datentypen und Tabellen."""
        s = settings_mod.load()
        return {"write_enabled": s.write_enabled, "tables": TABLES, "types": TYPE_LABELS,
                "word_order": {"big": "ABCD (Standard)", "little": "CDAB (Wörter getauscht)"}}

    @srv.tool()
    async def list_devices() -> list[dict]:
        """Alle Projekte mit ihren Geräten (IP, Port, Unit-ID, Profil-Datei)."""
        log("Geräteliste abgefragt")
        out = []
        for p in proj_mod.list_projects():
            out.append({"project": p.name, "customer": p.customer,
                        "devices": [{"id": d.id, "name": d.name, "host": d.host, "port": d.port,
                                     "unit_id": d.unit_id, "profile": d.profile, "notes": d.notes}
                                    for d in p.devices]})
        return out

    @srv.tool()
    async def read_registers(host: str, address: int, count: int = 10, table: str = "holding",
                             unit_id: int = 1, port: int = 502) -> dict:
        """Liest Register roh und zeigt jedes in allen Deutungen (uint16, int16, Text,
        float32/uint32/int32 jeweils ABCD und CDAB ab dieser Adresse).
        address = Protokoll-Adresse (ab 0). count max. 120. table: holding|input|coil|discrete."""
        _check_table(table)
        count = max(1, min(int(count), 120))
        log(f"liest {host}:{port} Unit {unit_id} {table} {address}…{address + count - 1}")
        try:
            regs = await blocking(lambda: get_connection(host, port).read(table, address, count, unit_id))
        except ModbusError as e:
            log(f"Lesefehler: {e}", True)
            return {"error": str(e), "modbus_exception_code": e.code}
        if table in ("coil", "discrete"):
            return {"values": {address + i: bool(v) for i, v in enumerate(regs)}}
        rows = interpretations(regs, address)
        for r in rows:
            for k, v in list(r.items()):
                if isinstance(v, float):
                    r[k] = None if v != v else round(v, 6)
        return {"registers": rows}

    @srv.tool()
    async def decode_value(registers: list[int], type: str, word_order: str = "big",
                           byte_order: str = "big", scale: float = 1.0) -> dict:
        """Rechnet gegebene Registerwerte in einen Wert um (ohne Gerätezugriff)."""
        v = decode(registers, type, word_order, byte_order, scale)
        return {"value": v, "formatted": format_value(v)}

    @srv.tool()
    async def read_device(device: str, project: str = "") -> dict:
        """Liest alle Datenpunkte eines Geräts laut seinem Profil.
        device = Geräte-ID oder -Name, project = Projektname (optional bei eindeutigem Gerät)."""
        proj, dev = _find_device(device, project)
        if not dev.profile:
            return {"error": "Dem Gerät ist kein Profil zugeordnet."}
        prof = prof_mod.load_profile(dev.profile)
        log(f"liest Gerät '{dev.name}' ({len(prof.points)} Datenpunkte)")
        res = await blocking(lambda: read_points(get_connection(dev.host, dev.port), dev.unit_id, prof))
        return {"device": dev.name, "profile": prof.name, "values": [
            {"name": r.point.name, "value": r.value if not isinstance(r.value, float) else round(r.value, 6),
             "unit": r.point.unit, "address": r.point.address, "table": r.point.table,
             "type": r.point.type, "raw": r.raw, "not_available": r.not_available, "error": r.error}
            for r in res]}

    @srv.tool()
    async def list_profiles() -> list[dict]:
        """Alle Geräteprofile (mitgeliefert und eigene)."""
        return [{"file": p.file_name, "name": p.name, "manufacturer": p.manufacturer, "model": p.model,
                 "points": len(p.points), "builtin": p.builtin} for p in prof_mod.list_profiles()]

    @srv.tool()
    async def get_profile(file: str) -> dict:
        """Ein Profil vollständig als JSON (Dateiname aus list_profiles)."""
        p = prof_mod.load_profile(file)
        return {"file": p.file_name, "builtin": p.builtin, "profile": p.to_dict()}

    @srv.tool()
    async def save_profile(profile: dict, file: str = "") -> dict:
        """Speichert ein Profil (gleiches Format wie get_profile → 'profile').
        Felder je Datenpunkt: name, address, table, type, count (nur string), scale, offset,
        unit, word_order, byte_order, description, writable.
        file leer = Dateiname aus dem Profilnamen. Mitgelieferte Profile werden als eigene
        Kopie gespeichert."""
        prof = Profile.from_dict(profile)
        fname = prof_mod.save_profile(prof, file or None)
        log(f"Profil '{prof.name}' gespeichert ({fname}, {len(prof.points)} Datenpunkte)")
        bridge.profile_saved.emit(fname)
        return {"saved": fname}

    @srv.tool()
    async def list_recordings(project: str) -> list[dict]:
        """Aufzeichnungen eines Projekts (Nummer, Gerät, Start, Ende, Anzahl Werte)."""
        p = _find_project(project)
        rec = Recorder(p.recordings_db)
        out = []
        for s in rec.list_sessions():
            s["started"] = _iso(s["started"])
            s["stopped"] = _iso(s["stopped"])
            s["points"] = [x[0] for x in rec.points(s["id"])]
            out.append(s)
        return out

    @srv.tool()
    async def get_recording(project: str, session_id: int, point: str = "", max_rows: int = 500) -> dict:
        """Messwerte einer Aufzeichnung. Mit point nur einen Wert. Bei mehr als max_rows
        Zeilen wird gleichmäßig ausgedünnt; dazu kommen Min/Max/Mittel je Wert."""
        p = _find_project(project)
        rec = Recorder(p.recordings_db)
        rows = rec.samples(session_id, point or None)
        log(f"liest Aufzeichnung #{session_id} ({len(rows)} Werte)")
        stats: dict[str, dict] = {}
        for ts, name, v in rows:
            s = stats.setdefault(name, {"min": v, "max": v, "sum": 0.0, "n": 0})
            s["min"], s["max"] = min(s["min"], v), max(s["max"], v)
            s["sum"] += v
            s["n"] += 1
        for s in stats.values():
            s["mean"] = s.pop("sum") / s["n"]
        step = max(1, len(rows) // max(1, max_rows))
        return {"total_rows": len(rows), "step": step, "stats": stats,
                "rows": [{"time": _iso(ts), "point": n, "value": v} for ts, n, v in rows[::step]]}

    @srv.tool()
    async def write_registers(host: str, address: int, values: list[int], table: str = "holding",
                              unit_id: int = 1, port: int = 502, meaning: str = "") -> dict:
        """Schreibt Rohwerte (16-Bit-Register bzw. 0/1 bei Coils) ab address.
        Nur möglich, wenn Schreiben in der App erlaubt ist; der Benutzer muss jeden
        Schreibvorgang in der App bestätigen. meaning: kurze Erklärung für den Benutzer.
        Tipp: encode_value rechnet Werte vorher in Register um."""
        if table not in ("holding", "coil"):
            return {"error": "Schreiben geht nur in holding oder coil."}
        if not settings_mod.load().write_enabled:
            log("Schreibversuch abgewiesen: Schreiben ist gesperrt", True)
            return {"error": "Schreiben ist in den Einstellungen der App gesperrt. "
                             "Der Benutzer muss es selbst freischalten."}
        values = [int(v) & 0xFFFF for v in values]
        req = {"args": (host, port, unit_id, table, address, values, meaning or "(keine Angabe)"),
               "event": threading.Event(), "ok": False}
        bridge.confirm_requested.emit(req)
        answered = await asyncio.to_thread(req["event"].wait, 300)
        if not answered:
            return {"error": "Keine Bestätigung innerhalb von 5 Minuten."}
        if not req["ok"]:
            return {"error": "Der Benutzer hat den Schreibvorgang abgelehnt."}
        try:
            await blocking(lambda: get_connection(host, port).write(table, address, values, unit_id))
        except ModbusError as e:
            log(f"Schreiben fehlgeschlagen: {e}", True)
            return {"error": str(e)}
        log(f"geschrieben: {host} {table} {address} = {values}")
        return {"written": values}

    @srv.tool()
    async def encode_value(value: str, type: str, word_order: str = "big", scale: float = 1.0,
                           count: int = 0) -> dict:
        """Rechnet einen Wert in Registerwerte um (z.B. 16.5 als float32 → [16772, 0])."""
        return {"registers": encode(value, type, word_order, scale=scale, count=count or None)}

    return srv


def _iso(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)) if ts else None


def _find_project(key: str):
    p = proj_mod.find_project(key)
    if not p:
        raise ValueError(f"Projekt '{key}' nicht gefunden. Verfügbar: "
                         f"{[x.name for x in proj_mod.list_projects()]}")
    return p


def _find_device(device: str, project: str = ""):
    projects = [_find_project(project)] if project else proj_mod.list_projects()
    hits = [(p, d) for p in projects for d in p.devices if d.id == device or d.name == device]
    if not hits:
        raise ValueError(f"Gerät '{device}' nicht gefunden.")
    if len(hits) > 1:
        raise ValueError(f"Gerät '{device}' ist mehrdeutig – bitte project angeben.")
    return hits[0]


class McpService:
    """Startet/stoppt den MCP-HTTP-Dienst in einem eigenen Thread."""

    def __init__(self, mw, port: int):
        self.port = port
        self.bridge = Bridge(mw)
        self.server = build_server(self.bridge)
        app = self.server.streamable_http_app(host="127.0.0.1")
        self.uv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning",
                                                lifespan="on", log_config=None))
        self.thread = threading.Thread(target=self._run, name="mcp", daemon=True)
        self.error: str | None = None

    def _run(self):
        try:
            asyncio.run(self.uv.serve())
        except BaseException as e:  # noqa: BLE001
            self.error = str(e)
            self.bridge.log_requested.emit(f"MCP-Dienst beendet mit Fehler: {e}", True)

    def start(self):
        self.thread.start()
        for _ in range(50):
            if self.uv.started or not self.thread.is_alive():
                break
            time.sleep(0.05)
        if not self.thread.is_alive():
            raise RuntimeError(self.error or f"Port {self.port} belegt?")

    def stop(self):
        self.uv.should_exit = True
        self.thread.join(timeout=3)


def dump(obj) -> str:  # für Tests
    return json.dumps(obj, ensure_ascii=False, indent=2, default=str)
