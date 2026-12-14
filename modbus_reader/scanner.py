"""Suchfunktionen: Geräte im Netz, Unit-IDs, SunSpec-Erkennung, Register-Scan."""
from __future__ import annotations

import ipaddress
import socket
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

from .i18n import tr
from .client import Connection, ModbusError
from .decode import regs_to_bytes

Progress = Callable[[int, int, str], None] | None


def local_subnets() -> list[str]:
    """Ermittelt die eigenen IPv4-Netze (als /24) zur Vorbelegung."""
    nets = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # sendet nichts, ermittelt nur die Route
        ip = s.getsockname()[0]
        s.close()
        nets.append(str(ipaddress.ip_network(f"{ip}/24", strict=False)))
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                n = str(ipaddress.ip_network(f"{ip}/24", strict=False))
                if n not in nets:
                    nets.append(n)
    except OSError:
        pass
    return nets


def scan_network(network: str, port: int = 502, timeout: float = 0.6,
                 progress: Progress = None, cancel: threading.Event | None = None) -> list[str]:
    """Sucht Geräte mit offenem Modbus-Port. ``network`` z.B. '192.168.1.0/24'
    oder ein Bereich '192.168.1.10-192.168.1.50'."""
    hosts = _expand_hosts(network)
    if len(hosts) > 4096:
        raise ValueError(tr("Bereich zu groß (max. 4096 Adressen). Bitte z.B. /24 verwenden."))
    found: list[str] = []
    done = 0

    def probe(h: str) -> str | None:
        if cancel and cancel.is_set():
            return None
        try:
            with socket.create_connection((h, port), timeout=timeout):
                return h
        except OSError:
            return None

    with ThreadPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(probe, h) for h in hosts]
        for f in as_completed(futs):
            done += 1
            r = f.result()
            if r:
                found.append(r)
            if progress and (done % 8 == 0 or r or done == len(hosts)):
                progress(done, len(hosts), r or "")
    return sorted(found, key=lambda x: ipaddress.ip_address(x))


def _expand_hosts(text: str) -> list[str]:
    text = text.strip()
    if "-" in text:
        a, b = [x.strip() for x in text.split("-", 1)]
        start = ipaddress.ip_address(a)
        if "." not in b:  # "192.168.1.10-50"
            b = a.rsplit(".", 1)[0] + "." + b
        end = ipaddress.ip_address(b)
        return [str(ipaddress.ip_address(i)) for i in range(int(start), int(end) + 1)]
    net = ipaddress.ip_network(text, strict=False)
    if net.num_addresses == 1:
        return [str(net.network_address)]
    return [str(h) for h in net.hosts()]


def scan_unit_ids(host: str, port: int = 502, ids=range(1, 248), address: int = 0,
                  timeout: float = 0.8, progress: Progress = None,
                  cancel: threading.Event | None = None) -> list[dict]:
    """Probiert Unit-IDs durch. Jede Antwort (auch eine Fehlerantwort wie
    'Unzulässige Adresse') zeigt: unter dieser ID antwortet ein Gerät."""
    ids = list(ids)
    client = ModbusTcpClient(host, port=port, timeout=timeout, retries=0,
                             reconnect_delay=0, reconnect_delay_max=0)
    found = []
    try:
        if not client.connect():
            raise ModbusError(tr("Keine Verbindung zu {host}:{port}.", host=host, port=port))
        for n, uid in enumerate(ids, 1):
            if cancel and cancel.is_set():
                break
            hit = None
            for fn, label in ((client.read_holding_registers, "Holding"),
                              (client.read_input_registers, "Input")):
                try:
                    rr = fn(address, count=1, device_id=uid)
                except ModbusException:
                    client.close()
                    client.connect()
                    break  # Timeout → ID antwortet nicht
                if not rr.isError():
                    hit = tr("antwortet ({label} {addr} = {value})", label=label, addr=address, value=rr.registers[0])
                    break
                code = getattr(rr, "exception_code", 0)
                if code in (10, 11):
                    break  # Gateway: niemand unter dieser ID
                hit = tr("antwortet (Fehlercode {code} bei {label} {addr} – Gerät vorhanden)", code=code, label=label,
                         addr=address)
                if label == "Holding":
                    continue  # vielleicht klappt Input
                break
            if hit:
                found.append({"unit_id": uid, "info": hit})
            if progress:
                progress(n, len(ids), f"ID {uid}" + (" ✔" if hit else ""))
    finally:
        client.close()
    return found


SUNSPEC_BASES = (40000, 0, 50000)
SUNSPEC_MARKER = [0x5375, 0x6E53]  # "SunS"


def detect_sunspec(conn: Connection, unit_id: int) -> dict | None:
    """Erkennt SunSpec-Geräte (viele Wechselrichter) und liest Hersteller/Modell."""
    for base in SUNSPEC_BASES:
        try:
            regs = conn.read("holding", base, 2, unit_id)
        except ModbusError as e:
            if e.code is None:
                raise
            continue
        if regs == SUNSPEC_MARKER:
            common = conn.read("holding", base + 2, 66, unit_id)

            def text(o, n):
                return regs_to_bytes(common[o:o + n]).split(b"\x00")[0].decode("latin-1").strip()

            info = {"base": base, "model_id": common[0],
                    "manufacturer": text(2, 16), "model": text(18, 16),
                    "version": text(42, 8), "serial": text(50, 16),
                    "models": list_sunspec_models(conn, unit_id, base)}
            return info
    return None


SUNSPEC_MODEL_NAMES = {
    1: "Common (Hersteller/Modell)", 101: "Wechselrichter 1-phasig", 102: "Wechselrichter Split-Phase",
    103: "Wechselrichter 3-phasig", 111: "WR 1-ph (float)", 112: "WR Split (float)", 113: "WR 3-ph (float)",
    120: "Typenschild", 121: "Grundeinstellungen", 122: "Messwerte/Status", 123: "Steuerung",
    124: "Speicher", 160: "MPPT (mehrere Strings)", 201: "Zähler 1-phasig", 202: "Zähler Split",
    203: "Zähler 3-phasig (Stern)", 204: "Zähler 3-phasig (Dreieck)", 211: "Zähler 1-ph (float)",
    213: "Zähler 3-ph (float)", 802: "Batterie", 803: "Lithium-Batterie",
}


def list_sunspec_models(conn: Connection, unit_id: int, base: int) -> list[dict]:
    models = []
    addr = base + 2
    for _ in range(60):
        try:
            mid, length = conn.read("holding", addr, 2, unit_id)
        except ModbusError:
            break
        if mid == 0xFFFF or length == 0:
            break
        models.append({"id": mid, "name": SUNSPEC_MODEL_NAMES.get(mid, "unbekannt"),
                       "address": addr, "length": length})
        addr += 2 + length
    return models


def scan_registers(conn: Connection, unit_id: int, table: str, start: int, end: int,
                   block: int = 20, progress: Progress = None,
                   cancel: threading.Event | None = None) -> dict[int, int]:
    """Liest einen Adressbereich und meldet, welche Adressen antworten."""
    found: dict[int, int] = {}
    total = end - start + 1
    addr = start
    while addr <= end:
        if cancel and cancel.is_set():
            break
        n = min(block, end - addr + 1)
        try:
            regs = conn.read(table, addr, n, unit_id)
            for i, v in enumerate(regs):
                found[addr + i] = v
        except ModbusError as e:
            if e.code is None:
                raise
            for a in range(addr, addr + n):  # einzeln nachprüfen
                if cancel and cancel.is_set():
                    break
                try:
                    found[a] = conn.read(table, a, 1, unit_id)[0]
                except ModbusError as e2:
                    if e2.code is None:
                        raise
        addr += n
        if progress:
            progress(min(addr - start, total), total, f"{len(found)} Register gefunden")
    return found
