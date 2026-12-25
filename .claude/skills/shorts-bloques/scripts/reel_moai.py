#!/usr/bin/env python3
"""Reel motivador con humor: «el moái».

Todos quieren su moái; nadie quiere tallarlo. Un palito empieza a tallar un bloque de piedra en una isla.
Cada vez que se distrae o quiere rendirse, un moái viejo de la plataforma le echa «la mirada de moái»
(zoom de golpe, cara impasible, giro de cabeza). En la caída de la canción: montaje de tallado al pulso,
el bloque cambia de forma por etapas y pasan los días (día, atardecer, noche) con un contador. Al final
su moái está hecho, él se planta al lado con cara de moái y los moáis viejos se giran a mirarle.

Mismo formato adictivo que reel_escalada.py: planos al pulso, transiciones que rotan, latido, glitch,
rótulos en la zona segura y solo la canción.

Uso:
  python3 reel_moai.py guion.json salida.mp4 [--rapido] [--fotos carpeta] [--desde s --hasta s]
"""
import argparse, json, math, os, random, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Rx, Ry, Rz, S
from world import ENVS, merge, cube, PI
import modelos as MO
import modelos_ext as X
from modelos import hierba, arbusto
from props import poner_obj
from terreno import suelo
from render_short import Overlay
from reel_ritmo import ocluir, mezclar_poses, ss, lerp, stick_points, draw_stick2d, _pr, _add_glow, fx_2d, _text_img, burst, pose_tallar
from reel_minero import caja, tag_img, con_alfa, aura, chispas_aura, nubes, gotas, onda, glitch, transicion, build_audio, volar
from reel_minero import pose_trepar
from reel_escalada import pose_mirar_arriba, pose_sentado_borde, pose_victoria, telefono

YO = ("EL TERCO", (80, 200, 255), (14, 84, 150))          # el escultor: relleno y contorno
MO_TAG = ("EL MOÁI", (225, 215, 200), (70, 62, 54))
ESC = 1.9                                                  # escala del moái que talla (≈3,8 m)
SX, SZ = -2.35, 0.35                                       # posición del escultor junto al bloque
# superficie real del bloque (x mínima, medida en las mallas moai_t0..t5 a la altura del golpe) y alcance del martillo
SUP_SUELO = [-0.97, -0.94, -0.90, -0.85, -0.79, -0.72]
SUP_ALTO = [-1.01, -0.93, -0.86, -0.77, -0.65, -0.55]
ALCANCE = 1.38                                             # cabeza del martillo respecto al cuerpo en el impacto
ANDAMIO_X, ANDAMIO_Y = -2.25, 1.35                         # andamio de madera para tallar la cabeza
AHU_Z = -9.0; AHU_Y = 0.7; VIEJOS = [(-5.25, "moai"), (-1.75, "moai_sombrero"), (1.75, "moai"), (5.25, "moai_sombrero")]
ROCA = dict(pat="piedra", col2="#5a524a", pp=(0.3, 0, 0), spec=0.12)

# ----------------------------------------------------------------- escenario fijo
def build_fijo(R, rng):
    out = defaultdict(list)
    # suelos con texturas fotográficas (Poly Haven, CC0): hierba que ondula lejos, tierra pisada en el taller, arena
    suelo(R, out, "leafy_grass", centro=(0, 0, 4), tam=(120, 36), rep=2.6, tinte=(0.62, 0.76, 0.45), ondula=1.6,
          llano=11.0, calma=(0, -3))
    suelo(R, out, "forest_ground_04", centro=(0, 0.012, 0.3), tam=(6.5, 5.0), rep=2.2, tinte=(0.86, 0.8, 0.72), n=8)
    suelo(R, out, "coast_sand_01", centro=(0, -0.05, -17.0), tam=(140, 6.0), rep=3.0, tinte=(0.95, 0.9, 0.8), n=24)
    cube(R, out, T(0, -0.35, -120), (600, 0.1, 200), "#2f7fbf", edge=0, spec=1.0, shin=120.0)   # mar
    for k in range(6):                                                                      # colinas a los lados
        x = rng.choice([-1, 1]) * rng.uniform(30, 60); z = rng.uniform(-30, 10); s_ = rng.uniform(10, 18)
        mesh_k = ("monte", k % 3)
        from estudio import mesh_inst
        mesh_inst(R, out, mesh_k, lambda k=k: MO.montana(k % 3), T(x, -1, z) @ Ry(k) @ S(s_, s_ * 0.45, s_), "#5f8a45",
                  (1, 1, 1), scl=(s_, s_ * 0.45, s_), spec=0.05)
    # ahu: plataforma de piedra de los moáis viejos
    caja(R, out, T(0, AHU_Y / 2, AHU_Z), (14.5, AHU_Y, 2.4), "#8a8076", **ROCA)
    for i in range(12):
        caja(R, out, T(-6.6 + i * 1.2, AHU_Y / 2, AHU_Z + 1.21), (1.16, AHU_Y - 0.04, 0.02), "#968c80", **ROCA)
    # palmeras, hierba, arbustos y rocas
    for k in range(14):
        x = rng.choice([-1, 1]) * rng.uniform(8.5, 20); z = rng.uniform(-14, 10); s_ = rng.uniform(1.6, 2.4)
        X.poner(R, out, "PalmTree_%d" % (1 + k % 4), T(x, 0, z) @ Ry(rng.uniform(0, 6)) @ S(s_, s_, s_), spec=0.05)
    for k in range(420):                                                                    # matas de hierba
        x = rng.uniform(-16, 16); z = rng.uniform(-7.5, 10)
        if abs(x) < 3.3 and -2.2 < z < 2.9: continue                                        # el taller es tierra
        if abs(z - AHU_Z) < 1.4 and abs(x) < 7.4: continue
        hierba(R, out, x, 0, z, rng.uniform(0.7, 1.4), seed=k)
    for k in range(10):
        arbusto(R, out, rng.choice([-1, 1]) * rng.uniform(3.5, 12), 0, rng.uniform(-7, 6), rng.uniform(0.8, 1.3), seed=k)
    for k in range(10):
        x = rng.choice([-1, 1]) * rng.uniform(3, 13); s_ = rng.uniform(0.5, 1.1)
        MO.piedra(R, out, T(x, 0, rng.uniform(-7, 7)) @ Ry(rng.uniform(0, 6)) @ S(s_, s_, s_), seed=k, musgo=k % 2 == 0,
                  tinte=(0.58, 0.54, 0.49))
    # el taller: cubo, caja de herramientas
    MO.prop(R, out, "wooden_bucket_01", T(-3.5, 0, 1.9) @ Ry(0.6) @ S(1.3, 1.3, 1.3))
    MO.prop(R, out, "wooden_crate_01", T(2.2, 0, 1.2) @ Ry(-0.4) @ S(1.4, 1.4, 1.4))
    return out

def andamio(R, out):
    """Andamio de madera junto al bloque: plataforma a ANDAMIO_Y, cuatro postes, cruces y escalera delante."""
    MAD = dict(pat="madera", col2="#6b4a2c", pp=(0.5, 0, 0), spec=0.08)
    x0, x1, z0, z1, h = ANDAMIO_X - 0.55, ANDAMIO_X + 0.5, SZ - 0.6, SZ + 0.6, ANDAMIO_Y
    for x in (x0, x1):
        for z in (z0, z1): caja(R, out, T(x, h / 2, z), (0.09, h, 0.09), "#8a6440", **MAD)
    caja(R, out, T(ANDAMIO_X - 0.025, h - 0.03, SZ), (1.2, 0.06, 1.32), "#a57c52", **MAD)
    for z in (z0, z1):                                        # cruces de refuerzo
        caja(R, out, T(ANDAMIO_X - 0.025, h / 2, z) @ Rz(math.atan2(h, x1 - x0)), (math.hypot(h, x1 - x0) * 0.95, 0.06, 0.04),
             "#7a5634", **MAD)
    zl = SZ + 0.8                                             # escalera de subida
    for dx in (-0.22, 0.22): caja(R, out, T(ANDAMIO_X + dx, h / 2 + 0.05, zl), (0.06, h + 0.1, 0.06), "#8a6440", **MAD)
    for k in range(5): caja(R, out, T(ANDAMIO_X, 0.26 + k * 0.27, zl), (0.44, 0.04, 0.05), "#9a7048", **MAD)

# ----------------------------------------------------------------- poses propias
def pose_moai(t):
    """De pie, rígido, manos sobre la tripa: cara de moái."""
    return dict(sh_l=0.35, sh_r=0.35, el_l=1.75, el_r=1.75, shz_l=-0.1, shz_r=-0.1, head_x=-0.05, lean=-0.02)

def pose_suelo(t, brazos="rodillas"):
    p = pose_sentado_borde(t, brazos)
    p.update(bob=-0.47, hip_l=1.6, hip_r=1.5, knee_l=1.9, knee_r=1.8)
    if brazos == "rodillas": p.update(head_x=0.75, sh_l=1.0, sh_r=1.0, el_l=0.9, el_r=0.9)
    return p

def env_mezcla(a, b, k):
    out = {}
    for key in a:
        va, vb = a[key], b.get(key, a[key])
        out[key] = tuple(lerp(x, y, k) for x, y in zip(va, vb)) if isinstance(va, tuple) else lerp(va, vb, k)
    return out

def contador(img, sc, dia):
    tg = tag_img(f"DÍA {dia}", int(64 * sc), (255, 255, 255), (30, 26, 34), max(5, int(8 * sc)))
    W = img.width; d = ImageDraw.Draw(img)
    x0 = W - tg.width - int(46 * sc); y0 = int(img.height * 0.1)
    d.rounded_rectangle([x0 - 22 * sc, y0 - 14 * sc, x0 + tg.width + 22 * sc, y0 + tg.height + 10 * sc], radius=int(18 * sc),
                        fill=(225, 60, 60, 230), outline=(255, 255, 255, 255), width=max(2, int(4 * sc)))
    img.alpha_composite(tg, (x0, y0))

def vineta(img, k):
    """Oscurece los bordes (mirada de moái)."""
    if k <= 0: return img
    W, H = img.size
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    m = np.clip((r - 0.55) / 0.6, 0, 1) * k
    arr = np.asarray(img.convert("RGB"), np.float32) * (1 - 0.85 * m[..., None])
    return Image.fromarray(arr.astype(np.uint8)).convert("RGBA")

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
    FOV = 40.0

    # --- golpes (al pulso) y etapas del tallado
    def golpes(b0, b1, cada):
        out = []; b = b0
        while b < b1 - 1e-6: out.append(beat(b)); b += cada
        return out
    HITS = golpes(9, 11, 1.0) + golpes(D, 33, 1.0) + golpes(37.5, 47, 0.5) + golpes(48, 55, 0.5)
    WL = {h: (0.42 if h < beat(D) else (0.36 if h < beat(37) else 0.22)) for h in HITS}
    ETAPAS = [(0, 0), (19, 1), (25, 2), (31, 3), (45, 4), (55, 5)]          # (pulso, etapa)
    def etapa(t):
        bt = (t - B0) / P
        return max(e for b, e in ETAPAS if bt >= b) if bt >= 0 else 0
    T_ET = [beat(b) for b, e in ETAPAS[1:]]
    t_movil = beat(11); t_mira1 = beat(12); t_levanta1 = beat(13.5)
    t_cansa = beat(33); t_mira2 = beat(34.5); t_levanta2 = beat(36); t_escalera = beat(37); t_suelo = beat(47)
    t_fin = beat(55); t_moai = beat(57.5); t_giran = beat(59.5)

    t_sube = beat(36.5); t_arriba = beat(37.3); t_salta = beat(47); t_aterriza = beat(47.6)
    def z_de(t):
        if t >= t_fin: return lerp(SZ, 1.25, ss(0, 0.3, t - t_fin))
        if t_cansa <= t < t_sube: return lerp(SZ, 1.5, ss(0, 0.35, t - t_cansa))
        if t_sube <= t < t_arriba: return lerp(1.5, SZ + 1.05, ss(0, 0.12, t - t_sube))
        if t_arriba <= t < t_escalera + 0.3 * P: return lerp(SZ + 1.05, SZ, ss(t_arriba, t_escalera + 0.3 * P, t))
        if t_salta <= t < beat(48): return lerp(SZ, 1.4, ss(t_salta, t_aterriza, t))
        return SZ

    def x_talla(t, alto):
        e = etapa(t); return (SUP_ALTO if alto else SUP_SUELO)[e] - ALCANCE + 0.02

    def estado(t):
        """(x, y, yaw, pose, extra) del escultor."""
        bt = (t - B0) / P
        if bt < 9:
            return SX - 0.25, 0.0, PI / 2 - 0.5, pose_mirar_arriba(t), None
        if t_movil <= t < t_levanta1:
            a = t - t_movil
            return SX - 0.4, 0.0, lerp(PI / 2, 0.25, ss(0, 0.3, a)), pose_suelo(t, "movil"), "movil"
        if t_levanta1 <= t < beat(D):
            k = ss(0, 0.35, t - t_levanta1)
            p = dict(pose_suelo(t), bob=lerp(-0.47, 0, k), hip_l=lerp(1.6, 0, k), hip_r=lerp(1.5, 0, k), knee_l=lerp(1.9, 0, k),
                     knee_r=lerp(1.8, 0, k), head_x=lerp(0.6, -0.1, k), hold="martillo", sh_r=0.85, el_r=0.12)
            return SX + 0.05, 0.0, lerp(0.25, PI / 2, k), p, None
        if t_cansa <= t < t_escalera + 0.3 * P:
            if t < t_levanta2:
                return SX - 0.3, 0.0, lerp(PI / 2, 0.4, ss(0, 0.3, t - t_cansa)), pose_suelo(t), "cansado"
            if t >= t_arriba:                                    # arriba del andamio: se gira hacia la piedra
                k = ss(t_arriba, t_escalera + 0.3 * P, t)
                return lerp(ANDAMIO_X, x_talla(t, True), k), ANDAMIO_Y, lerp(PI, PI / 2, k), \
                    dict(hold="martillo", sh_r=0.9, el_r=0.5, sh_l=0.7, el_l=1.1), "fuerza"
            if t >= t_sube:                                      # sube por la escalera del andamio, de espaldas
                u = ss(t_sube, t_arriba, t)
                return ANDAMIO_X, ANDAMIO_Y * u, PI, dict(pose_trepar(t * 1.3), hold="martillo"), "fuerza"
            k = ss(0, 0.4, t - t_levanta2)
            p = dict(pose_suelo(t), bob=lerp(-0.47, 0, k), hip_l=lerp(1.6, 0, k), hip_r=lerp(1.5, 0, k), knee_l=lerp(1.9, 0, k),
                     knee_r=lerp(1.8, 0, k), head_x=lerp(0.75, -0.2, k), hold="martillo", sh_r=lerp(1.0, 2.6, k), el_r=0.12)
            return SX - 0.3 * (1 - k), 0.0, lerp(0.4, PI / 2, k), p, "fuerza" if k > 0.5 else None
        if t >= t_fin:
            a = t - t_fin
            if t < t_moai:
                return lerp(SX, -1.3, ss(0, 0.3, a)), 0.0, lerp(PI / 2, 0.15, ss(0, 0.3, a)), pose_victoria(a), "cima"
            return -1.3, 0.0, 0.0, pose_moai(t), "moai"
        if t_salta <= t < beat(48):                              # salta del andamio y aterriza delante
            u = ss(t_salta, t_aterriza, t); a_ = min(1.0, (t - t_salta) / (t_aterriza - t_salta))
            y = max(0.0, ANDAMIO_Y * (1 - a_) + 1.6 * a_ * (1 - a_))
            if t < t_aterriza:
                p = dict(hold="martillo", sh_r=2.6, el_r=0.3, sh_l=2.4, el_l=0.3, hip_l=0.9, hip_r=0.7, knee_l=1.3, knee_r=1.1)
            else:
                k = ss(0, 0.25, t - t_aterriza)
                p = dict(hold="martillo", sh_r=lerp(1.6, 0.9, k), el_r=0.4, sh_l=lerp(1.4, 0.7, k), el_l=0.8,
                         hip_l=lerp(1.2, 0.1, k), hip_r=lerp(1.0, 0.1, k), knee_l=lerp(1.9, 0.2, k), knee_r=lerp(1.7, 0.2, k),
                         bob=lerp(-0.42, 0, k), lean=lerp(0.5, 0, k))
            return lerp(x_talla(t_salta, True), -2.0, u), y, PI / 2, p, None
        alto = t_escalera <= t < t_salta
        return x_talla(t, alto), ANDAMIO_Y if alto else 0.0, PI / 2, pose_tallar(t, HITS, WL, imp=1.42), "talla"

    estado = mezclar_poses(estado, [beat(9), t_movil, t_levanta1, beat(D), t_cansa, t_levanta2, t_sube, t_arriba,
                                    t_escalera + 0.3 * P, t_salta, t_fin, t_moai] + T_ET, 0.2)

    _cc = {}
    def contacto(h):
        """Punto real de impacto: la cabeza del martillo en el instante del golpe."""
        if h not in _cc:
            x, y, yaw, pose = estado(h)[:4]
            J, hold = stick_points(T(x, y, z_de(h)) @ Ry(yaw), pose)
            _cc[h] = (hold[3] + hold[4]) / 2 if hold and hold[0] == "martillo" else np.array([x + 0.72, y + 1.05, SZ + 0.1])
        return _cc[h]

    # --- planos al pulso: (pulso, tipo, sujeto, giro)
    SHOTS = [(0, "isla", None, 0), (3, "moais", None, 0), (5, "bloque", None, 0), (7, "cerca", None, -4),
             (9, "bloque", None, 0), (10, "detalle", None, 0), (11, "cerca", None, 0), (12, "mirada", 1, 0),
             (13.5, "cerca", None, 0), (15, "orbita", None, 0), (17, "detalle", None, 6), (18, "contra", None, 0),
             (19, "orbita", None, 0), (21, "cerca", None, 6), (22, "detalle", None, 0), (23, "bloque", None, -5),
             (25, "orbita", None, 0), (27, "contra", None, 0), (28, "detalle", None, -5), (29, "cerca", None, 0),
             (31, "orbita", None, 0), (33, "cerca", None, 0), (34.5, "mirada", 2, 0), (36, "cerca", None, 0),
             (37, "contra", None, 0), (39, "detalle", None, 6), (40, "orbita", None, 0), (41, "cerca", None, -6),
             (42, "detalle", None, 0), (43, "bloque", None, 5), (45, "orbita", None, 0), (47, "contra", None, -5),
             (48, "detalle", None, 0), (49, "cerca", None, 6), (50, "orbita", None, 0), (51, "detalle", None, -6),
             (52, "contra", None, 0), (53, "cerca", None, 5), (54, "detalle", None, 0), (55, "revela", None, 0),
             (57.5, "dos", None, 0), (59.5, "moais_giran", None, 0), (61.5, "final", None, 0)]
    def plano(t):
        bt = (t - B0) / P
        i = max((k for k, s in enumerate(SHOTS) if s[0] <= bt), default=0)
        b0 = SHOTS[i][0]; b1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else (total - B0) / P + 0.01
        return i, SHOTS[i], max(0.0, min(1.0, (bt - b0) / (b1 - b0))), beat(b0)

    def ultimo_golpe(t):
        return next((h for h in reversed(HITS) if h <= t), None)

    def camara(t, kind, subj, u, idx):
        side = 1 if idx % 2 else -1; ue = ss(0, 1, u)
        x, y = estado(t)[:2]
        if kind == "isla":
            tgt = np.array([0.0, 2.6, AHU_Z]); return np.array([0.0, lerp(7.0, 4.6, ue), lerp(24.0, 15.0, ue)]), tgt, FOV
        if kind == "moais":
            tgt = np.array([0.0, 3.3, AHU_Z]); return np.array([lerp(-7.0, -3.5, ue), 0.9, AHU_Z + 7.5]), tgt, FOV + 6
        if kind == "mirada":
            mx = VIEJOS[1][0]; tgt = np.array([mx, AHU_Y + 1.33 * 2.3, AHU_Z + 0.5])
            a = t - beat(12 if subj == 1 else 34.5)
            d = lerp(9.0, 5.2, ss(0, 0.16, a)) - 0.4 * ue             # zoom de golpe hacia la cara
            return tgt + np.array([1.5, 0.1, d]), tgt, FOV - 10
        if kind == "bloque":
            tgt = np.array([-1.35, 1.7, 0.2]); return tgt + np.array([lerp(-3.4, -2.9, ue), 0.7, lerp(6.2, 5.6, ue)]), tgt, FOV
        if kind == "detalle":
            h = ultimo_golpe(t) or HITS[0]; c = contacto(h)
            m = (c + np.array([x, y + 1.25, SZ])) / 2                       # entre su pecho y el punto de impacto
            return m + np.array([-0.3 + side * 0.3, 0.2, lerp(4.1, 3.7, ue)]), m, FOV
        if kind == "cerca":
            tgt = np.array([x + 0.55, y + 1.05, SZ]); return tgt + np.array([-1.0 + side * 0.5, 0.35, lerp(5.0, 4.4, ue)]), tgt, FOV
        if kind == "contra":
            tgt = np.array([x + 0.5, y + 1.7, SZ]); eye = tgt + np.array([-1.6, -1.9 - (y > 0) * 0.8, lerp(4.0, 3.4, ue)])
            eye[1] = max(eye[1], 0.3); return eye, tgt, FOV
        if kind == "orbita":
            ang = (-1.25 if idx % 2 else 0.35) + (0.7 if idx % 2 else -0.7) * ue
            tgt = np.array([-0.3, 1.9, 0.0]); r = 7.0
            return tgt + np.array([r * math.sin(ang), 0.9, r * math.cos(ang)]), tgt, FOV
        if kind == "revela":
            ang = lerp(-0.7, 0.15, ss(0, 1, u)); tgt = np.array([-0.55, 2.0, 0.3]); r = lerp(5.0, 6.6, ue)
            return tgt + np.array([r * math.sin(ang), -1.3, r * math.cos(ang)]), tgt, FOV + 6
        if kind == "dos":
            tgt = np.array([-0.55, 1.95, 0.6]); return tgt + np.array([0.2, 0.25, lerp(7.6, 7.0, ue)]), tgt, FOV
        if kind == "moais_giran":
            tgt = np.array([-1.9, 2.6, AHU_Z]); return np.array([lerp(-3.3, -2.8, ue), 1.7, lerp(8.4, 7.8, ue)]), tgt, FOV + 6
        k = ss(0, 0.85, u)               # final: se aleja y enseña su moái delante de los viejos
        tgt = np.array([0.0, lerp(2.0, 2.6, k), lerp(0.0, -4.0, k)])
        return np.array([0.0, lerp(2.4, 8.0, k), lerp(7.5, 25.0, k)]), tgt, FOV

    # --- efectos ligados a golpes y momentos
    rng = random.Random(5)
    lascas = []
    for j, h in enumerate(HITS):
        c = contacto(h)
        for i in range(3 if h >= beat(D) else 2):
            lascas.append(dict(t=h, c=c + np.array([0.05, rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)]),
                               v=np.array([rng.uniform(-2.6, -0.6), rng.uniform(1.0, 3.2), rng.uniform(-0.4, 1.6)]),
                               s=rng.uniform(0.04, 0.09), rot=(rng.uniform(-9, 9), rng.uniform(-9, 9)), seed=j * 3 + i,
                               col="#9a9086", kw=ROCA))
    fx2 = [dict(tipo="chispas", t0=h, c=contacto(h), n=10 if h >= beat(D) else 6, seed=k) for k, h in enumerate(HITS)]
    for k, te in enumerate(T_ET):
        fx2.append(dict(tipo="polvo", t0=te, c=np.array([0.0, 0.6, 0.6]), n=22, seed=50 + k, col="#d8cfc2", life=1.1, r=1.6))
    fx2 += [dict(tipo="destellos", t0=t_fin + 0.1, c=np.array([0.0, 2.6, 0.9]), n=16, seed=90, life=2.2),
            dict(tipo="chispas", t0=t_fin, c=np.array([-0.3, 2.4, 0.8]), n=40, seed=91)]

    # --- render
    R = Renderer(W, H, samples=4 if not args.rapido else 2, shadow_size=2048 if not args.rapido else 1024)
    ov = Overlay(W, H)
    fijo = build_fijo(R, random.Random(31))
    E_TARDE = dict(ENVS["tarde"]); E_TARDE.update(fog=0.004, sun_dir=(0.7, 0.42, -0.58), sun_col=(1.15, 0.78, 0.52), fill=0.32)
    E_DIA = dict(ENVS["dia"]); E_DIA.update(fog=0.003, sun_dir=(0.55, 0.75, 0.38), fill=0.2)
    E_NOCHE = dict(ENVS["noche"]); E_NOCHE.update(fog=0.006, fill=0.3)
    CLAVES = [(0, E_TARDE), (18.6, E_TARDE), (19, E_DIA), (24.6, E_DIA), (25, E_NOCHE), (36.6, E_NOCHE), (37, E_DIA),
              (44.6, E_DIA), (45, E_TARDE)]
    def env_de(bt):
        for (b0, e0), (b1, e1) in zip(CLAVES, CLAVES[1:]):
            if bt < b1: return env_mezcla(e0, e1, ss(b0, b1, bt)) if e0 is not e1 else e0
        return CLAVES[-1][1]
    tmp = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_moai"); os.makedirs(tmp, exist_ok=True)
    wav = build_audio(g, [], [], 0, 0, total, tmp)
    t_a = args.desde; t_b = args.hasta or total
    nframes = int(round((t_b - t_a) * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-ss", f"{t_a:.3f}", "-i", wav, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18" if not args.rapido else "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", args.salida], stdin=subprocess.PIPE)
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)
    FAROL = np.array([-3.35, 0.0, 1.0])

    def aura_k(t):
        bt = (t - B0) / P
        pul = math.exp(-((bt % 1.0) * P) * 7) if D <= bt < 55 else 0.0
        if t >= t_fin:
            a = t - t_fin; return 1.0 + 1.4 * math.exp(-a * 1.5) + 0.15 * math.sin(a * 6)
        if t_movil <= t < t_levanta1 or t_cansa <= t < t_levanta2: return 0.08
        base = 0.25 + 0.35 * ss(D - 1, D, bt) + 0.45 * ss(37, 55, bt)
        if t_levanta2 <= t < t_escalera: base = 0.9 * ss(0, 0.5, t - t_levanta2)
        return base + 0.35 * pul

    def yaw_viejo(i, t):
        """Los moáis viejos: el del centro mira de reojo al que se distrae; al final todos se giran hacia él."""
        y = 0.0
        if i == 1:
            for t0 in (t_mira1, t_mira2):                       # se gira despacio... y te mira
                a = t - t0; y += 0.3 * ss(0.1, 0.45, a) * (1 - ss(1.4, 1.8, a))
        if t >= t_giran:
            mx = VIEJOS[i][0]; obj = math.atan2(-1.3 - mx, 1.25 - AHU_Z) * 2.5
            y += obj * ss(0.1, 0.7, t - t_giran - i * 0.12)
        return y

    def vista(t, dyn, eye, tgt, fov, kind):
        nonlocal E_TARDE
        bt = (t - B0) / P
        if D <= bt < 55:
            fov *= 1 - (0.03 if bt < 47 else 0.05) * math.exp(-((bt % 1.0) * P) * 9)
        for tm in [t_fin] + T_ET:
            if 0 <= t - tm < 0.6: fov *= 1 - 0.1 * math.exp(-(t - tm) * 5)
        h = ultimo_golpe(t)
        if h is not None and t - h < 0.12 and kind in ("detalle", "cerca", "contra"):
            eye = eye + np.array([math.sin(t * 90), math.sin(t * 70), 0]) * 0.035 * (1 - (t - h) / 0.12)
        env = env_de(bt)
        if kind == "mirada" and env.get("night"): env = env_mezcla(env, E_TARDE, 0.45); env["night"] = 0
        img, vp = R.render(merge(fijo, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=np.array([tgt[0], 1.0, tgt[2]]),
                           shadow_extent=14, ao=1.0)
        img = ov.grade(img).convert("RGBA")
        arr = None; foc = H / 2 / math.tan(math.radians(fov) / 2)
        noche = env.get("night", 0)
        if not noche:                                                  # sol sobre el mar
            sol = np.array(env["sun_dir"]) * 90 + np.array([0, -10, 0])
            q = _pr(vp, sol, W, H)
            if q:
                arr = np.asarray(img.convert("RGB"), np.float32)
                kk = 0.45 + (1.0 * ss(0, 1.5, t - t_fin) if t >= t_fin else 0)
                _add_glow(arr, q[0], q[1], 30 * foc / q[2], (255, 200, 120), kk)
        else:                                                          # de noche, el farol
            q = _pr(vp, FAROL + np.array([0, 0.45, 0]), W, H)
            if q:
                arr = np.asarray(img.convert("RGB"), np.float32)
                _add_glow(arr, q[0], q[1], 2.4 * foc / q[2], (255, 190, 90), 0.85 + 0.1 * math.sin(t * 17))
        if arr is not None: img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        fx_2d(img, vp, fov, t, fx2, "detras")
        x, y, yaw, pose, ex = estado(t)
        J, hold = stick_points(T(x, y, z_de(t)) @ Ry(yaw), pose)
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw_stick2d(capa, vp, eye, fov, J, hold, color=YO[1], ink=YO[2])
        capa = ocluir(capa, R, vp, fov, J, hold)
        k = aura_k(t)
        col_a = YO[1] if t < t_fin else tuple(int(lerp(c1, c2, ss(0, 1, t - t_fin))) for c1, c2 in zip(YO[1], (255, 214, 70)))
        aura(img, capa, col_a, k, t, sc)
        chispas_aura(img, vp, x, y, col_a, k, t, 7)
        if ex == "talla" and bt >= 47:                                  # fantasmas de velocidad en el sprint final
            for kk, al in ((2, 0.22), (1, 0.38)):
                x2, y2, yw2, p2, _ = estado(t - kk * 0.04)
                J2, h2 = stick_points(T(x2, y2, z_de(t)) @ Ry(yw2), p2)
                g_ = Image.new("RGBA", img.size, (0, 0, 0, 0))
                draw_stick2d(g_, vp, eye, fov, J2, h2, color=YO[1], ink=YO[1])
                img.alpha_composite(con_alfa(g_, al))
        img.alpha_composite(capa)
        if ex == "movil": telefono(img, vp, J, t)
        if ex == "cansado": gotas(img, vp, J["cabeza"], t, t_cansa, t_levanta2, 11)
        if bt >= 47 and ex == "talla": gotas(img, vp, J["cabeza"], t, beat(47), t_fin, 12)
        # polvo y estallido en cada golpe
        lista = [(hh, contacto(hh), 3 if hh >= beat(D) else 2, 0.4, int(hh * 100)) for hh in HITS if 0 <= t - hh < 0.5]
        nubes(img, vp, lista, t, col=(236, 230, 220), ink=(140, 130, 120))
        for hh in HITS:
            if 0 <= t - hh < 0.15 and hh >= beat(D):
                q = _pr(vp, contacto(hh), W, H)
                if q: burst(img, q[:2], t - hh, sc * (0.55 if bt < 47 else 0.8) * 8 / max(2.0, q[2]), seed=int(hh * 100))
        fx_2d(img, vp, fov, t, fx2, "delante")
        for te in T_ET:                                                 # cambio de etapa: onda
            if 0 <= t - te < 0.5:
                q = _pr(vp, (0.0, 1.9, 0.6), W, H)
                if q: onda(img, q[:2], t - te, sc); onda(img, q[:2], t - te - 0.1, sc * 0.7)
        if t >= t_fin and t - t_fin < 0.15:
            q = _pr(vp, (0.0, 2.4, 0.6), W, H)
            if q: burst(img, q[:2], t - t_fin, sc * 2.6, seed=4)
        return img

    t0w = time.time()
    for fi in range(nframes):
        t = t_a + fi / fps
        bt = (t - B0) / P
        dyn = defaultdict(list)
        et = etapa(t)
        poner_obj(R, dyn, f"moai_t{et}", T(0, 0, 0) @ S(ESC, ESC, ESC))
        for j in range(et * 7):                                         # lascas acumuladas al pie del bloque
            rr = random.Random(j); a_ = rr.uniform(0, 2 * PI); d_ = rr.uniform(1.0, 1.9); s_ = rr.uniform(0.12, 0.3)
            MO.piedra(R, dyn, T(d_ * math.cos(a_), 0, d_ * math.sin(a_) * 0.8) @ Ry(a_) @ S(s_, s_ * 0.6, s_), seed=j,
                      tinte=(0.6, 0.56, 0.5))
        for i, (mx, nm) in enumerate(VIEJOS):
            poner_obj(R, dyn, nm, T(mx, AHU_Y, AHU_Z) @ Ry(yaw_viejo(i, t)) @ S(2.3, 2.3, 2.3))
        if beat(36) <= t < beat(48):
            andamio(R, dyn)
        if beat(24.5) <= t < beat(37.5):
            MO.prop(R, dyn, "wooden_lantern_01", T(*FAROL) @ S(1.4, 1.4, 1.4))
        for p in lascas:
            if 0 <= t - p["t"] < 1.2: volar(R, dyn, p, t, 0.03)
        idx, shot, u, tcut = plano(t)
        kind, subj, roll = shot[1], shot[2], shot[3]
        eye, tgt, fov = camara(t, kind, subj, u, idx)
        img = vista(t, dyn, eye, tgt, fov, kind)
        if roll:
            ang = roll * (1 - 0.3 * u); z = 1 + abs(math.sin(math.radians(ang))) * 1.15
            big = img.resize((int(W * z), int(H * z)), Image.BICUBIC).rotate(ang, Image.BICUBIC)
            img = big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width - W) // 2 + W, (big.height - H) // 2 + H))
        if kind == "mirada":                                            # la mirada de moái
            a = t - tcut
            img = vineta(img, min(1.0, a * 5))
            if a < 0.12: img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, int(180 * (1 - a / 0.12)))))
            tg = tag_img(MO_TAG[0], int(58 * sc), MO_TAG[1], MO_TAG[2], max(4, int(7 * sc)))
            img.alpha_composite(con_alfa(tg, min(1.0, a * 6)), (int(48 * sc), int(H * 0.1)))
        elif kind in ("cerca", "contra", "bloque") and bt < 55:
            tg = tag_img(YO[0], int(58 * sc), YO[1], YO[2], max(4, int(7 * sc)))
            img.alpha_composite(con_alfa(tg, min(1.0, (t - tcut) * 6)), (int(48 * sc), int(H * 0.1)))
        if D <= bt < 57.5 and kind != "mirada":
            dia = 365 if bt >= 55 else int(1 + 364 * ((bt - D) / 40) ** 1.7)
            contador(img, sc, dia)
        # momentos top
        for tm, dur, fl in [(beat(D), 0.5, 110)] + [(te, 0.4, 90) for te in T_ET[:-1]] + [(beat(47), 0.45, 0), (t_fin, 0.7, 0)]:
            a_ = t - tm
            if 0 <= a_ < dur:
                ov.speed_lines(img, fi, a_)
                if fl and a_ < 0.2: img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(fl * (1 - a_ / 0.2)))))
        if 0 <= t - t_fin < 0.3:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 240, 200, int(210 * (1 - (t - t_fin) / 0.3)))))
        # transiciones en cada corte
        a_ = t - tcut
        tipos = ("whip", "zoom", "glitch", "flash")
        nxt = SHOTS[idx + 1][0] if idx + 1 < len(SHOTS) else None
        if nxt is not None and tipos[(idx + 1) % 4] == "whip" and -0.1 < t - beat(nxt) < 0:
            img = ov.whip(img, (1 + (t - beat(nxt)) / 0.1) ** 2, -1)
        if idx > 0 and a_ < 0.16 and kind != "mirada":
            img = transicion(img, tipos[idx % 4], a_, ov)
        if D <= bt < 55 and (bt % 4.0) * P < 0.07:
            img = glitch(img, 0.5, int(bt))
        # frases al pulso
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
