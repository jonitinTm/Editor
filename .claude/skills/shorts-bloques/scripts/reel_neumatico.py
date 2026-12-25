#!/usr/bin/env python3
"""Reel motivador «El neumático» (estilo cinemático, nave industrial nocturna de escenarios.nave_noche).

Dos atletas, el mismo reto. «EXCUSAS» está sentado en su neumático mirando el móvil (se ríe, lo intenta una
vez, se le escapa y vuelve al móvil). «DISCIPLINA» voltea su neumático gigante por toda la nave: en la caída de
la canción cada volteo aterriza al pulso con polvo y temblor. Al final celebra con un salto; la cámara viaja
hasta el otro, que levanta la vista, guarda el móvil y voltea su neumático con un esfuerzo enorme: su rótulo
cambia a «SIN EXCUSAS» y la cámara se abre para ver los dos neumáticos juntos.

Personajes con palito.py + anim_neumatico.py (IK, movimientos exagerados). Solo la canción.

Uso:
  python3 reel_neumatico.py guion.json salida.mp4 [--rapido] [--fps n] [--fotos carpeta] [--desde s --hasta s]
"""
import argparse, json, math, os, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer
from world import merge
from render_short import Overlay
from escenarios import nave_noche
import modelos_ext as X
from reel_ritmo import ocluir, ss, lerp, _pr, _add_glow, fx_2d, _text_img, burst
from reel_minero import tag_img, con_alfa, onda, glitch, transicion, build_audio, gotas
import palito as PL
from anim_neumatico import Atleta, Excusas, matriz_neumatico, PASO, RN, x_final

A_TAG = ("EXCUSAS", (175, 180, 195), (50, 52, 64))
B_TAG = ("DISCIPLINA", (255, 150, 55), (120, 50, 8))
SIN = ("SIN EXCUSAS", (255, 214, 70), (120, 80, 10))
X0, XA, ZC = -10.0, 8.2, 0.0
FOV = 40.0
FOV_MITAD = 38.0
FOV_PARTIDO = math.degrees(2 * math.atan(2 * math.tan(math.radians(FOV_MITAD) / 2)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guion"); ap.add_argument("salida")
    ap.add_argument("--rapido", action="store_true"); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--fotos", default=None)
    ap.add_argument("--desde", type=float, default=0.0); ap.add_argument("--hasta", type=float, default=None)
    args = ap.parse_args()
    g = json.load(open(args.guion, encoding="utf-8"))
    P = float(g["periodo"]); B0 = float(g["primer_pulso"]); D = int(g["caida"])
    beat = lambda b: B0 + b * P
    total = float(g["duracion"]); fps = args.fps
    W, H = (540, 960) if args.rapido else (1080, 1920)
    sc = W / 1080
    SPRINT, FIN, VIAJE, ALERTA, CAMBIO = 47, 55, 57, 60, 66

    # ---------------------------------------------------------------- línea de tiempo
    LB = [6, 15, 21, 27, 33, 39, 44, 49, 55]                          # aterrizajes (pulsos)
    V = []
    for i, b in enumerate(LB):
        iv = (b - (LB[i - 1] if i else 0)) * P
        V.append((beat(b), 1.7 if i == 0 else min(1.6, 0.5 * iv)))              # volteos rápidos
    LAND = [l for l, _ in V]
    t_fin = beat(FIN)
    at = Atleta(X0, ZC, V, t_fin)
    ex = Excusas(XA, ZC, [beat(b) for b in (9, 22, 41)], beat(25.5), beat(ALERTA), beat(CAMBIO))
    def ultimo(t): return next((h for h in reversed(LAND) if h <= t), None)
    def vueltas(t): return sum(1 for l in LAND if t >= l)
    def dia(t):
        bt = (t - B0) / P
        if bt < D: return 1
        return 365 if bt >= FIN else int(1 + 364 * ((bt - D) / (FIN - D)) ** 1.7)
    def pantalla(t): return 1 + int(max(0.0, t) / total * 9)
    # cámara que sigue al atleta (avanza en cada volteo)
    cam_t = [0.0] + [l - f * 0.7 for l, f in V] + [V[-1][0] + 0.6]
    cam_x = [at.xc(0) - 0.6] + [at.xc(k) - 0.5 for k in range(len(V))] + [x_final(at.xc(len(V) - 1), 1.0) + 0.2]
    def cx(t): return float(np.interp(t, cam_t, cam_x))
    XF = x_final(at.xc(len(V) - 1), 1.0)

    # ---------------------------------------------------------------- planos
    SHOTS = [(0, "split", "ambos"), (D, "full", "anchoB"), (D + 3, "full", "contra"), (D + 6, "full", "cerca"),
             (D + 7, "full", "anchoA"), (D + 9, "full", "anchoB"), (D + 10.5, "full", "intento"), (D + 18, "full", "anchoB"),
             (D + 21, "full", "tres4"), (D + 24, "full", "cerca"), (D + 25.5, "full", "anchoA"), (D + 28, "full", "anchoB"),
             (SPRINT, "split", "ambos"), (SPRINT + 2.5, "full", "contra"), (SPRINT + 3.5, "split", "ambos"),
             (SPRINT + 6, "full", "tres4"), (FIN, "full", "victoria"), (VIAJE, "full", "viaje")]
    def plano(t):
        bt = (t - B0) / P
        idx = max(i for i, s in enumerate(SHOTS) if bt >= s[0]) if bt >= 0 else 0
        t0 = beat(SHOTS[idx][0]) if idx > 0 else 0.0
        t1 = beat(SHOTS[idx + 1][0]) if idx + 1 < len(SHOTS) else total
        return idx, SHOTS[idx], (t - t0) / max(1e-3, t1 - t0), t0

    def camara(t, tipo, u):
        dr = 0.25 * (u - 0.5); x = cx(t)
        if tipo == "anchoB": return np.array([x + dr, 2.0, 7.2]), np.array([x + dr, 1.45, 0.0]), FOV
        if tipo == "contra": return np.array([x + 2.6, 0.32, 3.2]), np.array([x + 0.2 + dr * 0.5, 1.0, -0.2]), 46.0
        if tipo == "cerca": return np.array([x + 2.4 + dr, 1.25, 3.4]), np.array([x + 0.3, 0.9, 0.0]), FOV       # 3/4 de frente
        if tipo == "tres4": return np.array([x - 1.8 + dr, 1.6, 4.2]), np.array([x + 0.4, 0.95, 0.0]), FOV      # 3/4 desde atrás
        if tipo == "anchoA": return np.array([XA + 0.5 + dr, 1.55, 5.4]), np.array([XA + 0.5 + dr, 1.0, 0.0]), FOV
        if tipo == "intento": return np.array([XA + 0.6 + dr * 0.6, 1.7, 6.4]), np.array([XA + 0.6, 1.05, 0.0]), FOV
        if tipo == "victoria":
            a = t - t_fin; z = 7.4 - 1.3 * ss(0, 3.0, a)
            return np.array([XF + 0.4, 1.7 + 0.2 * ss(0, 3, a), z]), np.array([XF + 0.4, 1.5, 0.0]), FOV
        if tipo == "viaje":
            a = t - beat(VIAJE); k = ss(0.0, 1.8, a); x = lerp(XF + 0.4, XA + 0.35, k)
            x = lerp(x, XA - 0.5, ss(beat(ALERTA) + 0.8, beat(CAMBIO) - 0.4, t))     # sigue su volteo
            z = 6.6
            y = 1.8
            if t > beat(CAMBIO) - 0.3:                                  # se abre para ver a los dos juntos
                k2 = ss(0, 0.8, t - beat(CAMBIO) + 0.3)
                x = lerp(x, (XF + XA) / 2 - 0.35, k2); z = lerp(z, 13.0, k2); y = lerp(y, 2.3, k2)
            return np.array([x, y, z]), np.array([x, 1.25, 0.0]), FOV
        raise ValueError(tipo)

    # ---------------------------------------------------------------- efectos
    fx2 = []
    for k, l in enumerate(LAND):
        c = np.array([at.xc(k) + PASO, 0.1, ZC])
        fx2.append(dict(tipo="polvo", t0=l, c=c, n=14 if l < beat(D) else 22, seed=k, r=1.3, life=1.4, col="#b9b2a6"))
    fx2 += [dict(tipo="polvo", t0=beat(CAMBIO), c=np.array([XA - PASO, 0.1, ZC]), n=26, seed=70, r=1.4, life=1.6, col="#b9b2a6"),
            dict(tipo="destellos", t0=t_fin + 0.05, c=np.array([XF + 0.2, 1.6, 0.3]), n=26, seed=90, life=3.0, gold=True),
            dict(tipo="destellos", t0=beat(CAMBIO) + 0.05, c=np.array([XA - 0.4, 1.4, 0.3]), n=26, seed=91, life=3.0, gold=True)]

    # ---------------------------------------------------------------- render
    R = Renderer(W, H, samples=4 if not args.rapido else 2, shadow_size=2048 if not args.rapido else 1024, tex_size=1024,
                 max_layers=96)
    ov = Overlay(W, H)
    esc = nave_noche(R, lamparas=(-10.0, -6.0, -2.0, 2.0, 6.0, 9.5))
    tmp = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_neumatico"); os.makedirs(tmp, exist_ok=True)
    wav = build_audio(g, [], [], 0, 0, total, tmp)
    t_a = args.desde; t_b = args.hasta or total
    nframes = int(round((t_b - t_a) * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-ss", f"{t_a:.3f}", "-i", wav, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18" if not args.rapido else "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", args.salida], stdin=subprocess.PIPE)
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)

    def mundo(t):
        dyn = defaultdict(list)
        xc, th = at.neumatico(t); X.poner(R, dyn, "old_tyre", matriz_neumatico(xc, ZC, 1.0, th))
        xa, tha, s = ex.neumatico(t); X.poner(R, dyn, "old_tyre", matriz_neumatico(xa, ZC, s, tha))
        return dyn

    def colores(t, quien):
        if quien == "A":
            k = ss(0, 0.5, t - beat(CAMBIO) + 0.3)
            return tuple(int(lerp(a, b, k)) for a, b in zip(A_TAG[1], SIN[1])), (A_TAG[2] if k < 0.5 else SIN[2])
        col = B_TAG[1] if t < t_fin else tuple(int(lerp(a, b, ss(0, 1, t - t_fin))) for a, b in zip(B_TAG[1], (255, 214, 70)))
        return col, B_TAG[2]

    def vista(t, dyn, eye, tgt, fov):
        bt = (t - B0) / P
        if D <= bt < FIN: fov *= 1 - 0.02 * math.exp(-((bt % 1.0) * P) * 9)       # latido al pulso
        h = ultimo(t)
        if h is not None and t - h < 0.18 and h >= beat(D):                        # temblor al aterrizar
            eye = eye + np.array([math.sin(t * 90), math.sin(t * 70), 0]) * 0.05 * (1 - (t - h) / 0.18)
        if beat(CAMBIO) <= t < beat(CAMBIO) + 0.18:
            eye = eye + np.array([math.sin(t * 90), math.sin(t * 70), 0]) * 0.05 * (1 - (t - beat(CAMBIO)) / 0.18)
        JA, itA, pant = ex.pose(t)
        JB, itB = at.pose(t)
        env = esc.env(t)
        luces = list(env["luces"])
        if pant is not None: luces.append((tuple(pant + np.array([0.1, 0.05, 0.15])), (0.35, 0.6, 1.2), 1.4))   # luz del móvil
        if t >= t_fin: luces.append(((XF + 0.2, 2.4, 1.0), (2.2, 1.7, 0.8), 4.0))
        if t >= beat(CAMBIO): luces.append(((XA - 0.4, 2.4, 1.0), (2.2 * ss(0, 0.5, t - beat(CAMBIO)), 1.7, 0.8), 4.0))
        env["luces"] = luces[:16]
        img, vp = R.render(merge(esc.fijo, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=np.array([tgt[0], 1.0, -0.5]),
                           shadow_extent=7, ao=1.0)
        img = esc.post(img.convert("RGBA"), vp, t, fov)
        fx_2d(img, vp, fov, t, fx2, "detras")
        for J, it, quien in ((JA, itA, "A"), (JB, itB, "B")):
            q = _pr(vp, J["pelvis"], W, H)
            if q is None or not (-0.5 * W < q[0] < 1.5 * W): continue
            col, ink = colores(t, quien)
            capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
            PL.dibujar(capa, vp, fov, J, it, col, ink)
            img.alpha_composite(ocluir(capa, R, vp, fov, J, None))
            if quien == "B" and SPRINT <= bt < FIN: gotas(img, vp, J["cabeza"], t, beat(SPRINT), t_fin, 12)
        if pant is not None:                                                         # brillo de la pantalla
            q = _pr(vp, pant, W, H)
            if q:
                arr = np.asarray(img.convert("RGB"), np.float32); foc = H / 2 / math.tan(math.radians(fov) / 2)
                _add_glow(arr, q[0], q[1], 0.22 * foc / q[2], (120, 190, 255), 0.5)
                img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        fx_2d(img, vp, fov, t, fx2, "delante")
        for k, l in enumerate(LAND):
            if 0 <= t - l < 0.15 and l >= beat(D):
                q = _pr(vp, (at.xc(k) + PASO, 0.2, ZC), W, H)
                if q: burst(img, q[:2], t - l, sc * 0.55 * 6 / max(2.0, q[2]), seed=k)
        if 0 <= t - beat(CAMBIO) < 0.16:
            q = _pr(vp, (XA - PASO, 0.3, ZC), W, H)
            if q: burst(img, q[:2], t - beat(CAMBIO), sc * 1.6, seed=5)
        if 0 <= t - t_fin < 0.16:
            q = _pr(vp, (XF, 1.8, 0.3), W, H)
            if q: burst(img, q[:2], t - t_fin, sc * 2.2, seed=4)
        return img

    def rotulo(img, tag, n_txt, y0, age, sustituye=None):
        tg = tag_img(tag[0], int(58 * sc), tag[1], tag[2], max(4, int(7 * sc)))
        img.alpha_composite(con_alfa(tg, min(1.0, age * 6)), (int(44 * sc), int(y0)))
        if sustituye is not None:
            old, k = sustituye
            d = ImageDraw.Draw(img); x0 = int(44 * sc); yy = int(y0 + tg.height * 0.55)
            d.line([(x0, yy), (x0 + old * k, yy)], fill=(255, 60, 60, 255), width=max(3, int(9 * sc)))
        if n_txt:
            im = _text_img([n_txt], int(38 * sc), max(3, int(6 * sc)))
            img.alpha_composite(con_alfa(im, min(1.0, age * 6)), (int(48 * sc), int(y0 + tg.height + 8 * sc)))

    def contador(img, n):
        tg = tag_img(f"DÍA {n}", int(50 * sc), (255, 255, 255), (30, 26, 34), max(4, int(7 * sc)))
        d = ImageDraw.Draw(img); x0 = W - tg.width - int(44 * sc); y0 = int(H * 0.07)
        d.rounded_rectangle([x0 - 18 * sc, y0 - 12 * sc, x0 + tg.width + 18 * sc, y0 + tg.height + 10 * sc], radius=int(16 * sc),
                            fill=(28, 34, 70, 225), outline=(170, 190, 255, 255), width=max(2, int(3 * sc)))
        img.alpha_composite(tg, (x0, y0))

    def rotulo_A(img, t, y0, age):
        tc = beat(CAMBIO) - 0.3
        if t >= tc:
            a2 = t - tc
            if a2 < 0.45:
                rotulo(img, A_TAG, None, y0, 1.0, sustituye=(tag_img(A_TAG[0], int(58 * sc), A_TAG[1], A_TAG[2], 4).width, ss(0, 0.3, a2)))
            else: rotulo(img, SIN, None, y0, a2 - 0.45)
        else: rotulo(img, A_TAG, f"PANTALLA: {pantalla(t)} h", y0, age)

    t0w = time.time()
    for fi in range(nframes):
        t = t_a + fi / fps
        bt = (t - B0) / P
        dyn = mundo(t)
        idx, shot, u, tcut = plano(t)
        modo, tipo = shot[1], shot[2]
        age = t - tcut
        if modo == "split":
            mitades = []
            for xcam in (XA + 0.5, cx(t)):
                eye = np.array([xcam, 1.75, 6.8]); tgt = np.array([xcam, 1.75, 0.0])
                full = vista(t, dyn, eye, tgt, FOV_PARTIDO)
                mitades.append(full.crop((0, H // 4, W, H // 4 + H // 2)))
            img = Image.new("RGBA", (W, H))
            img.paste(mitades[0], (0, 0)); img.paste(mitades[1], (0, H // 2))
            rotulo_A(img, t, int(H * 0.035), age)
            rotulo(img, B_TAG, f"VUELTAS: {vueltas(t)}", int(H * 0.535), age)
            ImageDraw.Draw(img).rectangle([0, H // 2 - int(5 * sc), W, H // 2 + int(5 * sc)], fill=(12, 12, 18, 255))
        else:
            eye, tgt, fov = camara(t, tipo, u)
            img = vista(t, dyn, eye, tgt, fov)
            if tipo in ("anchoA", "intento") or (tipo == "viaje" and t - beat(VIAJE) > 1.6):
                rotulo_A(img, t, int(H * 0.1), age if tipo != "viaje" else t - beat(VIAJE) - 1.6)
            elif tipo != "viaje":
                rotulo(img, B_TAG, f"VUELTAS: {vueltas(t)}", int(H * 0.1), age)
            if D <= bt < VIAJE: contador(img, dia(t))
        for tm, dur, fl in [(beat(D), 0.5, 120), (beat(SPRINT), 0.45, 60), (t_fin, 0.7, 0), (beat(CAMBIO), 0.6, 0)]:
            a_ = t - tm
            if 0 <= a_ < dur:
                ov.speed_lines(img, fi, a_)
                if fl and a_ < 0.2: img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(fl * (1 - a_ / 0.2)))))
        for tm in (t_fin, beat(CAMBIO)):
            if 0 <= t - tm < 0.3:
                img.alpha_composite(Image.new("RGBA", img.size, (255, 236, 190, int(190 * (1 - (t - tm) / 0.3)))))
        tipos = ("whip", "zoom", "glitch", "flash")
        nxt = SHOTS[idx + 1][0] if idx + 1 < len(SHOTS) else None
        if nxt is not None and tipos[(idx + 1) % 4] == "whip" and -0.1 < t - beat(nxt) < 0:
            img = ov.whip(img, (1 + (t - beat(nxt)) / 0.1) ** 2, -1)
        if idx > 0 and age < 0.16 and tipo != "viaje":
            img = transicion(img, tipos[idx % 4], age, ov)
        if D <= bt < FIN and (bt % 8.0) * P < 0.06:
            img = glitch(img, 0.45, int(bt))
        fr = g.get("frases", [])
        for i, ph in enumerate(fr):
            t0 = beat(ph["b"]); t1 = beat(ph["hasta"]) if "hasta" in ph else (beat(fr[i + 1]["b"]) if i + 1 < len(fr) else total)
            if not (t0 <= t < t1): continue
            a = t - t0
            im = _text_img(ph["texto"].split(), int(ph.get("tam", 84) * sc), max(6, int(11 * sc)),
                           set(w.lower() for w in ph.get("resaltar", [])))
            if im.width > W * 0.92: im = im.resize((int(W * 0.92), int(im.height * W * 0.92 / im.width)), Image.BICUBIC)
            k = (1 + 0.22 * math.exp(-a * 16) * math.cos(a * 24)) if a < 0.4 else 1.0
            k *= min(1.0, 0.7 + a * 6)
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BICUBIC)
            y = 0.5 if modo == "split" else ph.get("y", 0.74)
            img.alpha_composite(con_alfa(im, min(1.0, a * 12) * min(1.0, (t1 - t) / 0.08)),
                                (int((W - im.width) / 2), int(H * y - im.height / 2)))
        img = ov.grain(img, fi, 0.02)
        frame = img.convert("RGB")
        ff.stdin.write(frame.tobytes())
        if args.fotos and fi % int(fps * 0.5) == 0:
            frame.resize((W // 2, H // 2)).save(os.path.join(args.fotos, f"f_{t:05.2f}.jpg"), quality=80)
        if fi % (fps * 2) == 0:
            print(f"  {t:5.1f}s / {t_b:.1f}s  ({time.time() - t0w:.0f}s)", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"✔ Listo: {args.salida}  ({time.time() - t0w:.0f}s)")

if __name__ == "__main__":
    main()
