# Architektur und Datenfluss

> Diese Anleitung beschreibt den öffentlich versionierten Jarvis-Referenzstand. Für die neuere lokale TUROX-Version siehe [aktueller Entwicklungsstand](TUROX.md) und [Änderungsprotokoll](../CHANGELOG.md).

[Zurück zur Projektübersicht](../README.md)

Jarvis besteht aus einem Python-Prozess mit lokaler Weboberfläche und dem separat laufenden Ollama-Dienst. Der Browser kommuniziert mit einem zufällig vergebenen Port auf der Loopback-Adresse. Windows-Befehle und Sprachmodell sind getrennt. Eine generierte Textantwort allein startet kein Programm.

```mermaid
flowchart TD
    A["Mikrofon oder Tastatur"] --> B["Browser · ui.html"]
    B -->|"HTTP auf 127.0.0.1"| C["lokal.py · HTTP-Handler"]
    C -->|"Audio"| D["Whisper · Deutsch oder Türkisch"]
    D --> R["router.py · Eingabe einordnen"]
    C -->|"Text"| R
    R -->|"lokaler Befehl"| L["Windows · Programme und Systemdaten"]
    R -->|"Gespräch"| K["brain.py · Dialogkontext"]
    R -->|"Recherche"| S["research.py · Quellen auswählen"]
    S -->|"Suchbegriffe"| W["Externe Suchdienste und Webseiten"]
    W -->|"Auszüge"| S
    S -->|"Belege"| K
    K --> O["Ollama · 127.0.0.1:11434"]
    O --> P["Antwort"]
    L --> P
    L <--> M[("SQLite · Fakten und Korrekturen")]
    P --> B
    B -->|"Vorlesen"| T["Piper lokal oder optionale Online-Stimme"]
```

## Wo die Aufgaben liegen

| Modul | Aufgabe | Beispiel |
| --- | --- | --- |
| [ui.html](../ui.html) | Mikrofon, Textfeld, Animation und Wiedergabe | Escape stoppt die Sprachausgabe |
| [lokal.py](../lokal.py) | HTTP-Server, Audioverarbeitung, Systemdaten und lokale Aktionen | `/stats` liefert einen aktuellen Messwertsatz |
| [router.py](../router.py) | Sprachwahl, Befehlszuordnung und Gesprächsverlauf | „Woher weißt du das?“ greift auf den letzten Austausch zurück |
| [brain.py](../brain.py) | Modellwahl und Aufruf von Ollama | Zahlen einer Rechercheantwort werden mit dem Eingabetext und den Belegen abgeglichen |
| [research.py](../research.py) | Suche, paralleler Abruf und Auswahl von Textauszügen | Bei fehlgeschlagener Zusammenfassung bleiben Quellen sichtbar |

## Drei technische Entscheidungen

**Kurze Wege für Systembefehle.** CPU- und RAM-Werte werden über lokale Schnittstellen erhoben. Ein Hintergrundthread aktualisiert die Messwerte. Die Oberfläche fragt den letzten Stand etwa alle 2,2 Sekunden ab. Eine Frage zur Auslastung benötigt keine Modellantwort.

**Begrenzter Gesprächsverlauf.** Der Router hält maximal zwölf Nachrichten im Arbeitsspeicher. Bei längeren Dialogen begrenzt das Sprachmodul die übernommenen vollständigen Gesprächspaare zusätzlich auf 2.400 Zeichen. Das reduziert die Eingabemenge, kann aber ältere Details verdrängen.

**Webquellen getrennt auswerten.** Im normalen Modus werden Auszüge gekürzt. „Recherchiere ausführlich …“ erlaubt längere Belege und bei unklaren Ergebnissen eine weitere Suche. Ein Zahlenabgleich kann fehlende Werte erkennen. Er kann nicht zuverlässig prüfen, ob eine Zahl zur richtigen Modellvariante gehört.

## Grenzen im Betrieb

Der Server prüft Host, Origin und den Header `X-Jarvis` für POST-Anfragen. Er hat keine Benutzerkonten und ist nur für den lokalen Einzelplatzbetrieb ausgelegt. Bei mehreren offenen Fenstern teilen sich die Anfragen den Dialogkontext. Die Mikrofonfreigabe gilt für den jeweiligen Browser-Ursprung und muss bei einem Portwechsel gegebenenfalls erneut erteilt werden.
