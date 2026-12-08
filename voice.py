"""Prueba pública de síntesis de voz. No usa claves ni servicios de pago."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro import KPipeline

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", default="Volver a empezar no significa empezar desde cero. Cada experiencia te prepara para construir una nueva historia.")
    parser.add_argument("--voice", choices=["em_alex", "em_santa"], default="em_alex")
    parser.add_argument("--speed", type=float, default=1.05)
    parser.add_argument("--output", default="output/narracion.wav")
    args = parser.parse_args()
    if not 0.8 <= args.speed <= 1.3:
        parser.error("Velocidad entre 0.8 y 1.3")
    pipeline = KPipeline(lang_code="e", device="cpu")
    parts = [np.asarray(audio, dtype=np.float32) for _, _, audio in pipeline(args.text, voice=args.voice, speed=args.speed) if audio is not None]
    if not parts:
        raise RuntimeError("No se generó audio")
    audio = np.concatenate(parts)
    if not np.isfinite(audio).all() or np.max(np.abs(audio)) < 0.001:
        raise RuntimeError("Audio inválido o silencioso")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output, audio, 24000, subtype="PCM_16")
    print(f"Audio generado: {len(audio)/24000:.2f} segundos")
if __name__ == "__main__":
    main()
