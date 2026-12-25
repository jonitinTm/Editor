"""Modelos 3D procedurales detallados, compartidos por todos los reels.

Rocas cinceladas, pinos, árboles de copa, arbustos, matas de hierba, montañas con nieve,
nubes esponjosas, acantilado con estratos, banderín, farol, carretilla y pico.
Todas devuelven mallas (N,8) float32 (posición, normal, uv) para Renderer.mesh().
"""
import math
import numpy as np

from estudio import _tris_to_mesh, _ico, _grid_surface, mesh_lathe, mesh_inst
from engine import T, Ry, S

PI = math.pi

# ------------------------------------------------------------ utilidades
class Ruido:
    """Ruido suave 3D: suma de ondas con direcciones y fases al azar (barato y orgánico)."""
    def __init__(self, seed, n=10, f0=1.0, gain=0.55, lac=1.9):
        rng = np.random.default_rng(seed)
        self.k = []; self.ph = []; self.a = []
        f, a = f0, 1.0
        for i in range(n):
            d = rng.normal(size=3); d /= np.linalg.norm(d)
            self.k.append(d * f); self.ph.append(rng.uniform(0, 2 * PI)); self.a.append(a)
            if i % 2 == 1: f *= lac; a *= gain
        self.k = np.array(self.k); self.ph = np.array(self.ph); self.a = np.array(self.a)
        self.norm = self.a.sum()

    def __call__(self, P):
        P = np.atleast_2d(P)
        return (np.sin(P @ self.k.T + self.ph) * self.a).sum(1) / self.norm

def transformar(mesh, M):
    m = mesh.copy()
    p = np.c_[m[:, :3], np.ones(len(m))] @ M.T
    m[:, :3] = p[:, :3]
    n = m[:, 3:6] @ np.linalg.inv(M[:3, :3])
    m[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return m

def unir(*ms):
    return np.concatenate(ms).astype("f4")

def _T(x, y, z):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M

def _S(x, y, z):
    return np.diag([x, y, z, 1.0])

def _Rz(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, :2] = (c, -s); M[1, :2] = (s, c); return M

def _Rx(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[1, 1:3] = (c, -s); M[2, 1:3] = (s, c); return M

def _Ry(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, 0] = c; M[0, 2] = s; M[2, 0] = -s; M[2, 2] = c; return M

def _blob(seed, sub=2, rough=0.18, freq=2.2):
    V, F = _ico(sub)
    n = Ruido(seed, 8, freq)
    V = V * (1 + rough * n(V))[:, None]
    return V, F

# ------------------------------------------------------------ rocas
def roca_cincelada(seed, sub=3, rough=0.2):
    """Roca natural de radio ~0.5: ruido suave + planos de corte (caras de fractura) + base plana."""
    rng = np.random.default_rng(seed)
    V, F = _ico(sub)
    n = Ruido(seed + 7, 10, 1.6)
    V = V * (1 + rough * n(V * 1.3))[:, None]
    V *= np.array([1.0, rng.uniform(0.6, 0.85), rng.uniform(0.8, 1.0)])
    for _ in range(rng.integers(3, 6)):                 # facetas de fractura
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        lim = rng.uniform(0.55, 0.8) * np.abs(V @ d).max()
        h = V @ d
        V = V - np.clip(h - lim, 0, None)[:, None] * d
    V[:, 1] = np.maximum(V[:, 1], V[:, 1].min() * 0.75)  # base apoyada
    return _tris_to_mesh(V * 0.5, F, flat=True)

# ------------------------------------------------------------ vegetación
def malla_pino(seed=0, capas=6):
    """Copa de pino (capas de faldas dentadas). El tronco va aparte: tronco_pino()."""
    rng = np.random.default_rng(seed)
    parts = []
    for i in range(capas):
        y0 = 0.9 + i * 0.62; r = 1.25 * (1 - i / (capas + 0.6)) + 0.15
        prof = [(0.05, 0), (r, 0.12), (r * 0.92, 0.2), (r * 0.45, 0.62), (0.0, 1.0)]
        m = mesh_lathe(prof, seg=16, flutes=8 + i % 3, fdepth=0.35, flat=True)
        parts.append(transformar(m, _T(0, y0, 0) @ _Ry(rng.uniform(0, 2 * PI)) @ _S(1, 0.85 + 0.1 * rng.random(), 1)))
    return unir(*parts)

def tronco_pino():
    return mesh_lathe([(0.17, 0), (0.15, 0.3), (0.12, 1.5), (0.06, 4.2), (0.0, 4.3)], seg=10, flat=True)

def copa_arbol(seed=0, n=8):
    """Copa de árbol frondoso: racimo de bultos irregulares."""
    rng = np.random.default_rng(seed)
    parts = []
    for i in range(n):
        ang = rng.uniform(0, 2 * PI); rr = rng.uniform(0.2, 0.75) if i else 0.0
        c = (math.cos(ang) * rr, rng.uniform(-0.1, 0.55) + (0.3 if i else 0.2), math.sin(ang) * rr)
        s = rng.uniform(0.55, 0.85) if i else 0.95
        V, F = _blob(seed * 31 + i, 2, 0.16)
        V = V * s + np.array(c)
        parts.append(_tris_to_mesh(V, F, flat=True))
    return unir(*parts)

def tronco_arbol(seed=0):
    """Tronco con raíces y tres ramas."""
    rng = np.random.default_rng(seed)
    base = mesh_lathe([(0.3, 0), (0.2, 0.12), (0.16, 0.4), (0.13, 1.6), (0.1, 2.1), (0.0, 2.15)], seg=10,
                      flutes=5, fdepth=0.25, flat=True)
    parts = [base]
    for i in range(3):
        a = i * 2 * PI / 3 + rng.uniform(-0.4, 0.4)
        rama = mesh_lathe([(0.07, 0), (0.05, 0.6), (0.0, 0.9)], seg=6, flat=True)
        parts.append(transformar(rama, _T(0, 1.4 + 0.2 * i, 0) @ _Ry(a) @ _Rx(0.8)))
    return unir(*parts)

def malla_arbusto(seed=0):
    rng = np.random.default_rng(seed)
    parts = []
    for i in range(5):
        V, F = _blob(seed * 13 + i, 1, 0.2)
        ang = rng.uniform(0, 2 * PI)
        V = V * rng.uniform(0.28, 0.42) + np.array([math.cos(ang) * 0.25, 0.25 + rng.uniform(0, 0.12), math.sin(ang) * 0.2])
        parts.append(_tris_to_mesh(V, F, flat=True))
    return unir(*parts)

def mata_hierba(seed=0, n=14):
    """Mata de hierba: hojas finas y curvas (de dos caras)."""
    rng = np.random.default_rng(seed)
    V = []; F = []
    for i in range(n):
        ang = rng.uniform(0, 2 * PI); h = rng.uniform(0.18, 0.38); w = rng.uniform(0.02, 0.035)
        lean = rng.uniform(0.1, 0.5)
        dx, dz = math.cos(ang), math.sin(ang); px, pz = -dz, dx
        ox, oz = rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08)
        b = len(V)
        pts = [(ox - px * w, 0, oz - pz * w), (ox + px * w, 0, oz + pz * w),
               (ox + dx * lean * h * 0.5 + px * w * 0.6, h * 0.55, oz + dz * lean * h * 0.5 + pz * w * 0.6),
               (ox + dx * lean * h * 0.5 - px * w * 0.6, h * 0.55, oz + dz * lean * h * 0.5 - pz * w * 0.6),
               (ox + dx * lean * h, h, oz + dz * lean * h)]
        V += pts
        F += [(b, b + 1, b + 2), (b, b + 2, b + 3), (b + 3, b + 2, b + 4)]
    return _tris_to_mesh(np.array(V), F, flat=True)

# ------------------------------------------------------------ paisaje
def _montana_V(seed, rings=26, seg=48):
    n = Ruido(seed, 12, 2.4); rid = Ruido(seed + 3, 6, 4.0)
    rng = np.random.default_rng(seed)
    pk = rng.uniform(0.85, 1.15)
    rs = [list() for _ in range(rings)]
    for j in range(rings):
        r = j / (rings - 1)
        for i in range(seg):
            a = 2 * PI * i / seg
            p = np.array([math.cos(a) * (1 - r), 0, math.sin(a) * (1 - r)])
            h = pk * (r ** 1.25)
            h += 0.12 * n(p * 1.5)[0] * (1 - abs(2 * r - 1)) + 0.1 * (1 - abs(rid(p * 2)[0])) * r * (1 - r) * 2
            rs[j].append((p[0], max(0.0, h), p[2]))
    return [np.array(x) for x in rs]

def montana(seed=0):
    rings = _montana_V(seed)
    return _grid_surface(rings, closed_top=True, flat=True)

def nieve(seed=0, cota=0.62):
    """Casquete de nieve: solo los triángulos altos de la misma montaña, un pelín por encima."""
    rings = _montana_V(seed)
    m = len(rings[0]); V = np.concatenate(rings); V[:, 1] += 0.008
    F = []
    for r in range(len(rings) - 1):
        for i in range(m):
            a = r * m + i; b = r * m + (i + 1) % m; c = (r + 1) * m + (i + 1) % m; d = (r + 1) * m + i
            for tri in ((a, b, c), (a, c, d)):
                if min(V[k][1] for k in tri) > cota + 0.04 * math.sin(i * 1.7 + r): F.append(tri)
    top = rings[-1].mean(0); V = np.vstack([V, top]); ti = len(V) - 1; base = (len(rings) - 1) * m
    F += [(base + i, base + (i + 1) % m, ti) for i in range(m)]
    return _tris_to_mesh(V, F, flat=True)

def nube(seed=0):
    """Nube esponjosa: bolas suaves de varios tamaños con la base plana."""
    rng = np.random.default_rng(seed)
    parts = []
    for i in range(9):
        x = rng.uniform(-1.0, 1.0); s = (0.55 - 0.3 * abs(x)) * rng.uniform(0.8, 1.25)
        V, F = _blob(seed * 7 + i, 2, 0.06)
        V = V * s + np.array([x, s * 0.35 + rng.uniform(0, 0.12), rng.uniform(-0.25, 0.25)])
        V[:, 1] = np.maximum(V[:, 1], 0.0)
        parts.append(_tris_to_mesh(V, F, flat=False))
    return unir(*parts)

def acantilado(seed, x0, x1, y0, y1, paso=0.28, amp=0.75):
    """Cara de roca vertical (mirando a +z): bultos grandes deformados, losas inclinadas, estratos
    irregulares y grietas. La función es global: trozos con los mismos parámetros encajan sin costuras."""
    n1 = Ruido(seed, 10, 0.55); n2 = Ruido(seed + 1, 10, 1.6); n3 = Ruido(seed + 2, 8, 5.0); w = Ruido(seed + 3, 6, 0.3)
    xs = np.arange(x0, x1 + 1e-6, paso); ys = np.arange(y0, y1 + 1e-6, paso)
    X, Y = np.meshgrid(xs, ys)
    jit = np.random.default_rng(seed).uniform(-0.32, 0.32, (2,) + X.shape) * paso    # malla irregular
    jit[:, :, 0] = 0; jit[:, :, -1] = 0; jit[:, 0, :] = 0; jit[:, -1, :] = 0
    P = np.c_[(X + jit[0]).ravel(), (Y + jit[1]).ravel(), np.zeros(X.size)]
    Wp = P + np.c_[1.5 * w(P), 1.2 * w(P + 9.0), np.zeros(len(P))]            # deformación del dominio
    z = amp * n1(Wp) + 0.22 * n2(Wp) + 0.035 * n3(P)
    z += 0.28 * (1 - np.abs(n2(Wp * 0.8 + 5))) ** 3                         # aristas afiladas (ruido de crestas)
    capa = Wp[:, 1] * 0.55 + 0.6 * n1(Wp * 0.7 + 3)                           # estratos torcidos
    fr = capa % 1.0
    z += 0.13 * np.where(fr < 0.7, fr / 0.7, (1 - fr) / 0.3 * 0.3 + 0.7) * (0.5 + 0.5 * n2(Wp * 0.5))
    g = np.sin(Wp[:, 0] * 0.9 + 0.8 * n1(Wp * 1.3))                         # grietas verticales
    z -= 0.22 * np.exp(-((g - 0.985) * 40) ** 2)
    V = np.c_[P[:, 0], P[:, 1], z - 0.55]
    nx = len(xs); F = []
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            a_ = j * nx + i; b_ = a_ + 1; c_ = a_ + nx + 1; d_ = a_ + nx
            F += [(a_, b_, c_), (a_, c_, d_)]
    return _tris_to_mesh(V, F, flat=True)

# ------------------------------------------------------------ objetos
def mastil():
    return unir(mesh_lathe([(0.05, 0), (0.04, 2.3), (0.0, 2.31)], seg=10),
                transformar(mesh_lathe([(0, -0.07), (0.06, -0.04), (0.075, 0), (0.06, 0.04), (0, 0.07)], seg=10),
                            _T(0, 2.36, 0)))

def banderin(fase=0.0):
    """Banderín triangular con ondas (fase 0..1 → se cachea por fase cuantizada)."""
    V = []; F = []
    nx, ny = 8, 4
    for j in range(ny + 1):
        for i in range(nx + 1):
            u = i / nx; v = j / ny
            h = 0.62 * (1 - u)
            V.append((u * 1.0, 0.31 - h / 2 + v * h, 0.09 * math.sin(u * 5 - fase * 2 * PI) * u))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; b = a + 1; c = a + nx + 2; d = a + nx + 1
            F += [(a, b, c), (a, c, d)]
    return _tris_to_mesh(np.array(V), F, flat=False)

def farol():
    """Farol de mina: base, armazón, tapa con asa. El cristal va aparte (farol_luz)."""
    base = mesh_lathe([(0.11, 0), (0.12, 0.03), (0.09, 0.05), (0.0, 0.051)], seg=8, flat=True)
    tapa = mesh_lathe([(0.1, 0.27), (0.12, 0.29), (0.06, 0.36), (0.02, 0.4), (0.0, 0.41)], seg=8, flat=True)
    barras = [transformar(mesh_lathe([(0.012, 0), (0.012, 0.22), (0, 0.221)], seg=5), _T(math.cos(a) * 0.09, 0.05, math.sin(a) * 0.09))
              for a in np.linspace(0, 2 * PI, 4, endpoint=False) + PI / 4]
    asa = [transformar(mesh_lathe([(0.01, 0), (0.01, 0.12), (0, 0.121)], seg=5), _T(0, 0.4, 0) @ _Rz(a)) for a in (-0.5, 0.5)]
    return unir(base, tapa, *barras, *asa)

def farol_luz():
    return mesh_lathe([(0.0, 0.05), (0.075, 0.07), (0.08, 0.16), (0.07, 0.26), (0.0, 0.27)], seg=10)

def carretilla():
    V = np.array([(-0.45, 0.0, -0.3), (0.45, 0.0, -0.3), (0.45, 0.0, 0.3), (-0.45, 0.0, 0.3),
                  (-0.7, 0.35, -0.42), (0.6, 0.35, -0.42), (0.6, 0.35, 0.42), (-0.7, 0.35, 0.42)])
    F = [(0, 2, 1), (0, 3, 2), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    caja_ = transformar(_tris_to_mesh(V, F, flat=True), _T(0, 0.38, 0))
    rueda = transformar(mesh_lathe([(0.0, -0.05), (0.2, -0.05), (0.24, -0.03), (0.24, 0.03), (0.2, 0.05), (0.0, 0.05)], seg=16, flat=True),
                        _T(0.7, 0.24, 0) @ _Rx(PI / 2))
    brazos = [transformar(mesh_lathe([(0.025, 0), (0.025, 1.45), (0, 1.46)], seg=6), _T(0.75, 0.24, s) @ _Rz(PI / 2 + 0.25))
              for s in (-0.26, 0.26)]
    patas = [transformar(mesh_lathe([(0.02, 0), (0.02, 0.38), (0, 0.39)], seg=5), _T(-0.4, 0, s)) for s in (-0.22, 0.22)]
    return unir(caja_, rueda, *brazos, *patas)

def pico_cabeza():
    """Cabeza curva del pico (barrido de una sección que se afina a lo largo de un arco)."""
    rings = []
    for i in range(15):
        u = i / 14; a = (u - 0.5) * 1.1
        c = np.array([math.sin(a) * 0.55, math.cos(a) * 0.55 - 0.55, 0])
        r = 0.035 * (1 - abs(2 * u - 1) ** 2 * 0.85) + 0.004
        tang = np.array([math.cos(a), -math.sin(a), 0]); nor = np.array([-tang[1], tang[0], 0])
        ring = [c + (nor * math.cos(b) + np.array([0, 0, 1]) * math.sin(b)) * r for b in np.linspace(0, 2 * PI, 8, endpoint=False)]
        rings.append(np.array(ring))
    return _grid_surface(rings, closed_top=True, flat=True)

# ------------------------------------------------------------ colocar en escena
import modelos_ext as _X

def _q(R, out, nombre, M, **kw):
    try:
        _X.poner(R, out, nombre, M, **kw); return True
    except Exception as e:      # sin el pack: vuelve a los modelos procedurales
        if not getattr(_q, "aviso", False): print("modelos externos no disponibles:", e); _q.aviso = True
        return False

def pino(R, out, x, y, z, s, seed=0, col="#2e5e34"):
    """Pino low-poly (Quaternius, CC0); s=1 ~ 3 m de alto."""
    if _q(R, out, "PineTree_%d" % (1 + seed % 5), T(x, y, z) @ Ry(seed * 1.3) @ S(s * 1.1, s * 1.1, s * 1.1), spec=0.05): return
    mesh_inst(R, out, ("pino", seed % 3), lambda: malla_pino(seed % 3), T(x, y, z) @ Ry(seed) @ S(s, s, s), col, (1.2, 2.5, 1.2),
              scl=(s,) * 3, spec=0.05)
    mesh_inst(R, out, "tronco_pino", MO_tronco(), T(x, y, z) @ S(s, s, s), "#5a3b24", (0.2, 2, 0.2), scl=(s,) * 3)

def MO_tronco():
    return tronco_pino

def arbol(R, out, x, y, z, s, seed=0):
    nm = ("CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "BirchTree_1", "BirchTree_2")[seed % 6]
    if _q(R, out, nm, T(x, y, z) @ Ry(seed * 1.7) @ S(s * 1.2, s * 1.2, s * 1.2), spec=0.05): return
    mesh_inst(R, out, ("copa", seed % 3), lambda: copa_arbol(seed % 3), T(x, y + 2.0 * s, z) @ Ry(seed) @ S(s, s, s),
              ("#4a8a3a", "#5c9a3e", "#3f7a34")[seed % 3], (1, 1, 1), scl=(s,) * 3, spec=0.05)
    mesh_inst(R, out, ("tronco", seed % 3), lambda: tronco_arbol(seed % 3), T(x, y, z) @ Ry(seed) @ S(s, s, s), "#6b4a2c",
              (0.3, 1, 0.3), scl=(s,) * 3)

def hierba(R, out, x, y, z, s=1.0, seed=0):
    """Mata de hierba realista (hojas finas y curvadas); cada 7.ª, flores de Quaternius."""
    if seed % 7 != 3:
        from terreno import mata
        return mata(R, out, x, y, z, s * 0.95, seed)
    nm = ("Grass", "Grass_2", "Grass_Short", "Grass", "Flowers", "Grass_Short")[seed % 6]
    if _q(R, out, nm, T(x, y, z) @ Ry(seed * 1.7) @ S(s * 0.7, s * 0.6, s * 0.7), spec=0.05): return
    mesh_inst(R, out, ("hierba", seed % 4), lambda: mata_hierba(seed % 4), T(x, y, z) @ Ry(seed * 1.7) @ S(s, s, s),
              ("#6fa84a", "#7cb552", "#5f9a40")[seed % 3], (0.2, 0.2, 0.2), scl=(s,) * 3, spec=0.05)

def arbusto(R, out, x, y, z, s=1.0, seed=0):
    nm = ("Bush_1", "Bush_2", "BushBerries_1", "Plant_1", "Bush_2", "BushBerries_2")[seed % 6]
    if _q(R, out, nm, T(x, y, z) @ Ry(seed * 1.3) @ S(s * 0.5, s * 0.5, s * 0.5), spec=0.05): return
    mesh_inst(R, out, ("arbusto", seed % 3), lambda: malla_arbusto(seed % 3), T(x, y, z) @ Ry(seed) @ S(s, s, s),
              ("#4f8a3a", "#5d9844", "#467d33")[seed % 3], (0.5, 0.5, 0.5), scl=(s,) * 3, spec=0.05)

def piedra(R, out, M, seed=0, musgo=False, tinte=None):
    """Roca low-poly (Quaternius); M incluye posición/escala (1 ~ 0.7 m). tinte: color de la piedra (el musgo se queda)."""
    nm = ("Rock_Moss_%d" % (1 + seed % 4)) if musgo else ("Rock_%d" % (1 + seed % 7))
    return _q(R, out, nm, M, spec=0.1, tinte=tinte)

def tronco_caido(R, out, M, musgo=True):
    return _q(R, out, "WoodLog_Moss" if musgo else "WoodLog", M, spec=0.05)

def tocon(R, out, M, musgo=True):
    return _q(R, out, "TreeStump_Moss" if musgo else "TreeStump", M, spec=0.05)

def prop(R, out, nombre, M, **kw):
    """Objetos escaneados de Poly Haven (CC0): picke_dirty_01, wooden_lantern_01, wooden_bucket_01,
    wooden_crate_01, barrel_03, wooden_ladder, rock_07... Se descargan la primera vez."""
    return _q(R, out, nombre, M, **kw)
