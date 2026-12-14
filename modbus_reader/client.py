"""Modbus-TCP-Zugriff mit verständlichen Fehlermeldungen.

Viele Geräte (z.B. Wechselrichter) erlauben nur wenige gleichzeitige
Verbindungen. Deshalb teilen sich alle Teile der App eine Verbindung pro
Gerät (IP + Port). Ein Lock sorgt dafür, dass immer nur eine Anfrage
gleichzeitig läuft.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

from . import settings as settings_mod
from .i18n import tr
from .decode import decode, is_not_available
from .profiles import Point, Profile

MAX_REGS_PER_READ = 120
MAX_BITS_PER_READ = 2000

EXCEPTION_HELP = {
    1: ("Unzulässige Funktion",
        "Das Gerät kennt diese Register-Art nicht. Versuche 'Input' statt 'Holding' (oder umgekehrt)."),
    2: ("Unzulässige Adresse",
        "Diese Adresse gibt es im Gerät nicht. Häufige Ursache: Handbuch zählt ab 1 (oder 40001), "
        "Protokoll ab 0. Probiere Adresse −1 bzw. die Einstellung 'Handbuch-Zählung'. "
        "Manche Geräte erlauben auch nur das Lesen ganzer Blöcke."),
    3: ("Unzulässiger Wert",
        "Anzahl oder Wert passt nicht. Eventuell zu viele Register auf einmal oder ein 32-Bit-Wert "
        "wurde nur halb gelesen."),
    4: ("Gerätefehler", "Das Gerät konnte die Anfrage intern nicht ausführen."),
    5: ("Bestätigt", "Anfrage angenommen, Verarbeitung dauert noch."),
    6: ("Gerät beschäftigt", "Später erneut versuchen oder das Abfrage-Intervall vergrößern."),
    10: ("Gateway: Pfad nicht verfügbar",
         "Das Gateway kennt das Zielgerät nicht. Unit-ID prüfen."),
    11: ("Gateway: Zielgerät antwortet nicht",
         "Hinter dem Gateway antwortet niemand mit dieser Unit-ID. Unit-ID, RS485-Verkabelung, "
         "Baudrate und Parität am Gateway prüfen."),
}


class ModbusError(Exception):
    """Fehler mit deutscher, verständlicher Beschreibung."""

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


def _exception_text(code: int) -> str:
    title, hint = EXCEPTION_HELP.get(code, (tr("Fehlercode {code}", code=code), ""))
    return tr("Gerät meldet: {title} (Code {code}). {hint}", title=tr(title), code=code,
              hint=tr(hint) if hint else "").strip()


class Connection:
    def __init__(self, host: str, port: int = 502, timeout: float | None = None):
        self.host = host
        self.port = int(port)
        t = timeout if timeout is not None else settings_mod.load().timeout_s
        self.client = ModbusTcpClient(host, port=self.port, timeout=t, retries=1,
                                      reconnect_delay=0, reconnect_delay_max=0)
        self.lock = threading.RLock()

    def close(self):
        with self.lock:
            self.client.close()

    def _ensure(self):
        if not self.client.connected:
            if not self.client.connect():
                raise ModbusError(tr(
                    "Keine Verbindung zu {host}:{port}. Prüfe IP-Adresse, Netzwerk-Kabel/WLAN "
                    "und ob 'Modbus TCP' im Gerät aktiviert ist (oft standardmäßig aus).",
                    host=self.host, port=self.port))

    def _call(self, fn, *args, **kwargs):
        with self.lock:
            self._ensure()
            try:
                rr = fn(*args, **kwargs)
            except ModbusException as e:
                self.client.close()
                text = str(e)
                if "No response" in text or "timeout" in text.lower() or "Timed out" in text:
                    raise ModbusError(tr(
                        "Keine Antwort vom Gerät. Häufigste Ursache: falsche Unit-ID (Slave-ID). "
                        "Viele Geräte nutzen 1, SMA z.B. 3, manche 126 oder 247.")) from e
                raise ModbusError(tr("Kommunikationsfehler: {err}", err=text)) from e
            if rr.isError():
                code = getattr(rr, "exception_code", None)
                raise ModbusError(_exception_text(code) if code else tr("Fehlerantwort: {resp}", resp=rr), code)
            return rr

    # --- Lesen -----------------------------------------------------------
    def read(self, table: str, address: int, count: int, unit_id: int) -> list[int]:
        if address < 0 or address > 65535:
            raise ModbusError(tr("Adresse {addr} liegt außerhalb 0…65535.", addr=address))
        c = self.client
        if table == "holding":
            rr = self._call(c.read_holding_registers, address, count=count, device_id=unit_id)
            return list(rr.registers[:count])
        if table == "input":
            rr = self._call(c.read_input_registers, address, count=count, device_id=unit_id)
            return list(rr.registers[:count])
        if table == "coil":
            rr = self._call(c.read_coils, address, count=count, device_id=unit_id)
            return [int(b) for b in rr.bits[:count]]
        if table == "discrete":
            rr = self._call(c.read_discrete_inputs, address, count=count, device_id=unit_id)
            return [int(b) for b in rr.bits[:count]]
        raise ModbusError(tr("Unbekannte Tabelle: {table}", table=table))

    # --- Schreiben -------------------------------------------------------
    def write(self, table: str, address: int, values: list[int], unit_id: int) -> None:
        c = self.client
        if table == "holding":
            if len(values) == 1:
                self._call(c.write_register, address, int(values[0]), device_id=unit_id)
            else:
                self._call(c.write_registers, address, [int(v) for v in values], device_id=unit_id)
        elif table == "coil":
            if len(values) == 1:
                self._call(c.write_coil, address, bool(values[0]), device_id=unit_id)
            else:
                self._call(c.write_coils, address, [bool(v) for v in values], device_id=unit_id)
        else:
            raise ModbusError(tr("In Input-Register und Discrete Inputs kann man nicht schreiben."))


_pool: dict[tuple[str, int], Connection] = {}
_pool_lock = threading.Lock()


def get_connection(host: str, port: int = 502) -> Connection:
    key = (host.strip(), int(port))
    with _pool_lock:
        conn = _pool.get(key)
        if conn is None:
            conn = Connection(*key)
            _pool[key] = conn
        return conn


def close_all():
    with _pool_lock:
        for c in _pool.values():
            c.close()
        _pool.clear()


def reset_pool_timeouts():
    """Nach Änderung des Timeouts: Verbindungen neu aufbauen."""
    close_all()


# --- Profilwerte lesen ---------------------------------------------------
@dataclass
class PointResult:
    point: Point
    value: object = None
    raw: list[int] | None = None
    error: str | None = None
    not_available: bool = False


def read_points(conn: Connection, unit_id: int, profile: Profile,
                points: list[Point] | None = None) -> list[PointResult]:
    """Liest Datenpunkte, fasst benachbarte Adressen zu Blöcken zusammen."""
    points = list(points if points is not None else profile.points)
    results = {id(p): PointResult(p) for p in points}

    by_table: dict[str, list[Point]] = {}
    for p in points:
        by_table.setdefault(p.table, []).append(p)

    for table, pts in by_table.items():
        pts.sort(key=profile.protocol_address)
        limit = MAX_BITS_PER_READ if table in ("coil", "discrete") else MAX_REGS_PER_READ
        blocks: list[list[Point]] = []
        for p in pts:
            start = profile.protocol_address(p)
            end = start + p.reg_count()
            if blocks:
                b = blocks[-1]
                b_start = profile.protocol_address(b[0])
                b_end = max(profile.protocol_address(x) + x.reg_count() for x in b)
                if start - b_end <= 8 and end - b_start <= limit:
                    b.append(p)
                    continue
            blocks.append([p])

        for block in blocks:
            b_start = profile.protocol_address(block[0])
            b_end = max(profile.protocol_address(x) + x.reg_count() for x in block)
            try:
                regs = conn.read(table, b_start, b_end - b_start, unit_id)
                for p in block:
                    o = profile.protocol_address(p) - b_start
                    _fill(results[id(p)], regs[o:o + p.reg_count()])
            except ModbusError as e:
                if len(block) == 1:
                    results[id(block[0])].error = str(e)
                    if e.code is None:  # Verbindung/Timeout: Rest nicht weiter versuchen
                        _fail_rest(results, str(e))
                        return [results[id(p)] for p in points]
                    continue
                # Block geht nicht → einzeln versuchen
                for p in block:
                    try:
                        regs = conn.read(table, profile.protocol_address(p), p.reg_count(), unit_id)
                        _fill(results[id(p)], regs)
                    except ModbusError as e2:
                        results[id(p)].error = str(e2)
                        if e2.code is None:
                            _fail_rest(results, str(e2))
                            return [results[id(p)] for p in points]
    return [results[id(p)] for p in points]


def _fail_rest(results: dict, msg: str):
    for r in results.values():
        if r.value is None and r.error is None:
            r.error = msg


def _fill(res: PointResult, regs: list[int]):
    p = res.point
    res.raw = regs
    try:
        if p.table in ("coil", "discrete"):
            res.value = bool(regs[0])
            return
        res.not_available = is_not_available(regs, p.type, p.word_order, p.byte_order)
        res.value = decode(regs, p.type, p.word_order, p.byte_order, p.scale, p.offset)
    except Exception as e:  # noqa: BLE001
        res.error = f"Umrechnung fehlgeschlagen: {e}"
