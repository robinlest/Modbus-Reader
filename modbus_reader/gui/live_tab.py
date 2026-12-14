"""Bereich 'Live': Profil-Datenpunkte zyklisch lesen, anzeigen, aufzeichnen."""
from __future__ import annotations

import time
from collections import deque

import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QBrush
from PySide6.QtWidgets import (
    QAbstractItemView, QDoubleSpinBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel, QMenu, QMessageBox,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..i18n import tr
from .. import profiles as prof_mod
from .. import settings as settings_mod
from ..client import get_connection, read_points
from ..decode import encode, format_value
from ..recorder import Recorder
from . import theme
from .widgets import flat_tool_button
from .workers import run_task

COLS = ["Name", "Wert", "Einheit", "Adresse", "Tabelle / Typ", "Hinweis", "Rohdaten (hex | dezimal)"]
RAW_COL = 6
MUTED_COLS = (2, 3, 4, 5, 6)
WRITABLE_MARK = "  ✎"


class LiveTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.project = None
        self.device = None
        self.profile = None
        self.busy = False
        self.session_id: int | None = None
        self.recorder: Recorder | None = None
        self.history: dict[str, deque] = {}
        self.plot_point: str | None = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)

        # --- Kopf: Gerätename groß, Details klein darunter ---
        self.header = QLabel(tr("Kein Gerät ausgewählt"))
        self.header.setObjectName("title")
        self.header.setFont(theme.ui_font(17, theme.QFont.DemiBold, display=True))
        self.subtitle = QLabel(tr("Wähle links ein Gerät aus."))
        self.subtitle.setObjectName("subtitle")
        self.subtitle.setWordWrap(True)

        # --- Aktionen: eine Hauptaktion, der Rest im Menü ---
        self.btn_live = QPushButton(tr("▶  Live"))
        self.btn_live.setCheckable(True)
        self.btn_live.setMinimumWidth(96)
        self.btn_live.setCursor(Qt.PointingHandCursor)
        self.btn_live.setToolTip(tr("Werte fortlaufend im eingestellten Intervall lesen."))
        theme.set_primary(self.btn_live)
        self.btn_live.toggled.connect(self._toggle_live)
        self.btn_rec = QPushButton(tr("●  Aufzeichnen"))
        self.btn_rec.setObjectName("recButton")
        self.btn_rec.setCheckable(True)
        self.btn_rec.setCursor(Qt.PointingHandCursor)
        self.btn_rec.setToolTip(tr("Zeichnet alle Zahlenwerte im eingestellten Intervall im Projekt auf."))
        self.btn_rec.toggled.connect(self._toggle_rec)

        self.interval = QDoubleSpinBox()
        self.interval.setRange(0.2, 3600)
        self.interval.setSuffix(tr(" s"))
        self.interval.setDecimals(1)
        self.interval.setFixedWidth(78)
        self.interval.setToolTip(tr("Wie oft die Werte abgefragt (und ggf. aufgezeichnet) werden."))
        self.interval.valueChanged.connect(self._interval_changed)
        self.interval.setValue(settings_mod.load().default_poll_s)

        self.act_once = QAction(tr("Einmal lesen"), self)
        self.act_once.setShortcut("F5")
        self.act_once.triggered.connect(self.poll)
        self.act_write = QAction(tr("Wert schreiben …"), self)
        self.act_write.setToolTip(tr("Nur für Datenpunkte, die im Profil als 'schreibbar' markiert sind, "
                                  "und wenn Schreiben in den Einstellungen erlaubt ist."))
        self.act_write.triggered.connect(self._write_point)
        self.act_profile = QAction(tr("Profil bearbeiten …"), self)
        self.act_profile.triggered.connect(self._edit_profile)
        self.act_raw = QAction(tr("Rohdaten anzeigen"), self)
        self.act_raw.setCheckable(True)
        self.act_raw.toggled.connect(lambda on: self.table.setColumnHidden(RAW_COL, not on))
        self.act_details = QAction(tr("Typ und Hinweis anzeigen"), self)
        self.act_details.setCheckable(True)
        self.act_details.toggled.connect(self._toggle_details)
        self.addActions([self.act_once])
        self.btn_once = QPushButton(tr("Einmal lesen"))
        self.btn_once.setCursor(Qt.PointingHandCursor)
        self.btn_once.setToolTip(tr("Alle Werte jetzt einmal lesen (F5)."))
        self.btn_once.clicked.connect(self.poll)
        menu = QMenu(self)
        for a in (self.act_write, None, self.act_raw, self.act_details, None, self.act_profile):
            menu.addSeparator() if a is None else menu.addAction(a)
        self.btn_more = flat_tool_button(tr("•••"), tr("Weitere Aktionen"))
        self.btn_more.setMenu(menu)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        bar.addWidget(self.btn_live)
        bar.addWidget(self.btn_once)
        bar.addWidget(self.btn_rec)
        bar.addSpacing(10)
        every = QLabel(tr("alle"))
        every.setObjectName("subtitle")
        bar.addWidget(every)
        bar.addWidget(self.interval)
        bar.addStretch()
        bar.addWidget(self.btn_more)

        # --- Werte-Tabelle ---
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in COLS])
        self.table.setColumnHidden(RAW_COL, True)
        self.table.setColumnHidden(4, True)
        self.table.setColumnHidden(5, True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setFocusPolicy(Qt.NoFocus)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setHighlightSections(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.table.itemDoubleClicked.connect(lambda *_: self._write_point() if self.act_write.isEnabled() else None)
        self.table.setContextMenuPolicy(Qt.ActionsContextMenu)
        self.table.addActions([self.act_once, self.act_write])

        # --- Verlauf ---
        self.plot = pg.PlotWidget(axisItems={"bottom": pg.DateAxisItem()})
        self.plot.setMinimumHeight(150)
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.curve = self.plot.plot([], [])
        self.plot_title = QLabel(tr("Zeile anklicken, um den Verlauf anzuzeigen."))
        self.plot_title.setObjectName("caption")

        plot_box = QWidget()
        pl = QVBoxLayout(plot_box)
        pl.setContentsMargins(0, 6, 0, 0)
        pl.setSpacing(4)
        pl.addWidget(self.plot_title)
        pl.addWidget(self.plot)

        split = QSplitter(Qt.Vertical)
        split.addWidget(self.table)
        split.addWidget(plot_box)
        split.setSizes([420, 200])

        self.empty_hint = QLabel()
        self.empty_hint.setObjectName("hint")
        self.empty_hint.setWordWrap(True)
        self.empty_hint.hide()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 10)
        lay.setSpacing(4)
        lay.addWidget(self.header)
        lay.addWidget(self.subtitle)
        lay.addSpacing(8)
        lay.addLayout(bar)
        lay.addSpacing(6)
        lay.addWidget(self.empty_hint)
        lay.addWidget(split, 1)

        theme.changed.connect(self._apply_theme)
        self._apply_theme()
        self._update_buttons()

    # ------------------------------------------------------------------
    def _apply_theme(self):
        self.plot.setBackground(theme.color("surface"))
        axis_pen = pg.mkPen(theme.color("hairline"))
        text_pen = pg.mkPen(theme.color("muted"))
        for name in ("left", "bottom"):
            ax = self.plot.getAxis(name)
            ax.setPen(axis_pen)
            ax.setTextPen(text_pen)
        self.plot.showGrid(x=False, y=True, alpha=0.12)
        self.curve.setPen(pg.mkPen(theme.color("plot"), width=2))
        if self.profile:
            self._restyle_rows()

    def _restyle_rows(self):
        muted = QBrush(theme.color("secondary"))
        for r in range(self.table.rowCount()):
            for c in MUTED_COLS:
                it = self.table.item(r, c)
                if it is not None:
                    it.setForeground(muted)

    def _toggle_details(self, on: bool):
        self.table.setColumnHidden(4, not on)
        self.table.setColumnHidden(5, not on)

    # ------------------------------------------------------------------
    def set_device(self, project, device):
        self.stop()
        self.project, self.device = project, device
        self.history.clear()
        self.plot_point = None
        self.curve.setData([], [])
        self.plot_title.setText(tr("Zeile anklicken, um den Verlauf anzuzeigen."))
        self.profile = None
        self.table.setRowCount(0)
        self._hint(tr(""))
        if device is None:
            self.header.setText(tr("Kein Gerät ausgewählt"))
            self.subtitle.setText(tr("Wähle links ein Gerät aus."))
            self._update_buttons()
            return
        self.header.setText(device.name)
        details = f"{device.host}:{device.port}  ·  " + tr("Unit {unit}", unit=device.unit_id)
        self.recorder = Recorder(project.recordings_db)
        if device.profile:
            try:
                self.profile = prof_mod.load_profile(device.profile)
            except Exception as e:  # noqa: BLE001
                self._hint(tr("Profil konnte nicht geladen werden: {err}", err=e))
        if self.profile is None:
            if not device.profile:
                self._hint(
                    tr("Diesem Gerät ist kein Profil zugeordnet. Lies einzelne Adressen im Bereich "
                    "'Register' und übernimm sie ins Profil, oder wähle ein Profil unter "
                    "'Gerät bearbeiten'."))
        elif not self.profile.points:
            self._hint(tr("Das Profil '{name}' enthält noch keine Datenpunkte.", name=self.profile.name)
                       + f" {self.profile.notes}")
        else:
            details += "  ·  " + tr("Profil {name}", name=self.profile.name)
            self._fill_table()
        self.subtitle.setText(details)
        self._update_buttons()

    def _hint(self, text: str):
        self.empty_hint.setText(text)
        self.empty_hint.setVisible(bool(text))

    def _fill_table(self):
        p = self.profile
        self.table.setRowCount(len(p.points))
        bold = theme.ui_font(10, theme.QFont.DemiBold)
        for r, pt in enumerate(p.points):
            addr = f"{pt.address}" + (f" (→{p.protocol_address(pt)})" if p.address_offset else "")
            vals = [pt.name + (WRITABLE_MARK if pt.writable else ""), "–", pt.unit, addr,
                    f"{pt.table} / {pt.type}", pt.description, ""]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if c == 0 and pt.writable:
                    it.setToolTip(tr("schreibbar – Doppelklick zum Schreiben"))
                if c == 1:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    it.setFont(bold)
                self.table.setItem(r, c, it)
        self._restyle_rows()

    def _update_buttons(self):
        has = self.profile is not None and bool(self.profile.points)
        for w in (self.btn_live, self.btn_once, self.btn_rec, self.act_once):
            w.setEnabled(has)
        self.act_profile.setEnabled(self.device is not None)
        pt = self._selected_point()
        self.act_write.setEnabled(bool(pt and pt.writable and pt.table in ("holding", "coil")
                                       and settings_mod.load().write_enabled))

    # ------------------------------------------------------------------
    def poll(self):
        if self.busy or not self.profile or not self.device:
            return
        self.busy = True
        d, prof = self.device, self.profile
        run_task(lambda: read_points(get_connection(d.host, d.port), d.unit_id, prof),
                 on_done=self._on_values, on_error=self._on_error)

    def _on_values(self, results):
        self.busy = False
        if self.profile is None:
            return
        ts = time.time()
        samples = []
        errors = 0
        err_brush = QBrush(theme.color("danger"))
        na_brush = QBrush(theme.color("muted"))
        muted = QBrush(theme.color("secondary"))
        for r, res in enumerate(results):
            if r >= self.table.rowCount():
                break
            val_item, hint_item = self.table.item(r, 1), self.table.item(r, 5)
            pt = res.point
            if res.error:
                errors += 1
                val_item.setText(tr("Fehler"))
                val_item.setForeground(err_brush)
                val_item.setToolTip(res.error)
                hint_item.setText(res.error)
                hint_item.setForeground(err_brush)
                continue
            text = format_value(res.value)
            if res.not_available:
                text += "  " + tr("(n/v)")
                val_item.setForeground(na_brush)
            else:
                val_item.setForeground(QBrush())
            val_item.setText(text)
            raw = res.raw or []
            raw_hex = " ".join(f"{x:04X}" for x in raw)
            val_item.setToolTip(tr("Rohdaten: {raw}", raw=raw_hex))
            raw_item = self.table.item(r, RAW_COL)
            if raw_item is not None:
                raw_item.setText(f"{raw_hex}  |  {' '.join(str(x) for x in raw)}")
            hint_item.setText(pt.description)
            hint_item.setForeground(muted)
            # bool ist in Python auch int → EIN/AUS wird als 1/0 aufgezeichnet
            if isinstance(res.value, (int, float)) and not res.not_available:
                v = float(res.value)
                self.history.setdefault(pt.name, deque(maxlen=5000)).append((ts, v))
                samples.append((pt.name, v, pt.unit))
        all_failed = bool(results) and errors == len(results)
        self.mw.set_device_state(self.device.id, not all_failed)
        if all_failed:
            self.mw.status(tr("{name}: keine Werte – {err}", name=self.device.name, err=results[0].error), error=True)
        else:
            self.mw.status(tr("{name}: {n} Werte gelesen, {time}", name=self.device.name,
                              n=len(results) - errors, time=time.strftime('%H:%M:%S')))
        if self.session_id is not None and self.recorder and samples:
            try:
                self.recorder.add_samples(self.session_id, ts, samples)
            except Exception as e:  # noqa: BLE001
                self.mw.log(tr("Aufzeichnung fehlgeschlagen: {err}", err=e), error=True)
        self._update_plot()

    def _on_error(self, msg):
        self.busy = False
        if self.device:
            self.mw.set_device_state(self.device.id, False)
        self.mw.status(msg, error=True)
        self.mw.log(msg, error=True)

    # ------------------------------------------------------------------
    def _toggle_live(self, on: bool):
        if on:
            self.btn_live.setText(tr("■  Stopp"))
            self.timer.start(int(self.interval.value() * 1000))
            self.poll()
        else:
            self.btn_live.setText(tr("▶  Live"))
            self.timer.stop()
            if self.btn_rec.isChecked():
                self.btn_rec.setChecked(False)

    def _interval_changed(self, v):
        if self.timer.isActive():
            self.timer.setInterval(int(v * 1000))

    def _toggle_rec(self, on: bool):
        if on:
            note, ok = QInputDialog.getText(self, tr("Aufzeichnung"), tr("Notiz zur Aufzeichnung (optional):"))
            if not ok:
                self.btn_rec.blockSignals(True)
                self.btn_rec.setChecked(False)
                self.btn_rec.blockSignals(False)
                return
            self.session_id = self.recorder.start_session(self.device.id, self.device.name,
                                                          self.interval.value(), note)
            self.btn_rec.setText(tr("●  Aufnahme läuft"))
            self.mw.log(tr("Aufzeichnung #{id} gestartet ({name}).", id=self.session_id, name=self.device.name))
            if not self.btn_live.isChecked():
                self.btn_live.setChecked(True)
        else:
            if self.session_id is not None and self.recorder:
                self.recorder.stop_session(self.session_id)
                self.mw.log(tr("Aufzeichnung #{id} beendet.", id=self.session_id))
                self.mw.recordings_changed()
            self.session_id = None
            self.btn_rec.setText(tr("●  Aufzeichnen"))

    def stop(self):
        if self.btn_rec.isChecked():
            self.btn_rec.setChecked(False)
        if self.btn_live.isChecked():
            self.btn_live.setChecked(False)

    # ------------------------------------------------------------------
    def _selected_point(self):
        if not self.profile:
            return None
        rows = {i.row() for i in self.table.selectedIndexes()}
        if len(rows) != 1:
            return None
        r = rows.pop()
        return self.profile.points[r] if r < len(self.profile.points) else None

    def _selection_changed(self):
        pt = self._selected_point()
        self.plot_point = pt.name if pt else None
        self._update_plot()
        self._update_buttons()

    def _update_plot(self):
        if not self.plot_point:
            return
        data = self.history.get(self.plot_point, [])
        pt = next((p for p in self.profile.points if p.name == self.plot_point), None) if self.profile else None
        self.plot_title.setText(tr("Verlauf · {name}", name=self.plot_point) + (f" [{pt.unit}]" if pt and pt.unit else "")
                                + ("" if data else tr(" – noch keine Werte")))
        if data:
            xs, ys = zip(*data)
            self.curve.setData(list(xs), list(ys))
        else:
            self.curve.setData([], [])

    # ------------------------------------------------------------------
    def _edit_profile(self):
        self.mw.edit_device_profile(self.project, self.device)

    def _write_point(self):
        pt = self._selected_point()
        if not pt or not self.device:
            return
        prof = self.profile
        if pt.table == "coil" or pt.type == "bool":
            items = [tr("EIN"), tr("AUS")]
            choice, ok = QInputDialog.getItem(self, tr("Wert schreiben"), f"{pt.name}:", items, 0, False)
            if not ok:
                return
            value = choice == items[0]
        else:
            text, ok = QInputDialog.getText(self, tr("Wert schreiben"),
                                            tr("Neuer Wert für '{name}'", name=pt.name) + (f" [{pt.unit}]" if pt.unit else "") + ":")
            if not ok or not text.strip():
                return
            value = text.strip().replace(",", ".") if pt.type != "string" else text
        try:
            regs = [1 if value else 0] if pt.table == "coil" else encode(
                value, pt.type, pt.word_order, pt.byte_order, pt.scale, pt.offset, pt.count)
        except (ValueError, OverflowError, Exception) as e:  # noqa: BLE001
            QMessageBox.warning(self, tr("Wert schreiben"), tr("Ungültiger Wert: {err}", err=e))
            return
        self.mw.write_with_confirm(self.device.host, self.device.port, self.device.unit_id,
                                   pt.table, prof.protocol_address(pt), regs,
                                   f"{pt.name} = {value} {pt.unit}".strip(), source="App",
                                   on_done=lambda: self.poll())
