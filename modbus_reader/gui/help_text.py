"""Hilfetext "Modbus-Grundlagen" auf Deutsch und Englisch."""
from ..i18n import language

HELP_HTML = """
<h2>Modbus in 5 Minuten</h2>

<h3>1. Was ist Modbus TCP?</h3>
<p>Ein einfaches Protokoll, mit dem man Messwerte und Einstellungen aus Geräten liest
(Wechselrichter, Speicher, Zähler, Wärmepumpen, Wallboxen …). Die App fragt, das Gerät antwortet.
Bei Modbus TCP läuft das über das Netzwerk, fast immer über <b>Port 502</b>.</p>

<h3>2. Was brauche ich zum Verbinden?</h3>
<ul>
<li><b>IP-Adresse</b> des Geräts (oder des Gateways, an dem RS485-Geräte hängen)</li>
<li><b>Port</b>: fast immer 502</li>
<li><b>Unit-ID</b> (auch Slave-ID / Geräteadresse): meist 1. SMA nutzt 3, manche 126 oder 247.
Unbekannt? → Reiter <i>Scanner</i> → <i>Unit-IDs suchen</i>.</li>
</ul>
<p>⚠ Bei vielen Geräten muss Modbus TCP erst im Menü / Webportal <b>aktiviert</b> werden.</p>

<h3>3. Die vier Tabellen</h3>
<table border="1" cellpadding="4" cellspacing="0">
<tr><th>Tabelle</th><th>Inhalt</th><th>Handbuch-Schreibweise</th></tr>
<tr><td>Holding-Register</td><td>16-Bit-Werte, lesen <i>und</i> schreiben</td><td>4xxxx, z.B. 40001</td></tr>
<tr><td>Input-Register</td><td>16-Bit-Werte, nur lesen (Messwerte)</td><td>3xxxx, z.B. 30001</td></tr>
<tr><td>Coils</td><td>Ein/Aus-Bits, lesen und schreiben</td><td>0xxxx</td></tr>
<tr><td>Discrete Inputs</td><td>Ein/Aus-Bits, nur lesen</td><td>1xxxx</td></tr>
</table>
<p>Welche Tabelle ein Wert hat, steht in der Registerliste des Herstellers.
Fehlercode <i>„Unzulässige Funktion“</i> heißt oft: falsche Tabelle.</p>

<h3>4. Die Adress-Falle (häufigster Fehler!)</h3>
<p>Im Protokoll beginnt die Zählung bei <b>0</b>. Viele Handbücher zählen ab <b>1</b> oder
schreiben die Tabelle davor:</p>
<ul>
<li>Handbuch „40001“ → Protokoll-Adresse <b>0</b> (Holding)</li>
<li>Handbuch „30775“ → Protokoll-Adresse <b>774</b> (Input) – oder 30775, je nach Hersteller!</li>
</ul>
<p>Sieht ein Wert unsinnig aus, probiere die Adresse <b>±1</b>. Im Reiter <i>Register lesen</i>
kannst du die Handbuch-Zählung einstellen; in Profilen gibt es dafür den <i>Adress-Offset</i>.</p>

<h3>5. Datentypen &amp; Wortfolge</h3>
<p>Ein Register hat 16 Bit (0…65535). Größere Werte belegen mehrere Register:</p>
<ul>
<li><b>uint16 / int16</b>: 1 Register (int = mit Vorzeichen, für negative Werte)</li>
<li><b>uint32 / int32 / float32</b>: 2 Register</li>
<li><b>string</b>: Text, 2 Zeichen pro Register</li>
</ul>
<p>Bei 2-Register-Werten ist die Reihenfolge nicht einheitlich: <b>ABCD</b> (High-Wort zuerst,
Standard) oder <b>CDAB</b> (getauscht). Im Reiter <i>Register lesen</i> siehst du jeden Wert in allen
Varianten – die Variante, die eine sinnvolle Zahl ergibt (z.B. 230,4 V), ist die richtige.</p>

<h3>6. Faktoren (Skalierung)</h3>
<p>Oft wird statt 230,4 V der Wert <b>2304</b> übertragen, mit dem Hinweis „Faktor 0,1“ oder
„Einheit 0,1 V“. Im Profil trägst du dann Faktor <b>0.1</b> ein.
SunSpec-Geräte nutzen eigene Faktor-Register (<i>SF</i>): Wert × 10^SF.</p>

<h3>7. Typische Werte für „nicht vorhanden“</h3>
<p>0xFFFF (65535), 0x8000 (−32768), 0xFFFFFFFF oder NaN bedeuten meist:
„dieser Wert wird nicht unterstützt“. Die App markiert solche Werte mit „n/v“.</p>

<h3>8. Vorgehen bei einem neuen Gerät</h3>
<ol>
<li>Modbus TCP am Gerät aktivieren, IP-Adresse notieren</li>
<li><i>Scanner</i>: Netz durchsuchen → Gerät finden → Unit-IDs suchen</li>
<li>SunSpec-Erkennung probieren (Wechselrichter)</li>
<li>Registerliste des Herstellers besorgen → Profil anlegen</li>
<li>Im Reiter <i>Register lesen</i> einzelne Adressen prüfen und per „Ins Profil übernehmen“ speichern</li>
<li><i>Live-Werte</i>: Profil abfragen, bei Bedarf aufzeichnen</li>
</ol>
"""

HELP_HTML_EN = """
<h2>Modbus in 5 minutes</h2>

<h3>1. What is Modbus TCP?</h3>
<p>A simple protocol for reading measurements and settings from devices
(inverters, batteries, meters, heat pumps, wallboxes …). The app asks, the device answers.
Modbus TCP runs over the network, almost always on <b>port 502</b>.</p>

<h3>2. What do I need to connect?</h3>
<ul>
<li>The <b>IP address</b> of the device (or of the gateway that RS485 devices are connected to)</li>
<li><b>Port</b>: almost always 502</li>
<li><b>Unit ID</b> (also slave ID / device address): usually 1. SMA uses 3, some use 126 or 247.
Unknown? → <i>Scanner</i> → <i>Search unit IDs</i>.</li>
</ul>
<p>⚠ On many devices Modbus TCP must first be <b>enabled</b> in the menu / web portal.</p>

<h3>3. The four tables</h3>
<table border="1" cellpadding="4" cellspacing="0">
<tr><th>Table</th><th>Content</th><th>Manual notation</th></tr>
<tr><td>Holding registers</td><td>16-bit values, read <i>and</i> write</td><td>4xxxx, e.g. 40001</td></tr>
<tr><td>Input registers</td><td>16-bit values, read only (measurements)</td><td>3xxxx, e.g. 30001</td></tr>
<tr><td>Coils</td><td>On/off bits, read and write</td><td>0xxxx</td></tr>
<tr><td>Discrete inputs</td><td>On/off bits, read only</td><td>1xxxx</td></tr>
</table>
<p>Which table a value lives in is stated in the manufacturer's register list.
The error <i>"Illegal function"</i> often means: wrong table.</p>

<h3>4. The address trap (most common mistake!)</h3>
<p>The protocol counts from <b>0</b>. Many manuals count from <b>1</b> or
put the table number in front:</p>
<ul>
<li>Manual "40001" → protocol address <b>0</b> (holding)</li>
<li>Manual "30775" → protocol address <b>774</b> (input) – or 30775, depending on the manufacturer!</li>
</ul>
<p>If a value looks wrong, try the address <b>±1</b>. In the <i>Register</i> section you can
set the manual's numbering; profiles have an <i>address offset</i> for this.</p>

<h3>5. Data types &amp; word order</h3>
<p>A register holds 16 bits (0…65535). Larger values span several registers:</p>
<ul>
<li><b>uint16 / int16</b>: 1 register (int = signed, for negative values)</li>
<li><b>uint32 / int32 / float32</b>: 2 registers</li>
<li><b>string</b>: text, 2 characters per register</li>
</ul>
<p>For 2-register values the order is not standardised: <b>ABCD</b> (high word first,
standard) or <b>CDAB</b> (swapped). The <i>Register</i> section shows every value in all
variants – the one that gives a sensible number (e.g. 230.4 V) is the right one.</p>

<h3>6. Scale factors</h3>
<p>Often the value <b>2304</b> is sent instead of 230.4 V, with the note "factor 0.1" or
"unit 0.1 V". In the profile you then enter factor <b>0.1</b>.
SunSpec devices use their own scale factor registers (<i>SF</i>): value × 10^SF.</p>

<h3>7. Typical "not available" values</h3>
<p>0xFFFF (65535), 0x8000 (−32768), 0xFFFFFFFF or NaN usually mean
"this value is not supported". The app marks such values with "n/a".</p>

<h3>8. Steps for a new device</h3>
<ol>
<li>Enable Modbus TCP on the device, note the IP address</li>
<li><i>Scanner</i>: search the network → find the device → search unit IDs</li>
<li>Try SunSpec detection (inverters)</li>
<li>Get the manufacturer's register list → create a profile</li>
<li>In the <i>Register</i> section check single addresses and save them via "Add to profile"</li>
<li><i>Live</i>: poll the profile, record if needed</li>
</ol>
"""


def help_html() -> str:
    return HELP_HTML_EN if language() == "en" else HELP_HTML
