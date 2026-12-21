# TUROX – aktueller lokaler Entwicklungsstand

[Zurück zur Übersicht](../README.md) · [Änderungsprotokoll](../CHANGELOG.md)

Die lokale TUROX-Installation ist die Weiterentwicklung des öffentlich versionierten Jarvis-Referenzprojekts. Diese Seite beschreibt den Stand vom 21. Dezember 2026. Persönliche Inhalte und maschinenspezifische Installationsdetails werden nicht veröffentlicht.

## Ablauf der Startsequenz

1. Desktop-Launcher öffnet die lokale Anwendung und startet erforderliche eigene Dienste.
2. Ein kurzer elektronischer Startsound und eine Begrüßung passend zur Uhrzeit werden wiedergegeben.
3. Nach „TUROX ist erwacht“ beziehungsweise „TUROX uyandı“ enthält die Audiodatei 1,5 Sekunden Stille.
4. TUROX meldet CPU-/RAM- und verfügbare GPU-Auslastung sowie die qualitative Bewertung der Temperaturen.
5. „Ich erwarte deine Befehle.“ / „Emirlerinizi bekliyorum.“

### Beispiel (simulierte Daten)

> Guten Tag. TUROX ist erwacht.  
> [1,5 Sekunden Pause]  
> Systemstatus. Prozessorauslastung 24 Prozent. Arbeitsspeicher 52 Prozent. Prozessor und Grafikkarte sind thermisch im grünen Bereich. Ich erwarte deine Befehle.

| Messwert | Gesprochene Bewertung |
| --- | --- |
| Unter 75 °C | Im grünen Bereich |
| 75 bis unter 85 °C | Erhöht |
| Ab 85 °C | Kritisch erhöht |
| Sensor fehlt oder Wert ungültig | Nicht messbar |

Die Schwellen sind generische Warnwerte des Projekts, keine verbindlichen hardwareabhängigen Betriebsgrenzen. Die exakten Messwerte bleiben sichtbar. Die Startansage ersetzt keine laufende Überwachung oder technische Diagnose.

## Datenfluss

```mermaid
flowchart TD
    U[Mikrofon oder Tastatur] --> W[Lokale Weboberfläche]
    W --> H[Python HTTP-Schnittstelle]
    H --> S[Whisper DE/TR]
    S --> R[Router]
    H --> R
    R --> A[Windows-Aktionen und psutil]
    R --> B[Ollama: Dialog und Zusammenfassung]
    R --> Q[Webrecherche und Wetter]
    R <--> M[(SQLite: Fakten und Korrekturen)]
    L[LibreHardwareMonitor: lokale Sensoren] --> A
    R --> O[Textantwort]
    A --> O
    B --> O
    Q --> O
    O --> P[Piper offline / Neural online]
    P --> V[Sprachausgabe mit Stopp-Funktion]
```

## Komponenten im lokalen Projekt

| Komponente | Zuständigkeit |
| --- | --- |
| Desktop-Launcher | Fensterlebenszyklus, Dienststart, Logdatei und lokale Serveradresse |
| Python-Backend | HTTP-Endpunkte, Whisper, Stimmen, Sensorabfragen, SQLite |
| Router und Recherche | Einordnung von Fragen, Kontext, Webquellen |
| Personen- und Familienlogik | Kontextbezogene persönliche Fragen und Vergleiche |
| Weboberfläche | Dashboard, animierter Kern, Sprachsteuerung und Einstellungen |
| Datenordner | Eigene virtuelle Umgebung, Gedächtnis, Einstellungen und Klangmuster |
| Modellordner | Lokal bezogene Whisper- und Piper-Modelle |
| Mobile Weboberfläche | Experimenteller Zugriff über iPhone bei laufendem PC |

## Stimmen und Antwortzeit

Piper ist lokal nutzbar, klingt aber je nach Sprecher künstlicher. Neural verwendet eine externe Text-zu-Sprache-Verbindung; der Anfang verzögert sich daher unter Umständen trotz fertiger Textantwort. Bei längeren Antworten kann TUROX einzelne Passagen vorbereiten und die erste früher abspielen. Die folgenden Passagen werden vorab angefordert. Kurze Antworten können weiterhin auf den Online-Dienst warten, und an Übergängen sind kurze Lücken möglich.

„TUROX, stopp“ / „TUROX, dur“ unterbricht normale Sprache bei aktivierter Stopp-Erkennung. Taste und Esc bleiben alternative Wege. Die Startbegrüßung ist ein separater Ablauf.

## Windows-Dienste

Ollama und LibreHardwareMonitor sollen nur bei Bedarf durch TUROX gestartet werden. Ein bereits extern laufender Dienst wird nicht automatisch beendet. LibreHardwareMonitor kann wegen administrativer Anforderungen eine Windows-UAC-Abfrage auslösen. Wird sie abgelehnt, kann TUROX weiterarbeiten, aber zusätzliche Sensordaten fehlen möglicherweise. Der Start/Stop aller Dienste muss noch unter unterschiedlichen Windows-Konfigurationen endgültig getestet werden.

## Datenschutz und Veröffentlichung

Die neuen Screenshots wurden aus der aktuellen Oberfläche mit Mock-Daten gerendert. Keine persönlichen Erinnerungen, echten Prozessdaten, Netzwerkinformationen, Sprachmuster oder Zugangsdaten werden veröffentlicht. Die früheren Quell-Dateien des Repositories sind weiterhin als reproduzierbarer Referenzstand gekennzeichnet.


## Lokaler Stimmcache und XTTS-Experiment

Die Begrüßung sowie eine kleine Liste fest definierter Bestätigungen werden nach erfolgreicher Neural-Synthese als WAV-Datei lokal abgelegt. Cache-Schlüssel enthalten Sprache, Klangmodus, Text und eine Versionskennung. Bei einem Treffer entfällt die Online-Erzeugung dieses Clips. Dynamische Antworten und Live-Statusdaten werden nicht persistent gespeichert. Beim Start laufen Begrüßung und Status-Synthese parallel; die festgelegte Pause von 1,5 Sekunden bleibt im zusammengesetzten Audio erhalten.

Der separate XTTS-v2-CPU-Test ergab 35,00 s für 15,11 s deutsches Audio und 22,75 s für 10,42 s türkisches Audio. Initiales Modellladen dauerte 91,25 s. Deshalb bleibt Neural die bevorzugte Stimme. Siehe [Testbericht mit Fehlerbehebung](XTTS-Test.md). Die tatsächliche Neural-Beschleunigung ist noch nicht durch eine Ende-zu-Ende-Messreihe belegt.
