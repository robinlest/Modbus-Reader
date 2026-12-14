"""Start: python -m modbus_reader"""
import sys


def _ensure_streams():
    """In der .exe (ohne Konsole) gibt es kein stdout/stderr: in Datei umleiten."""
    if sys.stdout is None or sys.stderr is None:
        from .paths import data_root
        log = open(data_root() / "fehlerprotokoll.txt", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        if sys.stdout is None:
            sys.stdout = log
        if sys.stderr is None:
            sys.stderr = log


def main():
    _ensure_streams()
    from PySide6.QtWidgets import QApplication

    from .gui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("Modbus Reader")
    from . import __version__
    app.setApplicationVersion(__version__)
    # Sprache vor dem Aufbau der Fenster festlegen
    from . import i18n
    from . import settings as settings_mod
    i18n.set_language(settings_mod.load().language)
    if i18n.language() == "de":
        # Standard-Knöpfe von Qt (Ja/Nein …) auf Deutsch
        from PySide6.QtCore import QLibraryInfo, QTranslator
        qt_tr = QTranslator(app)
        if qt_tr.load("qtbase_de", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            app.installTranslator(qt_tr)
    app.setStyle("Fusion")
    from .gui import theme
    theme.apply(app)
    from PySide6.QtGui import QIcon

    from .paths import asset
    if asset("icon.ico").exists():
        app.setWindowIcon(QIcon(str(asset("icon.ico"))))
    if sys.platform == "win32":
        # Eigenes Taskleisten-Symbol statt des Python-Symbols
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ModbusReader")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
