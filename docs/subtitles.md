# ATOM — Subtítulos automáticos sin API de pago

El módulo `subtitle_video.py` utiliza whisper.cpp y FFmpeg. El video original y los resultados permanecen en el equipo local. No se debe subir material privado a un repositorio público.

## Instalación local (macOS con Homebrew)
```sh
brew install ffmpeg whisper-cpp
mkdir -p models
curl -fL https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin -o models/ggml-base-q5_1.bin
```
En Linux se puede compilar whisper.cpp v1.7.6 desde https://github.com/ggml-org/whisper.cpp con CMake. También se puede elegir un modelo multilingüe small para mayor precisión cuando el hardware lo permita. La descarga inicial requiere internet; las ejecuciones posteriores no.

## Uso
```sh
python3 subtitle_video.py Video_Sistema_Apple_Musica.mp4 Video_Sistema_Apple_Subtitulado.mp4 --audio-source video2274070809.mp4 --model models/ggml-base-q5_1.bin --target-mb 25
```
Se analiza el audio original sin la música agregada, pero se conserva la mezcla y el logo del video editado. Ambas fuentes deben estar sincronizadas. Genera MP4 H.264/AAC y SRT independiente. No traduce ni modifica la voz.

Para revisión humana antes de incrustar: agrega `--transcribe-only` al comando; corrige el SRT y vuelve a ejecutar con `--srt Video_Sistema_Apple_Subtitulado.srt` en lugar del modelo. Las marcas de tiempo son del reconocedor, no se inventan por longitud de palabras. Verificar especialmente nombres, datos, negaciones y términos técnicos. No subir subtítulos sin revisar en material sensible.

El peso objetivo es aproximado. La prueba automatizada usa voz sintética en español, no archivos del usuario. El binario Linux de prueba no es un instalador para macOS.
