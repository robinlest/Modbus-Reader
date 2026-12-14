"""Prüft die englische Übersetzung: jeder Text der Oberfläche hat eine, Platzhalter stimmen überein."""
import ast
import string
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from modbus_reader.client import EXCEPTION_HELP  # noqa: E402
from modbus_reader.decode import TYPE_LABELS  # noqa: E402
from modbus_reader.gui.dialogs import COLS as PROFILE_COLS, WORD_ORDERS  # noqa: E402
from modbus_reader.gui.live_tab import COLS as LIVE_COLS  # noqa: E402
from modbus_reader.gui.main_window import SECTIONS, TABLE_NAMES  # noqa: E402
from modbus_reader.gui.raw_tab import ADDR_MODES, COL_TIPS, REG_COLS, VIEW_TYPES  # noqa: E402
from modbus_reader.i18n import LANGUAGES  # noqa: E402
from modbus_reader.i18n_en import EN  # noqa: E402
from modbus_reader.profiles import TABLES  # noqa: E402
from modbus_reader.scanner import SUNSPEC_MODEL_NAMES  # noqa: E402

# Texte, die nicht als tr("…")-Literal im Code stehen, aber übersetzt angezeigt werden
EXTRA = ["Nr.", "Gerät", "Start", "Dauer", "Werte", "Notiz", LANGUAGES[""]]


def collect_keys() -> list[str]:
    keys: list[str] = []

    def add(k):
        if isinstance(k, str) and k.strip() and k not in keys:
            keys.append(k)

    for f in sorted((ROOT / "modbus_reader").rglob("*.py")):
        if f.name.startswith("i18n"):
            continue
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and getattr(n.func, "id", None) == "tr" and n.args
                    and isinstance(n.args[0], ast.Constant)):
                add(n.args[0].value)
    for d in (TABLES, TYPE_LABELS, WORD_ORDERS, COL_TIPS, ADDR_MODES, VIEW_TYPES, TABLE_NAMES,
              SUNSPEC_MODEL_NAMES):
        for v in d.values():
            add(v)
    for title, hint in EXCEPTION_HELP.values():
        add(title)
        add(hint)
    for c in PROFILE_COLS + LIVE_COLS + SECTIONS + [c[1] for c in REG_COLS if c[2] is None] + EXTRA:
        add(c)
    return keys


def placeholders(text: str) -> set[str]:
    return {f[1] for f in string.Formatter().parse(text) if f[1]}


def main():
    keys = collect_keys()
    missing = [k for k in keys if k not in EN]
    unused = [k for k in EN if k not in keys]
    wrong = [k for k in keys if k in EN and placeholders(k) != placeholders(EN[k])]
    for k in missing:
        print("FEHLT:", repr(k))
    for k in unused:
        print("UNBENUTZT:", repr(k))
    for k in wrong:
        print("PLATZHALTER:", repr(k))
    assert not missing and not wrong and not unused, "Übersetzung unvollständig"

    # Umschalten funktioniert
    from modbus_reader import i18n
    from modbus_reader.decode import format_value
    i18n.set_language("en")
    assert i18n.tr("Abbrechen") == "Cancel"
    assert i18n.tr("{n} Gerät(e) gefunden", n=3) == "3 device(s) found"
    assert format_value(230.4) == "230.4" and format_value(True) == "ON"
    i18n.set_language("de")
    assert i18n.tr("Abbrechen") == "Abbrechen"
    assert format_value(230.4) == "230,4" and format_value(True) == "EIN"
    print(f"I18N TEST OK ({len(keys)} Texte)")


if __name__ == "__main__":
    main()
