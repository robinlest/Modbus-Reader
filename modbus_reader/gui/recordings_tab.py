"""Reiter 'Aufzeichnungen': gespeicherte Messreihen eines Projekts ansehen."""
from __future__ import annotations

import time

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..i18n import language, tr
from ..recorder import Recorder
from . import theme

COLORS = theme.SERIES


def fmt_ts(ts) -> str:
    fmt = "%Y-%m-%d %H:%M:%S" if language() == "en" else "%d.%m.%Y %H:%M:%S"
    return time.strftime(fmt, time.localtime(ts)) if ts else tr("läuft …")


def fmt_dur(a, b) -> str:
    if not b:
        return "–"
    s = int(b - a)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


class RecordingsTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.project = None
        self.recorder: Recorder | None = None

        self.sessions = QTableWidget(0, 6)
        self.sessions.setHorizontalHeaderLabels([tr(h) for h in ("Nr.", "Gerät", "Start", "Dauer", "Werte", "Notiz")])
        self.sessions.verticalHeader().setVisible(False)
        self.sessions.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.sessions.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.sessions.setSelectionMode(QAbstractItemView.SingleSelection)
        self.sessions.setShowGrid(False)
        self.sessions.verticalHeader().setDefaultSectionSize(28)
        self.sessions.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.sessions.horizontalHeader().setStretchLastSection(True)
        self.sessions.itemSelectionChanged.connect(self._session_selected)

        self.points = QListWidget()
        self.points.itemChanged.connect(self._plot)

        btn_refresh = QPushButton(tr("Aktualisieren"))
        btn_refresh.clicked.connect(self.refresh)
        btn_del = QPushButton(tr("Aufzeichnung löschen"))
        btn_del.clicked.connect(self._delete)
        bar = QHBoxLayout()
        self.label = QLabel(tr("Links ein Projekt oder Gerät auswählen."))
        self.label.setObjectName("subtitle")
        bar.addWidget(self.label, 1)
        bar.addWidget(btn_refresh)
        bar.addWidget(btn_del)

        self.plot = pg.PlotWidget(axisItems={"bottom": pg.DateAxisItem()})
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.addLegend()
        theme.changed.connect(self._apply_theme)
        self._apply_theme()

        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        cap = QLabel(tr("Werte (anhaken zum Anzeigen)"))
        cap.setObjectName("caption")
        ll.addWidget(cap)
        ll.addWidget(self.points)

        bottom = QSplitter(Qt.Horizontal)
        bottom.addWidget(left)
        bottom.addWidget(self.plot)
        bottom.setSizes([220, 700])

        split = QSplitter(Qt.Vertical)
        split.addWidget(self.sessions)
        split.addWidget(bottom)
        split.setSizes([180, 400])

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 10)
        lay.setSpacing(8)
        lay.addLayout(bar)
        lay.addWidget(split, 1)

    def _apply_theme(self):
        self.plot.setBackground(theme.color("surface"))
        for name in ("left", "bottom"):
            ax = self.plot.getAxis(name)
            ax.setPen(pg.mkPen(theme.color("hairline")))
            ax.setTextPen(pg.mkPen(theme.color("muted")))
        self.plot.showGrid(x=False, y=True, alpha=0.12)

    def set_project(self, project):
        self.project = project
        self.recorder = Recorder(project.recordings_db) if project else None
        self.refresh()

    def refresh(self):
        self.sessions.setRowCount(0)
        self.points.clear()
        self.plot.clear()
        if not self.recorder:
            self.label.setText(tr("Links ein Projekt oder Gerät auswählen."))
            return
        rows = self.recorder.list_sessions()
        self.label.setText(tr("Projekt '{name}': {n} Aufzeichnung(en)", name=self.project.name, n=len(rows)))
        self.sessions.setRowCount(len(rows))
        for r, s in enumerate(rows):
            vals = [str(s["id"]), s["device_name"], fmt_ts(s["started"]),
                    fmt_dur(s["started"], s["stopped"]), str(s["samples"]), s["note"] or ""]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                it.setData(Qt.UserRole, s["id"])
                self.sessions.setItem(r, c, it)

    def _session_id(self):
        r = self.sessions.currentRow()
        return self.sessions.item(r, 0).data(Qt.UserRole) if r >= 0 else None

    def _session_selected(self):
        sid = self._session_id()
        self.points.blockSignals(True)
        self.points.clear()
        if sid is not None:
            for i, (name, unit) in enumerate(self.recorder.points(sid)):
                it = QListWidgetItem(f"{name} [{unit}]" if unit else name)
                it.setData(Qt.UserRole, name)
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Checked if i == 0 else Qt.Unchecked)
                self.points.addItem(it)
        self.points.blockSignals(False)
        self._plot()

    def _plot(self, *_):
        self.plot.clear()
        sid = self._session_id()
        if sid is None:
            return
        n = 0
        for i in range(self.points.count()):
            it = self.points.item(i)
            if it.checkState() != Qt.Checked:
                continue
            rows = self.recorder.samples(sid, it.data(Qt.UserRole))
            if rows:
                xs = [r[0] for r in rows]
                ys = [r[2] for r in rows]
                self.plot.plot(xs, ys, name=it.text(), pen=pg.mkPen(COLORS[n % len(COLORS)], width=2))
                n += 1

    def _delete(self):
        sid = self._session_id()
        if sid is None:
            return
        if QMessageBox.question(self, tr("Löschen"), tr("Aufzeichnung Nr. {id} endgültig löschen?", id=sid)) == QMessageBox.Yes:
            self.recorder.delete_session(sid)
            self.refresh()
