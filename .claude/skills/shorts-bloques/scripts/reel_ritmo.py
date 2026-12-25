#!/usr/bin/env python3
"""Reel motivador al ritmo de la música: «el que actúa» contra «el perfeccionista».

El que actúa golpea un bloque de piedra en cada pulso de la canción. Cada 4 golpes
sale una estatua, y cada una es mejor que la anterior. El perfeccionista dibuja planos,
da un golpecito, no le convence y arranca el papel.
Los cortes, golpes, destellos y textos caen en los pulsos de la música.

Uso:
  python3 reel_ritmo.py guion.json salida.mp4 [--rapido] [--fotos carpeta]
  python3 reel_ritmo.py --analizar cancion.m4a      # tempo, primer pulso y caída (drop)
"""
import argparse, json, math, os, random, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Rx, Ry, Rz, S, hexcol
from world import Character, make_character, ENVS, FONT, merge, rbox, cube, cyl, PI
from particles import Emitter
from estudio import build_estudio, BloqueTallado, mesh_busto, mesh_inst, mesh_lathe, roca, piedra_volando
from render_short import Overlay
import audio as A

G = 17.0

# ======================================================================= análisis de ritmo
def analizar(path, hasta=90.0):
    """Devuelve (periodo, primer_pulso, caida_s) estimados a partir de la energía de graves."""
    x = A.load_audio_file(path)[: int(hasta * A.SR)]
    sr = A.SR; hop = 512; win = np.hanning(2048)
    frames = np.lib.stride_tricks.sliding_window_view(x, 2048)[::hop] * win
    S_ = np.abs(np.fft.rfft(frames, axis=1))
    nb = max(4, int(250 / (sr / 2048)))          # graves (< 250 Hz): bombo
    low = np.maximum(0, np.diff(np.log1p(S_[:, :nb] * 10), axis=0)).sum(1)
    flux = np.maximum(0, np.diff(np.log1p(S_ * 10), axis=0)).sum(1)
    on = low / (low.mean() + 1e-9) + 0.5 * flux / (flux.mean() + 1e-9)
    fps = sr / hop
    f = on - on.mean(); ac = np.correlate(f, f, "full")[len(f) - 1:]
    lags = np.arange(len(ac)) / fps
    m = (lags > 0.3) & (lags < 2.0)
    P0 = lags[m][np.argmax(ac[m])]
    while P0 > 0.75: P0 /= 2                      # pulso entre 80 y 200 bpm
    best = (-1, P0, 0.0)
    for P in np.arange(P0 - 0.008, P0 + 0.008, 0.00025):
        for ph in np.arange(0, P, 0.005):
            idx = (np.arange(ph, len(on) / fps - 0.1, P) * fps).astype(int)
            s = low[idx].mean()                    # la fase la marca el bombo
            if s > best[0]: best = (s, P, ph)
    _, P, ph = best
    k = int(sr * 1.0)
    rms = np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same"))
    loud = np.nonzero(rms > 0.6 * rms.max())[0]
    caida = loud[0] / sr - 0.5 if len(loud) else ph + 16 * P
    # la fase se ancla al golpe más fuerte de la caída (el instante en que entra todo)
    h2 = 128; e = np.sqrt(np.convolve(x ** 2, np.ones(256) / 256, "same"))[::h2]
    de = np.maximum(0, np.diff(e)); i0 = int((caida - 0.7) * sr / h2); i1 = int((caida + 0.9) * sr / h2)
    if i1 > i0 + 2:
        tdrop = (i0 + int(np.argmax(de[i0:i1]))) * h2 / sr
        ph = tdrop % P; caida = tdrop
    caida = ph + round((caida - ph) / P) * P
    ph = ph % P
    if ph < 0.35: ph += P                         # primer pulso audible (evita el 0 exacto)
    return float(P), float(ph), float(caida)

# ======================================================================= utilidades
def ss(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a))) if b != a else float(x >= b)
    return x * x * (3 - 2 * x)

def lerp(a, b, k): return a + (b - a) * k

def proj(vp, p, W, H):
    q = vp @ np.array([*p, 1.0])
    if q[3] <= 0.05: return None
    return ((q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H)

# ======================================================================= imágenes
def plano_img(version, prog, perfecto=False):
    """Lámina del perfeccionista: un busto a lápiz con cuadrícula y medidas. prog 0..1 = cuánto lleva dibujado."""
    W = 512; im = Image.new("RGBA", (W, W), (243, 236, 217, 255)); d = ImageDraw.Draw(im)
    from PIL import ImageFont
    f = ImageFont.truetype(FONT, 40); fs = ImageFont.truetype(FONT, 26)
    for g in range(32, W, 40):
        d.line([(g, 20), (g, W - 20)], fill=(205, 214, 226, 255), width=1)
        d.line([(20, g), (W - 20, g)], fill=(205, 214, 226, 255), width=1)
    pen = (60, 60, 72, 255)
    strokes = []
    cx, cy = 256, 230
    strokes.append(("ell", [cx - 95, cy - 130, cx + 95, cy + 110]))                   # cabeza
    strokes.append(("line", [(cx - 60, cy + 105), (cx - 70, cy + 160)]))                # cuello
    strokes.append(("line", [(cx + 60, cy + 105), (cx + 70, cy + 160)]))
    strokes.append(("line", [(cx - 70, cy + 160), (cx - 190, cy + 215), (cx - 205, 470)]))   # hombros
    strokes.append(("line", [(cx + 70, cy + 160), (cx + 190, cy + 215), (cx + 205, 470)]))
    strokes.append(("line", [(cx - 95, cy - 10), (cx + 95, cy - 10)]))                 # guías
    strokes.append(("line", [(cx, cy - 130), (cx, cy + 110)]))
    strokes.append(("ell", [cx - 62, cy - 30, cx - 22, cy - 8]))                        # ojos
    strokes.append(("ell", [cx + 22, cy - 30, cx + 62, cy - 8]))
    strokes.append(("line", [(cx, cy - 8), (cx - 14, cy + 38), (cx + 10, cy + 42)]))   # nariz
    strokes.append(("line", [(cx - 36, cy + 70), (cx, cy + 78), (cx + 36, cy + 70)]))  # boca
    strokes.append(("line", [(cx - 90, cy - 60), (cx - 50, cy - 140), (cx + 40, cy - 150), (cx + 95, cy - 70)]))  # pelo
    n = int(round(prog * len(strokes)))
    for kind, pts in strokes[:n]:
        if kind == "ell": d.ellipse(pts, outline=pen, width=4)
        else: d.line(pts, fill=pen, width=4, joint="curve")
    if prog > 0.6:     # cotas: el perfeccionista lo mide todo
        red = (200, 60, 60, 255)
        d.line([(cx + 120, cy - 130), (cx + 120, cy + 110)], fill=red, width=3)
        d.text((cx + 128, cy - 20), "18.5", font=fs, fill=red)
        d.line([(cx - 95, cy + 135), (cx + 95, cy + 135)], fill=red, width=3)
        d.text((cx - 30, cy + 140), "±0.1", font=fs, fill=red)
    d.text((W - 120, 26), f"v{version}", font=f, fill=(200, 60, 60, 255))
    if perfecto:
        d.text((30, 26), "PLAN FINAL", font=fs, fill=(40, 120, 60, 255))
    d.rectangle([4, 4, W - 5, W - 5], outline=(120, 100, 70, 255), width=8)
    return im

def cara_estatua(q):
    """Rasgos tallados (con transparencia: se ve la piedra). q = calidad 0..1."""
    W = 512; im = Image.new("RGBA", (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    dark = (0, 0, 0, 120); mid = (0, 0, 0, 70); hi = (255, 255, 255, 60)
    if q < 0.3:            # tosca: dos agujeros y una raya
        d.rectangle([150, 200, 205, 245], fill=dark); d.rectangle([310, 205, 360, 250], fill=dark)
        d.rectangle([190, 360, 330, 380], fill=dark)
        return im
    ey = 215
    for cx in (180, 332):   # ojos con párpado
        d.ellipse([cx - 48, ey - 22, cx + 48, ey + 26], fill=mid)
        d.arc([cx - 48, ey - 30, cx + 48, ey + 22], 200, 340, fill=dark, width=9)
    d.polygon([(256, 230), (228, 320), (284, 320)], fill=mid)            # nariz
    d.line([(228, 322), (284, 322)], fill=dark, width=8)
    d.line([(195, 380), (256, 395), (317, 380)], fill=dark, width=10)    # boca
    if q > 0.55:
        for cx, s in ((180, 1), (332, -1)):  # cejas
            d.line([(cx - 55, ey - 55 + 6 * s), (cx + 55, ey - 55 - 6 * s)], fill=dark, width=12)
        d.arc([170, 395, 342, 455], 20, 160, fill=mid, width=8)          # barbilla
        d.line([(256, 232), (240, 312)], fill=hi, width=6)
    if q > 0.8:
        d.arc([110, 150, 250, 300], 120, 240, fill=mid, width=6)
        d.arc([262, 150, 402, 300], -60, 60, fill=mid, width=6)
    return im

# ======================================================================= escenario: el taller
STONE = ["#cfc3a3", "#c47a5a", "#6f9a7a", "#d7b04a", "#b9c2cf", "#e8c25a"]

def build_taller(R, x0=-9.0, x1=23.0):
    out = defaultdict(list)
    rng = random.Random(4)
    cube(R, out, T(0, -0.1, 0), (80, 0.2, 60), "#3b4157", col2="#454c64", pat="baldosa", pp=(1.1, 0, 0), edge=0)
    zw = -3.2; Hh = 10.0
    cube(R, out, T((x0 + x1) / 2, Hh / 2, zw - 0.15), (x1 - x0 + 2, Hh, 0.3), "#363c55", col2="#2c3148", pat="ladrillo",
         pp=(0.55, 0, 0), edge=0)
    cube(R, out, T(x0 - 0.15, Hh / 2, 6), (0.3, Hh, 20), "#353b54", col2="#2c3148", pat="ladrillo", pp=(0.55, 0, 0), edge=0)
    cube(R, out, T(x1 + 0.15, Hh / 2, 6), (0.3, Hh, 20), "#353b54", col2="#2c3148", pat="ladrillo", pp=(0.55, 0, 0), edge=0)
    cube(R, out, T((x0 + x1) / 2, 0.15, zw + 0.06), (x1 - x0, 0.3, 0.12), "#2a2f44", edge=0)
    torches = []
    xs = np.arange(x0 + 1.4, x1, 4.6)
    for i, x in enumerate(xs):
        # pilar con basa y capitel
        rbox(R, out, T(x, Hh / 2, zw + 0.3), (0.8, Hh, 0.6), 0.04, "#4b5272", col2="#41475f", pat="ladrillo", pp=(0.4, 0, 0))
        rbox(R, out, T(x, 0.25, zw + 0.35), (1.05, 0.5, 0.8), 0.05, "#565e80")
        rbox(R, out, T(x, 5.9, zw + 0.35), (1.05, 0.35, 0.8), 0.05, "#565e80")
        # antorcha
        rbox(R, out, T(x, 3.0, zw + 0.75), (0.12, 0.5, 0.12), 0.03, "#2a2420")
        rbox(R, out, T(x, 3.3, zw + 0.75), (0.24, 0.16, 0.24), 0.04, "#3a302a")
        torches.append((x, 3.45, zw + 0.75))
        if i + 1 < len(xs):
            mx = (x + xs[i + 1]) / 2
            # ventanal con la luna y la noche
            rbox(R, out, T(mx, 3.4, zw + 0.02), (2.2, 3.2, 0.2), 0.04, "#22263a")
            rbox(R, out, T(mx, 3.4, zw + 0.1), (1.9, 2.9, 0.06), 0.0, "#1d2c5c", col2="#24356a", emis=0.55,
                 pat="ventanas", pp=(0.95, 0.95, 2.0))
            rbox(R, out, T(mx, 3.4, zw + 0.15), (0.08, 2.9, 0.06), 0.0, "#22263a")
            rbox(R, out, T(mx, 3.4, zw + 0.15), (1.9, 0.08, 0.06), 0.0, "#22263a")
            if i == 2:
                rbox(R, out, T(mx + 0.45, 4.2, zw + 0.14), (0.42, 0.42, 0.02), 0.2, "#f4f1df", emis=1.0)
            rbox(R, out, T(mx, 1.75, zw + 0.25), (2.4, 0.14, 0.4), 0.03, "#2a2f44")
            # estantes con jarrones y bustos pequeños
            for sy in (5.0, 6.2):
                rbox(R, out, T(mx, sy, zw + 0.3), (3.4, 0.1, 0.5), 0.02, "#5a3e2a", pat="madera", pp=(0.2, 0, 0))
                for k in range(5):
                    vx = mx - 1.4 + k * 0.7 + rng.uniform(-0.1, 0.1)
                    c = rng.choice(["#a5643e", "#8a4f35", "#c08a5c", "#6c7590", "#9a8a70"])
                    if rng.random() < 0.7:
                        h = rng.uniform(0.25, 0.45)
                        cyl(R, out, T(vx, sy + 0.05 + h / 2, zw + 0.3), rng.uniform(0.1, 0.15), rng.uniform(0.07, 0.12), h,
                            c, seg=12, spec=0.5)
                    else:
                        rbox(R, out, T(vx, sy + 0.2, zw + 0.3), (0.26, 0.3, 0.24), 0.08, "#b8b2a4")
    # herramientas colgadas cerca del perfeccionista
    for k in range(6):
        x = -6.4 + k * 0.32
        rbox(R, out, T(x, 2.3, zw + 0.06), (0.05, 0.55, 0.05), 0.02, "#7a5233")
        rbox(R, out, T(x, 2.05, zw + 0.06), (0.16 if k % 2 else 0.06, 0.1, 0.08), 0.02, "#8f96a3", spec=1.0)
    rbox(R, out, T(-5.6, 2.62, zw + 0.06), (2.2, 0.08, 0.1), 0.02, "#5a3e2a")
    # cajas y barriles
    for (x, z, s) in ((-7.8, -1.6, 0.9), (-7.4, 0.2, 0.7), (21.8, -1.8, 1.0), (21.2, 0.3, 0.75)):
        rbox(R, out, T(x, s / 2, z) @ Ry(rng.uniform(-0.3, 0.3)), (s, s, s), 0.04, "#6b4a2f", pat="madera", pp=(0.25, 0, 0))
    for (x, z) in ((-8.2, 2.2), (22.2, 2.4)):
        cyl(R, out, T(x, 0.55, z), 0.42, 0.42, 1.1, "#5c3d26", seg=18, pat="madera", pp=(0.2, 0, 0))
    # escalera apoyada en la pared
    for sx in (-0.35, 0.35):
        rbox(R, out, T(19.0 + sx, 2.6, zw + 0.6) @ Rx(-0.18), (0.1, 5.4, 0.1), 0.02, "#6b4a2f")
    for k in range(9):
        rbox(R, out, T(19.0, 0.4 + k * 0.55, zw + 0.6 + 0.09 * (5 - k * 0.55)), (0.75, 0.06, 0.08), 0.02, "#6b4a2f")
    return out, torches

def easel(R, out, x, z, yaw, lay):
    M = T(x, 0, z) @ Ry(yaw)
    for sx in (-0.42, 0.42):
        rbox(R, out, M @ T(sx, 0.95, 0.12) @ Rz(-sx * 0.12) @ Rx(0.12), (0.07, 1.95, 0.07), 0.02, "#7a5233")
    rbox(R, out, M @ T(0, 0.85, -0.35) @ Rx(-0.35), (0.07, 1.8, 0.07), 0.02, "#7a5233")
    rbox(R, out, M @ T(0, 0.88, 0.2), (1.05, 0.07, 0.16), 0.02, "#7a5233")
    rbox(R, out, M @ T(0, 1.5, 0.17) @ Rx(-0.1), (1.0, 1.0, 0.05), 0.01, "#f3ecd9", tex=lay, spec=0.1)

# ======================================================================= estatuas y bloques
class Bloque:
    """Un bloque de piedra hecho de 2x3x2 trozos. Cada golpe arranca trozos; el último revela la estatua."""
    NX, NY, NZ = 2, 3, 2
    DIM = (1.2, 1.8, 1.1)

    def __init__(self, x, z, color, q, seed, hits):
        self.x, self.z, self.col, self.q = x, z, color, q
        self.rng = random.Random(seed)
        self.hits = hits                     # tiempos de los golpes (el último revela)
        sx, sy, sz = (self.DIM[0] / self.NX, self.DIM[1] / self.NY, self.DIM[2] / self.NZ)
        self.sub = (sx, sy, sz)
        cells = [(i, j, k) for j in range(self.NY) for i in range(self.NX) for k in range(self.NZ)]
        order = sorted(cells, key=lambda c: (-c[1], c[0], self.rng.random()))   # de arriba abajo, lado del escultor primero
        self.pieces = []
        nh = len(hits)
        per = [2, 2, 2]                      # trozos que arranca cada golpe antes del último
        idx = 0
        for h in range(nh):
            n = per[h] if h < nh - 1 else len(order) - idx
            for _ in range(n):
                if idx >= len(order): break
                i, j, k = order[idx]; idx += 1
                c = np.array([x - self.DIM[0] / 2 + (i + 0.5) * sx, (j + 0.5) * sy, z - self.DIM[2] / 2 + (k + 0.5) * sz])
                last = h == nh - 1
                sp = self.rng.uniform(2.5, 4.5) * (1.4 if last else 1.0)
                v = np.array([self.rng.uniform(0.2, 1.6) * (1 if i else 0.4), self.rng.uniform(2.5, 5.5),
                              self.rng.uniform(0.3, 1.2) * (1 if k else -0.8)]) * sp / 4
                self.pieces.append(dict(t=hits[h], c=c, v=v, s=self.rng.uniform(0.3, 0.5),
                                        rot=(self.rng.uniform(-9, 9), self.rng.uniform(-9, 9))))
        self.chips = []
        for h, th in enumerate(hits):
            n = 10 if h < nh - 1 else 26
            for _ in range(n):
                p0 = np.array([x - self.DIM[0] / 2 + 0.05, self.rng.uniform(0.6, 1.6), z + self.rng.uniform(-0.4, 0.4)])
                v = np.array([self.rng.uniform(-2.8, 1.5), self.rng.uniform(1.5, 5.0), self.rng.uniform(-1.0, 1.8)])
                self.chips.append(dict(t=th, c=p0, v=v, s=self.rng.uniform(0.05, 0.12),
                                       rot=(self.rng.uniform(-14, 14), self.rng.uniform(-14, 14))))

    def shake(self, t):
        a = 0.0
        for th in self.hits[:-1]:
            if 0 <= t - th < 0.35: a += 0.05 * math.exp(-(t - th) * 14) * math.sin((t - th) * 70)
        return a

    @staticmethod
    def _flying(R, out, p, t, col, half_scale=1.0, dims=None):
        a = t - p["t"]
        if a < 0: return False
        s = p["s"]; d = dims or (s, s, s)
        hh = d[1] / 2 * 0.8
        vy = p["v"][1]; y0 = p["c"][1]
        tl = (vy + math.sqrt(vy * vy + 2 * G * max(0.0, y0 - hh))) / G
        aa = min(a, tl)
        pos = p["c"] + p["v"] * aa + np.array([0, -0.5 * G * aa * aa, 0])
        if a > tl:
            sl = min(a - tl, 0.35)
            pos = pos + np.array([p["v"][0], 0, p["v"][2]]) * (sl - sl * sl / 0.7) * 0.5
            pos[1] = hh
        r1, r2 = p["rot"]
        M = T(*pos) @ Rx(r1 * aa) @ Rz(r2 * aa)
        if a > tl:       # al caer se asienta: el giro se queda en el múltiplo de 90° más cercano
            k = min(1.0, (a - tl) / 0.15)
            q1 = round(r1 * tl / (PI / 2)) * PI / 2; q2 = round(r2 * tl / (PI / 2)) * PI / 2
            M = T(*pos) @ Rx(lerp(r1 * tl, q1, k)) @ Rz(lerp(r2 * tl, q2, k))
        rbox(R, out, M, d, min(d) * 0.12, col, spec=0.3)
        return True

    def build(self, R, out, t, golpes_hechos=None):
        if t < self.hits[0] - 50: return
        removed = {id(p) for p in self.pieces if t >= p["t"]}
        revealed = t >= self.hits[-1]
        col = self.col
        sh = self.shake(t)
        sx, sy, sz = self.sub
        # estatua (dentro del bloque; se ve por los huecos)
        if t >= self.hits[0] - 0.01:
            estatua(R, out, self.x, self.z, self.q, col, t - self.hits[-1])
        for p in self.pieces:
            if id(p) in removed:
                d = (sx * p["s"], sy * p["s"], sz * p["s"])
                self._flying(R, out, p, t, col, dims=d)
            else:
                M = T(p["c"][0] + sh, p["c"][1], p["c"][2])
                rbox(R, out, M, (sx * 1.002, sy * 1.002, sz * 1.002), 0.006, col, spec=0.25)
        for c in self.chips:
            self._flying(R, out, c, t, col)

def estatua(R, out, x, z, q, col, since):
    """Busto de piedra. q (0..1): tosco -> pulido. since: segundos desde que se reveló (brillo)."""
    rng = random.Random(int(q * 1000) + 7)
    j = (1 - q)            # imperfección
    gold = q > 0.97
    spec = 0.3 + q * 0.6 if not gold else 1.6
    shin = 30 + q * 50 if not gold else 90
    emis = 0.0
    if gold: emis = 0.18 + 0.25 * math.exp(-max(0, since) * 1.5)
    elif since >= 0: emis = 0.35 * math.exp(-since * 4)
    kw = dict(spec=spec, shin=shin, emis=emis)
    dk = tuple(v * 0.78 for v in hexcol(col))
    rbox(R, out, T(x, 0.18, z), (1.1, 0.36, 1.0), 0.04, dk, spec=0.3)
    rbox(R, out, T(x, 0.38, z), (0.95, 0.06, 0.85), 0.02, dk, spec=0.3)
    r = 0.04 + 0.16 * q
    rbox(R, out, T(x + rng.uniform(-0.06, 0.06) * j, 0.68, z) @ Ry(rng.uniform(-0.15, 0.15) * j),
         (1.05 - 0.1 * j, 0.55, 0.6), r * 0.8, col, **kw)
    rbox(R, out, T(x, 1.0, z), (0.32, 0.18, 0.3), 0.05, col, **kw)
    hx = x + rng.uniform(-0.08, 0.08) * j; hy = 1.38 + rng.uniform(-0.05, 0.05) * j
    rot = Ry(-0.6 + rng.uniform(-0.25, 0.25) * j) @ Rz(rng.uniform(-0.2, 0.2) * j) @ Rx(rng.uniform(-0.15, 0.1) * j)
    H = T(hx, hy, z) @ rot
    lay = R.layer(("cara_est", round(q, 2)), lambda: cara_estatua(q))
    rbox(R, out, H, (0.62, 0.68, 0.6), r, col, tex=lay, **kw)
    if j > 0.5:      # bultos sin pulir
        for _ in range(4):
            rbox(R, out, H @ T(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)),
                 (0.22, 0.2, 0.2), 0.03, col, **kw)
    if q > 0.45:     # pelo tallado
        n = 3 + int(q * 6)
        for i in range(n):
            a = -0.9 + 1.8 * i / max(1, n - 1)
            rbox(R, out, H @ T(math.sin(a) * 0.3, 0.32 + 0.04 * math.cos(a * 2), math.cos(a) * 0.05 - 0.08),
                 (0.2, 0.14, 0.5), 0.06, col, **kw)
    if q > 0.7:      # orejas y laureles
        for s_ in (-1, 1):
            rbox(R, out, H @ T(s_ * 0.33, 0.0, -0.02), (0.06, 0.16, 0.1), 0.03, col, **kw)
    if gold:
        for i in range(7):
            a = -1.3 + i * 0.43
            rbox(R, out, H @ T(math.sin(a) * 0.36, 0.22, math.cos(a) * 0.3) @ Ry(a) @ Rz(0.5),
                 (0.08, 0.16, 0.05), 0.02, "#4f9a4a", spec=0.6, emis=0.1)

def grieta(R, out, x, y, z, n):
    """Pequeñas grietas en la cara frontal de un bloque (los golpecitos del perfeccionista)."""
    rng = random.Random(11)
    for i in range(n):
        px = x + rng.uniform(-0.3, 0.3); py = y + rng.uniform(-0.3, 0.3)
        for k in range(3):
            rbox(R, out, T(px + k * 0.06, py - k * 0.05, z) @ Rz(rng.uniform(-1, 1)), (0.14, 0.022, 0.02), 0.005, "#5c5546")

# ======================================================================= animación del escultor
def pose_mazo(t, hits, wl, rest=0.85):
    """Pose de golpear con el mazo. hits: tiempos de impacto. wl: duración de la carga (s)."""
    p = {"hold": "martillo"}
    tn = next((h for h in hits if h >= t), None)
    tp = next((h for h in reversed(hits) if h < t), None)
    sh = rest; lean = 0.05; knee = 0.15; bob = 0.0; twist = 0.0
    if tn is not None and t >= tn - wl[tn]:
        u = 1 - (tn - t) / wl[tn]
        if u < 0.72:
            k = 1 - (1 - u / 0.72) ** 2.2
            base = rest
            if tp is not None and t - tp < 0.3: base = 1.15
            sh = lerp(base, 3.15, k); lean = lerp(0.05, -0.16, k); twist = -0.18 * k
            knee = lerp(0.15, 0.05, k)
        else:
            v = (u - 0.72) / 0.28
            sh = lerp(3.15, 1.0, v ** 2.2); lean = lerp(-0.16, 0.42, v ** 2); twist = lerp(-0.18, 0.12, v)
            knee = lerp(0.05, 0.6, v ** 2); bob = -0.1 * v ** 2
    elif tp is not None and t - tp < 0.5:
        a = t - tp
        k = ss(0.06, 0.5, a)
        sh = lerp(1.0, rest, k) + 0.18 * math.sin(min(1.0, a / 0.16) * PI)
        lean = lerp(0.42, 0.05, k); knee = lerp(0.6, 0.15, k); bob = lerp(-0.1, 0.0, k); twist = lerp(0.12, 0, k)
    p.update(sh_r=sh, el_r=0.12, shz_r=0.05, sh_l=0.7 + 0.3 * lean, el_l=1.1, shz_l=0.15, lean=lean,
             hip_l=knee * 0.9 + 0.1, hip_r=knee * 0.4, knee_l=knee * 1.4, knee_r=knee * 0.8 + 0.2, bob=bob, twist=twist,
             head_x=-lean * 0.4)
    return p

def pose_tallar(t, hits, wl, rest=0.9, imp=1.5):
    """Golpe de martillo contra una pared vertical (tallar, picar un muro): carga por encima del hombro y golpe casi
    horizontal a la altura del pecho. imp: ángulo del hombro en el impacto (1.57 = brazo horizontal)."""
    p = {"hold": "martillo"}
    tn = next((h for h in hits if h >= t), None)
    tp = next((h for h in reversed(hits) if h < t), None)
    sh = rest; el = 0.5; lean = 0.0; twist = 0.0; knee = 0.15
    if tn is not None and t >= tn - wl[tn]:
        u = 1 - (tn - t) / wl[tn]
        if u < 0.7:                                              # carga: el martillo sube por detrás de la cabeza
            k = 1 - (1 - u / 0.7) ** 2.2
            base = imp if (tp is not None and t - tp < 0.3) else rest
            sh = lerp(base, 3.0, k); el = lerp(0.5, 1.2, k); lean = lerp(0.0, -0.12, k); twist = -0.3 * k
        else:                                                    # golpe: rápido, el codo se estira
            v = ((u - 0.7) / 0.3) ** 2
            sh = lerp(3.0, imp, v); el = lerp(1.2, 0.08, v); lean = lerp(-0.12, 0.14, v); twist = lerp(-0.3, 0.22, v)
            knee = lerp(0.15, 0.32, v)
    elif tp is not None and t - tp < 0.5:                        # rebote y vuelta al reposo
        a = t - tp; k = ss(0.06, 0.5, a)
        sh = lerp(imp, rest, k) + 0.12 * math.sin(min(1.0, a / 0.14) * PI); el = lerp(0.08, 0.5, k)
        lean = lerp(0.14, 0.0, k); twist = lerp(0.22, 0.0, k); knee = lerp(0.32, 0.15, k)
    p.update(sh_r=sh, el_r=el, shz_r=0.05, sh_l=0.75 + 0.4 * lean, el_l=1.2, shz_l=0.15, lean=lean,
             hip_l=knee * 0.9 + 0.1, hip_r=knee * 0.3, knee_l=knee * 1.3, knee_r=knee * 0.6 + 0.15, twist=twist,
             head_x=-lean * 0.3 + 0.05)
    return p

def pose_salto(t0, t1, t):
    """Salto/carrera corta entre bloques."""
    u = (t - t0) / (t1 - t0)
    s = math.sin(u * PI * 2)
    return dict(hip_l=s * 0.9, hip_r=-s * 0.9, knee_l=0.8, knee_r=0.8, lean=0.25, sh_l=-s * 0.8)

def pose_dibujar(t):
    return dict(hold="lapiz", sh_r=1.35 + 0.1 * math.sin(t * 13), shy_r=0.15 * math.sin(t * 9), el_r=0.35,
                shz_r=0.05, sh_l=0.25, el_l=1.4, shz_l=0.2, head_x=0.08 + 0.04 * math.sin(t * 3), lean=0.06)

# ======================================================================= guion -> línea de tiempo
def plan(g):
    P = float(g["periodo"]); B0 = float(g["primer_pulso"]); drop = int(g["caida"])
    beat = lambda b: B0 + b * P
    segs = []
    compas = int(g.get("compas", 8))
    b = drop
    for kind in g.get("segmentos", ["A", "P", "A", "P", "A"]):
        segs.append(dict(kind=kind, b0=b, b1=b + compas, t0=beat(b), t1=beat(b + compas))); b += compas
    segs.insert(0, dict(kind="intro", b0=0, b1=drop, t0=0.0, t1=beat(drop)))
    segs.append(dict(kind="outro", b0=b, b1=None, t0=beat(b), t1=float(g["duracion"])))
    return beat, segs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guion", nargs="?"); ap.add_argument("salida", nargs="?")
    ap.add_argument("--rapido", action="store_true"); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--fotos", default=None); ap.add_argument("--analizar", default=None)
    ap.add_argument("--desde", type=float, default=0.0); ap.add_argument("--hasta", type=float, default=None)
    args = ap.parse_args()
    if args.analizar:
        P, ph, caida = analizar(args.analizar)
        b = round((caida - ph) / P)
        print(json.dumps(dict(periodo=round(P, 5), bpm=round(60 / P, 1), primer_pulso=round(ph, 3),
                              caida_s=round(caida, 2), caida=int(b)), indent=1))
        return
    g = json.load(open(args.guion, encoding="utf-8"))
    beat, segs = plan(g)
    P = float(g["periodo"])
    W, H = (540, 960) if args.rapido else (1080, 1920)
    fps = args.fps; total = float(g["duracion"])
    sc = W / 1080
    # ---------------- personajes
    chars = {k: make_character(k, dict(v, **({"estilo": g["estilo"]} if g.get("estilo") and "estilo" not in v else {})))
             for k, v in g["personajes"].items()}
    AC, PF = chars["accion"], chars["perfeccionista"]
    plano2d = g.get("estilo") == "palito2d"
    # ---------------- golpes, bloques y estatuas
    hits = []; blocks = []; wl = {}
    BX0, BSTEP, ZB = 2.6, 2.7, 0.0
    a_segs = [s for s in segs if s["kind"] == "A"]
    n_blocks = 2 * len(a_segs)
    for si, s in enumerate(a_segs):
        for bi in range(2):
            i = 2 * si + bi
            hs = [beat(s["b0"] + bi * 4 + k) for k in range(4)]
            q = 0.1 + 0.9 * i / max(1, n_blocks - 1)
            blocks.append(BloqueTallado(BX0 + i * BSTEP, ZB, i, q, hs, gold=i == n_blocks - 1))
            for k, h in enumerate(hs):
                hits.append(h); wl[h] = 0.78 * P
    wl[hits[0]] = beat(a_segs[0]["b0"]) - beat(a_segs[0]["b0"] - 4)      # la carga lenta antes de la caída
    hits.sort()
    def stand_x(i): return BX0 + i * BSTEP - 1.62

    def accion_state(t):
        """(x, y, pose, cara) del que actúa."""
        # bloque actual: el último cuyo primer golpe ya pasó (o el primero de su segmento)
        cur = 0
        for i, bl in enumerate(blocks):
            seg_start = next(s["t0"] for s in a_segs if s["b0"] <= round((bl.hits[0] - beat(0)) / P) < s["b1"])
            if t >= seg_start - 1e-6 and (i % 2 == 0 or t >= bl.hits[0] - P):
                cur = i
        x = stand_x(cur); y = 0.0
        bl = blocks[cur]
        pose = pose_mazo(t, hits, wl)
        if cur % 2 == 1 and blocks[cur - 1].hits[-1] <= t < bl.hits[0]:
            t0, t1 = blocks[cur - 1].hits[-1] + 0.06, bl.hits[0] - 0.1
            k = ss(t0, t1, t)
            x = lerp(stand_x(cur - 1), stand_x(cur), k)
            y = 0.45 * math.sin(min(1, max(0, (t - t0) / (t1 - t0))) * PI)
            pose.update({kk: v for kk, v in pose_salto(t0, t1, t).items() if kk.startswith(("hip", "knee"))})
        cara = "enojado"
        if t < segs[0]["t1"] - 2 * P: cara = "sospecha"
        last = segs[-1]
        if t >= last["t0"]:
            a = t - last["t0"]
            cara = "feliz" if a < 1.2 else "risa"
            k = ss(0.2, 0.8, a)
            pose = dict(hold="martillo", sh_r=lerp(1.0, 2.9, k), shz_r=0.2 * k, el_r=0.15, sh_l=lerp(0.7, 2.7, k),
                        shz_l=0.35 * k, el_l=0.2, bob=0.06 * k * abs(math.sin(a * 4)), lean=-0.05 * k)
        return x, y, pose, cara

    # ---------------- perfeccionista: planos, golpecitos y bolas de papel
    PX, PZ = -2.45, 0.35
    EX, EZ = -1.45, 0.95
    BPX = -3.8
    p_segs = [s for s in segs if s["kind"] == "P"]
    taps = []; tears = []
    for s in p_segs:
        taps.append(beat(s["b0"] + 5)); tears.append(beat(s["b0"] + 7))
    balls = []
    rngb = random.Random(5)
    for k in range(6):
        balls.append(dict(t=-10, c=np.array([PX + rngb.uniform(-1.6, 0.2), 0.1, PZ + rngb.uniform(-0.6, 0.7)]),
                          v=np.zeros(3), s=0.17, rot=(0, 0)))
    for k, tt in enumerate(tears):
        balls.append(dict(t=tt + 0.1, c=np.array([PX + 0.4, 1.6, PZ + 0.2]),
                          v=np.array([rngb.uniform(-2.2, -1.2), rngb.uniform(2.0, 3.0), rngb.uniform(-0.6, 0.4)]),
                          s=0.17, rot=(rngb.uniform(-8, 8), rngb.uniform(-8, 8))))

    def perf_state(t):
        """(yaw, pose, cara, version, progreso, x)"""
        x = PX
        seg = next((s for s in p_segs if s["t0"] <= t < s["t1"]), None)
        n_tears = sum(1 for tt in tears if t >= tt)
        version = 11 + n_tears * 8 + (int(t * 1.7) if seg is None else 0) % 1
        yaw_easel = 1.05; yaw_block = -1.45
        if seg is None:
            prog = 0.35 + 0.6 * ((t * 0.11) % 1.0) if t < segs[-1]["t0"] else 1.0
            pose = pose_dibujar(t)
            cara = "pensativo"
            if t >= segs[-1]["t0"]:
                a = t - segs[-1]["t0"]
                pose = dict(hold="lapiz", sh_r=0.3, el_r=0.6, head_y=-0.5 * ss(0.5, 1.2, a), head_x=-0.05)
                cara = "shock" if a > 1.0 else "pensativo"
                return yaw_easel - 0.9 * ss(0.4, 1.4, a), pose, cara, version, 1.0, x
            return yaw_easel, pose, cara, version, prog, x
        j = (t - seg["t0"]) / P
        yaw = yaw_easel; pose = pose_dibujar(t); cara = "pensativo"; prog = min(1.0, 0.25 + j / 3.5 * 0.75)
        if 3.4 <= j < 6.6:
            k = ss(3.4, 4.0, j) - ss(6.0, 6.6, j)
            yaw = lerp(yaw_easel, yaw_block, k)
            x = lerp(PX, PX - 0.55, k)
            tap = seg["t0"] + 5 * P
            a = t - tap
            pose = dict(hold="cincel", sh_r=1.25 + (0.25 * ss(-0.4, -0.05, a) - 0.25 * ss(-0.05, 0.0, a) if a < 0.4 else 0),
                        el_r=0.5, sh_l=0.3, el_l=0.3, lean=0.1)
            cara = "pensativo" if j < 5.3 else "incomodo"
            if 5.3 <= j < 6.4:
                pose["head_y"] = 0.35 * math.sin((j - 5.3) * PI * 3)
            prog = 1.0
        elif j >= 6.6:
            tt = seg["t0"] + 7 * P
            a = t - tt
            if a < 0:
                pose = dict(hold="lapiz", sh_r=1.6 + 0.5 * ss(-0.25, 0, a), shy_r=-0.4, el_r=0.3, sh_l=0.4, el_l=0.6)
                cara = "enojado"; prog = 1.0
            else:
                k = ss(0, 0.18, a)
                pose = dict(hold="lapiz", sh_r=lerp(2.1, 0.6, k), shy_r=lerp(-0.4, 0.6, k), el_r=0.3, sh_l=0.4, el_l=0.6)
                cara = "triste" if a < 0.35 else "pensativo"; prog = 0.0 if a < 0.3 else min(1.0, (a - 0.3) * 0.5)
        return yaw, pose, cara, version, prog, x

    # ---------------- render
    R = Renderer(W, H, samples=4 if not args.rapido else 2, shadow_size=2048 if not args.rapido else 1024)
    ov = Overlay(W, H)
    static, torches, windows = build_estudio(R)
    env = dict(ENVS["interior"])
    env.update(sun_dir=(0.38, 0.8, 0.62), sun_col=(1.0, 0.8, 0.6), amb_sky=(0.36, 0.4, 0.6), amb_gnd=(0.15, 0.14, 0.18),
               fill=0.26, sky_top=ENVS["noche"]["sky_top"], sky_hor=ENVS["noche"]["sky_hor"], cloud=(0.1, 0.1, 0.15),
               night=1, fog=0.0)
    tmp = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_reel"); os.makedirs(tmp, exist_ok=True)
    wav = build_audio(g, hits, blocks, taps, tears, segs, beat, total, tmp)
    t_a = args.desde; t_b = args.hasta or total
    nframes = int(round((t_b - t_a) * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-ss", f"{t_a:.3f}", "-i", wav, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18" if not args.rapido else "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", args.salida], stdin=subprocess.PIPE)
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)
    fx2 = []
    for bl in blocks:
        for k, th in enumerate(bl.hits):
            big = k == len(bl.hits) - 1
            c = np.array([bl.x - 0.6, 1.1, bl.z + 0.2])
            fx2.append(dict(tipo="chispas", t0=th, c=c, n=22 if big else 12, seed=int(th * 100)))
            fx2.append(dict(tipo="polvo", t0=th, c=np.array([bl.x - 0.3, 0.9 if not big else 0.6, bl.z + 0.2]),
                            n=10 if not big else 22, seed=int(th * 100) + 1, col=bl.col, life=0.9 if not big else 1.4,
                            r=0.6 if not big else 1.1))
            if big:
                fx2.append(dict(tipo="destellos", t0=th + 0.05, c=np.array([bl.x, 1.2, bl.z]), n=10 if not bl.gold else 26,
                                seed=int(th * 10) + 3, life=1.2 if not bl.gold else 99, gold=bl.gold))
    for tp_ in taps:
        fx2.append(dict(tipo="polvo", t0=tp_, c=np.array([BPX + 0.6, 1.2, PZ - 0.1]), n=4, seed=int(tp_ * 100),
                        col="#cdb48a", life=0.6, r=0.25))
    gold = blocks[-1]
    counter_t = [bl.hits[-1] for bl in blocks]
    t_start = time.time()
    shots = camera_plan(segs, blocks, beat, P)
    for fi in range(nframes):
        t = t_a + fi / fps
        seg = next(s for s in segs if s["t0"] <= t < s["t1"]) if t < segs[-1]["t1"] else segs[-1]
        dyn = defaultdict(list)
        # antorchas que parpadean
        for (x, y, z) in torches:
            f = 0.85 + 0.15 * math.sin(t * 17 + x) * math.sin(t * 7.3 + x * 2)
            s_ = 1.0 if y > 2 else 0.35
            mesh_inst(R, dyn, "llama", lambda: mesh_lathe([(0.0, 0), (0.12, 0.08), (0.13, 0.18), (0.08, 0.32), (0.0, 0.48)],
                                                          seg=12), T(x, y - 0.02, z) @ Rz(0.08 * math.sin(t * 9 + x)) @ S(s_ * f, s_ * (0.8 + 0.4 * f), s_ * f),
                      (1.0, 0.55, 0.15), (0.15, 0.3, 0.15), scl=(1, 1, 1), emis=1.0)
            mesh_inst(R, dyn, "llama2", lambda: mesh_lathe([(0.0, 0), (0.06, 0.05), (0.06, 0.12), (0.0, 0.26)], seg=10),
                      T(x, y, z) @ S(s_, s_ * f, s_), (1.0, 0.93, 0.6), (0.08, 0.15, 0.08), emis=1.0)
        # bloques del que actúa (los futuros, enteros; los pasados, estatuas)
        for bl in blocks:
            bl.build(R, dyn, t)
        # que actúa
        ax, ay, apose, acara = accion_state(t)
        if not plano2d: AC.build(R, dyn, T(ax, ay, 0.05) @ Ry(PI / 2), apose, acara, 0, t)
        # perfeccionista
        yaw, ppose, pcara, ver, prog, px = perf_state(t)
        if not plano2d: PF.build(R, dyn, T(px, 0, PZ) @ Ry(yaw), ppose, pcara, 0, t)
        perfect = t >= segs[-1]["t0"]
        lay = R.layer(("plano", ver, round(prog * 12), perfect), lambda: plano_img(ver, round(prog * 12) / 12, perfect))
        easel(R, dyn, EX, EZ, -0.93, lay)
        nt = sum(1 for x in taps if t >= x)
        mesh_inst(R, dyn, ("bloque_pf", nt), lambda: mesh_busto(0.03 + 0.03 * nt, 0.2, 77), T(BPX, 0, PZ - 0.25) @ Ry(0.3),
                  "#cdb48a", (0.62, 0.92, 0.62), pat="piedra", col2="#9c8460", pp=(2.2, 0, 0), spec=0.3)
        for b_ in balls:
            if t >= b_["t"]:
                b_.setdefault("seed", int(b_["c"][0] * 10) % 10)
                piedra_volando(R, dyn, dict(b_, s=b_["s"] * 1.5), t, "#efe9dc", "#cfc8b8")
        # cámara
        eye, tgt, fov = camera_at(shots, t, ax, blocks)
        # golpes: temblor y "zoom"
        th = max((h for h in hits if h <= t), default=None)
        if th is not None and t - th < 0.4:
            a = t - th; big = any(abs(bl.hits[-1] - th) < 1e-6 for bl in blocks)
            amp = (0.09 if big else 0.05) * math.exp(-a * 11)
            eye = eye + np.array([math.sin(t * 91) * amp, math.sin(t * 77) * amp, 0])
            fov *= 1 - (0.07 if big else 0.04) * math.exp(-a * 9)
        img, vp = R.render(merge(static, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=tgt * [1, 0, 1],
                           shadow_extent=11, ao=1.0, dof=0.55, focus=float(np.linalg.norm(eye - tgt)))
        img = ov.grade(img).convert("RGBA")
        luz_2d(img, vp, fov, t, torches, windows, gold, sc)
        fx_2d(img, vp, fov, t, fx2, "detras")
        if plano2d:
            draw_stick2d(img, vp, eye, fov, *stick_points(T(px, 0, PZ) @ Ry(yaw), ppose))
            Ja, ha = stick_points(T(ax, ay, 0.05) @ Ry(PI / 2), apose)
            trail = None
            if ha and ha[0] == "martillo":
                tr = []
                for k in range(7, -1, -1):
                    tk = t - k * 0.018
                    x_, y_, p_, _ = accion_state(tk)
                    _, h_ = stick_points(T(x_, y_, 0.05) @ Ry(PI / 2), p_)
                    if h_ and h_[0] == "martillo":
                        q = vp @ np.array([*(h_[3] + h_[4]) / 2, 1.0])
                        if q[3] > 0.05: tr.append(((q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H, q[3]))
                if len(tr) > 2 and math.hypot(tr[-1][0] - tr[0][0], tr[-1][1] - tr[0][1]) > 0.12 * W: trail = tr
            draw_stick2d(img, vp, eye, fov, Ja, ha, trail)
        fx_2d(img, vp, fov, t, fx2, "delante")
        # destello del impacto
        if th is not None and t - th < 0.16 and seg["kind"] in ("A", "outro", "intro"):
            bl = next(b for b in blocks if th in b.hits)
            pt = proj(vp, (bl.x - 0.62, 1.1, bl.z + 0.2), W, H)
            if pt: burst(img, pt, t - th, sc * (1.5 if th == bl.hits[-1] else 1.0), seed=int(th * 100))
        if th is not None and th == hits[0] and t - th < 0.3:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(230 * (1 - (t - th) / 0.3)))))
        rv = max((b.hits[-1] for b in blocks if b.hits[-1] <= t), default=None)
        if rv is not None and t - rv < 0.25:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 230, 170, int(90 * (1 - (t - rv) / 0.25)))))
        # transiciones en barrido en cada corte de segmento
        for s in segs[1:]:
            d = t - s["t0"]
            if -0.1 < d < 0:
                img = ov.whip(img, (1 + d / 0.1) ** 2, -1)
            elif 0 <= d < 0.12:
                img = ov.whip(img, (1 - d / 0.12) ** 2, 1)
        img = ov.grain(img, fi, 0.02)
        # textos
        textos(ov, img, g, seg, segs, t, beat, P, counter_t, sc)
        frame = img.convert("RGB")
        ff.stdin.write(frame.tobytes())
        if args.fotos and fi % int(fps * 0.5) == 0:
            frame.resize((W // 2, H // 2)).save(os.path.join(args.fotos, f"f_{t:05.2f}.jpg"), quality=80)
        if fi % (fps * 2) == 0:
            print(f"  {t:5.1f}s / {t_b:.1f}s  ({time.time() - t_start:.0f}s)", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"✔ Listo: {args.salida}  ({time.time() - t_start:.0f}s)")


# ======================================================================= palitos 2D (como el vídeo de referencia)
def stick_points(root, pose):
    """Esqueleto del palito en 3D (mismas medidas que world.Stickman). Devuelve puntos y el objeto en la mano."""
    P = pose.get
    base = root @ T(0, P("bob", 0.0), 0)
    pt = lambda M, x=0, y=0, z=0: (M @ np.array([x, y, z, 1.0]))[:3]
    J = {}
    for side, sx in (("l", 1), ("r", -1)):
        hip = base @ T(sx * 0.09, 0.92, 0) @ Rx(-P("hip_" + side, 0.0)) @ Rz(sx * P("hipz_" + side, 0.0))
        knee = hip @ T(0, -0.44, 0) @ Rx(P("knee_" + side, 0.0))
        J["cadera_" + side] = pt(hip); J["rodilla_" + side] = pt(knee)
        J["pie_" + side] = pt(knee, 0, -0.43, 0); J["punta_" + side] = pt(knee, 0, -0.45, 0.16)
    tor = base @ T(0, 0.92, 0) @ Ry(P("twist", 0.0)) @ Rx(P("lean", 0.0)) @ Rz(P("sway", 0.0))
    J["pelvis"] = pt(tor); J["cuello"] = pt(tor, 0, 0.66, 0)
    hold = None
    for side, sx in (("l", 1), ("r", -1)):
        sh = tor @ T(sx * 0.05, 0.6, 0) @ Rz(sx * P("shz_" + side, 0.06)) @ Rx(-P("sh_" + side, 0.0)) \
             @ Ry(sx * P("shy_" + side, 0.0))
        el = sh @ T(0, -0.38, 0) @ Rx(-P("el_" + side, 0.0))
        J["hombro_" + side] = pt(sh); J["codo_" + side] = pt(el); J["mano_" + side] = pt(el, 0, -0.39, 0)
        if side == "r" and P("hold"):
            Hm = el @ T(0, -0.47, 0)
            it = P("hold")
            if it == "martillo":
                hold = ("martillo", pt(Hm, 0, 0.06, 0), pt(Hm, 0, -0.5, 0), pt(Hm, 0, -0.56, -0.25), pt(Hm, 0, -0.56, 0.25))
            elif it == "pico":
                hold = ("pico", pt(Hm, 0, 0.08, 0), pt(Hm, 0, -0.56, 0), pt(Hm, 0, -0.5, -0.36), pt(Hm, 0, -0.6, 0),
                        pt(Hm, 0, -0.5, 0.36))
            elif it in ("lapiz", "cincel"):
                hold = (it, pt(Hm, 0, 0.0, 0.03), pt(Hm, 0, -0.32 if it == "lapiz" else -0.4, 0.03))
    neck = tor @ T(0, 0.7, 0) @ Ry(P("head_y", 0.0)) @ Rx(P("head_x", 0.0)) @ Rz(P("head_z", 0.0))
    J["cabeza"] = pt(neck, 0, 0.33, 0)
    return J, hold

INK_DEF = (22, 20, 26)

def _pr(vp, p, W, H):
    q = vp @ np.array([*p, 1.0])
    if q[3] <= 0.05: return None
    return ((q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H, q[3])

def draw_stick2d(img, vp, eye, fov, J, hold, trail=None, color=(245, 245, 242), ink=None):
    """Palito plano de un solo color: todo el cuerpo es una silueta con un único contorno (sin juntas visibles).
    color: relleno del cuerpo; ink: color del contorno (por defecto tinta oscura)."""
    INK2 = tuple(ink) if ink else INK_DEF
    W, H = img.size
    foc = H / 2 / math.tan(math.radians(fov) / 2)
    P2 = {k: _pr(vp, v, W, H) for k, v in J.items()}
    if any(v is None for v in P2.values()): return
    hp = [_pr(vp, p, W, H) for p in hold[1:]] if hold else []
    if any(v is None for v in hp): hp = []; hold = None
    pts = list(P2.values()) + hp + (trail or [])
    pad = 0.5 * foc / P2["pelvis"][2]
    x0 = int(max(0, min(p[0] for p in pts) - pad)); y0 = int(max(0, min(p[1] for p in pts) - pad))
    x1 = int(min(W, max(p[0] for p in pts) + pad)); y1 = int(min(H, max(p[1] for p in pts) + pad))
    if x1 <= x0 + 2 or y1 <= y0 + 2: return
    SS = 3
    lay = Image.new("RGBA", ((x1 - x0) * SS, (y1 - y0) * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tp = lambda v: ((v[0] - x0) * SS, (v[1] - y0) * SS)
    wpx = lambda v, r: max(2.0, r * foc / v[2] * SS)
    ol = max(3.0, 0.024 * foc / P2["pelvis"][2] * SS)           # grosor del contorno
    def capsule(A_, B_, w, col):
        d.line([tp(A_), tp(B_)], fill=col, width=int(round(w)))
        for v in (A_, B_):
            x, y = tp(v); d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)
    # sombra suave en el suelo
    fl = [_pr(vp, np.array([J["pelvis"][0], 0.01, J["pelvis"][2]]) + o, W, H) for o in
          (np.array([-0.4, 0, 0]), np.array([0.4, 0, 0]), np.array([0, 0, -0.2]), np.array([0, 0, 0.2]))]
    if all(fl):
        xs_ = [tp(v)[0] for v in fl]; ys_ = [tp(v)[1] for v in fl]
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([min(xs_), min(ys_), max(xs_), max(ys_)], fill=(0, 0, 0, 110))
        lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * SS)))
    # estela del mazo: arco blanco que se afina
    if trail and len(trail) > 2:
        for i in range(len(trail) - 1):
            k = (i + 1) / len(trail)
            d.line([tp(trail[i]), tp(trail[i + 1])], fill=(255, 255, 255, int(170 * k)),
                   width=int(wpx(trail[i], 0.16) * (0.2 + 0.8 * k)))
    LIMB, TORSO = 0.11, 0.13
    segs_ = []
    for s_ in ("l", "r"):
        segs_ += [("cadera_" + s_, "rodilla_" + s_, LIMB), ("rodilla_" + s_, "pie_" + s_, LIMB),
                  ("pie_" + s_, "punta_" + s_, LIMB * 0.85), ("hombro_" + s_, "codo_" + s_, LIMB * 0.92),
                  ("codo_" + s_, "mano_" + s_, LIMB * 0.92)]
    segs_ += [("pelvis", "cuello", TORSO), ("cadera_l", "cadera_r", TORSO), ("hombro_l", "hombro_r", LIMB)]
    hr = 0.25 * foc / P2["cabeza"][2] * SS; hx, hy = tp(P2["cabeza"])
    near_r = P2["hombro_r"][2] < P2["hombro_l"][2]
    def tool(outline):
        if not hold: return
        if hold[0] == "pico":
            for (A_, B_, r, col) in ((hp[0], hp[1], 0.045, (126, 84, 50)), (hp[2], hp[3], 0.06, (150, 156, 168)),
                                     (hp[3], hp[4], 0.06, (150, 156, 168))):
                w = wpx(A_, r)
                capsule(A_, B_, w + 2 * ol if outline else w, INK2 + (255,) if outline else col + (255,))
            return
        if hold[0] == "martillo":
            for (A_, B_, r, col) in ((hp[0], hp[1], 0.045, (126, 84, 50)), (hp[2], hp[3], 0.15, (88, 94, 106))):
                w = wpx(A_, r)
                capsule(A_, B_, w + 2 * ol if outline else w, INK2 + (255,) if outline else col + (255,))
        else:
            w = wpx(hp[0], 0.03); col = (240, 190, 50) if hold[0] == "lapiz" else (170, 178, 190)
            capsule(hp[0], hp[1], w + 2 * ol if outline else w, INK2 + (255,) if outline else col + (255,))
    if not near_r: tool(True); tool(False)
    # pasada 1: contorno de todo el cuerpo; pasada 2: relleno de un solo color (las juntas desaparecen)
    for outline in (True, False):
        col = INK2 + (255,) if outline else color + (255,)
        for A_, B_, r in segs_:
            w = (wpx(P2[A_], r) + wpx(P2[B_], r)) / 2
            capsule(P2[A_], P2[B_], w + 2 * ol if outline else w, col)
        rr = hr + (ol if outline else 0)
        d.ellipse([hx - rr, hy - rr, hx + rr, hy + rr], fill=col)
    if near_r: tool(True); tool(False)
    lay = lay.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    img.alpha_composite(lay, (x0, y0))

def ocluir(capa, R, vp, fov, J, hold=None, margen=0.22):
    """Tapa el palito 2D (ya dibujado en «capa», del tamaño del fotograma) allí donde la escena 3D está más cerca de la
    cámara: rocas, escaleras o el bloque delante de él. Usa la profundidad del último render (R.profundidad())."""
    zb = R.profundidad() if R is not None else None
    if zb is None: return capa
    W, H = capa.size; dh, dw = zb.shape
    P2 = {k: _pr(vp, v, dw, dh) for k, v in J.items()}
    if any(v is None for v in P2.values()): return capa
    segs_ = []
    for s_ in ("l", "r"):
        segs_ += [("cadera_" + s_, "rodilla_" + s_), ("rodilla_" + s_, "pie_" + s_), ("pie_" + s_, "punta_" + s_),
                  ("hombro_" + s_, "codo_" + s_), ("codo_" + s_, "mano_" + s_)]
    segs_ += [("pelvis", "cuello"), ("cadera_l", "cadera_r"), ("hombro_l", "hombro_r"), ("cuello", "cabeza")]
    foc = dh / 2 / math.tan(math.radians(fov) / 2)
    items = [(P2[a_], P2[b_], 0.13) for a_, b_ in segs_]
    if hold:
        hp = [_pr(vp, p, dw, dh) for p in hold[1:]]
        if all(hp): items += [(hp[i], hp[i + 1], 0.16) for i in range(len(hp) - 1)]
    zi = Image.new("F", (dw, dh), 0.0); d = ImageDraw.Draw(zi)
    for A_, B_, r in sorted(items, key=lambda it: -(it[0][2] + it[1][2])):       # de lejos a cerca
        z = (A_[2] + B_[2]) / 2; w = max(2, int(r * 2.6 * foc / max(z, 0.1)))
        d.line([A_[:2], B_[:2]], fill=float(z), width=w)
        for v in (A_, B_): d.ellipse([v[0] - w / 2, v[1] - w / 2, v[0] + w / 2, v[1] + w / 2], fill=float(z))
    c = P2["cabeza"]; rr = 0.25 * 1.5 * foc / c[2]
    d.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], fill=float(c[2]))
    zs = np.asarray(zi)
    tap = (zs > 0) & (zb < zs - margen)
    if not tap.any(): return capa
    m = Image.fromarray((tap * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.2))
    a = np.asarray(capa).copy()
    a[..., 3] = (a[..., 3].astype(np.float32) * (1 - np.asarray(m, np.float32) / 255)).astype(np.uint8)
    return Image.fromarray(a, "RGBA")

def mezclar_poses(estado, cortes, dur=0.22):
    """Envuelve una función estado(t) -> (x, y, yaw, pose, extra) para que en cada corte de la historia la postura
    y la posición se fundan durante «dur» segundos en vez de saltar de golpe (adiós a los tirones)."""
    cortes = sorted(cortes)
    def f(t):
        cur = estado(t)
        c = next((c for c in reversed(cortes) if c <= t < c + dur), None)
        if c is None: return cur
        prev = estado(c - 1e-3); k = ss(0, dur, t - c)
        x = lerp(prev[0], cur[0], k); y = lerp(prev[1], cur[1], k)
        dy = (cur[2] - prev[2] + math.pi) % (2 * math.pi) - math.pi
        pose = dict(cur[3])
        for key in set(prev[3]) | set(cur[3]):
            a_, b_ = prev[3].get(key, 0.0), cur[3].get(key, 0.0)
            if isinstance(a_, (int, float)) and isinstance(b_, (int, float)): pose[key] = lerp(a_, b_, k)
        return (x, y, prev[2] + dy * k, pose) + tuple(cur[4:])
    return f

# ------------------------------------------------------------------ luz y partículas en 2D
_SPR = {}
def _sprite(kind, n=128):
    if kind not in _SPR:
        yy, xx = np.mgrid[0:n, 0:n]; d = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) / (n / 2)
        if kind == "glow": a = np.clip(1 - d, 0, 1) ** 2.2
        else: a = np.exp(-(d / 0.55) ** 2) * (d < 1)
        _SPR[kind] = a.astype(np.float32)
    return _SPR[kind]

def _add_glow(arr, x, y, r, col, k):
    """Suma luz (aditivo) en arr (float32 HxWx3)."""
    H, W = arr.shape[:2]; r = int(r)
    if r < 2 or x + r < 0 or y + r < 0 or x - r >= W or y - r >= H: return
    spr = np.asarray(Image.fromarray((_sprite("glow") * 255).astype(np.uint8)).resize((2 * r, 2 * r), Image.BILINEAR),
                     np.float32) / 255
    xa, ya = int(x) - r, int(y) - r
    sx0, sy0 = max(0, -xa), max(0, -ya); sx1, sy1 = min(2 * r, W - xa), min(2 * r, H - ya)
    arr[ya + sy0:ya + sy1, xa + sx0:xa + sx1] += spr[sy0:sy1, sx0:sx1, None] * np.array(col, np.float32) * k

def _soft(img, x, y, r, col, alpha):
    r = int(r)
    if r < 1 or alpha <= 0.01: return
    a = (_sprite("blob") * 255 * alpha).astype(np.uint8)
    spr = Image.fromarray(a).resize((2 * r, 2 * r), Image.BILINEAR)
    lay = Image.new("RGBA", (2 * r, 2 * r), tuple(col) + (0,)); lay.putalpha(spr)
    img.alpha_composite(lay, (int(x) - r, int(y) - r)) if 0 <= int(x) - r and 0 <= int(y) - r and \
        int(x) + r <= img.width and int(y) + r <= img.height else _paste_clip(img, lay, int(x) - r, int(y) - r)

def _paste_clip(img, lay, x, y):
    bx0, by0 = max(0, -x), max(0, -y); bx1, by1 = min(lay.width, img.width - x), min(lay.height, img.height - y)
    if bx1 > bx0 and by1 > by0:
        img.alpha_composite(lay.crop((bx0, by0, bx1, by1)), (x + bx0, y + by0))

def luz_2d(img, vp, fov, t, torches, windows, gold, sc):
    W, H = img.size; foc = H / 2 / math.tan(math.radians(fov) / 2)
    # haces de luna desde los ventanales (capa pequeña, desenfocada y sumada)
    sw, sh_ = W // 4, H // 4
    lay = Image.new("L", (sw, sh_), 0); d = ImageDraw.Draw(lay)
    dirv = np.array([0.18, -0.62, 1.0]); dirv /= np.linalg.norm(dirv)
    for (wx0, wx1, wy0, wy1, wz) in windows:
        pts3 = [np.array(p) for p in ((wx0, wy0, wz), (wx1, wy0, wz), (wx1, wy1, wz), (wx0, wy1, wz))]
        poly = []
        for p in pts3 + [p + dirv * 6.5 for p in pts3]:
            q = _pr(vp, p, W, H)
            if q is None: poly = []; break
            poly.append((q[0] / 4, q[1] / 4))
        if len(poly) == 8:
            hull = _hull(poly)
            d.polygon(hull, fill=34)
    lay = lay.filter(ImageFilter.GaussianBlur(10))
    arr = np.asarray(img.convert("RGB"), np.float32)
    beam = np.asarray(lay.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
    arr += beam * np.array([120, 150, 230], np.float32)
    # resplandor de las llamas
    for (x, y, z) in torches:
        q = _pr(vp, (x, y + 0.15, z), W, H)
        if q:
            f = 0.85 + 0.15 * math.sin(t * 13 + x * 3)
            _add_glow(arr, q[0], q[1], (1.9 if y > 2 else 0.8) * foc / q[2], (255, 150, 60), 0.55 * f)
    # brillo de la estatua de oro
    if t >= gold.hits[-1]:
        a = t - gold.hits[-1]
        q = _pr(vp, (gold.x, 1.3, gold.z), W, H)
        if q: _add_glow(arr, q[0], q[1], 2.2 * foc / q[2], (255, 200, 80), 0.35 + 0.5 * math.exp(-a * 2) + 0.06 * math.sin(a * 5))
    img.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)))
    # motas de polvo flotando en la luz
    rng = random.Random(3)
    dd = ImageDraw.Draw(img)
    for i in range(140):
        p = np.array([rng.uniform(-8, 22), rng.uniform(0.3, 5.5), rng.uniform(-2.8, 3.0)])
        p += np.array([0.25 * math.sin(t * 0.4 + i), 0.12 * math.sin(t * 0.3 + i * 1.7), 0.2 * math.cos(t * 0.35 + i)])
        q = _pr(vp, p, W, H)
        if q and 0 < q[0] < W and 0 < q[1] < H:
            r = max(1.0, 0.018 * foc / q[2]); a = int(90 + 80 * math.sin(t * 2 + i))
            dd.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=(220, 225, 255, max(0, a)))

def _hull(P):
    P = sorted(set(P))
    if len(P) < 3: return P
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def fx_2d(img, vp, fov, t, fx2, capa):
    W, H = img.size; foc = H / 2 / math.tan(math.radians(fov) / 2)
    d = ImageDraw.Draw(img)
    for f in fx2:
        a = t - f["t0"]
        if a < 0: continue
        rng = random.Random(f["seed"])
        if f["tipo"] == "polvo" and capa == "detras":
            life = f.get("life", 1.0)
            if a > life: continue
            base = np.array(hexcol(f.get("col", "#cccccc"))) * 255
            col = tuple(int(min(255, v * 0.55 + 70)) for v in base)
            for i in range(f["n"]):
                ang = rng.uniform(0, 2 * PI); sp = rng.uniform(0.6, 1.8) * f.get("r", 1.0)
                v = np.array([math.cos(ang) * sp, rng.uniform(0.2, 0.9), math.sin(ang) * sp * 0.7])
                k = (1 - math.exp(-3.5 * a)) / 3.5
                p = f["c"] + v * k + np.array([0, -0.3 * k, 0])
                q = _pr(vp, p, W, H)
                if not q: continue
                rr = (0.14 + 0.45 * f.get("r", 1.0) * (a / life) ** 0.5) * rng.uniform(0.7, 1.3)
                _soft(img, q[0], q[1], rr * foc / q[2], col, 0.38 * (1 - a / life) ** 1.4)
        elif f["tipo"] == "chispas" and capa == "delante":
            if a > 0.3: continue
            for i in range(f["n"]):
                dv = np.array([rng.uniform(-1.4, 0.4), rng.uniform(-0.2, 1.2), rng.uniform(-0.6, 1.0)])
                dv /= np.linalg.norm(dv); sp = rng.uniform(4, 9)
                p1 = f["c"] + dv * sp * a + np.array([0, -4 * a * a, 0])
                p0 = f["c"] + dv * sp * max(0, a - 0.035)
                q0, q1 = _pr(vp, p0, W, H), _pr(vp, p1, W, H)
                if q0 and q1:
                    k = 1 - a / 0.3
                    d.line([q0[:2], q1[:2]], fill=(255, int(200 + 55 * k), int(120 + 120 * k), int(255 * k)),
                           width=max(1, int(0.03 * foc / q1[2])))
        elif f["tipo"] == "destellos" and capa == "delante":
            life = f.get("life", 1.2)
            if a > life: continue
            for i in range(f["n"]):
                ph = rng.uniform(0, 2 * PI); per = rng.uniform(0.6, 1.4)
                p = f["c"] + np.array([rng.uniform(-0.7, 0.7), rng.uniform(-0.6, 0.8), rng.uniform(-0.3, 0.6)])
                q = _pr(vp, p, W, H)
                if not q: continue
                tw = max(0.0, math.sin(a * 2 * PI / per + ph))
                if not f.get("gold"): tw *= max(0.0, 1 - a / life)
                r = (0.07 + 0.08 * tw) * foc / q[2] * min(1, a * 6)
                if r < 1.5: continue
                x, y = q[0], q[1]; w_ = r * 0.22
                col = (255, 214, 90, int(255 * tw)) if f.get("gold") else (255, 255, 255, int(255 * tw))
                d.polygon([(x, y - r), (x + w_, y - w_), (x + r, y), (x + w_, y + w_), (x, y + r), (x - w_, y + w_),
                           (x - r, y), (x - w_, y - w_)], fill=col)

# ======================================================================= cámara
def camera_plan(segs, blocks, beat, P):
    """Lista de planos (t0, tipo, datos)."""
    shots = []
    s0 = segs[0]
    mid = (s0["t0"] + s0["t1"]) / 2
    shots.append((0.0, "intro_ancho", None))
    shots.append((beat(round((mid - beat(0)) / P)), "intro_cerca", None))
    angs = ["perfil", "heroe", "cerca", "perfil", "heroe", "cerca"]
    for s in segs[1:]:
        if s["kind"] == "A":
            for bl_i, bl in enumerate(blocks):
                if s["t0"] - 1e-6 <= bl.hits[0] < s["t1"]:
                    shots.append((bl.hits[0] if bl.hits[0] > s["t0"] + 0.01 else s["t0"], angs[bl_i % len(angs)], bl_i))
        elif s["kind"] == "P":
            shots.append((s["t0"], "perf", None))
            shots.append((beat(s["b0"] + 4), "perf_bloque", None))
            shots.append((beat(s["b0"] + 6), "perf", None))
        else:
            shots.append((s["t0"], "final_cerca", None))
            shots.append((s["t0"] + 4 * P, "final_fila", None))
    return sorted(shots, key=lambda s: s[0])

def camera_at(shots, t, ax, blocks):
    i = max(k for k, s in enumerate(shots) if s[0] <= t + 1e-6)
    t0, kind, data = shots[i]
    a = t - t0
    if kind == "intro_ancho":
        k = a / 4.5
        eye = np.array([-0.8 + 0.3 * k, 2.2 - 0.3 * k, 10.8 - 1.2 * k]); tgt = np.array([-0.7, 1.3, 0]); fov = 50
    elif kind == "intro_cerca":
        k = min(1, a / 4.0)
        eye = np.array([ax + 2.4 - 0.5 * k, 1.2 - 0.1 * k, 5.6 - 1.4 * k]); tgt = np.array([ax + 0.7, 1.45, 0]); fov = 50
    elif kind in ("perfil", "heroe", "cerca"):
        bx = blocks[data].x
        cx = (ax + bx) / 2
        if kind == "perfil":
            eye = np.array([cx - 0.1 * a, 1.7, 7.4 - 0.3 * a]); tgt = np.array([cx, 1.2, 0]); fov = 50
        elif kind == "heroe":
            eye = np.array([cx - 2.6 + 0.15 * a, 0.75, 5.6]); tgt = np.array([cx + 0.2, 1.4, 0]); fov = 52
        else:
            eye = np.array([cx + 2.0, 1.9, 5.4 - 0.25 * a]); tgt = np.array([cx - 0.3, 1.25, 0]); fov = 50
    elif kind == "perf":
        eye = np.array([-2.1 + 0.05 * a, 1.7, 5.8 - 0.25 * a]); tgt = np.array([-2.05, 1.3, 0.4]); fov = 50
    elif kind == "perf_bloque":
        eye = np.array([-3.6, 1.5, 4.6 - 0.15 * a]); tgt = np.array([-3.45, 1.25, 0.1]); fov = 50
    elif kind == "final_cerca":
        bx = blocks[-1].x
        eye = np.array([bx - 0.6, 1.3, 4.6 - 0.2 * a]); tgt = np.array([bx - 0.9, 1.35, 0]); fov = 52
    else:   # final_fila: desde la derecha mirando la fila de estatuas hacia el perfeccionista
        bx = blocks[-1].x
        k = ss(0, 4.0, a)
        eye = np.array([bx + 3.6 + 0.8 * k, 2.6 + 1.0 * k, 5.6 + 0.8 * k]); tgt = np.array([bx - 6.5, 0.9, -0.3]); fov = 54
    return eye, tgt, fov

# ======================================================================= 2D: destello y textos
def burst(img, pt, a, s, seed=0):
    rng = random.Random(seed)
    k = a / 0.16
    if k < 0 or k >= 1: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x, y = pt
    r0 = 40 * s + 180 * s * k; al = int(255 * (1 - k) ** 1.3)
    pts = []
    n = 12
    for i in range(n * 2):
        ang = i / (n * 2) * 2 * PI + rng.uniform(-0.1, 0.1)
        r = r0 * (1.0 if i % 2 == 0 else 0.42) * rng.uniform(0.75, 1.2)
        pts.append((x + math.cos(ang) * r, y + math.sin(ang) * r))
    d.polygon(pts, fill=(255, 255, 255, al))
    d.ellipse([x - r0 * 0.35, y - r0 * 0.35, x + r0 * 0.35, y + r0 * 0.35], fill=(255, 245, 200, al))
    img.alpha_composite(lay)

FONT_CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fuentes", "Poppins-Bold.ttf")
_FC = {}
def _font(sz):
    if sz not in _FC:
        from PIL import ImageFont
        _FC[sz] = ImageFont.truetype(FONT_CAP, sz)
    return _FC[sz]

def _text_img(words, sz, stroke, hl=()):
    """Texto en Poppins Bold blanco con contorno de tinta (como la skill stick-figure); palabras en hl en amarillo."""
    f = _font(sz); tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    sp = tmp.textlength(" ", font=f)
    ws = [(w, tmp.textbbox((0, 0), w, font=f, stroke_width=stroke)) for w in words]
    tw = sum(b[2] - b[0] for _, b in ws) + sp * (len(ws) - 1) + 4 * stroke
    th = sz * 1.35 + 2 * stroke
    im = Image.new("RGBA", (int(tw), int(th)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = stroke * 2
    for w, b in ws:
        col = (255, 210, 58) if w.strip(".,!?¡¿").lower() in hl else (255, 255, 255)
        d.text((x - b[0], stroke + sz * 0.05), w, font=f, fill=col, stroke_width=stroke, stroke_fill=(34, 28, 34))
        x += (b[2] - b[0]) + sp
    return im

def badge(ov, img, text, col, y, sz, age=1.0):
    im = _text_img([text], sz, max(4, sz // 9))
    img.alpha_composite(im, (int((ov.W - im.width) / 2), int(y - im.height / 2)))

def textos(ov, img, g, seg, segs, t, beat, P, counter_t, sc):
    """Etiqueta arriba a la izquierda (como el vídeo de referencia) y frases de 1-3 palabras en cada pulso."""
    et = g.get("etiquetas", {})
    if seg["kind"] in ("A", "P"):
        lab = et.get("accion" if seg["kind"] == "A" else "perfeccionista", "")
        im = _text_img([lab.upper()], int(60 * sc), max(4, int(8 * sc)))
        a = min(1.0, (t - seg["t0"]) / 0.15)
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        img.alpha_composite(im, (int(48 * sc), int(120 * sc)))
        n = sum(1 for c in counter_t if c <= t) if seg["kind"] == "A" else 0
        last = max((c for c in counter_t if c <= t), default=-9)
        age = (t - last) if seg["kind"] == "A" else 1.0
        im = _text_img([f"{g.get('contador', 'INTENTOS')}: {n}"], int(40 * sc), max(3, int(6 * sc)))
        k = 1 + 0.35 * math.exp(-age * 12) if age < 0.5 else 1.0
        if k != 1.0: im = im.resize((int(im.width * k), int(im.height * k)), Image.BICUBIC)
        img.alpha_composite(im, (int(52 * sc), int(205 * sc)))
    fr = g.get("frases", [])
    for i, ph in enumerate(fr):
        t0 = beat(ph["b"]); t1 = beat(ph["hasta"]) if "hasta" in ph else (beat(fr[i + 1]["b"]) if i + 1 < len(fr) else t0 + 4 * P)
        if not (t0 <= t < t1): continue
        age = t - t0
        words = ph["texto"].split()
        hl = set(w.lower() for w in ph.get("resaltar", []))
        im = _text_img(words, int(ph.get("tam", 92) * sc), max(6, int(11 * sc)), hl)
        if im.width > ov.W * 0.9:
            im = im.resize((int(ov.W * 0.9), int(im.height * ov.W * 0.9 / im.width)), Image.BICUBIC)
        k = 1 + 0.18 * math.exp(-age * 18) * math.cos(age * 25) if age < 0.35 else 1.0
        k *= min(1.0, 0.75 + age * 6)
        out_a = min(1.0, (t1 - t) / 0.08)
        im2 = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BICUBIC)
        im2.putalpha(im2.getchannel("A").point(lambda v: int(v * min(1.0, age * 12) * out_a)))
        img.alpha_composite(im2, (int((ov.W - im2.width) / 2), int(ov.H * ph.get("y", 0.7) - im2.height / 2)))

# ======================================================================= audio
def sfx_piedra(big=False, seed=0):
    rng = np.random.default_rng(seed)
    d = 0.6 if big else 0.35
    t = np.arange(int(A.SR * d)) / A.SR
    f = 55 + 140 * np.exp(-t * 30)
    thump = np.sin(2 * np.pi * np.cumsum(f) / A.SR) * np.exp(-t * (7 if big else 12))
    crack = rng.standard_normal(len(t)) * np.exp(-t * (18 if big else 35))
    crack = crack - A.lowpass(crack, 900)
    x = np.tanh(2.2 * thump) * 0.9 + crack * (0.55 if big else 0.4)
    if big:
        rub = A.lowpass(rng.standard_normal(len(t)), 2500) * np.exp(-t * 6) * 0.35
        x = x + rub
    return x * 0.9

def build_audio(g, hits, blocks, taps, tears, segs, beat, total, tmp):
    n = int((total + 1.0) * A.SR)
    fx = np.zeros(n)
    reveals = {round(b.hits[-1], 4) for b in blocks}
    for i, h in enumerate(hits):
        big = round(h, 4) in reveals or i == 0
        A._place(fx, sfx_piedra(big, i) * (1.0 if big else 0.75), h)
        if big:
            A._place(fx, A.sfx("ding") * 0.25, h + 0.04)
        A._place(fx, A.sfx("whoosh")[: int(A.SR * 0.35)] * 0.18, h - 0.3)
    for tp in taps:
        A._place(fx, A.sfx("toc")[: int(A.SR * 0.1)] * 0.4, tp)
    for tt in tears:
        r = np.random.default_rng(int(tt * 10)).standard_normal(int(A.SR * 0.3))
        r = (r - A.lowpass(r, 1500)) * np.exp(-np.arange(len(r)) / A.SR * 10) * 0.35
        A._place(fx, r, tt)
    A._place(fx, A.sfx("exito") * 0.35, segs[-1]["t0"] + 0.05)
    fx_path = os.path.join(tmp, "sfx.wav"); A.write_wav(fx_path, fx * float(g.get("volumen_efectos", 0.8)))
    out = os.path.join(tmp, "mezcla.wav")
    mus = g.get("musica")
    if mus and os.path.exists(mus):
        ss_ = float(g.get("musica_desde", 0.0)); fade = float(g.get("fundido", 1.6))
        vol = float(g.get("volumen_musica", 0.9))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ss_:.3f}", "-t", f"{total:.3f}", "-i", mus, "-i", fx_path,
                        "-filter_complex",
                        f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={vol},"
                        f"afade=t=out:st={total - fade:.3f}:d={fade:.3f}[m];"
                        f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo[f];"
                        f"[m][f]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[o]",
                        "-map", "[o]", out], check=True)
    else:
        A.write_wav(out, fx)
    return out

if __name__ == "__main__":
    main()
