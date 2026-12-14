"""Englische Übersetzungen. Schlüssel = deutscher Text im Code (siehe i18n.tr).

Neue Texte: im Code mit tr("…") markieren und hier übersetzen.
tests/test_i18n.py prüft, dass nichts fehlt und die Platzhalter passen.
"""

EN = {
    # --- Verbindung / Fehler (client.py, scanner.py) ---
    "Fehlercode {code}": "Error code {code}",
    "Gerät meldet: {title} (Code {code}). {hint}": "Device reports: {title} (code {code}). {hint}",
    "Unbekannte Tabelle: {table}": "Unknown table: {table}",
    "Adresse {addr} liegt außerhalb 0…65535.": "Address {addr} is outside 0…65535.",
    "Keine Verbindung zu {host}:{port}. Prüfe IP-Adresse, Netzwerk-Kabel/WLAN und ob 'Modbus TCP' im Gerät "
    "aktiviert ist (oft standardmäßig aus).":
        "No connection to {host}:{port}. Check the IP address, network cable/Wi-Fi and whether 'Modbus TCP' "
        "is enabled on the device (often off by default).",
    "In Input-Register und Discrete Inputs kann man nicht schreiben.":
        "Input registers and discrete inputs cannot be written.",
    "Kommunikationsfehler: {err}": "Communication error: {err}",
    "Fehlerantwort: {resp}": "Error response: {resp}",
    "Keine Antwort vom Gerät. Häufigste Ursache: falsche Unit-ID (Slave-ID). Viele Geräte nutzen 1, SMA z.B. 3, "
    "manche 126 oder 247.":
        "No response from the device. Most common cause: wrong unit ID (slave ID). Many devices use 1, "
        "SMA e.g. 3, some 126 or 247.",
    "Bereich zu groß (max. 4096 Adressen). Bitte z.B. /24 verwenden.":
        "Range too large (max. 4096 addresses). Please use e.g. /24.",
    "Keine Verbindung zu {host}:{port}.": "No connection to {host}:{port}.",
    "antwortet (Fehlercode {code} bei {label} {addr} – Gerät vorhanden)":
        "responds (error code {code} at {label} {addr} – device present)",
    "antwortet ({label} {addr} = {value})": "responds ({label} {addr} = {value})",
    "Unzulässige Funktion": "Illegal function",
    "Das Gerät kennt diese Register-Art nicht. Versuche 'Input' statt 'Holding' (oder umgekehrt).":
        "The device does not know this register type. Try 'Input' instead of 'Holding' (or vice versa).",
    "Unzulässige Adresse": "Illegal address",
    "Diese Adresse gibt es im Gerät nicht. Häufige Ursache: Handbuch zählt ab 1 (oder 40001), Protokoll ab 0. "
    "Probiere Adresse −1 bzw. die Einstellung 'Handbuch-Zählung'. Manche Geräte erlauben auch nur das Lesen "
    "ganzer Blöcke.":
        "This address does not exist on the device. Common cause: the manual counts from 1 (or 40001), the "
        "protocol from 0. Try address −1 or the 'manual numbering' setting. Some devices also only allow "
        "reading whole blocks.",
    "Unzulässiger Wert": "Illegal value",
    "Anzahl oder Wert passt nicht. Eventuell zu viele Register auf einmal oder ein 32-Bit-Wert wurde nur halb "
    "gelesen.":
        "Count or value does not fit. Maybe too many registers at once, or only half of a 32-bit value was read.",
    "Gerätefehler": "Device failure",
    "Das Gerät konnte die Anfrage intern nicht ausführen.": "The device could not execute the request internally.",
    "Bestätigt": "Acknowledged",
    "Anfrage angenommen, Verarbeitung dauert noch.": "Request accepted, processing is still in progress.",
    "Gerät beschäftigt": "Device busy",
    "Später erneut versuchen oder das Abfrage-Intervall vergrößern.":
        "Try again later or increase the polling interval.",
    "Gateway: Pfad nicht verfügbar": "Gateway: path unavailable",
    "Das Gateway kennt das Zielgerät nicht. Unit-ID prüfen.":
        "The gateway does not know the target device. Check the unit ID.",
    "Gateway: Zielgerät antwortet nicht": "Gateway: target device not responding",
    "Hinter dem Gateway antwortet niemand mit dieser Unit-ID. Unit-ID, RS485-Verkabelung, Baudrate und Parität "
    "am Gateway prüfen.":
        "Nothing behind the gateway responds with this unit ID. Check the unit ID, RS485 wiring, baud rate "
        "and parity on the gateway.",

    # --- Werte, Tabellen, Datentypen ---
    "EIN": "ON",
    "AUS": "OFF",
    "EIN (1)": "ON (1)",
    "AUS (0)": "OFF (0)",
    "n. v.": "n/a",
    "(n/v)": "(n/a)",
    "Holding-Register (4xxxx, lesen/schreiben)": "Holding registers (4xxxx, read/write)",
    "Input-Register (3xxxx, nur lesen)": "Input registers (3xxxx, read only)",
    "Coils (0xxxx, Bit lesen/schreiben)": "Coils (0xxxx, bit read/write)",
    "Discrete Inputs (1xxxx, Bit nur lesen)": "Discrete inputs (1xxxx, bit read only)",
    "Holding-Register": "Holding register",
    "Coil": "Coil",
    "Input-Register": "Input register",
    "Discrete Input": "Discrete input",
    "uint16 – Ganzzahl 0…65535": "uint16 – integer 0…65535",
    "int16 – Ganzzahl ±32767": "int16 – integer ±32767",
    "uint32 – Ganzzahl (2 Register)": "uint32 – integer (2 registers)",
    "int32 – Ganzzahl ± (2 Register)": "int32 – integer ± (2 registers)",
    "float32 – Kommazahl (2 Register)": "float32 – decimal (2 registers)",
    "uint64 – Ganzzahl (4 Register)": "uint64 – integer (4 registers)",
    "int64 – Ganzzahl ± (4 Register)": "int64 – integer ± (4 registers)",
    "float64 – Kommazahl (4 Register)": "float64 – decimal (4 registers)",
    "string – Text": "string – text",
    "bool – Ein/Aus": "bool – on/off",
    "ABCD – Standard (High-Wort zuerst)": "ABCD – standard (high word first)",
    "CDAB – getauscht (Low-Wort zuerst)": "CDAB – swapped (low word first)",
    "Ganzzahl ohne Vorzeichen (0…65535) aus einem Register": "Unsigned integer (0…65535) from one register",
    "Ganzzahl mit Vorzeichen (−32768…32767) aus einem Register": "Signed integer (−32768…32767) from one register",
    "Die zwei Bytes als Text-Zeichen (für Seriennummern, Modellnamen)":
        "The two bytes as text characters (for serial numbers, model names)",
    "Kommazahl aus diesem + nächstem Register, Standard-Reihenfolge":
        "Decimal number from this + next register, standard order",
    "Kommazahl aus diesem + nächstem Register, Wörter getauscht": "Decimal number from this + next register, words swapped",
    "32-Bit-Ganzzahl aus diesem + nächstem Register": "32-bit integer from this + next register",
    "32-Bit-Ganzzahl, Wörter getauscht": "32-bit integer, words swapped",
    "32-Bit-Ganzzahl mit Vorzeichen": "Signed 32-bit integer",
    "32-Bit-Ganzzahl mit Vorzeichen, Wörter getauscht": "Signed 32-bit integer, words swapped",
    "Protokoll-Adresse (ab 0)": "Protocol address (from 0)",
    "Handbuch zählt ab 1": "Manual counts from 1",
    "Handbuch mit Vorsatz (40001 / 30001 …)": "Manual with prefix (40001 / 30001 …)",
    "Alle Deutungen (Standard)": "All interpretations (default)",

    # --- SunSpec-Modelle ---
    "Common (Hersteller/Modell)": "Common (manufacturer/model)",
    "Wechselrichter 1-phasig": "Inverter single-phase",
    "Wechselrichter Split-Phase": "Inverter split-phase",
    "Wechselrichter 3-phasig": "Inverter three-phase",
    "WR 1-ph (float)": "Inverter 1-ph (float)",
    "WR Split (float)": "Inverter split (float)",
    "WR 3-ph (float)": "Inverter 3-ph (float)",
    "Typenschild": "Nameplate",
    "Grundeinstellungen": "Basic settings",
    "Messwerte/Status": "Measurements/status",
    "Steuerung": "Controls",
    "Speicher": "Storage",
    "MPPT (mehrere Strings)": "MPPT (multiple strings)",
    "Zähler 1-phasig": "Meter single-phase",
    "Zähler Split": "Meter split-phase",
    "Zähler 3-phasig (Stern)": "Meter three-phase (wye)",
    "Zähler 3-phasig (Dreieck)": "Meter three-phase (delta)",
    "Zähler 1-ph (float)": "Meter 1-ph (float)",
    "Zähler 3-ph (float)": "Meter 3-ph (float)",
    "Batterie": "Battery",
    "Lithium-Batterie": "Lithium battery",

    # --- Allgemeine Knöpfe ---
    "OK": "OK",
    "Abbrechen": "Cancel",
    "Speichern": "Save",
    "Schließen": "Close",
    "Löschen": "Delete",
    "Entfernen": "Remove",
    "Bearbeiten …": "Edit …",
    "Entfernen …": "Remove …",
    "Neu …": "New …",
    "Ordner öffnen": "Open folder",
    "Aktualisieren": "Refresh",
    "Fehler": "Error",

    # --- Projekt- und Geräte-Dialoge ---
    "Projekt": "Project",
    "z.B. Müller, Hauptstraße 5": "e.g. Smith, 5 Main Street",
    "Projektname:": "Project name:",
    "Kunde / Ort:": "Customer / site:",
    "Notizen:": "Notes:",
    "Gerät": "Device",
    "z.B. Wechselrichter Garage": "e.g. Inverter garage",
    "z.B. 192.168.178.50": "e.g. 192.168.178.50",
    "IP-Adresse des Geräts oder des Modbus-Gateways.": "IP address of the device or the Modbus gateway.",
    "Modbus TCP nutzt fast immer Port 502.": "Modbus TCP almost always uses port 502.",
    "Unit-ID (auch Slave-ID oder Geräteadresse). Meist 1. SMA: 3. Bei Gateways: die RS485-Adresse des Geräts "
    "dahinter.\nUnbekannt? Im Scanner 'Unit-IDs suchen' benutzen.":
        "Unit ID (also slave ID or device address). Usually 1. SMA: 3. With gateways: the RS485 address of "
        "the device behind it.\nUnknown? Use 'Search unit IDs' in the Scanner.",
    "(kein Profil – nur Register lesen)": "(no profile – read registers only)",
    "Name:": "Name:",
    "IP-Adresse:": "IP address:",
    "Port:": "Port:",
    "Unit-ID:": "Unit ID:",
    "Profil:": "Profile:",
    "Bitte einen Projektnamen eingeben.": "Please enter a project name.",
    "Bitte Name und IP-Adresse eingeben.": "Please enter a name and an IP address.",
    "{file} (fehlt!)": "{file} (missing!)",
    "  [eigenes]": "  [custom]",

    # --- Profil-Editor ---
    "Profil bearbeiten": "Edit profile",
    "Wird von jeder Adresse abgezogen, bevor gelesen wird.\n0 = Adressen sind Protokoll-Adressen (0-basiert)\n"
    "1 = Handbuch zählt ab 1\n40001 = Handbuch schreibt Holding-Register als 40001, 40002 …\n"
    "30001 = Handbuch schreibt Input-Register als 30001 …":
        "Subtracted from every address before reading.\n0 = addresses are protocol addresses (0-based)\n"
        "1 = manual counts from 1\n40001 = manual writes holding registers as 40001, 40002 …\n"
        "30001 = manual writes input registers as 30001 …",
    "Profilname:": "Profile name:",
    "Hersteller:": "Manufacturer:",
    "Modell:": "Model:",
    "Adress-Offset:": "Address offset:",
    "Standard-Port:": "Default port:",
    "Standard-Unit-ID:": "Default unit ID:",
    "+ Datenpunkt": "+ Data point",
    "− Entfernen": "− Remove",
    "Mitgeliefertes Profil: Beim Speichern entsteht eine eigene Kopie.":
        "Built-in profile: saving creates your own copy.",
    "Neues Profil": "New profile",
    "Profil": "Profile",
    "Name fehlt": "Name missing",
    "Zeile {n}: {err}": "Row {n}: {err}",
    "Name": "Name",
    "Adresse": "Address",
    "Tabelle": "Table",
    "Datentyp": "Data type",
    "Anz. Reg.": "No. regs",
    "Faktor": "Factor",
    "Einheit": "Unit",
    "Wortfolge": "Word order",
    "Schreibbar": "Writable",
    "Beschreibung": "Description",

    # --- Datenpunkt übernehmen ---
    "Als Datenpunkt ins Profil übernehmen": "Add as data point to profile",
    "z.B. Batterie Ladezustand": "e.g. Battery state of charge",
    " Register": " registers",
    "Nur für Text: wie viele Register der Text belegt (2 Zeichen je Register).\nSteht im Handbuch meist als "
    "'Länge' oder 'Length (word)'.":
        "Text only: how many registers the text uses (2 characters per register).\nUsually given in the "
        "manual as 'Length (word)'.",
    "Länge:": "Length:",
    "Rohwert × Faktor = angezeigter Wert. Steht im Handbuch z.B. '0,1 V' → 0.1":
        "Raw value × factor = displayed value. If the manual says e.g. '0.1 V' → 0.1",
    "z.B. V, A, W, kWh, %, °C": "e.g. V, A, W, kWh, %, °C",
    "➕ Neues Profil anlegen …": "➕ Create new profile …",
    "Name des neuen Profils": "Name of the new profile",
    "Adresse (Protokoll):": "Address (protocol):",
    "Tabelle:": "Table:",
    "Datentyp:": "Data type:",
    "Wortfolge:": "Word order:",
    "Faktor:": "Factor:",
    "Einheit:": "Unit:",
    "Datenpunkt": "Data point",
    "Bitte einen Namen eingeben.": "Please enter a name.",
    "Bitte einen Namen für das neue Profil eingeben.": "Please enter a name for the new profile.",
    " [mitgeliefert → Kopie]": " [built-in → copy]",

    # --- Einstellungen ---
    "Einstellungen": "Settings",
    "Verbindung": "Connection",
    " s": " s",
    "Wie lange auf eine Antwort gewartet wird.": "How long to wait for a response.",
    "Antwort-Timeout:": "Response timeout:",
    "Standard-Abfrageintervall:": "Default polling interval:",
    "Sprache": "Language",
    "Sprache / Language:": "Sprache / Language:",
    "Automatisch (Systemsprache)": "Automatic (system language)",
    "Schreiben in Geräte": "Writing to devices",
    "Schreiben erlauben": "Allow writing",
    "⚠ Schreiben verändert Einstellungen der Anlage (z.B. Leistungsbegrenzung, Ladestrom). Nur aktivieren, wenn "
    "du weißt, was das Register bewirkt. Jeder Schreibvorgang muss zusätzlich bestätigt werden.":
        "⚠ Writing changes the settings of the installation (e.g. power limit, charging current). Only enable "
        "it if you know what the register does. Every write must also be confirmed.",
    "Erweitert: Schnittstelle für KI-Assistenten (MCP)": "Advanced: interface for AI assistants (MCP)",
    "MCP-Schnittstelle aktivieren": "Enable MCP interface",
    "Optional. Erlaubt einem KI-Assistenten (z.B. Claude Code) auf diesem PC, über die App Werte zu lesen, "
    "Profile zu pflegen und Aufzeichnungen auszuwerten. Nur von diesem PC erreichbar. Schreibversuche müssen "
    "hier in der App bestätigt werden.":
        "Optional. Lets an AI assistant (e.g. Claude Code) on this PC read values, maintain profiles and "
        "analyse recordings through the app. Only reachable from this PC. Write attempts must be confirmed "
        "here in the app.",
    "Adresse:": "Address:",
    "Schreiben in Geräte wirklich erlauben?\n\nFalsche Werte können Anlagen fehlerhaft einstellen.":
        "Really allow writing to devices?\n\nWrong values can misconfigure installations.",

    # --- Hilfe / Über ---
    "Modbus-Grundlagen": "Modbus basics",
    "Über Modbus Reader": "About Modbus Reader",
    "Version {v}": "Version {v}",
    "Modbus TCP auslesen für PV, Speicher, Wärmepumpen, Wallboxen und Zähler.":
        "Read Modbus TCP devices: PV, batteries, heat pumps, wallboxes and meters.",
    "Entwickelt von": "Developed by",
    "Lizenz": "License",
    "Verwendet Qt/PySide6 (LGPL), pymodbus und pyqtgraph.": "Uses Qt/PySide6 (LGPL), pymodbus and pyqtgraph.",

    # --- Bereich Live ---
    "Kein Gerät ausgewählt": "No device selected",
    "Wähle links ein Gerät aus.": "Select a device on the left.",
    "▶  Live": "▶  Live",
    "Werte fortlaufend im eingestellten Intervall lesen.": "Read values continuously at the set interval.",
    "●  Aufzeichnen": "●  Record",
    "Zeichnet alle Zahlenwerte im eingestellten Intervall im Projekt auf.":
        "Records all numeric values at the set interval in the project.",
    "Wie oft die Werte abgefragt (und ggf. aufgezeichnet) werden.": "How often the values are polled (and recorded).",
    "Einmal lesen": "Read once",
    "Wert schreiben …": "Write value …",
    "Nur für Datenpunkte, die im Profil als 'schreibbar' markiert sind, und wenn Schreiben in den Einstellungen "
    "erlaubt ist.":
        "Only for data points marked as 'writable' in the profile, and if writing is allowed in the settings.",
    "Profil bearbeiten …": "Edit profile …",
    "Rohdaten anzeigen": "Show raw data",
    "Typ und Hinweis anzeigen": "Show type and note",
    "Alle Werte jetzt einmal lesen (F5).": "Read all values once now (F5).",
    "•••": "•••",
    "▲": "▲",
    "▼": "▼",
    "Hex": "Hex",
    "Weitere Aktionen": "More actions",
    "alle": "every",
    "Zeile anklicken, um den Verlauf anzuzeigen.": "Click a row to show its history.",
    "Unit {unit}": "Unit {unit}",
    "Rohdaten: {raw}": "Raw data: {raw}",
    "{name}: keine Werte – {err}": "{name}: no values – {err}",
    "{name}: {n} Werte gelesen, {time}": "{name}: {n} values read, {time}",
    "■  Stopp": "■  Stop",
    "Aufzeichnung": "Recording",
    "Notiz zur Aufzeichnung (optional):": "Note for this recording (optional):",
    "●  Aufnahme läuft": "●  Recording",
    "Aufzeichnung #{id} gestartet ({name}).": "Recording #{id} started ({name}).",
    "Aufzeichnung #{id} beendet.": "Recording #{id} stopped.",
    "Wert schreiben": "Write value",
    "Diesem Gerät ist kein Profil zugeordnet. Lies einzelne Adressen im Bereich 'Register' und übernimm sie ins "
    "Profil, oder wähle ein Profil unter 'Gerät bearbeiten'.":
        "No profile is assigned to this device. Read single addresses in the 'Register' section and add them "
        "to a profile, or choose a profile under 'Edit device'.",
    "Profil {name}": "Profile {name}",
    "Verlauf · {name}": "History · {name}",
    " – noch keine Werte": " – no values yet",
    "Ungültiger Wert: {err}": "Invalid value: {err}",
    "Profil konnte nicht geladen werden: {err}": "Profile could not be loaded: {err}",
    "Das Profil '{name}' enthält noch keine Datenpunkte.": "The profile '{name}' has no data points yet.",
    "schreibbar – Doppelklick zum Schreiben": "writable – double-click to write",
    "Aufzeichnung fehlgeschlagen: {err}": "Recording failed: {err}",
    "Neuer Wert für '{name}'": "New value for '{name}'",
    "Wert": "Value",
    "Tabelle / Typ": "Table / type",
    "Hinweis": "Note",
    "Rohdaten (hex | dezimal)": "Raw data (hex | decimal)",

    # --- Hauptfenster ---
    "Live": "Live",
    "Register": "Register",
    "Scanner": "Scanner",
    "Aufzeichnungen": "Recordings",
    "Projekt oder Gerät hinzufügen": "Add project or device",
    "Neues Projekt …": "New project …",
    "Neues Gerät …": "New device …",
    "Auswahl bearbeiten oder entfernen": "Edit or remove selection",
    "Projekte": "Projects",
    "Protokoll": "Log",
    "Protokoll ein- oder ausblenden": "Show or hide the log",
    "Daten werden gespeichert in: {path}": "Data is stored in: {path}",
    "&Datei": "&File",
    "Datenordner öffnen": "Open data folder",
    "Beenden": "Exit",
    "&Ansicht": "&View",
    "Protokoll ein/aus": "Toggle log",
    "&Profile": "&Profiles",
    "Profile verwalten …": "Manage profiles …",
    "Profil-Ordner öffnen": "Open profile folder",
    "&Einstellungen": "&Settings",
    "Einstellungen …": "Settings …",
    "&Hilfe": "&Help",
    "Modbus-Grundlagen …": "Modbus basics …",
    "Protokoll anzeigen": "Show log",
    "Über Modbus Reader …": "About Modbus Reader …",
    "Schreiben bestätigen": "Confirm write",
    "Gerät: {host}:{port}, Unit-ID {unit}\n{table} ab Adresse {addr}\nRegisterwerte: {regs}\nBedeutung: {desc}"
    "\n\nWirklich schreiben?":
        "Device: {host}:{port}, unit ID {unit}\n{table} from address {addr}\nRegister values: {regs}\n"
        "Meaning: {desc}\n\nReally write?",
    "Schreiben": "Write",
    "Schreiben {state} ({source}): {host} {table} {addr} = [{regs}] – {desc}":
        "Write {state} ({source}): {host} {table} {addr} = [{regs}] – {desc}",
    "Profile verwalten": "Manage profiles",
    "Willkommen! Lege links mit ＋ ein Projekt an, dann ein Gerät – oder suche im Bereich 'Scanner'.":
        "Welcome! Create a project on the left with ＋, then a device – or search in the 'Scanner' section.",
    "Projekt '{name}' angelegt.": "Project '{name}' created.",
    "Gerät '{name}' ({host}) zu '{project}' hinzugefügt.": "Device '{name}' ({host}) added to '{project}'.",
    "Profil '{name}' gespeichert ({file}).": "Profile '{name}' saved ({file}).",
    "Neue Standard-Unit-ID {unit} bei {n} Gerät(en) übernommen.": "New default unit ID {unit} applied to {n} device(s).",
    "● MCP aktiv · Port {port}": "● MCP active · port {port}",
    "KI-Schnittstelle: {url}": "AI interface: {url}",
    "MCP-Schnittstelle beendet.": "MCP interface stopped.",
    "Schreiben gesperrt": "Writing locked",
    "Schreiben ist in den Einstellungen gesperrt.": "Writing is locked in the settings.",
    "Geschrieben: {desc}": "Written: {desc}",
    "Schreiben erfolgreich: {desc}": "Write successful: {desc}",
    "Schreiben fehlgeschlagen: {msg}": "Write failed: {msg}",
    "Schreiben fehlgeschlagen": "Write failed",
    "Mitgelieferte Profile können bearbeitet werden – dabei entsteht eine eigene Kopie.\nEigene Profile liegen in "
    "{path} (JSON-Dateien).":
        "Built-in profiles can be edited – this creates your own copy.\nCustom profiles are stored in {path} "
        "(JSON files).",
    "{name}   ({n} Werte, {kind})": "{name}   ({n} values, {kind})",
    "Mitgelieferte Profile können nicht gelöscht werden.": "Built-in profiles cannot be deleted.",
    "Profil löschen": "Delete profile",
    "Profil '{name}' löschen?": "Delete profile '{name}'?",
    "{host}:{port}, Unit-ID {unit}\nProfil: {profile}": "{host}:{port}, unit ID {unit}\nProfile: {profile}",
    "Bitte zuerst links ein Projekt auswählen (oder mit '+ Projekt' anlegen).":
        "Please select a project on the left first (or create one with '+').",
    "Gerät '{name}' aus dem Projekt entfernen?\n(Aufzeichnungen bleiben erhalten.)":
        "Remove device '{name}' from the project?\n(Recordings are kept.)",
    "{name} Profil": "{name} profile",
    "Projekt löschen": "Delete project",
    "Projekt '{name}' mit allen Geräten und Aufzeichnungen endgültig löschen?\n\nDas kann nicht rückgängig gemacht "
    "werden.":
        "Permanently delete project '{name}' with all devices and recordings?\n\nThis cannot be undone.",
    "MCP-Schnittstelle aktiv: {url}": "MCP interface active: {url}",
    "Der KI-Assistent (MCP) möchte in ein Gerät schreiben:": "The AI assistant (MCP) wants to write to a device:",
    "Es wird in ein Gerät geschrieben:": "About to write to a device:",
    "BESTÄTIGT": "CONFIRMED",
    "abgelehnt": "declined",
    "MCP-Schnittstelle konnte nicht starten: {err}": "MCP interface could not start: {err}",
    "mitgeliefert": "built-in",
    "eigenes": "custom",

    # --- Bereich Register ---
    "IP-Adresse": "IP address",
    "Unit-ID / Slave-ID. Meist 1, SMA 3.": "Unit ID / slave ID. Usually 1, SMA 3.",
    "So, wie die Adresse im Handbuch steht. Die App rechnet sie um.":
        "As the address is written in the manual. The app converts it.",
    "Anzahl Register ab der Startadresse (max. 120 pro Anfrage).":
        "Number of registers from the start address (max. 120 per request).",
    "Lesen": "Read",
    "automatisch alle": "automatically every",
    "Wie die Register gedeutet werden. Standard: alle gängigen Deutungen nebeneinander. Mit einem festen Datentyp "
    "wird so angezeigt, wie es auch ein Profil-Datenpunkt tun würde.":
        "How the registers are interpreted. Default: all common interpretations side by side. With a fixed data "
        "type, values are shown the way a profile data point would show them.",
    "Faktor wie im Profil: angezeigt wird Rohwert × Faktor.": "Factor as in the profile: shows raw value × factor.",
    "Textlänge in Registern (2 Zeichen pro Register).": "Text length in registers (2 characters per register).",
    "Tipp: Grün markierte Kommazahlen sehen plausibel aus. Klicke die Zelle mit dem sinnvollen Wert an (z.B. 230,1 "
    "bei einer Spannung) und übernimm sie ins Profil.":
        "Tip: decimal numbers marked green look plausible. Click the cell with the sensible value (e.g. 230.1 "
        "for a voltage) and add it to a profile.",
    "Ausgewählte Zelle ins Profil übernehmen …": "Add selected cell to profile …",
    "Wert (bei Coils: 1/0)": "Value (coils: 1/0)",
    "Faktor wie im Profil: geschrieben wird Wert ÷ Faktor.": "Factor as in the profile: writes value ÷ factor.",
    "Schreiben …": "Write …",
    "🔒 Schreiben ist gesperrt (Einstellungen → 'Schreiben erlauben').":
        "🔒 Writing is locked (Settings → 'Allow writing').",
    "Lesen fehlgeschlagen: {msg}": "Read failed: {msg}",
    "{n} Werte ab Adresse {addr} gelesen.": "{n} values read from address {addr}.",
    "{value} als {dtype}": "{value} as {dtype}",
    "IP:": "IP:",
    "Zählweise:": "Numbering:",
    "Anzahl:": "Count:",
    "an obige Adresse, Typ:": "to the address above, type:",
    "Wert:": "Value:",
    "Bitte eine IP-Adresse eingeben (oder links ein Gerät auswählen).":
        "Please enter an IP address (or select a device on the left).",
    "Ungültige Adresse.": "Invalid address.",
    "Lesen fehlgeschlagen": "Read failed",
    "Register (Hex)": "Register (hex)",
    "– (braucht {n} Register, nur {m} gelesen)": "– (needs {n} registers, only {m} read)",
    "Datenpunkt '{name}' (Adresse {addr}, {dtype}) im Profil '{profile}' gespeichert.":
        "Data point '{name}' (address {addr}, {dtype}) saved in profile '{profile}'.",
    "Schreiben geht nur in Holding-Register und Coils.": "Only holding registers and coils can be written.",
    "→ Protokoll-Adresse {addr}": "→ protocol address {addr}",
    "→ {addr} ungültig – passt die Tabelle zur Handbuch-Adresse?":
        "→ {addr} invalid – does the table match the manual address?",
    "Im Profil gibt es schon '{name}'.": "The profile already contains '{name}'.",
    "Text": "Text",

    # --- Bereich Aufzeichnungen ---
    "läuft …": "running …",
    "Aufzeichnung löschen": "Delete recording",
    "Links ein Projekt oder Gerät auswählen.": "Select a project or device on the left.",
    "Werte (anhaken zum Anzeigen)": "Values (tick to show)",
    "Projekt '{name}': {n} Aufzeichnung(en)": "Project '{name}': {n} recording(s)",
    "Aufzeichnung Nr. {id} endgültig löschen?": "Permanently delete recording no. {id}?",
    "Nr.": "No.",
    "Start": "Start",
    "Dauer": "Duration",
    "Werte": "Values",
    "Notiz": "Note",

    # --- Bereich Scanner ---
    "1. Geräte im Netzwerk suchen": "1. Find devices on the network",
    "Netzbereich, z.B. 192.168.178.0/24 (alle .1 bis .254) oder 192.168.1.10-60":
        "Network range, e.g. 192.168.178.0/24 (all .1 to .254) or 192.168.1.10-60",
    "Netz durchsuchen": "Scan network",
    "2. Gerät untersuchen": "2. Examine device",
    "IP (oben auswählen oder eintippen)": "IP (select above or type in)",
    "Unit-IDs suchen": "Search unit IDs",
    "Fragt jede Unit-ID kurz an. Dauert bei 247 IDs ca. 1–3 Minuten, wenn das Gerät nicht antwortet. Tipp: erst "
    "1–10 probieren.":
        "Briefly queries every unit ID. Takes about 1–3 minutes for 247 IDs if the device does not respond. "
        "Tip: try 1–10 first.",
    "SunSpec erkennen": "Detect SunSpec",
    "Prüft, ob das Gerät den SunSpec-Standard spricht (viele Wechselrichter) und liest Hersteller, Modell, "
    "Seriennummer.":
        "Checks whether the device speaks the SunSpec standard (many inverters) and reads manufacturer, model "
        "and serial number.",
    "Als Gerät ins Projekt übernehmen …": "Add as device to project …",
    "3. Register-Bereich abtasten (welche Adressen gibt es?)": "3. Probe a register range (which addresses exist?)",
    "Bereich abtasten": "Probe range",
    "Auswahl im Bereich 'Register' öffnen": "Open selection in 'Register'",
    "Netz-Suche in {net}, Port {port} …": "Network scan in {net}, port {port} …",
    "Unit-ID-Suche {host}:{port} IDs {a}–{b} …": "Unit ID search {host}:{port} IDs {a}–{b} …",
    "SunSpec-Erkennung …": "SunSpec detection …",
    "Bereich:": "Range:",
    "Gefunden (Port offen):": "Found (port open):",
    "Unit-IDs von": "Unit IDs from",
    "bis": "to",
    "von": "from",
    "Nutzt IP, Port und Unit-ID aus Abschnitt 2. Nur Adressen mit Antwort werden gelistet.":
        "Uses IP, port and unit ID from section 2. Only addresses that respond are listed.",
    "wird abgebrochen …": "cancelling …",
    "{n} Gerät(e) gefunden": "{n} device(s) found",
    "Netz-Suche fertig: {result}": "Network scan finished: {result}",
    "{n} Unit-ID(s) antworten": "{n} unit ID(s) respond",
    "Unit-ID-Suche fertig: {ids}": "Unit ID search finished: {ids}",
    "SunSpec gefunden ab Adresse {addr}": "SunSpec found at address {addr}",
    "Hersteller: {v}": "Manufacturer: {v}",
    "Modell: {v}": "Model: {v}",
    "Firmware: {v}": "Firmware: {v}",
    "Seriennummer: {v}": "Serial number: {v}",
    "Enthaltene Modelle (Datenblöcke):": "Included models (data blocks):",
    "SunSpec erkannt: {v}": "SunSpec detected: {v}",
    "Register-Scan": "Register scan",
    "Bitte in Abschnitt 2 eine IP eingeben.": "Please enter an IP in section 2.",
    "Bitte höchstens 5000 Adressen auf einmal.": "Please use at most 5000 addresses at once.",
    "{n} Adressen antworten": "{n} addresses respond",
    "Register-Scan {table} {a}–{b}: {n} Adressen antworten": "Register scan {table} {a}–{b}: {n} addresses respond",
    "Netz-Suche": "Network scan",
    "Kein Gerät mit offenem Port gefunden.\n\n• Ist Modbus TCP im Gerät aktiviert?\n• Ist der PC im selben Netz "
    "(gleicher Adressbereich)?\n• Nutzt das Gerät einen anderen Port als 502?":
        "No device with an open port found.\n\n• Is Modbus TCP enabled on the device?\n• Is the PC on the same "
        "network (same address range)?\n• Does the device use a port other than 502?",
    "Sehr viele IDs antworten – das Gerät/Gateway antwortet vermutlich auf jede ID. Dann die Unit-ID aus dem "
    "Handbuch verwenden.":
        "Very many IDs respond – the device/gateway probably answers on every ID. Use the unit ID from the "
        "manual instead.",
    "Kein SunSpec gefunden (bei Adresse 40000, 0 und 50000).\nEntweder spricht das Gerät kein SunSpec, es ist im "
    "Gerät nicht aktiviert, oder die Unit-ID stimmt nicht.":
        "No SunSpec found (at address 40000, 0 and 50000).\nEither the device does not speak SunSpec, it is not "
        "enabled on the device, or the unit ID is wrong.",
    "  Modell {id} – {name}  (ab Adresse {addr}, Länge {len})": "  Model {id} – {name}  (from address {addr}, length {len})",
    "nichts gefunden": "nothing found",
}
