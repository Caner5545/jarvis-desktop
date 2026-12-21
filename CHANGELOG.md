# Änderungsprotokoll

## 2026-12-21 – Stimmtest und Audio-Optimierung

- XTTS v2 separat auf der CPU installiert und auf Deutsch/Türkisch getestet. Modellladen 91,25 s; Synthese 35,00 s (DE) und 22,75 s (TR) für 15,11 s bzw. 10,42 s Audio.
- Versionskonflikte und fehlende Python-Abhängigkeiten behoben, ohne die Windows-Sicherheitsrichtlinie zu ändern.
- XTTS nach Test wegen Laufzeit und subjektivem Klang nicht in die Desktop-App integriert. Neural bleibt bevorzugt, Piper bleibt als Offline-Alternative.
- Lokaler WAV-Cache für feste Begrüßungen und ausgewählte Bestätigungen, getrennt nach Sprache und Klangmodus. Keine dynamischen Antworten im persistenten Cache.
- Begrüßung und Status parallel erzeugen, Audio im Arbeitsspeicher verarbeiten. Status weiterhin live, Pause weiter 1,5 s.
- Testbericht, anonymisierte Messwerte und reproduzierbares Benchmark-Beispiel ergänzt. Kein gemessener Neural-End-to-End-Zeitgewinn behauptet.

## 2026-12-21 – TUROX, lokaler Entwicklungsstand

### Namenswechsel und Oberfläche
- Jarvis wurde in TUROX umbenannt; der vorübergehende Name TURAX/TAROX wurde korrigiert.
- Orange-schwarze Oberfläche mit animiertem Sprachkern, Gesprächsbereich und Systemtelemetrie.
- Neues Aktivierungswort TUROX und separate lokale Schnellmodus-Trainingsdatei. Vorhandene Erinnerungen und Modelle bleiben erhalten.
- Vorhandene Windows-Verknüpfung und technische Datenpfade können zur Kompatibilität den bisherigen Namen behalten.

### Stimme und Start
- Begrüßung nach Tageszeit auf Deutsch oder Türkisch; deaktivierbar.
- Startsound und definierte Audiopause, zuletzt von 3 auf 1,5 Sekunden gekürzt.
- TUROX Neural: optionale Online-Stimme auf Basis von Conrad (DE) und Ahmet (TR), mit dezentem Bass und kurzem Nachhall; Piper als Offline-Alternative.
- Aussprachekorrektur für den Nutzernamen nur im gesprochenen deutschen Text.
- Längere Neural-Antworten in Textpassagen aufteilen und nächste Passage im Hintergrund erzeugen. Das Mikrofon für Sprach-Stopp wird parallel vorbereitet.

### Systemstatus
- Startansage mit aktuellen Auslastungsdaten.
- Temperaturwerte werden gesprochen qualitativ bewertet: im grünen Bereich, erhöht, kritisch erhöht oder nicht messbar. Die numerische Anzeige bleibt im Dashboard.
- Voreingestellte Warnschwellen 75/85 °C sind allgemeine Projektwerte und keine herstellerspezifischen Temperaturgrenzen.
- LibreHardwareMonitor muss für zusätzliche Sensorwerte erreichbar sein.

### Windows-Integration und Daten
- Desktop-Start ohne separates dauerhaft sichtbares Terminal; lokales Protokoll und Einzelfenster-Logik.
- Ollama-Windows-Autostart kann deaktiviert werden; von TUROX gestarteter Server wird beim Schließen beendet.
- LibreHardwareMonitor wird bei Bedarf mittels administrativem, begrenztem Überwachungsprozess gestartet und beendet. Fremdgestartete Dienste bleiben unangetastet.
- Lokale Modelle, Python-Umgebung, Datenbank und Einstellungen vom Programmcode getrennt.
- Gedächtnis für Personen und deren Eigenschaften, kontextbezogene Fragen und Vergleiche; private Beispieldaten nicht veröffentlicht.
- Experimentelle mobile Weboberfläche für iPhone über den Windows-PC; keine native iOS-App.

### Tests und Status
- Audio-Pause auf Frame-Ebene, Temperaturkategorien DE/TR, Sprach-Stopp-Muster, Aufteilung der Sprachausgabe und HTML/JS/Python-Syntax geprüft.
- Vollständige Live-Messung der Antwortzeit sowie End-to-End-Prüfung aller Windows-Dienst- und Sprachabläufe stehen noch aus.
- Öffentliche Dokumentation und Screenshots aktualisiert; personalisierte lokale Quellversion nicht ungeprüft veröffentlicht.

## 2026-12-20 – Jarvis Desktop (öffentlicher Referenzstand)

- Zweisprachige Spracherkennung mit automatischer Auswahl zwischen unterstützten Whisper-Modellen.
- Unsicher erkannte Befehle zurückhalten und ggf. mit einem weiteren installierten Modell prüfen.
- Aktivierung und Sprach-Stopp verbessern; Rückkopplung durch eigene Ausgabe reduzieren.
- Lokale Systemdaten, Ollama-Gesprächsmodell, Webrecherche mit Quellen und Gedächtnis.
- Architektur, Fehlerbehebung, Tests und erste Oberflächenaufnahmen dokumentiert.
