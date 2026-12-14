"""Reiter 'Scanner': Geräte im Netz finden, Unit-IDs suchen, SunSpec erkennen, Register scannen."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton,
    QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt

from ..i18n import tr
from .. import scanner
from .. import settings as settings_mod
from ..client import get_connection
from ..decode import ascii_of
from ..profiles import TABLES
from . import theme
from .dialogs import combo
from .workers import new_cancel, run_task


class ScannerTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.cancel = None

        # --- 1. Netzwerk ---
        g1 = QGroupBox(tr("1. Geräte im Netzwerk suchen"))
        self.subnet = QComboBox()
        self.subnet.setEditable(True)
        last = settings_mod.load().last_subnet
        subs = scanner.local_subnets()
        if last and last not in subs:
            subs.insert(0, last)
        self.subnet.addItems(subs or ["192.168.178.0/24"])
        self.subnet.setToolTip(tr("Netzbereich, z.B. 192.168.178.0/24 (alle .1 bis .254) "
                               "oder 192.168.1.10-60"))
        self.net_port = QSpinBox()
        self.net_port.setRange(1, 65535)
        self.net_port.setValue(502)
        self.btn_net = QPushButton(tr("Netz durchsuchen"))
        self.btn_net.clicked.connect(self.scan_net)
        self.hosts = QListWidget()
        self.hosts.itemSelectionChanged.connect(self._host_selected)
        l1 = QGridLayout(g1)
        l1.addWidget(QLabel(tr("Bereich:")), 0, 0)
        l1.addWidget(self.subnet, 0, 1)
        l1.addWidget(QLabel(tr("Port:")), 0, 2)
        l1.addWidget(self.net_port, 0, 3)
        l1.addWidget(self.btn_net, 0, 4)
        l1.addWidget(QLabel(tr("Gefunden (Port offen):")), 1, 0, 1, 5)
        l1.addWidget(self.hosts, 2, 0, 1, 5)

        # --- 2. Gerät untersuchen ---
        g2 = QGroupBox(tr("2. Gerät untersuchen"))
        self.host = QLineEdit()
        self.host.setPlaceholderText(tr("IP (oben auswählen oder eintippen)"))
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(502)
        self.id_from = QSpinBox()
        self.id_from.setRange(0, 255)
        self.id_from.setValue(1)
        self.id_to = QSpinBox()
        self.id_to.setRange(0, 255)
        self.id_to.setValue(247)
        self.btn_ids = QPushButton(tr("Unit-IDs suchen"))
        self.btn_ids.setToolTip(tr("Fragt jede Unit-ID kurz an. Dauert bei 247 IDs ca. 1–3 Minuten, "
                                "wenn das Gerät nicht antwortet. Tipp: erst 1–10 probieren."))
        self.btn_ids.clicked.connect(self.scan_ids)
        self.units = QListWidget()
        self.units.itemSelectionChanged.connect(self._unit_selected)
        self.unit = QSpinBox()
        self.unit.setRange(0, 255)
        self.unit.setValue(1)
        self.btn_sunspec = QPushButton(tr("SunSpec erkennen"))
        self.btn_sunspec.setToolTip(tr("Prüft, ob das Gerät den SunSpec-Standard spricht (viele Wechselrichter) "
                                    "und liest Hersteller, Modell, Seriennummer."))
        self.btn_sunspec.clicked.connect(self.sunspec)
        self.btn_take = QPushButton(tr("Als Gerät ins Projekt übernehmen …"))
        self.btn_take.clicked.connect(self.take_device)
        self.info = QPlainTextEdit()
        self.info.setReadOnly(True)
        self.info.setMaximumHeight(140)
        l2 = QGridLayout(g2)
        l2.addWidget(QLabel(tr("IP:")), 0, 0)
        l2.addWidget(self.host, 0, 1)
        l2.addWidget(QLabel(tr("Port:")), 0, 2)
        l2.addWidget(self.port, 0, 3)
        ids = QHBoxLayout()
        ids.addWidget(QLabel(tr("Unit-IDs von")))
        ids.addWidget(self.id_from)
        ids.addWidget(QLabel(tr("bis")))
        ids.addWidget(self.id_to)
        ids.addWidget(self.btn_ids)
        ids.addStretch()
        l2.addLayout(ids, 1, 0, 1, 4)
        l2.addWidget(self.units, 2, 0, 1, 4)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("Unit-ID:")))
        row.addWidget(self.unit)
        row.addWidget(self.btn_sunspec)
        row.addWidget(self.btn_take)
        row.addStretch()
        l2.addLayout(row, 3, 0, 1, 4)
        l2.addWidget(self.info, 4, 0, 1, 4)

        # --- 3. Register-Scan ---
        g3 = QGroupBox(tr("3. Register-Bereich abtasten (welche Adressen gibt es?)"))
        self.r_table = combo(TABLES, "holding")
        self.r_start = QSpinBox()
        self.r_start.setRange(0, 65535)
        self.r_end = QSpinBox()
        self.r_end.setRange(0, 65535)
        self.r_end.setValue(199)
        self.btn_regs = QPushButton(tr("Bereich abtasten"))
        self.btn_regs.clicked.connect(self.scan_regs)
        self.btn_open = QPushButton(tr("Auswahl im Bereich 'Register' öffnen"))
        self.btn_open.clicked.connect(self.open_in_raw)
        self.regs = QTableWidget(0, 4)
        self.regs.setHorizontalHeaderLabels([tr("Adresse"), "uint16", "Hex", tr("Text")])
        self.regs.verticalHeader().setVisible(False)
        self.regs.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.regs.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.regs.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        l3 = QVBoxLayout(g3)
        r3 = QHBoxLayout()
        r3.addWidget(QLabel(tr("Tabelle:")))
        r3.addWidget(self.r_table)
        r3.addWidget(QLabel(tr("von")))
        r3.addWidget(self.r_start)
        r3.addWidget(QLabel(tr("bis")))
        r3.addWidget(self.r_end)
        r3.addWidget(self.btn_regs)
        r3.addStretch()
        r3.addWidget(self.btn_open)
        l3.addLayout(r3)
        l3.addWidget(QLabel(tr("Nutzt IP, Port und Unit-ID aus Abschnitt 2. Nur Adressen mit Antwort werden gelistet.")))
        l3.addWidget(self.regs)

        # --- Fortschritt ---
        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        self.progress_text = QLabel()
        self.btn_cancel = QPushButton(tr("Abbrechen"))
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._cancel)
        pr = QHBoxLayout()
        pr.addWidget(self.progress, 1)
        pr.addWidget(self.progress_text)
        pr.addWidget(self.btn_cancel)

        top = QHBoxLayout()
        top.addWidget(g1, 2)
        top.addWidget(g2, 3)
        for b in (self.btn_net, self.btn_ids, self.btn_regs):
            theme.set_primary(b)
        self.regs.setShowGrid(False)
        self.regs.verticalHeader().setDefaultSectionSize(26)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 10, 18, 10)
        lay.setSpacing(8)
        lay.addLayout(pr)
        lay.addLayout(top, 3)
        lay.addWidget(g3, 2)

    # ------------------------------------------------------------------
    def _busy(self, on: bool):
        for b in (self.btn_net, self.btn_ids, self.btn_regs, self.btn_sunspec):
            b.setEnabled(not on)
        self.btn_cancel.setEnabled(on)
        if not on:
            self.cancel = None

    def _cancel(self):
        if self.cancel:
            self.cancel.set()
            self.progress_text.setText(tr("wird abgebrochen …"))

    def _progress(self, done, total, text):
        self.progress.setMaximum(max(total, 1))
        self.progress.setValue(done)
        if text:
            self.progress_text.setText(text)

    def _err(self, msg):
        self._busy(False)
        self.progress_text.setText(tr("Fehler"))
        self.mw.log(msg, error=True)
        QMessageBox.warning(self, tr("Scanner"), msg)

    # ------------------------------------------------------------------
    def scan_net(self):
        net = self.subnet.currentText().strip()
        s = settings_mod.load()
        s.last_subnet = net
        settings_mod.save(s)
        self.hosts.clear()
        self.cancel = new_cancel()
        self._busy(True)
        self.mw.log(tr("Netz-Suche in {net}, Port {port} …", net=net, port=self.net_port.value()))

        def done(found):
            self._busy(False)
            self.progress_text.setText(tr("{n} Gerät(e) gefunden", n=len(found)))
            for h in found:
                self.hosts.addItem(QListWidgetItem(h))
            if not found:
                QMessageBox.information(self, tr("Netz-Suche"),
                                        tr("Kein Gerät mit offenem Port gefunden.\n\n"
                                        "• Ist Modbus TCP im Gerät aktiviert?\n"
                                        "• Ist der PC im selben Netz (gleicher Adressbereich)?\n"
                                        "• Nutzt das Gerät einen anderen Port als 502?"))
            self.mw.log(tr("Netz-Suche fertig: {result}", result=", ".join(found) or tr("nichts gefunden")))

        run_task(scanner.scan_network, net, self.net_port.value(), cancel=self.cancel,
                 on_done=done, on_error=self._err, on_progress=self._progress)

    def _host_selected(self):
        it = self.hosts.currentItem()
        if it:
            self.host.setText(it.text())
            self.port.setValue(self.net_port.value())

    def scan_ids(self):
        host = self.host.text().strip()
        if not host:
            return
        a, b = self.id_from.value(), self.id_to.value()
        if b < a:
            a, b = b, a
        self.units.clear()
        self.cancel = new_cancel()
        self._busy(True)
        self.mw.log(tr("Unit-ID-Suche {host}:{port} IDs {a}–{b} …", host=host, port=self.port.value(), a=a, b=b))

        def done(found):
            self._busy(False)
            self.progress_text.setText(tr("{n} Unit-ID(s) antworten", n=len(found)))
            for f in found:
                it = QListWidgetItem(f"Unit-ID {f['unit_id']}: {f['info']}")
                it.setData(Qt.UserRole, f["unit_id"])
                self.units.addItem(it)
            if found:
                self.unit.setValue(found[0]["unit_id"])
            if len(found) > 20:
                self.info.setPlainText(tr("Sehr viele IDs antworten – das Gerät/Gateway antwortet vermutlich "
                                       "auf jede ID. Dann die Unit-ID aus dem Handbuch verwenden."))
            self.mw.log(tr("Unit-ID-Suche fertig: {ids}", ids=[f['unit_id'] for f in found]))

        run_task(scanner.scan_unit_ids, host, self.port.value(), range(a, b + 1), cancel=self.cancel,
                 on_done=done, on_error=self._err, on_progress=self._progress)

    def _unit_selected(self):
        it = self.units.currentItem()
        if it:
            self.unit.setValue(it.data(Qt.UserRole))

    def sunspec(self):
        host = self.host.text().strip()
        if not host:
            return
        port, unit = self.port.value(), self.unit.value()
        self._busy(True)
        self.progress_text.setText(tr("SunSpec-Erkennung …"))

        def done(info):
            self._busy(False)
            self.progress_text.setText(tr(""))
            if not info:
                self.info.setPlainText(tr("Kein SunSpec gefunden (bei Adresse 40000, 0 und 50000).\n"
                                       "Entweder spricht das Gerät kein SunSpec, es ist im Gerät nicht "
                                       "aktiviert, oder die Unit-ID stimmt nicht."))
                return
            lines = [tr("SunSpec gefunden ab Adresse {addr}", addr=info['base']),
                     tr("Hersteller: {v}", v=info['manufacturer']), tr("Modell: {v}", v=info['model']),
                     tr("Firmware: {v}", v=info['version']), tr("Seriennummer: {v}", v=info['serial']), "",
                     tr("Enthaltene Modelle (Datenblöcke):")]
            for m in info["models"]:
                lines.append(tr("  Modell {id} – {name}  (ab Adresse {addr}, Länge {len})", id=m['id'],
                                name=tr(m['name']), addr=m['address'], len=m['length']))
            self.info.setPlainText("\n".join(lines))
            self.mw.log(tr("SunSpec erkannt: {v}", v=f"{info['manufacturer']} {info['model']}"))

        run_task(lambda: scanner.detect_sunspec(get_connection(host, port), unit),
                 on_done=done, on_error=self._err)

    def take_device(self):
        host = self.host.text().strip()
        if not host:
            return
        self.mw.add_device(host=host, port=self.port.value(), unit_id=self.unit.value())

    def scan_regs(self):
        host = self.host.text().strip()
        if not host:
            QMessageBox.information(self, tr("Register-Scan"), tr("Bitte in Abschnitt 2 eine IP eingeben."))
            return
        a, b = self.r_start.value(), self.r_end.value()
        if b < a:
            a, b = b, a
        if b - a > 5000:
            QMessageBox.information(self, tr("Register-Scan"), tr("Bitte höchstens 5000 Adressen auf einmal."))
            return
        port, unit, table = self.port.value(), self.unit.value(), self.r_table.currentData()
        self.regs.setRowCount(0)
        self.cancel = new_cancel()
        self._busy(True)
        cancel = self.cancel

        def done(found):
            self._busy(False)
            self.progress_text.setText(tr("{n} Adressen antworten", n=len(found)))
            self.regs.setRowCount(len(found))
            for r, (addr, v) in enumerate(sorted(found.items())):
                for c, t in enumerate((str(addr), str(v), f"0x{v:04X}", ascii_of(v))):
                    self.regs.setItem(r, c, QTableWidgetItem(t))
            self.mw.log(tr("Register-Scan {table} {a}–{b}: {n} Adressen antworten", table=table, a=a, b=b, n=len(found)))

        run_task(lambda progress: scanner.scan_registers(get_connection(host, port), unit, table, a, b,
                                                         progress=progress, cancel=cancel),
                 on_done=done, on_error=self._err, on_progress=self._progress)

    def open_in_raw(self):
        r = self.regs.currentRow()
        addr = int(self.regs.item(r, 0).text()) if r >= 0 else self.r_start.value()
        self.mw.open_raw(self.host.text().strip(), self.port.value(), self.unit.value(),
                         self.r_table.currentData(), addr)
