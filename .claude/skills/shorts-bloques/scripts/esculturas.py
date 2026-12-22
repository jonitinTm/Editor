"""Modelos esculpidos con campos de distancia (SDF) + marching cubes: formas suaves y detalladas
(caras, animales, comida, objetos cotidianos) que no salen bien con cajas y cilindros.

    from props import poner_obj
    poner_obj(R, out, "moai", T(x, 0, z) @ S(2, 2, 2))

Cada modelo devuelve una Escultura: una lista de operaciones (unir / restar / intersecar / pintar /
desplazar) sobre primitivas SDF. Cada pieza lleva un material con nombre, y la malla se separa por
materiales para poder recolorearla (`colores={"piel": "#..."}`). Las mallas se guardan en caché
(~/.cache/shorts-bloques/sdf) y solo se recalculan si cambia el código del modelo.
"""
import hashlib, inspect, math, os
import numpy as np

PI = math.pi
CACHE = os.path.expanduser(os.environ.get("SHORTS_CACHE", "~/.cache/shorts-bloques")) + "/sdf"

# ------------------------------------------------------------------ utilidades
def rot(ax=0.0, ay=0.0, az=0.0):
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx

def _loc(p, c, R):
    q = p - np.asarray(c, float)
    return q if R is None else q @ R

def _len(q): return np.sqrt((q * q).sum(1))

# ------------------------------------------------------------------ primitivas (devuelven f(p) -> distancia)
def esf(c, r):
    c = np.asarray(c, float)
    return lambda p: _len(p - c) - r

def eli(c, rad, R=None):
    rad = np.asarray(rad, float)
    def f(p):
        q = _loc(p, c, R)
        k0 = _len(q / rad); k1 = _len(q / (rad * rad))
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    return f

def caja(c, half, r=0.0, R=None):
    half = np.asarray(half, float)
    def f(p):
        q = np.abs(_loc(p, c, R)) - (half - r)
        return _len(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - r
    return f

def cap(a, b, r):
    a = np.asarray(a, float); b = np.asarray(b, float); ba = b - a; l2 = ba @ ba
    def f(p):
        pa = p - a; h = np.clip(pa @ ba / l2, 0, 1)
        return _len(pa - h[:, None] * ba) - r
    return f

def cono_r(a, b, r1, r2):
    """Cono redondeado entre a (radio r1) y b (radio r2)."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    ba = b - a; l2 = ba @ ba; rr = r1 - r2; a2 = l2 - rr * rr; il2 = 1.0 / l2
    def f(p):
        pa = p - a; y = pa @ ba; z = y - l2
        w = pa * l2 - y[:, None] * ba; x2 = (w * w).sum(1)
        y2 = y * y * l2; z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
        d1 = np.sqrt(x2 + z2) * il2 - r2
        d2 = np.sqrt(x2 + y2) * il2 - r1
        return np.where(np.sign(z) * a2 * z2 > k, d1, np.where(np.sign(y) * a2 * y2 < k, d2, d3))
    return f

def cil(c, r, h, rr=0.0, R=None):
    """Cilindro vertical (eje y) de radio r y altura h centrado en c, con bordes redondeados rr."""
    def f(p):
        q = _loc(p, c, R)
        dx = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) - r + rr; dy = np.abs(q[:, 1]) - h / 2 + rr
        return np.minimum(np.maximum(dx, dy), 0) + np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) - rr
    return f

def toro(c, Rg, r, R=None, sx=1.0):
    def f(p):
        q = _loc(p, c, R)
        rad = np.sqrt((q[:, 0] / sx) ** 2 + q[:, 2] ** 2) - Rg
        return np.sqrt(rad ** 2 + q[:, 1] ** 2) - r
    return f

def semiespacio(y0, arriba=True):
    """Región y >= y0 (arriba) o y <= y0."""
    return (lambda p: y0 - p[:, 1]) if arriba else (lambda p: p[:, 1] - y0)

def losa(eje, v0, v1):
    """Región v0 <= coord <= v1 en el eje (0 x, 1 y, 2 z): para pintar franjas."""
    m, h = (v0 + v1) / 2, (v1 - v0) / 2
    return lambda p: np.abs(p[:, eje] - m) - h

def cadena(puntos, radios):
    fs = [cono_r(puntos[i], puntos[i + 1], radios[i], radios[i + 1]) for i in range(len(puntos) - 1)]
    return lambda p: np.min([f(p) for f in fs], axis=0)

def ruido(p, f=10.0, seed=0):
    s = seed * 1.7
    return (np.sin(p[:, 0] * f + s) * np.sin(p[:, 1] * f * 1.13 + 2 * s) * np.sin(p[:, 2] * f * 0.91 + 3 * s)
            + 0.5 * np.sin(p[:, 0] * f * 2.1 + p[:, 2] * f * 1.3 + s) * np.sin(p[:, 1] * f * 2.3 - 1.1 * s))

def _smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def _smax(a, b, k):
    return -_smin(-a, -b, k)

# ------------------------------------------------------------------ escultura
class Escultura:
    def __init__(self, lo, hi):
        self.ops = []; self.lo = np.asarray(lo, float); self.hi = np.asarray(hi, float); self.mats = {}

    def mat(self, nombre, color, **op):
        self.mats[nombre] = (color, op); return self

    def U(self, f, mat, k=0.0): self.ops.append(("u", f, mat, k)); return self      # unir
    def D(self, f, k=0.0, mat=None): self.ops.append(("d", f, mat, k)); return self  # restar (mat: color del hueco)
    def I(self, f, k=0.0): self.ops.append(("i", f, None, k)); return self           # intersecar
    def P(self, f, mat): self.ops.append(("p", f, mat, 0)); return self              # pintar sin cambiar la forma
    def X(self, fn): self.ops.append(("x", fn, None, 0)); return self                # desplazar la superficie

    def eval(self, p, con_mat=False):
        d = np.full(len(p), 1e9); m = np.zeros(len(p), int) if con_mat else None
        ids = {}
        for op, f, mat, k in self.ops:
            if op == "x":
                d = d + f(p); continue
            di = f(p)
            if op == "u":
                if con_mat: m = np.where(di < d, ids.setdefault(mat, len(ids) + 1), m)
                d = di if d.max() >= 1e8 and d.min() >= 1e8 else _smin(d, di, k)
            elif op == "d":
                dn = _smax(d, -di, k)
                if con_mat and mat: m = np.where(-di >= d - 1e-4, ids.setdefault(mat, len(ids) + 1), m)
                d = dn
            elif op == "i":
                d = _smax(d, di, k)
            elif op == "p" and con_mat:
                m = np.where(di < 0, ids.setdefault(mat, len(ids) + 1), m)
        if con_mat:
            inv = {v: k_ for k_, v in ids.items()}
            return d, m, inv
        return d

    def _eval_trozos(self, P, **kw):
        out = []
        for i in range(0, len(P), 400000):
            out.append(self.eval(P[i:i + 400000], **kw))
        return np.concatenate(out)

    def mallar(self, res=150):
        from skimage.measure import marching_cubes
        marg = (self.hi - self.lo) * 0.12 + 0.02                       # margen: nada se corta en el borde
        lo0, hi0 = self.lo - marg, self.hi + marg
        size = hi0 - lo0; h = (self.hi - self.lo).max() / res
        lo = lo0 - 2 * h; n = np.ceil((size + 4 * h) / h).astype(int) + 1
        xs = [lo[i] + np.arange(n[i]) * h for i in range(3)]
        G = np.stack(np.meshgrid(*xs, indexing="ij"), -1).reshape(-1, 3)
        vol = self._eval_trozos(G).reshape(n)
        V, F, _, _ = marching_cubes(vol, 0.0, spacing=(h, h, h))
        V = V + lo
        e = h * 0.35; N = np.zeros_like(V)
        for a in range(3):
            dv = np.zeros(3); dv[a] = e
            N[:, a] = self._eval_trozos(V + dv) - self._eval_trozos(V - dv)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        tri = V[F]; tn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        flip = (tn * N[F].sum(1)).sum(1) < 0
        F[flip] = F[flip][:, ::-1]
        cen = V[F].mean(1) - N[F].mean(1) * h * 0.3
        mm = []; inv = None
        for i in range(0, len(cen), 400000):
            _, m, inv = self.eval(cen[i:i + 400000], con_mat=True); mm.append(m)
        mm = np.concatenate(mm)
        # base en y=0 y centrado en x/z
        off = np.array([-(V[:, 0].min() + V[:, 0].max()) / 2, -V[:, 1].min(), -(V[:, 2].min() + V[:, 2].max()) / 2])
        V = V + off
        piezas = {}
        for mid in np.unique(mm):
            nombre = inv.get(int(mid), next(iter(self.mats)))
            Fm = F[mm == mid]
            P = V[Fm].reshape(-1, 3); Nn = N[Fm].reshape(-1, 3)
            uv = np.c_[P[:, 0] + P[:, 2], P[:, 1]]
            arr = np.c_[P, Nn, uv].astype("f4")
            piezas[nombre] = np.concatenate([piezas[nombre], arr]) if nombre in piezas else arr
        return piezas

# ------------------------------------------------------------------ modelos
PIEDRA = dict(spec=0.1)

def moai(sombrero=False):
    e = Escultura((-0.6, 0, -0.5), (0.6, 2.25 if sombrero else 2.0, 0.6))
    e.mat("piedra", "#8f877d", **PIEDRA).mat("ojos", "#3a332e", **PIEDRA).mat("sombrero", "#a8553a", **PIEDRA)
    e.U(caja((0, 0.42, -0.02), (0.4, 0.42, 0.28), 0.14), "piedra")                     # torso
    e.U(caja((0, 1.32, 0.0), (0.31, 0.52, 0.3), 0.2), "piedra", k=0.12)                # cabeza alargada
    e.U(cap((-0.29, 1.56, 0.25), (0.29, 1.56, 0.25), 0.085), "piedra", k=0.06)         # ceja enorme
    e.D(eli((-0.15, 1.44, 0.33), (0.12, 0.065, 0.1)), k=0.03, mat="ojos")              # cuencas
    e.D(eli((0.15, 1.44, 0.33), (0.12, 0.065, 0.1)), k=0.03, mat="ojos")
    e.U(cono_r((0, 1.55, 0.3), (0, 1.17, 0.43), 0.045, 0.075), "piedra", k=0.04)       # nariz larga
    for s in (-1, 1):
        e.U(esf((s * 0.075, 1.17, 0.37), 0.05), "piedra", k=0.03)                      # aletas de la nariz
        e.U(caja((s * 0.33, 1.33, 0.0), (0.04, 0.24, 0.09), 0.035), "piedra", k=0.04)  # orejas largas
        e.D(eli((s * 0.345, 1.33, 0.02), (0.02, 0.16, 0.04)), k=0.01)
        e.D(esf((s * 0.045, 1.135, 0.43), 0.018), k=0.01, mat="ojos")                  # fosas
        e.U(cap((s * 0.4, 0.78, 0.0), (s * 0.33, 0.3, 0.2), 0.075), "piedra", k=0.05)  # brazos pegados
        for j in range(4):                                                             # dedos largos sobre la tripa
            y = 0.3 + j * 0.045
            e.U(cap((s * 0.3, y, 0.24), (s * 0.05, y - 0.02, 0.29), 0.022), "piedra", k=0.012)
    e.U(cap((-0.12, 1.06, 0.36), (0.12, 1.06, 0.36), 0.036), "piedra", k=0.03)          # labios apretados
    e.U(cap((-0.1, 1.0, 0.345), (0.1, 1.0, 0.345), 0.03), "piedra", k=0.03)
    e.D(cap((-0.11, 1.032, 0.4), (0.11, 1.032, 0.4), 0.01), k=0.006, mat="ojos")
    e.U(eli((0, 0.93, 0.27), (0.21, 0.1, 0.12)), "piedra", k=0.06)                     # barbilla
    if sombrero:
        e.U(cil((0, 1.92, -0.02), 0.27, 0.3, rr=0.06), "sombrero", k=0.02)             # pukao
    e.X(lambda p: 0.006 * ruido(p, 19) + 0.003 * ruido(p, 47, 2) + 0.0015 * ruido(p, 120, 5)
        - 0.004 * (np.abs(np.sin(p[:, 0] * 31 + p[:, 1] * 7)) > 0.97))                # poros y grietas de la toba
    return e

def moai_sombrero(): return moai(True)

def pato_goma():
    e = Escultura((-0.2, 0, -0.2), (0.2, 0.38, 0.26))
    e.mat("amarillo", "#ffd21f", spec=0.7, shin=60).mat("pico", "#ff8a1a", spec=0.7).mat("ojos", "#15151a", spec=1.0)
    e.mat("brillo", "#ffffff", emis=0.6)
    e.U(eli((0, 0.11, 0), (0.16, 0.1, 0.14)), "amarillo")
    e.U(eli((0, 0.17, -0.12), (0.07, 0.07, 0.05), rot(-0.6)), "amarillo", k=0.05)       # colita
    e.U(esf((0, 0.25, 0.07), 0.088), "amarillo", k=0.05)                               # cabeza
    for s in (-1, 1):
        e.U(eli((s * 0.12, 0.14, -0.01), (0.045, 0.05, 0.09), rot(0, 0, s * 0.3)), "amarillo", k=0.02)
        e.P(esf((s * 0.042, 0.275, 0.137), 0.017), "ojos")
        e.P(esf((s * 0.046, 0.282, 0.147), 0.006), "brillo")
    e.U(eli((0, 0.232, 0.162), (0.058, 0.02, 0.05)), "pico", k=0.012)
    e.U(eli((0, 0.215, 0.152), (0.045, 0.014, 0.04)), "pico", k=0.008)
    e.I(semiespacio(0.005))
    return e

def retrete():
    e = Escultura((-0.25, 0, -0.36), (0.25, 0.86, 0.38))
    e.mat("ceramica", "#f4f4f2", spec=0.9, shin=80).mat("agua", "#5fb8ff", spec=1.0, emis=0.15)
    e.mat("boton", "#c9ced8", spec=1.0)
    taza = lambda p: _smin(eli((0, 0.33, 0.08), (0.2, 0.13, 0.26))(p), caja((0, 0.15, 0.03), (0.12, 0.15, 0.16), 0.05)(p), 0.07)
    e.U(taza, "ceramica")
    e.I(semiespacio(0.41, arriba=False), k=0.01)
    e.D(eli((0, 0.42, 0.08), (0.155, 0.16, 0.2)), k=0.01)
    e.U(eli((0, 0.3, 0.09), (0.14, 0.004, 0.17)), "agua")
    e.U(toro((0, 0.42, 0.08), 0.17, 0.022, sx=0.8), "ceramica", k=0.01)                  # asiento
    e.U(caja((0, 0.66, -0.2), (0.19, 0.22, 0.014), 0.012, R=rot(0.12)), "ceramica")      # tapa levantada
    e.U(caja((0, 0.62, -0.27), (0.21, 0.21, 0.085), 0.035), "ceramica", k=0.02)          # cisterna
    e.U(cil((0, 0.835, -0.27), 0.03, 0.02, rr=0.006), "boton")
    return e

def platano():
    e = Escultura((-0.25, 0, -0.08), (0.25, 0.2, 0.08))
    e.mat("piel", "#ffd83a", spec=0.5).mat("puntas", "#5a3d1e")
    pts, rs = [], []
    for i in range(13):
        a = -0.95 + 1.9 * i / 12
        pts.append((0.24 * math.sin(a), 0.2 - 0.24 * math.cos(a) * 0.75 - 0.02, 0))
        rs.append(0.012 + 0.034 * math.sin(PI * i / 12) ** 0.6)
    e.U(cadena(pts, rs), "piel")
    e.U(cono_r(pts[-1], (pts[-1][0] + 0.03, pts[-1][1] + 0.03, 0), 0.012, 0.009), "piel", k=0.01)   # rabito
    e.P(esf(pts[0], 0.02), "puntas"); e.P(esf((pts[-1][0] + 0.03, pts[-1][1] + 0.03, 0), 0.016), "puntas")
    e.X(lambda p: -0.003 * np.abs(np.sin(np.arctan2(p[:, 2], p[:, 1] - 0.05) * 2.5)))
    return e

def cono_trafico():
    e = Escultura((-0.22, 0, -0.22), (0.22, 0.62, 0.22))
    e.mat("naranja", "#ff6a1a", spec=0.4).mat("blanco", "#f4f4f4", spec=0.6).mat("base", "#2a2b30")
    e.U(caja((0, 0.02, 0), (0.2, 0.02, 0.2), 0.02), "base")
    e.U(cono_r((0, 0.03, 0), (0, 0.58, 0), 0.14, 0.022), "naranja", k=0.01)
    e.P(losa(1, 0.2, 0.27), "blanco"); e.P(losa(1, 0.36, 0.42), "blanco")
    return e

def gnomo():
    e = Escultura((-0.2, 0, -0.18), (0.2, 0.82, 0.2))
    e.mat("ropa", "#2f6fd6").mat("gorro", "#e0313d", spec=0.3).mat("piel", "#f2b48c").mat("barba", "#f4f2ee")
    e.mat("botas", "#4a2e1a").mat("cinturon", "#2a2b30").mat("hebilla", "#f2c230", spec=1.0).mat("ojos", "#15151a")
    for s in (-1, 1):
        e.U(eli((s * 0.06, 0.04, 0.03), (0.05, 0.04, 0.08)), "botas", k=0.01)
        e.U(cap((s * 0.12, 0.33, 0.0), (s * 0.1, 0.2, 0.1), 0.035), "ropa", k=0.02)
        e.U(esf((s * 0.09, 0.19, 0.12), 0.035), "piel", k=0.01)
    e.U(cono_r((0, 0.08, 0), (0, 0.36, 0), 0.13, 0.09), "ropa", k=0.03)
    e.U(toro((0, 0.2, 0), 0.12, 0.018), "cinturon", k=0.005)
    e.P(caja((0, 0.2, 0.13), (0.03, 0.025, 0.03)), "hebilla")
    e.U(esf((0, 0.43, 0.02), 0.085), "piel", k=0.02)
    e.U(esf((0, 0.43, 0.105), 0.033), "piel", k=0.01)                                  # narizota
    e.U(eli((0, 0.34, 0.06), (0.1, 0.12, 0.07)), "barba", k=0.02)
    e.U(eli((0, 0.4, 0.085), (0.06, 0.022, 0.03)), "barba", k=0.01)                    # bigote
    e.U(cono_r((0, 0.47, 0.0), (0, 0.8, -0.07), 0.1, 0.012), "gorro", k=0.02)
    e.U(toro((0, 0.475, 0.0), 0.09, 0.02), "gorro", k=0.01)
    for s in (-1, 1): e.P(esf((s * 0.033, 0.455, 0.09), 0.012), "ojos")
    e.I(semiespacio(0.002))
    return e

def flamenco():
    e = Escultura((-0.2, 0, -0.3), (0.2, 1.4, 0.35))
    e.mat("rosa", "#ff7fae", spec=0.3).mat("pico", "#f4efe2").mat("punta", "#15151a").mat("patas", "#ff6a9a")
    e.mat("ojos", "#15151a")
    e.U(eli((0, 0.78, -0.02), (0.12, 0.11, 0.21), rot(0.25)), "rosa")
    e.U(eli((0, 0.82, -0.22), (0.07, 0.05, 0.1), rot(-0.4)), "rosa", k=0.05)          # cola
    for s in (-1, 1):
        e.U(eli((s * 0.1, 0.8, -0.04), (0.04, 0.08, 0.17), rot(0.25)), "rosa", k=0.03)  # alas
    cuello = [(0, 0.84, 0.13), (0, 0.98, 0.2), (0, 1.1, 0.12), (0, 1.2, 0.05), (0, 1.29, 0.1)]
    e.U(cadena(cuello, [0.045, 0.032, 0.03, 0.03, 0.035]), "rosa", k=0.03)
    e.U(esf((0, 1.3, 0.13), 0.045), "rosa", k=0.02)
    e.U(cadena([(0, 1.3, 0.16), (0, 1.29, 0.22), (0, 1.22, 0.25)], [0.026, 0.02, 0.012]), "pico", k=0.01)
    e.P(esf((0, 1.22, 0.25), 0.035), "punta")
    for s in (-1, 1): e.P(esf((s * 0.035, 1.315, 0.16), 0.01), "ojos")
    e.U(cadena([(0.03, 0.7, 0.0), (0.03, 0.38, 0.0), (0.03, 0.02, 0.02)], [0.014, 0.016, 0.012]), "patas", k=0.01)
    e.U(cadena([(-0.03, 0.7, 0.0), (-0.03, 0.45, 0.1), (-0.03, 0.62, 0.0)], [0.014, 0.016, 0.012]), "patas", k=0.01)
    e.U(eli((0.03, 0.01, 0.06), (0.04, 0.01, 0.06)), "patas", k=0.01)
    return e

def pina():
    e = Escultura((-0.2, 0, -0.2), (0.2, 0.62, 0.2))
    e.mat("fruta", "#d9952b", spec=0.3).mat("hojas", "#3f8a34", spec=0.2)
    e.U(eli((0, 0.19, 0), (0.12, 0.18, 0.12)), "fruta")
    def rombos(p):
        a = np.arctan2(p[:, 2], p[:, 0]); y = p[:, 1]
        return -0.008 * (np.abs(np.sin(a * 7 + y * 38)) + np.abs(np.sin(a * 7 - y * 38))) * (y < 0.36)
    e.X(rombos)
    for k in range(12):
        a = k * 2 * PI / 12 + (k % 2) * 0.2; inc = 0.25 + 0.35 * (k % 3) / 2
        top = (0.15 * math.sin(inc) * math.cos(a), 0.36 + 0.22 * math.cos(inc), 0.15 * math.sin(inc) * math.sin(a))
        e.U(cono_r((0, 0.34, 0), top, 0.025, 0.004), "hojas", k=0.015)
    e.I(semiespacio(0.01))
    return e

def donut():
    e = Escultura((-0.16, 0, -0.16), (0.16, 0.12, 0.16))
    e.mat("masa", "#d9a05a", spec=0.2).mat("glaseado", "#ff7fb0", spec=0.8)
    cols = ["#ffffff", "#3fb6ff", "#ffd23f", "#7be05a", "#b05aff"]
    for c in cols: e.mat("virutas" + c, c, spec=0.5)
    e.U(toro((0, 0.05, 0), 0.095, 0.05), "masa")
    e.P(lambda p: 0.058 + 0.006 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 9) - p[:, 1], "glaseado")
    rng = np.random.default_rng(4)
    for k in range(36):
        a = rng.uniform(0, 2 * PI); r = 0.095 + rng.uniform(-0.03, 0.03)
        c = np.array([r * math.cos(a), 0.0, r * math.sin(a)]); c[1] = 0.05 + math.sqrt(max(0.05 ** 2 - (r - 0.095) ** 2, 0)) + 0.002
        b = rng.uniform(0, PI); d = np.array([math.cos(b), 0, math.sin(b)]) * 0.012
        e.U(cap(c - d, c + d, 0.004), "virutas" + cols[k % len(cols)])
    e.I(semiespacio(0.002))
    return e

def hamburguesa():
    e = Escultura((-0.17, 0, -0.17), (0.17, 0.27, 0.17))
    e.mat("pan", "#d98a3a", spec=0.4).mat("carne", "#5a3220", spec=0.2).mat("queso", "#ffc21f", spec=0.5)
    e.mat("lechuga", "#5fbf3a").mat("tomate", "#e0313d", spec=0.6).mat("sesamo", "#f8eed8")
    e.U(cil((0, 0.03, 0), 0.14, 0.05, rr=0.022), "pan")
    e.U(cil((0, 0.075, 0), 0.15, 0.04, rr=0.018), "carne")
    e.X(lambda p: 0.002 * ruido(p, 70) * (np.abs(p[:, 1] - 0.075) < 0.03))
    e.U(caja((0, 0.1, 0), (0.12, 0.005, 0.12), 0.003, R=rot(0, PI / 4)), "queso")
    for ang in (0, PI / 2, PI, 3 * PI / 2):
        e.U(cono_r((0.11 * math.cos(ang + PI / 4), 0.1, 0.11 * math.sin(ang + PI / 4)),
                   (0.15 * math.cos(ang + PI / 4), 0.075, 0.15 * math.sin(ang + PI / 4)), 0.008, 0.004), "queso", k=0.01)
    e.U(cil((0, 0.115, 0), 0.12, 0.014, rr=0.006), "tomate")
    e.U(lambda p: np.abs(p[:, 1] - 0.128 - 0.006 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 11)) - 0.004
        + np.maximum(np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) - 0.16, 0) * 3, "lechuga")
    e.I(lambda p: np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) - 0.17)
    cupula = lambda p: _smax(eli((0, 0.14, 0), (0.145, 0.11, 0.145))(p), 0.14 - p[:, 1], 0.01)
    e.U(cupula, "pan", k=0.005)
    rng = np.random.default_rng(1)
    for k in range(22):
        a = rng.uniform(0, 2 * PI); r = rng.uniform(0, 0.11)
        y = 0.14 + 0.11 * math.sqrt(max(1 - (r / 0.145) ** 2, 0))
        e.U(eli((r * math.cos(a), y, r * math.sin(a)), (0.008, 0.004, 0.005), rot(0, a)), "sesamo")
    return e

def huevo_frito():
    e = Escultura((-0.16, 0, -0.16), (0.16, 0.05, 0.16))
    e.mat("clara", "#fbfaf5", spec=0.6).mat("yema", "#ffb01f", spec=0.9)
    def clara(p):
        a = np.arctan2(p[:, 2], p[:, 0]); r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
        rad = 0.12 + 0.015 * np.sin(3 * a) + 0.01 * np.sin(5 * a + 1)
        return np.maximum(r - rad, np.abs(p[:, 1] - 0.008) - 0.008)
    e.U(clara, "clara", k=0.0)
    e.U(eli((0.015, 0.018, 0.01), (0.045, 0.028, 0.045)), "yema", k=0.015)
    e.I(semiespacio(0.0))
    return e

def sandia():
    e = Escultura((-0.24, 0, -0.05), (0.24, 0.24, 0.05))
    e.mat("pulpa", "#ff3b4e", spec=0.5).mat("blanco", "#e8f5d0").mat("corteza", "#2f8a3a", spec=0.4).mat("pepitas", "#15151a")
    e.U(lambda p: np.maximum(np.sqrt(p[:, 0] ** 2 + (p[:, 1] - 0.235) ** 2) - 0.22, np.abs(p[:, 2]) - 0.035), "pulpa")
    e.I(lambda p: p[:, 1] - 0.235, k=0.004)
    e.P(lambda p: 0.195 - np.sqrt(p[:, 0] ** 2 + (p[:, 1] - 0.235) ** 2), "blanco")
    e.P(lambda p: 0.207 - np.sqrt(p[:, 0] ** 2 + (p[:, 1] - 0.235) ** 2), "corteza")
    for a in np.linspace(-2.4, -0.7, 7):
        for r in (0.1, 0.15):
            e.P(eli((r * math.cos(a), 0.235 + r * math.sin(a), 0.035), (0.007, 0.011, 0.006), rot(0, 0, a)), "pepitas")
    return e

def tostadora():
    e = Escultura((-0.18, 0, -0.12), (0.18, 0.34, 0.12))
    e.mat("metal", "#d8dce4", spec=1.0, shin=90).mat("pan", "#e0a85a", spec=0.2).mat("negro", "#2a2b30")
    e.U(caja((0, 0.11, 0), (0.15, 0.11, 0.09), 0.05), "metal")
    for z in (-0.035, 0.035):
        e.D(caja((0, 0.22, z), (0.11, 0.05, 0.014), 0.008), k=0.005, mat="negro")
        e.U(caja((0, 0.25, z), (0.085, 0.07, 0.01), 0.03), "pan")
    e.U(caja((0.16, 0.14, 0), (0.015, 0.015, 0.025), 0.006), "negro")
    e.U(cil((-0.17, 0.08, 0.04), 0.012, 0.02, R=rot(0, 0, PI / 2)), "negro")
    return e

def tele_antigua():
    e = Escultura((-0.36, 0, -0.3), (0.36, 0.95, 0.32))
    e.mat("madera", "#8a5a32", spec=0.3).mat("pantalla", "#6fd0ff", emis=0.55, spec=1.0).mat("marco", "#2a2b30")
    e.mat("metal", "#c9ced8", spec=1.0)
    e.U(caja((0, 0.36, 0), (0.33, 0.25, 0.26), 0.06), "madera")
    e.D(caja((-0.05, 0.37, 0.27), (0.22, 0.18, 0.04), 0.05), k=0.01, mat="marco")
    e.U(eli((-0.05, 0.37, 0.18), (0.2, 0.16, 0.07)), "pantalla", k=0.0)
    for k, y in enumerate((0.47, 0.37)):
        e.U(cil((0.24, y, 0.27), 0.025, 0.03, rr=0.008, R=rot(PI / 2)), "marco")
    for s in (-1, 1):
        e.U(cap((s * 0.24, 0.11, 0.18), (s * 0.27, 0.0, 0.22), 0.015), "marco")
        e.U(cap((s * 0.24, 0.11, -0.18), (s * 0.27, 0.0, -0.22), 0.015), "marco")
        e.U(cap((0, 0.61, 0), (s * 0.2, 0.93, -0.05), 0.006), "metal")
        e.U(esf((s * 0.2, 0.93, -0.05), 0.014), "metal")
    e.U(eli((0, 0.62, 0), (0.06, 0.03, 0.05)), "marco", k=0.01)
    return e

def sofa():
    e = Escultura((-0.95, 0, -0.45), (0.95, 0.9, 0.45))
    e.mat("tela", "#c2503a", spec=0.15).mat("patas", "#3a2a20")
    e.U(caja((0, 0.27, 0), (0.85, 0.16, 0.38), 0.08), "tela")
    e.U(caja((0, 0.6, -0.3), (0.85, 0.28, 0.1), 0.09), "tela", k=0.02)
    for s in (-1, 1):
        e.U(caja((s * 0.82, 0.42, 0), (0.1, 0.2, 0.4), 0.09), "tela", k=0.02)
        e.U(caja((s * 0.36, 0.48, 0.04), (0.36, 0.07, 0.32), 0.07), "tela", k=0.01)
        for z in (-0.32, 0.32): e.U(cono_r((s * 0.8, 0.12, z), (s * 0.8, 0.0, z), 0.03, 0.02), "patas")
    e.X(lambda p: 0.003 * ruido(p, 30))
    return e

def nevera():
    e = Escultura((-0.36, 0, -0.34), (0.36, 1.8, 0.36))
    e.mat("blanco", "#f2f2f0", spec=0.7).mat("asa", "#c9ced8", spec=1.0).mat("junta", "#9aa0aa")
    e.U(caja((0, 0.9, 0), (0.34, 0.9, 0.32), 0.06), "blanco")
    e.D(caja((0, 1.2, 0.33), (0.36, 0.008, 0.03)), mat="junta")
    for y0, y1 in ((1.3, 1.6), (0.6, 1.05)):
        e.U(caja((0.26, (y0 + y1) / 2, 0.35), (0.02, (y1 - y0) / 2, 0.02), 0.015), "asa")
    return e

def pesa_tonelada():
    e = Escultura((-0.42, 0, -0.3), (0.42, 0.95, 0.3))
    e.mat("hierro", "#3a3c44", spec=0.6, shin=50)
    bloque = caja((0, 0.3, 0), (0.35, 0.3, 0.24), 0.06)
    estrecha = lambda p: np.c_[1 + (p[:, 1] - 0.3) * 0.5, np.ones(len(p)), 1 + (p[:, 1] - 0.3) * 0.5]   # trapecio
    e.U(lambda p: bloque(p * estrecha(p)), "hierro")
    e.U(toro((0, 0.72, 0), 0.13, 0.04, R=rot(PI / 2)), "hierro", k=0.02)
    return e

def piano():
    e = Escultura((-0.8, 0, -0.35), (0.8, 1.3, 0.45))
    e.mat("laca", "#15151a", spec=1.0, shin=100).mat("teclas", "#f6f4ee", spec=0.6).mat("negras", "#15151a", spec=0.8)
    e.mat("oro", "#f2c230", spec=1.0)
    e.U(caja((0, 0.75, -0.15), (0.75, 0.55, 0.18), 0.02), "laca")
    e.U(caja((0, 0.68, 0.12), (0.75, 0.05, 0.16), 0.01), "laca")
    e.U(caja((0, 0.745, 0.18), (0.68, 0.015, 0.09), 0.003), "teclas")
    for k in range(36):
        if k % 7 in (2, 6): continue
        e.U(caja((-0.66 + k * 0.0378 + 0.019, 0.77, 0.14), (0.009, 0.012, 0.05), 0.002), "negras")
    for s in (-1, 1):
        e.U(caja((s * 0.71, 0.32, 0.18), (0.035, 0.32, 0.035), 0.01), "laca")
        e.U(cil((s * 0.2, 0.06, 0.0), 0.02, 0.04, R=rot(PI / 2)), "oro")
    return e

def extintor():
    e = Escultura((-0.12, 0, -0.12), (0.18, 0.66, 0.12))
    e.mat("rojo", "#e0313d", spec=0.9, shin=70).mat("negro", "#2a2b30").mat("metal", "#c9ced8", spec=1.0)
    e.U(cil((0, 0.25, 0), 0.085, 0.5, rr=0.06), "rojo")
    e.U(cono_r((0, 0.48, 0), (0, 0.56, 0), 0.04, 0.025), "metal", k=0.01)
    e.U(caja((0.02, 0.59, 0), (0.06, 0.012, 0.015), 0.006), "negro")
    e.U(caja((0.02, 0.62, 0), (0.07, 0.01, 0.014), 0.006, R=rot(0, 0, 0.25)), "negro")
    e.U(cadena([(0.03, 0.56, 0), (0.12, 0.5, 0.03), (0.13, 0.3, 0.05), (0.1, 0.2, 0.08)], [0.012, 0.012, 0.012, 0.016]), "negro")
    e.P(losa(1, 0.22, 0.34), "metal")
    return e

def pesa_rusa():
    e = Escultura((-0.16, 0, -0.16), (0.16, 0.36, 0.16))
    e.mat("hierro", "#2a2b30", spec=0.6)
    e.U(esf((0, 0.13, 0), 0.13), "hierro")
    e.I(semiespacio(0.015), k=0.01)
    e.U(toro((0, 0.24, 0), 0.08, 0.022, R=rot(PI / 2)), "hierro", k=0.03)
    e.I(lambda p: _smax(p[:, 1] - 2, 0.0 - p[:, 1], 0))
    return e

def cerebro():
    e = Escultura((-0.18, 0, -0.2), (0.18, 0.28, 0.2))
    e.mat("rosa", "#f49ab0", spec=0.6, shin=50).mat("tronco", "#d97a90")
    e.U(eli((0, 0.15, 0), (0.15, 0.12, 0.18)), "rosa")
    e.U(eli((0, 0.09, -0.1), (0.1, 0.06, 0.07)), "rosa", k=0.04)                       # cerebelo
    e.D(caja((0, 0.24, 0), (0.004, 0.1, 0.2)), k=0.02)                               # cisura central
    e.X(lambda p: -0.007 * np.abs(np.sin(p[:, 0] * 60 + np.sin(p[:, 2] * 45) * 2.2 + np.sin(p[:, 1] * 40) * 1.6))
        * (p[:, 1] > 0.06))
    e.U(cono_r((0, 0.08, -0.03), (0, 0.0, -0.05), 0.03, 0.022), "tronco", k=0.02)
    return e

def fajo_billetes():
    e = Escultura((-0.1, 0, -0.05), (0.1, 0.05, 0.05))
    e.mat("billete", "#6fbf5a", spec=0.1).mat("faja", "#f4efe2")
    e.U(caja((0, 0.022, 0), (0.085, 0.022, 0.04), 0.003), "billete")
    e.X(lambda p: -0.0008 * np.abs(np.sin(p[:, 1] * 900)))
    e.P(losa(0, -0.012, 0.012), "faja")
    return e

def lingotes():
    e = Escultura((-0.3, 0, -0.2), (0.3, 0.2, 0.2))
    e.mat("oro", "#ffc93a", spec=1.0, shin=100)
    def lingote(c):
        f = caja(c, (0.08, 0.025, 0.04), 0.006)
        return lambda p: f(c + (p - c) * np.c_[1 + (p[:, 1] - c[1]) * 6, np.ones(len(p)), 1 + (p[:, 1] - c[1]) * 6])
    for i in range(3):
        for j in range(2): e.U(lingote(np.array([(i - 1) * 0.17, 0.025, (j - 0.5) * 0.09])), "oro")
    for i in range(2): e.U(lingote(np.array([(i - 0.5) * 0.17, 0.075, 0.0])), "oro")
    e.U(lingote(np.array([0.0, 0.125, 0.0])), "oro")
    return e

def cactus():
    e = Escultura((-0.3, 0, -0.22), (0.3, 0.95, 0.22))
    e.mat("verde", "#4f9a3e", spec=0.3).mat("maceta", "#c2643a", spec=0.2).mat("tierra", "#4a3423").mat("flor", "#ff5fa0")
    e.U(cono_r((0, 0.0, 0), (0, 0.24, 0), 0.15, 0.19), "maceta")
    e.D(cil((0, 0.26, 0), 0.165, 0.06), k=0.01, mat="tierra")
    e.U(cap((0, 0.2, 0), (0, 0.78, 0), 0.085), "verde", k=0.02)
    e.U(cadena([(0, 0.42, 0), (0.17, 0.44, 0), (0.18, 0.62, 0)], [0.05, 0.05, 0.05]), "verde", k=0.03)
    e.U(cadena([(0, 0.52, 0), (-0.15, 0.53, 0), (-0.16, 0.7, 0)], [0.045, 0.045, 0.045]), "verde", k=0.03)
    e.X(lambda p: -0.006 * np.abs(np.sin(np.arctan2(p[:, 2], p[:, 0] - np.where(p[:, 0] > 0.1, 0.18, np.where(p[:, 0] < -0.1, -0.16, 0))) * 5))
        * (p[:, 1] > 0.26))
    e.U(esf((0, 0.875, 0), 0.03), "flor", k=0.01)
    return e

def helado():
    e = Escultura((-0.1, 0, -0.1), (0.1, 0.36, 0.1))
    e.mat("barquillo", "#e0a85a", spec=0.2).mat("fresa", "#ff9ac0", spec=0.5).mat("vainilla", "#fff3d6", spec=0.5)
    e.mat("cereza", "#d01030", spec=1.0)
    e.U(cono_r((0, 0.01, 0), (0, 0.18, 0), 0.008, 0.06), "barquillo")
    e.X(lambda p: -0.002 * (np.abs(np.sin((p[:, 0] + p[:, 1]) * 120)) + np.abs(np.sin((p[:, 2] - p[:, 1]) * 120))) * (p[:, 1] < 0.18))
    e.U(esf((0, 0.21, 0), 0.065), "vainilla", k=0.01)
    e.U(esf((0, 0.29, 0), 0.055), "fresa", k=0.015)
    e.X(lambda p: 0.003 * ruido(p, 60) * (p[:, 1] > 0.18))
    e.U(esf((0, 0.35, 0), 0.016), "cereza")
    return e

def pollo_goma():
    e = Escultura((-0.12, 0, -0.35), (0.12, 0.3, 0.42))
    e.mat("amarillo", "#ffe05a", spec=0.6).mat("rojo", "#e0313d", spec=0.6).mat("naranja", "#ff8a1a").mat("ojos", "#15151a")
    e.U(eli((0, 0.08, -0.05), (0.075, 0.07, 0.2)), "amarillo")
    e.U(cadena([(0, 0.1, 0.12), (0, 0.13, 0.25), (0, 0.17, 0.32)], [0.035, 0.022, 0.025]), "amarillo", k=0.03)
    e.U(esf((0, 0.19, 0.34), 0.04), "amarillo", k=0.02)
    e.U(cono_r((0, 0.185, 0.37), (0, 0.17, 0.42), 0.015, 0.004), "naranja", k=0.005)
    for k in range(3): e.U(esf((0, 0.23 + 0.005 * k, 0.32 + k * 0.02), 0.014), "rojo", k=0.005)
    e.U(eli((0, 0.145, 0.36), (0.01, 0.018, 0.01)), "rojo")
    for s in (-1, 1):
        e.P(esf((s * 0.025, 0.205, 0.365), 0.009), "ojos")
        e.U(cadena([(s * 0.03, 0.03, -0.12), (s * 0.04, 0.01, -0.26), (s * 0.04, 0.01, -0.33)], [0.012, 0.01, 0.008]), "naranja", k=0.01)
        e.U(eli((s * 0.07, 0.09, -0.04), (0.02, 0.04, 0.1)), "amarillo", k=0.02)
    return e

def semaforo():
    e = Escultura((-0.15, 0, -0.15), (0.15, 2.4, 0.2))
    e.mat("cuerpo", "#2a2b30", spec=0.5).mat("rojo", "#ff2a2a", emis=0.9).mat("ambar", "#5a4a10").mat("verde", "#0f4a20")
    e.U(cil((0, 0.8, 0), 0.04, 1.6), "cuerpo")
    e.U(caja((0, 1.95, 0), (0.12, 0.33, 0.1), 0.04), "cuerpo")
    for y, m in ((2.15, "rojo"), (1.95, "ambar"), (1.75, "verde")):
        e.U(eli((0, y, 0.1), (0.07, 0.07, 0.025)), m)
        visera = lambda p, y=y: _smax(_smax(esf((0, y, 0.11), 0.09)(p), -esf((0, y, 0.11), 0.078)(p), 0),
                                      np.maximum(y - p[:, 1], 0.09 - p[:, 2]), 0)
        e.U(visera, "cuerpo")
    return e

def maleta():
    e = Escultura((-0.25, 0, -0.14), (0.25, 0.72, 0.14))
    e.mat("cuerpo", "#2f6fd6", spec=0.6).mat("negro", "#2a2b30").mat("metal", "#c9ced8", spec=1.0)
    e.U(caja((0, 0.33, 0), (0.22, 0.29, 0.11), 0.05), "cuerpo")
    e.X(lambda p: -0.004 * (np.abs(np.sin(p[:, 0] * 40)) > 0.95))
    e.P(losa(2, -0.005, 0.005), "negro")
    for s in (-1, 1):
        e.U(cil((s * 0.17, 0.025, -0.08), 0.025, 0.03, R=rot(0, 0, PI / 2)), "negro")
        e.U(cap((s * 0.07, 0.62, 0), (s * 0.07, 0.68, 0), 0.01), "metal")
    e.U(cap((-0.07, 0.68, 0), (0.07, 0.68, 0), 0.012), "metal")
    return e

def guitarra():
    e = Escultura((-0.2, 0, -0.08), (0.2, 1.0, 0.08))
    e.mat("madera", "#e0a060", spec=0.7).mat("mastil", "#6b4426").mat("boca", "#1d1208").mat("metal", "#c9ced8", spec=1.0)
    caja_ = lambda p: _smin(eli((0, 0.17, 0), (0.17, 0.17, 0.045))(p), eli((0, 0.38, 0), (0.12, 0.12, 0.045))(p), 0.06)
    e.U(caja_, "madera")
    e.D(cil((0, 0.33, 0.045), 0.045, 0.03, R=rot(PI / 2)), k=0.005, mat="boca")
    e.U(caja((0, 0.66, 0.02), (0.025, 0.24, 0.012), 0.008), "mastil")
    e.U(caja((0, 0.94, 0.015), (0.04, 0.07, 0.012), 0.01, R=rot(-0.2)), "mastil")
    e.U(caja((0, 0.12, 0.045), (0.05, 0.008, 0.008), 0.003), "mastil")
    for k in range(6):
        x = (k - 2.5) * 0.008
        e.U(cap((x, 0.12, 0.05), (x, 0.9, 0.036), 0.0015), "metal")
    return e

def banera():
    e = Escultura((-0.85, 0, -0.42), (0.85, 0.75, 0.42))
    e.mat("ceramica", "#f4f4f2", spec=0.9).mat("patas", "#f2c230", spec=1.0).mat("agua", "#7fd0ff", spec=1.0, emis=0.2)
    e.mat("espuma", "#ffffff")
    e.U(caja((0, 0.45, 0), (0.75, 0.26, 0.36), 0.25), "ceramica")
    e.I(semiespacio(0.62, arriba=False), k=0.02)
    e.D(caja((0, 0.6, 0), (0.69, 0.3, 0.3), 0.22), k=0.01)
    e.U(caja((0, 0.52, 0), (0.68, 0.01, 0.29), 0.2), "agua")
    rng = np.random.default_rng(2)
    for k in range(14):
        e.U(esf((rng.uniform(-0.5, 0.5), 0.54, rng.uniform(-0.2, 0.2)), rng.uniform(0.05, 0.1)), "espuma", k=0.03)
    for sx in (-1, 1):
        for sz in (-1, 1): e.U(cono_r((sx * 0.6, 0.22, sz * 0.24), (sx * 0.65, 0.03, sz * 0.28), 0.05, 0.04), "patas", k=0.01)
    return e

def calabaza():
    e = Escultura((-0.2, 0, -0.2), (0.2, 0.32, 0.2))
    e.mat("naranja", "#ff8a1a", spec=0.4).mat("tallo", "#5a7a2a")
    e.U(eli((0, 0.13, 0), (0.18, 0.13, 0.18)), "naranja")
    e.X(lambda p: -0.012 * np.abs(np.sin(np.arctan2(p[:, 2], p[:, 0]) * 4)) ** 0.5 + 0.004)
    e.U(cono_r((0, 0.24, 0), (0.02, 0.3, 0.01), 0.022, 0.015), "tallo", k=0.02)
    e.I(semiespacio(0.01))
    return e

def bolsa_dinero():
    e = Escultura((-0.22, 0, -0.22), (0.22, 0.45, 0.22))
    e.mat("saco", "#c9a46b", spec=0.1).mat("cuerda", "#7a5a32").mat("simbolo", "#2f8a3a")
    cuerpo = lambda p: eli((0, 0.15, 0), (0.2, 0.15, 0.19))(p * np.c_[1 - 0.5 * np.clip(p[:, 1] - 0.12, 0, 1), np.ones(len(p)),
                                                                     1 - 0.5 * np.clip(p[:, 1] - 0.12, 0, 1)])
    e.U(cuerpo, "saco")
    e.U(cono_r((0, 0.26, 0), (0, 0.33, 0), 0.07, 0.035), "saco", k=0.04)
    e.U(cono_r((0, 0.33, 0), (0, 0.42, 0), 0.035, 0.085), "saco", k=0.02)               # boca fruncida
    e.X(lambda p: 0.012 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 9) * np.clip((p[:, 1] - 0.34) * 12, 0, 1))
    e.U(toro((0, 0.33, 0), 0.04, 0.016), "cuerda", k=0.004)
    e.X(lambda p: 0.003 * ruido(p, 30))
    e.P(lambda p: np.maximum(np.sqrt(p[:, 0] ** 2 + (p[:, 1] - 0.15) ** 2) - 0.07, 0.05 - p[:, 2]), "simbolo")
    e.I(semiespacio(0.004))
    return e

def moai_cabeza():
    """Solo la cabeza asomando del suelo, como en la isla."""
    e = moai(False)
    e.I(semiespacio(0.85), k=0.02)
    return e

def caca():
    e = Escultura((-0.17, 0, -0.17), (0.17, 0.33, 0.17))
    e.mat("marron", "#7a4a26", spec=0.6, shin=60).mat("ojos", "#ffffff").mat("pupilas", "#15151a")
    pts = []; rs = []
    for i in range(40):
        t = i / 39; a = t * 2 * PI * 2.6
        r = 0.12 * (1 - t) + 0.01
        pts.append((r * math.cos(a), 0.05 + t * 0.22, r * math.sin(a))); rs.append(0.055 * (1 - t) + 0.02)
    e.U(cadena(pts, rs), "marron")
    e.U(cono_r(pts[-1], (0.0, 0.32, 0.0), 0.02, 0.006), "marron", k=0.02)
    for s_ in (-1, 1):
        e.U(esf((s_ * 0.045, 0.16, 0.12), 0.03), "ojos", k=0.0)
        e.P(esf((s_ * 0.045, 0.162, 0.148), 0.012), "pupilas")
    e.I(semiespacio(0.008))
    return e

def gafas_sol():
    e = Escultura((-0.16, 0, -0.16), (0.16, 0.08, 0.02))
    e.mat("negro", "#15151a", spec=1.0, shin=120)
    for s_ in (-1, 1):
        e.U(caja((s_ * 0.07, 0.035, 0), (0.06, 0.03, 0.006), 0.012), "negro")
        e.U(caja((s_ * 0.135, 0.06, -0.07), (0.004, 0.006, 0.075), 0.003), "negro")
    e.U(caja((0, 0.062, 0), (0.025, 0.006, 0.005), 0.003), "negro")
    e.U(caja((0, 0.068, 0), (0.135, 0.004, 0.006), 0.002), "negro")
    return e

def sombrero_copa():
    e = Escultura((-0.2, 0, -0.2), (0.2, 0.32, 0.2))
    e.mat("negro", "#1d1d22", spec=0.4).mat("cinta", "#c0303a", spec=0.5)
    e.U(cil((0, 0.008, 0), 0.19, 0.016, rr=0.007), "negro")
    e.U(cono_r((0, 0.01, 0), (0, 0.3, 0), 0.11, 0.12), "negro", k=0.01)
    e.I(semiespacio(0.3, arriba=False), k=0.01)
    e.P(losa(1, 0.03, 0.07), "cinta")
    return e

def bomba():
    e = Escultura((-0.2, 0, -0.2), (0.2, 0.52, 0.2))
    e.mat("negro", "#202128", spec=1.0, shin=90).mat("metal", "#8a8f99", spec=1.0).mat("mecha", "#c9a46b")
    e.mat("chispa", "#ffd23f", emis=1.0)
    e.U(esf((0, 0.18, 0), 0.18), "negro")
    e.U(cil((0.06, 0.35, 0), 0.05, 0.06, rr=0.01, R=rot(0, 0, -0.35)), "metal", k=0.01)
    e.U(cadena([(0.08, 0.38, 0), (0.12, 0.44, 0.0), (0.1, 0.49, 0.02)], [0.01, 0.009, 0.008]), "mecha")
    e.U(esf((0.1, 0.5, 0.02), 0.022), "chispa")
    return e

def tarta():
    e = Escultura((-0.25, 0, -0.25), (0.25, 0.5, 0.25))
    e.mat("bizcocho", "#f4d4a6", spec=0.3).mat("nata", "#fff8f0", spec=0.6).mat("fresa", "#e0313d", spec=0.9)
    e.mat("vela", "#7fd0ff", spec=0.5).mat("llama", "#ffb01f", emis=1.0).mat("plato", "#e8e8ec", spec=0.8)
    e.U(cil((0, 0.01, 0), 0.24, 0.02, rr=0.008), "plato")
    e.U(cil((0, 0.1, 0), 0.19, 0.16, rr=0.02), "bizcocho")
    e.U(cil((0, 0.23, 0), 0.14, 0.11, rr=0.02), "bizcocho", k=0.005)
    e.P(lambda p: np.maximum(np.abs(p[:, 1] - 0.16) - 0.02, 0.0) + 0.0 * p[:, 0] - 0.0001 + 0 * p[:, 0]
        + (p[:, 1] > 0.17) * 0 + (np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) < 0.15) * 1.0, "nata")
    e.U(lambda p: np.abs(p[:, 1] - 0.275 + 0.012 * np.maximum(np.sin(np.arctan2(p[:, 2], p[:, 0]) * 12), 0)
                         * (np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) > 0.12)) - 0.01
        + np.maximum(np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) - 0.145, 0) * 2, "nata", k=0.01)
    for k in range(8):
        a = k * 2 * PI / 8
        e.U(esf((0.165 * math.cos(a), 0.19, 0.165 * math.sin(a)), 0.02), "fresa", k=0.004)
    for k in range(3):
        a = k * 2 * PI / 3 + 0.3; c = (0.07 * math.cos(a), 0.0, 0.07 * math.sin(a))
        e.U(cil((c[0], 0.32, c[2]), 0.008, 0.09, rr=0.003), "vela")
        e.U(eli((c[0], 0.38, c[2]), (0.008, 0.016, 0.008)), "llama")
    return e

def espada():
    e = Escultura((-0.12, 0, -0.03), (0.12, 1.05, 0.03))
    e.mat("acero", "#d8dce4", spec=1.0, shin=120).mat("oro", "#f2c230", spec=1.0).mat("cuero", "#5a3418")
    hoja = caja((0, 0.55, 0), (0.035, 0.4, 0.006), 0.003)
    e.U(lambda p: hoja(p * np.c_[1 + np.clip((0.95 - p[:, 1]) * 0 + (p[:, 1] - 0.8) * 6, 0, 30), np.ones(len(p)), np.ones(len(p))])
        if False else hoja(np.c_[p[:, 0] / np.clip(1 - np.clip(0.15 - p[:, 1], 0, 1) * 6.5, 0.05, 1), p[:, 1], p[:, 2]]), "acero")
    e.U(caja((0, 0.96, 0), (0.11, 0.015, 0.018), 0.008), "oro")
    e.U(cil((0, 1.02, 0), 0.014, 0.09, rr=0.005), "cuero")
    e.U(esf((0, 1.075, 0), 0.025), "oro")
    return e

def espada_piedra():
    e = Escultura((-0.55, 0, -0.45), (0.55, 1.2, 0.45))
    e.mat("roca", "#8f877d", spec=0.1).mat("acero", "#d8dce4", spec=1.0, shin=120).mat("oro", "#f2c230", spec=1.0)
    e.mat("cuero", "#5a3418").mat("musgo", "#5f9a3e")
    e.U(eli((0, 0.15, 0), (0.5, 0.3, 0.4)), "roca")
    e.U(eli((0.15, 0.2, -0.1), (0.3, 0.3, 0.3)), "roca", k=0.1)
    e.X(lambda p: 0.02 * ruido(p, 7) + 0.006 * ruido(p, 23, 3))
    e.I(semiespacio(0.0))
    e.P(lambda p: 0.36 - p[:, 1] + 0.05 * ruido(p, 9, 4) + (p[:, 1] < 0.2) * 1.0, "musgo")
    e.U(caja((0, 0.55, 0), (0.035, 0.3, 0.006), 0.003), "acero")
    e.U(caja((0, 0.86, 0), (0.11, 0.015, 0.018), 0.008), "oro")
    e.U(cil((0, 0.92, 0), 0.014, 0.09, rr=0.005), "cuero")
    e.U(esf((0, 0.975, 0), 0.025), "oro")
    return e

def escudo():
    e = Escultura((-0.3, 0, -0.06), (0.3, 0.72, 0.06))
    e.mat("azul", "#2f5fb6", spec=0.6).mat("oro", "#f2c230", spec=1.0)
    forma = lambda p: _smax(caja((0, 0.45, 0), (0.27, 0.25, 0.03), 0.03)(p),
                            -1 * 0 + _smin(esf((0, 0.45, -1.2), 1.24)(p) * 0 + caja((0, 0.45, 0), (0.27, 0.25, 0.03))(p), 1e9, 0), 0)
    e.U(lambda p: _smin(caja((0, 0.48, 0), (0.27, 0.22, 0.03), 0.03)(p),
                        cono_r((0, 0.05, 0), (0, 0.3, 0), 0.02, 0.25)(p * np.c_[np.ones(len(p)), np.ones(len(p)), np.ones(len(p)) * 4]) / 1,
                        0.05), "azul")
    e.I(lambda p: np.abs(p[:, 2]) - 0.03 - 0.02 * (1 - (p[:, 0] / 0.3) ** 2))
    e.P(lambda p: np.minimum(np.abs(p[:, 0]), np.abs(p[:, 1] - 0.45)) - 0.03 + (p[:, 2] < 0) * 1.0, "oro")
    return e

def tortuga():
    e = Escultura((-0.3, 0, -0.4), (0.3, 0.32, 0.45))
    e.mat("caparazon", "#4f7a2e", spec=0.5).mat("piel", "#9ac25a", spec=0.3).mat("lineas", "#2f4a1c")
    e.mat("ojos", "#15151a").mat("brillo", "#ffffff", emis=0.6)
    e.U(lambda p: _smax(eli((0, 0.08, 0), (0.25, 0.2, 0.3))(p), 0.06 - p[:, 1], 0.03), "caparazon")
    e.U(eli((0, 0.07, 0), (0.26, 0.03, 0.31)), "piel", k=0.02)
    def placas(p):
        a = np.arctan2(p[:, 2], p[:, 0]); r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
        return 0.006 - np.minimum(np.abs(np.sin(a * 3)) * r, np.abs(r - 0.13)) + (p[:, 1] < 0.12) * 1.0
    e.P(placas, "lineas")
    e.U(cadena([(0, 0.1, 0.25), (0, 0.15, 0.36), (0, 0.17, 0.4)], [0.05, 0.045, 0.05]), "piel", k=0.03)
    e.U(esf((0, 0.18, 0.42), 0.065), "piel", k=0.02)
    for s_ in (-1, 1):
        e.P(esf((s_ * 0.035, 0.21, 0.475), 0.016), "ojos"); e.P(esf((s_ * 0.038, 0.216, 0.488), 0.005), "brillo")
        for z in (-0.17, 0.17):
            e.U(cono_r((s_ * 0.17, 0.06, z), (s_ * 0.24, 0.02, z * 1.2), 0.05, 0.045), "piel", k=0.02)
    e.U(cono_r((0, 0.07, -0.28), (0, 0.05, -0.36), 0.03, 0.008), "piel", k=0.02)
    e.I(semiespacio(0.0))
    return e

def caracol():
    e = Escultura((-0.12, 0, -0.25), (0.12, 0.3, 0.3))
    e.mat("concha", "#c9824a", spec=0.6).mat("espiral", "#7a4a26").mat("cuerpo", "#d6c27a", spec=0.7).mat("ojos", "#15151a")
    e.U(cadena([(0, 0.02, -0.2), (0, 0.03, 0.05), (0, 0.06, 0.18), (0, 0.14, 0.22)], [0.03, 0.045, 0.042, 0.035]), "cuerpo")
    for s_ in (-1, 1):
        e.U(cap((s_ * 0.015, 0.16, 0.22), (s_ * 0.035, 0.25, 0.24), 0.007), "cuerpo", k=0.01)
        e.U(esf((s_ * 0.035, 0.255, 0.24), 0.015), "ojos")
    e.U(lambda p: (lambda q: np.sqrt(q[:, 1] ** 2 + q[:, 2] ** 2) - 0.12)(p - np.array([0, 0.16, -0.05])) * 0
        + _smax(esf((0, 0.16, -0.05), 0.13)(p), np.abs(p[:, 0]) - 0.07, 0.04), "concha", k=0.02)
    e.P(lambda p: 0.006 - np.abs(np.sin(np.arctan2(p[:, 1] - 0.16, p[:, 2] + 0.05) + np.sqrt((p[:, 1] - 0.16) ** 2
                                                                                          + (p[:, 2] + 0.05) ** 2) * 45)) * 0.06
        + (np.abs(p[:, 0]) < 0.05) * 1.0, "espiral")
    return e

def conejo():
    e = Escultura((-0.16, 0, -0.2), (0.16, 0.62, 0.22))
    e.mat("pelo", "#f2ede4", spec=0.2).mat("rosa", "#ffadc2").mat("ojos", "#15151a").mat("brillo", "#ffffff", emis=0.6)
    e.U(eli((0, 0.14, -0.03), (0.12, 0.14, 0.15)), "pelo")
    e.U(esf((0, 0.3, 0.07), 0.095), "pelo", k=0.05)
    for s_ in (-1, 1):
        e.U(eli((s_ * 0.04, 0.46, 0.04), (0.03, 0.13, 0.018), rot(0.1, 0, s_ * 0.18)), "pelo", k=0.02)
        e.P(eli((s_ * 0.042, 0.47, 0.058), (0.017, 0.1, 0.01), rot(0.1, 0, s_ * 0.18)), "rosa")
        e.P(esf((s_ * 0.04, 0.32, 0.155), 0.015), "ojos"); e.P(esf((s_ * 0.043, 0.326, 0.166), 0.005), "brillo")
        e.U(eli((s_ * 0.06, 0.03, 0.09), (0.035, 0.03, 0.06)), "pelo", k=0.02)
    e.P(esf((0, 0.29, 0.165), 0.014), "rosa")
    e.U(esf((0, 0.12, -0.18), 0.045), "pelo", k=0.02)
    e.X(lambda p: 0.002 * ruido(p, 90))
    e.I(semiespacio(0.003))
    return e

def dado():
    e = Escultura((-0.12, 0, -0.12), (0.12, 0.24, 0.12))
    e.mat("blanco", "#f8f6f0", spec=0.9).mat("puntos", "#15151a")
    e.U(caja((0, 0.12, 0), (0.12, 0.12, 0.12), 0.025), "blanco")
    pos = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)],
           5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)], 6: [(-1, -1), (1, 1), (-1, 1), (1, -1), (-1, 0), (1, 0)]}
    caras = {1: (1, 1), 6: (1, -1), 2: (2, 1), 5: (2, -1), 3: (0, 1), 4: (0, -1)}
    for n, (ax, sg) in caras.items():
        for (u, v) in pos[n]:
            c = [0.0, 0.12, 0.0]; c[ax] += sg * 0.122
            o = [a for a in range(3) if a != ax]
            c[o[0]] += u * 0.055; c[o[1]] += v * 0.055
            e.D(esf(c, 0.02), k=0.004, mat="puntos")
    return e

def rey_ajedrez():
    e = Escultura((-0.13, 0, -0.13), (0.13, 0.62, 0.13))
    e.mat("negro", "#202128", spec=1.0, shin=100)
    prof = [(0.0, 0.0), (0.12, 0.0), (0.12, 0.03), (0.1, 0.05), (0.11, 0.07), (0.06, 0.12), (0.045, 0.35), (0.08, 0.38),
            (0.05, 0.4), (0.07, 0.48), (0.04, 0.5), (0.0, 0.5)]
    def torno_f(p):
        r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2); y = p[:, 1]
        ys = np.array([q[1] for q in prof]); rs = np.array([q[0] for q in prof])
        rr = np.interp(y, ys[1:-1], rs[1:-1])
        return np.maximum(r - rr, np.maximum(-y, y - 0.5)) * 0.8
    e.U(torno_f, "negro")
    e.U(caja((0, 0.56, 0), (0.014, 0.06, 0.014), 0.004), "negro", k=0.01)
    e.U(caja((0, 0.57, 0), (0.045, 0.014, 0.014), 0.004), "negro", k=0.01)
    return e

def roca_sisifo():
    e = Escultura((-0.8, 0, -0.8), (0.8, 1.5, 0.8))
    e.mat("roca", "#8a8076", spec=0.1)
    e.U(esf((0, 0.75, 0), 0.72), "roca")
    e.X(lambda p: 0.05 * ruido(p, 3.1) + 0.02 * ruido(p, 8, 2) + 0.006 * ruido(p, 25, 3))
    return e

def muro_ladrillos():
    e = Escultura((-1.1, 0, -0.15), (1.1, 1.6, 0.15))
    e.mat("ladrillo", "#b4553a", spec=0.15).mat("mortero", "#cfc6b8")
    e.U(caja((0, 0.75, 0), (1.0, 0.75, 0.1)), "mortero")
    rng = np.random.default_rng(5)
    for fila in range(10):
        off = 0.11 if fila % 2 else 0.0
        for col in range(-5, 6):
            x = col * 0.22 + off
            if abs(x) > 0.92: continue
            e.U(caja((x, 0.075 + fila * 0.15, 0.0), (0.1, 0.065, 0.11 + rng.uniform(-0.004, 0.006)), 0.012), "ladrillo")
    e.X(lambda p: 0.002 * ruido(p, 60))
    return e

def brote():
    e = Escultura((-0.16, 0, -0.16), (0.16, 0.42, 0.16))
    e.mat("tierra", "#4a3423").mat("tallo", "#5fae3e", spec=0.4).mat("hoja", "#7cd04a", spec=0.5)
    e.U(lambda p: _smax(eli((0, 0.0, 0), (0.15, 0.06, 0.15))(p), -p[:, 1], 0.01), "tierra")
    e.X(lambda p: 0.006 * ruido(p, 40) * (p[:, 1] < 0.07))
    e.U(cadena([(0, 0.04, 0), (0.01, 0.15, 0), (-0.01, 0.26, 0.01), (0, 0.3, 0)], [0.012, 0.01, 0.009, 0.008]), "tallo")
    for s_ in (-1, 1):
        e.U(eli((s_ * 0.06, 0.32, 0), (0.06, 0.012, 0.035), rot(0, 0, s_ * 0.35)), "hoja", k=0.01)
    return e

def ancla():
    e = Escultura((-0.3, 0, -0.04), (0.3, 0.8, 0.04))
    e.mat("hierro", "#3a3c44", spec=0.7)
    e.U(cap((0, 0.1, 0), (0, 0.66, 0), 0.028), "hierro")
    e.U(toro((0, 0.72, 0), 0.05, 0.016, R=rot(PI / 2)), "hierro", k=0.01)
    e.U(cap((-0.14, 0.58, 0), (0.14, 0.58, 0), 0.022), "hierro", k=0.01)
    e.U(lambda p: _smax(toro((0, 0.3, 0), 0.24, 0.026, R=rot(PI / 2))(p), p[:, 1] - 0.3, 0.01), "hierro", k=0.02)
    for s_ in (-1, 1):
        e.U(cono_r((s_ * 0.24, 0.3, 0), (s_ * 0.3, 0.38, 0), 0.04, 0.005), "hierro", k=0.01)
    return e

def antorcha():
    e = Escultura((-0.1, 0, -0.1), (0.1, 0.8, 0.1))
    e.mat("madera", "#6b4426").mat("trapo", "#c9a46b").mat("fuego", "#ff7a1a", emis=1.0).mat("nucleo", "#ffe066", emis=1.0)
    e.U(cono_r((0, 0.0, 0), (0, 0.5, 0), 0.02, 0.035), "madera")
    e.U(cil((0, 0.5, 0), 0.05, 0.08, rr=0.015), "trapo", k=0.01)
    e.U(cono_r((0, 0.55, 0), (0.0, 0.78, 0.0), 0.06, 0.004), "fuego", k=0.02)
    e.X(lambda p: 0.01 * np.sin(p[:, 1] * 50 + np.arctan2(p[:, 2], p[:, 0]) * 3) * (p[:, 1] > 0.56))
    e.P(lambda p: np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2) - 0.035 + (p[:, 1] - 0.6) * 0.15 + (p[:, 1] < 0.57) * 1.0, "nucleo")
    return e

def microfono():
    e = Escultura((-0.06, 0, -0.06), (0.06, 0.32, 0.06))
    e.mat("negro", "#202128", spec=0.8).mat("rejilla", "#b7bcc6", spec=1.0)
    e.U(cono_r((0, 0.0, 0), (0, 0.22, 0), 0.016, 0.028), "negro")
    e.U(esf((0, 0.26, 0), 0.05), "rejilla", k=0.01)
    e.X(lambda p: -0.0015 * (np.abs(np.sin(p[:, 0] * 260)) + np.abs(np.sin(p[:, 2] * 260))) * (p[:, 1] > 0.23))
    e.P(losa(1, 0.21, 0.225), "rejilla")
    return e

def zapatilla():
    e = Escultura((-0.07, 0, -0.16), (0.07, 0.16, 0.16))
    e.mat("tela", "#e0313d", spec=0.3).mat("suela", "#f4f4f4", spec=0.4).mat("cordones", "#ffffff").mat("forro", "#2a2b30")
    e.U(caja((0, 0.014, 0), (0.052, 0.014, 0.15), 0.012), "suela")
    e.U(eli((0, 0.035, 0.07), (0.05, 0.045, 0.085)), "tela", k=0.01)                 # puntera
    e.U(eli((0, 0.07, -0.06), (0.05, 0.075, 0.085)), "tela", k=0.05)                 # talón y tobillo
    e.D(eli((0, 0.15, -0.065), (0.036, 0.03, 0.055)), k=0.01, mat="forro")           # hueco del pie
    e.U(eli((0, 0.115, 0.0), (0.03, 0.015, 0.05), rot(-0.5)), "tela", k=0.02)        # lengüeta
    for k in range(4):
        z = 0.06 - k * 0.025; y = 0.075 + k * 0.012
        e.U(cap((-0.028, y, z), (0.028, y, z), 0.0045), "cordones")
    e.P(lambda p: np.abs(p[:, 1] - 0.026) - 0.009, "suela")
    e.P(lambda p: np.maximum(np.abs(p[:, 0]) - 0.06, -1) * 0 + np.abs(p[:, 1] - 0.06 - 0.25 * (p[:, 2] + 0.02)) - 0.008
        + (np.abs(p[:, 0]) < 0.045) * 1.0 + (p[:, 2] > 0.06) * 1.0, "cordones")
    e.I(semiespacio(0.0))
    return e

def yunque_toon():
    e = Escultura((-0.4, 0, -0.15), (0.45, 0.45, 0.15))
    e.mat("hierro", "#3a3c44", spec=0.8, shin=70)
    e.U(caja((0, 0.04, 0), (0.18, 0.04, 0.12), 0.015), "hierro")
    e.U(lambda p: caja((0, 0.17, 0), (0.08, 0.13, 0.06), 0.01)(p * np.c_[1 - (p[:, 1] - 0.17) * 2, np.ones(len(p)), np.ones(len(p))]),
        "hierro", k=0.04)
    e.U(caja((0.0, 0.36, 0), (0.22, 0.06, 0.1), 0.015), "hierro", k=0.04)
    e.U(cono_r((0.2, 0.37, 0), (0.42, 0.4, 0), 0.06, 0.008), "hierro", k=0.03)
    e.U(caja((-0.26, 0.38, 0), (0.06, 0.04, 0.08), 0.01), "hierro", k=0.02)
    return e

def megafono():
    e = Escultura((-0.1, 0, -0.25), (0.1, 0.2, 0.25))
    e.mat("blanco", "#f4f4f4", spec=0.6).mat("rojo", "#e0313d", spec=0.6).mat("negro", "#2a2b30")
    cono = cono_r((0, 0.1, -0.12), (0, 0.1, 0.18), 0.04, 0.1)
    e.U(lambda p: _smax(cono(p), -cono_r((0, 0.1, -0.08), (0, 0.1, 0.22), 0.025, 0.09)(p), 0.005), "blanco")
    e.P(lambda p: np.abs(p[:, 2] - 0.15) - 0.03, "rojo")
    e.U(cil((0, 0.1, -0.16), 0.045, 0.08, rr=0.01, R=rot(PI / 2)), "rojo", k=0.01)
    e.U(caja((0, 0.04, -0.11), (0.015, 0.04, 0.02), 0.008), "negro", k=0.01)
    return e

def calavera():
    e = Escultura((-0.12, 0, -0.14), (0.12, 0.24, 0.14))
    e.mat("hueso", "#efe6d0", spec=0.4).mat("hueco", "#2a2420")
    e.U(eli((0, 0.14, -0.01), (0.105, 0.1, 0.125)), "hueso")
    e.U(caja((0, 0.05, 0.06), (0.06, 0.04, 0.05), 0.025), "hueso", k=0.04)
    for s_ in (-1, 1):
        e.D(eli((s_ * 0.042, 0.12, 0.1), (0.032, 0.03, 0.03)), k=0.01, mat="hueco")
    e.D(cono_r((0, 0.07, 0.115), (0, 0.095, 0.11), 0.004, 0.014), k=0.004, mat="hueco")
    for k in range(-3, 4):
        e.D(caja((k * 0.016, 0.03, 0.11), (0.002, 0.018, 0.012)), mat="hueco")
    e.I(semiespacio(0.006))
    return e

def reloj_pared():
    e = Escultura((-0.2, 0, -0.04), (0.2, 0.4, 0.04))
    e.mat("marco", "#2a2b30", spec=0.8).mat("esfera", "#f8f6f0").mat("agujas", "#15151a").mat("rojo", "#e0313d")
    e.U(cil((0, 0.2, 0), 0.19, 0.05, rr=0.02, R=rot(PI / 2)), "marco")
    e.D(cil((0, 0.2, 0.03), 0.165, 0.03, R=rot(PI / 2)), k=0.004, mat="esfera")
    for k in range(12):
        a = k * PI / 6
        e.U(caja((0.14 * math.sin(a), 0.2 + 0.14 * math.cos(a), 0.012), (0.004, 0.012, 0.003), R=rot(0, 0, -a)), "agujas")
    e.U(caja((0.03, 0.235, 0.016), (0.006, 0.05, 0.003), R=rot(0, 0, -0.6)), "agujas")
    e.U(caja((-0.05, 0.2, 0.019), (0.004, 0.08, 0.003), R=rot(0, 0, 1.3)), "agujas")
    e.U(caja((0.0, 0.2, 0.022), (0.0015, 0.12, 0.002), R=rot(0, 0, 2.6)), "rojo")
    return e

def moai_tallado(etapa, n=5):
    """Etapas de tallado: 0 = bloque en bruto con marcas de cincel, n = moái terminado."""
    m = moai(False)
    if etapa >= n: return m
    t = etapa / n
    bloque = caja((0, 1.0, 0.0), (0.5, 1.0, 0.4), 0.08)
    e = Escultura(m.lo, m.hi); e.mats = dict(m.mats)
    forma = lambda p: (1 - t) * (bloque(p) + 0.03 * ruido(p, 6, 7) + 0.01 * ruido(p, 17, 8)) + t * m.eval(p)
    e.U(forma, "piedra")
    e.X(lambda p: -0.012 * (1 - t) * np.abs(ruido(p, 13, 9)) - 0.004 * (1 - t) * np.abs(ruido(p, 37, 11)))   # golpes
    return e

MODELOS = {
    "moai": moai, "moai_sombrero": moai_sombrero, "pato_goma": pato_goma, "retrete": retrete, "platano": platano,
    "cono_trafico": cono_trafico, "gnomo": gnomo, "flamenco": flamenco, "pina": pina, "donut": donut,
    "hamburguesa": hamburguesa, "huevo_frito": huevo_frito, "sandia": sandia, "tostadora": tostadora,
    "tele_antigua": tele_antigua, "sofa": sofa, "nevera": nevera, "pesa_tonelada": pesa_tonelada, "piano": piano,
    "extintor": extintor, "pesa_rusa": pesa_rusa, "cerebro": cerebro, "fajo_billetes": fajo_billetes,
    "lingotes": lingotes, "cactus": cactus, "moai_cabeza": moai_cabeza, "caca": caca, "gafas_sol": gafas_sol,
    "sombrero_copa": sombrero_copa, "bomba": bomba, "tarta": tarta, "espada": espada, "espada_piedra": espada_piedra,
    "escudo": escudo, "tortuga": tortuga, "caracol": caracol, "conejo": conejo, "dado": dado, "rey_ajedrez": rey_ajedrez,
    "roca_sisifo": roca_sisifo, "muro_ladrillos": muro_ladrillos, "brote": brote, "ancla": ancla, "antorcha": antorcha,
    "microfono": microfono, "zapatilla": zapatilla, "yunque_toon": yunque_toon, "megafono": megafono, "calavera": calavera,
    "reloj_pared": reloj_pared,
    **{f"moai_t{k}": (lambda k=k: moai_tallado(k)) for k in range(6)}, "helado": helado, "pollo_goma": pollo_goma, "semaforo": semaforo,
    "maleta": maleta, "guitarra": guitarra, "banera": banera, "calabaza": calabaza, "bolsa_dinero": bolsa_dinero,
}

def piezas(nombre, res=150):
    """{material: (malla (N,8) f4, color, opciones)} con caché en disco."""
    fn = MODELOS[nombre]
    src = inspect.getsource(fn) + inspect.getsource(Escultura) + str(res) + nombre
    if nombre.startswith("moai"): src += inspect.getsource(moai) + inspect.getsource(moai_tallado)
    hsh = hashlib.md5(src.encode()).hexdigest()[:10]
    path = os.path.join(CACHE, f"{nombre}_{hsh}.npz")
    e = fn()
    if os.path.exists(path):
        z = np.load(path); mallas = {k: z[k] for k in z.files}
    else:
        mallas = e.mallar(res); os.makedirs(CACHE, exist_ok=True); np.savez_compressed(path, **mallas)
    return {k: (m, e.mats.get(k, ("#cccccc", {}))[0], e.mats.get(k, ("#cccccc", {}))[1]) for k, m in mallas.items()}
