"""Audio: voces (Piper TTS), música sintetizada por estado de ánimo y efectos de sonido."""
import math, os, subprocess, sys, wave, json, re
import numpy as np

SR = 44100
VOICE_DIR = os.environ.get("SHORTS_VOCES", os.path.expanduser("~/.cache/shorts-bloques/voces"))
CACHE = os.path.expanduser("~/.cache/shorts-bloques")

# ----------------------------------------------------------------- utilidades
def fft_convolve(a, b):
    n = len(a) + len(b) - 1
    N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(a, N) * np.fft.rfft(b, N), N)[:n]

def reverb(x, seconds=1.8, mix=0.25, seed=3):
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 6.0 / seconds)
    ir[: int(SR * 0.012)] = 0
    ir /= np.sqrt((ir ** 2).sum())
    wet = fft_convolve(x, ir)[: len(x)]
    return x * (1 - mix) + wet * mix * 1.6

def lowpass(x, cutoff):
    """Filtro paso bajo de un polo (rápido con lfilter casero vía cumsum no es posible; usamos FFT)."""
    N = 1 << (len(x) - 1).bit_length()
    X = np.fft.rfft(x, N)
    f = np.fft.rfftfreq(N, 1 / SR)
    H = 1 / np.sqrt(1 + (f / cutoff) ** 4)
    return np.fft.irfft(X * H, N)[: len(x)]

def resample(x, factor):
    """Reproduce 'factor' veces más rápido (sube el tono)."""
    if abs(factor - 1) < 1e-3:
        return x
    n = int(len(x) / factor)
    return np.interp(np.arange(n) * factor, np.arange(len(x)), x)

def read_wav(path):
    with wave.open(path) as w:
        sr = w.getframerate(); ch = w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    return x

def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def load_audio_file(path):
    """Decodifica cualquier audio (mp3, m4a...) con ffmpeg a mono 44.1k."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768

# ----------------------------------------------------------------- procesado de voz
def _eq(x, bands):
    """EQ por FFT. bands: lista de (frecuencia, ganancia_dB, ancho_octavas) o ('hp', f)."""
    N = 1 << (len(x) - 1).bit_length()
    X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR)
    g = np.ones_like(f)
    for b in bands:
        if b[0] == "hp":
            g *= 1 / np.sqrt(1 + (b[1] / np.maximum(f, 1)) ** 4)
        else:
            fc, db, bw = b
            oct_ = np.log2(np.maximum(f, 1) / fc)
            g *= 10 ** (db * np.exp(-(oct_ / bw) ** 2) / 20)
    return np.fft.irfft(X * g, N)[: len(x)]

def _compress(x, thr_db=-20, ratio=3.5, win=0.012):
    k = max(1, int(SR * win))
    env = np.sqrt(np.convolve(x ** 2, np.ones(k) / k, mode="same") + 1e-10)
    db = 20 * np.log10(env)
    over = np.maximum(db - thr_db, 0)
    gain = 10 ** (-(over - over / ratio) / 20)
    gk = int(SR * 0.004)
    gain = np.convolve(gain, np.ones(gk) / gk, mode="same")
    return x * gain

def squeeze_silences(x, max_sil=0.075, thr=0.025):
    """Acorta los silencios internos (comas, puntos) para un ritmo más rápido."""
    hop = int(SR * 0.01)
    n = len(x) // hop
    if n < 3: return x
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1))
    quiet = rms < thr * np.abs(x).max()
    keep = np.ones(n, bool); run = 0
    maxf = int(max_sil / 0.01)
    for i in range(n):
        run = run + 1 if quiet[i] else 0
        if run > maxf: keep[i] = False
    parts = [x[i * hop:(i + 1) * hop] for i in range(n) if keep[i]] + [x[n * hop:]]
    y = np.concatenate(parts)
    return y

def voice_fx(x, estilo="locutor"):
    """Cadena tipo locutor: limpia graves, cuerpo, presencia y compresión."""
    if estilo in (None, "ninguno"): return x
    x = _eq(x, [("hp", 85), (160, 2.5, 0.8), (450, -1.5, 1.0), (3200, 3.5, 0.9), (9000, 2.0, 0.7)])
    x = _compress(x, -22, 3.5)
    x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.6) / np.tanh(1.6)
    return x * 0.92

def _elevenlabs(text, voice_id, velocidad):
    """Voz premium opcional (requiere ELEVENLABS_API_KEY y acceso a api.elevenlabs.io)."""
    import urllib.request
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("Falta ELEVENLABS_API_KEY para usar voces 'elevenlabs:<id>'")
    body = json.dumps({"text": text, "model_id": os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2"),
                       "voice_settings": {"stability": 0.4, "similarity_boost": 0.8, "speed": float(min(1.2, velocidad))}}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=pcm_44100",
                                 data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
    raw = urllib.request.urlopen(req, timeout=120).read()
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768

# ----------------------------------------------------------------- voces
_voices = {}

def _voice(name):
    if name not in _voices:
        from piper import PiperVoice
        path = os.path.join(VOICE_DIR, name + ".onnx")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Voz no encontrada: {path}. Ejecuta setup.sh")
        _voices[name] = PiperVoice.load(path)
    return _voices[name]

def clean_text(text):
    """Quita marcas de color (**x**, ##x##, ++x++) para la voz."""
    return re.sub(r"(\*\*|##|\+\+)", "", text)

KOKORO_DIR = os.environ.get("SHORTS_KOKORO", os.path.expanduser("~/.cache/shorts-bloques/kokoro"))
KOKORO_VOICES = ("em_alex", "em_santa", "ef_dora")
_kokoro = None

def _kokoro_tts(text, voz, velocidad):
    """Kokoro (voz natural). voz: 'em_alex', 'ef_dora' o mezcla 'em_alex:0.7+em_santa:0.3'."""
    global _kokoro
    from kokoro_onnx import Kokoro
    if _kokoro is None:
        _kokoro = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))
    if "+" in voz or ":" in voz:
        style = None
        for part in voz.split("+"):
            name, _, w = part.partition(":")
            v = _kokoro.get_voice_style(name.strip()) * float(w or 1.0)
            style = v if style is None else style + v
        voice = style
    else:
        voice = voz
    x, sr = _kokoro.create(text, voice=voice, speed=float(min(max(velocidad, 0.5), 2.0)), lang="es")
    return np.asarray(x, dtype=np.float64), sr

OPENAI_VOICES = ("alloy", "ash", "ballad", "cedar", "coral", "echo", "fable", "marin", "nova", "onyx", "sage",
                 "shimmer", "verse")
OPENAI_CLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor", "openai_speech", "text_to_speech.py")

def _openai(text, voice, velocidad, instrucciones=None):
    """Voz de OpenAI (gpt-4o-mini-tts) con la CLI de la skill "speech" de openai/skills.
    Requiere OPENAI_API_KEY. Cachea cada frase para no pagar dos veces la misma."""
    import hashlib, subprocess, tempfile
    model = os.environ.get("OPENAI_TTS_MODEL", "gpt-4o-mini-tts-2025-12-15")
    spd = float(max(0.25, min(4.0, velocidad)))
    h = hashlib.sha1(json.dumps([text, voice, spd, instrucciones, model]).encode()).hexdigest()[:20]
    cdir = os.path.join(CACHE, "openai"); os.makedirs(cdir, exist_ok=True)
    out = os.path.join(cdir, h + ".wav")
    if not os.path.exists(out):
        cmd = [sys.executable, OPENAI_CLI, "speak", "--input", text, "--voice", voice, "--model", model,
               "--speed", f"{spd:.2f}", "--response-format", "wav", "--out", out + ".tmp.wav", "--force"]
        if instrucciones:
            cmd += ["--instructions", instrucciones]
        env = dict(os.environ)
        env.setdefault("OPENAI_API_KEY", "proxy-injected")   # en entornos con proxy que inyecta la clave
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if r.returncode != 0 or not os.path.exists(out + ".tmp.wav"):
            msg = (r.stderr or r.stdout).strip().splitlines()[-1][:300]
            msg = re.sub(r"(API key provided: )\S+", r"\1[oculta]", msg)
            raise RuntimeError("OpenAI TTS falló: " + msg)
        os.replace(out + ".tmp.wav", out)
    return load_audio_file(out)

def tts(text, voz="em_alex", velocidad=1.0, tono=1.0, hablante=None, estilo="locutor", rapido=True,
        instrucciones=None, respaldo="em_alex"):
    try:
        x = _tts_raw(text, voz, velocidad, tono, hablante, instrucciones)
    except Exception as e:
        if not (voz.startswith("openai:") or voz.startswith("elevenlabs:")):
            raise
        if not getattr(tts, "_warned", False):
            print(f"  ⚠ {e}\n  → uso la voz local '{respaldo}' como respaldo", flush=True); tts._warned = True
        x = _tts_raw(text, respaldo, velocidad, tono, hablante)
    if rapido:
        x = squeeze_silences(x)
    x = voice_fx(x, estilo)
    return x / (np.abs(x).max() + 1e-9) * 0.9

def load_line_audio(path):
    """Audio grabado por el usuario para una línea."""
    x = load_audio_file(path)
    a = np.abs(x); idx = np.where(a > 0.02)[0]
    if len(idx): x = x[max(0, idx[0] - 600): idx[-1] + 2500]
    return x / (np.abs(x).max() + 1e-9) * 0.9

def _tts_raw(text, voz, velocidad, tono, hablante, instrucciones=None):
    if voz.startswith("openai:"):
        x = _openai(clean_text(text), voz.split(":", 1)[1] or "cedar", velocidad, instrucciones)
        if tono != 1.0: x = resample(x, tono)
        a = np.abs(x); idx = np.where(a > 0.02)[0]
        if len(idx): x = x[max(0, idx[0] - 600): idx[-1] + 2500]
        return x
    if voz.startswith("elevenlabs:"):
        x = _elevenlabs(clean_text(text), voz.split(":", 1)[1], velocidad)
        return resample(x, tono) if tono != 1.0 else x
    if voz.split(":")[0].split("+")[0].strip() in KOKORO_VOICES:
        x, sr = _kokoro_tts(clean_text(text), voz, velocidad / tono)
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
        x = resample(x, tono)
        a = np.abs(x); idx = np.where(a > 0.02)[0]
        if len(idx):
            x = x[max(0, idx[0] - 600): idx[-1] + 2500]
        return x / (np.abs(x).max() + 1e-9) * 0.9
    from piper import SynthesisConfig
    v = _voice(voz)
    cfg = SynthesisConfig(speaker_id=hablante, length_scale=(1.0 / velocidad) * tono,
                          noise_scale=0.6, noise_w_scale=0.8, normalize_audio=True)
    chunks = [c.audio_float_array for c in v.synthesize(clean_text(text), cfg)]
    x = np.concatenate(chunks).astype(np.float64) if chunks else np.zeros(1000)
    sr = v.config.sample_rate
    x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    x = resample(x, tono)
    # recorta silencios
    a = np.abs(x); thr = 0.02
    idx = np.where(a > thr)[0]
    if len(idx):
        x = x[max(0, idx[0] - 600): idx[-1] + 2500]
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    return x

def envelope(x, fps):
    """Amplitud por fotograma (0..1) para sincronizar la boca."""
    hop = SR / fps
    n = int(math.ceil(len(x) / hop))
    env = np.array([np.sqrt(np.mean(x[int(i * hop): int((i + 1) * hop)] ** 2) + 1e-12) for i in range(n)])
    if env.max() > 0:
        env = env / env.max()
    return env

# ----------------------------------------------------------------- música
def _note(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def _piano(freq, dur, vel=0.5):
    n = int(SR * dur); t = np.arange(n) / SR
    x = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.45), (3, 0.22), (4, 0.12), (5, 0.06)):
        x += a * np.sin(2 * np.pi * freq * k * t * (1 + 0.0004 * k)) * np.exp(-t * (2.2 + k * 1.1))
    att = np.minimum(1, t / 0.004)
    return x * att * vel

def _pluck(freq, dur, vel=0.5):
    n = int(SR * dur); t = np.arange(n) / SR
    x = (2 * ((freq * t) % 1) - 1) * np.exp(-t * 9)
    x = x * 0.5 + np.sin(2 * np.pi * freq * t) * np.exp(-t * 5)
    return x * vel * np.minimum(1, t / 0.003)

def _pad(freqs, dur, vel=0.15):
    n = int(SR * dur); t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for det in (-0.004, 0.0, 0.005):
            x += np.sin(2 * np.pi * f * (1 + det) * t + 3 * det)
            x += 0.3 * np.sin(2 * np.pi * 2 * f * (1 + det) * t)
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    return x * env * vel / (len(freqs) * 3)

def _kick(vel=0.6):
    n = int(SR * 0.35); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * vel

def _hat(vel=0.15, seed=0):
    n = int(SR * 0.06); t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    x = np.diff(np.concatenate([[0], x]))
    return x * np.exp(-t * 70) * vel

def _clap(vel=0.3, seed=1):
    n = int(SR * 0.2); t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n) * (np.exp(-t * 25) + 0.5 * np.exp(-((t - 0.012) * 300) ** 2))
    return x * vel

def _place(buf, sig, at):
    i = int(at * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]

MOODS = {
    # (bpm, acordes [notas midi], escala de la melodía, instrumento)
    "misterio": (84, [[57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]], "piano"),
    "alegre": (112, [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]], "pluck"),
    "tension": (96, [[50, 53, 57], [50, 53, 58], [46, 50, 53], [49, 52, 57]], "piano"),
    "triste": (70, [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], "piano"),
    "epica": (88, [[50, 53, 57], [46, 50, 53], [48, 52, 55], [45, 49, 52]], "piano"),
    "comedia": (120, [[60, 64, 67], [65, 69, 72], [67, 71, 74], [60, 64, 67]], "pluck"),
}

def music(mood, dur, seed=1):
    if mood not in MOODS:
        mood = "misterio"
    bpm, chords, inst = MOODS[mood]
    beat = 60 / bpm
    x = np.zeros(int(SR * (dur + 3)))
    rng = np.random.default_rng(seed)
    bar = beat * 4
    nbars = int(dur / bar) + 2
    for b in range(nbars):
        ch = chords[b % len(chords)]
        t0 = b * bar
        _place(x, _pad([_note(m) for m in ch], bar + 0.4, 0.10 if mood != "alegre" else 0.06), t0)
        _place(x, _piano(_note(ch[0] - 12), bar, 0.30), t0)
        # arpegio
        pattern = [0, 1, 2, 1, 0, 2, 1, 2] if mood != "comedia" else [0, 2, 1, 2, 0, 2, 1, 2]
        for k in range(8):
            m = ch[pattern[k]] + 12 + (12 if (k == 5 and rng.random() < 0.4) else 0)
            vel = 0.20 if k % 2 == 0 else 0.13
            if inst == "piano":
                _place(x, _piano(_note(m), beat * 1.5, vel), t0 + k * beat / 2)
            else:
                _place(x, _pluck(_note(m), beat * 0.9, vel * 0.9), t0 + k * beat / 2)
        # ritmo
        if mood == "epica":
            for k in range(4):
                _place(x, _kick(0.6 if k in (0, 2) else 0.25), t0 + k * beat)
                if k in (1, 3): _place(x, _clap(0.22, b * 4 + k), t0 + k * beat)
            for k in range(8):
                _place(x, _hat(0.05, b * 8 + k), t0 + k * beat / 2)
            _place(x, _pad([_note(m - 12) for m in ch], bar + 0.4, 0.12), t0)
        elif mood in ("misterio", "tension"):
            for k in range(4):
                _place(x, _kick(0.32 if k in (0, 2) else 0.0), t0 + k * beat)
                _place(x, _hat(0.05, b * 8 + k), t0 + k * beat + beat / 2)
            if mood == "tension":
                for k in range(8):
                    _place(x, _hat(0.07, k), t0 + k * beat / 2)
        elif mood in ("alegre", "comedia"):
            for k in range(4):
                _place(x, _kick(0.4 if k in (0, 2) else 0.0), t0 + k * beat)
                if k in (1, 3): _place(x, _clap(0.18, b * 4 + k), t0 + k * beat)
                _place(x, _hat(0.06, b * 8 + k), t0 + k * beat + beat / 2)
    x = reverb(x, 2.2, 0.3)
    x = x[: int(SR * dur)]
    x = x / (np.abs(x).max() + 1e-9) * 0.8
    fade = int(SR * 1.5)
    x[-fade:] *= np.linspace(1, 0, fade)
    return x

# ----------------------------------------------------------------- efectos
def sfx(name):
    rng = np.random.default_rng(abs(hash(name)) % 1000)
    def tt(d): return np.arange(int(SR * d)) / SR
    if name == "boom":
        t = tt(1.6); f = 32 + 60 * np.exp(-t * 6)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
        x = np.tanh(x * 3) * 0.9
        x += rng.standard_normal(len(t)) * np.exp(-t * 30) * 0.3
        return reverb(x, 1.5, 0.3)
    if name == "whoosh":
        t = tt(0.7); n = rng.standard_normal(len(t))
        env = np.sin(np.pi * t / 0.7) ** 2
        return lowpass(n, 1800) * env * 0.8
    if name == "pop":
        t = tt(0.12); f = 400 + 900 * np.exp(-t * 40)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35) * 0.6
    if name == "ding":
        t = tt(1.4)
        return sum(a * np.sin(2 * np.pi * 1318 * k * t) * np.exp(-t * (3 + k)) for k, a in ((1, 0.5), (2.76, 0.2), (5.4, 0.08)))
    if name == "golpe":
        t = tt(0.4); f = 60 + 120 * np.exp(-t * 25)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)
        return np.tanh(3 * x + rng.standard_normal(len(t)) * np.exp(-t * 50) * 0.6) * 0.8
    if name == "sirena":
        t = tt(2.4); f = 750 + 250 * np.sign(np.sin(2 * np.pi * 1.25 * t))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3
        return x * np.minimum(1, (2.4 - t) / 0.3)
    if name == "error":
        t = tt(0.6); x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.25
        return lowpass(x, 1500) * np.minimum(1, (0.6 - t) / 0.05)
    if name == "dinero":
        out = np.zeros(int(SR * 1.2))
        for k, (f, at) in enumerate(((2093, 0.0), (2637, 0.08), (3136, 0.16))):
            t = tt(1.0)
            s = np.sin(2 * np.pi * f * t) * np.exp(-t * 6) * 0.3
            i = int(at * SR); out[i:i + len(s)] += s[: len(out) - i]
        return out
    if name == "grillos":
        t = tt(2.5); x = np.sin(2 * np.pi * 4500 * t) * (np.sin(2 * np.pi * 30 * t) > 0.3)
        x *= (np.sin(2 * np.pi * 2.2 * t) > 0.2) * 0.12
        return x
    if name == "latido":
        out = np.zeros(int(SR * 1.6))
        for at in (0.0, 0.25, 0.8, 1.05):
            t = tt(0.25); s = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 18) * 0.9
            i = int(at * SR); out[i:i + len(s)] += s[: len(out) - i]
        return out
    if name == "suspenso":
        t = tt(2.0); f = 200 * 2 ** (t * 1.2)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 1.5) * 0.25
        x += np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * np.minimum(1, t / 1.5) * 0.12
        return x * np.minimum(1, (2.0 - t) / 0.05)
    if name == "campana":
        t = tt(2.5)
        x = sum(np.sign(np.sin(2 * np.pi * 900 * t)) * 0.05 * (np.sin(2 * np.pi * 18 * t) > 0) for _ in [0])
        return lowpass(x, 3000) * np.minimum(1, (2.5 - t) / 0.2)
    if name == "toc":
        out = np.zeros(int(SR * 0.8))
        for at in (0.0, 0.25, 0.5):
            t = tt(0.15); s = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 40) + rng.standard_normal(len(t)) * np.exp(-t * 90) * 0.4
            i = int(at * SR); out[i:i + len(s)] += s[: len(out) - i] * 0.7
        return out
    if name == "risa":   # risitas sintéticas estilo "ji ji"
        out = np.zeros(int(SR * 1.2))
        for k in range(5):
            t = tt(0.13); f = 900 - k * 40
            s = np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 7 * t)) * np.sin(np.pi * t / 0.13) * 0.25
            i = int(k * 0.2 * SR); out[i:i + len(s)] += s
        return out
    if name == "fallo":
        out = np.zeros(int(SR * 1.6))
        for k, m in enumerate((67, 66, 65, 64)):
            d = 0.35 if k < 3 else 0.8
            t = tt(d); s = np.sign(np.sin(2 * np.pi * _note(m - 12) * t)) * 0.12 * np.minimum(1, (d - t) / 0.03)
            i = int(k * 0.36 * SR); out[i:i + len(s)] += s[: len(out) - i]
        return lowpass(out, 2500)
    if name == "exito":
        out = np.zeros(int(SR * 1.4))
        for k, m in enumerate((72, 76, 79, 84)):
            t = tt(0.6); s = _pluck(_note(m), 0.6, 0.35)
            i = int(k * 0.11 * SR); out[i:i + len(s)] += s[: len(out) - i]
        return out
    raise ValueError(f"Efecto desconocido: {name}")

SFX_LIST = ["boom", "whoosh", "pop", "ding", "golpe", "sirena", "error", "dinero", "grillos", "latido",
            "suspenso", "campana", "toc", "risa", "fallo", "exito"]
