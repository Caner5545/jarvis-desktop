# Fehlerbehebung unter Windows

> Diese Anleitung beschreibt den öffentlich versionierten Jarvis-Referenzstand. Für die neuere lokale TUROX-Version siehe [aktueller Entwicklungsstand](TUROX.md) und [Änderungsprotokoll](../CHANGELOG.md).

[Zurück zur Projektübersicht](../README.md)

Die folgenden Befehle sind für PowerShell im entpackten Projektordner gedacht. Das offene Terminal von `Start.cmd` zeigt Fehlermeldungen an. Vor dem Teilen eines Protokolls persönliche Inhalte entfernen.

## Oberfläche öffnet sich nicht

```powershell
py -3.12 --version
ollama list
.\Start.cmd
```

Fehlt der Python-Launcher, Python 3.12 einschließlich Launcher installieren. Ist Ollama nicht erreichbar, die Ollama-Anwendung starten. Nach dem Modell-Download zeigt das Terminal eine Adresse mit `127.0.0.1` und einem Port an. Diese Adresse lässt sich auch direkt im Browser öffnen.

## Websuche meldet fehlendes Modul

Im Prototyp war `ddgs` in der Python-Umgebung des Startskripts nicht verfügbar. Eine Installation in einem anderen Python-Interpreter hilft in diesem Fall nicht. Die Projektumgebung lässt sich gezielt prüfen und reparieren.

```powershell
.\.venv\Scripts\python.exe -m pip show ddgs
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Bleibt die Ergebnisliste leer, können externe Suchdienste vorübergehend nicht erreichbar sein oder Anfragen begrenzen. Eine konkrete Suchphrase und die sichtbaren Originalauszüge helfen bei der Prüfung.

## Unpassende Antworten auf Rückfragen

Früher genügte ein Fragezeichen, um die Websuche auszulösen. Der Test `test_chat` prüft jetzt unter anderem „Woher weißt du das?“ ohne Internetzugriff. Für eine neue Recherche ausdrücklich „Recherchiere …“ sagen. Bei einem Themenwechsel löscht „Neues Gespräch“ den jüngsten Dialogkontext.

## Lange Wartezeit

Zuerst „PC-Status“ per Texteingabe testen. Danach eine Gesprächsfrage und eine Recherche einzeln stellen. Im Terminal stehen Suchzeit, Quellenzeit und KI-Zeit. Die erste Modellanfrage kann zusätzliche Ladezeit benötigen. Mit `ollama ps` lässt sich prüfen, welches Modell gerade aktiv ist. Ein kleineres bereits installiertes Modell kann über `JARVIS_MODEL` gewählt werden.

## Sprache und Audio

- **Falsche Wörter** – Mikrofon auswählen, **Nur testen** einschalten und dieselbe Frage einmal mit automatischer und einmal mit fester Sprache sprechen. Danach den Testmodus ausschalten.
- **Aktivierungswort** – Bei aktiviertem Schnellmodus erst „Jarvis“ sagen und den Ton abwarten. Bei Bedarf das Klangmuster in ruhiger Umgebung neu einrichten.
- **Keine Ausgabe** – Audio einschalten und unter **Stimme & Begrüßung** die lokale Stimme testen. Bei fehlenden Piper-Dateien die Downloadmeldung im Terminal prüfen und neu starten.
- **Unterbrechen** – Die Schaltfläche **Stopp** oder Escape verwenden. Der optionale Sprach-Stopp hängt von Mikrofon, Umgebungsgeräuschen und Echo ab.

## Fehlende Sensordaten

CPU- und RAM-Auslastung funktionieren über psutil. Für Temperaturen und Lüfter die lokale Datenquelle von LibreHardwareMonitor im Browser unter `http://127.0.0.1:8085/data.json` prüfen. Wenn keine passenden Sensoren verfügbar sind, bleiben Werte leer. Dafür ist keine Portweiterleitung am Router vorgesehen.

## Windows hält die Testdatenbank offen

Der Integrationstest verwendet einen temporären Ordner. Eine offene SQLite-Verbindung kann das Entfernen dieses Ordners unter Windows verhindern. Die Funktion `memory_db` schließt die Verbindung nach der Transaktion explizit. Der Test `pruefe_desktop.py` prüft den vollständigen Ablauf einschließlich Aufräumen.
