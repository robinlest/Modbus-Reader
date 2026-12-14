"""Sprache der Oberfläche (Deutsch/Englisch).

Die deutschen Texte im Code sind die Schlüssel. ``tr("…")`` liefert bei Englisch die
Übersetzung aus ``i18n_en.EN``; fehlt eine, bleibt der deutsche Text stehen.
Platzhalter werden benannt übergeben: ``tr("Gerät {name}", name=d.name)``.
Die Sprache wird beim Start gesetzt; ein Wechsel wirkt nach einem Neustart.
"""
from __future__ import annotations

import locale
import os

LANGUAGES = {"": "Automatisch (Systemsprache)", "de": "Deutsch", "en": "English"}

_lang = "de"


def system_language() -> str:
    """'de' bei deutschsprachigem Windows, sonst 'en'."""
    try:
        from PySide6.QtCore import QLocale
        name = QLocale.system().name()
    except Exception:  # noqa: BLE001
        name = locale.getlocale()[0] or ""
    return "de" if name.lower().startswith("de") else "en"


def resolve(setting: str) -> str:
    env = os.environ.get("MODBUS_READER_LANG", "")
    choice = env or setting
    return choice if choice in ("de", "en") else system_language()


def set_language(lang: str) -> None:
    global _lang
    _lang = resolve(lang)


def language() -> str:
    return _lang


def tr(text: str, **kw) -> str:
    if _lang == "en":
        from .i18n_en import EN
        text = EN.get(text, text)
    return text.format(**kw) if kw else text


def decimal_comma() -> bool:
    return _lang == "de"
