"""Estudio de escultor de noche: modelos procedurales detallados (sin estética de bloques).

Mallas propias: bustos tallados que pasan de bloque a estatua, rocas facetadas, piezas torneadas
(jarrones, columnas estriadas, barriles), cipreses y ciudad tras los ventanales.
Texturas procedurales de piedra en el shader (patrones piedra/losa/sillar).
"""
import math, random
from collections import defaultdict
import numpy as np

from engine import T, Rx, Ry, Rz, S, inst, hexcol
from world import rbox, cube, cyl

PI = math.pi

# ============================================================ mallas
def _tris_to_mesh(V, F, flat=True, uvscale=None):
    """V: (n,3), F: lista de triángulos (i,j,k). Sombreado plano (facetado)."""
    V = np.asarray(V, float)
    mn, mx = V.min(0), V.max(0); ext = np.maximum(mx - mn, 1e-6)
    out = []
    if not flat:
        N = np.zeros_like(V)
        for a, b, c in F:
            n = np.cross(V[b] - V[a], V[c] - V[a]); N[a] += n; N[b] += n; N[c] += n
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    for a, b, c in F:
        n = np.cross(V[b] - V[a], V[c] - V[a]); ln = np.linalg.norm(n)
        if ln < 1e-12: continue
        n = n / ln
        for i in (a, b, c):
            p = V[i]; nn = n if flat else N[i]
            out.append((*p, *nn, (p[0] - mn[0]) / ext[0], (p[1] - mn[1]) / ext[1]))
    return np.array(out, dtype="f4")

def _grid_surface(rings, closed_top=True, flat=True):
    """rings: lista de arrays (m,3) (mismo m), de abajo arriba. Cierra arriba con un abanico."""
    m = len(rings[0]); V = np.concatenate(rings); F = []
    for r in range(len(rings) - 1):
        for i in range(m):
            a = r * m + i; b = r * m + (i + 1) % m; c = (r + 1) * m + (i + 1) % m; d = (r + 1) * m + i
            F += [(a, b, c), (a, c, d)]
    if closed_top:
        top = rings[-1].mean(0); V = np.vstack([V, top]); ti = len(V) - 1; base = (len(rings) - 1) * m
        F += [(base + i, base + (i + 1) % m, ti) for i in range(m)]
    return _tris_to_mesh(V, F, flat)

def mesh_lathe(profile, seg=24, flutes=0, fdepth=0.0, flat=False):
    """Pieza torneada. profile: [(radio, y)] de abajo arriba."""
    rings = []
    for r, y in profile:
        ring = []
        for i in range(seg):
            a = 2 * PI * i / seg
            rr = r * (1 - fdepth * (0.5 + 0.5 * math.cos(a * flutes))) if flutes else r
            ring.append((math.sin(a) * rr, y, math.cos(a) * rr))
        rings.append(np.array(ring))
    return _grid_surface(rings, closed_top=True, flat=flat)

def _ico(sub=1):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7),
         (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(sub):
        cache = {}; NF = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = V[a] + V[b]; V.append(m / np.linalg.norm(m)); cache[k] = len(V) - 1
            return cache[k]
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            NF += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = NF
    return np.array(V), F

def mesh_rock(seed, sub=1, rough=0.32, squash=(1.0, 0.7, 0.9)):
    """Roca/esquirla facetada de radio ~0.5."""
    rng = np.random.default_rng(seed)
    V, F = _ico(sub)
    k = 1 + rng.uniform(-rough, rough, len(V))
    V = V * k[:, None] * np.array(squash) * 0.5
    return _tris_to_mesh(V, F, flat=True)

def _ell(a, b, th):
    return a * b / math.sqrt((b * math.sin(th)) ** 2 + (a * math.cos(th)) ** 2)

def _rect(hw, hd, th):
    s, c = abs(math.sin(th)), abs(math.cos(th))
    return min(hw / max(s, 1e-6), hd / max(c, 1e-6))

HEAD_C, HEAD_R = 1.36, 0.4      # centro y semialtura de la cabeza

def bust_radius(th, y, q):
    """Radio del busto en la dirección th (0 = de frente, +z) a la altura y (m)."""
    G = lambda x, s_: math.exp(-(x / s_) ** 2)
    tw = (th + PI) % (2 * PI) - PI
    if y < 0.3:                       # peana con moldura
        return _rect(0.46 if y < 0.24 else 0.5, 0.42 if y < 0.24 else 0.46, th)
    if y < 0.36:
        return _rect(0.38, 0.32, th)
    if y < 0.9:                       # pecho y hombros
        u = (y - 0.36) / 0.54
        a = 0.36 + 0.14 * math.sin(min(1.0, u * 1.25) * PI / 2)
        b = 0.22 + 0.04 * math.sin(u * PI)
        if y > 0.72:
            k = (y - 0.72) / 0.18
            a = 0.5 * math.sqrt(max(0.0, 1 - k ** 2)) + 0.12 * k
            b = 0.26 * math.sqrt(max(0.0, 1 - k ** 2)) + 0.13 * k
        r = _ell(a, b, th)
        r += 0.025 * G(abs(tw) - 0.35, 0.3) * G(y - 0.6, 0.08) * q     # pectorales
        return r
    if y < 1.0:                       # cuello
        return _ell(0.12, 0.14, th) + 0.02 * G(tw, 0.4) * G(y - 0.95, 0.02)
    yc, ry = HEAD_C, HEAD_R
    v = (y - yc) / ry
    k = max(0.0, 1 - v ** 2)
    a, b = 0.27, 0.31
    if v < 0: a *= 1 - 0.28 * v * v; b *= 1 - 0.1 * v * v            # mandíbula más estrecha
    r = _ell(a, b, th) * math.sqrt(k)
    f = min(1.0, 0.35 + q)
    front = G(tw, 0.5)
    r += 0.11 * G(tw, 0.13) * G(y - 1.31, 0.055) * f * (1.0 if y < 1.36 else 0.6)   # nariz
    r += 0.04 * front * G(y - 1.45, 0.028) * f                                     # ceja
    r -= 0.055 * G(abs(tw) - 0.36, 0.11) * G(y - 1.405, 0.032) * f                # cuencas
    r += 0.03 * G(abs(tw) - 0.5, 0.18) * G(y - 1.3, 0.04) * f                     # pómulos
    r -= 0.03 * G(tw, 0.24) * G(y - 1.2, 0.012) * q                               # boca
    r += 0.02 * G(tw, 0.3) * (G(y - 1.225, 0.015) + G(y - 1.18, 0.015)) * q        # labios
    r += 0.035 * G(tw, 0.45) * G(y - 1.1, 0.04)                                    # barbilla
    r += 0.06 * G(abs(tw) - PI / 2, 0.11) * G(y - 1.37, 0.07) * f                  # orejas
    if q > 0.4:                                                                    # pelo rizado
        hair = (1 - G(tw, 1.2)) * (1 if y > 1.25 else 0) + (1 if y > 1.58 else 0) * G(tw, 1.2)
        r += min(1.0, hair) * (0.04 + 0.018 * math.sin(th * 11) * math.sin(y * 28)) * q
    return max(r, 0.0)

def mesh_busto(c, q, seed=0):
    """Bloque (c=0) → busto (c=1). q: calidad 0..1 (más caras y menos bultos)."""
    rng = np.random.default_rng(seed)
    nth = 14 + int(30 * q)
    ys_b = list(np.linspace(0, 0.3, 3)) + [0.33, 0.36] + list(np.linspace(0.4, 0.9, 6 + int(5 * q))) + \
           list(np.linspace(0.93, 1.0, 2)) + list(np.linspace(1.02, HEAD_C + HEAD_R - 0.002, 12 + int(22 * q)))
    n = len(ys_b)
    ys_box = np.linspace(0, 1.8, n)
    amp = (0.006 + 0.035 * (1 - q)) * (c if c < 1 else 1) + 0.03 * math.sin(PI * c) * (c < 1)
    ph = rng.uniform(0, 2 * PI, 6); fr = rng.integers(2, 6, 3)
    rings = []
    for j in range(n):
        y = (1 - c) * ys_box[j] + c * ys_b[j]
        ring = []
        for i in range(nth):
            th = 2 * PI * i / nth
            rb = _rect(0.6, 0.55, th)
            rs = bust_radius(th, ys_b[j], q)
            r = (1 - c) * rb + c * rs
            nz = (math.sin(th * fr[0] + ph[0] + y * 7) * math.sin(y * fr[1] * 3 + ph[1]) * 0.6 +
                  math.sin(th * fr[2] * 2 + ph[2] - y * 11) * 0.4)
            r = max(0.0, r + nz * amp * min(1, r * 4))
            ring.append((math.sin(th) * r, y, math.cos(th) * r))
        rings.append(np.array(ring))
    return _grid_surface(rings, closed_top=True, flat=True)

def mesh_cipres():
    prof = [(0.05, 0), (0.3, 0.25), (0.46, 0.6), (0.56, 1.6), (0.52, 2.6), (0.5, 3.2), (0.4, 4.3), (0.27, 5.2),
            (0.14, 5.9), (0.0, 6.4)]
    return mesh_lathe(prof, seg=14, flutes=7, fdepth=0.2, flat=True)

# ============================================================ helpers de dibujo
def mesh_inst(R, out, key, maker, M, col, half, **kw):
    k = R.mesh(key, maker)
    out[k].append(inst(M, col, half=half, **kw))

def roca(R, out, M, size, col, seed=0, **kw):
    v = seed % 10
    from modelos import roca_cincelada
    mesh_inst(R, out, ("roca2", v), lambda: roca_cincelada(1000 + v), M @ S(size, size, size), col,
              (0.6, 0.6, 0.6), scl=(size, size, size), **kw)

def jarron(R, out, M, kind, col, s=1.0):
    profs = {0: [(0.08, 0), (0.16, 0.05), (0.2, 0.18), (0.17, 0.32), (0.08, 0.42), (0.09, 0.5), (0.12, 0.52), (0.0, 0.53)],
             1: [(0.1, 0), (0.12, 0.04), (0.22, 0.16), (0.23, 0.26), (0.13, 0.4), (0.0, 0.41)],
             2: [(0.07, 0), (0.1, 0.06), (0.11, 0.3), (0.06, 0.42), (0.05, 0.6), (0.1, 0.64), (0.0, 0.65)],
             3: [(0.12, 0), (0.14, 0.03), (0.14, 0.2), (0.17, 0.24), (0.0, 0.25)]}
    mesh_inst(R, out, ("jarron", kind), lambda: mesh_lathe(profs[kind], seg=20), M @ S(s, s, s), col, (0.25, 0.35, 0.25),
              scl=(s, s, s), spec=0.5, shin=40)

def columna(R, out, x, z, h, col="#5d6482", col2="#4a5068"):
    base = [(0.48, 0), (0.48, 0.18), (0.42, 0.22), (0.42, 0.3), (0.38, 0.36), (0.0, 0.37)]
    mesh_inst(R, out, "col_base", lambda: mesh_lathe(base, seg=28), T(x, 0, z), col, (0.5, 0.2, 0.5), pat="piedra",
              col2=col2, pp=(1.5, 0, 0))
    shaft = [(0.33, 0), (0.33, 1.0), (0.3, 1.0)]
    mesh_inst(R, out, ("col_fuste",), lambda: mesh_lathe([(0.33, 0), (0.31, 1.0), (0.0, 1.001)], seg=32, flutes=16,
                                                         fdepth=0.09, flat=False),
              T(x, 0.36, z) @ S(1, h - 0.9, 1), col, (0.35, 0.5, 0.35), scl=(1, h - 0.9, 1), pat="piedra", col2=col2,
              pp=(1.5, 0, 0))
    cap = [(0.3, 0), (0.36, 0.1), (0.44, 0.22), (0.5, 0.3), (0.5, 0.42), (0.0, 0.43)]
    mesh_inst(R, out, "col_cap", lambda: mesh_lathe(cap, seg=28), T(x, h - 0.55, z), col, (0.5, 0.25, 0.5), pat="piedra",
              col2=col2, pp=(1.5, 0, 0))
    rbox(R, out, T(x, h - 0.06, z), (1.1, 0.14, 1.1), 0.02, col, pat="piedra", col2=col2, pp=(1.5, 0, 0))

# ============================================================ escenario
def build_estudio(R, x0=-9.0, x1=23.0):
    """Devuelve (estáticos, antorchas [(x,y,z)], ventanas [(x0,x1,y0,y1,z)])."""
    out = defaultdict(list)
    rng = random.Random(4)
    zw = -3.4; Hh = 10.5
    # suelo de losas y zócalo
    cube(R, out, T(7, -0.1, 4), (70, 0.2, 40), "#5a607a", col2="#3d4258", pat="losa", pp=(1.6, 0, 0), edge=0)
    # exterior: suelo, colinas, cipreses, casas con ventanas encendidas, luna
    cube(R, out, T(7, -0.15, -30), (120, 0.1, 50), "#1b2030", edge=0)
    for i in range(30):
        x = x0 - 6 + i * 1.4 + rng.uniform(-0.4, 0.4); z = -9 - rng.uniform(0, 7)
        s = rng.uniform(0.7, 1.3)
        mesh_inst(R, out, "cipres", mesh_cipres, T(x, 0, z) @ S(s, s * rng.uniform(0.8, 1.2), s), "#1d2b2e",
                  (0.6, 3.2, 0.6), scl=(s, s, s), pat="piedra", col2="#132024", pp=(3.0, 0, 0))
    for i in range(16):
        x = x0 - 4 + i * 2.6 + rng.uniform(-0.5, 0.5); z = -20 - rng.uniform(0, 8)
        h = rng.uniform(3, 7); w = rng.uniform(2.0, 3.5)
        cube(R, out, T(x, h / 2, z), (w, h, 2.5), "#2b3248", col2="#1d2234", pat="ventanas", pp=(1.1, 1.5, 0.8), edge=0)
        rbox(R, out, T(x, h + 0.35, z), (w + 0.3, 0.7, 2.8), 0.05, "#3a2a2a")
    for i in range(8):
        cube(R, out, T(x0 - 10 + i * 7, 2.5, -40) @ Ry(rng.uniform(-0.3, 0.3)), (9, 6 + rng.uniform(0, 5), 6), "#141a28",
             edge=0)
    rbox(R, out, T(12.0, 17.0, -60), (2.6, 2.6, 0.3), (1.29, 1.29, 0.12), "#f2efdd", emis=1.0)
    # muro trasero con ventanales entre columnas
    xs = list(np.arange(x0 + 1.4, x1, 4.6))
    wall = dict(col2="#363b52", pat="sillar", pp=(0.62, 0, 0), edge=0)
    wcol = "#575d79"
    torches = []; windows = []
    edges = [x0] + [x for x in xs] + [x1]
    for i in range(len(xs) - 1):
        a, b = xs[i], xs[i + 1]; mx = (a + b) / 2; hw = 1.15; y0w, y1w = 1.5, 5.0
        windows.append((mx - hw, mx + hw, y0w, y1w, zw))
        cube(R, out, T((a + mx - hw) / 2, Hh / 2, zw), (mx - hw - a, Hh, 0.5), wcol, **wall)
        cube(R, out, T((mx + hw + b) / 2, Hh / 2, zw), (b - mx - hw, Hh, 0.5), wcol, **wall)
        cube(R, out, T(mx, y0w / 2, zw), (2 * hw, y0w, 0.5), wcol, **wall)
        cube(R, out, T(mx, (y1w + Hh) / 2, zw), (2 * hw, Hh - y1w, 0.5), wcol, **wall)
        # marco de madera oscura, parteluz y travesaños
        fr = dict(pat="madera", pp=(0.15, 0, 0), spec=0.3)
        for xx in (mx - hw, mx + hw):
            rbox(R, out, T(xx, (y0w + y1w) / 2, zw + 0.2), (0.14, y1w - y0w, 0.16), 0.02, "#2b2224", **fr)
        for yy in (y0w, y1w, y0w + 1.25):
            rbox(R, out, T(mx, yy, zw + 0.2), (2 * hw, 0.12, 0.16), 0.02, "#2b2224", **fr)
        rbox(R, out, T(mx, (y0w + y1w) / 2, zw + 0.2), (0.09, y1w - y0w, 0.1), 0.02, "#2b2224", **fr)
        rbox(R, out, T(mx, y0w - 0.06, zw + 0.42), (2 * hw + 0.5, 0.14, 0.5), 0.03, "#6b7190", pat="piedra",
             col2="#4d5370", pp=(1.5, 0, 0))
        # arco ciego de dovelas sobre la ventana
        for k in range(11):
            ang = PI * k / 10
            px = mx + math.cos(ang) * (hw + 0.15); py = y1w + 0.1 + math.sin(ang) * (hw + 0.15)
            rbox(R, out, T(px, py, zw + 0.3) @ Rz(ang - PI / 2), (0.36, 0.32, 0.16), 0.03, "#6b7190", pat="piedra",
                 col2="#4d5370", pp=(2.0, 0, 0))
        # cortinas de terciopelo en algunas ventanas
        if i % 2 == 0:
            for side in (-1, 1):
                cx = mx + side * (hw + 0.35)
                rbox(R, out, T(cx, 5.75, zw + 0.55), (0.9, 0.05, 0.05), 0.02, "#2a2020")
                for f in range(5):
                    rbox(R, out, T(cx - 0.32 + f * 0.16, 2.95, zw + 0.55 + 0.06 * math.sin(f * 2.1)) @ Rz(0.02 * side),
                         (0.17, 5.5, 0.12), 0.06, "#7a1f27", col2="#4a1016", pat="tela", spec=0.4, shin=25)
    cube(R, out, T(x0 - 0.25, Hh / 2, 5), (0.5, Hh, 18), wcol, **wall)
    cube(R, out, T(x1 + 0.25, Hh / 2, 5), (0.5, Hh, 18), wcol, **wall)
    cube(R, out, T((x0 + x1) / 2, 0.2, zw + 0.3), (x1 - x0, 0.4, 0.16), "#3d4258", pat="piedra", col2="#2e3246",
         pp=(1.5, 0, 0), edge=0)
    # columnas con apliques de fuego
    for x in xs:
        columna(R, out, x, zw + 0.55, Hh)
        M = T(x, 3.3, zw + 0.98)
        rbox(R, out, M @ T(0, -0.25, -0.05), (0.08, 0.5, 0.08), 0.02, "#1e1a1c", spec=0.8)
        mesh_inst(R, out, "aplique", lambda: mesh_lathe([(0.04, 0), (0.17, 0.1), (0.22, 0.2), (0.0, 0.21)], seg=16),
                  M, "#3b3030", (0.22, 0.2, 0.22), spec=0.9, shin=60)
        torches.append((x, 3.55, zw + 0.98))
    # vigas del techo
    for z in np.arange(-3, 12, 2.5):
        rbox(R, out, T((x0 + x1) / 2, Hh - 0.3, z), (x1 - x0, 0.45, 0.4), 0.03, "#3b2a20", pat="madera", pp=(0.25, 0, 0))
    cube(R, out, T((x0 + x1) / 2, Hh, 4), (x1 - x0, 0.2, 20), "#20232f", edge=0)
    # estantería con jarrones y bustos pequeños (izquierda)
    wood = dict(pat="madera", pp=(0.18, 0, 0), spec=0.3)
    for (bx, bw) in ((-7.2, 2.6), (20.6, 2.6)):
        for sx in (-bw / 2, bw / 2):
            rbox(R, out, T(bx + sx, 2.4, zw + 0.7), (0.1, 4.8, 0.6), 0.02, "#4a3222", **wood)
        for k, sy in enumerate((0.3, 1.45, 2.6, 3.75, 4.8)):
            rbox(R, out, T(bx, sy, zw + 0.7), (bw, 0.08, 0.6), 0.02, "#4a3222", **wood)
            if sy > 4.5: continue
            n = 4
            for j in range(n):
                vx = bx - bw / 2 + 0.35 + j * (bw - 0.7) / (n - 1)
                kind = rng.randrange(4)
                c = rng.choice(["#a5643e", "#8a4f35", "#c08a5c", "#6c7590", "#9a8a70", "#b9b3a6"])
                if rng.random() < 0.75:
                    jarron(R, out, T(vx, sy + 0.04, zw + 0.75), kind, c, rng.uniform(0.8, 1.4))
                else:
                    s = 0.42
                    q = rng.uniform(0.5, 0.9); seed = rng.randrange(50)
                    mesh_inst(R, out, ("busto", 1.0, round(q, 1), seed), lambda q=q, seed=seed: mesh_busto(1.0, round(q, 1), seed),
                              T(vx, sy + 0.04, zw + 0.75) @ Ry(rng.uniform(-0.6, 0.6)) @ S(s, s, s), "#c9c2b2",
                              (0.6, 0.9, 0.6), scl=(s, s, s), pat="piedra", col2="#9c9584", pp=(2.0, 0, 0))
    # mesa de trabajo del perfeccionista con herramientas, papeles y vela
    M = T(-5.6, 0, -1.6)
    rbox(R, out, M @ T(0, 0.9, 0), (2.2, 0.1, 1.0), 0.02, "#5a3c26", **wood)
    for sx in (-1.0, 1.0):
        for sz in (-0.4, 0.4):
            rbox(R, out, M @ T(sx, 0.45, sz), (0.1, 0.9, 0.1), 0.02, "#4a3222", **wood)
    for k in range(5):
        rbox(R, out, M @ T(-0.8 + k * 0.12, 0.96, 0.15) @ Ry(0.1 * k), (0.04, 0.03, 0.4), 0.01, "#9aa3ae", spec=1.2)
    rbox(R, out, M @ T(0.4, 0.97, 0.05) @ Ry(0.2), (0.55, 0.03, 0.4), 0.005, "#efe8d6")
    rbox(R, out, M @ T(0.45, 1.0, 0.1) @ Ry(-0.15), (0.55, 0.03, 0.4), 0.005, "#f3ede0")
    cyl(R, out, M @ T(0.85, 1.05, -0.25), 0.05, 0.05, 0.22, "#efe6cf", seg=12)
    torches.append((-5.6 + 0.85, 1.22, -1.6 - 0.25))
    # barriles, cajas y escalera
    for (x, z) in ((-8.0, 1.8), (22.0, 1.5), (21.4, 2.6)):
        mesh_inst(R, out, "barril", lambda: mesh_lathe([(0.36, 0), (0.42, 0.25), (0.45, 0.55), (0.42, 0.85), (0.36, 1.1),
                                                         (0.0, 1.11)], seg=22), T(x, 0, z), "#6b4a2f", (0.45, 0.55, 0.45),
                  pat="madera", pp=(0.12, 0, 0))
    for (x, z, s) in ((-7.6, -0.8, 0.8), (21.9, -0.6, 0.9), (21.8, 0.2, 0.6)):
        rbox(R, out, T(x, s / 2, z) @ Ry(rng.uniform(-0.3, 0.3)), (s, s, s), 0.03, "#7a5536", **wood)
    for sx in (-0.33, 0.33):
        rbox(R, out, T(18.2 + sx, 2.9, zw + 1.2) @ Rx(-0.2), (0.09, 6.0, 0.09), 0.02, "#6b4a2f", **wood)
    for k in range(10):
        rbox(R, out, T(18.2, 0.4 + k * 0.56, zw + 1.2 + 0.11 * (5.2 - k * 0.56)), (0.7, 0.06, 0.07), 0.02, "#6b4a2f", **wood)
    return out, torches, windows

# ============================================================ bloque que se talla al ritmo
STONES = [("#cdb48a", "#9c8460"), ("#b9694b", "#83432f"), ("#6f9a7c", "#4b725a"), ("#9aa6b8", "#6d7a8e"),
          ("#e2ddd2", "#b0aa9d"), ("#e3b24a", "#a67822")]

class BloqueTallado:
    """Bloque de piedra que se convierte en busto: cada golpe talla un poco más."""
    def __init__(self, x, z, i, q, hits, gold=False, yaw=-0.5):
        self.x, self.z, self.q, self.hits, self.gold, self.yaw = x, z, q, hits, gold, yaw
        self.col, self.col2 = STONES[i % len(STONES)] if not gold else STONES[-1]
        self.i = i
        rng = random.Random(i * 31 + 7)
        self.debris = []
        for h, th in enumerate(hits):
            big = h == len(hits) - 1
            for _ in range(10 if big else 4):
                p0 = np.array([x + rng.uniform(-0.55, 0.3), rng.uniform(0.6, 1.7), z + rng.uniform(-0.45, 0.45)])
                v = np.array([rng.uniform(-2.6, 1.8), rng.uniform(1.5, 4.8), rng.uniform(-0.8, 1.8)])
                self.debris.append(dict(t=th, c=p0, v=v, s=rng.uniform(0.14, 0.3) if big else rng.uniform(0.12, 0.24),
                                        rot=(rng.uniform(-9, 9), rng.uniform(-9, 9)), seed=rng.randrange(10)))
            for _ in range(14 if big else 8):
                p0 = np.array([x - 0.55, rng.uniform(0.7, 1.6), z + rng.uniform(-0.35, 0.35)])
                v = np.array([rng.uniform(-3.0, 1.0), rng.uniform(1.5, 5.0), rng.uniform(-1.0, 2.0)])
                self.debris.append(dict(t=th, c=p0, v=v, s=rng.uniform(0.04, 0.09),
                                        rot=(rng.uniform(-14, 14), rng.uniform(-14, 14)), seed=rng.randrange(10)))

    def stage(self, t):
        return sum(1 for h in self.hits if t >= h)

    def shake(self, t):
        a = 0.0
        for th in self.hits[:-1]:
            if 0 <= t - th < 0.35: a += 0.035 * math.exp(-(t - th) * 14) * math.sin((t - th) * 70)
        return a

    def build(self, R, out, t, G=17.0):
        st = self.stage(t)
        c = [0.0, 0.3, 0.55, 0.8, 1.0][min(st, 4)] if len(self.hits) == 4 else min(1.0, st / len(self.hits))
        q = self.q if st >= len(self.hits) else 0.25
        sh = self.shake(t)
        since = t - self.hits[-1]
        kw = dict(pat="piedra", col2=self.col2, pp=(2.2, 0, 0), spec=0.35, shin=30)
        if self.gold and st >= len(self.hits):
            kw.update(spec=1.8, shin=70, emis=0.12 + 0.3 * math.exp(-max(0, since) * 1.5))
        elif st >= len(self.hits) and since < 1:
            kw.update(emis=0.3 * math.exp(-since * 4))
        mesh_inst(R, out, ("busto", round(c, 2), round(q, 2), self.i), lambda: mesh_busto(c, q, self.i),
                  T(self.x + sh, 0, self.z) @ Ry(self.yaw), self.col, (0.62, 0.92, 0.62), **kw)
        for p in self.debris:
            piedra_volando(R, out, p, t, self.col, self.col2, G)

def piedra_volando(R, out, p, t, col, col2, G=17.0):
    a = t - p["t"]
    if a < 0: return
    s = p["s"]; hh = s * 0.3
    vy = p["v"][1]; y0 = p["c"][1]
    tl = (vy + math.sqrt(vy * vy + 2 * G * max(0.0, y0 - hh))) / G
    aa = min(a, tl)
    pos = p["c"] + p["v"] * aa + np.array([0, -0.5 * G * aa * aa, 0])
    if a > tl:
        sl = min(a - tl, 0.3)
        pos = pos + np.array([p["v"][0], 0, p["v"][2]]) * (sl - sl * sl / 0.6) * 0.45
        pos[1] = hh
    r1, r2 = p["rot"]
    roca(R, out, T(*pos) @ Rx(r1 * aa) @ Rz(r2 * aa), s, col, seed=p["seed"], pat="piedra", col2=col2,
         pp=(3.0, 0, 0), spec=0.3)
