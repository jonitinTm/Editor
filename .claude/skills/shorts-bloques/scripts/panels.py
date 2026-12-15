#!/usr/bin/env python3
"""Formato "paneles" (motivación / comparación): varios personajes afrontan el mismo reto a la vez,
cada uno en su franja, con etiqueta de color. Ej.: "¿QUIÉN PUEDE LEVANTAR LA PUERTA?".

Uso: python3 panels.py guion_paneles.json salida.mp4 [--rapido] [--fotos carpeta]
"""
import argparse, json, math, os, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Rx, Ry, Rz, S, hexcol
from world import Character, pose_for, root_matrix, ACTION_FACE, rbox, cube, cyl, merge, FONT, FONT_SIGN
from particles import Emitter
import audio as A

PI = math.pi

ENV_PASILLO = dict(sun_dir=(0.25, 0.9, 0.45), sun_col=(1.0, 0.95, 0.86), amb_sky=(0.46, 0.48, 0.56),
                   amb_gnd=(0.2, 0.2, 0.22), sky_top=(0.05, 0.05, 0.07), sky_hor=(0.08, 0.08, 0.1),
                   cloud=(0.1, 0.1, 0.1), fog=0.0, night=0)

def crack_img(level):
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(7)
    cx, cy = 256, 300
    for i in range(int(level * 6)):
        a = rng.uniform(0, 2 * PI); x, y = cx, cy
        for j in range(5 + int(level * 2)):
            a += rng.uniform(-0.6, 0.6); L = rng.uniform(20, 45)
            nx, ny = x + math.cos(a) * L, y + math.sin(a) * L
            d.line([x, y, nx, ny], fill=(15, 15, 18, 255), width=int(9 - j))
            x, y = nx, ny
    if level >= 2:
        d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(20, 20, 24, 200))
    return im

def build_corridor(R, out):
    cube(R, out, T(0, -0.1, 0), (30, 0.2, 6), "#3a3d44", pat="baldosa", pp=(1.0, 0, 0), edge=0)
    cube(R, out, T(0, 3.0, -1.6), (30, 6, 0.3), "#5d626d", pat="baldosa", pp=(1.4, 0, 0), edge=0)
    cube(R, out, T(0, 4.1, 0), (30, 0.3, 6), "#2a2c31", edge=0)
    cube(R, out, T(0, 0.15, -1.4), (30, 0.3, 0.1), "#2f3238")
    for x in (-2.6, 0.2, 3.0):   # lámparas del techo
        rbox(R, out, T(x, 3.9, 0.0), (0.9, 0.08, 0.35), 0.02, "#fff6dc", emis=1.0)
    # pared de pinchos (izquierda)
    cube(R, out, T(-4.55, 2.0, 0), (0.3, 4.0, 2.4), "#2a2d33")
    for z in (-0.9, 0.9):
        cube(R, out, T(-4.3, 1.5, z), (0.2, 3.0, 0.16), "#c0392b", spec=0.5)
    for y in (0.55, 1.35, 2.15):
        cyl(R, out, T(-3.75, y, 0) @ Rz(-PI / 2), 0.2, 0.0, 1.0, "#d7dbe0", seg=14, spec=1.0, shin=80)
    # marco de la puerta (derecha)
    cube(R, out, T(3.95, 2.0, 0), (0.6, 4.0, 2.4), "#2a2d33")
    cube(R, out, T(3.3, 3.45, 0), (0.9, 1.1, 2.0), "#33363d")

def gate(R, out, x, h, crack_layer):
    M = T(x, 1.4 + h, 0)
    rbox(R, out, M, (0.42, 2.8, 1.4), 0.03, "#8b9099", tex=crack_layer, spec=0.7, shin=50, pat="tela")
    for y in (-1.0, 0.0, 1.0):
        rbox(R, out, M @ T(0, y, 0), (0.46, 0.12, 1.44), 0.02, "#5d626b", spec=0.6)

def lerp_keys(keys, t, field, default):
    """Interpola el valor 'field' entre fotogramas clave {t, field, en(duración de la transición)}."""
    val = default; last_t = 0.0; prev = default
    for k in keys:
        if field not in k: continue
        if t < k["t"]: break
        prev = val; val = k[field]; last_t = k["t"]; dur = k.get("en", 0.6)
        if t < k["t"] + dur:
            u = (t - k["t"]) / dur; u = u * u * (3 - 2 * u)
            return prev + (val - prev) * u
    return val

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guion"); ap.add_argument("salida")
    ap.add_argument("--rapido", action="store_true"); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--fotos", default=None)
    args = ap.parse_args()
    G = json.load(open(args.guion, encoding="utf-8"))
    W, H = (540, 960) if args.rapido else (1080, 1920)
    sc = W / 1080
    fps = args.fps
    panels = G["paneles"]; n = len(panels)
    top = int(300 * sc); bottom = int(150 * sc); gap = int(16 * sc)
    ph = (H - top - bottom - gap * (n - 1)) // n
    ph -= ph % 2
    R = Renderer(W, ph, samples=4 if not args.rapido else 2, shadow_size=1024)
    dur = float(G.get("duracion", 30))
    nframes = int(dur * fps)
    # ---- audio
    print("· Audio...", flush=True)
    nS = int((dur + 0.5) * A.SR)
    voice = np.zeros(nS); fx = np.zeros(nS)
    narr = G.get("narrador", {"voz": "es_MX-ald-medium", "velocidad": 1.0, "tono": 0.92})
    caps = []
    for ln in G.get("narracion", []):
        w = A.tts(ln["texto"], narr.get("voz", "es_MX-ald-medium"), narr.get("velocidad", 1.0), narr.get("tono", 0.92))
        A._place(voice, w, ln["t"])
        caps.append((ln["t"], ln["t"] + len(w) / A.SR, ln["texto"]))
    for p in panels:
        for k in p.get("guion", []):
            s = k.get("sfx")
            for name in (s if isinstance(s, list) else ([s] if s else [])):
                A._place(fx, A.sfx(name) * 0.5, k["t"])
    mus = G.get("musica", "epica")
    m = A.music(mus, nS / A.SR) if mus != "ninguna" else np.zeros(nS)
    m = np.pad(m, (0, max(0, nS - len(m))))[:nS]
    env = np.convolve(np.abs(voice), np.ones(11025) / 11025, mode="same")
    m = m * G.get("volumen_musica", 0.35) * (1 - 0.45 * np.clip(env / 0.15, 0, 1))
    tmpd = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_short"); os.makedirs(tmpd, exist_ok=True)
    wav = os.path.join(tmpd, "paneles.wav")
    mix = voice + fx + m
    A.write_wav(wav, mix / max(1.0, np.abs(mix).max() / 0.98))
    # ---- preparación
    chars = []
    for i, p in enumerate(panels):
        spec = dict(p.get("personaje", {}))
        col = p.get("color", "#f2b84b")
        spec.setdefault("color_camisa", col); spec.setdefault("pantalon", "#2b2e36"); spec.setdefault("pelo", "corto")
        chars.append(Character(f"p{i}", spec))
    crack_layers = [R.layer(("crack", lv), lambda lv=lv: crack_img(lv)) for lv in (0, 1, 2, 3)]
    static = defaultdict(list); build_corridor(R, static)
    fT = ImageFont.truetype(FONT_SIGN, int(74 * sc)); fL = ImageFont.truetype(FONT_SIGN, int(30 * sc))
    fS = ImageFont.truetype(FONT, int(40 * sc)); fC = ImageFont.truetype(FONT, int(64 * sc))
    # luces volumétricas falsas
    shafts = Image.new("RGBA", (W, ph), (0, 0, 0, 0)); sd = ImageDraw.Draw(shafts)
    for fx_ in (0.22, 0.5, 0.79):
        x = fx_ * W
        sd.polygon([(x - 0.03 * W, 0), (x + 0.03 * W, 0), (x + 0.11 * W, ph), (x - 0.11 * W, ph)], fill=(255, 245, 220, 11))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                           args.salida], stdin=subprocess.PIPE)
    st = [dict(x=p.get("x", 2.2), action="quieto", at0=0.0, expr=None, emitters=[], said=None, said_t=-9, broken=False,
               fx=None, fx_t=-9, done=set()) for p in panels]
    title = G.get("titulo", ["¿QUIÉN PUEDE", "LEVANTAR LA PUERTA?"])
    if isinstance(title, str): title = [title]
    t_start = time.time()
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)
    for fi in range(nframes):
        t = fi / fps
        frame = Image.new("RGB", (W, H), (8, 8, 14)); d = ImageDraw.Draw(frame)
        # título
        y = int(40 * sc)
        for i, line in enumerate(title):
            col = (255, 255, 255) if i == 0 else hexcol_255(G.get("color_titulo", "#ff9d2e"))
            d.text((W / 2, y), line, font=fT, fill=col, anchor="mt", stroke_width=int(3 * sc), stroke_fill=(0, 0, 0))
            y += int(88 * sc)
        for i, p in enumerate(panels):
            s = st[i]; ch = chars[i]
            for ki, k in enumerate(p.get("guion", [])):
                if t >= k["t"] and ki not in s["done"]:
                    s["done"].add(ki)
                    if "accion" in k: s["action"] = k["accion"]; s["at0"] = t
                    if "cara" in k: s["expr"] = k["cara"]
                    if "dice" in k: s["said"] = k["dice"]; s["said_t"] = t
                    if "fx" in k: s["fx"] = k["fx"]; s["fx_t"] = t
                    if k.get("romper"):
                        s["broken"] = True
                        s["emitters"].append(Emitter("escombros", t, [3.3, 0.0, 0.0], dur=0.1, seed=i))
                        s["emitters"].append(Emitter("polvo", t, [3.0, 0.2, 0.0], dur=0.3, n=14, seed=i, color="#9a9ea6"))
                    pt = k.get("particulas")
                    if pt:
                        s["emitters"].append(Emitter(pt, t, [s["x"] + 0.4, 1.6, 0.0], dur=0.6, seed=i + ki))
            keys = p.get("guion", [])
            x = lerp_keys(keys, t, "x", p.get("x", 2.2))
            gh = lerp_keys(keys, t, "puerta", 0.0)
            crack = int(lerp_keys(keys, t, "grieta", 0))
            zoom = lerp_keys(keys, t, "zoom", 1.0)
            fxc = lerp_keys(keys, t, "foco_x", 1.2); fyc = lerp_keys(keys, t, "foco_y", 1.6)
            out = defaultdict(list)
            if not s["broken"]:
                gate(R, out, 3.3, gh, crack_layers[min(3, crack)] if crack > 0 else -1)
            pose = pose_for(s["action"], t, t - s["at0"])
            expr = s["expr"] or ACTION_FACE.get(s["action"], "normal")
            ch.build(R, out, root_matrix(x, 0.0, PI / 2, pose), pose, expr, 0, t)
            s["emitters"] = [e for e in s["emitters"] if e.alive(t)]
            for e in s["emitters"]: e.build(R, out, t)
            dist = 6.6 / zoom
            cx = 0.4 + (fxc - 0.4) * (1 - 1 / zoom); cy = 1.6 + (fyc - 1.6) * (1 - 1 / zoom)
            eye = np.array([cx, cy + 0.15, dist]); tgt = np.array([cx, cy, 0.0])
            if s["fx"] == "temblor" and t - s["fx_t"] < 0.6:
                a = 0.12 * (1 - (t - s["fx_t"]) / 0.6)
                eye = eye + [math.sin(t * 70) * a, math.sin(t * 53) * a, 0]; tgt = tgt + [math.sin(t * 61) * a, 0, 0]
            img, _ = R.render(merge(static, out), eye, tgt, ENV_PASILLO, fov=28, t=t, shadow_center=(0, 0, 0), shadow_extent=7)
            img = img.convert("RGBA")
            img.alpha_composite(shafts)
            pd = ImageDraw.Draw(img)
            if s["fx"] == "rojo" and t - s["fx_t"] < 1.2:
                img.alpha_composite(Image.new("RGBA", img.size, (200, 0, 0, int(140 * (1 - (t - s["fx_t"]) / 1.2)))))
            if s["fx"] == "flash" and t - s["fx_t"] < 0.3:
                img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(220 * (1 - (t - s["fx_t"]) / 0.3)))))
            col = hexcol_255(p.get("color", "#f2b84b"))
            pd.ellipse([int(14 * sc), int(14 * sc), int(26 * sc), int(26 * sc)], fill=col)
            pd.text((int(34 * sc), int(8 * sc)), p.get("etiqueta", "").upper(), font=fL, fill=col)
            if s["said"] and t - s["said_t"] < 2.2:
                pd.text((W * 0.97, ph * 0.3), s["said"], font=fS, fill=col, anchor="rm", stroke_width=int(4 * sc),
                        stroke_fill=(0, 0, 0))
            frame.paste(img.convert("RGB"), (0, top + i * (ph + gap)))
        # narración / final
        for (a, b, txt) in caps:
            if a <= t <= b + 0.3:
                d.text((W / 2, H - bottom / 2), A.clean_text(txt), font=fC, fill=(255, 255, 255), anchor="mm",
                       stroke_width=int(6 * sc), stroke_fill=(0, 0, 0))
        if G.get("final") and t > dur - G.get("final_dur", 3.0):
            d.text((W * 0.95, H - bottom / 2), G["final"], font=fT, fill=(255, 255, 255), anchor="rm",
                   stroke_width=int(3 * sc), stroke_fill=(0, 0, 0))
        ff.stdin.write(frame.tobytes())
        if args.fotos and fi % (fps * 2) == 0:
            frame.resize((W // 2, H // 2)).save(os.path.join(args.fotos, f"p_{fi:05d}.jpg"), quality=85)
        if fi % (fps * 2) == 0:
            print(f"  fotograma {fi}/{nframes} ({time.time() - t_start:.0f}s)", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"✔ Listo: {args.salida}")

def hexcol_255(c):
    return tuple(int(round(v * 255)) for v in hexcol(c))

if __name__ == "__main__":
    main()
