#!/usr/bin/env python3
"""Reel motivador SIN TEXTO (casi): «los dos mineros», en corte transversal de la tierra.

Dos palitos cavan a la vez, al ritmo de la música. Uno empieza a tope (dos golpes por pulso),
se cansa y lo deja a un palmo de una cueva llena de diamantes que el espectador ve desde el
principio. El otro cava despacio, un golpe por pulso, sin parar, y en el último golpe rompe
el techo de la cueva. Solo hay una frase, al final.

Uso:
  python3 reel_minero.py guion.json salida.mp4 [--rapido] [--fotos carpeta] [--desde s --hasta s]
"""
import argparse, json, math, os, random, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Rx, Ry, Rz, S
from world import ENVS, merge, cube, cyl, PI
from estudio import mesh_inst, mesh_lathe, mesh_rock, mesh_cipres, roca
from render_short import Overlay
from reel_ritmo import (ss, lerp, stick_points, draw_stick2d, _pr, _add_glow, fx_2d, _text_img, sfx_piedra,
                        pose_mazo)
import audio as A

# ----------------------------------------------------------------- medidas del corte
X0, X1 = -9.0, 9.0          # ancho del corte
YB = -17.0                  # fondo
ZF, ZB = 0.7, -1.5          # cara delantera / trasera del corte
SA, SB = -1.6, 1.6          # centro de cada pozo
HW = 0.8                    # medio ancho de un pozo
CX0, CX1, CY0, CY1 = -4.6, 4.6, -12.4, -9.9   # la cueva de diamantes
PASO = 0.25                 # tierra que quita cada golpe
# cada personaje: relleno y contorno del mismo color, más oscuro (se separa bien del fondo)
COLORES = {"A": ((255, 138, 61), (150, 52, 8)),       # el que empieza a tope: naranja
           "B": ((80, 200, 255), (14, 84, 150))}      # el constante: azul
TIERRA = dict(pat="tierra", spec=0.08)

def mesh_caja():
    """Caja unitaria con caras planas (normales sin suavizar: sin costuras entre piezas)."""
    v = []
    for ax in range(3):
        for sg in (-1, 1):
            n = [0, 0, 0]; n[ax] = sg
            u, w = [(1, 2), (0, 2), (0, 1)][ax]
            c = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0.0, 0.0, 0.0]; p[ax] = 0.5 * sg; p[u] = 0.5 * a; p[w] = 0.5 * b
                c.append(p + n + [(a + 1) / 2, (b + 1) / 2])
            for i in (0, 1, 2, 0, 2, 3):
                v.append(c[i])
    return np.array(v, "f4")

def caja(R, out, M, size, col, **kw):
    size = np.asarray(size, float)
    mesh_inst(R, out, "caja_plana", mesh_caja, M @ S(*size), col, size / 2, scl=size, **kw)

def gema():
    return mesh_lathe([(0.0, 0.0), (0.1, 0.06), (0.1, 0.42), (0.0, 0.58)], seg=6, flat=True)

# ----------------------------------------------------------------- escenario fijo
def build_fijo(R, rng):
    out = defaultdict(list)
    # fondo: prado, colinas, árboles
    cube(R, out, T(0, -0.06, -31), (140, 0.12, 59), "#6b9440", edge=0)
    for k in range(9):
        x = -40 + k * 10 + rng.uniform(-3, 3); z = -rng.uniform(28, 45); s_ = rng.uniform(7, 13)
        mesh_inst(R, out, ("colina", k % 3), lambda k=k: mesh_rock(300 + k % 3, 2, 0.12), T(x, -s_ * 0.35, z) @ S(s_, s_ * 0.6, s_),
                  "#557f37", (0.6, 0.6, 0.6), scl=(s_, s_ * 0.6, s_), spec=0.05)
    for k in range(22):
        x = rng.uniform(-16, 16); z = -rng.uniform(4, 20)
        if abs(x) < 6 and z > -6: continue
        s_ = rng.uniform(0.45, 0.8)
        if rng.random() < 0.5:
            mesh_inst(R, out, "cipres", mesh_cipres, T(x, 0, z) @ S(s_, s_, s_), "#2f5a2c", (0.5, 3, 0.5), scl=(s_, s_, s_),
                      spec=0.05)
        else:
            cyl(R, out, T(x, 0, z), 0.12 * s_ * 2, 0.09 * s_ * 2, 2.2 * s_, "#6b4a2c")
            mesh_inst(R, out, ("copa", k % 3), lambda k=k: mesh_rock(500 + k % 3, 2, 0.2, (1, 0.85, 1)),
                      T(x, 2.9 * s_, z) @ S(1.6 * s_, 1.6 * s_, 1.6 * s_), "#3f7a34", (0.6, 0.6, 0.6),
                      scl=(1.6 * s_,) * 3, spec=0.05)
    # objetos de superficie: carretilla, cubos, cartel
    cube(R, out, T(5.6, 0.45, -0.6) @ Rz(0.05), (1.2, 0.35, 0.7), "#7a5634", edge=0)
    cyl(R, out, T(6.2, 0.22, -0.6) @ Rx(PI / 2) @ T(0, -0.05, 0), 0.22, 0.22, 0.1, "#3d3a3a")
    for x in (-6.0, 6.8):
        mesh_inst(R, out, ("cubo",), lambda: mesh_lathe([(0.14, 0), (0.2, 0.36), (0.18, 0.36), (0.12, 0.02), (0.0, 0.02)], seg=16),
                  T(x, 0, -0.3), "#8a8f99", (0.2, 0.2, 0.2), spec=0.6)
    # raíces, rocas, huesos y gemas sueltas en la tierra (asoman por la cara del corte)
    for k in range(9):
        x = rng.uniform(X0 + 0.5, X1 - 0.5)
        if any(abs(x - c) < HW + 0.3 for c in (SA, SB)): continue
        y = 0
        for j in range(3):
            l = rng.uniform(0.5, 1.1); ang = rng.uniform(-0.6, 0.6)
            cyl(R, out, T(x, y, ZF - 0.02) @ Rz(PI + ang), 0.045 * (1 - j * 0.3), 0.03 * (1 - j * 0.3), l, "#5b3b22")
            x += math.sin(ang) * l; y -= math.cos(ang) * l
    piedras = []
    while len(piedras) < 34:
        x = rng.uniform(X0 + 0.4, X1 - 0.4); y = rng.uniform(YB + 0.5, -0.6)
        if any(abs(x - c) < HW + 0.35 for c in (SA, SB)) and y > -11: continue
        if CX0 - 0.3 < x < CX1 + 0.3 and CY0 - 0.3 < y < CY1 + 0.4: continue
        s_ = rng.uniform(0.18, 0.5)
        col = "#8d857b" if y > -5 else "#6d6874"
        roca(R, out, T(x, y, ZF - s_ * 0.25) @ Ry(rng.uniform(0, 6)), s_, col, seed=len(piedras), pat="piedra",
             col2="#5d5650", pp=(3.0, 0, 0), spec=0.2)
        piedras.append((x, y))
    for (x, y, rz) in ((-5.6, -4.2, 0.4), (4.2, -6.8, -0.9), (-3.2, -14.6, 0.2)):        # huesos enterrados
        M = T(x, y, ZF - 0.06) @ Rz(rz)
        cyl(R, out, M @ Rz(PI / 2) @ T(0, -0.35, 0), 0.06, 0.06, 0.7, "#e8e0cc")
        for sx in (-0.37, 0.37):
            for sy in (-0.06, 0.06):
                mesh_inst(R, out, "bola", lambda: mesh_lathe([(0, -0.1), (0.07, -0.07), (0.1, 0), (0.07, 0.07), (0, 0.1)], seg=12),
                          M @ T(sx, sy, 0), "#e8e0cc", (0.1, 0.1, 0.1))
    gemas = []
    # la cueva: estalactitas, diamantes, oro
    for k in range(13):
        x = rng.uniform(CX0 + 0.3, CX1 - 0.3)
        if abs(x - SB) < HW + 0.3: continue
        h = rng.uniform(0.25, 0.7)
        mesh_inst(R, out, ("estal",), lambda: mesh_lathe([(0.0, 0.0), (0.06, 0.4), (0.14, 0.9), (0.0, 0.92)], seg=8, flat=True),
                  T(x, CY1 + 0.02, rng.uniform(-0.6, 0.2)) @ Rx(PI) @ S(h, h, h), "#5a5262", (0.15, 0.5, 0.15),
                  scl=(h, h, h), pat="piedra", col2="#433c4a", pp=(3, 0, 0))
    for k, x in enumerate((-4.0, -3.0, -2.0, -0.7, 0.4, 2.7, 3.6)):
        n = rng.randint(3, 5)
        for j in range(n):
            s_ = rng.uniform(0.7, 1.5); a = rng.uniform(-0.7, 0.7)
            M = T(x + rng.uniform(-0.25, 0.25), CY0, rng.uniform(-0.6, 0.3)) @ Rz(a) @ Rx(rng.uniform(-0.4, 0.4)) @ S(s_, s_, s_)
            col = ("#7fe9ff", "#b28bff", "#7fffc4")[k % 3] if k != 3 else "#ff7fa8"
            mesh_inst(R, out, "gema", gema, M, col, (0.1, 0.3, 0.1), scl=(s_,) * 3, emis=0.55, spec=2.2, shin=90)
        gemas.append((x, CY0 + 0.4, 0.0, ("#7fe9ff", "#b28bff", "#7fffc4")[k % 3] if k != 3 else "#ff7fa8"))
    for k in range(7):                      # gemas en las paredes de la cueva
        x = rng.choice([CX0 + 0.05, CX1 - 0.05]); y = rng.uniform(CY0 + 0.4, CY1 - 0.4)
        s_ = rng.uniform(0.6, 1.0)
        mesh_inst(R, out, "gema", gema, T(x, y, rng.uniform(-0.6, 0.3)) @ Rz(-PI / 2 if x < 0 else PI / 2) @ S(s_, s_, s_),
                  "#7fe9ff", (0.1, 0.3, 0.1), scl=(s_,) * 3, emis=0.55, spec=2.2, shin=90)
        gemas.append((x + (0.2 if x < 0 else -0.2), y, 0.0, "#7fe9ff"))
    for k in range(10):
        x = rng.uniform(CX0 + 0.4, CX1 - 0.4); s_ = rng.uniform(0.12, 0.22)
        roca(R, out, T(x, CY0 + s_ * 0.3, rng.uniform(-0.4, 0.4)), s_, "#f2c14a", seed=k, spec=1.8, shin=60, emis=0.15)
    for k in range(5):                      # gemas sueltas en capas profundas
        x = rng.uniform(X0 + 1, X1 - 1); y = rng.uniform(-16, -13)
        mesh_inst(R, out, "gema", gema, T(x, y, ZF - 0.05) @ Rz(rng.uniform(0, 6)) @ S(0.6, 0.6, 0.6), "#7fe9ff",
                  (0.1, 0.3, 0.1), scl=(0.6,) * 3, emis=0.4, spec=2.0, shin=90)
    return out, gemas

# ----------------------------------------------------------------- tierra con pozos (cambia en cada golpe)
def build_tierra(R, out, dA, dB, roto):
    xs = sorted({X0, CX0, SA - HW, SA + HW, SB - HW, SB + HW, CX1, X1})
    for xa, xb in zip(xs[:-1], xs[1:]):
        xm = (xa + xb) / 2
        holes = []
        if SA - HW <= xm <= SA + HW: holes.append((-dA, 1.0))
        if SB - HW <= xm <= SB + HW: holes.append((-dB if not roto else CY1 - 0.01, 1.0))
        if CX0 <= xm <= CX1: holes.append((CY0, CY1))
        holes.sort()
        y = YB; sol = []
        for h0, h1 in holes:
            if h0 > y: sol.append((y, h0))
            y = max(y, h1)
        if y < 0: sol.append((y, 0.0))
        for y0, y1 in sol:
            caja(R, out, T(xm, (y0 + y1) / 2, (ZF + ZB) / 2), (xb - xa + 0.002, y1 - y0, ZF - ZB), (0.5, 0.5, 0.5), **TIERRA)
            if y1 == 0.0:                   # césped
                caja(R, out, T(xm, 0.03, (ZF + ZB) / 2 + 0.01), (xb - xa + 0.002, 0.2, ZF - ZB + 0.02), "#6f9a3c", spec=0.05)
        for h0, h1 in holes:                # pared del fondo del hueco, más oscura
            h1 = min(h1, 0.0)
            if h1 > h0:
                caja(R, out, T(xm, (h0 + h1) / 2, ZB + 0.4), (xb - xa + 0.002, h1 - h0, 0.8), (0.3, 0.3, 0.33), **TIERRA)

def volar(R, out, p, t, suelo, G=17.0):
    """Terrón o piedra en vuelo balístico que cae sobre 'suelo'."""
    a = t - p["t"]
    if a < 0: return
    vy = p["v"][1]; y0 = p["c"][1] - suelo
    tl = (vy + math.sqrt(vy * vy + 2 * G * max(0.0, y0))) / G
    aa = min(a, tl)
    pos = p["c"] + p["v"] * aa + np.array([0, -0.5 * G * aa * aa, 0])
    if a > tl: pos[1] = suelo + p["s"] * 0.3
    roca(R, out, T(*pos) @ Rx(p["rot"][0] * aa) @ Rz(p["rot"][1] * aa), p["s"], p.get("col", (0.5, 0.5, 0.5)),
         seed=p["seed"], **p.get("kw", TIERRA))

# ----------------------------------------------------------------- poses
def pose_cansado(t):
    br = math.sin(t * 7) * 0.05
    return dict(hold="pico", lean=0.75 + br, sh_r=0.75, el_r=0.15, sh_l=0.8, el_l=0.15, hip_l=0.55, hip_r=0.5,
                knee_l=0.75, knee_r=0.7, bob=-0.16 + br * 0.5, head_x=0.35)

def pose_suelta(a):
    k = ss(0, 0.25, a)
    return dict(hold="pico" if a < 0.2 else None, sh_r=lerp(0.8, 0.35, k), shz_r=0.7 * k, el_r=0.9 * k,
                sh_l=0.35 * k, shz_l=0.7 * k, el_l=0.9 * k, lean=lerp(0.6, -0.05, k), head_x=lerp(0.3, -0.45, ss(0.5, 1.2, a)),
                hip_l=0.1, hip_r=0.1, knee_l=0.2, knee_r=0.2)

def pose_trepar(t):
    s_ = math.sin(t * 11)
    return dict(sh_r=2.9 + 0.35 * s_, el_r=0.5 - 0.3 * s_, sh_l=2.9 - 0.35 * s_, el_l=0.5 + 0.3 * s_,
                hip_l=0.9 + 0.5 * s_, knee_l=1.2 + 0.4 * s_, hip_r=0.9 - 0.5 * s_, knee_r=1.2 - 0.4 * s_, lean=-0.1)

def pose_sentado(t):
    return dict(hip_l=1.55, hip_r=1.45, knee_l=1.75, knee_r=1.6, bob=-0.47, lean=0.35, sh_l=1.0, el_l=0.6,
                sh_r=1.0, el_r=0.6, head_x=0.55 + 0.04 * math.sin(t * 1.3))

def pose_ansioso(t):
    k = abs(math.sin(t * 6))
    return dict(hold="pico", sh_r=1.3, el_r=0.6, sh_l=1.0, el_l=0.9, bob=0.08 * k, knee_l=0.3, knee_r=0.3,
                hip_l=0.2, hip_r=0.2, lean=0.12)

def pose_calma():
    return dict(hold="pico", sh_r=0.35, el_r=0.2, sh_l=0.2, el_l=0.2, lean=0.02)

def pose_victoria(a):
    k = ss(0.1, 0.5, a)
    return dict(hold="pico", sh_r=lerp(1.0, 3.0, k), shz_r=0.25 * k, el_r=0.1, sh_l=lerp(0.6, 2.8, k), shz_l=0.45 * k,
                el_l=0.15, bob=0.12 * k * abs(math.sin(a * 5)), lean=-0.08 * k, head_x=-0.2 * k)

def pose_caer(a):
    return dict(hold="pico", sh_r=2.6, shz_r=0.6, sh_l=2.4, shz_l=0.8, el_r=0.3, el_l=0.3, hip_l=0.6, hip_r=0.2,
                knee_l=1.0, knee_r=0.6, lean=-0.1)

# ----------------------------------------------------------------- audio
def build_audio(g, hitsA, hitsB, t_rompe, t_suelta, total, tmp):
    n = int((total + 1.0) * A.SR); fx = np.zeros(n)
    for i, h in enumerate(hitsA):
        A._place(fx, sfx_piedra(False, i) * 0.45, h)
    for i, h in enumerate(hitsB):
        A._place(fx, sfx_piedra(i % 4 == 0, 100 + i) * 0.85, h)
        A._place(fx, A.sfx("whoosh")[: int(A.SR * 0.3)] * 0.12, h - 0.26)
    A._place(fx, sfx_piedra(True, 999) * 1.2, t_rompe)
    A._place(fx, A.sfx("exito") * 0.4, t_rompe + 0.15)
    A._place(fx, A.sfx("ding") * 0.3, t_rompe + 0.6)
    A._place(fx, A.sfx("toc")[: int(A.SR * 0.12)] * 0.5, t_suelta + 0.3)
    fx_path = os.path.join(tmp, "sfx.wav"); A.write_wav(fx_path, fx * float(g.get("volumen_efectos", 0.8)))
    out = os.path.join(tmp, "mezcla.wav")
    mus = g.get("musica")
    if mus and os.path.exists(mus):
        fade = float(g.get("fundido", 1.6)); vol = float(g.get("volumen_musica", 0.9))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{float(g.get('musica_desde', 0)):.3f}", "-t", f"{total:.3f}",
                        "-i", mus, "-i", fx_path, "-filter_complex",
                        f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={vol},"
                        f"afade=t=out:st={total - fade:.3f}:d={fade:.3f}[m];"
                        f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo[f];"
                        f"[m][f]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[o]", "-map", "[o]", out],
                       check=True)
    else:
        A.write_wav(out, fx)
    return out

# ----------------------------------------------------------------- principal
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
    # --- golpes
    hitsA = [beat(D + 0.5 * k) for k in range(32)] + [beat(D + 16 + k) for k in (0, 1, 2, 4, 6, 8)]
    wl = {h: 0.78 * P / 2 for h in hitsA[:32]}
    for h in hitsA[32:]: wl[h] = 0.85 * P
    wl[hitsA[-1]] = 1.6 * P
    wl[hitsA[0]] = 2.0 * P
    hitsB = [beat(D + k) for k in range(40)]
    t_rompe = beat(D + 40)
    hitsB_all = hitsB + [t_rompe]
    wlB = {h: 0.8 * P for h in hitsB_all}; wlB[hitsB[0]] = 2.0 * P; wlB[t_rompe] = 1.4 * P
    t_cansa = beat(D + 24); t_suelta = beat(D + 26); t_trepa0 = beat(D + 28); t_trepa1 = beat(D + 32)

    def depth(hits, t, maxd):
        d = 0.0
        for h in hits:
            if t >= h: d += PASO * ss(0, 0.12, t - h)
        return min(d, maxd)
    dA = lambda t: depth(hitsA, t, 9.5)
    dB = lambda t: depth(hitsB, t, 9.8)
    roto = lambda t: t >= t_rompe

    def estado_A(t):
        """(x, y, yaw, pose)"""
        if t < beat(D - 2):
            return SA - 0.25, 0.0, PI / 2, pose_ansioso(t)
        if t < t_cansa + 0.3:
            p = pose_mazo(t, hitsA, wl); p["hold"] = "pico"
            if t > beat(D + 16): p["lean"] = p.get("lean", 0) + 0.12; p["head_x"] = 0.3
            return SA - 0.25, -dA(t), PI / 2, p
        if t < t_suelta:
            return SA - 0.25, -dA(t), PI / 2, pose_cansado(t)
        if t < t_trepa0:
            return SA - 0.25, -dA(t), PI / 2, pose_suelta(t - t_suelta)
        if t < t_trepa1:
            k = (t - t_trepa0) / (t_trepa1 - t_trepa0)
            y = lerp(-dA(t), 0.15, ss(0, 1, k) * 0.15 + k * 0.85)
            return SA + 0.45 - 0.22, y - 0.4, PI / 2, pose_trepar(t)
        return SA - 2.15, 0.0, PI / 2 + 0.25, pose_sentado(t)

    def estado_B(t):
        if t < beat(D - 2):
            return SB - 0.25, 0.0, PI / 2, pose_calma()
        if t < t_rompe + 0.02:
            p = pose_mazo(t, hitsB_all, wlB); p["hold"] = "pico"
            return SB - 0.25, -dB(t), PI / 2, p
        a = t - t_rompe
        tf = math.sqrt(2 * (abs(CY0) - 9.8) / 17)
        if a < tf:
            return SB - 0.25, -9.8 - 0.5 * 17 * a * a, PI / 2, pose_caer(a)
        b = a - tf
        if b < 0.35:
            k = math.sin(b / 0.35 * PI)
            return SB - 0.25, CY0, PI / 2, dict(hold="pico", hip_l=0.9 * k, hip_r=0.9 * k, knee_l=1.5 * k, knee_r=1.5 * k,
                                                 bob=-0.3 * k, lean=0.3 * k, sh_r=1.0, sh_l=0.8)
        return SB - 0.25, CY0, PI / 2 - 0.6 * ss(0, 0.6, b), pose_victoria(b - 0.35)

    # --- cámara
    FOV = 40.0
    def camara(t):
        b = (t - B0) / P
        tx, ty, d = 0.0, 0.0, 12.0
        if b < 13:
            k = ss(0.5, 12.5, b)
            tx = lerp(-0.6, 0.1, k); ty = lerp(CY0 + 1.0, 0.8, k); d = lerp(6.2, 11.5, k)
        elif b < D:
            tx, ty, d = 0.1, 0.8, 11.5
        elif b < D + 24:
            a_, b_ = dA(t), dB(t)
            ty = -(a_ + b_) / 2 + 0.9; d = max(12.0, (abs(a_ - b_) + 4.2) / (2 * math.tan(math.radians(FOV / 2))))
            tx = 0.1
        elif b < D + 28:
            k = ss(D + 24, D + 24.6, b)
            tx, ty, d = -1.1, lerp(-dA(t) - 0.2, -10.4, k), lerp(8.5, 7.2, k)
        elif b < D + 32:
            ya = estado_A(t)[1]
            tx, ty, d = -1.0, max(-10.4, min(0.8, ya + 0.9)), 8.5
        elif b < D + 40:
            ty = -dB(t) - 0.6; tx = 0.2; d = 11.0
        else:
            a = t - t_rompe
            k = ss(1.3, 3.8, a)
            tx = lerp(0.6, 0.0, k); ty = lerp(lerp(-10.6, -11.0, ss(0, 0.6, a)), -5.7, k); d = lerp(9.5, 22.5, k)
        tgt = np.array([tx, ty, 0.0])
        eye = tgt + np.array([0.0, 0.12 * d, d])
        return eye, tgt, FOV

    # --- terrones y partículas
    rng = random.Random(7)
    terrones = []                         # (dict, pozo)
    fx2 = []
    for i, h in enumerate(hitsA):
        c = np.array([SA + 0.55, 0.0, 0.25])
        for j in range(2):
            terrones.append((dict(t=h, c=c.copy(), v=np.array([rng.uniform(-2.5, -0.5), rng.uniform(2.5, 4.5), rng.uniform(-0.3, 0.8)]),
                                  s=rng.uniform(0.07, 0.12), rot=(rng.uniform(-9, 9), rng.uniform(-9, 9)), seed=i * 3 + j), "A"))
        fx2.append(dict(tipo="polvo", t0=h, c=c, n=6, seed=i, col="#9a7350", life=0.7, r=0.45, pozo="A"))
    for i, h in enumerate(hitsB_all):
        c = np.array([SB + 0.55, 0.0, 0.25])
        for j in range(3):
            terrones.append((dict(t=h, c=c.copy(), v=np.array([rng.uniform(-2.8, -0.6), rng.uniform(2.8, 5.0), rng.uniform(-0.3, 0.8)]),
                                  s=rng.uniform(0.08, 0.14), rot=(rng.uniform(-9, 9), rng.uniform(-9, 9)), seed=100 + i * 3 + j), "B"))
        fx2.append(dict(tipo="polvo", t0=h, c=c, n=9, seed=200 + i, col="#9a7350", life=0.9, r=0.6, pozo="B"))
        if i % 4 == 3: fx2.append(dict(tipo="chispas", t0=h, c=c, n=10, seed=300 + i, pozo="B"))
    # derrumbe del techo de la cueva
    for j in range(16):
        terrones.append((dict(t=t_rompe + rng.uniform(0, 0.15), c=np.array([SB + rng.uniform(-0.7, 0.7), CY1 - 0.1, rng.uniform(-0.5, 0.4)]),
                              v=np.array([rng.uniform(-1.5, 1.5), rng.uniform(-1, 1.5), rng.uniform(-0.5, 0.6)]),
                              s=rng.uniform(0.12, 0.28), rot=(rng.uniform(-6, 6), rng.uniform(-6, 6)), seed=900 + j), "C"))
    fx2.append(dict(tipo="polvo", t0=t_rompe, c=np.array([SB, CY1 - 0.3, 0.3]), n=26, seed=77, col="#a08060", life=1.6, r=1.3))
    fx2.append(dict(tipo="chispas", t0=t_rompe, c=np.array([SB, CY1 - 0.2, 0.3]), n=40, seed=78))
    for k, x in enumerate((-4.0, -3.0, -2.0, -0.7, 0.4, 2.7, 3.6)):
        fx2.append(dict(tipo="destellos", t0=0.0, c=np.array([x, CY0 + 0.6, 0.3]), n=4, seed=500 + k, life=99))
    fx2.append(dict(tipo="destellos", t0=t_rompe + 0.1, c=np.array([SB, CY0 + 1.0, 0.3]), n=26, seed=600, life=99, gold=True))

    # --- render
    R = Renderer(W, H, samples=4 if not args.rapido else 2, shadow_size=2048 if not args.rapido else 1024)
    ov = Overlay(W, H)
    fijo, gemas = build_fijo(R, random.Random(11))
    env = dict(ENVS["tarde"]); env.update(fog=0.0, sun_dir=(-0.45, 0.6, 0.66), sun_col=(0.95, 0.72, 0.52), fill=0.3, amb_gnd=(0.24, 0.2, 0.18))
    tmp = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_minero"); os.makedirs(tmp, exist_ok=True)
    wav = build_audio(g, hitsA, hitsB, t_rompe, t_suelta, total, tmp)
    t_a = args.desde; t_b = args.hasta or total
    nframes = int(round((t_b - t_a) * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-ss", f"{t_a:.3f}", "-i", wav, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18" if not args.rapido else "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", args.salida], stdin=subprocess.PIPE)
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)
    cortes = [beat(D), beat(D + 24), beat(D + 32)]
    t0w = time.time()
    for fi in range(nframes):
        t = t_a + fi / fps
        da, db, rt = dA(t), dB(t), roto(t)
        dyn = defaultdict(list)
        build_tierra(R, dyn, da, db, rt)
        # montones de tierra junto a cada pozo (crecen con lo cavado)
        for x, d_ in ((SA - HW - 1.1, da), (SB + HW + 1.1, db + (2.0 if rt else 0))):
            s_ = 0.3 + 0.13 * d_
            mesh_inst(R, dyn, ("monton",), lambda: mesh_rock(77, 2, 0.15, (1, 0.45, 0.8)), T(x, 0.0, -0.3) @ S(s_, s_, s_),
                      (0.5, 0.5, 0.5), (0.6, 0.6, 0.6), scl=(s_,) * 3, **TIERRA)
        # cuerdas y faroles
        for c, d_, k in ((SA, da, 0), (SB, db, 1)):
            cyl(R, dyn, T(c + 0.45, 0.35, -0.2), 0.05, 0.05, 0.5, "#6b4a2c")
            bottom = -d_ + 0.1 if not (k and rt) else CY0
            cyl(R, dyn, T(c + 0.45, bottom, -0.2), 0.018, 0.018, 0.7 - bottom, "#c9a46a")
            cube(R, dyn, T(c - HW + 0.18, -d_ + 1.9, ZB + 0.85), (0.16, 0.24, 0.16), (1.0, 0.75, 0.35), emis=1.0, edge=0)
        if t >= t_suelta + 0.3:              # el pico abandonado al fondo del pozo
            M = T(SA + 0.1, -9.5 + 0.06, 0.1) @ Rz(PI / 2 - 0.05)
            cyl(R, dyn, M @ T(0, -0.35, 0), 0.03, 0.03, 0.7, "#7e5432")
            cube(R, dyn, M @ T(0, 0.35, 0), (0.08, 0.08, 0.7), "#8e949e", edge=0, spec=0.8)
        for p, pozo in terrones:
            if t < p["t"] or t - p["t"] > 4.0: continue
            if pozo == "C":
                volar(R, dyn, dict(p, col="#7d6a5a", kw=dict(pat="piedra", col2="#5a4c40", pp=(3, 0, 0))), t, CY0)
                continue
            d_ = dA(p["t"]) if pozo == "A" else dB(p["t"])
            q = dict(p, c=p["c"] + np.array([0, -d_, 0]))
            volar(R, dyn, q, t, -d_)
        eye, tgt, fov = camara(t)
        # temblor en los golpes
        th = max((h for h in hitsB_all + hitsA if h <= t), default=None)
        if th is not None and t - th < 0.3:
            big = th == t_rompe
            amp = (0.25 if big else (0.05 if th in hitsB_all else 0.025)) * math.exp(-(t - th) * 10)
            eye = eye + np.array([math.sin(t * 91) * amp, math.sin(t * 77) * amp, 0])
        img, vp = R.render(merge(fijo, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=tgt * [1, 0, 1] + [0, tgt[1], 0],
                           shadow_extent=14, ao=float(os.environ.get("AO", "1")))
        img = ov.grade(img).convert("RGBA")
        # luz 2D: diamantes, faroles
        arr = np.asarray(img.convert("RGB"), np.float32)
        foc = H / 2 / math.tan(math.radians(fov) / 2)
        for (x, y, z, col) in gemas:
            q = _pr(vp, (x, y, z + 0.3), W, H)
            if q:
                c = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
                _add_glow(arr, q[0], q[1], 1.6 * foc / q[2], c, 0.32 + 0.08 * math.sin(t * 2.5 + x * 3))
        for c, d_ in ((SA, da), (SB, db)):
            q = _pr(vp, (c - HW + 0.18, -d_ + 1.9, ZB + 1.0), W, H)
            if q: _add_glow(arr, q[0], q[1], 1.8 * foc / q[2], (255, 170, 80), 0.5 + 0.05 * math.sin(t * 13 + c))
        if rt:
            a = t - t_rompe
            q = _pr(vp, (SB, CY0 + 1.2, 0.3), W, H)
            if q: _add_glow(arr, q[0], q[1], 3.2 * foc / q[2], (150, 240, 255), 0.3 + 1.2 * math.exp(-a * 2.2))
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        fx_2d(img, vp, fov, t, [dict(f, c=f["c"] + np.array([0, -(dA(f["t0"]) if f.get("pozo") == "A" else dB(f["t0"])) if f.get("pozo") else 0, 0]))
                               for f in fx2], "detras")
        # palitos
        for est, (cf, ci) in ((estado_A, COLORES["A"]), (estado_B, COLORES["B"])):
            x, y, yaw, pose = est(t)
            J, hold = stick_points(T(x, y, 0.05) @ Ry(yaw), pose)
            draw_stick2d(img, vp, eye, fov, J, hold, color=cf, ink=ci)
        fx_2d(img, vp, fov, t, [dict(f, c=f["c"] + np.array([0, -(dA(f["t0"]) if f.get("pozo") == "A" else dB(f["t0"])) if f.get("pozo") else 0, 0]))
                               for f in fx2], "delante")
        if rt and t - t_rompe < 0.25:
            img.alpha_composite(Image.new("RGBA", img.size, (220, 250, 255, int(200 * (1 - (t - t_rompe) / 0.25)))))
        for tc in cortes:
            dd = t - tc
            if -0.1 < dd < 0: img = ov.whip(img, (1 + dd / 0.1) ** 2, -1)
            elif 0 <= dd < 0.12: img = ov.whip(img, (1 - dd / 0.12) ** 2, 1)
        # única frase, al final
        fr = g.get("frase_final")
        if fr and t >= beat(fr.get("b", 59)):
            age = t - beat(fr.get("b", 59))
            im = _text_img(fr["texto"].split(), int(fr.get("tam", 100) * sc), max(6, int(12 * sc)),
                           set(w.lower() for w in fr.get("resaltar", [])))
            k = min(1.0, age * 5)
            im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
            img.alpha_composite(im, (int((W - im.width) / 2), int(H * fr.get("y", 0.1) - im.height / 2)))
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
