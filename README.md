# Modbus Reader

Windows-Programm zum Auslesen von Modbus-TCP-Geräten. Gedacht für PV-Wechselrichter, Speicher,
Wärmepumpen, Wallboxen und Zähler. Eine Einführung in Modbus steht in der App unter
**Hilfe → Modbus-Grundlagen** (F1).

## Installation

Lade unter **Releases** die Datei `ModbusReader-Setup-X.Y.Z.exe` herunter und starte sie. Der Installer
legt das Programm unter *Programme* ab, erstellt eine Verknüpfung auf dem Desktop und im Startmenü und
trägt die App unter *Einstellungen → Apps* ein, wo sie sich auch wieder deinstallieren lässt. Ein Update
installierst du einfach über die alte Version. Deine Projekte, Profile und Einstellungen in
`Dokumente\ModbusReader` bleiben dabei und beim Deinstallieren erhalten.

**Sprache:** Deutsch oder Englisch, unter *Einstellungen → Sprache*. Standard ist die Sprache von Windows.

## Aus dem Quellcode starten und bauen

```powershell
python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.\.venv\Scripts\python.exe run.py
```

Programm und Installer bauen:

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Das ergibt `dist\ModbusReader\ModbusReader.exe` und, wenn [Inno Setup 6](https://jrsoftware.org/isinfo.php)
installiert ist (`winget install JRSoftware.InnoSetup`), den Installer `dist\installer\ModbusReader-Setup-X.Y.Z.exe`.

## Versionsnummern

Die Versionsnummer steht nur an einer Stelle: `__version__` in `modbus_reader/__init__.py`. Sie folgt
[Semantic Versioning](https://semver.org/lang/de/) (`MAJOR.MINOR.PATCH`):

- **PATCH** (1.0.0 → 1.0.1): Fehlerkorrekturen
- **MINOR** (1.0.1 → 1.1.0): neue Funktionen, alte Projekte und Profile funktionieren weiter
- **MAJOR** (1.1.0 → 2.0.0): Änderungen, die nicht mehr rückwärtskompatibel sind

`build.ps1` überträgt die Nummer in die Dateiinfo der EXE, den Über-Dialog und den Installer.
Für ein Release: Nummer erhöhen, Eintrag in `CHANGELOG.md`, bauen, Git-Tag `vX.Y.Z` setzen und auf
GitHub ein Release mit der Setup-Datei anlegen.

## Erste Schritte

1. Prüfe am Gerät, ob **Modbus TCP aktiviert** ist, und notiere die IP-Adresse.
2. Lege links mit **+ Projekt** ein Projekt an, z.B. pro Kunde oder Baustelle.
3. Füge mit **+ Gerät** das Gerät hinzu: IP, Port 502, Unit-ID und, falls vorhanden, ein Profil.
   Unbekannte Daten findest du im Reiter **Scanner**: Netz durchsuchen, dann Unit-IDs suchen und
   SunSpec erkennen lassen.
4. Im Reiter **Live-Werte** liest du die Werte laut Profil, live oder als Aufzeichnung.
5. Im Reiter **Register lesen** fragst du einzelne Adressen ab. Jeder Wert erscheint in allen Deutungen.
   Die passende Zelle übernimmst du mit **Ins Profil übernehmen**.

## Die Reiter

| Reiter | Wofür |
|---|---|
| Live-Werte | Datenpunkte des Profils zyklisch lesen, Verlauf als Diagramm, aufzeichnen (Start/Stopp) |
| Register lesen | Beliebige Adressen lesen (auch in Handbuch-Zählweise 40001/30001), Werte in allen Datentypen, schreiben |
| Scanner | Netzwerk nach Port 502 durchsuchen, Unit-IDs finden, SunSpec erkennen, Register-Bereiche abtasten |
| Aufzeichnungen | Gespeicherte Messreihen des Projekts als Diagramm ansehen |

## Speicherorte

Alles liegt in `Dokumente\ModbusReader` (Menü **Datei → Datenordner öffnen**):

- `Projekte\<Name>\projekt.json` enthält die Geräte eines Projekts, `aufzeichnungen.sqlite` die Messwerte.
- `Profile\*.json` enthält deine eigenen Geräteprofile.
- `einstellungen.json` enthält die Einstellungen.

Mitgelieferte Profile (im Ordner `profiles`):

- **Eastron SDM630**: Energiezähler
- **SunSpec Typenschild**: für alle SunSpec-Wechselrichter
- **Hager flow R1**: leere Vorlage. Trage hier die Register aus der Hager-Dokumentation ein.

## Profile (JSON)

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

## Schreiben

Das Schreiben ist ab Werk **gesperrt**. Du schaltest es unter **Einstellungen → Schreiben erlauben** frei.
Auch dann muss jeder Schreibvorgang einzeln bestätigt werden.

## Üben ohne Gerät: Simulator

```powershell
.\.venv\Scripts\python.exe tools\simulator.py
```

Der Simulator läuft auf `127.0.0.1`, Port `5020`. Unit-ID 1 ist ein SDM630-ähnlicher Zähler, Unit-ID 3 ein SunSpec-Wechselrichter.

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

---

## Optional: Anbindung an einen KI-Assistenten (MCP)

Die App funktioniert vollständig ohne KI. Auf Wunsch kann ein KI-Assistent wie Claude Code über die
MCP-Schnittstelle mithelfen, etwa um Register zu deuten oder Profile zu erstellen.

1. Setze in der App unter **Einstellungen → MCP-Schnittstelle aktivieren** den Haken. Der Standard-Port ist 8502.
2. Melde die Schnittstelle einmalig in Claude Code an:
   ```powershell
   claude mcp add --transport http modbus-reader http://127.0.0.1:8502/mcp
   ```

Wichtig dabei:

- Die Schnittstelle ist nur von diesem PC aus erreichbar und funktioniert nur, solange die App läuft.
- Alle Zugriffe erscheinen im Protokoll mit dem Kennzeichen `[KI]`.
- Schreiben ist nur möglich, wenn es in den Einstellungen erlaubt ist. Zusätzlich muss jeder Schreibversuch
  der KI in der App per Dialog bestätigt werden.
- Netz- und Register-Scans sowie das Anlegen von Projekten bleiben dir vorbehalten.

Verfügbare Werkzeuge: `list_devices`, `read_registers`, `read_device`, `decode_value`, `encode_value`,
`list_profiles`, `get_profile`, `save_profile`, `list_recordings`, `get_recording`, `write_registers`, `app_status`.

## Lizenz und Hinweise

Veröffentlicht unter der [MIT-Lizenz](LICENSE). Die Oberfläche nutzt PySide6/Qt (LGPL).

Die mitgelieferten Geräteprofile wurden nach öffentlich verfügbaren Angaben erstellt. Es besteht keine
Verbindung zu den genannten Herstellern; Marken gehören ihren jeweiligen Inhabern. Angaben ohne Gewähr.

Die Windows-EXE ist nicht signiert, daher kann Windows SmartScreen beim ersten Start warnen
(„Weitere Informationen“ → „Trotzdem ausführen“).
