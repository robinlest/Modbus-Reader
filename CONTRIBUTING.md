# Mitentwickeln

## Aus dem Quellcode starten

Voraussetzung ist Python 3 unter Windows.

```powershell
python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.\.venv\Scripts\python.exe run.py
```

## Bauen

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Das ergibt `dist\ModbusReader\ModbusReader.exe` und, wenn [Inno Setup 6](https://jrsoftware.org/isinfo.php)
installiert ist (`winget install JRSoftware.InnoSetup`), den Installer `dist\installer\ModbusReader-Setup-X.Y.Z.exe`.

## Testen ohne Gerät: Simulator

```powershell
.\.venv\Scripts\python.exe tools\simulator.py
```

Der Simulator läuft auf `127.0.0.1`, Port `5020`. Unit-ID 1 ist ein SDM630-ähnlicher Zähler, Unit-ID 3 ein
SunSpec-Wechselrichter.

## Tests

```powershell
.\.venv\Scripts\python.exe tests\test_core.py
```

```powershell
.\.venv\Scripts\python.exe tests\test_gui_mcp.py
```

```powershell
.\.venv\Scripts\python.exe tests\test_i18n.py
```

`test_i18n.py` prüft, dass jeder Text der Oberfläche eine englische Übersetzung hat. Neue Texte im Code
mit `tr("…")` markieren und in `modbus_reader/i18n_en.py` übersetzen.

## Profilformat (JSON)

Eigene Profile liegen in `Dokumente\ModbusReader\Profile`, mitgelieferte im Ordner `profiles`.

```json
{
  "name": "Mein Gerät",
  "address_offset": 0,
  "default_unit_id": 1,
  "points": [
    {"name": "Spannung L1", "address": 0, "table": "input", "type": "float32",
     "unit": "V", "scale": 1, "word_order": "big"}
  ]
}
```

| Feld | Bedeutung |
|---|---|
| `table` | `holding`, `input`, `coil` oder `discrete` |
| `type` | `uint16`, `int16`, `uint32`, `int32`, `float32`, `uint64`, `int64`, `float64`, `string` (mit `count` = Anzahl Register) oder `bool` |
| `word_order` | `big` = ABCD (Standard), `little` = CDAB |
| `scale` | Faktor. Der angezeigte Wert ist Rohwert × Faktor. |
| `address_offset` | Wird von allen Adressen abgezogen: 0 für Protokoll-Adressen, 1 wenn das Handbuch ab 1 zählt, 40001 bei Schreibweise 4xxxx |
| `writable` | `true`: Der Wert lässt sich in der Live-Ansicht schreiben (nur wenn Schreiben erlaubt ist) |

## Datenordner

`Dokumente\ModbusReader`:

- `Projekte\<Name>\projekt.json`: Geräte eines Projekts, `aufzeichnungen.sqlite`: Messwerte
- `Profile\*.json`: eigene Geräteprofile
- `einstellungen.json`: Einstellungen

## MCP-Werkzeuge

`list_devices`, `read_registers`, `read_device`, `decode_value`, `encode_value`, `list_profiles`,
`get_profile`, `save_profile`, `list_recordings`, `get_recording`, `write_registers`, `app_status`.

## Neue Version veröffentlichen

Die Versionsnummer steht nur in `__version__` in `modbus_reader/__init__.py` und folgt
[Semantic Versioning](https://semver.org/lang/de/):

- **PATCH** (1.0.0 → 1.0.1): Fehlerkorrekturen
- **MINOR** (1.0.1 → 1.1.0): neue Funktionen, alte Projekte und Profile funktionieren weiter
- **MAJOR** (1.1.0 → 2.0.0): nicht mehr rückwärtskompatible Änderungen

`build.ps1` überträgt die Nummer in die EXE, den Über-Dialog und den Installer. Ablauf: Nummer erhöhen,
Eintrag in `CHANGELOG.md`, bauen, Git-Tag `vX.Y.Z` setzen, auf GitHub ein Release mit der Setup-Datei anlegen.
