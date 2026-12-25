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
from engine import T, Ry, Rz, Rx, S, inst, mesh_cyl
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
            fl = 1.0 + 0.12 * math.sin(t * 13 + i * 2.1)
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
    wx, wy, ww, wh = XA + 0.25, 4.2, 1.4, 1.9
    esc.ventana = (wx, wy, ww, wh, ZW)
    caja(R, out, (wx, wy, ZW + 0.01), (ww, wh, 0.05), ({"emis": 0.7, "edge": 0}, (0.16, 0.24, 0.48)))
    for dx in (-ww / 2, 0, ww / 2): caja(R, out, (wx + dx, wy, ZW + 0.07), (0.08, wh + 0.1, 0.1), madera)
    for dy in (-wh / 2, 0, wh / 2): caja(R, out, (wx, wy + dy, ZW + 0.07), (ww + 0.1, 0.08, 0.1), madera)
    esc.haces.append(((wx, wy, ZW + 0.1), (wx - 0.9, 0.0, 0.6), 0.6, 1.0, (160, 185, 255), 20))
    try:
        ph(R, out, "wooden_table_02", XA + 0.85, 0, -0.45, 0.0, 1.0)
        ph(R, out, "folding_wooden_stool", XA - 0.1, 0, -0.3, 0.3, 0.95)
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
