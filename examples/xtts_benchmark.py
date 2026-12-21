"""Separate XTTS benchmark with built-in voice. Non-commercial model license applies.
Install compatible CPU PyTorch and coqui-tts first. On first run read the model license prompt.
"""
import argparse
import json
import os
import time
import wave
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("xtts-results"))
    parser.add_argument("--speaker", default="Damien Black")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    import torch
    from TTS.api import TTS
    torch.set_num_threads(max(1, min(4, os.cpu_count() or 2)))
    start = time.perf_counter()
    model = TTS("tts_models/multilingual/multi-dataset/xtts_v2", progress_bar=True).to("cpu")
    report = {"device":"cpu", "torch":str(torch.__version__), "load_seconds":round(time.perf_counter()-start,2), "speaker":args.speaker, "results":[]}
    if args.speaker not in (model.speakers or []):
        raise ValueError(f"Unbekannter Sprecher. Verfügbar: {model.speakers}")
    samples = {
        "de":"Guten Tag. TUROX ist erwacht. Alle Systeme sind bereit. Ich erwarte deine Befehle.",
        "tr":"Selamün aleyküm. TUROX uyandı. Tüm sistemler hazır. Emirlerinizi bekliyorum."
    }
    for lang, text in samples.items():
        path = args.output / f"TUROX-{lang}.wav"
        start = time.perf_counter()
        model.tts_to_file(text=text, speaker=args.speaker, language=lang, file_path=str(path))
        elapsed = time.perf_counter()-start
        with wave.open(str(path), "rb") as wav:
            seconds = wav.getnframes()/wav.getframerate()
        report["results"].append({"language":lang,"generation_seconds":round(elapsed,2),"audio_seconds":round(seconds,2),"real_time_factor":round(elapsed/seconds,2)})
        (args.output/"benchmark.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
