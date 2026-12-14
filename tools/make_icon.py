"""Erzeugt das App-Icon: assets\\icon.png (256 px) und assets\\icon.ico (16–256 px).

Start: .venv\\Scripts\\python tools\\make_icon.py   (braucht Pillow: pip install pillow)
Motiv: abgerundetes Quadrat in Blau, darin ein weißes Rechteck-Signal (digitales Telegramm)
mit einem gelben Punkt am Ende (der gelesene Wert).
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
S = 1024  # Zeichenfläche, wird danach verkleinert


def render() -> QImage:
    img = QImage(S, S, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)

    # Hintergrund: abgerundetes Quadrat mit dezentem Verlauf
    grad = QLinearGradient(0, 0, S, S)
    grad.setColorAt(0, QColor("#2F80ED"))
    grad.setColorAt(1, QColor("#1A4FB0"))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(grad))
    p.drawRoundedRect(QRectF(48, 48, S - 96, S - 96), 230, 230)

    # Rechteck-Signal
    dx = -28  # Gesamtmotiv optisch zentrieren
    path = QPainterPath(QPointF(210 + dx, 620))
    for x, y in [(330, 620), (330, 400), (480, 400), (480, 620),
                 (560, 620), (560, 400), (710, 400), (710, 620), (735, 620)]:
        path.lineTo(x + dx, y)
    pen = QPen(QColor("white"), 64, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)

    # Messpunkt
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#FFC940"))
    p.drawEllipse(QPointF(855 + dx, 620), 56, 56)
    p.end()
    return img


def main():
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)  # noqa: F841
    OUT.mkdir(exist_ok=True)
    big = OUT / "icon_1024.png"
    render().save(str(big))
    im = Image.open(big).convert("RGBA")
    im.resize((256, 256), Image.LANCZOS).save(OUT / "icon.png")
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    im.save(OUT / "icon.ico", sizes=sizes)
    big.unlink()
    print("Icon erzeugt:", OUT / "icon.ico")


if __name__ == "__main__":
    main()
