# Changelog

Alle wichtigen Änderungen an Modbus Reader. Versionsnummern nach [Semantic Versioning](https://semver.org/lang/de/).

## [1.0.0] – 2026-12-14

Erste öffentliche Version.

Modbus Reader ist ein Windows-Programm zum Auslesen von Modbus-TCP-Geräten, gedacht für
PV-Wechselrichter, Batteriespeicher, Wärmepumpen, Wallboxen und Zähler. Es richtet sich an
Installateure und Technikinteressierte, die Werte prüfen, Registerlisten nachvollziehen oder
Anlagen über längere Zeit beobachten wollen.

### Projekte und Geräte
- Geräte nach Projekten ordnen, z. B. pro Kunde oder Baustelle, mit Notizen
- Je Gerät IP-Adresse, Port, Unit-ID und ein Geräteprofil hinterlegen
- Ein Status-Punkt in der Seitenleiste zeigt, ob ein Gerät antwortet

### Live-Werte
- Alle Werte eines Geräteprofils einmal oder fortlaufend im eingestellten Intervall lesen
- Verlauf eines Wertes als Diagramm
- Aufzeichnungen mit Notiz speichern und später im Bereich *Aufzeichnungen* ansehen

### Register lesen
- Beliebige Adressen aus Holding- und Input-Registern, Coils und Discrete Inputs lesen
- Adressen wahlweise so eingeben, wie sie im Handbuch stehen (ab 1 oder als 40001/30001)
- Jeder Wert erscheint in allen gängigen Datentypen und Wortfolgen nebeneinander, plausible
  Kommazahlen sind hervorgehoben
- Passende Werte mit einem Klick als Datenpunkt ins Profil übernehmen

### Scanner
- Netzwerk nach Geräten mit offenem Modbus-Port durchsuchen
- Unit-IDs eines Geräts oder Gateways finden
- SunSpec-Geräte erkennen und Hersteller, Modell, Seriennummer und Datenblöcke anzeigen
- Register-Bereiche abtasten, um vorhandene Adressen zu finden

### Geräteprofile
- Mitgelieferte Profile für Eastron SDM630, Hager flow (System, Zähler, Speicher, Wallbox,
  SG-Ready) und SunSpec Common
- Eigene Profile im Editor anlegen und bearbeiten (Datentyp, Faktor, Einheit, Wortfolge, Adress-Offset)
- Profile sind einfache JSON-Dateien und lassen sich weitergeben

### Schreiben in Geräte
- Standardmäßig gesperrt, nur in den Einstellungen freizuschalten
- Jeder Schreibvorgang zeigt Gerät, Adresse und Werte und muss bestätigt werden

### Weiteres
- Verständliche Fehlermeldungen mit Hinweisen zur Ursache, z. B. falsche Unit-ID oder Adresse
- Eingebaute Einführung *Modbus-Grundlagen* (F1)
- Oberfläche auf Deutsch und Englisch, Standard ist die Sprache von Windows
- Heller und dunkler Modus nach der Windows-Einstellung
- Optionale MCP-Schnittstelle, über die ein KI-Assistent auf diesem PC Werte lesen und Profile
  pflegen kann (standardmäßig aus)
- Windows-Installer mit Desktop- und Startmenü-Verknüpfung. Projekte und Einstellungen bleiben
  bei Updates und beim Deinstallieren erhalten
