"""Erzeugt die Windows-Dateiinfo (Version, Hersteller …) für PyInstaller aus modbus_reader.__version__.

Aufruf: python tools/version_info.py <Zieldatei>   (wird von build.ps1 aufgerufen)
Ohne Ziel wird nur die Versionsnummer ausgegeben.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from modbus_reader import __author__, __copyright__, __version__  # noqa: E402

TEMPLATE = """# UTF-8 – automatisch erzeugt von tools/version_info.py, nicht von Hand ändern
VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040704B0', [
      StringStruct('CompanyName', '{author}'),
      StringStruct('FileDescription', 'Modbus Reader'),
      StringStruct('FileVersion', '{v}'),
      StringStruct('InternalName', 'ModbusReader'),
      StringStruct('LegalCopyright', '{copy}'),
      StringStruct('OriginalFilename', 'ModbusReader.exe'),
      StringStruct('ProductName', 'Modbus Reader'),
      StringStruct('ProductVersion', '{v}')])]),
    VarFileInfo([VarStruct('Translation', [0x0407, 1200, 0x0409, 1200])])
  ]
)
"""


def main():
    if not re.fullmatch(r"\d+\.\d+\.\d+", __version__):
        sys.exit(f"Versionsnummer '{__version__}' muss MAJOR.MINOR.PATCH sein (z.B. 1.2.0).")
    if len(sys.argv) < 2:
        print(__version__)
        return
    nums = tuple(int(x) for x in __version__.split(".")) + (0,)
    Path(sys.argv[1]).write_text(
        TEMPLATE.format(t=nums, v=__version__, author=__author__, copy=__copyright__), encoding="utf-8")
    print(__version__)


if __name__ == "__main__":
    main()
