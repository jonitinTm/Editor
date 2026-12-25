#!/usr/bin/env python3
"""Reel motivador «La forja» (estilo cinemático, escenario interior nocturno de escenarios.forja_noche).

Dos herreros con el mismo sueño. Arriba, «MAÑANA EMPIEZO»: sentado junto a la ventana haciendo planes,
arrugando papeles y mirando la luna. Abajo, «HOY»: golpe a golpe en el yunque. En la caída de la canción el
de HOY ocupa la pantalla: cada golpe al pulso con chispas, pasan las noches (la luna cruza la ventana) y la
repisa se llena de espadas. En el sprint, pantalla partida a toda velocidad. Al final levanta el martillo
con la repisa llena; la cámara viaja hasta el otro, que por fin se levanta: su rótulo cambia a «HOY EMPIEZO».

Vista lateral de escenario (como los vídeos de referencia), rótulos arriba a la izquierda con contador,
frases cortas al pulso y solo la canción.

Uso:
  python3 reel_forja.py guion.json salida.mp4 [--rapido] [--fotos carpeta] [--desde s --hasta s]
"""
import argparse, json, math, os, random, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Rx, Ry, Rz, S, inst, mesh_rbox
from world import merge
from render_short import Overlay
from escenarios import forja_noche, luna, espada_colgada, XA, XB, YUNQUE, REPISA, caja
from reel_ritmo import (ocluir, mezclar_poses, ss, lerp, stick_points, draw_stick2d, _pr, _add_glow, fx_2d, _text_img,
                        burst, pose_tallar)
from reel_minero import tag_img, con_alfa, aura, chispas_aura, onda, glitch, transicion, build_audio, gotas, pose_sentado

A_TAG = ("MAÑANA EMPIEZO", (150, 170, 205), (40, 48, 70))
B_TAG = ("HOY", (255, 150, 55), (120, 50, 8))
HOY_A = ("HOY EMPIEZO", (255, 214, 70), (120, 80, 10))
AX, AZ = XA - 0.1, -0.1                     # el que espera, sentado en el taburete
BX, BZ = 2.1, 0.0                           # el herrero, frente al yunque
IMP = 1.1                                    # ángulo del brazo en el impacto (cabeza del martillo sobre el yunque)
CONTACTO = np.array([BX + 1.26, 0.8, BZ - 0.18])
FOV = 40.0
FOV_MITAD = 38.0                             # cada mitad de la pantalla partida
FOV_PARTIDO = math.degrees(2 * math.atan(2 * math.tan(math.radians(FOV_MITAD) / 2)))

def bola_papel(R, out, p, seed, s=0.075):
    key = R.mesh(("papel",), lambda: mesh_rbox(1, 1, 1, 0.35, k=3))
    rr = random.Random(seed)
    out[key].append(inst(T(*p) @ Ry(rr.uniform(0, 6)) @ Rx(rr.uniform(0, 6)) @ S(s, s * 0.85, s), (0.9, 0.88, 0.82),
                         half=np.array([s, s, s]) / 2))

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
    SPRINT, FIN, VIAJE, LEVANTA, CAMBIO = 47, 55, 59, 61.5, 63

    # ---------------------------------------------------------------- línea de tiempo
    def golpes(b0, b1, cada):
        out = []; b = b0
        while b < b1 - 1e-6: out.append(beat(b)); b += cada
        return out
    HITS = golpes(2, D, 2.0) + golpes(D, SPRINT, 1.0) + golpes(SPRINT, FIN, 0.5)
    WL = {h: (0.6 if h < beat(D) else (0.38 if h < beat(SPRINT) else 0.24)) for h in HITS}
    t_fin = beat(FIN)
    def ultimo_golpe(t): return next((h for h in reversed(HITS) if h <= t), None)
    def n_espadas(t):
        bt = (t - B0) / P
        return 0 if bt < D + 3 else min(8, 1 + int((bt - D - 3) / 4.5))
    T_ESP = sorted(set(beat(D + 3 + 4.5 * k) for k in range(8)))
    # papeles arrugados del que espera: lanza uno cada 6 pulsos desde el pulso 6
    LANZA = [beat(b) for b in np.arange(6, FIN, 6.0)]
    rngp = random.Random(7)
    PAPELES = [dict(t=tl, p1=np.array([AX - rngp.uniform(0.7, 1.4), 0.06, rngp.uniform(-0.9, 0.3)]), seed=i)
               for i, tl in enumerate(LANZA)]
    def noche(t):
        bt = (t - B0) / P
        if bt < D: return 1
        return 365 if bt >= FIN else int(1 + 364 * ((bt - D) / (FIN - D)) ** 1.7)
    def luna_u(t):
        bt = (t - B0) / P
        if bt < D: return 0.15 + 0.25 * bt / D
        if bt >= FIN: return 0.85
        return 0.12 + 0.76 * (((bt - D) % 8) / 8)

    # ---------------------------------------------------------------- estados de los personajes
    def estado_A(t):
        bt = (t - B0) / P
        tl = next((p["t"] for p in PAPELES if 0 <= t - p["t"] + 0.5 < 0.9), None)
        if bt >= LEVANTA:                                              # por fin se levanta
            if bt < CAMBIO:                                           # de pie, mira la repisa del otro
                p = dict(sh_r=0.25, shz_r=0.12, el_r=0.3, sh_l=0.25, shz_l=0.12, el_l=0.3, head_x=-0.1,
                         head_y=0.05 * math.sin(t * 2))
            else:                                                      # coge el martillo y lo levanta
                a = t - beat(CAMBIO); k = ss(0.0, 0.4, a)
                p = dict(hold="martillo", sh_r=lerp(0.25, 3.0, k), shz_r=0.15 * k, el_r=lerp(0.3, 0.08, k),
                         sh_l=lerp(0.25, 0.9, k), el_l=lerp(0.3, 1.5, k), lean=-0.08 * k, head_x=-0.2 * k,
                         bob=0.04 * k * abs(math.sin(a * 4)))
            return (AX + 0.1, 0.0, math.pi / 2, p, "de_pie")
        if bt >= VIAJE: return (AX, 0.0, math.pi / 2 + 0.25, dict(pose_sentado(t), head_x=-0.55, head_y=-0.3, sh_r=0.6,
                                                                   el_r=0.4, sh_l=0.6, el_l=0.4), "mira")
        if tl is not None:                                             # arruga el papel y lo tira por detrás
            a = t - tl + 0.5
            k1 = ss(0.0, 0.35, a); k2 = ss(0.42, 0.55, a)
            p = dict(pose_sentado(t), sh_r=lerp(1.2, 2.7, k1) - 3.6 * k2, el_r=lerp(0.6, 1.6, k1) - 1.4 * k2,
                     sh_l=1.1 - 0.4 * k1, el_l=0.9, head_x=0.4 - 0.5 * k1, twist=-0.35 * k1 + 0.5 * k2)
            return (AX, 0.0, math.pi / 2, p, "lanza")
        if (bt % 12) > 8 and bt < VIAJE:                               # mira la luna y espera
            return (AX, 0.0, math.pi / 2, dict(pose_sentado(t), head_x=-0.6, sh_r=0.9, el_r=1.6, sh_l=0.7, el_l=0.6,
                                                head_y=0.1 * math.sin(t)), "luna")
        return (AX, 0.0, math.pi / 2, dict(pose_sentado(t), hold="lapiz", sh_r=1.3 + 0.07 * math.sin(t * 13),
                                            shy_r=0.12 * math.sin(t * 9), el_r=0.55, sh_l=1.15, el_l=0.85, head_x=0.45), "planea")
    cortes_A = [beat(LEVANTA), beat(VIAJE), beat(CAMBIO)] + [p["t"] - 0.5 for p in PAPELES] + [p["t"] + 0.4 for p in PAPELES]
    cortes_A += [beat(b) for b in range(8, int(VIAJE), 12)] + [beat(b) for b in range(12, int(VIAJE), 12)]
    estado_A = mezclar_poses(estado_A, cortes_A, 0.3)

    def estado_B(t):
        bt = (t - B0) / P
        if t >= t_fin:
            a = t - t_fin; k = ss(0.05, 0.45, a)
            p = dict(hold="martillo", sh_r=lerp(IMP, 3.05, k), shz_r=0.15 * k, el_r=lerp(0.1, 0.05, k), sh_l=lerp(0.8, 2.6, k),
                     shz_l=0.5 * k, el_l=0.2, lean=-0.1 * k, head_x=-0.25 * k, bob=0.05 * k * abs(math.sin(a * 4)))
            return (BX, 0.0, math.pi / 2 - 0.45 * k, p, "victoria")
        return (BX, 0.0, math.pi / 2, pose_tallar(t, HITS, WL, rest=0.85, imp=IMP), "forja")
    estado_B = mezclar_poses(estado_B, [t_fin], 0.2)

    # ---------------------------------------------------------------- planos
    # (pulso, modo, tipo): modo "split" (arriba A, abajo B) o "full"
    SHOTS = [(0, "split", "ambos"), (D, "full", "anchoB"), (D + 2, "full", "yunque"), (D + 4, "full", "contra"),
             (D + 6, "full", "repisa"), (D + 8, "full", "anchoA"), (D + 9, "full", "anchoB"), (D + 11, "full", "yunque"),
             (D + 13, "full", "contra"), (D + 15, "full", "repisa"), (D + 17, "full", "anchoA"), (D + 18, "full", "yunque"),
             (D + 20, "full", "anchoB"), (D + 22, "full", "contra"), (D + 24, "full", "repisa"), (D + 26, "full", "anchoA"),
             (D + 27, "full", "yunque"), (D + 29, "full", "anchoB"), (SPRINT, "split", "ambos"), (SPRINT + 2, "full", "yunque"),
             (SPRINT + 3, "split", "ambos"), (SPRINT + 5, "full", "contra"), (SPRINT + 6, "split", "ambos"),
             (FIN, "full", "victoria"), (VIAJE, "full", "viaje")]
    def plano(t):
        bt = (t - B0) / P
        idx = max(i for i, s in enumerate(SHOTS) if bt >= s[0]) if bt >= 0 else 0
        t0 = beat(SHOTS[idx][0]) if idx > 0 else 0.0
        t1 = beat(SHOTS[idx + 1][0]) if idx + 1 < len(SHOTS) else total
        return idx, SHOTS[idx], (t - t0) / max(1e-3, t1 - t0), t0

    def camara(t, tipo, u):
        dr = 0.25 * (u - 0.5)                                          # deriva lenta en cada plano
        if tipo == "anchoB": return np.array([2.75 + dr, 2.2, 8.0]), np.array([2.75 + dr, 2.1, 0.0]), FOV
        if tipo == "anchoA": return np.array([XA + 0.3 + dr, 2.0, 7.2]), np.array([XA + 0.3 + dr, 1.9, 0.0]), FOV
        if tipo == "yunque": return np.array([2.7 + dr * 0.6, 1.4, 5.3]), np.array([2.65, 1.2, -0.2]), FOV
        if tipo == "contra": return np.array([4.4, 0.45, 4.2]), np.array([2.6 + dr * 0.5, 1.45, -0.3]), 44.0
        if tipo == "repisa": return np.array([3.1 - dr, 2.6, 6.0]), np.array([3.0 - dr, 2.3, -1.5]), FOV
        if tipo == "victoria":
            a = t - t_fin; z = 7.6 - 1.2 * ss(0, 3.0, a)
            return np.array([2.6, 1.9 + 0.3 * ss(0, 3, a), z]), np.array([2.6, 2.25, 0.0]), FOV
        if tipo == "viaje":
            a = t - beat(VIAJE); k = ss(0.0, 2.2, a); x = lerp(2.8, XA + 0.3, k)
            return np.array([x, 2.0, 7.4 - 0.8 * ss(2.4, 6, a)]), np.array([x, 1.85, 0.0]), FOV
        raise ValueError(tipo)

    # ---------------------------------------------------------------- efectos en el mundo
    fx2 = [dict(tipo="chispas", t0=h, c=CONTACTO, n=8 if h < beat(D) else (14 if h < beat(SPRINT) else 20), seed=k)
           for k, h in enumerate(HITS)]
    for k, te in enumerate(T_ESP):
        fx2.append(dict(tipo="destellos", t0=te, c=np.array([REPISA[0] + 0.34 * k, REPISA[1] - 0.6, -2.0]), n=6, seed=60 + k,
                        life=0.9))
    fx2 += [dict(tipo="destellos", t0=t_fin + 0.05, c=np.array([REPISA[0] + 1.2, REPISA[1] - 0.6, -1.9]), n=26, seed=90,
                 life=4.0, gold=True),
            dict(tipo="chispas", t0=t_fin, c=CONTACTO + np.array([0, 0.3, 0]), n=50, seed=91)]

    # ---------------------------------------------------------------- render
    R = Renderer(W, H, samples=4 if not args.rapido else 2, shadow_size=2048 if not args.rapido else 1024, tex_size=1024,
                 max_layers=96)
    ov = Overlay(W, H)
    esc = forja_noche(R)
    haces_base = list(esc.haces)
    tmp = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_forja"); os.makedirs(tmp, exist_ok=True)
    wav = build_audio(g, [], [], 0, 0, total, tmp)
    t_a = args.desde; t_b = args.hasta or total
    nframes = int(round((t_b - t_a) * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-ss", f"{t_a:.3f}", "-i", wav, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18" if not args.rapido else "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", args.salida], stdin=subprocess.PIPE)
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)

    def aura_k(t):
        bt = (t - B0) / P
        if t >= t_fin: a = t - t_fin; return 0.55 + 0.6 * math.exp(-a * 1.5) + 0.08 * math.sin(a * 6)
        if bt < D: return 0.0
        pul = math.exp(-((bt % 1.0) * P) * 7)
        return 0.08 + 0.3 * ss(SPRINT - 2, SPRINT, bt) + 0.2 * pul

    def mundo(t):
        dyn = defaultdict(list)
        luna(R, dyn, esc, luna_u(t))
        for k in range(n_espadas(t)): espada_colgada(R, dyn, k)
        h = ultimo_golpe(t)                                            # barra al rojo sobre el yunque
        calor = 0.55 + 0.45 * (math.exp(-(t - h) * 3) if h is not None else 0)
        if t >= t_fin: calor = 1.0
        caja(R, dyn, (CONTACTO[0] - 0.02, 0.775, CONTACTO[2]), (0.62, 0.035, 0.07),
             ({"emis": 1.0, "edge": 0}, (1.0 * calor + 0.2, 0.42 * calor + 0.05, 0.08)))
        bt = (t - B0) / P
        for i, p in enumerate(PAPELES):                                # papeles arrugados: vuelan y se quedan en el suelo
            a = t - p["t"]
            if a < -0.02: continue
            p0 = np.array([AX + 0.15, 1.45, AZ])
            if a < 0.55:
                k = max(0.0, a) / 0.55
                pos = p0 + (p["p1"] - p0) * k + np.array([0, 1.1 * math.sin(k * math.pi), 0])
            else: pos = p["p1"]
            bola_papel(R, dyn, pos, p["seed"])
        if bt < VIAJE:                                                 # hoja de planos en la mesa
            caja(R, dyn, (XA + 0.7, 0.81, -0.35), (0.42, 0.006, 0.3), ({"emis": 0.0, "edge": 0}, (0.86, 0.82, 0.7)))
        return dyn

    def personaje(img, vp, fov, eye, t, quien, aura_on=True):
        st = estado_A(t) if quien == "A" else estado_B(t)
        x, y, yaw, pose, ex = st
        J, hold = stick_points(T(x, y, AZ if quien == "A" else BZ) @ Ry(yaw), pose)
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        if quien == "A":
            de_pie = ex == "de_pie"
            col = A_TAG[1] if not de_pie or t < beat(CAMBIO) else tuple(int(lerp(a, b, ss(0, 0.5, t - beat(CAMBIO))))
                                                                         for a, b in zip(A_TAG[1], HOY_A[1]))
            ink = A_TAG[2] if not (de_pie and t >= beat(CAMBIO)) else HOY_A[2]
        else:
            col = B_TAG[1] if t < t_fin else tuple(int(lerp(a, b, ss(0, 1, t - t_fin))) for a, b in zip(B_TAG[1], (255, 214, 70)))
            ink = B_TAG[2]
        draw_stick2d(capa, vp, eye, fov, J, hold, color=col, ink=ink)
        capa = ocluir(capa, R, vp, fov, J, hold)
        if quien == "B" and aura_on:
            k = aura_k(t); aura(img, capa, col, k, t, sc); chispas_aura(img, vp, x, y, col, k, t, 7)
            bt = (t - B0) / P
            if SPRINT <= bt < FIN:                                     # fantasmas de velocidad
                from reel_minero import con_alfa as _ca
                for kk, al in ((2, 0.2), (1, 0.35)):
                    x2, y2, yw2, p2, _ = estado_B(t - kk * 0.035)
                    J2, h2 = stick_points(T(x2, y2, BZ) @ Ry(yw2), p2)
                    g_ = Image.new("RGBA", img.size, (0, 0, 0, 0))
                    draw_stick2d(g_, vp, eye, fov, J2, h2, color=col, ink=col)
                    img.alpha_composite(_ca(g_, al))
                gotas(img, vp, J["cabeza"], t, beat(SPRINT), t_fin, 12)
        if quien == "A" and ex == "de_pie" and t >= beat(CAMBIO):
            k = 0.5 * ss(0, 0.6, t - beat(CAMBIO)); aura(img, capa, HOY_A[1], k, t, sc)
        img.alpha_composite(capa)

    def vista(t, dyn, eye, tgt, fov, partido=False):
        bt = (t - B0) / P
        if D <= bt < FIN: fov *= 1 - 0.025 * math.exp(-((bt % 1.0) * P) * 9)      # latido al pulso
        h = ultimo_golpe(t)
        if h is not None and t - h < 0.1 and bt >= D:
            eye = eye + np.array([math.sin(t * 90), math.sin(t * 70), 0]) * 0.03 * (1 - (t - h) / 0.1)
        env = esc.env(t)
        luces = list(env["luces"])
        if h is not None and t - h < 0.25:                             # destello del golpe
            k = 5.0 * math.exp(-(t - h) * 14)
            luces.append((tuple(CONTACTO + np.array([0, 0.15, 0.2])), (1.0 * k, 0.6 * k, 0.25 * k), 3.5))
        luces.append((tuple(CONTACTO + np.array([0, 0.1, 0.1])), (0.9, 0.35, 0.08), 1.6))   # barra al rojo
        if t >= t_fin: luces.append(((REPISA[0] + 1.2, REPISA[1] - 0.4, -1.4), (2.4, 1.8, 0.8), 5.0))
        env["luces"] = luces[:16]
        esc.haces = haces_base + ([((REPISA[0] + 1.2, 6.3, -1.2), (BX + 0.3, 0.0, 0.2), 0.3, 1.2, (255, 220, 150),
                                     int(55 * ss(0, 1, t - t_fin)))] if t >= t_fin else [])
        img, vp = R.render(merge(esc.fijo, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=np.array([tgt[0], 1.0, -0.8]),
                           shadow_extent=7, ao=1.0)
        img = esc.post(img.convert("RGBA"), vp, t, fov)
        fx_2d(img, vp, fov, t, fx2, "detras")
        if t >= t_fin:                                                 # espadas terminadas: brillo dorado
            arr = np.asarray(img.convert("RGB"), np.float32); foc = H / 2 / math.tan(math.radians(fov) / 2)
            for k in range(n_espadas(t)):
                q = _pr(vp, (REPISA[0] + 0.34 * k, REPISA[1] - 0.6, -2.05), W, H)
                if q: _add_glow(arr, q[0], q[1], 0.5 * foc / q[2], (255, 200, 90), 0.35 * ss(0, 1, t - t_fin - k * 0.08))
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        personaje(img, vp, fov, eye, t, "A")
        personaje(img, vp, fov, eye, t, "B")
        fx_2d(img, vp, fov, t, fx2, "delante")
        for hh in HITS:
            if 0 <= t - hh < 0.15 and hh >= beat(D):
                q = _pr(vp, CONTACTO, W, H)
                if q: burst(img, q[:2], t - hh, sc * (0.45 if hh < beat(SPRINT) else 0.6) * 6 / max(2.0, q[2]), seed=int(hh * 100))
        if t >= t_fin and t - t_fin < 0.16:
            q = _pr(vp, CONTACTO + np.array([0, 1.6, 0]), W, H)
            if q: burst(img, q[:2], t - t_fin, sc * 2.4, seed=4)
        for te in T_ESP:                                               # nueva espada en la repisa
            if 0 <= t - te < 0.5:
                k = T_ESP.index(te); q = _pr(vp, (REPISA[0] + 0.34 * k, REPISA[1] - 0.5, -2.0), W, H)
                if q: onda(img, q[:2], t - te, sc * 0.35 * 6 / max(2.0, q[2]))
        return img

    def rotulo(img, tag, n_txt, y0, age, sustituye=None):
        tg = tag_img(tag[0], int(58 * sc), tag[1], tag[2], max(4, int(7 * sc)))
        img.alpha_composite(con_alfa(tg, min(1.0, age * 6)), (int(44 * sc), int(y0)))
        if sustituye is not None:                                      # tachado del rótulo viejo
            old, k = sustituye
            d = ImageDraw.Draw(img); x0 = int(44 * sc); yy = int(y0 + tg.height * 0.55)
            d.line([(x0, yy), (x0 + old * k, yy)], fill=(255, 60, 60, 255), width=max(3, int(9 * sc)))
        if n_txt:
            im = _text_img([n_txt], int(38 * sc), max(3, int(6 * sc)))
            img.alpha_composite(con_alfa(im, min(1.0, age * 6)), (int(48 * sc), int(y0 + tg.height + 8 * sc)))

    def contador(img, n):
        tg = tag_img(f"NOCHE {n}", int(50 * sc), (255, 255, 255), (30, 26, 34), max(4, int(7 * sc)))
        d = ImageDraw.Draw(img); x0 = W - tg.width - int(44 * sc); y0 = int(H * 0.07)
        d.rounded_rectangle([x0 - 18 * sc, y0 - 12 * sc, x0 + tg.width + 18 * sc, y0 + tg.height + 10 * sc], radius=int(16 * sc),
                            fill=(28, 34, 70, 225), outline=(170, 190, 255, 255), width=max(2, int(3 * sc)))
        img.alpha_composite(tg, (x0, y0))

    t0w = time.time()
    for fi in range(nframes):
        t = t_a + fi / fps
        bt = (t - B0) / P
        dyn = mundo(t)
        idx, shot, u, tcut = plano(t)
        modo, tipo = shot[1], shot[2]
        n_pap = sum(1 for p in PAPELES if t >= p["t"] + 0.5)
        if modo == "split":
            fov = FOV_PARTIDO
            mitades = []
            for xc, z in ((XA + 0.35, 7.3), (XB + 0.35, 7.3)):
                eye = np.array([xc, 1.95, z]); tgt = np.array([xc, 1.95, 0.0])
                full = vista(t, dyn, eye, tgt, fov, partido=True)
                mitades.append(full.crop((0, H // 4, W, H // 4 + H // 2)))
            img = Image.new("RGBA", (W, H))
            img.paste(mitades[0], (0, 0)); img.paste(mitades[1], (0, H // 2))
            age = t - tcut
            rotulo(img, A_TAG, f"PLANES: {n_pap}", int(H * 0.035), age)
            rotulo(img, B_TAG, f"ESPADAS: {n_espadas(t)}", int(H * 0.535), age)
            d = ImageDraw.Draw(img)
            d.rectangle([0, H // 2 - int(5 * sc), W, H // 2 + int(5 * sc)], fill=(12, 12, 18, 255))
        else:
            eye, tgt, fov = camara(t, tipo, u)
            img = vista(t, dyn, eye, tgt, fov)
            age = t - tcut
            if tipo in ("anchoA",) or (tipo == "viaje" and t - beat(VIAJE) > 1.8):
                if bt >= CAMBIO:
                    a2 = t - beat(CAMBIO)
                    if a2 < 0.6:
                        rotulo(img, A_TAG, None, int(H * 0.1), 1.0, sustituye=(tag_img(A_TAG[0], int(58 * sc), A_TAG[1], A_TAG[2], 4).width, ss(0, 0.35, a2)))
                    else:
                        rotulo(img, HOY_A, None, int(H * 0.1), a2 - 0.6)
                else:
                    rotulo(img, A_TAG, f"PLANES: {n_pap}", int(H * 0.1), age if tipo == "anchoA" else t - beat(VIAJE) - 1.8)
            elif tipo != "viaje":
                rotulo(img, B_TAG, f"ESPADAS: {n_espadas(t)}", int(H * 0.1), age)
            if D <= bt < VIAJE: contador(img, noche(t))
        # momentos top
        for tm, dur, fl in [(beat(D), 0.5, 120), (beat(SPRINT), 0.45, 60), (t_fin, 0.7, 0)]:
            a_ = t - tm
            if 0 <= a_ < dur:
                ov.speed_lines(img, fi, a_)
                if fl and a_ < 0.2: img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(fl * (1 - a_ / 0.2)))))
        if 0 <= t - t_fin < 0.3:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 236, 190, int(210 * (1 - (t - t_fin) / 0.3)))))
        if 0 <= t - beat(CAMBIO) < 0.25:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 240, 200, int(150 * (1 - (t - beat(CAMBIO)) / 0.25)))))
        a_ = t - tcut                                                  # transición en cada corte
        tipos = ("whip", "zoom", "glitch", "flash")
        nxt = SHOTS[idx + 1][0] if idx + 1 < len(SHOTS) else None
        if nxt is not None and tipos[(idx + 1) % 4] == "whip" and -0.1 < t - beat(nxt) < 0:
            img = ov.whip(img, (1 + (t - beat(nxt)) / 0.1) ** 2, -1)
        if idx > 0 and a_ < 0.16 and tipo != "viaje":
            img = transicion(img, tipos[idx % 4], a_, ov)
        if D <= bt < FIN and (bt % 8.0) * P < 0.06:
            img = glitch(img, 0.45, int(bt))
        # frases al pulso
        fr = g.get("frases", [])
        for i, ph in enumerate(fr):
            t0 = beat(ph["b"]); t1 = beat(ph["hasta"]) if "hasta" in ph else (beat(fr[i + 1]["b"]) if i + 1 < len(fr) else total)
            if not (t0 <= t < t1): continue
            age = t - t0
            im = _text_img(ph["texto"].split(), int(ph.get("tam", 84) * sc), max(6, int(11 * sc)),
                           set(w.lower() for w in ph.get("resaltar", [])))
            if im.width > W * 0.92: im = im.resize((int(W * 0.92), int(im.height * W * 0.92 / im.width)), Image.BICUBIC)
            k = (1 + 0.22 * math.exp(-age * 16) * math.cos(age * 24)) if age < 0.4 else 1.0
            k *= min(1.0, 0.7 + age * 6)
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BICUBIC)
            y = 0.5 if modo == "split" else ph.get("y", 0.74)
            img.alpha_composite(con_alfa(im, min(1.0, age * 12) * min(1.0, (t1 - t) / 0.08)),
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
