#!/usr/bin/env bash
# Instala dependencias y descarga las voces en español (una vez por máquina).
set -e
VOCES="${SHORTS_VOCES:-$HOME/.cache/shorts-bloques/voces}"
pip install -q moderngl piper-tts kokoro-onnx soundfile numpy pillow
if ! python3 -c "import moderngl; moderngl.create_standalone_context(backend='egl')" 2>/dev/null; then
  (apt-get install -y -q libegl1 libgl1-mesa-dri libegl-mesa0 || (apt-get update -q && apt-get install -y -q libegl1 libgl1-mesa-dri libegl-mesa0)) >/dev/null
fi
command -v ffmpeg >/dev/null || apt-get install -y -q ffmpeg >/dev/null
mkdir -p "$VOCES"
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/es"
for v in es_MX/ald/medium/es_MX-ald-medium es_MX/claude/high/es_MX-claude-high \
         es_AR/daniela/high/es_AR-daniela-high es_ES/sharvard/medium/es_ES-sharvard-medium; do
  n=$(basename "$v")
  for e in onnx onnx.json; do
    [ -s "$VOCES/$n.$e" ] || curl -sSfL -o "$VOCES/$n.$e" "$BASE/$v.$e"
  done
done
KOK="${SHORTS_KOKORO:-$HOME/.cache/shorts-bloques/kokoro}"; mkdir -p "$KOK"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "$KOK/$f" ] || curl -sSfL -o "$KOK/$f" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"
done
python3 -c "import moderngl; c=moderngl.create_standalone_context(backend='egl'); print('OpenGL:', c.info['GL_RENDERER'])"
echo "Listo. Voces en $VOCES"
