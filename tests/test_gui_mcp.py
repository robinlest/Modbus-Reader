"""Rauchtest: Oberfläche (unsichtbar) + MCP-Schnittstelle gegen den Simulator.

Start: .venv\\Scripts\\python tests\\test_gui_mcp.py
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["MODBUS_READER_HOME"] = tempfile.mkdtemp(prefix="mbr_gui_")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from modbus_reader import projects, settings  # noqa: E402
from modbus_reader.gui.main_window import MainWindow  # noqa: E402

SIM_PORT, MCP_PORT = 5031, 8599


def wait(app, cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        app.processEvents()
        if cond():
            return True
        time.sleep(0.02)
    return False


def mcp_calls(results: dict):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async def run():
        async with streamable_http_client(f"http://127.0.0.1:{MCP_PORT}/mcp") as streams:
            async with ClientSession(streams[0], streams[1]) as s:
                await s.initialize()
                tools = await s.list_tools()
                results["tools"] = sorted(t.name for t in tools.tools)

                async def call(name, **args):
                    r = await s.call_tool(name, args)
                    txt = r.content[0].text if r.content else ""
                    try:
                        return json.loads(txt)
                    except Exception:
                        return txt
                results["devices"] = await call("list_devices")
                results["read"] = await call("read_registers", host="127.0.0.1", port=SIM_PORT,
                                             unit_id=1, table="input", address=0, count=4)
                results["device"] = await call("read_device", device="Zähler")
                prof = await call("get_profile", file="Eastron_SDM630.json")
                p = prof["profile"]
                p["name"] = "SDM630 von KI"
                p["points"].append({"name": "Testregister", "address": 100, "table": "holding",
                                    "type": "float32", "unit": "x", "writable": True})
                results["saved"] = await call("save_profile", profile=p, file="sdm_ki.json")
                results["write_locked"] = await call("write_registers", host="127.0.0.1", port=SIM_PORT,
                                                     address=100, values=[1, 2])
                settings.load().write_enabled = True
                results["write"] = await call("write_registers", host="127.0.0.1", port=SIM_PORT,
                                              address=100, values=[16772, 0], meaning="Test 16.5")
                results["after"] = await call("read_registers", host="127.0.0.1", port=SIM_PORT,
                                              address=100, count=2)
    try:
        asyncio.run(run())
    except BaseException as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        results["error"] = repr(e)
    results["done"] = True


def main():
    sim = subprocess.Popen([sys.executable, str(ROOT / "tools" / "simulator.py"), "--port", str(SIM_PORT)])
    time.sleep(2)
    try:
        p = projects.Project(name="Musterkunde")
        p.devices.append(projects.Device(name="Zähler", host="127.0.0.1", port=SIM_PORT, unit_id=1,
                                         profile="Eastron_SDM630.json"))
        p.save()
        app = QApplication(sys.argv)
        mw = MainWindow()
        mw.show()
        # Gerät auswählen
        dev_item = mw.tree.topLevelItem(0).child(0)
        mw.tree.setCurrentItem(dev_item)
        assert mw.live.profile is not None and len(mw.live.profile.points) == 13
        mw.live.poll()
        assert wait(app, lambda: mw.live.table.item(0, 1).text() not in ("–", "")), "keine Live-Werte"
        v = mw.live.table.item(0, 1).text()
        print("Live Spannung L1:", v)
        assert v != "Fehler" and 220 < float(v.replace(",", ".")) < 240, v

        # Aufzeichnung
        from modbus_reader.recorder import Recorder
        rec = Recorder(mw.project.recordings_db)
        sid = rec.start_session(mw.device.id, mw.device.name, 1)
        mw.live.session_id = sid
        mw.live.recorder = rec
        mw.live.poll()
        assert wait(app, lambda: not mw.live.busy and rec.list_sessions()[0]["samples"] > 0)
        mw.live.session_id = None
        mw.recs.refresh()
        assert mw.recs.sessions.rowCount() == 1

        # Register lesen
        mw.raw.table_sel.setCurrentIndex(mw.raw.table_sel.findData("input"))
        mw.raw.address.setValue(0)
        mw.raw.count.setValue(6)
        mw.raw.read()
        assert wait(app, lambda: mw.raw.result.rowCount() == 6), "Raw-Lesen fehlgeschlagen"
        float_all = mw.raw.result.item(0, 5).text()
        print("Raw float32 ABCD @0:", float_all)

        # Fester Datentyp: gleiche Werte, eine Zeile pro float32 (2 Register)
        mw.raw.v_type.setCurrentIndex(mw.raw.v_type.findData("float32"))
        assert mw.raw.result.columnCount() == 3 and mw.raw.result.rowCount() == 3
        assert mw.raw.result.item(0, 2).text() == float_all, mw.raw.result.item(0, 2).text()
        assert mw.raw._row_address(1) == 2
        mw.raw.v_type.setCurrentIndex(mw.raw.v_type.findData("all"))
        assert mw.raw.result.rowCount() == 6 and mw.raw.result.item(0, 5).text() == float_all

        # Fehlerfall: falsche Unit-ID → verständliche Meldung, keine Hänger
        mw.raw.auto.setChecked(False)
        mw.raw.unit.setValue(9)
        msgs = []
        mw.raw._on_error = lambda m: (msgs.append(m), setattr(mw.raw, "busy", False))
        mw.raw.read()
        assert wait(app, lambda: msgs, timeout=15), "keine Fehlermeldung"
        print("Fehlermeldung:", msgs[0][:90])
        assert "Unit-ID" in msgs[0]

        # MCP
        s = settings.load()
        s.mcp_enabled, s.mcp_port = True, MCP_PORT
        settings.save(s)
        mw.apply_settings()
        assert mw.mcp is not None
        mw.confirm_write = lambda *a, **k: True  # Dialog im Test automatisch bestätigen
        mw.mcp.bridge.mw = mw
        results: dict = {}
        threading.Thread(target=mcp_calls, args=(results,), daemon=True).start()
        assert wait(app, lambda: results.get("done"), timeout=40), "MCP-Test hängt"
        assert "error" not in results, results.get("error")
        print("MCP-Tools:", results["tools"])
        assert results["read"]["registers"][0]["float32_ABCD"] > 200
        vals = {x["name"]: x["value"] for x in results["device"]["values"]}
        print("MCP read_device Frequenz:", vals["Frequenz"])
        assert results["saved"]["saved"] == "sdm_ki.json"
        assert "gesperrt" in results["write_locked"]["error"]
        assert results["write"] == {"written": [16772, 0]}, results["write"]
        assert results["after"]["registers"][0]["float32_ABCD"] == 16.5
        log = mw.log_view.toPlainText()
        assert "[KI]" in log
        mw.close()
        print("GUI + MCP TEST OK")
    finally:
        sim.terminate()


if __name__ == "__main__":
    main()
