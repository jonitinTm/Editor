#!/usr/bin/env python3
"""Reel motivador con varios personajes: «la escalada».

Cinco escaladores (palitos de colores) suben una pared de montaña al ritmo de la canción.
Cada uno abandona por un motivo distinto: el distraído (móvil), el miedoso (mira abajo y baja),
el que se compara (se sienta), el impaciente (va a tope, se cansa y se cae). El constante sube
un paso por pulso y llega a la cima en el clímax. El aura de cada uno es su motivación: todos
brillan al empezar y se apaga al rendirse.

Mismo formato que reel_minero.py: lista de planos al pulso, transiciones que rotan, latido,
pantalla partida y mosaico, rótulos en la zona segura y solo la canción.

Uso:
  python3 reel_escalada.py guion.json salida.mp4 [--rapido] [--fotos carpeta] [--desde s --hasta s]
"""
import argparse, json, math, os, random, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Rx, Ry, Rz, S
from world import ENVS, merge, cube, cyl, PI
from estudio import mesh_inst, mesh_rock, mesh_cipres, mesh_lathe, roca
import modelos as MO
from modelos import pino, arbol, hierba, arbusto
from render_short import Overlay
from terreno import suelo
from reel_ritmo import ocluir, ss, lerp, stick_points, draw_stick2d, _pr, _add_glow, fx_2d, _text_img, burst
from reel_minero import (caja, tag_img, con_alfa, aura, chispas_aura, nubes, gotas, onda, glitch, transicion,
                         build_audio, volar)

TOP = 24.0                      # altura de la cima
LED = (7.0, 13.0)               # repisas
ZC = 0.35                       # z de los escaladores (delante de la pared)
PJ = {   # id: nombre, relleno, contorno, aura, carril x
    "R": ("EL DISTRAÍDO", (255, 86, 86), (130, 20, 30), (255, 90, 90), -2.8),
    "Y": ("EL MIEDOSO", (255, 210, 60), (140, 95, 0), (255, 210, 60), -1.4),
    "B": ("EL CONSTANTE", (80, 200, 255), (14, 84, 150), (60, 190, 255), 0.0),
    "P": ("EL IMPACIENTE", (190, 110, 255), (80, 30, 140), (190, 110, 255), 1.4),
    "G": ("EL QUE SE COMPARA", (90, 220, 120), (20, 100, 45), (90, 220, 120), 2.8),
}
ROCA = dict(pat="piedra", col2="#4e463f", pp=(0.32, 0, 0), spec=0.15)

# ----------------------------------------------------------------- escenario
def build_fijo(R, rng):
    out = defaultdict(list)
    # suelo, montañas con nieve, nubes, bosque
    suelo(R, out, "leafy_grass", centro=(0, 0, -10), tam=(160, 100), rep=2.6, tinte=(0.62, 0.76, 0.45), ondula=1.2,
          llano=14.0, calma=(0, 0), n=120)
    for k in range(8):
        x = -70 + k * 20 + rng.uniform(-5, 5); z = -rng.uniform(55, 80); s_ = rng.uniform(22, 34); hy = s_ * rng.uniform(0.8, 1.2)
        mesh_inst(R, out, ("monte", k % 3), lambda k=k: MO.montana(k % 3), T(x, -1, z) @ Ry(k) @ S(s_, hy, s_), "#6c7aa0",
                  (1, 1, 1), scl=(s_, hy, s_), spec=0.05)
        mesh_inst(R, out, ("nieve", k % 3), lambda k=k: MO.nieve(k % 3), T(x, -1, z) @ Ry(k) @ S(s_, hy, s_), "#eef2ff",
                  (1, 1, 1), scl=(s_, hy, s_), spec=0.3)
    for k in range(10):
        x = rng.uniform(-45, 45); y = rng.uniform(14, 36); z = -rng.uniform(28, 45); s_ = rng.uniform(2.5, 4.5)
        mesh_inst(R, out, ("nube", k % 3), lambda k=k: MO.nube(k % 3), T(x, y, z) @ S(s_ * 1.4, s_, s_), "#fff1e6",
                  (1, 1, 1), scl=(s_ * 1.4, s_, s_), emis=0.4, spec=0.0)
    for k in range(26):
        x = rng.choice([-1, 1]) * rng.uniform(10.5, 22); z = rng.uniform(-8, 10); s_ = rng.uniform(0.7, 1.2)
        (pino if k % 3 else arbol)(R, out, x, 0, z, s_, seed=k)
    for k in range(70):                     # hierba al pie de la pared
        hierba(R, out, rng.uniform(-10, 10), 0, rng.uniform(0.3, 4.5), rng.uniform(0.8, 1.4), seed=k)
    for k in range(9):                      # rocas, troncos y tocones al pie de la pared
        x = rng.choice([-1, 1]) * rng.uniform(4.5, 10); s_ = rng.uniform(0.5, 1.0)
        MO.piedra(R, out, T(x, 0, rng.uniform(0.4, 2.0)) @ Ry(rng.uniform(0, 6)) @ S(s_, s_, s_), seed=k, musgo=k % 2 == 0,
                  tinte=(0.58, 0.53, 0.47))
    MO.tronco_caido(R, out, T(-6.2, 0, 2.6) @ Ry(1.2) @ S(0.8, 0.8, 0.8))
    MO.tocon(R, out, T(7.4, 0, 2.2) @ Ry(0.5) @ S(0.8, 0.8, 0.8))
    for k in range(8):
        arbusto(R, out, rng.choice([-1, 1]) * rng.uniform(4, 10), 0, rng.uniform(0.5, 3), rng.uniform(0.8, 1.3), seed=k)
    # la pared: malla de roca con relieve, estratos y grietas (+ fondo para que no se vea a través)
    caja(R, out, T(0, TOP / 2, -2.4), (20, TOP, 1.6), "#5f574f", **ROCA)
    mesh_inst(R, out, "acantilado", lambda: MO.acantilado(5, -10.0, 10.0, 0.0, TOP), T(0, 0, 0), "#857a6e", (10, TOP / 2, 0.5),
              pat="piedra", col2="#4e463f", pp=(0.32, 0, 0), spec=0.12)
    for k in range(30):                     # bloques sueltos que sobresalen
        x = rng.uniform(-9.5, 9.5); y = rng.uniform(0.3, TOP - 0.5); s_ = rng.uniform(0.6, 1.3)
        if not MO.piedra(R, out, T(x, y - 0.3 * s_, -0.3) @ Ry(rng.uniform(0, 6)) @ S(s_, s_, s_), seed=k, musgo=k % 3 == 0,
                         tinte=rng.choice([(0.56, 0.5, 0.44), (0.47, 0.42, 0.37), (0.62, 0.56, 0.49)])):
            roca(R, out, T(x, y, -0.2) @ Ry(rng.uniform(0, 6)) @ Rz(rng.uniform(0, 6)), s_,
                 rng.choice(["#857a6e", "#6f665e", "#9a8e80"]), seed=k, **ROCA)
    for k in range(26):                     # matojos y hierba en la pared
        x = rng.uniform(-9.5, 9.5); y = rng.uniform(1, TOP - 1)
        (hierba if k % 2 else arbusto)(R, out, x, y, 0.1, rng.uniform(0.6, 1.0), seed=k)
    # presas por carril (el camino de cada uno)
    for nm, (_, _, _, _, x) in PJ.items():
        y = 0.6
        while y < TOP - 0.3:
            for sx in (-0.32, 0.32):
                roca(R, out, T(x + sx, y + (0.3 if sx > 0 else 0), 0.25), 0.15, "#b3a998", seed=int(y * 7 + x * 3) % 10,
                     **ROCA)
            y += 0.7
    # repisas: losas de roca con hierba y arbustos
    for yl in LED:
        x = -10.0; k = 0
        while x < 10:
            w = rng.uniform(1.8, 2.6)
            mesh_inst(R, out, ("losa", k % 4), lambda k=k: MO.roca_cincelada(2000 + k % 4, rough=0.12),
                      T(x + w / 2, yl - 0.27, 0.35) @ S(w * 1.15, 0.6, 1.6), "#8a7f73", (0.5, 0.5, 0.5),
                      scl=(w * 1.15, 0.6, 1.6), **ROCA)
            x += w * 0.9; k += 1
        for k in range(16):
            hierba(R, out, rng.uniform(-9.5, 9.5), yl + 0.02, rng.uniform(0.0, 0.9), rng.uniform(0.7, 1.1), seed=k + 40)
        for k in range(5):
            arbusto(R, out, rng.uniform(-9, 9), yl, rng.uniform(-0.1, 0.4), rng.uniform(0.7, 1.0), seed=k)
    # cima: césped, pinos, arbustos y un mojón de piedras
    caja(R, out, T(0, TOP + 0.05, -1.6), (20, 0.14, 3.24), "#6f9a3c", spec=0.05)
    for x in (-7.5, -5.2, 5.0, 7.8):
        pino(R, out, x, TOP, -2.0, 0.75, seed=int(x * 3))
    for k in range(20):
        hierba(R, out, rng.uniform(-9.5, 9.5), TOP + 0.1, rng.uniform(-1.5, 0.0), 1.0, seed=k + 80)
    for k, (x, s_) in enumerate(((-2.2, 0.45), (-2.2, 0.32), (-2.2, 0.22))):
        roca(R, out, T(x, TOP + 0.2 + k * 0.32, -0.8), s_, "#9a9086", seed=k, **ROCA)
    return out

# ----------------------------------------------------------------- poses
def pose_escalar(par, k, lean=0.12):
    s_ = (1 if par % 2 else -1) * math.cos(k * PI)
    return dict(sh_r=2.75 + 0.35 * s_, sh_l=2.75 - 0.35 * s_, el_r=0.45 - 0.25 * s_, el_l=0.45 + 0.25 * s_,
                hip_l=0.85 + 0.5 * s_, knee_l=1.25 + 0.4 * s_, hip_r=0.85 - 0.5 * s_, knee_r=1.25 - 0.4 * s_, lean=lean,
                shz_l=0.55 + 0.1 * s_, shz_r=0.55 - 0.1 * s_, hipz_l=0.38, hipz_r=0.38)   # brazos en V y piernas abiertas

def pose_mirar_arriba(t, ph=0.0):
    return dict(head_x=-0.45 + 0.05 * math.sin(t * 2 + ph), sh_l=0.15, sh_r=0.15, shz_l=0.15, shz_r=0.15,
                bob=0.03 * abs(math.sin(t * 3 + ph)))

def pose_colgado(t, ph=0.0):
    sw = math.sin(t * 3 + ph)
    return dict(sh_r=2.95, el_r=0.1, shz_r=0.42, sh_l=0.35 + 0.2 * sw, shz_l=0.55, el_l=0.3, hip_l=0.3 + 0.2 * sw, hip_r=0.1 - 0.2 * sw,
                knee_l=0.4, knee_r=0.3, sway=0.08 * sw, head_x=0.35)

def pose_sentado_borde(t, brazos="rodillas"):
    p = dict(hip_l=1.5, hip_r=1.45, knee_l=1.45, knee_r=1.55, bob=-0.47, lean=0.15, head_x=0.4 + 0.05 * math.sin(t * 1.2))
    if brazos == "movil":
        p.update(sh_l=1.1, el_l=1.25, sh_r=1.1, el_r=1.25, shz_l=-0.25, shz_r=-0.25, head_x=0.6)
    elif brazos == "cruzados":
        p.update(sh_l=0.75, el_l=2.1, sh_r=0.75, el_r=2.1, shz_l=-0.4, shz_r=-0.4, head_x=-0.25,
                 head_y=0.25 * math.sin(t * 6) * (0.5 + 0.5 * math.sin(t * 0.7)))
    elif brazos == "mareado":
        p.update(sh_l=0.3, shz_l=0.6, sh_r=0.3, shz_r=0.6, el_l=0.5, el_r=0.5, head_z=0.25 * math.sin(t * 5),
                 sway=0.12 * math.sin(t * 5), head_x=0.0)
    else:
        p.update(sh_l=0.9, el_l=0.6, sh_r=0.9, el_r=0.6)
    return p

def pose_caer(a):
    w = math.sin(a * 30)
    return dict(sh_r=2.6 + 0.5 * w, shz_r=0.7, sh_l=2.4 - 0.5 * w, shz_l=0.8, el_r=0.3, el_l=0.3, hip_l=0.6 + 0.4 * w,
                hip_r=0.2 - 0.4 * w, knee_l=1.0, knee_r=0.6, lean=-0.1)

def pose_victoria(a):
    k = ss(0.05, 0.35, a)
    return dict(sh_r=lerp(1.0, 3.0, k), shz_r=0.25 * k, el_r=0.1, sh_l=lerp(0.6, 2.8, k), shz_l=0.45 * k,
                el_l=0.15, bob=0.12 * k * abs(math.sin(a * 5)), lean=-0.08 * k, head_x=-0.2 * k)

# ----------------------------------------------------------------- utilidades 2D
def telefono(img, vp, J, t):
    W, H = img.size
    m = (J["mano_l"] + J["mano_r"]) / 2 + np.array([0, 0.05, 0.12])
    q = _pr(vp, m, W, H)
    if not q: return
    foc = H / 2 / math.tan(math.radians(40) / 2); w = 0.11 * foc / q[2]; h = 0.19 * foc / q[2]
    arr = np.asarray(img.convert("RGB"), np.float32)
    _add_glow(arr, q[0], q[1] - h * 0.3, 0.7 * foc / q[2], (120, 200, 255), 0.55 + 0.15 * math.sin(t * 9))
    img.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([q[0] - w / 2, q[1] - h / 2, q[0] + w / 2, q[1] + h / 2], radius=max(1, int(w * 0.2)),
                        fill=(40, 40, 52, 255), outline=(15, 15, 20, 255), width=max(1, int(w * 0.12)))
    d.rectangle([q[0] - w * 0.36, q[1] - h * 0.4, q[0] + w * 0.36, q[1] + h * 0.36], fill=(150, 220, 255, 255))

def estrellas_mareo(img, vp, head, t):
    W, H = img.size; foc = H / 2 / math.tan(math.radians(40) / 2); d = ImageDraw.Draw(img)
    for i in range(4):
        ang = t * 5 + i * PI / 2
        p = head + np.array([math.cos(ang) * 0.42, 0.3 + 0.06 * math.sin(ang * 2), math.sin(ang) * 0.42 + 0.2])
        q = _pr(vp, p, W, H)
        if not q: continue
        r = 0.09 * foc / q[2]; x, y = q[0], q[1]; w_ = r * 0.38
        pts = []
        for k in range(10):
            a = -PI / 2 + k * PI / 5; rr = r if k % 2 == 0 else w_
            pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
        d.polygon(pts, fill=(255, 225, 70, 255), outline=(130, 85, 0, 255))

def temblor(img, vp, J, t):
    """Rayitas de miedo a los lados del cuerpo."""
    W, H = img.size; d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        for k in range(3):
            p0 = J["cuello"] + np.array([sx * (0.4 + 0.05 * math.sin(t * 40 + k)), -0.15 - k * 0.18, 0.3])
            q0 = _pr(vp, p0, W, H); q1 = _pr(vp, p0 + np.array([sx * 0.18, 0.05, 0]), W, H)
            if q0 and q1:
                d.line([q0[:2], q1[:2]], fill=(255, 255, 255, 230), width=max(2, int(W / 260)))

def altimetro(img, sc, alturas, t):
    """Barra de altura con un punto por escalador y la bandera arriba."""
    W, H = img.size; d = ImageDraw.Draw(img)
    x = int(70 * sc); y0 = int(330 * sc); y1 = int(1350 * sc)
    d.rounded_rectangle([x - 9 * sc, y0, x + 9 * sc, y1], radius=int(9 * sc), fill=(20, 16, 22, 170),
                        outline=(255, 255, 255, 200), width=max(2, int(3 * sc)))
    fy = y0 - 40 * sc
    d.line([(x, fy - 30 * sc), (x, fy + 25 * sc)], fill=(255, 255, 255, 255), width=max(2, int(5 * sc)))
    d.polygon([(x, fy - 30 * sc), (x + 40 * sc, fy - 18 * sc), (x, fy - 6 * sc)], fill=(255, 214, 58, 255),
              outline=(120, 80, 0, 255))
    for i, (nm, h) in enumerate(sorted(alturas.items(), key=lambda kv: kv[1])):
        yy = y1 - (y1 - y0) * max(0.0, min(1.0, h / TOP)); rr = 15 * sc
        dx = (i - 2) * 9 * sc
        d.ellipse([x + dx - rr, yy - rr, x + dx + rr, yy + rr], fill=PJ[nm][1] + (255,), outline=PJ[nm][2] + (255,),
                  width=max(2, int(4 * sc)))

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

    # --- pasos de cada escalador (cada paso sube 'paso' metros)
    def pasos(b0, b1, cada, paso):
        out = []; b = b0
        while b < b1 - 1e-6:
            out.append((beat(b), paso)); b += cada
        return out
    STEPS = {
        "R": pasos(D, D + 8, 0.5, LED[0] / 16),
        "Y": pasos(D, D + 14, 1.0, 9.5 / 14),
        "G": pasos(D, D + 18, 1.0, LED[1] / 18),
        "P": pasos(D, D + 10.5, 0.5, 12.6 / 21) + pasos(D + 11, D + 18, 1.0, 4.4 / 7),
        "B": pasos(D, D + 40, 1.0, (TOP - 0.6) / 40),
    }
    def subida(nm, t):
        y = 0.0; n = 0; k = 1.0
        for (h, st) in STEPS[nm]:
            if t >= h:
                f = ss(0, 0.22, t - h); y += st * f; n += 1; k = f
        return y, n, k
    t_tel = beat(D + 9); t_miedo = beat(D + 14); t_baja0 = beat(D + 16); t_baja1 = beat(D + 20)
    t_sienta_G = beat(D + 18.2); t_cansa = beat(D + 18); t_cae = beat(D + 24)
    t_cima = beat(D + 40)
    caida_t = math.sqrt(2 * (17.0 - LED[1]) / 17)

    def estado(nm, t):
        """(x, y, yaw, pose, extra)"""
        x = PJ[nm][4]; bt = (t - B0) / P
        if bt < D - 0.5:
            return x, 0.0, 0.0, pose_mirar_arriba(t, x), None
        if bt < D:                       # se giran hacia la pared
            k = ss(D - 0.5, D, bt)
            return x, 0.0, lerp(0.0, PI, k), pose_mirar_arriba(t, x), None
        y, n, k = subida(nm, t)
        if nm == "R" and t >= t_tel - P:
            a = t - (t_tel - P)
            if a < P: return x, LED[0] - 0.4 * ss(0, P, a), lerp(PI, 2 * PI, ss(0, P, a)), pose_sentado_borde(t), None
            return x, LED[0] - 0.4, 0.0, pose_sentado_borde(t, "movil"), "movil"
        if nm == "Y" and t >= t_miedo:
            if t < t_baja0:
                p = pose_escalar(n, 0.5); p["head_x"] = 0.75; p["sway"] = 0.05 * math.sin(t * 50)
                return x + 0.025 * math.sin(t * 60), y, PI, p, "miedo"
            if t < t_baja1:
                u = (t - t_baja0) / (t_baja1 - t_baja0)
                yy = lerp(y, 0.0, ss(0, 1, u)); kk = (u * 9) % 1
                return x, yy, PI, pose_escalar(int(u * 9), kk), "miedo"
            a = t - t_baja1
            return x, 0.0, lerp(PI, 2 * PI, ss(0, 0.4, a)), dict(pose_sentado_borde(t), bob=-0.47, hip_l=1.6, hip_r=1.5,
                                                                knee_l=1.9, knee_r=1.8, head_x=0.6), None
        if nm == "G" and t >= t_sienta_G:
            a = t - t_sienta_G
            return x, LED[1] - 0.4 * ss(0, 0.4, a), lerp(PI, 2 * PI, ss(0, 0.4, a)), pose_sentado_borde(t, "cruzados"), None
        if nm == "P" and t >= t_cansa:
            if t < t_cae:
                return x, y - 0.2 * ss(0, 0.5, t - t_cansa), PI, pose_colgado(t), "cansado"
            a = t - t_cae
            if a < caida_t:
                return x, 17.0 - 0.2 - 0.5 * 17 * a * a, PI + a * 6, pose_caer(a), "cae"
            b = a - caida_t
            if b < 0.3:
                kq = math.sin(b / 0.3 * PI)
                return x, LED[1], 0.0, dict(hip_l=0.9 * kq, hip_r=0.9 * kq, knee_l=1.5 * kq, knee_r=1.5 * kq, bob=-0.3 * kq), None
            return x, LED[1] - 0.4, 0.0, pose_sentado_borde(t, "mareado"), "mareado"
        if nm == "B" and t >= t_cima:
            a = t - t_cima
            if a < 0.35:
                kq = ss(0, 0.35, a)
                return x, lerp(y, TOP, kq), lerp(PI, 2 * PI, kq), dict(pose_escalar(n, 0.5), lean=0.3 * (1 - kq)), None
            return x, TOP, 0.0, pose_victoria(a - 0.35), "cima"
        return x, y, PI, pose_escalar(n, k), "sube"

    def activo(nm, t):
        return {"R": t < t_tel, "Y": t < t_miedo, "G": t < t_sienta_G, "P": t < t_cansa, "B": True}[nm]

    # --- planos al pulso
    SHOTS = [(0, "cima_vacia", None, 0), (3, "bajada", None, 0), (9, "ancho", None, 0), (10, "cerca", "R", 0),
             (11, "cerca", "Y", 0), (12, "cerca", "G", 0), (13, "cerca", "P", 0), (14, "cerca", "B", 0),
             (15, "ancho", None, 0), (17, "contra", "P", 6), (19, "split", ("R", "B"), 0), (21, "picado", "Y", 0),
             (23, "cerca", "R", -5), (25, "ancho", None, 0), (27, "contra", "B", 0), (29, "picado", "Y", 6),
             (31, "cerca", "Y", 0), (33, "cerca", "G", -5), (35, "split", ("G", "P"), 0), (37, "cerca", "P", 6),
             (39, "caida", "P", 0), (41, "ancho", None, 0), (43, "contra", "B", 0), (45, "picado", "B", 0),
             (47, "cerca", "B", -6), (49, "ancho", None, 0), (51, "contra", "B", 6), (52, "cerca", "B", -6),
             (53, "picado", "B", 0), (54, "cerca", "B", 5), (55, "cima", "B", 0), (57, "contra", "B", -5),
             (59, "mosaico", ("R", "Y", "G", "P"), 0), (61.5, "final", None, 0)]
    def plano(t):
        bt = (t - B0) / P
        i = max((k for k, s in enumerate(SHOTS) if s[0] <= bt), default=0)
        b0 = SHOTS[i][0]; b1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else (total - B0) / P + 0.01
        return i, SHOTS[i], max(0.0, min(1.0, (bt - b0) / (b1 - b0))), beat(b0)

    def camara(t, kind, subj, u, idx):
        side = 1 if idx % 2 else -1; ue = ss(0, 1, u)
        if kind in ("cerca", "contra", "picado", "sub", "sub4"):
            x, y = estado(subj, t)[:2]
            if kind == "cerca":
                tgt = np.array([x, y + 1.0, ZC]); eye = tgt + np.array([side * 1.4, 0.4, lerp(5.8, 5.0, ue)])
            elif kind == "contra":
                tgt = np.array([x, y + 1.6, ZC]); eye = tgt + np.array([side * 0.9, -2.3, lerp(5.2, 4.6, ue)])
            elif kind == "picado":
                tgt = np.array([x, y + 0.4, ZC]); eye = np.array([x + 0.7 * side, y + 4.4 - 0.3 * ue, 5.6])
            elif kind == "sub":
                tgt = np.array([x, y + 0.95, ZC]); eye = tgt + np.array([side * 0.8, 0.3, 7.0])
            else:                        # mosaico: se recorta el centro, hay que alejarse más
                tgt = np.array([x, y + 1.0, ZC]); eye = tgt + np.array([side * 0.6, 0.5, 10.5])
            return eye, tgt, FOV
        if kind == "cima_vacia":
            tgt = np.array([0.0, TOP + 1.2, 0]); return tgt + np.array([lerp(-2.5, -1.5, ue), 0.6, lerp(10.0, 8.5, ue)]), tgt, FOV
        if kind == "bajada":
            tgt = np.array([0.0, lerp(TOP + 1.0, 1.5, ue), 0]); d = lerp(9.0, 15.0, ue)
            return tgt + np.array([0, 0.1 * d, d]), tgt, FOV
        if kind == "ancho":
            ys = [estado(n, t)[1] for n in PJ if activo(n, t)]
            lo, hi = min(ys), max(ys)
            ty = (lo + hi) / 2 + 1.0; d = max(18.0, (hi - lo + 4.5) / 0.728) * lerp(1.04, 0.96, ue)
            tgt = np.array([0.0, ty, 0]); return tgt + np.array([0, 0.1 * d, d]), tgt, FOV
        if kind == "caida":
            tgt = np.array([1.4, lerp(16.0, 14.2, ue), ZC]); return tgt + np.array([1.6, 0.6, 8.0]), tgt, FOV
        if kind == "cima":
            tgt = np.array([0.0, TOP + 1.2, ZC]); return tgt + np.array([1.4, -1.0, lerp(6.0, 5.2, ue)]), tgt, FOV
        k = ss(0, 0.8, u)                # final: se aleja y enseña a los cinco
        tgt = np.array([0.0, lerp(TOP, 12.6, k), 0]); d = lerp(8.0, 37.0, k)
        return tgt + np.array([0, 0.08 * d, d]), tgt, FOV

    # --- efectos ligados a pasos y momentos
    rng = random.Random(3)
    piedras = [dict(t=t_cae + rng.uniform(-0.05, 0.1), c=np.array([1.4 + rng.uniform(-0.4, 0.4), 17.0, 0.4]),
                    v=np.array([rng.uniform(-1, 1), rng.uniform(0, 2), rng.uniform(0, 1)]), s=rng.uniform(0.08, 0.16),
                    rot=(rng.uniform(-8, 8), rng.uniform(-8, 8)), seed=j, col="#8b8178", kw=ROCA) for j in range(10)]
    fx2 = [dict(tipo="polvo", t0=t_cae + caida_t, c=np.array([1.4, LED[1] + 0.1, 0.5]), n=16, seed=5, col="#cfc6b8",
                life=1.0, r=0.9),
           dict(tipo="destellos", t0=t_cima + 0.3, c=np.array([0.0, TOP + 1.2, 0.4]), n=26, seed=6, life=99, gold=True),
           dict(tipo="chispas", t0=t_cima + 0.35, c=np.array([0.6, TOP + 0.4, 0.4]), n=36, seed=7)]

    # --- render
    R = Renderer(W, H, samples=4 if not args.rapido else 2, shadow_size=2048 if not args.rapido else 1024)
    ov = Overlay(W, H)
    fijo = build_fijo(R, random.Random(21))
    env = dict(ENVS["tarde"]); env.update(fog=0.004, sun_dir=(0.68, 0.5, 0.53), sun_col=(1.1, 0.8, 0.56), fill=0.24)
    tmp = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_escalada"); os.makedirs(tmp, exist_ok=True)
    wav = build_audio(g, [], [], 0, 0, total, tmp)
    t_a = args.desde; t_b = args.hasta or total
    nframes = int(round((t_b - t_a) * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-ss", f"{t_a:.3f}", "-i", wav, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18" if not args.rapido else "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", args.salida], stdin=subprocess.PIPE)
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)
    SOL = np.array([9.0, 26.0, -70.0])

    def aura_k(nm, t):
        bt = (t - B0) / P
        pul = math.exp(-((bt % 1.0) * P) * 7) if D <= bt < D + 40 else 0.0
        base = 0.35 * ss(D - 1, D, bt) + 0.45 * ss(D - 0.2, D, bt) * (1 - ss(D + 2, D + 6, bt))
        fin = {"R": t_tel, "Y": t_miedo, "G": t_sienta_G, "P": t_cae}.get(nm)
        if nm == "B":
            k = 0.35 * ss(D - 1, D, bt) + 0.25 * pul + 0.5 * ss(D + 28, D + 40, bt) + 0.3 * pul * ss(D + 32, D + 40, bt)
            if t >= t_cima:
                a = t - t_cima; k = 1.0 + 1.4 * math.exp(-a * 1.5) + 0.15 * math.sin(a * 6)
            return k
        k = base + 0.3 * pul
        if nm == "P": k = (0.5 + 0.45 * pul) * ss(D - 0.5, D, bt) * (1 - ss(D + 14, D + 20, bt))
        return k * (1 - ss(0, 0.6, (t - fin))) if t >= fin else k

    def vista(t, dyn, eye, tgt, fov, kind):
        bt = (t - B0) / P
        if D <= bt < D + 40:
            fov *= 1 - (0.03 if bt < D + 32 else 0.05) * math.exp(-((bt % 1.0) * P) * 9)
        if t >= t_cima and t - t_cima < 0.6:
            fov *= 1 - 0.12 * math.exp(-(t - t_cima) * 5)
        if 0 <= t - (t_cae + caida_t) < 0.3:
            a = t - t_cae - caida_t; eye = eye + np.array([math.sin(t * 90), math.sin(t * 70), 0]) * 0.12 * math.exp(-a * 10)
        img, vp = R.render(merge(fijo, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=np.array([tgt[0], tgt[1], 0]),
                           shadow_extent=16, ao=1.0)
        img = ov.grade(img).convert("RGBA")
        # sol: amanece cuando el constante llega arriba
        q = _pr(vp, SOL, W, H)
        if q:
            arr = np.asarray(img.convert("RGB"), np.float32); foc = H / 2 / math.tan(math.radians(fov) / 2)
            kk = 0.35 + (1.1 * ss(0, 1.5, t - t_cima) if t >= t_cima else 0)
            _add_glow(arr, q[0], q[1], 26 * foc / q[2] * (1 + 0.4 * kk), (255, 200, 120), kk)
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        fx_2d(img, vp, fov, t, fx2, "detras")
        foc = H / 2 / math.tan(math.radians(fov) / 2)
        heads = {}
        orden = sorted(PJ, key=lambda n: -estado(n, t)[1])
        for nm in orden:
            name, cf, ci, ca, _ = PJ[nm]
            x, y, yaw, pose, ex = estado(nm, t)
            J, hold = stick_points(T(x, y, ZC) @ Ry(yaw), pose)
            heads[nm] = J["cabeza"]
            capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
            draw_stick2d(capa, vp, eye, fov, J, hold, color=cf, ink=ci)
            capa = ocluir(capa, R, vp, fov, J, hold, margen=0.55)   # van pegados a la pared
            k = aura_k(nm, t)
            col_a = ca if not (nm == "B" and t >= t_cima) else tuple(int(lerp(c1, c2, ss(0, 1, t - t_cima)))
                                                                     for c1, c2 in zip(ca, (255, 214, 70)))
            aura(img, capa, col_a, k, t, sc)
            chispas_aura(img, vp, x, y, col_a, k, t, ord(nm))
            # fantasmas de velocidad de los que van a tope
            if nm in ("P", "R") and ex == "sube" and D <= bt < D + (10 if nm == "P" else 8):
                for kk, al in ((2, 0.25), (1, 0.4)):
                    x2, y2, yw2, p2, _ = estado(nm, t - kk * 0.05)
                    J2, h2 = stick_points(T(x2, y2, ZC) @ Ry(yw2), p2)
                    g_ = Image.new("RGBA", img.size, (0, 0, 0, 0))
                    draw_stick2d(g_, vp, eye, fov, J2, h2, color=cf, ink=cf)
                    img.alpha_composite(con_alfa(g_, al))
            img.alpha_composite(capa)
            if ex == "movil": telefono(img, vp, J, t)
            if ex == "miedo": temblor(img, vp, J, t)
            if ex == "mareado": estrellas_mareo(img, vp, J["cabeza"], t)
        # magnesio: nubecitas blancas en cada paso; estallido en los pasos del constante
        lista = []
        for nm in PJ:
            for (h, _) in STEPS[nm]:
                if 0 <= t - h < 0.5 and activo(nm, h + 0.01):
                    xx, yy = estado(nm, h + 0.01)[:2]
                    lista.append((h, np.array([xx, yy + 1.9, ZC]), 3 if nm != "B" else 4, 0.45, int(h * 100) + ord(nm)))
        nubes(img, vp, lista, t, col=(245, 242, 236), ink=(150, 140, 130))
        for (h, _) in STEPS["B"]:
            if 0 <= t - h < 0.16:
                xx, yy = estado("B", h + 0.01)[:2]
                q = _pr(vp, (xx + 0.3, yy + 2.0, ZC + 0.2), W, H)
                if q: burst(img, q[:2], t - h, sc * (0.5 if bt < D + 32 else 0.8) * 12 / max(5, eye[2] - ZC), seed=int(h * 100))
        gotas(img, vp, heads["P"], t, t_cansa, t_cae, 7)
        gotas(img, vp, heads["Y"], t, t_miedo, t_baja0, 8)
        if D + 32 <= bt < D + 40: gotas(img, vp, heads["B"], t, beat(D + 32), beat(D + 40), 9)
        fx_2d(img, vp, fov, t, fx2, "delante")
        if t >= t_cima:
            a = t - t_cima
            q = _pr(vp, (0.0, TOP + 1.0, ZC), W, H)
            if q:
                if a < 0.16: burst(img, q[:2], a, sc * 2.4, seed=4)
                onda(img, q[:2], a, sc); onda(img, q[:2], a - 0.12, sc * 0.7)
        # rótulos encima de la cabeza en los planos generales
        if kind == "ancho" and D - 6 <= bt < D + 26:
            for nm in PJ:
                if not activo(nm, t) and bt > D: continue
                q = _pr(vp, heads[nm] + np.array([0, 0.55, 0.3]), W, H)
                if q:
                    tg = tag_img(PJ[nm][0], int(34 * sc), PJ[nm][1], PJ[nm][2], max(3, int(5 * sc)))
                    img.alpha_composite(tg, (int(q[0] - tg.width / 2), int(q[1] - tg.height)))
        return img

    t0w = time.time()
    for fi in range(nframes):
        t = t_a + fi / fps
        bt = (t - B0) / P
        dyn = defaultdict(list)
        for p in piedras:
            if 0 <= t - p["t"] < 3: volar(R, dyn, p, t, LED[1] + 0.07)
        if t >= t_cima + 0.3:            # bandera que se clava y ondea
            a = t - t_cima - 0.3; k = ss(0, 0.25, a)
            yb = TOP + 0.88 * (1 - k)
            mesh_inst(R, dyn, "mastil", MO.mastil, T(0.75, yb, 0.1), "#e8e8ea", (0.1, 1.2, 0.1), spec=0.8)
            fa = int((t * 1.6 % 1.0) * 12)
            mesh_inst(R, dyn, ("banderin", fa), lambda: MO.banderin(fa / 12), T(0.79, yb + 1.85, 0.1), (0.3, 0.75, 1.0),
                      (0.5, 0.3, 0.1), emis=0.2)
        idx, shot, u, tcut = plano(t)
        kind, subj, roll = shot[1], shot[2], shot[3]
        if kind in ("split", "mosaico"):
            vs = []
            for nm in subj:
                e_, g_, f_ = camara(t, "sub" if kind == "split" else "sub4", nm, u, idx)
                vs.append((nm, vista(t, dyn, e_, g_, f_, "sub")))
            img = Image.new("RGBA", (W, H)); dd = ImageDraw.Draw(img)
            if kind == "split":
                for i, (nm, v) in enumerate(vs):
                    img.paste(v.crop((0, H // 4, W, H // 4 + H // 2)), (0, i * H // 2))
                dd.rectangle([0, H // 2 - int(5 * sc), W, H // 2 + int(5 * sc)], fill=(255, 255, 255, 255))
                for i, (nm, _) in enumerate(vs):
                    tg = tag_img(PJ[nm][0], int(56 * sc), PJ[nm][1], PJ[nm][2], max(4, int(7 * sc)))
                    img.alpha_composite(tg, (int(48 * sc), int(H * 0.1) if i == 0 else H // 2 + int(40 * sc)))
            else:
                for i, (nm, v) in enumerate(vs):
                    cx, cy = (i % 2) * W // 2, (i // 2) * H // 2
                    img.paste(v.crop((W // 4, H // 4, W // 4 + W // 2, H // 4 + H // 2)), (cx, cy))
                dd.rectangle([W // 2 - int(4 * sc), 0, W // 2 + int(4 * sc), H], fill=(255, 255, 255, 255))
                dd.rectangle([0, H // 2 - int(4 * sc), W, H // 2 + int(4 * sc)], fill=(255, 255, 255, 255))
                for i, (nm, _) in enumerate(vs):
                    tg = tag_img(PJ[nm][0], int(32 * sc), PJ[nm][1], PJ[nm][2], max(3, int(5 * sc)))
                    img.alpha_composite(tg, ((i % 2) * W // 2 + int(24 * sc), (i // 2) * H // 2 + int(H * 0.06)))
        else:
            eye, tgt, fov = camara(t, kind, subj, u, idx)
            img = vista(t, dyn, eye, tgt, fov, kind)
            if roll:
                ang = roll * (1 - 0.3 * u); z = 1 + abs(math.sin(math.radians(ang))) * 1.15
                big = img.resize((int(W * z), int(H * z)), Image.BICUBIC).rotate(ang, Image.BICUBIC)
                img = big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width - W) // 2 + W, (big.height - H) // 2 + H))
            if kind in ("cerca", "contra", "picado", "caida", "cima") and subj:
                tg = tag_img(PJ[subj][0], int(58 * sc), PJ[subj][1], PJ[subj][2], max(4, int(7 * sc)))
                img.alpha_composite(con_alfa(tg, min(1.0, (t - tcut) * 6)), (int(48 * sc), int(H * 0.1)))
            if D <= bt < D + 40 and kind == "ancho":
                altimetro(img, sc, {n: estado(n, t)[1] for n in PJ}, t)
        # momentos top
        for tm, dur, fl in ((beat(D), 0.5, 110), (beat(D + 32), 0.45, 110), (t_cae, 0.4, 0), (t_cima, 0.7, 0)):
            a_ = t - tm
            if 0 <= a_ < dur:
                ov.speed_lines(img, fi, a_)
                if fl and a_ < 0.2: img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(fl * (1 - a_ / 0.2)))))
        if 0 <= t - t_cima < 0.3:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 240, 200, int(210 * (1 - (t - t_cima) / 0.3)))))
        # transiciones en cada corte
        a_ = t - tcut
        tipos = ("whip", "zoom", "glitch", "flash")
        nxt = SHOTS[idx + 1][0] if idx + 1 < len(SHOTS) else None
        if nxt is not None and tipos[(idx + 1) % 4] == "whip" and -0.1 < t - beat(nxt) < 0:
            img = ov.whip(img, (1 + (t - beat(nxt)) / 0.1) ** 2, -1)
        if idx > 0 and a_ < 0.16:
            img = transicion(img, tipos[idx % 4], a_, ov)
        if D <= bt < D + 40 and (bt % 4.0) * P < 0.07:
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
