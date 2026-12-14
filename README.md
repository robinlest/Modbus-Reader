# Modbus Reader

Ein Windows-Programm, mit dem du Werte aus Geräten mit Modbus TCP ausliest. Dazu gehören zum Beispiel
PV-Wechselrichter, Batteriespeicher, Wärmepumpen, Wallboxen und Energiezähler.
Du brauchst dafür keine Programmierkenntnisse. Wenn du Modbus noch nicht kennst, findest du in der App
unter **Hilfe → Modbus-Grundlagen** (Taste F1) eine kurze Einführung.

## Was du damit machen kannst

- **Live-Werte ansehen:** Leistung, Spannung, Ladestand usw. laufend lesen und als Verlauf anzeigen
- **Aufzeichnen:** Messreihen speichern und später als Diagramm ansehen
- **Geräte finden:** das Netzwerk nach Modbus-Geräten durchsuchen, Unit-IDs ermitteln, SunSpec-Geräte erkennen
- **Unbekannte Register erkunden:** beliebige Adressen lesen und den Wert in allen gängigen Datentypen
  sehen, um herauszufinden, was dahintersteckt
- **Eigene Geräteprofile anlegen:** gefundene Werte mit einem Klick ins Profil übernehmen
- **Projekte:** Geräte nach Kunde oder Baustelle ordnen
- Oberfläche auf **Deutsch und Englisch**

## Installation

1. Lade unter [**Releases**](../../releases/latest) die Datei `ModbusReader-Setup-X.Y.Z.exe` herunter.
2. Starte sie und folge dem Installer. Danach findest du den Modbus Reader auf dem Desktop und im Startmenü.

Beim ersten Start kann Windows SmartScreen warnen, weil das Programm nicht digital signiert ist.
Klicke dann auf **Weitere Informationen → Trotzdem ausführen**.

**Update:** Die neue Setup-Datei einfach über die alte Version installieren. Deine Projekte, Profile und
Einstellungen bleiben erhalten, auch beim Deinstallieren (über *Windows-Einstellungen → Apps*).

## Erste Schritte

1. **Am Gerät Modbus TCP einschalten.** Wo das geht, steht in der Anleitung des Geräts. Notiere dir die
   IP-Adresse des Geräts.
2. **Projekt anlegen:** links auf **+ Projekt** klicken, z. B. eins pro Kunde oder Anlage.
3. **Gerät hinzufügen:** mit **+ Gerät** die IP-Adresse eintragen. Port ist meist 502, die Unit-ID steht
   in der Geräteanleitung (oft 1). Wenn es für dein Gerät ein Profil gibt, wähle es aus.
   Kennst du IP oder Unit-ID nicht, hilft der Reiter **Scanner**.
4. **Werte ansehen:** Im Reiter **Live-Werte** erscheinen die Werte aus dem Profil.
   Mit **Start** zeichnest du sie auf.
5. **Ohne Profil:** Im Reiter **Register lesen** fragst du einzelne Adressen aus der Herstellerdoku ab.
   Passt ein Wert, übernimmst du ihn mit **Ins Profil übernehmen**. So entsteht nach und nach ein
   eigenes Profil.

## Mitgelieferte Geräteprofile

| Profil | Gerät |
|---|---|
| Eastron SDM630 | Energiezähler |
| SunSpec – Typenschild | Hersteller, Modell und Seriennummer aller SunSpec-Geräte (viele Wechselrichter) |
| Hager flow – System, Speicher, Zähler, Wallbox, SG-Ready | Hager flow Energiemanagement |

Für andere Geräte legst du dir in der App ein eigenes Profil an.

## Sicherheit: Schreiben in Geräte

Der Modbus Reader **liest** standardmäßig nur. Werte in ein Gerät zu schreiben kann dessen Verhalten
ändern. Deshalb ist das ab Werk gesperrt. Du kannst es unter **Einstellungen → Schreiben erlauben**
freischalten. Auch dann musst du jeden einzelnen Schreibvorgang bestätigen.

## Wo liegen meine Daten?

Alles liegt in `Dokumente\ModbusReader`. In der App kommst du über **Datei → Datenordner öffnen**
direkt dorthin. Den Ordner kannst du sichern oder auf einen anderen PC kopieren.

## Optional: Hilfe von einem KI-Assistenten

Wer möchte, kann einen KI-Assistenten wie Claude Code anbinden. Er kann dann zum Beispiel beim Deuten
unbekannter Register oder beim Erstellen von Profilen helfen. Das ist ausgeschaltet und für die normale
Nutzung nicht nötig.

<details>
<summary>So richtest du es ein</summary>

1. In der App unter **Einstellungen → MCP-Schnittstelle aktivieren** den Haken setzen (Port 8502).
2. Einmalig in Claude Code anmelden:
   ```powershell
   claude mcp add --transport http modbus-reader http://127.0.0.1:8502/mcp
   ```

Die Schnittstelle ist nur von deinem eigenen PC aus erreichbar und nur, solange die App läuft. Alles, was
die KI tut, steht im Protokoll mit dem Kennzeichen `[KI]`. Die KI kann nur schreiben, wenn du das
Schreiben erlaubt hast, und jeder Versuch muss von dir in der App bestätigt werden. Geräte im Netz
suchen und Projekte anlegen kannst nur du selbst.

</details>

## Fragen, Fehler, Ideen

Fehler und Wünsche gerne unter [**Issues**](../../issues) melden. Hilfreich sind dabei: Version
(*Hilfe → Über*), Gerät und Hersteller, und was du erwartet hast.

Wer am Programm mitentwickeln oder es selbst bauen möchte, findet alles in [CONTRIBUTING.md](CONTRIBUTING.md).

## Lizenz und Hinweise

Veröffentlicht unter der [MIT-Lizenz](LICENSE). Die Oberfläche nutzt PySide6/Qt (LGPL).

Es besteht keine Verbindung zu den genannten Herstellern. Marken gehören ihren jeweiligen Inhabern.
Alle Angaben in den Geräteprofilen ohne Gewähr.
