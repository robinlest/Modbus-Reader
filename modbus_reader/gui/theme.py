"""Gestaltung im Stil von Apple-Apps: ruhige Flächen, eine Akzentfarbe, Hell-/Dunkelmodus.

Alle Farben stehen hier an einer Stelle. Widgets fragen sie über ``color()`` ab und
melden sich bei ``changed`` an, wenn sie (z. B. Diagramme) selbst zeichnen.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QIcon, QPainter, QPalette, QPixmap

LIGHT = {
    "window": "#f5f5f7", "sidebar": "#ebebef", "surface": "#ffffff", "control": "#ffffff",
    "field": "#ffffff", "text": "#1d1d1f", "secondary": "#6e6e73", "muted": "#8e8e93",
    "border": "#d9d9de", "hairline": "#e8e8ed", "hover": "#0000000d", "pressed": "#0000001f",
    "segment": "#e3e3e8", "accent": "#0a6cff", "accent_hover": "#0a5fe0", "accent_pressed": "#0850c0",
    "on_accent": "#ffffff", "selection_soft": "#0a6cff1f", "danger": "#d70015", "success": "#248a3d",
    "success_bg": "#248a3d1f", "warning": "#b25000", "plot": "#0a6cff", "grid": "#00000014",
}
DARK = {
    "window": "#1e1e1e", "sidebar": "#252527", "surface": "#2a2a2c", "control": "#3a3a3c",
    "field": "#1c1c1e", "text": "#f5f5f7", "secondary": "#a1a1a6", "muted": "#8e8e93",
    "border": "#48484a", "hairline": "#38383a", "hover": "#ffffff12", "pressed": "#ffffff24",
    "segment": "#3a3a3c", "accent": "#0a84ff", "accent_hover": "#2b95ff", "accent_pressed": "#0070e0",
    "on_accent": "#ffffff", "selection_soft": "#0a84ff33", "danger": "#ff453a", "success": "#30d158",
    "success_bg": "#30d15826", "warning": "#ff9f0a", "plot": "#0a84ff", "grid": "#ffffff14",
}

# Farben für mehrere Kurven (Aufzeichnungen), in beiden Modi gut unterscheidbar
SERIES = ["#0a84ff", "#ff453a", "#30b158", "#ff9f0a", "#bf5af2", "#00a3b4", "#a2845e", "#ff375f"]


class _Theme(QObject):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.dark = False
        self.c = dict(LIGHT)


_theme = _Theme()
changed = _theme.changed


def is_dark() -> bool:
    return _theme.dark


def color(name: str) -> QColor:
    """Farbe des aktuellen Modus; ``#rrggbbaa`` wird korrekt als Transparenz gelesen."""
    v = _theme.c[name]
    if len(v) == 9:
        q = QColor(v[:7])
        q.setAlpha(int(v[7:], 16))
        return q
    return QColor(v)


def hex_(name: str) -> str:
    return _theme.c[name]


def _qss_color(v: str) -> str:
    if len(v) == 9:
        r, g, b, a = (int(v[i:i + 2], 16) for i in (1, 3, 5, 7))
        return f"rgba({r},{g},{b},{a})"
    return v


def dot_icon(name: str | None, size: int = 8) -> QIcon:
    """Kleiner Status-Punkt (grün/rot/grau) für Seitenleiste und Statuszeile."""
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(color(name) if name else color("muted"))
    p.drawEllipse(QRectF(0.5, 0.5, size - 1, size - 1))
    p.end()
    return QIcon(pm)


def ui_font(size: float = 10, weight: QFont.Weight = QFont.Normal, display: bool = False) -> QFont:
    f = QFont()
    fam = "Segoe UI Variable Display" if display else "Segoe UI Variable Text"
    f.setFamilies([fam, "Segoe UI", "Helvetica Neue", "Arial"])
    f.setPointSizeF(size)
    f.setWeight(weight)
    if display:
        # Große Schrift wirkt mit leicht engerer Laufweite ruhiger
        f.setLetterSpacing(QFont.PercentageSpacing, 98.5)
    return f


def _arrow(direction: str) -> str:
    from ..paths import asset
    return asset(f"chevron_{direction}.svg").as_posix()


def _stylesheet(c: dict) -> str:
    q = {k: _qss_color(v) for k, v in c.items()}
    return f"""
QWidget {{ color: {q['text']}; }}
QMainWindow, QDialog {{ background: {q['window']}; }}
QToolTip {{ background: {q['surface']}; color: {q['text']}; border: 1px solid {q['border']};
           border-radius: 6px; padding: 4px 8px; }}

/* --- Seitenleiste --- */
#sidebar {{ background: {q['sidebar']}; border-right: 1px solid {q['hairline']}; }}
#sidebar QTreeWidget {{ background: transparent; border: none; outline: 0; show-decoration-selected: 0; }}
#sidebar QTreeWidget::item {{ height: 28px; border-radius: 6px; padding-left: 8px; }}
#sidebar QTreeWidget::item:hover {{ background: {q['hover']}; }}
#sidebar QTreeWidget::item:selected {{ background: {q['accent']}; color: {q['on_accent']}; }}
#sidebar QTreeWidget::branch, #sidebar QTreeWidget::branch:selected,
#sidebar QTreeWidget::branch:hover {{ background: transparent; }}
#sectionLabel {{ color: {q['muted']}; font-size: 8.5pt; font-weight: 600; padding: 6px 10px 2px; }}

/* --- Kopfzeile mit Umschalter --- */
#topbar {{ background: {q['window']}; border-bottom: 1px solid {q['hairline']}; }}
#segmented {{ background: {q['segment']}; border-radius: 8px; }}
#segmented QPushButton {{ background: transparent; border: 1px solid transparent; border-radius: 6px;
                          padding: 3px 14px; color: {q['secondary']}; min-height: 20px; }}
#segmented QPushButton:hover {{ color: {q['text']}; }}
#segmented QPushButton:checked {{ background: {q['control']}; color: {q['text']};
                                  border: 1px solid {q['border']}; }}

/* --- Texte --- */
#title {{ color: {q['text']}; }}
#subtitle, #caption {{ color: {q['secondary']}; }}
#hint {{ color: {q['muted']}; }}
#errorText {{ color: {q['danger']}; }}
#mcpLabel {{ color: {q['muted']}; padding: 0 8px; }}

/* --- Buttons --- */
QPushButton, QToolButton {{ background: {q['control']}; border: 1px solid {q['border']};
    border-radius: 6px; padding: 4px 12px; min-height: 20px; }}
QPushButton:hover, QToolButton:hover {{ border-color: {q['muted']}; }}
QPushButton:pressed, QToolButton:pressed {{ background: {q['segment']}; }}
QPushButton:disabled, QToolButton:disabled {{ color: {q['muted']}; background: transparent; }}
QPushButton:focus {{ outline: none; }}
QPushButton:default {{ border-color: {q['accent']}; }}
QPushButton[primary="true"] {{ background: {q['accent']}; color: {q['on_accent']}; border: 1px solid {q['accent']};
    font-weight: 600; }}
QPushButton[primary="true"]:hover {{ background: {q['accent_hover']}; }}
QPushButton[primary="true"]:pressed {{ background: {q['accent_pressed']}; }}
QPushButton[primary="true"]:disabled {{ background: {q['segment']}; border-color: {q['segment']}; color: {q['muted']}; }}
QPushButton#recButton:checked {{ color: {q['danger']}; border-color: {q['danger']}; font-weight: 600; }}
QToolButton[flat="true"] {{ background: transparent; border: 1px solid transparent; padding: 3px 6px; }}
QToolButton[flat="true"]:hover {{ background: {q['hover']}; }}
QToolButton[flat="true"]:checked {{ background: {q['hover']}; color: {q['accent']}; }}
QToolButton::menu-indicator {{ image: none; width: 0; }}

/* --- Eingabefelder --- */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit, QTextEdit, QTextBrowser {{
    background: {q['field']}; border: 1px solid {q['border']}; border-radius: 6px;
    padding: 3px 6px; selection-background-color: {q['accent']}; selection-color: {q['on_accent']}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus {{
    border: 1px solid {q['accent']}; }}
QAbstractSpinBox {{ padding-right: 18px; }}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ subcontrol-origin: border; width: 16px;
    border: none; background: transparent; }}
QAbstractSpinBox::up-button {{ subcontrol-position: top right; margin: 2px 2px 0 0; }}
QAbstractSpinBox::down-button {{ subcontrol-position: bottom right; margin: 0 2px 2px 0; }}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{ background: {q['hover']};
    border-radius: 3px; }}
QAbstractSpinBox::up-arrow {{ image: url({_arrow('up')}); width: 9px; height: 9px; }}
QAbstractSpinBox::down-arrow {{ image: url({_arrow('down')}); width: 9px; height: 9px; }}
QAbstractSpinBox::up-arrow:disabled, QAbstractSpinBox::down-arrow:disabled {{ image: none; }}
QComboBox {{ padding-right: 22px; }}
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 20px;
    border: none; background: transparent; }}
QComboBox::down-arrow {{ image: url({_arrow('down')}); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{ background: {q['surface']}; border: 1px solid {q['border']};
    selection-background-color: {q['accent']}; selection-color: {q['on_accent']}; outline: 0; }}

/* --- Tabellen und Listen --- */
QTableView, QTableWidget, QListWidget, QTreeWidget {{ background: {q['surface']}; border: 1px solid {q['hairline']};
    border-radius: 8px; outline: 0; alternate-background-color: {q['window']};
    selection-background-color: {q['selection_soft']}; selection-color: {q['text']}; }}
QTableView::item {{ border-bottom: 1px solid {q['hairline']}; padding: 0 8px; }}
QTableView::item:selected {{ background: {q['selection_soft']}; color: {q['text']}; }}
QListWidget::item {{ padding: 4px 6px; border-radius: 4px; }}
QListWidget::item:selected {{ background: {q['selection_soft']}; color: {q['text']}; }}
QHeaderView {{ background: transparent; border: none; }}
QHeaderView::section {{ background: {q['surface']}; color: {q['muted']}; border: none;
    border-bottom: 1px solid {q['hairline']}; padding: 6px 8px; font-size: 8.5pt; font-weight: 600; }}
QTableCornerButton::section {{ background: {q['surface']}; border: none; }}

/* --- Gruppen als ruhige Karten --- */
QGroupBox {{ background: {q['surface']}; border: 1px solid {q['hairline']}; border-radius: 10px;
    margin-top: 22px; padding: 10px 10px 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; subcontrol-position: top left; left: 4px; top: 2px;
    color: {q['secondary']}; font-weight: 600; }}

/* --- Sonstiges --- */
QSplitter::handle {{ background: transparent; }}
QSplitter::handle:horizontal {{ width: 6px; }}
QSplitter::handle:vertical {{ height: 6px; }}
QStatusBar {{ background: {q['window']}; border-top: 1px solid {q['hairline']}; color: {q['secondary']}; }}
QStatusBar::item {{ border: none; }}
QStatusBar QLabel {{ color: {q['secondary']}; }}
QDockWidget {{ titlebar-close-icon: none; }}
QDockWidget::title {{ background: {q['window']}; padding: 4px 10px; color: {q['secondary']}; }}
QProgressBar {{ background: {q['segment']}; border: none; border-radius: 4px; height: 8px;
    text-align: center; color: transparent; max-height: 8px; }}
QProgressBar::chunk {{ background: {q['accent']}; border-radius: 4px; }}
QMenuBar {{ background: {q['window']}; }}
QMenuBar::item {{ padding: 4px 10px; border-radius: 4px; background: transparent; }}
QMenuBar::item:selected {{ background: {q['hover']}; }}
QMenu {{ background: {q['surface']}; border: 1px solid {q['border']}; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 5px 24px 5px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {q['accent']}; color: {q['on_accent']}; }}
QMenu::item:disabled {{ color: {q['muted']}; }}
QMenu::separator {{ height: 1px; background: {q['hairline']}; margin: 4px 8px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle {{ background: {q['border']}; border-radius: 3px; min-height: 24px; min-width: 24px; }}
QScrollBar::handle:hover {{ background: {q['muted']}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    background: none; border: none; width: 0; height: 0; }}
QCheckBox {{ spacing: 6px; }}
"""


def _palette(c: dict) -> QPalette:
    p = QPalette()
    p.setColor(QPalette.Window, QColor(c["window"]))
    p.setColor(QPalette.WindowText, QColor(c["text"]))
    p.setColor(QPalette.Base, QColor(c["surface"]))
    p.setColor(QPalette.AlternateBase, QColor(c["window"]))
    p.setColor(QPalette.Text, QColor(c["text"]))
    p.setColor(QPalette.Button, QColor(c["control"]))
    p.setColor(QPalette.ButtonText, QColor(c["text"]))
    p.setColor(QPalette.Highlight, QColor(c["accent"]))
    p.setColor(QPalette.HighlightedText, QColor(c["on_accent"]))
    p.setColor(QPalette.ToolTipBase, QColor(c["surface"]))
    p.setColor(QPalette.ToolTipText, QColor(c["text"]))
    p.setColor(QPalette.PlaceholderText, QColor(c["muted"]))
    p.setColor(QPalette.Link, QColor(c["accent"]))
    p.setColor(QPalette.Mid, QColor(c["border"]))
    p.setColor(QPalette.Dark, QColor(c["border"]))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor(c["muted"]))
    return p


def _system_dark() -> bool:
    hints = QGuiApplication.styleHints()
    try:
        return hints.colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:  # Qt < 6.5
        return False


def apply(app, dark: bool | None = None) -> None:
    """Theme setzen. Ohne ``dark`` folgt die App der Windows-Einstellung (auch live)."""
    follow = dark is None
    _theme.dark = _system_dark() if follow else dark
    _theme.c = dict(DARK if _theme.dark else LIGHT)
    app.setFont(ui_font(10))
    app.setPalette(_palette(_theme.c))
    app.setStyleSheet(_stylesheet(_theme.c))
    if follow and not getattr(app, "_theme_hooked", False):
        try:
            QGuiApplication.styleHints().colorSchemeChanged.connect(lambda *_: apply(app))
            app._theme_hooked = True
        except AttributeError:
            pass
    _theme.changed.emit()


def set_primary(button, on: bool = True) -> None:
    button.setProperty("primary", on)
    button.style().unpolish(button)
    button.style().polish(button)
