# XTTS-v2-Test und Entscheidung für Neural

[Projektübersicht](../README.md) · [TUROX-Entwicklungsstand](TUROX.md)

## Ziel

Eine natürlichere, vollständig lokale Stimme für Deutsch und Türkisch ohne API-Guthaben prüfen. Der Test lief in einer separaten Python-Umgebung; die bestehende TUROX-Installation blieb unverändert.

## Testumgebung

- Windows, Python 3.12.10, 16 GB RAM (15,9 GiB erkannt).
- PyTorch 2.8.0 CPU, Coqui TTS 0.27.5, Transformers 4.57.6.
- XTTS v2, eingebautes Sprecherprofil „Damien Black“, maximal vier CPU-Threads.
- Whisper und Ollama waren während des Tests nicht in Betrieb.
- Separate Messung von Ladezeit, Erzeugungszeit und WAV-Dauer. Die Wiedergabezeit zählt nicht zur Erzeugungszeit.

## Messergebnis am 21.12.2026

| Messung | Deutsch | Türkisch |
| --- | ---: | ---: |
| Erzeugung | 35,00 s | 22,75 s |
| WAV-Dauer | 15,11 s | 10,42 s |
| Echtzeitfaktor (Erzeugung / Audio) | 2,32 | 2,18 |

Initiales Modellladen: **91,25 s** (ohne Erzeugungszeit). Ein Faktor von 1 bedeutet Erzeugung in Wiedergabegeschwindigkeit. Es handelt sich um je eine Messung pro Sprache auf einem konkreten PC, nicht um eine allgemeine Leistungsstudie.

## Fehlerbehebung

1. Transformers 5 zog eine DLL-Abhängigkeit nach sich, die Windows blockierte. Auf Transformers 4.57.6 gewechselt.
2. Nicht mehr benötigte optionale `kernels`-Abhängigkeit entfernt, um den Konflikt mit Hugging Face Hub zu beheben.
3. Wissenschaftliche Bibliotheken auf abgestimmte Versionen festgelegt: NumPy 2.2.6, SciPy 1.15.3, scikit-learn 1.6.1, librosa 0.11.0, Numba 0.61.2, llvmlite 0.44.0.
4. Fehlendes Paket `six` 1.17.0 ergänzt. Windows-Sicherheitseinstellungen blieben unverändert.

## Entscheidung

XTTS funktionierte schließlich in beiden Sprachen. Die getestete Stimme entsprach jedoch subjektiv nicht der gewünschten Klangqualität. Aufgrund der hohen Latenz wird das Modell nicht in die laufende Desktop-App integriert.

TUROX bleibt bei der optionalen Neural-Stimme (Online-Verbindung). Lokale Piper-Stimmen bleiben als Alternative verfügbar. Für häufig wiederholte statische Ansagen gibt es einen lokalen WAV-Cache; für längere Antworten werden Abschnitte vorab erzeugt. Die Startbegrüßung und der aktuelle Status werden parallel synthetisiert. Der Status nutzt weiterhin aktuelle Messwerte, persönliche Antworten landen nicht im persistenten Audiocache.

Die Cache-Logik, Sprachtrennung und parallele Verarbeitung wurden isoliert getestet. Ein gemessener End-to-End-Zeitvergleich mit Neural steht noch aus.

## Reproduzierbarkeit

Das [neutrale Benchmark-Beispiel](../examples/xtts_benchmark.py) erlaubt einen eigenen Test mit installierten Abhängigkeiten und eingebauter Stimme. Die Beispieltexte sind anonymisiert; abweichende Texte können die Dauer verändern. Die Ergebnisse enthalten keine gespeicherten privaten Gesprächsdaten.

Modell: [XTTS v2](https://huggingface.co/coqui/XTTS-v2), [Coqui Public Model License](https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt), nicht-kommerzielle Nutzung.
