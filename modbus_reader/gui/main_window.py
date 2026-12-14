"""Hauptfenster: Seitenleiste mit Projekten links, Bereiche rechts, Protokoll ausklappbar unten."""
from __future__ import annotations

import os
import time

from PySide6.QtCore import QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QDockWidget, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QStackedWidget,
    QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .. import __version__
from ..i18n import tr
from .. import client
from .. import profiles as prof_mod
from .. import projects as proj_mod
from .. import settings as settings_mod
from ..paths import data_root, user_profiles_dir
from ..projects import Device, Project
from .dialogs import AboutDialog, DeviceDialog, HelpDialog, ProfileEditor, ProjectDialog, SettingsDialog
from .live_tab import LiveTab
from .raw_tab import RawTab
from .recordings_tab import RecordingsTab
from .scanner_tab import ScannerTab
from . import theme
from .widgets import SECONDARY_ROLE, Segmented, SidebarDelegate, flat_tool_button
from .workers import run_task

TABLE_NAMES = {"holding": "Holding-Register", "coil": "Coil", "input": "Input-Register",
               "discrete": "Discrete Input"}
SECTIONS = ["Live", "Register", "Scanner", "Aufzeichnungen"]  # Anzeige über tr()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Modbus Reader {__version__}")
        self.resize(1300, 820)
        self.project: Project | None = None
        self.device: Device | None = None
        self.mcp = None
        # Letzter Lese-Zustand je Gerät (True = antwortet, False = Fehler) für die Status-Punkte
        self.device_ok: dict[str, bool] = {}

        # --- links: Seitenleiste ---
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        # Wie in der Finder-Seitenleiste: Projekte als Überschriften, Geräte ohne Einzug darunter
        self.tree.setIndentation(0)
        self.tree.setRootIsDecorated(False)
        self.tree.setIconSize(QSize(8, 8))
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tree.setTextElideMode(Qt.ElideRight)
        self.tree.setItemDelegate(SidebarDelegate(self.tree))
        self.tree.itemSelectionChanged.connect(self._tree_selected)
        self.tree.itemDoubleClicked.connect(lambda *_: self.edit_selected())
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._tree_menu)

        b_add = flat_tool_button("＋", tr("Projekt oder Gerät hinzufügen"))
        add_menu = QMenu(b_add)
        add_menu.addAction(tr("Neues Projekt …"), self.new_project)
        add_menu.addAction(tr("Neues Gerät …"), lambda: self.add_device())
        b_add.setMenu(add_menu)
        b_more = flat_tool_button("•••", tr("Auswahl bearbeiten oder entfernen"))
        more_menu = QMenu(b_more)
        more_menu.addAction(tr("Bearbeiten …"), self.edit_selected)
        more_menu.addAction(tr("Entfernen …"), self.delete_selected)
        b_more.setMenu(more_menu)
        foot = QHBoxLayout()
        foot.setContentsMargins(6, 4, 6, 6)
        foot.setSpacing(2)
        foot.addWidget(b_add)
        foot.addWidget(b_more)
        foot.addStretch()

        left = QWidget()
        left.setObjectName("sidebar")
        left.setAttribute(Qt.WA_StyledBackground, True)
        left.setMinimumWidth(200)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(6, 8, 6, 0)
        ll.setSpacing(0)
        sec = QLabel(tr("Projekte"))
        sec.setObjectName("sectionLabel")
        ll.addWidget(sec)
        ll.addWidget(self.tree, 1)
        ll.addLayout(foot)

        # --- rechts: Bereiche mit Umschalter ---
        self.tabs = QStackedWidget()
        self.live = LiveTab(self)
        self.raw = RawTab(self)
        self.scan = ScannerTab(self)
        self.recs = RecordingsTab(self)
        for w in (self.live, self.raw, self.scan, self.recs):
            self.tabs.addWidget(w)
        self.section = Segmented([tr(s) for s in SECTIONS])
        self.section.changed.connect(self.tabs.setCurrentIndex)
        self.tabs.currentChanged.connect(self.section.set_index)

        self.mcp_label = QLabel()
        self.mcp_label.setObjectName("mcpLabel")
        topbar = QWidget()
        topbar.setObjectName("topbar")
        topbar.setAttribute(Qt.WA_StyledBackground, True)
        tl = QHBoxLayout(topbar)
        tl.setContentsMargins(14, 8, 10, 8)
        tl.addWidget(self.section)
        tl.addStretch()
        tl.addWidget(self.mcp_label)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        rl.addWidget(topbar)
        rl.addWidget(self.tabs, 1)

        split = QSplitter(Qt.Horizontal)
        split.setHandleWidth(1)
        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(1, 1)
        split.setSizes([230, 1070])
        self.setCentralWidget(split)

        # --- unten: Protokoll (eingeklappt) ---
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(2000)
        self.log_view.setFont(theme.ui_font(9))
        dock = QDockWidget(tr("Protokoll"), self)
        dock.setObjectName("log")
        dock.setWidget(self.log_view)
        dock.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.addDockWidget(Qt.BottomDockWidgetArea, dock)
        self.log_dock = dock
        self.resizeDocks([dock], [160], Qt.Vertical)
        dock.hide()

        # --- Statuszeile: Punkt + letzte Meldung, rechts Protokoll-Schalter ---
        self.status_dot = QLabel()
        self.status_text = QLabel()
        self.status_clear = QTimer(self)
        self.status_clear.setSingleShot(True)
        self.status_clear.timeout.connect(lambda: self._set_status("", None))
        self.log_btn = flat_tool_button(tr("Protokoll"), tr("Protokoll ein- oder ausblenden"))
        self.log_btn.setPopupMode(QToolButton.DelayedPopup)
        self.log_btn.setCheckable(True)
        self.log_btn.toggled.connect(dock.setVisible)
        dock.visibilityChanged.connect(self.log_btn.setChecked)
        sb = self.statusBar()
        sb.setSizeGripEnabled(False)
        sb.addWidget(self.status_dot)
        sb.addWidget(self.status_text, 1)
        sb.addPermanentWidget(self.log_btn)

        self._menus()
        theme.changed.connect(self._theme_changed)
        self.reload_tree()
        self.apply_settings()
        self.log(tr("Daten werden gespeichert in: {path}", path=data_root()))
        if not proj_mod.list_projects():
            self.status(tr("Willkommen! Lege links mit ＋ ein Projekt an, dann ein Gerät – oder suche im Bereich 'Scanner'."))

    # ------------------------------------------------------------------
    def _menus(self):
        mb = self.menuBar()
        m = mb.addMenu(tr("&Datei"))
        self._act(m, tr("Neues Projekt …"), self.new_project, QKeySequence.New)
        self._act(m, tr("Neues Gerät …"), lambda: self.add_device())
        m.addSeparator()
        self._act(m, tr("Datenordner öffnen"), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(data_root()))))
        m.addSeparator()
        self._act(m, tr("Beenden"), self.close, QKeySequence.Quit)

        m = mb.addMenu(tr("&Ansicht"))
        for i, name in enumerate(SECTIONS):
            self._act(m, tr(name), lambda _=False, i=i: self.tabs.setCurrentIndex(i), QKeySequence(f"Ctrl+{i + 1}"))
        m.addSeparator()
        self._act(m, tr("Protokoll ein/aus"), lambda: self.log_dock.setVisible(not self.log_dock.isVisible()),
                  QKeySequence("Ctrl+L"))

        m = mb.addMenu(tr("&Profile"))
        self._act(m, tr("Profile verwalten …"), self.manage_profiles)
        self._act(m, tr("Profil-Ordner öffnen"),
                  lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(user_profiles_dir()))))

        m = mb.addMenu(tr("&Einstellungen"))
        self._act(m, tr("Einstellungen …"), self.open_settings)

        m = mb.addMenu(tr("&Hilfe"))
        self._act(m, tr("Modbus-Grundlagen …"), lambda: HelpDialog(self).exec(), QKeySequence.HelpContents)
        self._act(m, tr("Protokoll anzeigen"), self.log_dock.show)
        m.addSeparator()
        self._act(m, tr("Über Modbus Reader …"), lambda: AboutDialog(self).exec())

    def _act(self, menu, text, fn, shortcut=None):
        a = QAction(text, self)
        a.triggered.connect(fn)
        if shortcut:
            a.setShortcut(shortcut)
        menu.addAction(a)
        return a

    # --- Status & Protokoll ------------------------------------------------
    def status(self, msg: str, error: bool = False):
        self._set_status(msg, "danger" if error else "success")
        if error:
            self.status_clear.stop()
        else:
            self.status_clear.start(15000)

    def _set_status(self, msg: str, dot: str | None):
        self._status_dot_name = dot
        self.status_text.setText(msg)
        self.status_text.setStyleSheet(f"color: {theme.hex_('danger')};" if dot == "danger" else "")
        if msg:
            self.status_dot.setPixmap(theme.dot_icon(dot).pixmap(8, 8))
        else:
            self.status_dot.clear()

    def log(self, msg: str, error: bool = False):
        stamp = time.strftime("%H:%M:%S")
        self.log_view.appendPlainText(f"{stamp}  {'⚠ ' if error else ''}{msg}")

    def _theme_changed(self):
        self._set_status(self.status_text.text(), getattr(self, "_status_dot_name", None))
        self.reload_tree()

    def set_device_state(self, device_id: str, ok: bool):
        """Vom Live-Bereich gemeldet: Gerät antwortet (grün) oder nicht (rot)."""
        if self.device_ok.get(device_id) == ok:
            return
        self.device_ok[device_id] = ok
        it = self._find_item(device_id)
        if it:
            it.setIcon(0, theme.dot_icon("success" if ok else "danger"))

    def _find_item(self, device_id: str):
        for i in range(self.tree.topLevelItemCount()):
            pi = self.tree.topLevelItem(i)
            for j in range(pi.childCount()):
                if pi.child(j).data(0, Qt.UserRole)[2] == device_id:
                    return pi.child(j)
        return None

    def _tree_menu(self, pos):
        it = self.tree.itemAt(pos)
        menu = QMenu(self)
        if it:
            self.tree.setCurrentItem(it)
            kind = it.data(0, Qt.UserRole)[0]
            if kind == "project":
                menu.addAction(tr("Neues Gerät …"), lambda: self.add_device())
                menu.addSeparator()
            menu.addAction(tr("Bearbeiten …"), self.edit_selected)
            menu.addAction(tr("Entfernen …"), self.delete_selected)
        else:
            menu.addAction(tr("Neues Projekt …"), self.new_project)
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    # --- Projektbaum ---------------------------------------------------
    def reload_tree(self, select: tuple[str, str | None] | None = None):
        if select is None and self.project:
            select = (self.project.folder, self.device.id if self.device else None)
        self.tree.blockSignals(True)
        self.tree.clear()
        target = None
        for p in proj_mod.list_projects():
            pi = QTreeWidgetItem([p.name])
            pi.setData(0, Qt.UserRole, ("project", p.folder, None))
            pi.setToolTip(0, p.customer or p.name)
            f = pi.font(0)
            f.setWeight(f.Weight.DemiBold)
            pi.setFont(0, f)
            self.tree.addTopLevelItem(pi)
            for d in p.devices:
                di = QTreeWidgetItem([d.name])
                di.setData(0, SECONDARY_ROLE, "." + d.host.rsplit(".", 1)[-1] if d.host.count(".") == 3 else d.host)
                state = self.device_ok.get(d.id)
                di.setIcon(0, theme.dot_icon(None if state is None else ("success" if state else "danger")))
                di.setToolTip(0, tr("{host}:{port}, Unit-ID {unit}\nProfil: {profile}", host=d.host, port=d.port,
                                    unit=d.unit_id, profile=d.profile or "–"))
                di.setData(0, Qt.UserRole, ("device", p.folder, d.id))
                pi.addChild(di)
                if select and select == (p.folder, d.id):
                    target = di
            if select and select[0] == p.folder and select[1] is None:
                target = pi
            pi.setExpanded(True)
        self.tree.blockSignals(False)
        if target:
            self.tree.setCurrentItem(target)
        else:
            self._tree_selected()

    def _selection(self):
        it = self.tree.currentItem()
        if not it:
            return None, None
        kind, folder, dev_id = it.data(0, Qt.UserRole)
        project = next((p for p in proj_mod.list_projects() if p.folder == folder), None)
        device = project.device(dev_id) if project and dev_id else None
        return project, device

    def _tree_selected(self):
        project, device = self._selection()
        changed_dev = (device.id if device else None) != (self.device.id if self.device else None)
        changed_proj = (project.folder if project else None) != (self.project.folder if self.project else None)
        self.project, self.device = project, device
        if changed_dev or changed_proj:
            self.live.set_device(project, device)
            if device:
                self.raw.set_device(device)
        if changed_proj:
            self.recs.set_project(project)

    def current_device(self) -> Device | None:
        return self.device

    # --- Projekte & Geräte ------------------------------------------------
    def new_project(self):
        dlg = ProjectDialog(self)
        if dlg.exec():
            p = Project(name=dlg.name.text().strip(), customer=dlg.customer.text().strip(),
                        notes=dlg.notes.toPlainText())
            p.save()
            self.log(tr("Projekt '{name}' angelegt.", name=p.name))
            self.reload_tree(select=(p.folder, None))

    def add_device(self, host: str = "", port: int = 502, unit_id: int | None = None):
        project = self.project
        if project is None:
            projects = proj_mod.list_projects()
            if len(projects) == 1:
                project = projects[0]
            else:
                QMessageBox.information(self, tr("Gerät"), tr("Bitte zuerst links ein Projekt auswählen "
                                        "(oder mit '+ Projekt' anlegen)."))
                return
        dlg = DeviceDialog(self, host=host, unit_id=unit_id)
        if host:
            dlg.port.setValue(port)
        if dlg.exec():
            d = dlg.apply_to(Device(name="", host=""))
            project.devices.append(d)
            project.save()
            self.log(tr("Gerät '{name}' ({host}) zu '{project}' hinzugefügt.", name=d.name, host=d.host,
                        project=project.name))
            self.reload_tree(select=(project.folder, d.id))
            self.tabs.setCurrentWidget(self.live)

    def edit_selected(self):
        project, device = self._selection()
        if device:
            dlg = DeviceDialog(self, device=device)
            if dlg.exec():
                dlg.apply_to(device)
                project.save()
                self.device = None  # neu laden erzwingen
                self.reload_tree(select=(project.folder, device.id))
        elif project:
            dlg = ProjectDialog(self, project)
            if dlg.exec():
                project.name = dlg.name.text().strip()
                project.customer = dlg.customer.text().strip()
                project.notes = dlg.notes.toPlainText()
                project.save()
                self.reload_tree(select=(project.folder, None))

    def delete_selected(self):
        project, device = self._selection()
        if device:
            if QMessageBox.question(self, tr("Entfernen"), tr("Gerät '{name}' aus dem Projekt entfernen?\n"
                                    "(Aufzeichnungen bleiben erhalten.)", name=device.name)) == QMessageBox.Yes:
                project.devices = [d for d in project.devices if d.id != device.id]
                project.save()
                self.reload_tree(select=(project.folder, None))
        elif project:
            if QMessageBox.question(
                    self, tr("Projekt löschen"),
                    tr("Projekt '{name}' mit allen Geräten und Aufzeichnungen endgültig löschen?\n\n"
                       "Das kann nicht rückgängig gemacht werden.", name=project.name)) == QMessageBox.Yes:
                self.live.set_device(None, None)
                self.recs.set_project(None)
                self.project = self.device = None
                proj_mod.delete_project(project)
                self.reload_tree()

    # --- Profile -------------------------------------------------------
    def edit_device_profile(self, project, device):
        if device is None:
            return
        prof = None
        if device.profile:
            try:
                prof = prof_mod.load_profile(device.profile)
            except Exception:  # noqa: BLE001
                prof = None
        if prof is None:
            prof = prof_mod.Profile(name=tr("{name} Profil", name=device.name), default_port=device.port,
                                    default_unit_id=device.unit_id)
        old_port, old_unit = prof.default_port, prof.default_unit_id
        dlg = ProfileEditor(self, prof)
        if dlg.exec():
            new = dlg.profile
            changed = device.profile != dlg.result_file
            device.profile = dlg.result_file
            # Am Gerät selbst geändert: neue Standardwerte gelten für dieses Gerät.
            if new.default_unit_id != old_unit and device.unit_id != new.default_unit_id:
                device.unit_id = new.default_unit_id
                changed = True
            if new.default_port != old_port and device.port != new.default_port:
                device.port = new.default_port
                changed = True
            if changed:
                project.save()
            self.log(tr("Profil '{name}' gespeichert ({file}).", name=new.name, file=dlg.result_file))
            self.apply_profile_defaults(dlg.result_file, old_port, old_unit, new)
            self.profile_saved(dlg.result_file)

    def apply_profile_defaults(self, file_name, old_port, old_unit, new) -> None:
        """Geräte, die noch die alten Standardwerte des Profils nutzen, auf die neuen umstellen.

        Geräte mit bewusst abweichender Unit-ID/Port bleiben unverändert."""
        if new.default_unit_id == old_unit and new.default_port == old_port:
            return
        n = 0
        for proj in proj_mod.list_projects():
            dirty = False
            for dev in proj.devices:
                if dev.profile != file_name:
                    continue
                if new.default_unit_id != old_unit and dev.unit_id == old_unit:
                    dev.unit_id = new.default_unit_id
                    dirty = True
                    n += 1
                if new.default_port != old_port and dev.port == old_port:
                    dev.port = new.default_port
                    dirty = True
            if dirty:
                proj.save()
        if n:
            self.log(tr("Neue Standard-Unit-ID {unit} bei {n} Gerät(en) übernommen.", unit=new.default_unit_id, n=n))

    def profile_saved(self, file_name: str):
        """Nach Profiländerung: Live-Ansicht neu laden, falls betroffen."""
        if self.device and self.project:
            fresh = self.project and next((p for p in proj_mod.list_projects()
                                          if p.folder == self.project.folder), None)
            dev = fresh.device(self.device.id) if fresh else None
            if dev and dev.profile == file_name:
                self.project, self.device = fresh, dev
                self.live.set_device(fresh, dev)
        self.reload_tree()

    def manage_profiles(self):
        ProfileManager(self).exec()
        self.profile_saved(self.device.profile if self.device else "")

    # --- Einstellungen & MCP -------------------------------------------
    def open_settings(self):
        if SettingsDialog(self).exec():
            client.reset_pool_timeouts()
            self.apply_settings()

    def apply_settings(self):
        s = settings_mod.load()
        self.raw.refresh_write_state()
        self.live._update_buttons()
        if s.mcp_enabled:
            if self.mcp is None or self.mcp.port != s.mcp_port:
                self._stop_mcp()
                try:
                    from ..mcp_server import McpService
                    self.mcp = McpService(self, s.mcp_port)
                    self.mcp.start()
                    self.log(tr("MCP-Schnittstelle aktiv: {url}", url=f"http://127.0.0.1:{s.mcp_port}/mcp"))
                except Exception as e:  # noqa: BLE001
                    self.mcp = None
                    self.log(tr("MCP-Schnittstelle konnte nicht starten: {err}", err=e), error=True)
        else:
            self._stop_mcp()
        self.mcp_label.setText(tr("● MCP aktiv · Port {port}", port=s.mcp_port) if self.mcp else "")
        self.mcp_label.setToolTip(tr("KI-Schnittstelle: {url}", url=f"http://127.0.0.1:{s.mcp_port}/mcp")
                                  if self.mcp else "")

    def _stop_mcp(self):
        if self.mcp:
            self.mcp.stop()
            self.mcp = None
            self.log(tr("MCP-Schnittstelle beendet."))

    # --- Schreiben (mit Bestätigung) -------------------------------------
    def confirm_write(self, host, port, unit, table, addr, regs, desc, source) -> bool:
        s = settings_mod.load()
        if not s.write_enabled:
            QMessageBox.warning(self, tr("Schreiben gesperrt"),
                                tr("Schreiben ist in den Einstellungen gesperrt."))
            return False
        regs_txt = ", ".join(str(r) for r in regs)
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle(tr("Schreiben bestätigen"))
        box.setText("<b>" + (tr("Der KI-Assistent (MCP) möchte in ein Gerät schreiben:") if source == "MCP"
                             else tr("Es wird in ein Gerät geschrieben:")) + "</b>")
        box.setInformativeText(tr(
            "Gerät: {host}:{port}, Unit-ID {unit}\n"
            "{table} ab Adresse {addr}\n"
            "Registerwerte: {regs}\n"
            "Bedeutung: {desc}\n\nWirklich schreiben?",
            host=host, port=port, unit=unit, table=tr(TABLE_NAMES.get(table, table)), addr=addr,
            regs=regs_txt, desc=desc))
        yes = box.addButton(tr("Schreiben"), QMessageBox.AcceptRole)
        no = box.addButton(tr("Abbrechen"), QMessageBox.RejectRole)
        box.setDefaultButton(no)
        self.raise_()
        self.activateWindow()
        box.exec()
        ok = box.clickedButton() is yes
        self.log(tr("Schreiben {state} ({source}): {host} {table} {addr} = [{regs}] – {desc}",
                    state=tr("BESTÄTIGT") if ok else tr("abgelehnt"), source=source, host=host,
                    table=table, addr=addr, regs=regs_txt, desc=desc))
        return ok

    def write_with_confirm(self, host, port, unit, table, addr, regs, desc, source="App", on_done=None):
        if not self.confirm_write(host, port, unit, table, addr, regs, desc, source):
            return

        def done(_):
            self.status(tr("Geschrieben: {desc}", desc=desc))
            self.log(tr("Schreiben erfolgreich: {desc}", desc=desc))
            if on_done:
                on_done()

        def err(msg):
            self.log(tr("Schreiben fehlgeschlagen: {msg}", msg=msg), error=True)
            QMessageBox.warning(self, tr("Schreiben fehlgeschlagen"), msg)

        run_task(lambda: client.get_connection(host, port).write(table, addr, regs, unit),
                 on_done=done, on_error=err)

    # --- Navigation ------------------------------------------------------
    def open_raw(self, host, port, unit, table, addr):
        self.raw.host.setText(host)
        self.raw.port.setValue(port)
        self.raw.unit.setValue(unit)
        self.raw.table_sel.setCurrentIndex(self.raw.table_sel.findData(table))
        self.raw.addr_mode.setCurrentIndex(0)
        self.raw.address.setValue(addr)
        self.tabs.setCurrentWidget(self.raw)
        self.raw.read()

    def recordings_changed(self):
        self.recs.refresh()

    def closeEvent(self, e):
        self.live.stop()
        self._stop_mcp()
        client.close_all()
        super().closeEvent(e)


class ProfileManager(QDialog):
    def __init__(self, mw: MainWindow):
        super().__init__(mw)
        self.mw = mw
        self.setWindowTitle(tr("Profile verwalten"))
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda *_: self.edit())
        b_new = QPushButton(tr("Neu …"))
        b_new.clicked.connect(self.new)
        b_edit = QPushButton(tr("Bearbeiten …"))
        b_edit.clicked.connect(self.edit)
        b_del = QPushButton(tr("Löschen"))
        b_del.clicked.connect(self.delete)
        b_dir = QPushButton(tr("Ordner öffnen"))
        b_dir.clicked.connect(lambda: os.startfile(str(user_profiles_dir())))  # noqa: S606
        side = QVBoxLayout()
        for b in (b_new, b_edit, b_del, b_dir):
            side.addWidget(b)
        side.addStretch()
        row = QHBoxLayout()
        row.addWidget(self.list, 1)
        row.addLayout(side)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("Mitgelieferte Profile können bearbeitet werden – dabei entsteht eine eigene Kopie.\n"
                                "Eigene Profile liegen in {path} (JSON-Dateien).", path=user_profiles_dir())))
        lay.addLayout(row)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.button(QDialogButtonBox.Close).setText(tr("Schließen"))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(640, 420)
        self.reload()

    def reload(self):
        self.list.clear()
        for p in prof_mod.list_profiles():
            it = QListWidgetItem(tr("{name}   ({n} Werte, {kind})", name=p.name, n=len(p.points),
                                    kind=tr("mitgeliefert") if p.builtin else tr("eigenes")))
            it.setData(Qt.UserRole, p.file_name)
            it.setToolTip(p.notes)
            self.list.addItem(it)

    def _current(self):
        it = self.list.currentItem()
        return prof_mod.load_profile(it.data(Qt.UserRole)) if it else None

    def new(self):
        dlg = ProfileEditor(self, prof_mod.Profile(name=tr("Neues Profil")))
        if dlg.exec():
            self.reload()

    def edit(self):
        p = self._current()
        if not p:
            return
        old_port, old_unit = p.default_port, p.default_unit_id
        dlg = ProfileEditor(self, p)
        if dlg.exec():
            self.mw.apply_profile_defaults(dlg.result_file, old_port, old_unit, dlg.profile)
            self.reload()

    def delete(self):
        p = self._current()
        if not p:
            return
        if p.builtin:
            QMessageBox.information(self, tr("Profil"), tr("Mitgelieferte Profile können nicht gelöscht werden."))
            return
        if QMessageBox.question(self, tr("Profil löschen"), tr("Profil '{name}' löschen?", name=p.name)) == QMessageBox.Yes:
            prof_mod.delete_profile(p.file_name)
            self.reload()
