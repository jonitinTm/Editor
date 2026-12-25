"""Escenarios de vista lateral (como un escenario de teatro) con look cinematográfico para el modo cine del motor.

  from escenarios import taller_noche
  esc = taller_noche(R)                    # construye la escena fija y prepara el cielo
  env = esc.env(t)                         # entorno con luces puntuales (parpadeo de llamas) para R.render
  esc.fijo                                 # instancias fijas para merge(fijo, dyn)
  esc.post(img, vp, t)                     # efectos 2D de luz: halos de llamas, haz de luna, motas de polvo

Cámara lateral: mirando a -z, el suelo de juego es z ≈ 0 entre x = -2,2 y x = 2,2 (en vertical caben ~4,5 m de ancho).
Todo el atrezo es CC0 de Poly Haven (fotogrametría) y las superficies grandes usan texturas fotográficas en proyección
triplanar (texemis = -3), así que no hace falta preparar UV.
"""
import math, random
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from engine import T, Ry, Rz, Rx, S, inst, mesh_cyl, mesh_rbox
from world import cube
from terreno import suelo, textura
from cielo import cielo_sintetico
import modelos_ext as X

def mat(R, tex, rep=1.5, tinte=(0.8, 0.8, 0.8), spec=0.08, shin=20.0):
    """Material fotográfico triplanar para cubos y mallas sin UV."""
    tl = R.layer(("phtex", tex), lambda: textura(tex))
    return dict(tex=tl, texemis=-3.0, pp=(rep, 0, 0), spec=spec, shin=shin, edge=0), tinte

def caja(R, out, c, size, m):
    kw, tinte = m
    cube(R, out, T(*c), size, tinte, **kw)

def cilindro(R, out, c, r, h, m, seg=28):
    kw, tinte = m
    key = R.mesh(("cil", r, h, seg), lambda: mesh_cyl(r, r, h, seg))
    out[key].append(inst(T(c[0], c[1] + h / 2, c[2]), tinte, half=np.array([r, h / 2, r]), **kw))

_BB = {}
def ph(R, out, aid, x, y, z, yaw=0.0, s=1.0, **kw):
    """Coloca un modelo de Poly Haven con la base en y, centrado en (x, z)."""
    if aid not in _BB:
        v = np.concatenate([p[0][:, :3] for p in X.modelo(aid)]); _BB[aid] = (v.min(0), v.max(0))
    lo, hi = _BB[aid]; c = (lo + hi) / 2
    X.poner(R, out, aid, T(x, y, z) @ Ry(yaw) @ S(s, s, s) @ T(-c[0], -lo[1], -c[2]), **kw)
    return (hi - lo) * s

class Escenario:
    def __init__(self):
        self.fijo = defaultdict(list); self.llamas = []; self.cielo = None; self.exposicion = 1.0
        self.haces = []; self.polvo = []; self.fuegos = []

    def env(self, t, exposicion=None):
        luces = []
        for i, (p, col, k, r) in enumerate(self.llamas):
            fl = 1.0 + 0.10 * math.sin(t * 13 + i * 2.1) + 0.06 * math.sin(t * 29 + i * 5.3)
            luces.append((tuple(p), tuple(c * k * fl for c in col), r))
        e = self.cielo.env(exposicion=exposicion or self.exposicion, sol=self.cielo.sol_energia, niebla=0.02)
        e["luces"] = luces
        return e

    def post(self, img, vp, t, fov):
        """Luz 2D sobre el render: halos cálidos de las llamas, haz de luna y motas de polvo."""
        W, H = img.size
        def pr(p):
            q = vp @ np.array([p[0], p[1], p[2], 1.0])
            return None if q[3] <= 0.05 else ((q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H, q[3])
        foc = H / 2 / math.tan(math.radians(fov) / 2)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for (a, b, w0, w1, col, al) in self.haces:                      # haces de luz (volumétricos falsos)
            qa, qb = pr(a), pr(b)
            if not (qa and qb): continue
            wa, wb = w0 * foc / qa[2], w1 * foc / qb[2]
            dx, dy = qb[0] - qa[0], qb[1] - qa[1]; L = math.hypot(dx, dy) + 1e-6; nx, ny = -dy / L, dx / L
            d.polygon([(qa[0] + nx * wa, qa[1] + ny * wa), (qa[0] - nx * wa, qa[1] - ny * wa),
                       (qb[0] - nx * wb, qb[1] - ny * wb), (qb[0] + nx * wb, qb[1] + ny * wb)], fill=col + (al,))
        lay = lay.filter(ImageFilter.GaussianBlur(W / 40))
        img.alpha_composite(lay)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
        for i, (p, col, k, r) in enumerate(self.llamas):               # halo de cada llama
            q = pr(p)
            if not q: continue
            fl = (1.0 + 0.12 * math.sin(t * 13 + i * 2.1)) * min(1.0, 0.35 + k / 4)
            for rr, al in ((0.9, 30), (0.45, 60), (0.16, 150)):
                R_ = rr * fl * foc / q[2]
                g.ellipse([q[0] - R_, q[1] - R_, q[0] + R_, q[1] + R_], fill=tuple(int(min(255, c * 255)) for c in col) + (al,))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(W / 90)))
        fz = Image.new("RGBA", img.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fz)
        for i, (p, alto) in enumerate(self.fuegos):                      # llamas 2D animadas
            q = pr(p)
            if not q: continue
            h0 = alto * foc / q[2]
            for capa_, (k, col) in enumerate(((1.0, (255, 110, 25, 235)), (0.72, (255, 170, 50, 245)), (0.42, (255, 240, 190, 255)))):
                pts = []
                for j in range(24):
                    a = j / 24 * 2 * math.pi
                    r = (0.5 - 0.5 * math.cos(a)) ** 0.8           # lágrima: punta arriba, ancha abajo
                    wob = 1 + 0.18 * math.sin(t * 17 + i * 3 + j * 0.9 + capa_) + 0.1 * math.sin(t * 31 + j * 2.1)
                    xx = math.sin(a) * 0.32 * h0 * k * (0.35 + 0.65 * r)
                    yy = -math.cos(a) * 0.5 * h0 * k * wob
                    sway = 0.12 * h0 * math.sin(t * 6 + i) * max(0.0, math.cos(a))
                    pts.append((q[0] + xx + sway, q[1] - 0.5 * h0 * k + yy + 0.42 * h0 * (1 - k)))
                fd.polygon(pts, fill=col)
        img.alpha_composite(fz.filter(ImageFilter.GaussianBlur(max(1.0, W / 600))))
        rng = random.Random(7); mot = ImageDraw.Draw(img)                # motas de polvo flotando en la luz
        for k in range(self.polvo and 45 or 0):
            x0, x1, y0, y1, z0 = self.polvo
            p = np.array([rng.uniform(x0, x1) + 0.15 * math.sin(t * 0.4 + k), (rng.uniform(y0, y1) + t * 0.05 * rng.uniform(0.3, 1)) % (y1 - y0) + y0,
                          z0 + rng.uniform(-0.5, 0.5)])
            q = pr(p)
            if q:
                r_ = max(0.6, 0.0045 * foc / q[2]); a_ = int(70 + 60 * math.sin(t * 2 + k))
                mot.ellipse([q[0] - r_, q[1] - r_, q[0] + r_, q[1] + r_], fill=(220, 230, 255, max(0, a_)))
        return grado_cine(img)

_VIG = {}
def grado_cine(img, bloom=0.45, vineta=0.55):
    """Gradación de cine: resplandor de las luces fuertes (bloom) y viñeta suave."""
    W, H = img.size
    a = np.asarray(img.convert("RGB"), np.float32)
    sm = img.convert("RGB").resize((W // 4, H // 4), Image.BILINEAR)
    b = np.asarray(sm, np.float32); lum = b.mean(2, keepdims=True)
    b = b * np.clip((lum - 150) / 80, 0, 1)
    bl = np.asarray(Image.fromarray(b.astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 70)).resize((W, H), Image.BILINEAR), np.float32)
    a = 255 - (255 - a) * (1 - bloom * bl / 255)                    # mezcla en pantalla
    if (W, H) not in _VIG:
        yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        _VIG[(W, H)] = (1 - vineta * np.clip((r - 0.45) / 0.9, 0, 1) ** 1.6)[..., None].astype(np.float32)
    a = a * _VIG[(W, H)]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")

def antorcha_pared(R, esc, x, y, z):
    """Antorcha de pared: soporte de hierro, mango de madera, llama emisiva y luz puntual cálida."""
    out = esc.fijo
    hierro = mat(R, "rusty_metal_02" if False else "rock_boulder_dry", 0.5, (0.18, 0.16, 0.15), spec=0.3, shin=40)
    caja(R, out, (x, y - 0.05, z + 0.08), (0.08, 0.3, 0.16), hierro)
    madera = mat(R, "dark_wood", 0.4, (0.5, 0.38, 0.28))
    kw, tin = madera
    key = R.mesh(("cil", 0.035, 0.45, 12), lambda: mesh_cyl(0.035, 0.05, 0.45, 12))
    out[key].append(inst(T(x, y, z + 0.2) @ Rx(-0.35), tin, half=np.array([0.05, 0.22, 0.05]), **kw))
    fuego = (1.0, 0.55, 0.18)
    esc.fuegos.append((np.array([x, y + 0.36, z + 0.36]), 0.3))
    esc.llamas.append((np.array([x, y + 0.6, z + 0.42]), fuego, 2.8, 7.0))

def taller_noche(R, seed=3, ancho=6.0):
    """Taller de escultor de noche: pared de sillares, columnas, ventana con luna, estanterías con jarrones,
    antorchas, barriles y escalera. Suelo de juego en z ≈ 0, x ∈ [-2.2, 2.2]."""
    esc = Escenario(); out = esc.fijo; rng = random.Random(seed)
    esc.cielo = cielo_sintetico("noche_taller", arriba=(0.09, 0.12, 0.24), horizonte=(0.08, 0.1, 0.17),
                                abajo=(0.05, 0.045, 0.05), sol_dir=(-0.35, 0.72, 0.6), sol=(2.3, 2.9, 4.6))
    R.set_hdri(esc.cielo); esc.exposicion = 1.6
    ZW = -2.3                                                        # pared del fondo
    suelo(R, out, "monastery_stone_floor", centro=(0, 0, 0), tam=(ancho * 3, 9), rep=1.6, tinte=(0.62, 0.64, 0.7), n=8)
    piedra = mat(R, "castle_wall_slates", 1.4, (0.62, 0.64, 0.72))
    caja(R, out, (0, 3.5, ZW - 0.2), (ancho * 3, 7.0, 0.4), piedra)
    zoc = mat(R, "castle_wall_varriation", 1.2, (0.5, 0.52, 0.6))
    caja(R, out, (0, 0.25, ZW + 0.05), (ancho * 3, 0.5, 0.2), zoc)                  # zócalo
    # columnas con basa y capitel
    col = mat(R, "white_sandstone_bricks", 1.3, (0.5, 0.53, 0.62), spec=0.1)
    for x in (-2.05, 2.05):
        caja(R, out, (x, 0.18, ZW + 0.45), (0.95, 0.36, 0.95), col)
        cilindro(R, out, (x, 0.36, ZW + 0.45), 0.33, 5.6, col)
        caja(R, out, (x, 6.05, ZW + 0.45), (0.95, 0.3, 0.95), col)
    # ventana alta con luna: marco de madera oscura, cristales azules que brillan
    madera = mat(R, "dark_wood", 0.6, (0.42, 0.32, 0.25))
    wx, wy, ww, wh = 0.6, 4.3, 1.3, 1.8
    caja(R, out, (wx, wy, ZW + 0.01), (ww, wh, 0.05), ({"emis": 0.7, "edge": 0}, (0.16, 0.24, 0.48)))
    for dx in (-ww / 2, 0, ww / 2): caja(R, out, (wx + dx, wy, ZW + 0.06), (0.08, wh + 0.1, 0.1), madera)
    for dy in (-wh / 2, 0, wh / 2): caja(R, out, (wx, wy + dy, ZW + 0.06), (ww + 0.1, 0.08, 0.1), madera)
    key = R.mesh(("disco",), lambda: mesh_cyl(0.17, 0.17, 0.01, 32))
    out[key].append(inst(T(wx + 0.33, wy + 0.42, ZW + 0.035) @ Rx(math.pi / 2), (1.0, 1.0, 0.94), emis=1.0,
                         half=np.array([0.17, 0.005, 0.17])))
    esc.haces.append(((wx, wy, ZW + 0.1), (wx - 1.1, 0.0, 0.5), 0.55, 0.95, (160, 185, 255), 22))
    # estanterías a la izquierda con jarrones y libros
    for y in (2.5, 3.35):
        caja(R, out, (-1.0, y, ZW + 0.18), (1.4, 0.06, 0.36), madera)
    for x in (-1.65, -0.35):
        caja(R, out, (x, 2.95, ZW + 0.03), (0.05, 1.1, 0.05), madera)
    obj = [("ceramic_vase_01", 0.8), ("brass_vase_01", 0.55), ("antique_ceramic_vase_01", 0.75), ("ceramic_vase_03", 0.9),
           ("brass_vase_02", 0.6), ("ceramic_vase_04", 0.8), ("brass_pot_01", 0.9), ("book_encyclopedia_set_01", 0.9)]
    xs = [-1.5, -1.18, -0.85, -0.55]
    for i, (aid, s_) in enumerate(obj):
        y = 2.53 if i < 4 else 3.38
        try: ph(R, out, aid, xs[i % 4] + rng.uniform(-0.05, 0.05), y, ZW + 0.2, rng.uniform(0, 6.28), s_)
        except Exception as e: print("atrezo", aid, e)
    # estante alto a la derecha con herramientas y un busto
    caja(R, out, (1.55, 3.0, ZW + 0.18), (1.0, 0.06, 0.36), madera)
    for aid, x, s_ in (("horse_head", 1.25, 0.9), ("brass_pot_02", 1.8, 0.8)):
        try: ph(R, out, aid, x, 3.03, ZW + 0.2, -0.4, s_)
        except Exception as e: print("atrezo", aid, e)
    # antorchas de pared a los lados de la ventana
    antorcha_pared(R, esc, -0.35, 2.9, ZW + 0.02)
    antorcha_pared(R, esc, 1.75, 2.3, ZW + 0.02)
    # suelo: barriles, cajas, escalera apoyada, candelabro
    for aid, x, z, yaw, s_ in (("Barrel_01", -2.75, -1.2, 0.3, 1.0), ("Barrel_02", 2.85, -1.0, 1.0, 0.95),
                               ("wooden_crate_01", 2.15, -1.55, 0.2, 1.1), ("ladder_sectioned_01", -2.95, -1.9, 0.0, 1.35)):
        try: ph(R, out, aid, x, 0, z, yaw, s_)
        except Exception as e: print("atrezo", aid, e)
    try:
        ph(R, out, "wooden_candlestick", 2.15, 0.74, -1.55, 0, 1.4)
        esc.llamas.append((np.array([2.15, 1.12, -1.55]), (1.0, 0.62, 0.25), 0.6, 3.5))
    except Exception as e: print("atrezo vela", e)
    # viga del techo con farol colgante (luz cálida central)
    caja(R, out, (0, 6.35, -1.2), (ancho * 3, 0.4, 0.45), madera)
    for x in (-2.9, 2.9): caja(R, out, (x, 3.2, -1.2), (0.3, 6.3, 0.3), madera)
    try:
        ph(R, out, "lantern_chandelier_01", -0.25, 4.85, -1.2, 0.3, 1.0)
        caja(R, out, (-0.25, 5.95, -1.2), (0.02, 0.75, 0.02), ({"edge": 0, "spec": 0.4}, (0.08, 0.08, 0.08)))
        esc.llamas.append((np.array([-0.25, 5.15, -1.2]), (1.0, 0.66, 0.32), 3.4, 8.0))
    except Exception as e: print("atrezo farol", e)
    # tablero de herramientas a la derecha
    caja(R, out, (1.3, 1.55, ZW + 0.04), (0.9, 0.7, 0.04), madera)
    for i, (aid, s_, rz) in enumerate((("cross_pein_hammer", 1.7, 0.0), ("hatchet", 1.7, 0.1), ("crowbar_01", 1.1, -0.05),
                                       ("cross_pein_hammer", 1.4, 0.15))):
        try:
            v = np.concatenate([p[0][:, :3] for p in X.modelo(aid)]); lo, hi = v.min(0), v.max(0); c = (lo + hi) / 2
            X.poner(R, out, aid, T(1.0 + i * 0.2, 1.9, ZW + 0.09) @ Rz(rz) @ Ry(math.pi / 2 if aid == "hatchet" else 0)
                    @ S(s_, s_, s_) @ T(-c[0], -hi[1], -c[2]))
        except Exception as e: print("atrezo", aid, e)
    # cajas apiladas y cascotes junto a la pared
    try: ph(R, out, "wooden_crate_01", 2.2, 0.0, -1.0, -0.3, 1.25); ph(R, out, "wooden_crate_01", 2.25, 0.62, -1.05, 0.2, 1.05)
    except Exception as e: print("atrezo cajas", e)
    for k in range(26):
        x = rng.choice([-1, 1]) * rng.uniform(1.4, 3.0); z = rng.uniform(-2.0, -0.6)
        try: ph(R, out, ("rock_07", "stone_01")[k % 2], x, 0, z, rng.uniform(0, 6.28), rng.uniform(1.2, 2.6), tinte=None)
        except Exception as e: print("atrezo piedra", e); break
    esc.polvo = (-1.6, 1.0, 0.3, 4.8, -0.2)
    return esc


# ======================================================================= forja nocturna (dos zonas)
XA, XB = -3.2, 3.2                     # centro de la zona del que espera (A) y del que empieza (B)
YUNQUE = (3.36, -0.2)                  # centro del yunque (x, z); el herrero golpea desde x = 2.1
REPISA = (2.0, 3.45)                   # espadas colgadas: x inicial, altura de la repisa

def forja_noche(R, seed=5):
    """Herrería de noche, vista lateral, con dos zonas: A (x≈-3,2) ventana, mesa con plano y vela;
    B (x≈3,2) hogar con fuego, yunque, cubo y repisa de espadas. Columnas en x = ±1,1 y ±5,3 enmarcan cada zona."""
    esc = Escenario(); out = esc.fijo; rng = random.Random(seed)
    esc.cielo = cielo_sintetico("noche_forja", arriba=(0.09, 0.12, 0.24), horizonte=(0.08, 0.1, 0.17),
                                abajo=(0.05, 0.045, 0.05), sol_dir=(-0.3, 0.72, 0.62), sol=(2.0, 2.6, 4.2))
    R.set_hdri(esc.cielo); esc.exposicion = 1.6
    ZW = -2.3
    suelo(R, out, "monastery_stone_floor", centro=(0, 0, 0), tam=(30, 9), rep=1.6, tinte=(0.62, 0.64, 0.7), n=8)
    piedra = mat(R, "castle_wall_slates", 1.4, (0.62, 0.64, 0.72))
    caja(R, out, (0, 3.5, ZW - 0.2), (30, 7.0, 0.4), piedra)
    caja(R, out, (0, 0.25, ZW + 0.05), (30, 0.5, 0.2), mat(R, "castle_wall_varriation", 1.2, (0.5, 0.52, 0.6)))
    col = mat(R, "white_sandstone_bricks", 1.3, (0.5, 0.53, 0.62), spec=0.1)
    for x in (-5.3, -1.1, 1.1, 5.3):
        caja(R, out, (x, 0.18, ZW + 0.45), (0.95, 0.36, 0.95), col)
        cilindro(R, out, (x, 0.36, ZW + 0.45), 0.33, 5.6, col)
        caja(R, out, (x, 6.05, ZW + 0.45), (0.95, 0.3, 0.95), col)
    madera = mat(R, "dark_wood", 0.6, (0.42, 0.32, 0.25))
    caja(R, out, (0, 6.35, -1.2), (30, 0.4, 0.45), madera)
    # ---- zona A: ventana con luna (la luna es dinámica), mesa, plano, vela, estanterías
    wx, wy, ww, wh = XA + 0.25, 3.6, 1.4, 1.8
    esc.ventana = (wx, wy, ww, wh, ZW)
    caja(R, out, (wx, wy, ZW + 0.01), (ww, wh, 0.05), ({"emis": 0.7, "edge": 0}, (0.16, 0.24, 0.48)))
    for dx in (-ww / 2, 0, ww / 2): caja(R, out, (wx + dx, wy, ZW + 0.07), (0.08, wh + 0.1, 0.1), madera)
    for dy in (-wh / 2, 0, wh / 2): caja(R, out, (wx, wy + dy, ZW + 0.07), (ww + 0.1, 0.08, 0.1), madera)
    esc.haces.append(((wx, wy, ZW + 0.1), (wx - 0.9, 0.0, 0.6), 0.6, 1.0, (160, 185, 255), 20))
    try:
        ph(R, out, "wooden_table_02", XA + 0.85, 0, -0.45, 0.0, 1.0)
        ph(R, out, "folding_wooden_stool", XA + 0.3, 0, -0.25, 0.3, 0.95)
        ph(R, out, "wooden_candlestick", XA + 1.2, 0.8, -0.65, 0, 1.3)
        esc.llamas.append((np.array([XA + 1.2, 1.14, -0.65]), (1.0, 0.62, 0.25), 1.0, 4.0))
        esc.fuegos.append((np.array([XA + 1.2, 1.11, -0.65]), 0.1))
    except Exception as e: print("atrezo A", e)
    for y in (2.6, 3.4): caja(R, out, (XA - 1.35, y, ZW + 0.18), (1.05, 0.06, 0.36), madera)
    for i, (aid, s_) in enumerate((("ceramic_vase_01", 0.8), ("book_encyclopedia_set_01", 0.8), ("brass_vase_01", 0.55),
                                   ("antique_ceramic_vase_01", 0.7))):
        try: ph(R, out, aid, XA - 1.6 + (i % 2) * 0.5, 2.63 if i < 2 else 3.43, ZW + 0.2, rng.uniform(0, 6), s_)
        except Exception as e: print("atrezo", aid, e)
    antorcha_pared(R, esc, XA + 1.55, 2.9, ZW + 0.02)
    # ---- zona B: hogar con fuego, yunque, cubo, repisa de espadas, escudo
    try:
        ph(R, out, "stone_fire_pit", XB + 1.35, 0, -1.25, 0.4, 1.0)
        for k, (dx, dz, h) in enumerate(((0, 0, 0.75), (-0.25, 0.1, 0.5), (0.25, -0.05, 0.55), (0.05, 0.2, 0.45))):
            esc.fuegos.append((np.array([XB + 1.35 + dx, 0.28, -1.25 + dz]), h))
        esc.llamas.append((np.array([XB + 1.35, 0.8, -1.1]), (1.0, 0.48, 0.15), 6.0, 9.0))
    except Exception as e: print("atrezo hogar", e)
    from props import poner_obj
    hierro = {"hierro": ("rusty_metal_02", 0.6, (0.38, 0.36, 0.36))}
    from engine import S as _S
    poner_obj(R, out, "yunque_toon", T(YUNQUE[0], 0, YUNQUE[1]) @ _S(1.4, 1.75, 1.6), foto=hierro, spec=0.35, shin=30.0)
    caja(R, out, (YUNQUE[0], 0.12, YUNQUE[1]), (0.55, 0.24, 0.5), madera)            # tocón bajo el yunque
    try:
        ph(R, out, "wooden_bucket_02", XB - 1.3, 0, -0.9, 0.2, 0.85)
        ph(R, out, "kite_shield", XB + 1.75, 2.6, ZW + 0.12, 0, 0.75)
        ph(R, out, "sledgehammer_01", XB - 1.6, 0, ZW + 0.35, 0, 1.0)
    except Exception as e: print("atrezo B", e)
    caja(R, out, (REPISA[0] + 1.25, REPISA[1], ZW + 0.12), (2.9, 0.08, 0.22), madera)
    antorcha_pared(R, esc, XB - 1.6, 3.4, ZW + 0.02)
    for k in range(30):
        x = rng.choice([XA, XB]) + rng.uniform(-2.0, 2.0); z = rng.uniform(-2.0, -1.0)
        if abs(x - (XB + 1.35)) < 0.9: continue
        try: ph(R, out, ("rock_07", "stone_01")[k % 2], x, 0, z, rng.uniform(0, 6.28), rng.uniform(1.0, 2.2))
        except Exception as e: print("atrezo piedra", e); break
    esc.polvo = (XA - 1.2, XA + 0.8, 0.3, 4.5, -0.2)
    return esc

def luna(R, out, esc, u):
    """Disco de la luna en la ventana; u ∈ [0, 1] la mueve de abajo-izquierda a arriba-derecha (pasa la noche)."""
    wx, wy, ww, wh, ZW = esc.ventana
    x = wx - ww * 0.32 + ww * 0.64 * u; y = wy - wh * 0.25 + wh * 0.5 * math.sin(u * math.pi * 0.5 + 0.3)
    key = R.mesh(("disco",), lambda: mesh_cyl(0.17, 0.17, 0.01, 32))
    out[key].append(inst(T(x, y, ZW + 0.035) @ Rx(math.pi / 2), (1.0, 1.0, 0.94), emis=1.0, half=np.array([0.17, 0.005, 0.17])))

def espada_colgada(R, out, k):
    """La espada número k en la repisa de la zona B."""
    x = REPISA[0] + 0.34 * k
    v = np.concatenate([p[0][:, :3] for p in X.modelo("antique_estoc")]); lo, hi = v.min(0), v.max(0); c = (lo + hi) / 2
    s_ = 1.15                                     # colgada por la guarda, empuñadura arriba
    X.poner(R, out, "antique_estoc", T(x, REPISA[1] - 0.05, -2.3 + 0.2) @ Rz(math.pi) @ Ry(math.pi / 2 + 0.25) @ S(s_, s_, s_)
            @ T(-c[0], -lo[1] - 0.25 * (hi[1] - lo[1]), -c[2]))


# ======================================================================= nave industrial nocturna
def lampara_colgante(R, esc, x, z, y_techo=6.4, y_lamp=4.2, col=(1.0, 0.78, 0.48), k=3.2):
    """Lámpara industrial colgando del techo: cono de luz cálida hasta el suelo (haz) y luz puntual."""
    out = esc.fijo
    try:
        d = ph(R, out, "hanging_industrial_lamp", x, y_lamp, z, 0, 1.0)
        top = y_lamp + d[1]
    except Exception as e:
        print("atrezo lámpara", e); top = y_lamp
    caja(R, out, (x, (top + y_techo) / 2, z), (0.02, max(0.01, y_techo - top), 0.02), ({"edge": 0, "spec": 0.3}, (0.05, 0.05, 0.05)))
    key = R.mesh(("disco",), lambda: mesh_cyl(0.17, 0.17, 0.01, 32))
    out[key].append(inst(T(x, y_lamp + 0.02, z), (1.0, 0.92, 0.75), emis=1.0, half=np.array([0.17, 0.005, 0.17])))
    esc.llamas.append((np.array([x, y_lamp - 0.15, z]), col, k, 9.0))
    esc.haces.append(((x, y_lamp, z), (x, 0.0, z), 0.18, 1.5, tuple(int(c * 255) for c in col), 26))

def nave_noche(R, seed=9, ancho=16.0, lamparas=(-4.0, 0.0, 4.0)):
    """Nave industrial de noche vista de lado: hormigón, ladrillo, ventanales con luz de luna azul, lámparas colgantes
    que dibujan conos de luz, tuberías, estanterías metálicas, neumáticos, bidones y cajas. Zonas de luz en x = -4, 0, 4."""
    esc = Escenario(); out = esc.fijo; rng = random.Random(seed)
    esc.cielo = cielo_sintetico("noche_nave", arriba=(0.08, 0.11, 0.2), horizonte=(0.07, 0.09, 0.15),
                                abajo=(0.05, 0.05, 0.055), sol_dir=(0.35, 0.6, 0.72), sol=(1.6, 2.1, 3.4))
    R.set_hdri(esc.cielo); esc.exposicion = 1.5
    ZW = -2.6
    suelo(R, out, "hangar_concrete_floor", centro=(0, 0, 0), tam=(ancho * 2, 10), rep=3.0, tinte=(0.78, 0.77, 0.78), n=8)
    ladrillo = mat(R, "factory_brick", 1.6, (0.55, 0.5, 0.48))
    hormigon = mat(R, "concrete_wall_008", 2.5, (0.5, 0.52, 0.55))
    caja(R, out, (0, 4.0, ZW - 0.2), (ancho * 2, 8.0, 0.4), ladrillo)
    caja(R, out, (0, 0.6, ZW + 0.03), (ancho * 2, 1.2, 0.12), hormigon)              # zócalo de hormigón
    acero = ({"spec": 0.5, "shin": 50.0, "edge": 0}, (0.13, 0.14, 0.16))
    # ventanales altos con montantes de acero y luz de luna
    for wx in np.arange(-ancho + 4, ancho - 3.9, 4.0):
        ww, wh, wy = 2.4, 2.3, 4.95
        caja(R, out, (wx, wy, ZW + 0.01), (ww, wh, 0.05), ({"emis": 0.6, "edge": 0}, (0.12, 0.19, 0.38)))
        for dx in np.linspace(-ww / 2, ww / 2, 5): caja(R, out, (wx + dx, wy, ZW + 0.06), (0.06, wh + 0.06, 0.08), acero)
        for dy in np.linspace(-wh / 2, wh / 2, 5): caja(R, out, (wx, wy + dy, ZW + 0.06), (ww + 0.06, 0.06, 0.08), acero)
        esc.haces.append(((wx, wy, ZW + 0.1), (wx + 1.3, 0.0, 0.8), 0.9, 1.4, (140, 170, 255), 16))
    # pilares y vigas de acero
    for x in np.arange(-ancho + 2, ancho - 1.9, 4.0):
        caja(R, out, (x, 3.5, ZW + 0.3), (0.32, 7.0, 0.32), acero)
    caja(R, out, (0, 6.5, -1.2), (ancho * 2, 0.35, 0.25), acero)
    caja(R, out, (0, 6.9, -1.2), (ancho * 2, 0.08, 2.8), acero)
    # tuberías a lo largo de la pared
    for y, r, c in ((3.1, 0.09, (0.25, 0.27, 0.3)), (3.35, 0.06, (0.45, 0.18, 0.12))):
        key = R.mesh(("tubo", r), lambda r=r: mesh_cyl(r, r, 1.0, 16))
        out[key].append(inst(T(0, y, ZW + 0.25) @ Rz(math.pi / 2) @ S(1, ancho * 2, 1), c, spec=0.5, shin=40.0,
                             half=np.array([r, ancho, r])))
    # lámparas colgantes (zonas de luz)
    for x in lamparas:
        lampara_colgante(R, esc, x + 0.0, 0.2, y_lamp=3.75, k=15.0)
    # atrezo apoyado contra la pared
    def P_(aid, x, z, yaw=0.0, s=1.0, y=0.0):
        try: ph(R, out, aid, x, y, z, yaw, s)
        except Exception as e: print("atrezo", aid, e)
    P_("worn_metal_rack", -6.6, ZW + 0.45, 0, 1.1); P_("worn_metal_rack", -5.6, ZW + 0.45, 0, 1.1)
    P_("plastic_crate_01", -6.6, ZW + 0.45, 0.1, 1.0, y=1.07); P_("metal_jerrycan", -5.5, ZW + 0.45, 0.2, 1.0, y=0.02)
    P_("metal_tool_chest", -2.3, ZW + 0.4, 0, 1.0); P_("propane_tank", -1.6, ZW + 0.35, 0, 1.0)
    for i in range(4): P_("old_tyre", 1.7 + (i % 2) * 0.05, -1.9, math.pi / 2, 1.1, y=i * 0.17)
    P_("old_tyre", 2.5, -1.7, 0.3, 1.1)
    P_("old_military_crate", 5.8, -1.7, 0.1, 0.9); P_("old_military_crate", 5.8, -1.75, -0.05, 0.85, y=0.27)
    P_("power_box_01", 2.6, ZW + 0.25, 0, 1.0, y=1.4)
    P_("industrial_storage_cart", 6.9, -1.4, -0.4, 0.9)
    P_("wooden_crate_02", -3.0, -1.9, math.pi / 2 + 0.1, 1.0); P_("cardboard_box_01", -3.1, -1.95, 0.2, 1.0, y=0.53)
    P_("cardboard_box_01", -2.55, -1.6, -0.4, 0.9); P_("metal_trash_can", 0.9, ZW + 0.4, 0, 0.8)
    P_("wooden_crate_01", 4.9, -1.9, 0.3, 1.1)
    for k in range(18):                                                  # cascotes y basura por el suelo
        x = rng.uniform(-7.5, 7.5); z = rng.uniform(-2.2, -0.9)
        P_(("rock_07", "stone_01")[k % 2], x, z, rng.uniform(0, 6.28), rng.uniform(0.8, 1.6))
    esc.polvo = (-7.0, 7.0, 0.3, 5.5, -0.5)
    return esc


# ======================================================================= habitación de estudio nocturna
def _ciudad_img(seed=4, n=512):
    """Vista nocturna de ciudad para el cristal de una ventana: cielo degradado, edificios y ventanas encendidas."""
    rng = random.Random(seed)
    img = Image.new("RGB", (n, n)); d = ImageDraw.Draw(img)
    for y in range(n):
        k = y / n
        d.line([(0, y), (n, y)], fill=(int(18 + 30 * k), int(24 + 34 * k), int(60 + 40 * k)))
    for i in range(60):
        x, y = rng.uniform(0, n), rng.uniform(0, n * 0.4); d.point((x, y), fill=(220, 225, 255))
    d.ellipse([n * 0.68, n * 0.1, n * 0.8, n * 0.22], fill=(235, 235, 220))
    for capa, (h0, h1, osc) in enumerate(((0.35, 0.6, 26), (0.5, 0.8, 14))):
        x = -10
        while x < n:
            w = rng.uniform(40, 95); top = n * (1 - rng.uniform(h0, h1)) * (1 if capa else 0.85)
            col = (osc, osc + 2, osc + 10)
            d.rectangle([x, top, x + w, n], fill=col)
            for wy in np.arange(top + 8, n, 14):
                for wx in np.arange(x + 6, x + w - 6, 11):
                    if rng.random() < (0.28 if capa else 0.18):
                        c = rng.choice([(255, 214, 140), (255, 236, 190), (180, 210, 255)])
                        d.rectangle([wx, wy, wx + 5, wy + 7], fill=c if capa else tuple(v // 2 for v in c))
            x += w + rng.uniform(-6, 4)
    return img

def estudio_noche(R, seed=12):
    """Habitación de estudio de noche, vista lateral. Zona A (x≈-2,3): escritorio con flexo, libros, silla.
    Zona B (x≈2,4): sillón, planta, estantería (para el que se distrae con el móvil). Ventana con ciudad en el centro."""
    esc = Escenario(); out = esc.fijo; rng = random.Random(seed)
    esc.cielo = cielo_sintetico("noche_estudio", arriba=(0.07, 0.09, 0.17), horizonte=(0.06, 0.08, 0.13),
                                abajo=(0.05, 0.045, 0.045), sol_dir=(-0.2, 0.55, 0.8), sol=(0.9, 1.15, 1.9))
    R.set_hdri(esc.cielo); esc.exposicion = 1.55
    ZW = -2.2
    suelo(R, out, "old_wood_floor", centro=(0, 0, 0), tam=(24, 8), rep=2.2, tinte=(0.7, 0.6, 0.52), n=8)
    pared = mat(R, "painted_plaster_wall", 2.5, (0.5, 0.56, 0.68))
    caja(R, out, (0, 3.2, ZW - 0.2), (24, 6.4, 0.4), pared)
    madera = mat(R, "dark_wood", 0.6, (0.5, 0.36, 0.26))
    caja(R, out, (0, 0.07, ZW + 0.02), (24, 0.14, 0.05), madera)                      # rodapié
    # ventana con ciudad
    wx, wy, ww, wh = 0.0, 2.6, 1.8, 1.9
    ciu = R.layer(("ciudad", seed), lambda: _ciudad_img(seed))
    caja(R, out, (wx, wy, ZW + 0.005), (ww, wh, 0.02), (dict(tex=ciu, texemis=-1.0, emis=0.95, edge=0), (1.0, 1.0, 1.0)))
    blanco = ({"edge": 0, "spec": 0.2}, (0.75, 0.74, 0.72))
    for dx in (-ww / 2, 0, ww / 2): caja(R, out, (wx + dx, wy, ZW + 0.06), (0.07, wh + 0.07, 0.09), blanco)
    for dy in (-wh / 2, wh / 2): caja(R, out, (wx, wy + dy, ZW + 0.06), (ww + 0.07, 0.07, 0.09), blanco)
    caja(R, out, (wx, wy - wh / 2 - 0.05, ZW + 0.15), (ww + 0.3, 0.05, 0.28), blanco)    # alféizar
    esc.haces.append(((wx, wy, ZW + 0.1), (wx + 0.8, 0.0, 0.9), 0.75, 1.1, (150, 175, 255), 14))
    def P_(aid, x, z, yaw=0.0, s=1.0, y=0.0):
        try: return ph(R, out, aid, x, y, z, yaw, s)
        except Exception as e: print("atrezo", aid, e)
    # zona A: escritorio
    P_("SchoolDesk_01", -2.1, -1.55, 0, 1.25)
    P_("painted_wooden_chair_01", -2.85, -1.2, math.pi / 2, 1.0)
    P_("desk_lamp_arm_01", -1.75, -1.75, -0.6, 1.0, y=1.1 * 0.0 + 0.78 * 1.25 * 0.0 + 1.1)
    esc.llamas.append((np.array([-1.85, 1.72, -1.45]), (1.0, 0.8, 0.55), 5.0, 5.5))
    P_("book_encyclopedia_set_01", -2.4, -1.85, 0, 0.9, y=1.1)
    P_("alarm_clock_01", -1.65, -1.45, -0.3, 1.0, y=1.1)
    for k in range(3): caja(R, out, (-2.2 + k * 0.12, 1.105 + k * 0.03, -1.4), (0.3, 0.025, 0.22),
                            ({"edge": 0}, ((0.85, 0.82, 0.74), (0.6, 0.2, 0.15), (0.2, 0.3, 0.55))[k]))
    P_("wooden_bookshelf_worn", -4.3, ZW + 0.35, 0, 1.0)
    cols = [(0.55, 0.15, 0.12), (0.15, 0.25, 0.45), (0.2, 0.38, 0.25), (0.7, 0.6, 0.4), (0.35, 0.2, 0.35), (0.8, 0.78, 0.7)]
    for yb in (0.42, 0.82, 1.22, 1.62):                                 # libros en las baldas
        x = -4.9
        while x < -3.75:
            w = rng.uniform(0.03, 0.06); h = rng.uniform(0.22, 0.31)
            if rng.random() < 0.12: x += 0.08; continue
            caja(R, out, (x + w / 2, yb + h / 2, ZW + 0.37), (w, h, rng.uniform(0.18, 0.24)), ({"edge": 0, "spec": 0.15}, rng.choice(cols)))
            x += w + 0.004
    # zona B: sillón, planta, armario
    P_("modern_arm_chair_01", 2.4, -1.0, -math.pi / 2 + 0.25, 1.0)
    P_("potted_plant_01", 3.6, ZW + 0.5, 0, 1.0)
    P_("painted_wooden_cabinet", 1.2, ZW + 0.35, 0, 0.9)
    P_("vintage_oil_lamp", 1.0, ZW + 0.35, 0, 0.6, y=1.06)
    esc.llamas.append((np.array([1.0, 1.4, ZW + 0.45]), (1.0, 0.6, 0.3), 1.6, 4.0))
    # cuadros en la pared y lámpara de techo apagada
    marco = ({"edge": 0, "spec": 0.5, "shin": 40.0}, (0.55, 0.4, 0.18))
    for (x, y, w, h, sd) in ((-3.3, 3.0, 0.75, 0.95, 1), (2.6, 2.9, 1.1, 0.75, 2)):
        lam = R.layer(("cuadro", sd), lambda sd=sd: _cuadro_img(sd))
        caja(R, out, (x, y, ZW + 0.03), (w, h, 0.05), marco)
        caja(R, out, (x, y, ZW + 0.058), (w - 0.12, h - 0.12, 0.01), (dict(tex=lam, texemis=-1.0, edge=0, spec=0.1), (1.0, 1.0, 1.0)))
    esc.polvo = (-3.0, 3.0, 0.4, 3.8, -0.5)
    return esc


# ======================================================================= azotea nocturna sobre la ciudad
def _skyline_img(seed=8, w=1024, h=512):
    """Fondo de ciudad de noche (cielo, estrellas, luna, dos capas de edificios con ventanas y balizas rojas)."""
    rng = random.Random(seed)
    img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(12 + 110 * k ** 2.2), int(16 + 62 * k ** 2.2), int(40 + 70 * k ** 1.6)))
    for i in range(160):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.3); b = rng.randint(120, 255); d.point((x, y), fill=(b, b, min(255, b + 20)))
    d.ellipse([w * 0.62, h * 0.07, w * 0.65, h * 0.13], fill=(240, 238, 225))
    for capa, (h0, h1, osc, p) in enumerate(((0.55, 0.78, 14, 0.1), (0.42, 0.64, 5, 0.22))):
        x = -5
        while x < w:
            bw = rng.uniform(18, 60) if capa == 0 else rng.uniform(30, 80); top = h * (1 - rng.uniform(h0, h1))
            d.rectangle([x, top, x + bw, h], fill=(osc, osc + 3, osc + 12))
            if rng.random() < 0.25: d.rectangle([x + bw / 2 - 1, top - 18, x + bw / 2 + 1, top], fill=(osc, osc, osc + 8)); \
                d.ellipse([x + bw / 2 - 2, top - 21, x + bw / 2 + 2, top - 17], fill=(255, 60, 50))
            for wy in np.arange(top + 4, h, 3 if capa == 0 else 4):
                for wx in np.arange(x + 2, x + bw - 2, 3 if capa == 0 else 4):
                    if rng.random() < p:
                        c = rng.choice([(255, 210, 130), (255, 235, 190), (170, 200, 255)])
                        d.rectangle([wx, wy, wx + (0 if capa == 0 else 1), wy + 1],
                                    fill=tuple(int(v * (0.55 if capa == 0 else 1.0)) for v in c))
            x += bw + rng.uniform(0, 6)
    return img.filter(ImageFilter.GaussianBlur(0.35))

def azotea_noche(R, seed=21):
    """Azotea de noche con la ciudad detrás, vista lateral: suelo de hormigón, murete, barandilla, depósito de agua,
    aparatos de aire acondicionado, guirnalda de bombillas y un foco. Zonas de luz en x = -3 y x = 3."""
    esc = Escenario(); out = esc.fijo; rng = random.Random(seed)
    esc.cielo = cielo_sintetico("noche_azotea", arriba=(0.08, 0.1, 0.2), horizonte=(0.12, 0.12, 0.2),
                                abajo=(0.05, 0.05, 0.06), sol_dir=(0.3, 0.6, 0.74), sol=(1.5, 1.9, 3.1))
    R.set_hdri(esc.cielo); esc.exposicion = 1.5
    sky = R.layer(("skyline", seed), lambda: _skyline_img(seed))
    caja(R, out, (0, 3.5, -45), (90, 45, 0.1), (dict(tex=sky, texemis=-1.0, emis=1.0, edge=0), (1.0, 1.0, 1.0)))
    suelo(R, out, "rough_concrete", centro=(0, 0, 0), tam=(30, 10), rep=2.5, tinte=(0.62, 0.62, 0.65), n=8)
    horm = mat(R, "concrete_wall_008", 2.0, (0.5, 0.5, 0.53))
    ZP = -2.6
    caja(R, out, (0, 0.5, ZP), (30, 1.0, 0.3), horm)                                   # murete
    caja(R, out, (0, 1.02, ZP), (30, 0.06, 0.38), horm)
    acero = ({"spec": 0.5, "shin": 50.0, "edge": 0}, (0.2, 0.21, 0.23))
    for x in np.arange(-14, 14.1, 1.2): caja(R, out, (x, 1.45, ZP), (0.04, 0.8, 0.04), acero)
    caja(R, out, (0, 1.85, ZP), (30, 0.05, 0.05), acero)
    # depósito de agua sobre patas (izquierda)
    tanque = mat(R, "rusty_metal_02", 1.2, (0.42, 0.4, 0.38), spec=0.25, shin=30)
    for dx in (-0.6, 0.6):
        for dz in (-0.5, 0.5): caja(R, out, (-6.2 + dx, 1.0, -4.3 + dz), (0.1, 2.0, 0.1), acero)
    cilindro(R, out, (-6.2, 2.0, -4.3), 1.0, 2.0, tanque)
    key = R.mesh(("cono_tanque",), lambda: mesh_cyl(1.05, 0.05, 0.6, 28))
    kw, tin = tanque
    out[key].append(inst(T(-6.2, 4.3, -4.3), tin, half=np.array([1.05, 0.3, 1.05]), **kw))
    # aparatos de aire acondicionado
    blanco = mat(R, "metal_plate", 0.8, (0.62, 0.63, 0.62), spec=0.3, shin=35)
    for (x, z) in ((5.2, -1.9), (6.4, -1.9)):
        caja(R, out, (x, 0.45, z), (0.95, 0.9, 0.7), blanco)
        key = R.mesh(("disco",), lambda: mesh_cyl(0.17, 0.17, 0.01, 32))
        out[key].append(inst(T(x, 0.47, z + 0.36) @ Rx(math.pi / 2) @ S(2.0, 1, 2.0), (0.08, 0.08, 0.09),
                             half=np.array([0.34, 0.005, 0.34])))
    # antena y chimenea de ventilación
    caja(R, out, (-1.4, 0.5, -3.6), (0.5, 1.0, 0.5), horm)
    caja(R, out, (8.0, 2.5, -3.4), (0.06, 5.0, 0.06), acero)
    for y in (3.6, 4.2, 4.7): caja(R, out, (8.0, y, -3.4), (0.9 - (y - 3.6) * 0.4, 0.04, 0.04), acero)
    esc.llamas.append((np.array([8.0, 5.05, -3.4]), (1.0, 0.15, 0.1), 0.6, 2.0))
    # guirnalda de bombillas entre dos postes
    for x in (-4.5, 4.0): caja(R, out, (x, 1.5, -2.2), (0.08, 3.0, 0.08), ({"edge": 0}, (0.25, 0.2, 0.16)))
    key = R.mesh(("bombilla",), lambda: mesh_rbox(1, 1, 1, 0.5, k=3))
    nb = 14
    for i in range(nb + 1):
        u = i / nb; x = lerp_(-4.5, 4.0, u); y = 2.95 - 0.55 * math.sin(u * math.pi)
        if 0 < i < nb:
            out[key].append(inst(T(x, y - 0.08, -2.2) @ S(0.075, 0.1, 0.075), (1.0, 0.85, 0.55), emis=1.0, half=np.array([0.04, 0.05, 0.04])))
            if i % 3 == 1: esc.llamas.append((np.array([x, y - 0.1, -2.1]), (1.0, 0.78, 0.45), 1.3, 4.0))
        if i < nb:
            u2 = (i + 1) / nb; x2 = lerp_(-4.5, 4.0, u2); y2 = 2.95 - 0.55 * math.sin(u2 * math.pi)
            L = math.hypot(x2 - x, y2 - y); ang = math.atan2(y2 - y, x2 - x)
            caja(R, out, ((x + x2) / 2, (y + y2) / 2, -2.2), (L, 0.012, 0.012), ({"edge": 0}, (0.05, 0.05, 0.05)))
    # foco de obra a la derecha
    try:
        ph(R, out, "portable_searchlight", 3.3, 0.0, -1.5, -0.6, 2.0)
        esc.llamas.append((np.array([3.15, 0.35, -1.15]), (0.9, 0.95, 1.0), 4.0, 6.0))
    except Exception as e: print("atrezo foco", e)
    for k in range(10):
        x = rng.uniform(-8, 8); z = rng.uniform(-2.3, -1.0)
        try: ph(R, out, ("rock_07", "stone_01")[k % 2], x, 0, z, rng.uniform(0, 6.28), rng.uniform(0.6, 1.2))
        except Exception: break
    esc.polvo = (-6.0, 6.0, 0.3, 4.0, -0.5)
    return esc

def lerp_(a, b, k): return a + (b - a) * k


def _cuadro_img(seed=1, n=256):
    """Cuadro al óleo sencillo: atardecer con montañas y un lago (para colgar en paredes)."""
    rng = random.Random(seed)
    img = Image.new("RGB", (n, n)); d = ImageDraw.Draw(img)
    c0, c1 = [((255, 170, 90), (90, 60, 120)), ((120, 170, 220), (240, 200, 150))][seed % 2]
    for y in range(n):
        k = y / (n * 0.6); k = min(1, k)
        d.line([(0, y), (n, y)], fill=tuple(int(c1[i] + (c0[i] - c1[i]) * k) for i in range(3)))
    d.ellipse([n * 0.6, n * 0.35, n * 0.75, n * 0.5], fill=(255, 235, 180))
    for capa, (yb, col) in enumerate(((0.55, (80, 70, 100)), (0.62, (45, 50, 60)))):
        pts = [(0, n)]
        for x in range(0, n + 16, 16): pts.append((x, n * yb - rng.uniform(0, n * 0.18)))
        pts.append((n, n)); d.polygon(pts, fill=col)
    d.rectangle([0, n * 0.72, n, n], fill=(60, 80, 110))
    return img.filter(ImageFilter.GaussianBlur(1.2))
