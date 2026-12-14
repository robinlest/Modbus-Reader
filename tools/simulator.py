"""Test-Simulator: spielt zwei Modbus-TCP-Geräte, zum Üben ohne Hardware.

Start:  .venv\\Scripts\\python tools\\simulator.py  [--port 5020]

  Unit-ID 1: Energiezähler ähnlich Eastron SDM630 (Input-Register 0…399, float32)
             Holding 0…199: frei beschreibbare Test-Register, Coils 0…15
  Unit-ID 3: SunSpec-Wechselrichter (Holding-Register 40000…40299)

Andere Unit-IDs antworten nicht (wie ein Gateway ohne Gerät dahinter).
In der App: Gerät mit IP 127.0.0.1 und dem gewählten Port anlegen.

Bewusst ohne Bibliothek geschrieben: ein minimaler Modbus-TCP-Server.
"""
from __future__ import annotations

import argparse
import asyncio
import math
import random
import struct
import sys
import time


class Device:
    def __init__(self, hr: dict[int, int] | None = None, ir: dict[int, int] | None = None,
                 coils: dict[int, int] | None = None):
        self.tables = {"hr": hr or {}, "ir": ir or {}, "co": coils or {}, "di": {}}

    def set(self, table: str, addr: int, values: list[int]):
        for i, v in enumerate(values):
            self.tables[table][addr + i] = v & 0xFFFF


def area(start: int, n: int) -> dict[int, int]:
    return {a: 0 for a in range(start, start + n)}


def f32(v: float) -> list[int]:
    b = struct.pack(">f", v)
    return [(b[0] << 8) | b[1], (b[2] << 8) | b[3]]


def text(s: str, regs: int) -> list[int]:
    b = s.encode().ljust(regs * 2, b"\x00")
    return [(b[i] << 8) | b[i + 1] for i in range(0, regs * 2, 2)]


def u32(v: int) -> list[int]:
    return [(v >> 16) & 0xFFFF, v & 0xFFFF]


METER = Device(hr=area(0, 200), ir=area(0, 400), coils=area(0, 16))
INVERTER = Device(hr=area(40000, 300))
DEVICES = {1: METER, 3: INVERTER}

INVERTER.set("hr", 40000,
             [0x5375, 0x6E53, 1, 66] + text("Simulator GmbH", 16) + text("SimWR 10.0", 16)
             + text("", 8) + text("1.2.3", 8) + text("SN123456", 16) + [3, 0x8000]
             + [103, 50] + [0] * 50       # Modell 103: Wechselrichter 3-phasig
             + [0xFFFF, 0])               # Ende-Kennung


def exc(fc: int, code: int) -> bytes:
    return bytes((fc | 0x80, code))


def handle(unit: int, pdu: bytes) -> bytes | None:
    dev = DEVICES.get(unit)
    if dev is None:
        return None  # keine Antwort → Client läuft in Timeout
    fc = pdu[0]
    try:
        if fc in (1, 2, 3, 4):
            addr, cnt = struct.unpack(">HH", pdu[1:5])
            table = {1: "co", 2: "di", 3: "hr", 4: "ir"}[fc]
            limit = 2000 if fc in (1, 2) else 125
            if not 1 <= cnt <= limit:
                return exc(fc, 3)
            data = dev.tables[table]
            if any(a not in data for a in range(addr, addr + cnt)):
                return exc(fc, 2)
            if fc in (1, 2):
                bits = [data[a] for a in range(addr, addr + cnt)]
                out = bytearray((len(bits) + 7) // 8)
                for i, b in enumerate(bits):
                    if b:
                        out[i // 8] |= 1 << (i % 8)
                return bytes((fc, len(out))) + bytes(out)
            regs = [data[a] for a in range(addr, addr + cnt)]
            return bytes((fc, cnt * 2)) + struct.pack(f">{cnt}H", *regs)
        if fc == 5:
            addr, val = struct.unpack(">HH", pdu[1:5])
            if addr not in dev.tables["co"]:
                return exc(fc, 2)
            dev.tables["co"][addr] = 1 if val == 0xFF00 else 0
            return pdu[:5]
        if fc == 6:
            addr, val = struct.unpack(">HH", pdu[1:5])
            if addr not in dev.tables["hr"]:
                return exc(fc, 2)
            dev.tables["hr"][addr] = val
            return pdu[:5]
        if fc == 15:
            addr, cnt, nbytes = struct.unpack(">HHB", pdu[1:6])
            if any(a not in dev.tables["co"] for a in range(addr, addr + cnt)):
                return exc(fc, 2)
            raw = pdu[6:6 + nbytes]
            for i in range(cnt):
                dev.tables["co"][addr + i] = (raw[i // 8] >> (i % 8)) & 1
            return pdu[:5]
        if fc == 16:
            addr, cnt, nbytes = struct.unpack(">HHB", pdu[1:6])
            if any(a not in dev.tables["hr"] for a in range(addr, addr + cnt)):
                return exc(fc, 2)
            vals = struct.unpack(f">{cnt}H", pdu[6:6 + nbytes])
            dev.set("hr", addr, list(vals))
            return pdu[:5]
        return exc(fc, 1)
    except (struct.error, IndexError):
        return exc(fc, 3)


async def client_conn(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        while True:
            header = await reader.readexactly(7)
            tid, pid, length, unit = struct.unpack(">HHHB", header)
            pdu = await reader.readexactly(length - 1)
            resp = handle(unit, pdu)
            if resp is not None:
                writer.write(struct.pack(">HHHB", tid, pid, len(resp) + 1, unit) + resp)
                await writer.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        writer.close()


async def updater():
    energy = 12345.6
    while True:
        t = time.time()
        u = [230 + 3 * math.sin(t / 7 + k) + random.uniform(-0.3, 0.3) for k in range(3)]
        i = [5 + 2 * math.sin(t / 11 + k) for k in range(3)]
        p = [u[k] * i[k] for k in range(3)]
        energy += sum(p) / 3600 / 1000
        vals = {0: u[0], 2: u[1], 4: u[2], 6: i[0], 8: i[1], 10: i[2],
                12: p[0], 14: p[1], 16: p[2], 52: sum(p), 70: 50 + random.uniform(-0.03, 0.03),
                72: energy, 342: energy}
        for addr, v in vals.items():
            METER.set("ir", addr, f32(v))
        base = 40072  # Daten von SunSpec-Modell 103
        INVERTER.set("hr", base + 0, [int(sum(i) * 10)])     # A (mit A_SF = -1)
        INVERTER.set("hr", base + 4, [0xFFFF])                # A_SF = -1
        INVERTER.set("hr", base + 12, [int(sum(p))])          # W
        INVERTER.set("hr", base + 13, [0])                    # W_SF
        INVERTER.set("hr", base + 22, u32(int(energy * 1000)))  # WH
        INVERTER.set("hr", base + 36, [4])                    # Status 4 = MPPT
        await asyncio.sleep(1)


async def main(port: int):
    server = await asyncio.start_server(client_conn, "127.0.0.1", port)
    print(f"Modbus-Simulator läuft auf 127.0.0.1:{port} "
          f"(Unit 1 = Zähler, Unit 3 = SunSpec-WR). Strg+C beendet.", flush=True)
    upd = asyncio.create_task(updater())
    async with server:
        await server.serve_forever()
    upd.cancel()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5020)
    a = ap.parse_args()
    try:
        asyncio.run(main(a.port))
    except KeyboardInterrupt:
        sys.exit(0)
