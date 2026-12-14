"""Tests der Kernfunktionen gegen den Simulator.

Start: .venv\\Scripts\\python -m pytest tests  (oder direkt: python tests\\test_core.py)
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("MODBUS_READER_HOME", tempfile.mkdtemp(prefix="mbr_test_"))

from modbus_reader import decode, profiles, projects, recorder, scanner  # noqa: E402
from modbus_reader.client import ModbusError, get_connection, read_points  # noqa: E402

PORT = 5029


def start_sim():
    p = subprocess.Popen([sys.executable, str(ROOT / "tools" / "simulator.py"), "--port", str(PORT)])
    time.sleep(2.5)
    return p


def test_decode_roundtrip():
    for t in ("uint16", "int16", "uint32", "int32", "float32", "int64", "float64"):
        for wo in ("big", "little"):
            regs = decode.encode(-12.5 if "int" in t and "u" not in t or "float" in t else 1234, t, wo)
            v = decode.decode(regs, t, wo)
            assert v in (-12, -13, -12.5, 1234), (t, wo, v)
    assert decode.decode(decode.encode("Hallo", "string", count=4), "string") == "Hallo"
    assert decode.decode([2304], "uint16", scale=0.1) == 230.4
    assert decode.decode(decode.encode(230.4, "uint16", scale=0.1), "uint16", scale=0.1) == 230.4


def test_against_simulator():
    sim = start_sim()
    try:
        conn = get_connection("127.0.0.1", PORT)
        prof = profiles.load_profile("Eastron_SDM630.json")
        res = read_points(conn, 1, prof)
        for r in res:
            assert r.error is None, (r.point.name, r.error)
        volt = next(r for r in res if r.point.name == "Spannung L1").value
        assert 220 < volt < 240, volt

        # SunSpec
        info = scanner.detect_sunspec(conn, 3)
        assert info and info["manufacturer"] == "Simulator GmbH", info
        assert any(m["id"] == 103 for m in info["models"])

        # Fehlermeldungen
        try:
            conn.read("holding", 60000, 2, 1)
            raise AssertionError("Fehler erwartet")
        except ModbusError as e:
            assert e.code == 2, e

        # Schreiben
        conn.write("holding", 100, decode.encode(42.5, "float32"), 1)
        assert decode.decode(conn.read("holding", 100, 2, 1), "float32") == 42.5

        # Unit-ID-Suche
        found = scanner.scan_unit_ids("127.0.0.1", PORT, ids=range(1, 6), timeout=0.5)
        assert [f["unit_id"] for f in found] == [1, 3], found

        # Netz-Scan (nur localhost)
        assert scanner.scan_network("127.0.0.1/32", PORT) == ["127.0.0.1"]

        # Register-Scan
        regs = scanner.scan_registers(conn, 1, "input", 0, 20)
        assert len(regs) == 21

        # Projekt + Aufzeichnung
        pr = projects.Project(name="Testkunde")
        pr.devices.append(projects.Device(name="Zähler", host="127.0.0.1", port=PORT,
                                          profile="Eastron_SDM630.json"))
        pr.save()
        assert projects.find_project("Testkunde").devices[0].name == "Zähler"
        rec = recorder.Recorder(pr.recordings_db)
        sid = rec.start_session("x", "Zähler", 1)
        rec.add_samples(sid, time.time(), [("Spannung L1", volt, "V")])
        rec.stop_session(sid)
        assert rec.list_sessions()[0]["samples"] == 1
    finally:
        sim.terminate()


if __name__ == "__main__":
    test_decode_roundtrip()
    test_against_simulator()
    print("ALLE TESTS OK")
