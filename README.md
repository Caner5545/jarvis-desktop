# TUROX Desktop

**Ein zweisprachiger persönlicher Sprachassistent für Windows – Deutsch und Türkisch.**

TUROX ist der neue Name des bisher als *Jarvis Desktop* entwickelten Lernprojekts. Der Assistent kombiniert lokale KI, Spracherkennung, PC-Telemetrie, Webrecherche und ein dauerhaftes Gedächtnis. Die orange-schwarze Oberfläche ist eigenständig gestaltet.

[Aktueller Entwicklungsstand](docs/TUROX.md) · [Änderungsprotokoll](CHANGELOG.md) · [XTTS-Stimmtest](docs/XTTS-Test.md) · [Architektur](docs/Architektur.md) · [Fehlerbehebung](docs/Fehlerbehebung.md)

![TUROX-Dashboard mit Systemauslastung, Temperaturbewertung und Sprachsteuerung](docs/Systemstatus.jpg)

*Screenshot der aktuellen lokalen TUROX-Oberfläche mit simulierten System- und Gesprächsdaten. Die Abbildung misst keine Antwortzeit.*

## Funktionen

| Bereich | Aktueller lokaler Entwicklungsstand |
| --- | --- |
| Sprache | Deutsch und Türkisch, automatische Sprach- und Whisper-Modellauswahl |
| Aktivierung | „TUROX“ oder Mikrofon/Tastatur; optional lokal trainiertes Klangmuster |
| Stimme | Piper offline; Neural mit futuristischem Effekt, lokalem Cache für feste Ansagen und vorbereiteten Textpassagen |
| Startsequenz | Tageszeitabhängige Begrüßung, Startsound, 1,5 Sekunden Pause und Systemstatus |
| Systemtelemetrie | CPU/RAM/GPU-Auslastung, Temperaturen, Lüfter, Netzwerk und Prozesse, soweit verfügbar |
| Gedächtnis | Lokale SQLite-Datenbank für Fakten und Korrekturen, Personenbezug und Rückfragen |
| Recherche | Websuche, Quellenangaben und Wetter über externe Dienste |
| PC-Steuerung | Bekannte Programme, Notizen und Timer; Bestätigung für ausgewählte Aktionen |
| Windows-Integration | Eigene Desktop-Verknüpfung; bedarfsweiser Start und Stopp eigener Ollama- und Hardwaremonitor-Prozesse |
| Mobile | Experimentelle iPhone-Web-App; benötigt den laufenden PC, keine native iOS-App |

<details>
<summary>Türkische Antwort und Systemdaten</summary>

![TUROX mit türkischer Beispielantwort und deutscher Bedienoberfläche](docs/Tuerkisch.jpg)

</details>

<details>
<summary>Startansage und Stimmenauswahl</summary>

![TUROX-Startsequenz mit Neural-Stimme und gewählter Begrüßung](docs/Startansage.jpg)

</details>

## Beispielbefehle

- „TUROX, wie ist mein PC-Status?“
- „Öffne den Rechner.“
- „Samsun'da hava nasıl?“
- „Recherchiere den Unterschied zwischen DDR4 und DDR5.“
- „Merke dir, dass mein Lieblingsessen Pizza ist.“
- „Erklär mir das einfacher.“
- „TUROX, stopp.“ / „TUROX, dur.“

## Testergebnis: lokale KI-Stimme

XTTS v2 erzeugte beide Testsprachen lokal, brauchte auf dem Test-PC aber rund das 2,2-Fache der Audiodauer. Hinzu kamen rund 91 Sekunden Modellladezeit. Daher bleibt Neural die bevorzugte Stimme. [Messwerte und Fehlerbehebung](docs/XTTS-Test.md).

## Repository und Installation

**Wichtig:** Das öffentlich versionierte Quellprojekt entspricht dem früheren Jarvis-Referenzstand mit automatischer Spracherkennung. Diese Dokumentation beschreibt zusätzlich die weiterentwickelte lokale TUROX-Installation. Die personalisierte Desktop-Version wird nicht unverändert veröffentlicht, da sie private Einstellungen und Inhalte enthält. Der Repository-Name bleibt vorerst bestehen, damit vorhandene Links funktionieren.

Für die öffentlich verfügbare Referenzversion unter Windows 10/11 werden Python 3.12, Ollama und ein aktueller Browser benötigt. Die erste Einrichtung lädt Modelle und Stimmen herunter und braucht mehrere GB Speicherplatz.

1. Repository über **Code → Download ZIP** herunterladen und vollständig entpacken oder klonen.
2. Ollama starten und ein passendes Chatmodell laden.
3. Im Projektordner **Start.cmd** ausführen. Die virtuelle Python-Umgebung wird eingerichtet.
4. Im Browser zunächst „PC-Status“ per Texteingabe testen. Das Terminal offen lassen; Strg+C beendet es.

```powershell
git clone https://github.com/Caner5545/jarvis-desktop.git
cd jarvis-desktop
ollama pull qwen2.5:7b
.\Start.cmd
```

Das Modell ist nur ein Beispiel; auf einem Rechner mit wenig RAM empfiehlt sich ein kleineres installiertes Modell. Einstellungen für den Referenzstand können über `config.example.cmd` vorgenommen werden. Die TUROX-Desktop-Installation wird separat weiterentwickelt.

## Datenschutz und Grenzen

- Whisper, Piper, Ollama und SQLite können lokal arbeiten; hierfür ist kein OpenAI-API-Schlüssel nötig.
- Die optionale Neural-Stimme übermittelt vorzulesenden Text an Microsoft. Webrecherche und Wetter nutzen externe Dienste. Keine vertraulichen Daten an diese Funktionen senden.
- Das Aktivierungswort und der Sprach-Stopp benötigen ein Mikrofon. Erkennungsfehler und Rückkopplungen sind möglich; die Stopp-Taste und Esc bleiben verfügbar.
- Gespeicherte Fakten liegen lokal und unverschlüsselt vor. Persönliche Gedächtnisdaten, Sprachprofile, Modellgewichte und Zugangsdaten gehören nicht ins Repository.
- Internetrecherche und KI-Antworten können unvollständig oder fehlerhaft sein. Quellen unabhängig prüfen.
- Der Assistent ist ein Lernprojekt, keine garantierte Sicherheits- oder Hardwareüberwachung.

## Tests und Entwicklung

Die Referenzversion enthält Modul- und UI-Tests. Für Integrationstests werden die Python-Umgebung und ggf. installierte Modelle benötigt.

```powershell
py -3.12 -m unittest -v test_modules
node test_ui.js
```

TUROX wurde mit KI-Unterstützung entwickelt. Die jüngsten lokalen Änderungen an Pause, Temperaturklassifikation, Sprachaufteilung und Syntax wurden separat getestet; eine vollständige End-to-End-Abnahme aller Windows-Dienst- und Audioabläufe ist noch offen.

Weitere Ziele: bessere Spracherkennung, kürzere Antwortzeiten, allgemein konfigurierbare Nutzerprofile, reproduzierbare Installation des neueren Desktop-Standes und weitere automatisierte Tests.

Das [ältere Kurzvideo](docs/Demo.mp4?raw=true) dokumentiert den historischen Jarvis-Stand. Die Sprachmodelle und Programme von Drittanbietern werden separat bezogen; ihre jeweiligen Lizenzbedingungen gelten.
