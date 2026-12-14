"""Kleine wiederverwendbare Bausteine im Apple-Stil (Umschalter, Seitenleisten-Zeilen)."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QHBoxLayout, QPushButton, QStyle, QStyledItemDelegate, QToolButton, QWidget,
)

from . import theme

SECONDARY_ROLE = Qt.UserRole + 1


class Segmented(QWidget):
    """Segment-Umschalter: mehrere Optionen in einer Kapsel, genau eine (oder keine) aktiv."""

    changed = Signal(int)

    def __init__(self, labels: list[str], parent=None, allow_none: bool = False):
        super().__init__(parent)
        self.setObjectName("segmented")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.allow_none = allow_none
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(2)
        self.buttons: list[QPushButton] = []
        for i, text in enumerate(labels):
            b = QPushButton(text)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            self.group.addButton(b, i)
            lay.addWidget(b)
            self.buttons.append(b)
        if self.buttons and not allow_none:
            self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self.changed.emit)

    def index(self) -> int:
        return self.group.checkedId()

    def set_index(self, i: int) -> None:
        """Setzt die Auswahl ohne ``changed`` auszulösen; -1 = keine (nur mit allow_none)."""
        if 0 <= i < len(self.buttons):
            self.buttons[i].setChecked(True)
        elif self.allow_none:
            self.group.setExclusive(False)
            for b in self.buttons:
                b.setChecked(False)
            self.group.setExclusive(True)


class SidebarDelegate(QStyledItemDelegate):
    """Zeichnet rechts in der Zeile einen grauen Zusatztext (z. B. die IP-Endung)."""

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        extra = index.data(SECONDARY_ROLE)
        if not extra:
            return
        painter.save()
        selected = bool(option.state & QStyle.State_Selected)
        painter.setPen(theme.color("on_accent") if selected else theme.color("muted"))
        f = option.font
        f.setPointSizeF(max(7.5, f.pointSizeF() - 1))
        painter.setFont(f)
        r = option.rect.adjusted(0, 0, -10, 0)
        painter.drawText(r, Qt.AlignRight | Qt.AlignVCenter, extra)
        painter.restore()


def flat_tool_button(text: str = "", tooltip: str = "") -> QToolButton:
    b = QToolButton()
    b.setText(text)
    b.setToolTip(tooltip)
    b.setProperty("flat", True)
    b.setPopupMode(QToolButton.InstantPopup)
    b.setCursor(Qt.PointingHandCursor)
    b.setAutoRaise(True)
    return b
