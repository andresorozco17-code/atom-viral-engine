"""Batch narration: reuse one local neural model; one WAV and SRT per script."""
import json
import re
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro import KPipeline

def stamp(n):
    ms = round(n * 1000 / 24000)
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def render_batch(jobs, root):
    if not 1 <= len(jobs) <= 10:
        raise ValueError("Expected 1-10 jobs")
    pipeline = KPipeline(lang_code="e", device="cpu")
    seen = set()
    for job in jobs:
        name = job["id"]
        if not re.fullmatch(r"[a-z0-9-]{1,50}", name) or name in seen:
            raise ValueError("Invalid or duplicate id")
        seen.add(name)
        voice = job.get("voice", "em_alex")
        if voice not in {"em_alex", "em_santa"}:
            raise ValueError("Unsupported voice")
        speed = float(job.get("speed", 1.08))
        if not 0.8 <= speed <= 1.3:
            raise ValueError("Invalid speed")
        phrases = job["phrases"]
        if not phrases or len(phrases) > 30 or sum(map(len, phrases)) > 1000:
            raise ValueError("Invalid script length")
        out = root / name
        out.mkdir(parents=True, exist_ok=True)
        cursor = 0
        segments = []
        captions = []
        for i, phrase in enumerate(phrases, 1):
            parts = [np.asarray(a, dtype=np.float32).reshape(-1) for _, _, a in pipeline(phrase, voice=voice, speed=speed) if a is not None]
            if not parts:
                raise RuntimeError(f"No audio for {name}: {i}")
            audio = np.concatenate(parts)
            if not np.isfinite(audio).all() or np.max(np.abs(audio)) < 0.001:
                raise RuntimeError("Invalid audio")
            end = cursor + len(audio)
            captions.append(f"{i}\n{stamp(cursor)} --> {stamp(end)}\n{phrase}\n")
            segments.extend([audio, np.zeros(2400, dtype=np.float32)])
            cursor = end + 2400
        result = np.concatenate(segments)
        sf.write(out / "narracion.wav", result, 24000, subtype="PCM_16")
        (out / "subtitulos.srt").write_text("\n".join(captions), encoding="utf-8")
        print(f"{name}: {len(result)/24000:.2f}s")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest")
    p.add_argument("--output", default="output/batch")
    a = p.parse_args()
    render_batch(json.loads(Path(a.manifest).read_text(encoding="utf-8")), Path(a.output))
