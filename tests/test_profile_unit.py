"""Test: Geänderte Standard-Unit-ID im Profil wird von Geräten übernommen.

Start: .venv\\Scripts\\python tests\\test_profile_unit.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["MODBUS_READER_HOME"] = tempfile.mkdtemp(prefix="mbr_unit_")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from modbus_reader import profiles, projects  # noqa: E402
from modbus_reader.gui import dialogs  # noqa: E402
from modbus_reader.gui.main_window import MainWindow  # noqa: E402

app = QApplication.instance() or QApplication([])

prof = profiles.Profile(name="Testprofil", default_unit_id=1)
fname = profiles.save_profile(prof)

proj = projects.Project(name="P1", devices=[
    projects.Device(name="A", host="127.0.0.1", unit_id=1, profile=fname),   # folgt Standard
    projects.Device(name="B", host="127.0.0.1", unit_id=7, profile=fname),   # bewusst abweichend
])
proj.save()

mw = MainWindow()


def edit_and_save():
    dlg = next(w for w in app.topLevelWidgets() if isinstance(w, dialogs.ProfileEditor) and w.isVisible())
    dlg.unit.setValue(20)
    dlg.accept()


# 1) Über das Gerät "B" bearbeiten: B bekommt 20, A (folgte Standard 1) ebenfalls.
QTimer.singleShot(200, edit_and_save)
p = projects.list_projects()[0]
mw.edit_device_profile(p, p.device("B"))

saved = profiles.load_profile(fname)
assert saved.default_unit_id == 20, saved.default_unit_id
p = projects.list_projects()[0]
assert p.device("A").unit_id == 20, p.device("A").unit_id
assert p.device("B").unit_id == 20, p.device("B").unit_id

# 2) Über die Profilverwaltung: 20 -> 30, Gerät mit abweichender ID bleibt.
p.device("B").unit_id = 5
p.save()


def edit_30():
    dlg = next(w for w in app.topLevelWidgets() if isinstance(w, dialogs.ProfileEditor) and w.isVisible())
    dlg.unit.setValue(30)
    dlg.accept()


from modbus_reader.gui.main_window import ProfileManager  # noqa: E402

pm = ProfileManager(mw)
for i in range(pm.list.count()):
    if pm.list.item(i).data(0x0100) == fname:
        pm.list.setCurrentRow(i)
QTimer.singleShot(200, edit_30)
pm.edit()
p = projects.list_projects()[0]
assert profiles.load_profile(fname).default_unit_id == 30
assert p.device("A").unit_id == 30, p.device("A").unit_id
assert p.device("B").unit_id == 5, p.device("B").unit_id

print("PROFIL-UNIT-ID TEST OK")
