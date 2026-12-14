"""Dialoge: Projekt, Gerät, Profil-Editor, Datenpunkt, Einstellungen, Hilfe, Über."""
from __future__ import annotations

import sys

from PySide6.QtCore import QProcess, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton,
    QSpinBox, QTableWidget, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)

from .. import __author__, __copyright__, __url__, __version__
from .. import i18n
from .. import profiles as prof_mod
from .. import settings as settings_mod
from ..decode import TYPE_LABELS
from ..profiles import TABLES, Point, Profile
from ..i18n import tr
from ..paths import asset
from ..projects import Device, Project
from .help_text import help_html

WORD_ORDERS = {"big": "ABCD – Standard (High-Wort zuerst)", "little": "CDAB – getauscht (Low-Wort zuerst)"}


def combo(options: dict[str, str], current: str | None = None) -> QComboBox:
    c = QComboBox()
    for key, label in options.items():
        c.addItem(tr(label), key)
    if current is not None:
        i = c.findData(current)
        if i >= 0:
            c.setCurrentIndex(i)
    return c


def buttons(dlg: QDialog) -> QDialogButtonBox:
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(tr("OK"))
    bb.button(QDialogButtonBox.Cancel).setText(tr("Abbrechen"))
    bb.accepted.connect(dlg.accept)
    bb.rejected.connect(dlg.reject)
    return bb


# ---------------------------------------------------------------------------
class ProjectDialog(QDialog):
    def __init__(self, parent=None, project: Project | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Projekt"))
        self.name = QLineEdit(project.name if project else "")
        self.name.setPlaceholderText(tr("z.B. Müller, Hauptstraße 5"))
        self.customer = QLineEdit(project.customer if project else "")
        self.notes = QPlainTextEdit(project.notes if project else "")
        self.notes.setMaximumHeight(90)
        form = QFormLayout()
        form.addRow(tr("Projektname:"), self.name)
        form.addRow(tr("Kunde / Ort:"), self.customer)
        form.addRow(tr("Notizen:"), self.notes)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(buttons(self))

    def accept(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, tr("Projekt"), tr("Bitte einen Projektnamen eingeben."))
            return
        super().accept()


# ---------------------------------------------------------------------------
class DeviceDialog(QDialog):
    def __init__(self, parent=None, device: Device | None = None, host: str = "", unit_id: int | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Gerät"))
        d = device
        self.name = QLineEdit(d.name if d else "")
        self.name.setPlaceholderText(tr("z.B. Wechselrichter Garage"))
        self.host = QLineEdit(d.host if d else host)
        self.host.setPlaceholderText(tr("z.B. 192.168.178.50"))
        self.host.setToolTip(tr("IP-Adresse des Geräts oder des Modbus-Gateways."))
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(d.port if d else 502)
        self.port.setToolTip(tr("Modbus TCP nutzt fast immer Port 502."))
        self.unit = QSpinBox()
        self.unit.setRange(0, 255)
        self.unit.setValue(d.unit_id if d else (unit_id or 1))
        self.unit.setToolTip(tr("Unit-ID (auch Slave-ID oder Geräteadresse). Meist 1. SMA: 3. "
                             "Bei Gateways: die RS485-Adresse des Geräts dahinter.\n"
                             "Unbekannt? Im Scanner 'Unit-IDs suchen' benutzen."))
        self.profile = QComboBox()
        self.profile.addItem(tr("(kein Profil – nur Register lesen)"), "")
        for p in prof_mod.list_profiles():
            self.profile.addItem(p.name + ("" if p.builtin else tr("  [eigenes]")), p.file_name)
        if d and d.profile:
            i = self.profile.findData(d.profile)
            if i < 0:
                self.profile.addItem(tr("{file} (fehlt!)", file=d.profile), d.profile)
                i = self.profile.count() - 1
            self.profile.setCurrentIndex(i)
        self.profile.currentIndexChanged.connect(self._profile_changed)
        self.notes = QPlainTextEdit(d.notes if d else "")
        self.notes.setMaximumHeight(70)

        form = QFormLayout()
        form.addRow(tr("Name:"), self.name)
        form.addRow(tr("IP-Adresse:"), self.host)
        form.addRow(tr("Port:"), self.port)
        form.addRow(tr("Unit-ID:"), self.unit)
        form.addRow(tr("Profil:"), self.profile)
        form.addRow(tr("Notizen:"), self.notes)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(buttons(self))
        self.resize(460, 0)

    def _profile_changed(self):
        fn = self.profile.currentData()
        if not fn:
            return
        try:
            p = prof_mod.load_profile(fn)
        except Exception:
            return
        self.port.setValue(p.default_port)
        self.unit.setValue(p.default_unit_id)
        if not self.name.text().strip():
            self.name.setText(p.manufacturer + (" " + p.model if p.model else ""))

    def accept(self):
        if not self.name.text().strip() or not self.host.text().strip():
            QMessageBox.warning(self, tr("Gerät"), tr("Bitte Name und IP-Adresse eingeben."))
            return
        super().accept()

    def apply_to(self, d: Device) -> Device:
        d.name = self.name.text().strip()
        d.host = self.host.text().strip()
        d.port = self.port.value()
        d.unit_id = self.unit.value()
        d.profile = self.profile.currentData() or ""
        d.notes = self.notes.toPlainText()
        return d


# ---------------------------------------------------------------------------
COLS = ["Name", "Adresse", "Tabelle", "Datentyp", "Anz. Reg.", "Faktor", "Einheit", "Wortfolge",
        "Schreibbar", "Beschreibung"]


class ProfileEditor(QDialog):
    """Tabelle zum Bearbeiten eines Geräteprofils."""

    def __init__(self, parent=None, profile: Profile | None = None):
        super().__init__(parent)
        self.setWindowTitle(tr("Profil bearbeiten"))
        self.profile = profile or Profile(name=tr("Neues Profil"))
        p = self.profile

        self.name = QLineEdit(p.name)
        self.manufacturer = QLineEdit(p.manufacturer)
        self.model = QLineEdit(p.model)
        self.offset = QSpinBox()
        self.offset.setRange(-1, 50000)
        self.offset.setValue(p.address_offset)
        self.offset.setToolTip(
            tr("Wird von jeder Adresse abgezogen, bevor gelesen wird.\n"
            "0 = Adressen sind Protokoll-Adressen (0-basiert)\n"
            "1 = Handbuch zählt ab 1\n"
            "40001 = Handbuch schreibt Holding-Register als 40001, 40002 …\n"
            "30001 = Handbuch schreibt Input-Register als 30001 …"))
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(p.default_port)
        self.unit = QSpinBox()
        self.unit.setRange(0, 255)
        self.unit.setValue(p.default_unit_id)
        self.notes = QPlainTextEdit(p.notes)
        self.notes.setMaximumHeight(60)

        meta = QFormLayout()
        row1 = QHBoxLayout()
        row1.addWidget(self.manufacturer)
        row1.addWidget(QLabel(tr("Modell:")))
        row1.addWidget(self.model)
        row2 = QHBoxLayout()
        row2.addWidget(self.offset)
        row2.addWidget(QLabel(tr("Standard-Port:")))
        row2.addWidget(self.port)
        row2.addWidget(QLabel(tr("Standard-Unit-ID:")))
        row2.addWidget(self.unit)
        meta.addRow(tr("Profilname:"), self.name)
        meta.addRow(tr("Hersteller:"), self._wrap(row1))
        meta.addRow(tr("Adress-Offset:"), self._wrap(row2))
        meta.addRow(tr("Notizen:"), self.notes)

        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in COLS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        for pt in p.points:
            self._add_row(pt)
        self.table.resizeColumnsToContents()

        add = QPushButton(tr("+ Datenpunkt"))
        add.clicked.connect(lambda: self._add_row(Point(name="", address=0)))
        rem = QPushButton(tr("− Entfernen"))
        rem.clicked.connect(self._remove_rows)
        up = QPushButton(tr("▲"))
        up.clicked.connect(lambda: self._move(-1))
        down = QPushButton(tr("▼"))
        down.clicked.connect(lambda: self._move(1))
        tools = QHBoxLayout()
        for b in (add, rem, up, down):
            tools.addWidget(b)
        tools.addStretch()
        if p.builtin:
            tools.addWidget(QLabel(tr("Mitgeliefertes Profil: Beim Speichern entsteht eine eigene Kopie.")))

        lay = QVBoxLayout(self)
        lay.addLayout(meta)
        lay.addLayout(tools)
        lay.addWidget(self.table, 1)
        bb = buttons(self)
        bb.button(QDialogButtonBox.Ok).setText(tr("Speichern"))
        lay.addWidget(bb)
        self.resize(1100, 600)

    @staticmethod
    def _wrap(layout) -> QWidget:
        w = QWidget()
        layout.setContentsMargins(0, 0, 0, 0)
        w.setLayout(layout)
        return w

    def _add_row(self, pt: Point):
        r = self.table.rowCount()
        self.table.insertRow(r)
        self.table.setItem(r, 0, QTableWidgetItem(pt.name))
        self.table.setItem(r, 1, QTableWidgetItem(str(pt.address)))
        self.table.setCellWidget(r, 2, combo({k: k for k in TABLES}, pt.table))
        self.table.setCellWidget(r, 3, combo({k: k for k in TYPE_LABELS}, pt.type))
        self.table.setItem(r, 4, QTableWidgetItem("" if pt.count is None else str(pt.count)))
        self.table.setItem(r, 5, QTableWidgetItem(_num(pt.scale)))
        self.table.setItem(r, 6, QTableWidgetItem(pt.unit))
        self.table.setCellWidget(r, 7, combo({"big": "ABCD", "little": "CDAB"}, pt.word_order))
        chk = QTableWidgetItem()
        chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        chk.setCheckState(Qt.Checked if pt.writable else Qt.Unchecked)
        self.table.setItem(r, 8, chk)
        self.table.setItem(r, 9, QTableWidgetItem(pt.description))
        self.table.item(r, 0).setData(Qt.UserRole, {"offset": pt.offset, "byte_order": pt.byte_order})

    def _remove_rows(self):
        for r in sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True):
            self.table.removeRow(r)

    def _move(self, delta: int):
        r = self.table.currentRow()
        t = r + delta
        if r < 0 or not 0 <= t < self.table.rowCount():
            return
        pts = self._points(validate=False)
        pts[r], pts[t] = pts[t], pts[r]
        self.table.setRowCount(0)
        for p in pts:
            self._add_row(p)
        self.table.selectRow(t)

    def _points(self, validate=True) -> list[Point]:
        pts = []
        for r in range(self.table.rowCount()):
            def txt(c):
                it = self.table.item(r, c)
                return it.text().strip() if it else ""
            name = txt(0)
            extra = (self.table.item(r, 0).data(Qt.UserRole) if self.table.item(r, 0) else None) or {}
            try:
                d = {
                    "name": name, "address": int(txt(1) or 0),
                    "table": self.table.cellWidget(r, 2).currentData(),
                    "type": self.table.cellWidget(r, 3).currentData(),
                    "count": int(txt(4)) if txt(4) else None,
                    "scale": float(txt(5).replace(",", ".") or 1),
                    "unit": txt(6),
                    "word_order": self.table.cellWidget(r, 7).currentData(),
                    "writable": self.table.item(r, 8).checkState() == Qt.Checked,
                    "description": txt(9),
                    "offset": extra.get("offset", 0.0),
                    "byte_order": extra.get("byte_order", "big"),
                }
                if validate and not name:
                    raise ValueError(tr("Name fehlt"))
                pts.append(Point.from_dict(d) if validate else Point(**d))
            except ValueError as e:
                raise ValueError(tr("Zeile {n}: {err}", n=r + 1, err=e)) from e
        return pts

    def accept(self):
        try:
            pts = self._points()
            prof = Profile.from_dict({
                "name": self.name.text().strip() or tr("Profil"),
                "manufacturer": self.manufacturer.text().strip(),
                "model": self.model.text().strip(),
                "notes": self.notes.toPlainText(),
                "address_offset": self.offset.value(),
                "default_port": self.port.value(),
                "default_unit_id": self.unit.value(),
                "points": [p.to_dict() for p in pts],
            })
        except ValueError as e:
            QMessageBox.warning(self, tr("Profil"), str(e))
            return
        prof.file_name = self.profile.file_name
        self.result_file = prof_mod.save_profile(prof)
        self.profile = prof
        super().accept()


def _num(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else str(v)


# ---------------------------------------------------------------------------
class AddPointDialog(QDialog):
    """Ein gelesenes Register als Datenpunkt ins Profil übernehmen."""

    def __init__(self, parent, address: int, table: str, dtype: str, word_order: str, profiles_list):
        super().__init__(parent)
        self.setWindowTitle(tr("Als Datenpunkt ins Profil übernehmen"))
        self.name = QLineEdit()
        self.name.setPlaceholderText(tr("z.B. Batterie Ladezustand"))
        self.address = QSpinBox()
        self.address.setRange(0, 65535)
        self.address.setValue(address)
        self.table = combo(TABLES, table)
        self.dtype = combo(TYPE_LABELS, dtype)
        self.word_order = combo(WORD_ORDERS, word_order)
        self.length = QSpinBox()
        self.length.setRange(1, 120)
        self.length.setValue(8)
        self.length.setSuffix(tr(" Register"))
        self.length.setToolTip(tr("Nur für Text: wie viele Register der Text belegt (2 Zeichen je Register).\n"
                               "Steht im Handbuch meist als 'Länge' oder 'Length (word)'."))
        self.length_label = QLabel(tr("Länge:"))
        self.dtype.currentIndexChanged.connect(self._type_changed)
        self.scale = QDoubleSpinBox()
        self.scale.setDecimals(6)
        self.scale.setRange(-1e9, 1e9)
        self.scale.setValue(1.0)
        self.scale.setToolTip(tr("Rohwert × Faktor = angezeigter Wert. Steht im Handbuch z.B. '0,1 V' → 0.1"))
        self.unit = QLineEdit()
        self.unit.setPlaceholderText(tr("z.B. V, A, W, kWh, %, °C"))
        self.profile = QComboBox()
        for p in profiles_list:
            self.profile.addItem(p.name + (tr(" [mitgeliefert → Kopie]") if p.builtin else ""), p.file_name)
        self.profile.addItem(tr("➕ Neues Profil anlegen …"), "__new__")
        self.new_name = QLineEdit()
        self.new_name.setPlaceholderText(tr("Name des neuen Profils"))
        self.new_name.setVisible(self.profile.currentData() == "__new__")
        self.profile.currentIndexChanged.connect(
            lambda: self.new_name.setVisible(self.profile.currentData() == "__new__"))
        form = QFormLayout()
        form.addRow(tr("Profil:"), self.profile)
        form.addRow(tr(""), self.new_name)
        form.addRow(tr("Name:"), self.name)
        form.addRow(tr("Adresse (Protokoll):"), self.address)
        form.addRow(tr("Tabelle:"), self.table)
        form.addRow(tr("Datentyp:"), self.dtype)
        form.addRow(tr("Wortfolge:"), self.word_order)
        form.addRow(self.length_label, self.length)
        form.addRow(tr("Faktor:"), self.scale)
        form.addRow(tr("Einheit:"), self.unit)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(buttons(self))
        self._type_changed()

    def _type_changed(self):
        is_text = self.dtype.currentData() == "string"
        self.length.setVisible(is_text)
        self.length_label.setVisible(is_text)
        self.word_order.setEnabled(not is_text)
        self.scale.setEnabled(not is_text)

    def accept(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, tr("Datenpunkt"), tr("Bitte einen Namen eingeben."))
            return
        if self.profile.currentData() == "__new__" and not self.new_name.text().strip():
            QMessageBox.warning(self, tr("Datenpunkt"), tr("Bitte einen Namen für das neue Profil eingeben."))
            return
        super().accept()

    def point(self) -> Point:
        return Point(name=self.name.text().strip(), address=self.address.value(),
                     table=self.table.currentData(), type=self.dtype.currentData(),
                     scale=self.scale.value(), unit=self.unit.text().strip(),
                     word_order=self.word_order.currentData(),
                     count=self.length.value() if self.dtype.currentData() == "string" else None)


# ---------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Einstellungen"))
        s = settings_mod.load()

        g1 = QGroupBox(tr("Verbindung"))
        f1 = QFormLayout(g1)
        self.timeout = QDoubleSpinBox()
        self.timeout.setRange(0.2, 30)
        self.timeout.setSuffix(tr(" s"))
        self.timeout.setValue(s.timeout_s)
        self.timeout.setToolTip(tr("Wie lange auf eine Antwort gewartet wird."))
        self.poll = QDoubleSpinBox()
        self.poll.setRange(0.2, 3600)
        self.poll.setSuffix(tr(" s"))
        self.poll.setValue(s.default_poll_s)
        f1.addRow(tr("Antwort-Timeout:"), self.timeout)
        f1.addRow(tr("Standard-Abfrageintervall:"), self.poll)

        g0 = QGroupBox(tr("Sprache"))
        f0 = QFormLayout(g0)
        self.language = QComboBox()
        for key, label in i18n.LANGUAGES.items():
            self.language.addItem(tr(label) if key == "" else label, key)
        self.language.setCurrentIndex(max(0, self.language.findData(s.language)))
        f0.addRow(tr("Sprache / Language:"), self.language)

        g2 = QGroupBox(tr("Schreiben in Geräte"))
        v2 = QVBoxLayout(g2)
        self.write = QCheckBox(tr("Schreiben erlauben"))
        self.write.setChecked(s.write_enabled)
        warn = QLabel(tr("⚠ Schreiben verändert Einstellungen der Anlage (z.B. Leistungsbegrenzung, "
                      "Ladestrom). Nur aktivieren, wenn du weißt, was das Register bewirkt. "
                      "Jeder Schreibvorgang muss zusätzlich bestätigt werden."))
        warn.setWordWrap(True)
        v2.addWidget(self.write)
        v2.addWidget(warn)

        g3 = QGroupBox(tr("Erweitert: Schnittstelle für KI-Assistenten (MCP)"))
        f3 = QFormLayout(g3)
        self.mcp = QCheckBox(tr("MCP-Schnittstelle aktivieren"))
        self.mcp.setChecked(s.mcp_enabled)
        self.mcp_port = QSpinBox()
        self.mcp_port.setRange(1024, 65535)
        self.mcp_port.setValue(s.mcp_port)
        info = QLabel(tr("Optional. Erlaubt einem KI-Assistenten (z.B. Claude Code) auf diesem PC, "
                      "über die App Werte zu lesen, Profile zu pflegen und Aufzeichnungen auszuwerten. "
                      "Nur von diesem PC erreichbar. Schreibversuche müssen hier in der App "
                      "bestätigt werden."))
        info.setWordWrap(True)
        self.mcp_url = QLineEdit()
        self.mcp_url.setReadOnly(True)
        self._update_url()
        self.mcp_port.valueChanged.connect(self._update_url)
        f3.addRow(self.mcp)
        f3.addRow(tr("Port:"), self.mcp_port)
        f3.addRow(tr("Adresse:"), self.mcp_url)
        f3.addRow(info)

        lay = QVBoxLayout(self)
        lay.addWidget(g0)
        lay.addWidget(g1)
        lay.addWidget(g2)
        lay.addWidget(g3)
        lay.addWidget(buttons(self))
        self.resize(520, 0)

    def _update_url(self):
        self.mcp_url.setText(f"http://127.0.0.1:{self.mcp_port.value()}/mcp")

    def accept(self):
        s = settings_mod.load()
        if self.write.isChecked() and not s.write_enabled:
            r = QMessageBox.question(self, tr("Schreiben erlauben"),
                                     tr("Schreiben in Geräte wirklich erlauben?\n\n"
                                     "Falsche Werte können Anlagen fehlerhaft einstellen."))
            if r != QMessageBox.Yes:
                self.write.setChecked(False)
        s.timeout_s = self.timeout.value()
        s.default_poll_s = self.poll.value()
        s.write_enabled = self.write.isChecked()
        s.mcp_enabled = self.mcp.isChecked()
        s.mcp_port = self.mcp_port.value()
        new_lang = self.language.currentData()
        lang_changed = i18n.resolve(new_lang) != i18n.language()
        s.language = new_lang
        settings_mod.save(s)
        super().accept()
        if lang_changed:
            ask_restart(self.parent())


# ---------------------------------------------------------------------------
class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Modbus-Grundlagen"))
        tb = QTextBrowser()
        tb.setOpenExternalLinks(True)
        tb.setHtml(help_html())
        lay = QVBoxLayout(self)
        lay.addWidget(tb)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("Schließen"))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(760, 640)


# ---------------------------------------------------------------------------
def ask_restart(parent) -> None:
    """Nach Sprachwechsel: Neustart anbieten (neue Sprache gilt ab dem nächsten Start)."""
    # Die Frage schon in der neu gewählten Sprache stellen
    en = i18n.resolve(settings_mod.load().language) == "en"
    title = "Restart" if en else "Neu starten"
    text = ("The new language will be used after a restart.\n\nRestart Modbus Reader now?" if en else
            "Die neue Sprache wird nach einem Neustart verwendet.\n\nModbus Reader jetzt neu starten?")
    if QMessageBox.question(parent, title, text) != QMessageBox.Yes:
        return
    args = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    QProcess.startDetached(sys.executable, args)
    if parent is not None:
        parent.close()


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Über Modbus Reader"))
        icon = QLabel()
        if asset("icon.png").exists():
            icon.setPixmap(QPixmap(str(asset("icon.png"))).scaled(
                72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        icon.setAlignment(Qt.AlignTop)
        text = QLabel(
            "<h2 style='margin-bottom:2px'>Modbus Reader</h2>"
            f"<p style='margin-top:0'>{tr('Version {v}', v=__version__)}</p>"
            f"<p>{tr('Modbus TCP auslesen für PV, Speicher, Wärmepumpen, Wallboxen und Zähler.')}</p>"
            f"<p>{tr('Entwickelt von')} <b>{__author__}</b><br>{__copyright__}</p>"
            f"<p>{tr('Lizenz')}: MIT"
            + (f" &nbsp;·&nbsp; <a href='{__url__}'>{__url__}</a>" if __url__ else "") + "</p>"
            f"<p style='color:gray'>{tr('Verwendet Qt/PySide6 (LGPL), pymodbus und pyqtgraph.')}</p>")
        text.setTextFormat(Qt.RichText)
        text.setOpenExternalLinks(True)
        text.setWordWrap(True)
        row = QHBoxLayout()
        row.addWidget(icon)
        row.addSpacing(12)
        row.addWidget(text, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("Schließen"))
        bb.rejected.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.addLayout(row)
        lay.addWidget(bb)
        self.resize(460, 0)
