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
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Rx, Ry, Rz, S
from world import ENVS, merge, cube, cyl, PI
from estudio import mesh_inst, mesh_lathe, mesh_rock, mesh_cipres, roca
import modelos as MO
from modelos import pino, arbol, hierba, arbusto
from render_short import Overlay
from terreno import suelo
from reel_ritmo import (ocluir, ss, lerp, stick_points, draw_stick2d, _pr, _add_glow, fx_2d, _text_img, sfx_piedra,
                        pose_mazo, burst, _font)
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
    suelo(R, out, "leafy_grass", centro=(0, 0, -31), tam=(140, 59), rep=2.6, tinte=(0.62, 0.76, 0.45), n=96)
    for k in range(9):
        x = -40 + k * 10 + rng.uniform(-3, 3); z = -rng.uniform(28, 45); s_ = rng.uniform(7, 13)
        mesh_inst(R, out, ("colina", k % 3), lambda k=k: mesh_rock(300 + k % 3, 2, 0.12), T(x, -s_ * 0.35, z) @ S(s_, s_ * 0.6, s_),
                  "#557f37", (0.6, 0.6, 0.6), scl=(s_, s_ * 0.6, s_), spec=0.05)
    for k in range(24):
        x = rng.uniform(-16, 16); z = -rng.uniform(4, 20)
        if abs(x) < 6 and z > -6: continue
        (pino if k % 2 else arbol)(R, out, x, 0, z, rng.uniform(0.55, 0.9), seed=k)
    for k in range(40):
        x = rng.uniform(-9, 9)
        if any(abs(x - c) < HW + 0.2 for c in (SA, SB)): continue
        hierba(R, out, x, 0.1, rng.uniform(-1.4, 0.6), rng.uniform(0.8, 1.2), seed=k)
    for x in (-7.6, 8.2):
        arbusto(R, out, x, 0.1, -0.6, 1.1, seed=int(x))
    # objetos escaneados (Poly Haven, CC0): caja, cubo, farol y pico apoyados en la boca de la mina
    MO.prop(R, out, "wooden_crate_01", T(-6.6, 0.1, -0.9) @ Ry(0.4) @ S(1.3, 1.3, 1.3))
    MO.prop(R, out, "wooden_bucket_01", T(7.0, 0.1, -0.2) @ Ry(1.0) @ S(1.2, 1.2, 1.2))
    MO.prop(R, out, "wooden_lantern_01", T(-5.4, 0.1, 0.2) @ S(1.2, 1.2, 1.2))
    MO.prop(R, out, "picke_dirty_01", T(4.7, 0.1, -0.9) @ Ry(0.3) @ Rx(-0.25) @ S(1.2, 1.2, 1.2))
    MO.tocon(R, out, T(-8.4, 0.1, -1.6) @ S(0.7, 0.7, 0.7))
    MO.piedra(R, out, T(8.6, 0.1, -1.2) @ S(1.1, 1.1, 1.1), seed=2, musgo=True)
    # carretilla y cubos
    mesh_inst(R, out, "carretilla", MO.carretilla, T(5.9, 0.1, -0.7) @ Ry(0.3), "#7a5634", (0.6, 0.4, 0.4), spec=0.2)
    for x in ():
        mesh_inst(R, out, ("cubo",), lambda: mesh_lathe([(0.14, 0), (0.2, 0.36), (0.18, 0.36), (0.12, 0.02), (0.0, 0.02)], seg=16),
                  T(x, 0.1, -0.3), "#8a8f99", (0.2, 0.2, 0.2), spec=0.6)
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


# ----------------------------------------------------------------- efectos 2D exagerados
def tag_img(text, sz, fill, ink, stroke):
    """Rótulo con el color del personaje y contorno de su tono oscuro."""
    f = _font(sz); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    b = d0.textbbox((0, 0), text, font=f, stroke_width=stroke)
    im = Image.new("RGBA", (b[2] - b[0] + 4, b[3] - b[1] + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), text, font=f, fill=tuple(fill), stroke_width=stroke,
                            stroke_fill=tuple(ink))
    return im

def con_alfa(im, k):
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0.0, min(1.0, k)))))
    return im

def aura(img, capa, col, k, t, sc):
    """Aura de energía: la silueta del personaje desenfocada, de su color, con llamas que suben."""
    if k <= 0.02: return
    W, H = img.size
    a = capa.getchannel("A").resize((W // 4, H // 4), Image.BILINEAR)
    m1 = np.asarray(a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(5 * sc + 2)), np.float32)
    m2 = np.asarray(a.filter(ImageFilter.GaussianBlur(14 * sc + 3)), np.float32)
    sh = int(6 * sc + 2 + 3 * math.sin(t * 23))           # la llama sube
    m3 = np.zeros_like(m1); m3[:-sh] = m1[sh:]
    mk = np.clip(np.maximum(np.maximum(m1, m3 * 0.85) * 2.2, m2 * 2.6) * k, 0, 255).astype(np.uint8)
    lay = Image.new("RGBA", (W // 4, H // 4), tuple(col) + (0,)); lay.putalpha(Image.fromarray(mk))
    img.alpha_composite(lay.resize((W, H), Image.BILINEAR))

def chispas_aura(img, vp, x, y, col, k, t, seed):
    """Motas de energía que suben alrededor del personaje."""
    if k <= 0.2: return
    W, H = img.size; d = ImageDraw.Draw(img); rng = random.Random(seed)
    for i in range(int(18 * min(k, 1.6))):
        ph = rng.uniform(0, 1); sp = rng.uniform(0.8, 1.6)
        u = (t * sp * 0.9 + ph) % 1.0
        p = (x + rng.uniform(-0.5, 0.5) + 0.08 * math.sin(t * 5 + i), y + 0.1 + u * 2.4, 0.3)
        q = _pr(vp, p, W, H)
        if q:
            r = max(1.5, 0.035 * H / 2 / math.tan(math.radians(40) / 2) / q[2] * (1 - u))
            c = tuple(min(255, int(v * 0.5 + 128)) for v in col) + (int(230 * (1 - u)),)
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=c)

def nubes(img, vp, lista, t, col=(214, 182, 140), ink=(110, 78, 52)):
    """Nubes de polvo de dibujo animado (círculos con contorno) que se hinchan y se van."""
    W, H = img.size; foc = H / 2 / math.tan(math.radians(40) / 2)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); hay = False
    for (t0, c, n, size, seed) in lista:
        a = t - t0
        if a < 0 or a > 0.55: continue
        rng = random.Random(seed); k = a / 0.55; hay = True
        for i in range(n):
            ang = rng.uniform(PI * 0.6, PI * 2.4); sp = rng.uniform(0.4, 1.0) * size
            p = c + np.array([math.cos(ang) * sp * (0.3 + k), abs(math.sin(ang)) * sp * (0.2 + 0.8 * k) + 0.05, 0.35])
            q = _pr(vp, p, W, H)
            if not q: continue
            r = (0.12 + 0.22 * k ** 0.5) * size * rng.uniform(0.7, 1.2) * foc / q[2] * (1 - k ** 3)
            al = int(235 * (1 - k ** 2))
            d.ellipse([q[0] - r - 3, q[1] - r - 3, q[0] + r + 3, q[1] + r + 3], fill=tuple(ink) + (al,))
        rng = random.Random(seed)
        for i in range(n):
            ang = rng.uniform(PI * 0.6, PI * 2.4); sp = rng.uniform(0.4, 1.0) * size
            p = c + np.array([math.cos(ang) * sp * (0.3 + k), abs(math.sin(ang)) * sp * (0.2 + 0.8 * k) + 0.05, 0.35])
            q = _pr(vp, p, W, H)
            if not q: continue
            r = (0.12 + 0.22 * k ** 0.5) * size * rng.uniform(0.7, 1.2) * foc / q[2] * (1 - k ** 3)
            al = int(235 * (1 - k ** 2))
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=tuple(col) + (al,))
    if hay: img.alpha_composite(lay)

def gotas(img, vp, head, t, t0, t1, seed):
    """Gotas de sudor que saltan de la cabeza (cansancio / esfuerzo exagerado)."""
    W, H = img.size; foc = H / 2 / math.tan(math.radians(40) / 2); d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for i in range(int((t1 - t0) / 0.22)):
        ts = t0 + i * 0.22 + rng.uniform(0, 0.1); a = t - ts
        if a < 0 or a > 0.5: continue
        vx = rng.choice([-1, 1]) * rng.uniform(0.8, 1.6); vy = rng.uniform(1.5, 2.6)
        p = head + np.array([vx * a, 0.15 + vy * a - 6 * a * a, 0.3])
        q = _pr(vp, p, W, H)
        if not q: continue
        r = 0.07 * foc / q[2]; al = int(255 * (1 - a / 0.5))
        x, y = q[0], q[1]
        poly = [(x, y - 1.9 * r), (x + r, y), (x, y + r), (x - r, y)]
        d.polygon(poly, fill=(150, 215, 255, al), outline=(30, 80, 140, al))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 215, 255, al), outline=(30, 80, 140, al))

def onda(img, pt, a, s):
    """Anillo de choque que se expande."""
    if a < 0 or a > 0.5: return
    d = ImageDraw.Draw(img); r = s * (60 + 900 * a ** 0.6); w = max(2, int(s * 26 * (1 - a / 0.5)))
    d.ellipse([pt[0] - r, pt[1] - r, pt[0] + r, pt[1] + r], outline=(255, 255, 255, int(255 * (1 - a / 0.5))), width=w)

def medidor(img, sc, fA, fB, t, colA, colB):
    """Barra de profundidad a la izquierda: una carrera hacia los diamantes."""
    W, H = img.size; d = ImageDraw.Draw(img)
    x = int(70 * sc); y0 = int(330 * sc); y1 = int(1350 * sc)
    d.rounded_rectangle([x - 9 * sc, y0, x + 9 * sc, y1], radius=int(9 * sc), fill=(20, 16, 22, 170), outline=(255, 255, 255, 200),
                        width=max(2, int(3 * sc)))
    gy = y1 + 40 * sc; r = 30 * sc + 3 * sc * math.sin(t * 6)
    d.polygon([(x, gy - r), (x + r * 0.8, gy - r * 0.2), (x, gy + r), (x - r * 0.8, gy - r * 0.2)], fill=(127, 233, 255, 255),
              outline=(14, 84, 150, 255))
    for f, (cf, ci), dx in ((fA, colA, -1), (fB, colB, 1)):
        yy = y0 + (y1 - y0) * min(1.0, f)
        rr = 17 * sc
        d.ellipse([x + dx * 14 * sc - rr, yy - rr, x + dx * 14 * sc + rr, yy + rr], fill=tuple(cf) + (255,), outline=tuple(ci) + (255,),
                  width=max(2, int(4 * sc)))


def glitch(img, k, seed):
    """Separación RGB y franjas desplazadas."""
    rng = random.Random(seed); W, H = img.size
    r, g_, b, a = img.split(); o = int(18 * k * W / 1080) + 1
    img = Image.merge("RGBA", (r.transform(img.size, Image.AFFINE, (1, 0, o, 0, 1, 0)), g_,
                               b.transform(img.size, Image.AFFINE, (1, 0, -o, 0, 1, 0)), a))
    for _ in range(int(6 * k)):
        y = rng.randrange(0, H - 40); h = rng.randrange(10, int(60 * W / 1080) + 11); dx = rng.randint(-60, 60) * W // 1080
        strip = img.crop((0, y, W, y + h)); img.paste(strip, (dx, y))
    return img

def transicion(img, tipo, a, ov):
    if tipo == "whip": return ov.whip(img, (1 - a / 0.12) ** 2, 1) if a < 0.12 else img
    if tipo == "zoom":
        k = 1 + 0.35 * (1 - a / 0.16) ** 2; W, H = img.size
        big = img.resize((int(W * k), int(H * k)), Image.BILINEAR)
        img2 = big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width - W) // 2 + W, (big.height - H) // 2 + H))
        return Image.blend(img2.filter(ImageFilter.GaussianBlur(10 * (1 - a / 0.16))), img2, a / 0.16)
    if tipo == "glitch": return glitch(img, 1 - a / 0.16, int(a * 1000)) if a < 0.12 else img
    if tipo == "flash":
        img = img.copy(); img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(220 * max(0.0, 1 - a / 0.12)))))
        return img
    return img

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
    if g.get("efectos_sonido", False):              # por defecto, solo la canción
        for i, h in enumerate(hitsA):
            A._place(fx, sfx_piedra(False, i) * 0.45, h)
        for i, h in enumerate(hitsB):
            A._place(fx, sfx_piedra(i % 4 == 0, 100 + i) * 0.85, h)
        A._place(fx, sfx_piedra(True, 999) * 1.2, t_rompe)
        A._place(fx, A.sfx("exito") * 0.4, t_rompe + 0.15)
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

    # --- cámara: lista de planos al pulso (un corte cada 1-2 compases en la parte fuerte)
    FOV = 40.0
    SHOTS = [(0, "diamantes", None, 0), (3, "subida", None, 0), (9, "ancho", None, 0), (11, "cerca", "A", 0),
             (13, "cerca", "B", 0), (15, "pico", "A", 7), (17, "ancho", None, 0), (19, "contra", "A", 0),
             (21, "split", None, 0), (23, "cerca", "B", -5), (25, "picado", None, 0), (27, "cerca", "A", 7),
             (29, "diamantes", "A", 0), (31, "ancho", None, 0), (33, "cerca", "A", -4), (35, "split", None, 0),
             (37, "contra", "B", 0), (39, "cerca", "A", 0), (41, "cm40", None, 0), (43, "trepa", None, 0),
             (45, "diamantes", "A", 0), (47, "contra", "B", 6), (49, "ancho", None, 0), (51, "pico", "B", 8),
             (52, "cerca", "B", -7), (53, "pico", "B", -8), (54, "cerca", "B", 4), (55, "caida", None, 0),
             (57, "contra", "B", -5), (59, "cerca", "A", 0), (61, "split", None, 0), (63.5, "final", None, 0)]
    def plano(t):
        bt = (t - B0) / P
        i = max((k for k, s in enumerate(SHOTS) if s[0] <= bt), default=0)
        b0 = SHOTS[i][0]; b1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else (total - B0) / P + 0.01
        return i, SHOTS[i], max(0.0, min(1.0, (bt - b0) / (b1 - b0))), beat(b0)

    def pos(nm, t):
        x, y, _, _ = (estado_A if nm == "A" else estado_B)(t)
        return x, y

    def grupo(t):
        a_, b_ = dA(t), dB(t)
        ty = -(a_ + b_) / 2 + 0.9
        d = max(12.0, (abs(a_ - b_) + 4.2) / (2 * math.tan(math.radians(FOV / 2))))
        return 0.1, ty, d

    def camara(t, kind, subj, u, idx):
        side = 1 if idx % 2 else -1
        ue = ss(0, 1, u)
        if kind in ("cerca", "contra", "pico", "split_sub"):
            x, y = pos(subj, t)
            if kind == "cerca":
                tgt = np.array([x + 0.35, y + 1.05, 0]); eye = tgt + np.array([side * 1.3, 0.35, lerp(5.6, 4.7, ue)])
            elif kind == "contra":
                tgt = np.array([x + 0.3, y + 1.3, 0]); eye = tgt + np.array([side * 0.9, -1.6, lerp(4.9, 4.3, ue)])
            elif kind == "pico":
                tgt = np.array([x + 0.5, y + 0.95, 0]); eye = tgt + np.array([-1.1, 0.45, lerp(5.8, 5.1, ue)])
            else:
                tgt = np.array([x + 0.35, y + 0.95, 0]); eye = tgt + np.array([side * 0.8, 0.3, lerp(7.0, 6.4, ue)])
            return eye, tgt, FOV
        if kind == "diamantes":
            cx = SA + 0.4 if subj == "A" else lerp(-2.6, -1.4, ue)
            cy = -10.4 if subj == "A" else CY0 + 1.0
            tgt = np.array([cx, cy, 0]); eye = tgt + np.array([0.8 - 1.2 * ue, 0.5, lerp(6.4, 5.4, ue)])
            return eye, tgt, FOV
        if kind == "subida":
            tgt = np.array([lerp(-0.6, 0.1, ue), lerp(CY0 + 1.0, 0.8, ue), 0]); d = lerp(6.4, 11.5, ue)
            return tgt + np.array([0, 0.12 * d, d]), tgt, FOV
        if kind in ("ancho", "picado"):
            tx, ty, d = grupo(t); d *= lerp(1.04, 0.96, ue)
            tgt = np.array([tx, ty, 0])
            return tgt + (np.array([0, 0.12 * d, d]) if kind == "ancho" else np.array([0, 0.55 * d, 0.85 * d])), tgt, FOV
        if kind == "cm40":
            tgt = np.array([-0.9, -9.9, 0]); d = lerp(9.0, 8.0, ue)
            return tgt + np.array([0.6 - 1.2 * ue, 0.12 * d, d]), tgt, FOV
        if kind == "trepa":
            ya = estado_A(t)[1]
            tgt = np.array([-1.0, max(-10.4, min(0.8, ya + 0.9)), 0])
            return tgt + np.array([0, 1.0, 8.5]), tgt, FOV
        if kind == "caida":
            tgt = np.array([SB, lerp(-10.4, -11.3, ue), 0])
            return tgt + np.array([1.2, -1.2, 6.8]), tgt, FOV
        # final: se aleja para enseñar a los dos
        k = ss(0, 0.75, u)
        tgt = np.array([lerp(0.6, 0.0, k), lerp(-11.0, -5.7, k), 0]); d = lerp(9.5, 22.5, k)
        return tgt + np.array([0, 0.12 * d, d]), tgt, FOV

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
    t0w = time.time()
    def vista(t, dyn, eye, tgt, fov, kind, foco=None):
        """Renderiza una vista con todos los efectos pegados al mundo (aura, polvo, estallidos...)."""
        da, db, rt = dA(t), dB(t), roto(t)
        th = max((h for h in hitsB_all + hitsA if h <= t), default=None)
        if th is not None and t - th < 0.3:
            big = th == t_rompe
            amp = (0.35 if big else (0.07 if th in hitsB_all else 0.05)) * math.exp(-(t - th) * 10)
            if kind in ("cerca", "contra", "pico", "split_sub"): amp *= 0.5
            eye = eye + np.array([math.sin(t * 91) * amp, math.sin(t * 77) * amp, 0])
        bt_ = (t - B0) / P
        if D <= bt_ < D + 40:
            fov *= 1 - (0.03 if bt_ < D + 32 else 0.05) * math.exp(-((bt_ % 1.0) * P) * 9)
        if t >= t_rompe and t - t_rompe < 0.6:
            fov *= 1 - 0.12 * math.exp(-(t - t_rompe) * 5)
        img, vp = R.render(merge(fijo, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=tgt * [1, 0, 1] + [0, tgt[1], 0],
                           shadow_extent=14, ao=1.0)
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
        # palitos con aura, estelas y fantasmas de velocidad
        bt = bt_
        pul = math.exp(-((bt % 1.0) * P) * 7) if D <= bt < D + 40 else 0.0     # latido en cada pulso
        kA = (0.45 * ss(D - 2, D, bt) + 0.55 * ss(D - 0.2, D, bt) + 0.35 * pul) * (1 - ss(D + 16, D + 22, bt))
        kB = (0.3 * ss(D - 2, D, bt) + 0.25 * pul + 0.4 * ss(D + 30, D + 40, bt) + 0.35 * pul * ss(D + 32, D + 40, bt))
        if rt:
            a_ = t - t_rompe; kB = 0.9 + 1.4 * math.exp(-a_ * 1.5) + 0.15 * math.sin(a_ * 6)
        colB_aura = (60, 190, 255) if not rt else tuple(int(lerp(c1, c2, ss(0, 1.0, t - t_rompe))) for c1, c2 in
                                                         zip((60, 190, 255), (255, 214, 70)))
        heads = {}
        for nm, est, (cf, ci), ka, cola, hits_, wl_ in (("A", estado_A, COLORES["A"], kA, (255, 120, 30), hitsA, wl),
                                                        ("B", estado_B, COLORES["B"], kB, colB_aura, hitsB_all, wlB)):
            x, y, yaw, pose = est(t)
            J, hold = stick_points(T(x, y, 0.05) @ Ry(yaw), pose)
            heads[nm] = J["cabeza"]
            capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
            draw_stick2d(capa, vp, eye, fov, J, hold, color=cf, ink=ci)
            capa = ocluir(capa, R, vp, fov, J, hold)
            aura(img, capa, cola, ka, t, sc)
            chispas_aura(img, vp, x, y, cola, ka, t, 11 if nm == "A" else 22)
            # fantasmas (afterimages) del impaciente mientras va a tope
            if nm == "A" and D <= bt < D + 17:
                for kk, al in ((3, 0.22), (2, 0.32), (1, 0.45)):
                    x2, y2, yw2, p2 = est(t - kk * 0.035)
                    J2, h2 = stick_points(T(x2, y2, 0.05) @ Ry(yw2), p2)
                    g_ = Image.new("RGBA", img.size, (0, 0, 0, 0))
                    draw_stick2d(g_, vp, eye, fov, J2, h2, color=cf, ink=cf)
                    img.alpha_composite(con_alfa(g_, al))
            # estela blanca del pico
            tr = []
            for kk in range(7, -1, -1):
                x2, y2, yw2, p2 = est(t - kk * 0.016)
                _, h2 = stick_points(T(x2, y2, 0.05) @ Ry(yw2), p2)
                if h2 and h2[0] == "pico":
                    q = _pr(vp, h2[4], W, H)
                    if q: tr.append(q)
            if len(tr) > 2 and math.hypot(tr[-1][0] - tr[0][0], tr[-1][1] - tr[0][1]) > 0.07 * W:
                lt = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lt)
                for i in range(len(tr) - 1):
                    kq = (i + 1) / len(tr)
                    dl.line([tr[i][:2], tr[i + 1][:2]], fill=(255, 255, 255, int(200 * kq)),
                            width=max(2, int(0.17 * foc / tr[i][2] * (0.2 + 0.8 * kq))))
                img.alpha_composite(lt)
            img.alpha_composite(capa)
        fx_2d(img, vp, fov, t, [dict(f, c=f["c"] + np.array([0, -(dA(f["t0"]) if f.get("pozo") == "A" else dB(f["t0"])) if f.get("pozo") else 0, 0]))
                               for f in fx2], "delante")
        nubes(img, vp, [(h, np.array([SA + 0.6, -dA(h), 0]), 6, 0.9, int(h * 100)) for h in hitsA if 0 <= t - h < 0.6] +
                       [(h, np.array([SB + 0.6, -dB(h), 0]), 4, 0.7, int(h * 100)) for h in hitsB if 0 <= t - h < 0.6], t)
        # sudor: a tope y al cansarse
        gotas(img, vp, heads["A"], t, beat(D + 10), beat(D + 27), 5)
        if D + 36 <= bt < D + 40: gotas(img, vp, heads["B"], t, beat(D + 36), beat(D + 40), 6)
        # estallidos de impacto (como el vídeo de referencia)
        for hh, s_, pozo in [(h, 0.45, "A") for h in hitsA] + [(h, 0.8 if bt < D + 32 else 1.1, "B") for h in hitsB]:
            if 0 <= t - hh < 0.16:
                c = SA if pozo == "A" else SB
                q = _pr(vp, (c + 0.6, -(dA(hh) if pozo == "A" else dB(hh)) + 0.05, 0.3), W, H)
                if q: burst(img, q[:2], t - hh, sc * s_ * 10 / max(6, eye[2]) * 1.4, seed=int(hh * 100))
        if rt:
            a_ = t - t_rompe
            q = _pr(vp, (SB, CY1, 0.3), W, H)
            if q:
                if a_ < 0.16: burst(img, q[:2], a_, sc * 2.6, seed=3)
                onda(img, q[:2], a_, sc); onda(img, q[:2], a_ - 0.12, sc * 0.7)
        # marcador de «40 cm»
        if D + 25.5 <= bt < D + 32:
            k = ss(D + 25.5, D + 26.2, bt) * (1 - ss(D + 31.5, D + 32, bt))
            qa, qb = _pr(vp, (SA + HW + 0.25, -9.5, 0.8), W, H), _pr(vp, (SA + HW + 0.25, CY1, 0.8), W, H)
            if qa and qb:
                lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
                c = (255, 214, 58, int(255 * k)); ww = max(3, int(7 * sc)); x_ = qa[0]
                for (p1, p2) in (((x_, qa[1]), (x_, qb[1])), ((x_ - 22 * sc, qa[1]), (x_ + 22 * sc, qa[1])),
                                 ((x_ - 22 * sc, qb[1]), (x_ + 22 * sc, qb[1]))):
                    dl.line([p1, p2], fill=(40, 26, 8, int(255 * k)), width=ww + 6)
                    dl.line([p1, p2], fill=c, width=ww)
                img.alpha_composite(lay)
                tg = tag_img("40 cm", int((70 + 10 * math.sin(t * 9)) * sc), (255, 214, 58), (60, 30, 0), max(4, int(7 * sc)))
                img.alpha_composite(con_alfa(tg, k), (int(x_ + 30 * sc), int((qa[1] + qb[1]) / 2 - tg.height / 2)))
        # rótulos encima de la cabeza (quién es quién)
        if D - 2 <= bt < D + 24 and kind in ("ancho", "picado"):
            k = 1.0
            for nm, txt in (("A", "EL IMPACIENTE"), ("B", "EL CONSTANTE")):
                q = _pr(vp, heads[nm] + np.array([0, 0.55, 0.3]), W, H)
                if q:
                    tg = tag_img(txt, int(44 * sc), COLORES[nm][0], COLORES[nm][1], max(3, int(5 * sc)))
                    tg = tag_img(txt, int(44 * sc), (255, 255, 255), COLORES[nm][1], max(4, int(7 * sc))) if False else tg
                    img.alpha_composite(con_alfa(tg, k), (int(q[0] - tg.width / 2), int(q[1] - tg.height)))
        return img

    for fi in range(nframes):
        t = t_a + fi / fps
        bt = (t - B0) / P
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
            mesh_inst(R, dyn, "farol", MO.farol, T(c - HW + 0.18, -d_ + 1.72, ZB + 0.85), "#3a3a40", (0.15, 0.2, 0.15), spec=0.8)
            mesh_inst(R, dyn, "farol_luz", MO.farol_luz, T(c - HW + 0.18, -d_ + 1.72, ZB + 0.85), (1.0, 0.78, 0.4),
                      (0.1, 0.15, 0.1), emis=1.0)
        if t >= t_suelta + 0.3:              # el pico abandonado al fondo del pozo
            M = T(SA + 0.1, -9.5 + 0.06, 0.1) @ Rz(PI / 2 - 0.05)
            cyl(R, dyn, M @ T(0, -0.35, 0), 0.03, 0.03, 0.7, "#7e5432")
            mesh_inst(R, dyn, "pico_cabeza", MO.pico_cabeza, M @ T(0, 0.38, 0) @ Rz(-PI / 2), "#8e949e", (0.3, 0.1, 0.1), spec=1.0)
        for p, pozo in terrones:
            if t < p["t"] or t - p["t"] > 4.0: continue
            if pozo == "C":
                volar(R, dyn, dict(p, col="#7d6a5a", kw=dict(pat="piedra", col2="#5a4c40", pp=(3, 0, 0))), t, CY0)
                continue
            d_ = dA(p["t"]) if pozo == "A" else dB(p["t"])
            q = dict(p, c=p["c"] + np.array([0, -d_, 0]))
            volar(R, dyn, q, t, -d_)
        idx, shot, u, tcut = plano(t)
        kind, subj, roll = shot[1], shot[2], shot[3]
        if kind == "split":
            fin = bt >= 59
            vs = []
            for nm in ("A", "B"):
                e_, g_, f_ = camara(t, "split_sub", nm, u, idx)
                if fin and nm == "A":       # el impaciente sentado arriba
                    x, y = pos("A", t); g_ = np.array([x + 0.3, y + 0.7, 0]); e_ = g_ + np.array([0.8, 0.4, 6.2])
                vs.append(vista(t, dyn, e_, g_, f_, "split_sub"))
            img = Image.new("RGBA", (W, H))
            img.paste(vs[0].crop((0, H // 4, W, H // 4 + H // 2)), (0, 0))
            img.paste(vs[1].crop((0, H // 4, W, H // 4 + H // 2)), (0, H // 2))
            dd = ImageDraw.Draw(img)
            dd.rectangle([0, H // 2 - int(5 * sc), W, H // 2 + int(5 * sc)], fill=(255, 255, 255, 255))
            for nm, y0_ in (("A", int(H * 0.1)), ("B", H // 2 + int(40 * sc))):
                tg = tag_img("EL IMPACIENTE" if nm == "A" else "EL CONSTANTE", int(58 * sc), COLORES[nm][0], COLORES[nm][1],
                             max(4, int(7 * sc)))
                img.alpha_composite(tg, (int(48 * sc), y0_))
        else:
            eye, tgt, fov = camara(t, kind, subj, u, idx)
            img = vista(t, dyn, eye, tgt, fov, kind)
            if roll:                       # plano holandés: la imagen ligeramente inclinada
                ang = roll * (1 - 0.3 * u)
                z = 1 + abs(math.sin(math.radians(ang))) * 1.15
                big = img.resize((int(W * z), int(H * z)), Image.BICUBIC).rotate(ang, Image.BICUBIC)
                img = big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width - W) // 2 + W, (big.height - H) // 2 + H))
            if kind in ("cerca", "contra", "pico") and D - 4 <= bt < 61:     # quién es quién
                tg = tag_img("EL IMPACIENTE" if subj == "A" else "EL CONSTANTE", int(58 * sc), COLORES[subj][0], COLORES[subj][1],
                             max(4, int(7 * sc)))
                img.alpha_composite(con_alfa(tg, min(1.0, (t - tcut) * 6)), (int(48 * sc), int(H * 0.1)))
            if D <= bt < D + 40 and kind in ("ancho", "picado", "cm40", "trepa", "diamantes"):
                medidor(img, sc, dA(t) / abs(CY1), dB(t) / abs(CY1), t, COLORES["A"], COLORES["B"])
        # momentos top: destello y líneas de acción en la caída, el sprint final y la rotura
        for tm, dur, fl in ((beat(D), 0.5, 110), (beat(D + 32), 0.45, 120), (t_rompe, 0.7, 0)):
            a_ = t - tm
            if 0 <= a_ < dur:
                ov.speed_lines(img, fi, a_)
                if fl and a_ < 0.2: img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(fl * (1 - a_ / 0.2)))))
        if rt and t - t_rompe < 0.25:
            img.alpha_composite(Image.new("RGBA", img.size, (220, 250, 255, int(200 * (1 - (t - t_rompe) / 0.25)))))
        # transición en cada corte (rotan para que no canse)
        a_ = t - tcut
        tipo = ("whip", "zoom", "glitch", "flash")[idx % 4] if idx > 0 else None
        nxt = SHOTS[idx + 1][0] if idx + 1 < len(SHOTS) else None
        if nxt is not None and ("whip", "zoom", "glitch", "flash")[(idx + 1) % 4] == "whip" and -0.1 < t - beat(nxt) < 0:
            img = ov.whip(img, (1 + (t - beat(nxt)) / 0.1) ** 2, -1)
        if tipo and a_ < 0.16:
            img = transicion(img, tipo, a_, ov)
        # latido: separación de color en cada primer pulso del compás
        if D <= bt < D + 40 and (bt % 4.0) * P < 0.07:
            img = glitch(img, 0.5, int(bt))
        # frases cortas al pulso
        fr = g.get("frases", [])
        for i, ph in enumerate(fr):
            t0 = beat(ph["b"]); t1 = beat(ph["hasta"]) if "hasta" in ph else (beat(fr[i + 1]["b"]) if i + 1 < len(fr) else total)
            if not (t0 <= t < t1): continue
            age = t - t0
            im = _text_img(ph["texto"].split(), int(ph.get("tam", 88) * sc), max(6, int(11 * sc)),
                           set(w.lower() for w in ph.get("resaltar", [])))
            if im.width > W * 0.92: im = im.resize((int(W * 0.92), int(im.height * W * 0.92 / im.width)), Image.BICUBIC)
            k = (1 + 0.22 * math.exp(-age * 16) * math.cos(age * 24)) if age < 0.4 else 1.0
            k *= min(1.0, 0.7 + age * 6)
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BICUBIC)
            img.alpha_composite(con_alfa(im, min(1.0, age * 12) * min(1.0, (t1 - t) / 0.08)),
                                (int((W - im.width) / 2), int(H * ph.get("y", 0.7) - im.height / 2)))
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
