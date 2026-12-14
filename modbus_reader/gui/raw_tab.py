"""Reiter 'Register lesen': beliebige Adressen lesen, in allen Deutungen anzeigen, schreiben."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..i18n import tr
from .. import profiles as prof_mod
from .. import settings as settings_mod
from ..client import get_connection
from ..decode import (
    TYPE_LABELS, decode, encode, format_value, interpretations, is_not_available, plausible_float,
    register_count,
)
from ..profiles import TABLES
from . import theme
from .dialogs import WORD_ORDERS, AddPointDialog, combo
from .workers import run_task

REG_COLS = [
    ("address", "Adresse", None, None),
    ("hex", "Hex", None, None),
    ("uint16", "uint16", "uint16", "big"),
    ("int16", "int16", "int16", "big"),
    ("ascii", "Text", "string", "big"),
    ("float32_ABCD", "float32 ABCD", "float32", "big"),
    ("float32_CDAB", "float32 CDAB", "float32", "little"),
    ("uint32_ABCD", "uint32 ABCD", "uint32", "big"),
    ("uint32_CDAB", "uint32 CDAB", "uint32", "little"),
    ("int32_ABCD", "int32 ABCD", "int32", "big"),
    ("int32_CDAB", "int32 CDAB", "int32", "little"),
]
COL_TIPS = {
    "uint16": "Ganzzahl ohne Vorzeichen (0…65535) aus einem Register",
    "int16": "Ganzzahl mit Vorzeichen (−32768…32767) aus einem Register",
    "ascii": "Die zwei Bytes als Text-Zeichen (für Seriennummern, Modellnamen)",
    "float32_ABCD": "Kommazahl aus diesem + nächstem Register, Standard-Reihenfolge",
    "float32_CDAB": "Kommazahl aus diesem + nächstem Register, Wörter getauscht",
    "uint32_ABCD": "32-Bit-Ganzzahl aus diesem + nächstem Register",
    "uint32_CDAB": "32-Bit-Ganzzahl, Wörter getauscht",
    "int32_ABCD": "32-Bit-Ganzzahl mit Vorzeichen",
    "int32_CDAB": "32-Bit-Ganzzahl mit Vorzeichen, Wörter getauscht",
}
ADDR_MODES = {
    "protocol": "Protokoll-Adresse (ab 0)",
    "one": "Handbuch zählt ab 1",
    "prefix": "Handbuch mit Vorsatz (40001 / 30001 …)",
}
PREFIX = {"holding": 40001, "input": 30001, "coil": 1, "discrete": 10001}
# Anzeige-Datentyp: "all" = alle Deutungen nebeneinander (Standard)
VIEW_TYPES = {"all": "Alle Deutungen (Standard)",
              **{k: v for k, v in TYPE_LABELS.items() if k != "bool"}}


class RawTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.last: dict | None = None
        self._typed_rows: list[int] = []

        # --- Verbindung ---
        self.host = QLineEdit()
        self.host.setPlaceholderText(tr("IP-Adresse"))
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(502)
        self.unit = QSpinBox()
        self.unit.setRange(0, 255)
        self.unit.setValue(1)
        self.unit.setToolTip(tr("Unit-ID / Slave-ID. Meist 1, SMA 3."))

        # --- Anfrage ---
        self.table_sel = combo(TABLES, "holding")
        self.table_sel.currentIndexChanged.connect(self._update_proto)
        self.addr_mode = combo(ADDR_MODES, "protocol")
        self.addr_mode.setToolTip(tr("So, wie die Adresse im Handbuch steht. Die App rechnet sie um."))
        self.addr_mode.currentIndexChanged.connect(self._update_proto)
        self.address = QSpinBox()
        self.address.setRange(0, 99999)
        self.address.valueChanged.connect(self._update_proto)
        self.count = QSpinBox()
        self.count.setRange(1, 120)
        self.count.setValue(10)
        self.count.setToolTip(tr("Anzahl Register ab der Startadresse (max. 120 pro Anfrage)."))
        self.proto_label = QLabel()
        self.btn_read = QPushButton(tr("Lesen"))
        self.btn_read.setDefault(True)
        theme.set_primary(self.btn_read)
        self.btn_read.clicked.connect(self.read)
        self.auto = QCheckBox(tr("automatisch alle"))
        self.auto_s = QDoubleSpinBox()
        self.auto_s.setRange(0.5, 600)
        self.auto_s.setValue(2)
        self.auto_s.setSuffix(tr(" s"))
        self.auto.toggled.connect(self._toggle_auto)

        # --- Anzeige-Datentyp (wie im Profil) ---
        self.v_type = combo(VIEW_TYPES, "all")
        self.v_type.setToolTip(tr("Wie die Register gedeutet werden. Standard: alle gängigen Deutungen "
                               "nebeneinander. Mit einem festen Datentyp wird so angezeigt, wie es "
                               "auch ein Profil-Datenpunkt tun würde."))
        self.v_order = combo(WORD_ORDERS, "big")
        self.v_scale_label = QLabel(tr("Faktor:"))
        self.v_scale = QDoubleSpinBox()
        self.v_scale.setDecimals(6)
        self.v_scale.setRange(-1e9, 1e9)
        self.v_scale.setValue(1)
        self.v_scale.setToolTip(tr("Faktor wie im Profil: angezeigt wird Rohwert × Faktor."))
        self.v_length_label = QLabel(tr("Länge:"))
        self.v_length = QSpinBox()
        self.v_length.setRange(1, 120)
        self.v_length.setValue(8)
        self.v_length.setToolTip(tr("Textlänge in Registern (2 Zeichen pro Register)."))
        self.v_type.currentIndexChanged.connect(self._view_changed)
        self.v_order.currentIndexChanged.connect(self._view_changed)
        self.v_scale.valueChanged.connect(self._view_changed)
        self.v_length.valueChanged.connect(self._view_changed)

        grid = QGridLayout()
        grid.addWidget(QLabel(tr("IP:")), 0, 0)
        grid.addWidget(self.host, 0, 1)
        grid.addWidget(QLabel(tr("Port:")), 0, 2)
        grid.addWidget(self.port, 0, 3)
        grid.addWidget(QLabel(tr("Unit-ID:")), 0, 4)
        grid.addWidget(self.unit, 0, 5)
        grid.addWidget(QLabel(tr("Tabelle:")), 1, 0)
        grid.addWidget(self.table_sel, 1, 1)
        grid.addWidget(QLabel(tr("Zählweise:")), 1, 2)
        grid.addWidget(self.addr_mode, 1, 3, 1, 3)
        grid.addWidget(QLabel(tr("Adresse:")), 2, 0)
        addr_row = QHBoxLayout()
        addr_row.addWidget(self.address)
        addr_row.addWidget(self.proto_label)
        addr_row.addStretch()
        grid.addLayout(addr_row, 2, 1)
        grid.addWidget(QLabel(tr("Anzahl:")), 2, 2)
        grid.addWidget(self.count, 2, 3)
        btns = QHBoxLayout()
        btns.addWidget(self.btn_read)
        btns.addWidget(self.auto)
        btns.addWidget(self.auto_s)
        grid.addLayout(btns, 2, 4, 1, 2)
        grid.addWidget(QLabel(tr("Datentyp:")), 3, 0)
        grid.addWidget(self.v_type, 3, 1)
        view_row = QHBoxLayout()
        view_row.addWidget(self.v_order)
        view_row.addWidget(self.v_scale_label)
        view_row.addWidget(self.v_scale)
        view_row.addWidget(self.v_length_label)
        view_row.addWidget(self.v_length)
        view_row.addStretch()
        grid.addLayout(view_row, 3, 2, 1, 4)
        grid.setColumnStretch(1, 1)

        # --- Ergebnis ---
        self.result = QTableWidget(0, len(REG_COLS))
        self.result.setHorizontalHeaderLabels([tr(c[1]) for c in REG_COLS])
        for i, c in enumerate(REG_COLS):
            if c[0] in COL_TIPS:
                self.result.horizontalHeaderItem(i).setToolTip(tr(COL_TIPS[c[0]]))
        self.result.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.result.setSelectionMode(QAbstractItemView.SingleSelection)
        self.result.setShowGrid(False)
        self.result.verticalHeader().setDefaultSectionSize(28)
        self.result.verticalHeader().setVisible(False)
        self.result.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.result.itemSelectionChanged.connect(self._cell_selected)

        hint = QLabel(tr("Tipp: Grün markierte Kommazahlen sehen plausibel aus. Klicke die Zelle mit dem "
                      "sinnvollen Wert an (z.B. 230,1 bei einer Spannung) und übernimm sie ins Profil."))
        hint.setWordWrap(True)
        hint.setObjectName("hint")
        self.btn_add = QPushButton(tr("Ausgewählte Zelle ins Profil übernehmen …"))
        self.btn_add.setEnabled(False)
        self.btn_add.clicked.connect(self._add_to_profile)
        res_bar = QHBoxLayout()
        res_bar.addWidget(hint, 1)
        res_bar.addWidget(self.btn_add)

        # --- Schreiben ---
        self.write_box = QGroupBox(tr("Schreiben"))
        self.w_type = combo(TYPE_LABELS, "uint16")
        self.w_order = combo(WORD_ORDERS, "big")
        self.w_value = QLineEdit()
        self.w_value.setPlaceholderText(tr("Wert (bei Coils: 1/0)"))
        self.w_scale = QDoubleSpinBox()
        self.w_scale.setDecimals(6)
        self.w_scale.setRange(-1e9, 1e9)
        self.w_scale.setValue(1)
        self.w_scale.setToolTip(tr("Faktor wie im Profil: geschrieben wird Wert ÷ Faktor."))
        self.btn_write = QPushButton(tr("Schreiben …"))
        self.btn_write.clicked.connect(self._write)
        self.write_lock = QLabel(tr("🔒 Schreiben ist gesperrt (Einstellungen → 'Schreiben erlauben')."))
        wl = QHBoxLayout(self.write_box)
        wl.addWidget(QLabel(tr("an obige Adresse, Typ:")))
        wl.addWidget(self.w_type)
        wl.addWidget(self.w_order)
        wl.addWidget(QLabel(tr("Faktor:")))
        wl.addWidget(self.w_scale)
        wl.addWidget(QLabel(tr("Wert:")))
        wl.addWidget(self.w_value, 1)
        wl.addWidget(self.btn_write)
        wl.addWidget(self.write_lock)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 10)
        lay.setSpacing(10)
        lay.addLayout(grid)
        lay.addWidget(self.result, 1)
        lay.addLayout(res_bar)
        lay.addWidget(self.write_box)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.read)
        self.busy = False
        self._update_proto()
        self._update_view_controls()
        self.refresh_write_state()

    # ------------------------------------------------------------------
    def set_device(self, device):
        if device is None:
            return
        self.host.setText(device.host)
        self.port.setValue(device.port)
        self.unit.setValue(device.unit_id)

    def refresh_write_state(self):
        on = settings_mod.load().write_enabled
        for w in (self.w_type, self.w_order, self.w_value, self.w_scale, self.btn_write):
            w.setEnabled(on)
        self.write_lock.setVisible(not on)

    def protocol_address(self) -> int:
        a, mode, t = self.address.value(), self.addr_mode.currentData(), self.table_sel.currentData()
        if mode == "one":
            return a - 1
        if mode == "prefix":
            return a - PREFIX[t]
        return a

    def _update_proto(self):
        mode = self.addr_mode.currentData()
        pa = self.protocol_address()
        if mode == "protocol":
            self.proto_label.setText(tr(""))
        elif 0 <= pa <= 65535:
            self.proto_label.setText(tr("→ Protokoll-Adresse {addr}", addr=pa))
            self.proto_label.setObjectName("subtitle")
            self.proto_label.setStyleSheet("")
        else:
            self.proto_label.setText(tr("→ {addr} ungültig – passt die Tabelle zur Handbuch-Adresse?", addr=pa))
            self.proto_label.setStyleSheet(f"color: {theme.hex_('danger')};")

    def _update_view_controls(self):
        dtype = self.v_type.currentData()
        typed = dtype != "all"
        numeric = typed and dtype != "string"
        self.v_order.setVisible(numeric and register_count(dtype) > 1)
        self.v_scale_label.setVisible(numeric)
        self.v_scale.setVisible(numeric)
        self.v_length_label.setVisible(dtype == "string")
        self.v_length.setVisible(dtype == "string")

    def _view_changed(self, *_):
        self._update_view_controls()
        dtype = self.v_type.currentData()
        if dtype != "all" and dtype != "string":
            self.w_type.setCurrentIndex(self.w_type.findData(dtype))
            self.w_order.setCurrentIndex(self.w_order.findData(self.v_order.currentData()))
            self.w_scale.setValue(self.v_scale.value())
        if self.last:
            self._render()

    def is_typed_view(self) -> bool:
        return (self.v_type.currentData() != "all" and self.last is not None
                and self.last["table"] in ("holding", "input"))

    def _row_address(self, row: int) -> int:
        if self.is_typed_view():
            return self._typed_rows[row]
        return self.last["addr"] + row

    # ------------------------------------------------------------------
    def read(self):
        if self.busy:
            return
        host = self.host.text().strip()
        if not host:
            QMessageBox.information(self, tr("Lesen"), tr("Bitte eine IP-Adresse eingeben "
                                    "(oder links ein Gerät auswählen)."))
            self.auto.setChecked(False)
            return
        addr = self.protocol_address()
        if not 0 <= addr <= 65535:
            self.mw.status(tr("Ungültige Adresse."), error=True)
            return
        table, count, port, unit = self.table_sel.currentData(), self.count.value(), self.port.value(), self.unit.value()
        self.busy = True
        self.btn_read.setEnabled(False)
        run_task(lambda: get_connection(host, port).read(table, addr, count, unit),
                 on_done=lambda regs: self._show(regs, table, addr),
                 on_error=self._on_error)

    def _on_error(self, msg):
        self.busy = False
        self.btn_read.setEnabled(True)
        self.result.setRowCount(0)
        self.mw.status(msg, error=True)
        self.mw.log(tr("Lesen fehlgeschlagen: {msg}", msg=msg), error=True)
        if not self.auto.isChecked():
            QMessageBox.warning(self, tr("Lesen fehlgeschlagen"), msg)

    def _show(self, regs, table, addr):
        self.busy = False
        self.btn_read.setEnabled(True)
        self.last = {"regs": regs, "table": table, "addr": addr}
        self.mw.status(tr("{n} Werte ab Adresse {addr} gelesen.", n=len(regs), addr=addr))
        self._render()

    def _render(self):
        regs, table, addr = self.last["regs"], self.last["table"], self.last["addr"]
        sel = self.result.currentIndex()
        if table in ("coil", "discrete"):
            self.result.setColumnCount(2)
            self.result.setHorizontalHeaderLabels([tr("Adresse"), tr("Wert")])
            self.result.setRowCount(len(regs))
            for i, v in enumerate(regs):
                self.result.setItem(i, 0, QTableWidgetItem(str(addr + i)))
                self.result.setItem(i, 1, QTableWidgetItem(tr("EIN (1)") if v else tr("AUS (0)")))
            return
        if self.is_typed_view():
            self._render_typed(regs, addr)
        else:
            self._render_all(regs, addr)
        if sel.isValid() and sel.row() < self.result.rowCount() and sel.column() < self.result.columnCount():
            self.result.setCurrentCell(sel.row(), sel.column())

    def _render_typed(self, regs, addr):
        """Register mit einem festen Datentyp deuten – genau wie ein Profil-Datenpunkt."""
        dtype = self.v_type.currentData()
        wo = self.v_order.currentData()
        scale = self.v_scale.value()
        n = self.v_length.value() if dtype == "string" else register_count(dtype)
        self.result.setColumnCount(3)
        self.result.setHorizontalHeaderLabels([tr("Adresse"), tr("Register (Hex)"), VIEW_TYPES[dtype].split(" –")[0]])
        self._typed_rows = []
        rows = []
        for i in range(0, len(regs), n):
            chunk = regs[i:i + n]
            if len(chunk) < n:
                text = tr("– (braucht {n} Register, nur {m} gelesen)", n=n, m=len(chunk))
                muted = True
            elif is_not_available(chunk, dtype, wo):
                text, muted = tr("n. v."), True
            else:
                v = decode(chunk, dtype, wo, scale=scale)
                text = format_value(v, 4) if isinstance(v, float) else str(v)
                muted = False
            hexs = " ".join(f"{r:04X}" for r in chunk)
            rows.append((addr + i, hexs, text, muted))
            self._typed_rows.append(addr + i)
        self.result.setRowCount(len(rows))
        for r, (a, hexs, text, muted) in enumerate(rows):
            self.result.setItem(r, 0, QTableWidgetItem(str(a)))
            self.result.setItem(r, 1, QTableWidgetItem(hexs))
            it = QTableWidgetItem(text)
            if dtype != "string":
                it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if muted:
                it.setForeground(theme.color("muted"))
            self.result.setItem(r, 2, it)

    def _render_all(self, regs, addr):
        self.result.setColumnCount(len(REG_COLS))
        self.result.setHorizontalHeaderLabels([tr(c[1]) for c in REG_COLS])
        for i, c in enumerate(REG_COLS):
            if c[0] in COL_TIPS:
                self.result.horizontalHeaderItem(i).setToolTip(tr(COL_TIPS[c[0]]))
        rows = interpretations(regs, addr)
        self.result.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, (key, _, _, _) in enumerate(REG_COLS):
                v = row.get(key, "")
                it = QTableWidgetItem(format_value(v, 4) if isinstance(v, float) else str(v))
                if key.startswith("float32") and isinstance(v, float) and plausible_float(v) and v != 0:
                    it.setBackground(theme.color("success_bg"))
                    it.setForeground(theme.color("success"))
                if key not in ("ascii", "hex", "address"):
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.result.setItem(r, c, it)

    def _toggle_auto(self, on):
        if on:
            self.timer.start(int(self.auto_s.value() * 1000))
            self.read()
        else:
            self.timer.stop()

    # ------------------------------------------------------------------
    def _cell_selected(self):
        self.btn_add.setEnabled(self.last is not None and self.result.currentRow() >= 0)
        c = self.result.currentColumn()
        if self.is_typed_view():
            return
        if self.last and self.last["table"] in ("holding", "input") and 0 <= c < len(REG_COLS):
            key, _, dtype, wo = REG_COLS[c]
            if dtype and dtype != "string":
                self.w_type.setCurrentIndex(self.w_type.findData(dtype))
                self.w_order.setCurrentIndex(self.w_order.findData(wo))

    def _guess_text_length(self, row: int) -> int:
        """Vorschlag: Register ab ``row`` zählen, bis der Text endet (0x0000 oder kein Zeichen)."""
        regs = self.last["regs"]
        n = 0
        for reg in regs[row:]:
            hi, lo = reg >> 8, reg & 0xFF
            if reg in (0, 0xFFFF) or not (32 <= hi < 127):
                break
            n += 1
            if not (32 <= lo < 127):
                break
        return max(1, n)

    def _add_to_profile(self):
        if not self.last:
            return
        r, c = self.result.currentRow(), self.result.currentColumn()
        addr = self._row_address(r)
        table = self.last["table"]
        dtype, wo = "uint16", "big"
        typed = self.is_typed_view()
        if table in ("coil", "discrete"):
            dtype = "bool"
        elif typed:
            dtype, wo = self.v_type.currentData(), self.v_order.currentData()
        elif 0 <= c < len(REG_COLS) and REG_COLS[c][2]:
            dtype, wo = REG_COLS[c][2], REG_COLS[c][3]
        dlg = AddPointDialog(self, addr, table, dtype, wo, prof_mod.list_profiles())
        dev = self.mw.current_device()
        if dev and dev.profile:
            i = dlg.profile.findData(dev.profile)
            if i >= 0:
                dlg.profile.setCurrentIndex(i)
        if typed:
            if dtype == "string":
                dlg.length.setValue(self.v_length.value())
            else:
                dlg.scale.setValue(self.v_scale.value())
        elif dtype == "string":
            dlg.length.setValue(self._guess_text_length(r))
        if dlg.exec():
            pt = dlg.point()
            fname = dlg.profile.currentData()
            if fname == "__new__":
                prof = prof_mod.Profile(name=dlg.new_name.text().strip())
                fname = None
            else:
                prof = prof_mod.load_profile(fname)
            # Adresse im Profil in dessen Zählweise speichern
            pt.address = pt.address + prof.address_offset
            if any(p.name == pt.name for p in prof.points):
                QMessageBox.warning(self, tr("Profil"), tr("Im Profil gibt es schon '{name}'.", name=pt.name))
                return
            prof.points.append(pt)
            saved = prof_mod.save_profile(prof, fname)
            self.mw.log(tr("Datenpunkt '{name}' (Adresse {addr}, {dtype}) im Profil '{profile}' gespeichert.",
                           name=pt.name, addr=addr, dtype=dtype, profile=prof.name))
            self.mw.profile_saved(saved)

    # ------------------------------------------------------------------
    def _write(self):
        host = self.host.text().strip()
        table = self.table_sel.currentData()
        if table not in ("holding", "coil"):
            QMessageBox.information(self, tr("Schreiben"), tr("Schreiben geht nur in Holding-Register und Coils."))
            return
        addr = self.protocol_address()
        text = self.w_value.text().strip()
        if not host or not text:
            return
        dtype = "bool" if table == "coil" else self.w_type.currentData()
        try:
            value = text if dtype == "string" else text.replace(",", ".")
            regs = encode(value, dtype, self.w_order.currentData(), scale=self.w_scale.value(),
                          count=max(1, (len(text) + 1) // 2))
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, tr("Schreiben"), tr("Ungültiger Wert: {err}", err=e))
            return
        self.mw.write_with_confirm(host, self.port.value(), self.unit.value(), table, addr, regs,
                                   tr("{value} als {dtype}", value=text, dtype=dtype), source="App", on_done=self.read)
