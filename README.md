# Jarvis Desktop

**Ein lokaler Sprachassistent für Windows, der Deutsch und Türkisch versteht.** Jarvis kann über ein Mikrofon oder per Tastatur bedient werden. Systemabfragen laufen direkt auf dem Rechner. Für Gespräche nutzt die Anwendung ein lokales Sprachmodell über Ollama.

[Installation](#installation) · [Architektur](docs/Architektur.md) · [Fehlerbehebung](docs/Fehlerbehebung.md) · [Kurzvideo herunterladen (MP4, 12 s)](docs/Demo.mp4?raw=true)

![Jarvis zeigt CPU, Arbeitsspeicher und Temperaturen im orangefarbenen Dashboard. Die Werte sind simuliert.](docs/Systemstatus.jpg)

*Die Screenshots und das stumme Kurzvideo zeigen die Oberfläche mit Beispieldaten. Das Video ist eine Abfolge von Bildschirmaufnahmen. Es zeigt keine gemessenen Antwortzeiten.*

## Projektidee

Wie lässt sich ein Windows-Rechner per Sprache überwachen, ohne jede Frage an einen externen KI-Dienst zu senden? Dieses Lernprojekt verbindet Prozessüberwachung, eine lokale HTTP-Schnittstelle, Spracherkennung und eine SQLite-Datenbank. Die wichtigste Entscheidung trifft der Router vor jeder Antwort. Er ordnet die Eingabe einem Systembefehl, einer Recherche oder einem Gespräch zu.

| Eingabe | Verarbeitung |
| --- | --- |
| „Wie ist mein PC-Status?“ | Systemdaten über psutil und Windows auslesen |
| „Öffne den Rechner“ | Ein bekanntes Windows-Programm starten |
| „Samsun'da hava nasıl?“ | Wetter für den genannten Ort bei Open-Meteo abfragen |
| „Recherchiere die Unterschiede zwischen DDR4 und DDR5“ | Suchergebnisse abrufen und mit Quellen zusammenfassen |
| „Erklär mir das einfacher“ | Die vorherige Antwort als Gesprächskontext verwenden |
| „Neues Gespräch“ | Den aktuellen Dialogkontext zurücksetzen |

<details>
<summary>Türkische Antwort im Dashboard ansehen</summary>

![Beispiel für eine türkische Antwort zum PC-Status](docs/Tuerkisch.jpg)

</details>

## Installation

Vorgesehen für Windows 10 oder 11 mit [Python 3.12](https://www.python.org/downloads/windows/), Python-Launcher `py`, [Ollama](https://ollama.com/download/windows) und einem aktuellen Browser wie Edge. Für die Ersteinrichtung werden eine Internetverbindung und mehrere GB freier Speicher benötigt.

1. Über **Code → Download ZIP** herunterladen und vollständig entpacken. Alternativ mit Git klonen.
2. Ollama starten. In PowerShell ein lokales Chatmodell laden. Das Beispiel nutzt Qwen 2.5. Wer schon ein geeignetes Modell hat, kann es in der Konfiguration auswählen.
3. Im Projektordner `Start.cmd` doppelt anklicken. Das Skript richtet eine eigene Python-Umgebung ein. Beim ersten Start lädt Jarvis Whisper Small und die Piper-Stimmen herunter.
4. Das Terminal offen lassen. Im Browser zunächst **PC-Status** testen. Für Spracheingabe **Mikrofon** drücken und die Berechtigung erteilen. Mit **Strg+C** im Terminal endet der Server.

```powershell
git clone https://github.com/Caner5545/jarvis-desktop.git
cd jarvis-desktop
ollama pull qwen2.5:7b
.\Start.cmd
```

### Einstellungen

Bei Bedarf `config.example.cmd` nach `config.cmd` kopieren und dort die Werte ändern. Die Datei enthält ausführbare Windows-Befehle. Die persönlichen Einstellungen bleiben außerhalb der Versionsverwaltung.

| Variable | Vorgabe | Bedeutung |
| --- | --- | --- |
| `JARVIS_MODEL` | leer | Automatische Modellwahl oder ein exakter Name aus `ollama list` |
| `JARVIS_CITY` | Berlin | Beispielort für Wetterfragen ohne Ortsangabe |
| `JARVIS_HOME` | `%LOCALAPPDATA%\JarvisDesktop` | Sprachmodelle, Einstellungen, Notizen und Datenbank |

Für zusätzliche Temperatur- und Lüfterdaten kann [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) lokal unter `http://127.0.0.1:8085/data.json` bereitgestellt werden. Ohne diese Datenquelle bleiben einzelne Anzeigen leer.

## Sprache und Datenschutz

- Whisper verarbeitet die Stimme lokal. Piper übernimmt die lokale Sprachausgabe. Für diesen Betrieb ist kein OpenAI-Schlüssel nötig.
- Die optionale Stimme **Neural** übermittelt den vorzulesenden Text an Microsoft. Webrecherche, Wetter, Google, YouTube und der optionale Speedtest nutzen externe Dienste. Auch automatisch als Sachfrage erkannte Eingaben können an Suchdienste gehen. Keine vertraulichen Angaben eingeben.
- Aktivierungswort, Sprach-Stopp und Gesprächsmodus können das Mikrofon länger öffnen. Auch andere Personen im Raum können dann Befehle auslösen. **Nur testen** zeigt die Spracherkennung ohne Befehlsausführung.
- Notizen, Korrekturen und gespeicherte Fakten liegen lokal unverschlüsselt vor. „Neues Gespräch“ entfernt keine dauerhaft gespeicherten Fakten. Der Dialogkontext umfasst bis zu sechs kurze Gesprächsrunden.
- Jarvis ist für einen einzelnen Benutzer auf dem eigenen PC gedacht. Den lokalen Server nicht freigeben. Vor dem Schließen von Programmen offene Arbeit speichern.

### Automatische Spracherkennung

Beim ersten Start nach diesem Update stehen Sprache und Modell auf **Automatisch**. Deutsch und Türkisch werden pro Aufnahme unterschieden. Beide Einstellungen lassen sich einzeln festlegen.

- Unter sechs Sekunden startet Jarvis mit Whisper Small. Bei längeren Aufnahmen nutzt er bevorzugt ein bereits installiertes Large v3 Turbo, danach Medium oder Small.
- Bei unsicherer Erkennung versucht Jarvis im Automatikmodus höchstens ein weiteres installiertes Modell. Bleibt die Erkennung unsicher, führt er den Befehl nicht aus. Ein Modellwechsel kann die Antwort verzögern.
- Medium und Large v3 Turbo sind optionale Downloads über die Modellauswahl. Der frühere Modus „Turbo“ nutzte Small mit einem kürzeren Zeitfenster. Large v3 Turbo verwendet eigene Modellgewichte.
- Zum Testen **Nur testen** aktivieren und zum Beispiel „Wie spät ist es?“ und „Saat kaç?“ sagen. Die Anzeige nennt Modell, Sprache und Laufzeit pro Versuch.

### Vorlesen unterbrechen

**Sprach-Stopp bei Wiedergabe** einschalten und „Jarvis, stopp“ oder „Jarvis, dur“ sagen. Während der Prüfung läuft die Ausgabe weiter. Lautstärke allein und einzelne Stoppwörter reichen nicht aus. Bei Hörproben oder Antworten mit den Wörtern „Stop“, „Stopp“ oder „Dur“ ist der Sprach-Stopp zum Schutz vor Rückkopplung gesperrt. **Esc** und die **Stopp**-Taste bleiben verfügbar. Nach der Wiedergabe ignoriert Jarvis 650 Millisekunden Nachhall. Das Verfahren erkennt keine Sprecheridentität.

## Tests

Die ersten beiden Prüfungen brauchen keine Modelle. Für die Audiotests ist Node.js ab Version 18 erforderlich. Der Windows-Integrationstest verwendet die eingerichtete Python-Umgebung und einen temporären Datenordner.

```powershell
py -3.12 -m unittest -v test_modules
node test_ui.js
.\.venv\Scripts\python.exe -m unittest -v pruefe_desktop test_speech
```

## Stand und nächste Schritte

Der Prototyp wurde mit KI-Unterstützung bei Programmierung, Tests und Dokumentation entwickelt. Die automatische Sprachwahl, das Aktivierungswort und die Abgrenzung von Gespräch und Recherche können Fehler machen. Die Antwortzeit hängt von Hardware, Modell und Suchdienst ab. Quellen sollten vor der Übernahme technischer Daten geprüft werden.

- [ ] Erkennungsqualität mit einem festgelegten deutschen und türkischen Testsatz messen
- [ ] Suchdauer, Modellladezeit und Ausgabezeit im Dashboard getrennt anzeigen
- [ ] Windows-Befehle, Sprachausgabe und Hardwareüberwachung in eigene Module auslagern
- [ ] Optionalen Modus ohne externe Datenabfragen ergänzen

Die Sprachmodelle, Stimmen und Programme von Drittanbietern werden separat bezogen. Für sie gelten die Bedingungen der jeweiligen Anbieter.
