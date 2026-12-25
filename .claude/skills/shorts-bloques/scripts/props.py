"""Biblioteca de objetos 3D procedurales para los shorts (originales, sin archivos externos).

Cada objeto es una lista de piezas (malla, color, opciones) que se colocan con una sola matriz:

    from props import poner_obj, CATALOGO
    poner_obj(R, out, "cofre", T(x, 0, z) @ Ry(0.3) @ S(1.2, 1.2, 1.2))
    poner_obj(R, out, "trofeo", M, colores={"oro": "#ffd23f"})   # cambiar un color por su nombre

Unidades: metros, base en y=0 y centrado en x/z (un stickman mide ~1.8). `CATALOGO` lista todos con su categoría.
"""
import math
import numpy as np
from estudio import _tris_to_mesh, _ico, mesh_lathe
from modelos import transformar, unir, _T, _S, _Rx, _Ry, _Rz

PI = math.pi

# ---------------------------------------------------------------- primitivas
def caja(w, h, d, x=0.0, y=0.0, z=0.0):
    """Caja de caras planas con la base en y."""
    v = []
    for ax in range(3):
        for sg in (-1, 1):
            n = [0, 0, 0]; n[ax] = sg
            u, w_ = [(1, 2), (0, 2), (0, 1)][ax]
            c = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0.0, 0.0, 0.0]; p[ax] = 0.5 * sg; p[u] = 0.5 * a; p[w_] = 0.5 * b
                c.append(p + n + [(a + 1) / 2, (b + 1) / 2])
            order = (0, 1, 2, 0, 2, 3) if (sg > 0) == (ax != 1) else (0, 2, 1, 0, 3, 2)
            for i in order: v.append(c[i])
    m = np.array(v, "f4")
    return transformar(m, _T(x, y + h / 2, z) @ _S(w, h, d))

def cil(r, h, x=0.0, y=0.0, z=0.0, seg=20, r2=None, flat=False):
    r2 = r if r2 is None else r2
    m = mesh_lathe([(0.0, 0.0), (r, 0.0), (r2, h), (0.0, h)], seg=seg, flat=flat)
    return transformar(m, _T(x, y, z))

def cono(r, h, x=0.0, y=0.0, z=0.0, seg=20, flat=False):
    return transformar(mesh_lathe([(0.0, 0.0), (r, 0.0), (0.0, h)], seg=seg, flat=flat), _T(x, y, z))

def esfera(r, x=0.0, y=0.0, z=0.0, sub=2, sx=1.0, sy=1.0, sz=1.0, flat=False):
    V, F = _ico(sub)
    m = _tris_to_mesh(np.asarray(V, float), F, flat=flat)
    return transformar(m, _T(x, y, z) @ _S(r * sx, r * sy, r * sz))

def torno(prof, seg=24, flat=False, flutes=0, fdepth=0.0):
    return mesh_lathe(prof, seg=seg, flat=flat, flutes=flutes, fdepth=fdepth)

def toro(R_, r, seg=28, lado=10):
    V, F = [], []
    for i in range(seg):
        a = 2 * PI * i / seg
        for j in range(lado):
            b = 2 * PI * j / lado
            V.append(((R_ + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R_ + r * math.cos(b)) * math.sin(a)))
    for i in range(seg):
        for j in range(lado):
            a, b = i * lado + j, ((i + 1) % seg) * lado + j
            c, d = ((i + 1) % seg) * lado + (j + 1) % lado, i * lado + (j + 1) % lado
            F += [(a, d, c), (a, c, b)]
    return _tris_to_mesh(np.array(V), F, flat=False)

def prisma(puntos, h, y=0.0):
    """Extruye un polígono convexo (x, y) en z con grosor h, centrado en z."""
    n = len(puntos); V = []; F = []
    for z in (-h / 2, h / 2):
        for (px, py) in puntos: V.append((px, py + y, z))
    for i in range(1, n - 1):
        F.append((0, i + 1, i)); F.append((n, n + i, n + i + 1))
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j), (i, n + j, n + i)]
    return _tris_to_mesh(np.array(V), F, flat=True)

def estrella2d(r1, r2, h, puntas=5, y=0.0):
    V = [(0.0, y, -h / 2), (0.0, y, h / 2)]; F = []
    for k in range(puntas * 2):
        a = PI / 2 + k * PI / puntas; r = r1 if k % 2 == 0 else r2
        V += [(r * math.cos(a), y + r * math.sin(a), -h / 2), (r * math.cos(a), y + r * math.sin(a), h / 2)]
    n = puntas * 2
    for k in range(n):
        a0, a1 = 2 + 2 * k, 2 + 2 * ((k + 1) % n)
        F += [(0, a1, a0), (1, a0 + 1, a1 + 1), (a0, a1, a1 + 1), (a0, a1 + 1, a0 + 1)]
    return _tris_to_mesh(np.array(V), F, flat=True)

def M(m, *mats):
    A = np.eye(4)
    for x in mats: A = A @ x
    return transformar(m, A)

# ---------------------------------------------------------------- objetos
# cada función devuelve {"nombre_color": (malla, color_hex, opciones)}
MADERA, MADERA2, METAL, ORO, PIEDRA = "#8a5a32", "#6b4426", "#9aa0aa", "#f2c230", "#8d8a85"

def cofre():
    cuerpo = caja(1.0, 0.5, 0.62)
    tapa = unir(caja(1.0, 0.12, 0.62, y=0.5), M(cil(0.31, 1.0, seg=16), _T(-0.5, 0.62, 0), _Rz(-PI / 2), _S(1, 1, 1)))
    tapa = unir(caja(1.0, 0.1, 0.62, y=0.5), transformar(mesh_lathe([(0, 0), (0.31, 0), (0.31, 1.0), (0, 1.0)], seg=16),
                _T(-0.5, 0.6, 0) @ _Rz(-PI / 2) @ _S(1, 1, 1)))
    herr = unir(*[caja(0.08, 0.95, 0.66, x=x) for x in (-0.38, 0.38)], caja(0.16, 0.2, 0.05, y=0.38, z=0.32))
    return {"madera": (unir(cuerpo, tapa), MADERA, {}), "oro": (herr, ORO, dict(spec=0.9))}

def moneda():
    m = transformar(cil(0.15, 0.03, seg=28), _Rx(PI / 2) @ _T(0, 0, 0))
    m = transformar(m, _T(0, 0.15, 0.015))
    return {"oro": (m, ORO, dict(spec=1.0, emis=0.1))}

def monton_monedas():
    rng = np.random.default_rng(3); ps = []
    for k in range(40):
        a = rng.uniform(0, 2 * PI); r = rng.uniform(0, 0.55) ** 0.8
        y = max(0.0, 0.45 - r * 0.8) * rng.uniform(0.6, 1.0)
        ps.append(transformar(cil(0.12, 0.025, seg=16), _T(r * math.cos(a), y, r * math.sin(a)) @ _Rx(rng.uniform(-0.4, 0.4))
                              @ _Rz(rng.uniform(-0.4, 0.4))))
    ps.append(torno([(0, 0), (0.6, 0), (0.35, 0.22), (0.0, 0.4)], seg=20))
    return {"oro": (unir(*ps), ORO, dict(spec=1.0, emis=0.08))}

def gema():
    m = torno([(0, 0), (0.22, 0.28), (0.16, 0.38), (0, 0.4)], seg=8, flat=True)
    return {"gema": (m, "#3fd6ff", dict(spec=1.0, emis=0.35))}

def diamante():
    m = torno([(0, 0), (0.3, 0.32), (0.22, 0.42), (0, 0.42)], seg=10, flat=True)
    return {"gema": (m, "#c9f3ff", dict(spec=1.0, emis=0.3))}

def trofeo():
    copa = torno([(0, 0.5), (0.08, 0.5), (0.1, 0.56), (0.28, 0.7), (0.32, 0.95), (0.3, 0.98), (0.26, 0.98), (0.24, 0.74),
                  (0.0, 0.72)], seg=28)
    pie = torno([(0, 0), (0.22, 0), (0.22, 0.06), (0.12, 0.1), (0.05, 0.16), (0.05, 0.5), (0, 0.5)], seg=24)
    asas = unir(transformar(toro(0.11, 0.025), _T(-0.33, 0.8, 0) @ _Rx(PI / 2)), transformar(toro(0.11, 0.025), _T(0.33, 0.8, 0) @ _Rx(PI / 2)))
    base = caja(0.4, 0.18, 0.4, y=-0.18)
    return {"oro": (transformar(unir(copa, pie, asas), _T(0, 0.18, 0)), ORO, dict(spec=1.0)),
            "base": (transformar(base, _T(0, 0.18, 0)), "#3a2a20", {})}

def medalla():
    disco = transformar(cil(0.16, 0.035, seg=28), _T(0, 0.16, -0.017) @ _Rx(PI / 2))
    disco = transformar(cil(0.16, 0.035, seg=28), _Rx(PI / 2)); disco = transformar(disco, _T(0, 0.16, 0.017))
    cinta = unir(prisma([(-0.12, 0.3), (-0.02, 0.3), (0.06, 0.75), (-0.04, 0.75)], 0.01),
                 prisma([(0.02, 0.3), (0.12, 0.3), (0.04, 0.75), (-0.06, 0.75)], 0.01))
    return {"oro": (disco, ORO, dict(spec=1.0)), "cinta": (cinta, "#e0313d", {}),
            "estrella": (estrella2d(0.09, 0.04, 0.05, y=0.16), "#fff3b0", dict(spec=1.0))}

def corona():
    aro = torno([(0.28, 0), (0.3, 0), (0.3, 0.14), (0.28, 0.14)], seg=32)
    picos = unir(*[transformar(cono(0.07, 0.22, seg=4, flat=True), _T(0.29 * math.cos(a), 0.12, 0.29 * math.sin(a)))
                   for a in np.linspace(0, 2 * PI, 8, endpoint=False)])
    bolas = unir(*[esfera(0.035, 0.29 * math.cos(a), 0.36, 0.29 * math.sin(a), sub=1) for a in np.linspace(0, 2 * PI, 8, endpoint=False)])
    joyas = unir(*[esfera(0.04, 0.31 * math.cos(a), 0.07, 0.31 * math.sin(a), sub=1) for a in np.linspace(0, 2 * PI, 4, endpoint=False)])
    return {"oro": (unir(aro, picos, bolas), ORO, dict(spec=1.0)), "joyas": (joyas, "#e0313d", dict(spec=1.0, emis=0.2))}

def escalera_mano():
    lados = unir(caja(0.06, 3.0, 0.06, x=-0.25), caja(0.06, 3.0, 0.06, x=0.25))
    pel = unir(*[caja(0.5, 0.04, 0.05, y=0.3 + k * 0.32) for k in range(9)])
    return {"madera": (unir(lados, pel), MADERA, {})}

def valla():
    postes = unir(*[unir(caja(0.1, 1.0, 0.1, x=x), transformar(cono(0.075, 0.12, seg=4, flat=True), _T(x, 1.0, 0) @ _Ry(PI / 4)))
                    for x in (-1.0, 0.0, 1.0)])
    tablas = unir(caja(2.2, 0.12, 0.05, y=0.35, z=0.07), caja(2.2, 0.12, 0.05, y=0.7, z=0.07))
    return {"madera": (unir(postes, tablas), "#a57449", {})}

def cartel():
    poste = caja(0.1, 1.6, 0.1)
    tabla = caja(1.1, 0.5, 0.06, y=1.15, z=0.08)
    return {"poste": (poste, MADERA2, {}), "tabla": (tabla, "#c99a62", {})}

def flecha_cartel():
    poste = caja(0.1, 1.7, 0.1)
    fl = prisma([(-0.5, -0.15), (0.35, -0.15), (0.6, 0.0), (0.35, 0.15), (-0.5, 0.15)], 0.06, y=1.45)
    return {"poste": (poste, MADERA2, {}), "tabla": (transformar(fl, _T(0.25, 0, 0.08)), "#c99a62", {})}

def hoguera():
    ps = []
    for k in range(5):
        a = k * 2 * PI / 5
        ps.append(transformar(cil(0.06, 0.8, seg=8), _T(0.3 * math.cos(a), 0.05, 0.3 * math.sin(a)) @ _Ry(-a) @ _Rz(0.9)
                              @ _T(0, -0.1, 0)))
    piedras = unir(*[esfera(0.11, 0.5 * math.cos(a), 0.05, 0.5 * math.sin(a), sub=1, sy=0.7, flat=True)
                     for a in np.linspace(0, 2 * PI, 10, endpoint=False)])
    llama = unir(transformar(torno([(0, 0), (0.22, 0.12), (0.18, 0.35), (0, 0.75)], seg=10), _T(0, 0.08, 0)),
                 transformar(torno([(0, 0), (0.12, 0.1), (0.08, 0.3), (0, 0.5)], seg=8), _T(0.12, 0.1, 0.05)))
    nucleo = transformar(torno([(0, 0), (0.12, 0.1), (0.08, 0.25), (0, 0.45)], seg=8), _T(0, 0.08, 0))
    return {"madera": (unir(*ps), MADERA2, {}), "piedra": (piedras, PIEDRA, {}),
            "llama": (llama, "#ff7a1a", dict(emis=1.0)), "nucleo": (nucleo, "#ffe066", dict(emis=1.0))}

def tienda():
    lona = prisma([(-1.0, 0.0), (1.0, 0.0), (0.0, 1.4)], 2.0)
    puerta = transformar(prisma([(-0.4, 0.0), (0.4, 0.0), (0.0, 0.85)], 0.02), _T(0, 0, 1.005))
    return {"lona": (transformar(lona, _Ry(0)), "#e3893b", {}), "puerta": (puerta, "#5a2e12", {})}

def cabana():
    muros = caja(2.4, 1.8, 2.0)
    techo = transformar(prisma([(-1.5, 1.75), (1.5, 1.75), (0.0, 2.9)], 2.4), _T(0, 0, 0))
    puerta = caja(0.6, 1.1, 0.06, z=1.0)
    ventana = unir(caja(0.5, 0.45, 0.06, x=0.75, y=0.85, z=1.0), caja(0.5, 0.45, 0.06, x=-0.75, y=0.85, z=1.0))
    chim = caja(0.3, 1.0, 0.3, x=0.7, y=2.1, z=-0.4)
    return {"muros": (muros, "#b9824e", {}), "techo": (techo, "#9c3b2c", {}), "puerta": (puerta, "#5a3418", {}),
            "ventana": (ventana, "#ffd27a", dict(emis=0.6)), "chimenea": (chim, "#7d7570", {})}

def banco():
    patas = unir(*[caja(0.08, 0.45, 0.4, x=x) for x in (-0.65, 0.65)])
    asiento = unir(*[caja(1.6, 0.05, 0.12, y=0.45, z=z) for z in (-0.14, 0.0, 0.14)])
    resp = unir(*[caja(1.6, 0.1, 0.04, y=y, z=-0.2) for y in (0.65, 0.85)], *[caja(0.06, 0.5, 0.05, x=x, y=0.45, z=-0.22) for x in (-0.65, 0.65)])
    return {"madera": (unir(asiento, resp), "#a57449", {}), "hierro": (patas, "#2e2f35", dict(spec=0.6))}

def farola():
    poste = unir(cil(0.12, 0.3, seg=12), cil(0.05, 3.0, seg=12, y=0.3), transformar(toro(0.25, 0.03), _T(0.25, 3.3, 0) @ _Rx(PI / 2)))
    cabeza = unir(caja(0.32, 0.06, 0.32, x=0.5, y=3.05), transformar(cono(0.24, 0.2, seg=4, flat=True), _T(0.5, 3.1, 0) @ _Ry(PI / 4)))
    luz = caja(0.22, 0.3, 0.22, x=0.5, y=2.75)
    return {"hierro": (unir(poste, cabeza), "#2e2f35", dict(spec=0.6)), "luz": (luz, "#ffe3a0", dict(emis=1.0))}

def barril():
    cuerpo = torno([(0, 0), (0.3, 0), (0.36, 0.25), (0.38, 0.45), (0.36, 0.65), (0.3, 0.9), (0, 0.9)], seg=20, flutes=14, fdepth=0.03)
    aros = unir(*[transformar(toro(r, 0.015, lado=6), _T(0, y, 0)) for r, y in ((0.31, 0.06), (0.375, 0.3), (0.375, 0.6), (0.31, 0.84))])
    return {"madera": (cuerpo, "#9a6236", {}), "hierro": (aros, "#3b3d44", dict(spec=0.6))}

def caja_madera():
    c = caja(0.8, 0.8, 0.8)
    list_ = unir(*[caja(0.86, 0.1, 0.86, y=y) for y in (0.0, 0.7)], *[caja(0.1, 0.8, 0.86, x=x) for x in (-0.38, 0.38)])
    return {"tablas": (c, "#c08a52", {}), "listones": (list_, "#8a5a32", {})}

def mancuerna():
    barra = transformar(cil(0.03, 0.5, seg=12), _T(-0.25, 0.12, 0) @ _Rz(-PI / 2))
    discos = unir(*[transformar(cil(0.12, 0.08, seg=20), _T(x, 0.12, 0) @ _Rz(-PI / 2)) for x in (-0.24, 0.16)])
    return {"metal": (barra, METAL, dict(spec=0.9)), "disco": (discos, "#2a2b30", dict(spec=0.5))}

def barra_pesas():
    barra = transformar(cil(0.025, 1.9, seg=12), _T(-0.95, 0.24, 0) @ _Rz(-PI / 2))
    discos = unir(*[transformar(cil(0.23, 0.07, seg=24), _T(x, 0.24, 0) @ _Rz(-PI / 2)) for x in (-0.75, -0.66, 0.59, 0.68)])
    return {"metal": (barra, METAL, dict(spec=0.9)), "disco": (discos, "#e0313d", dict(spec=0.4))}

def libro(col="#2f6fd6"):
    tapas = caja(0.32, 0.06, 0.44)
    hojas = caja(0.3, 0.045, 0.42, x=0.012, y=0.008)
    return {"tapa": (tapas, col, {}), "hojas": (hojas, "#f4efe2", {})}

def pila_libros():
    cols = ["#2f6fd6", "#e0313d", "#2fa36b", "#f2c230", "#8a4fd6"]; ps = {}
    for k, c in enumerate(cols):
        a = (k * 0.37) % 0.6 - 0.3
        ps["tapa%d" % k] = (transformar(caja(0.34, 0.07, 0.46), _T(0, k * 0.075, 0) @ _Ry(a)), c, {})
        ps["hojas%d" % k] = (transformar(caja(0.32, 0.055, 0.44, x=0.012, y=0.008), _T(0, k * 0.075, 0) @ _Ry(a)), "#f4efe2", {})
    return ps

def reloj_arena():
    marco = unir(cil(0.2, 0.05, seg=6, flat=True), cil(0.2, 0.05, seg=6, flat=True, y=0.65),
                 *[cil(0.02, 0.6, 0.15 * math.cos(a), 0.05, 0.15 * math.sin(a), seg=6) for a in (0, 2.09, 4.19)])
    vidrio = torno([(0, 0.05), (0.13, 0.08), (0.13, 0.2), (0.02, 0.35), (0.13, 0.5), (0.13, 0.62), (0, 0.65)], seg=20)
    arena = torno([(0, 0.06), (0.12, 0.08), (0.1, 0.16), (0, 0.24)], seg=16)
    return {"madera": (marco, MADERA, {}), "vidrio": (vidrio, "#cfefff", dict(spec=1.0, emis=0.15)),
            "arena": (arena, "#f2c26a", dict(emis=0.15))}

def llave():
    aro = transformar(toro(0.09, 0.025), _T(0, 0.12, 0) @ _Rx(PI / 2))
    cana = transformar(caja(0.04, 0.04, 0.32), _T(0, 0.12, 0.25))
    dientes = unir(caja(0.04, 0.08, 0.04, y=0.04, z=0.36), caja(0.04, 0.06, 0.04, y=0.06, z=0.28))
    return {"oro": (unir(aro, cana, dientes), ORO, dict(spec=1.0))}

def puerta():
    marco = unir(caja(0.12, 2.2, 0.2, x=-0.6), caja(0.12, 2.2, 0.2, x=0.6), caja(1.32, 0.14, 0.2, y=2.2))
    hoja = caja(1.08, 2.18, 0.08)
    pomo = esfera(0.045, 0.4, 1.05, 0.07, sub=1)
    return {"marco": (marco, "#6b4426", {}), "hoja": (hoja, "#a5683a", {}), "pomo": (pomo, ORO, dict(spec=1.0))}

def podio():
    p = {"oro": (caja(1.0, 0.9, 1.0), "#f2c230", dict(spec=0.4)),
         "plata": (caja(1.0, 0.6, 1.0, x=-1.0), "#c9ced8", dict(spec=0.4)),
         "bronce": (caja(1.0, 0.4, 1.0, x=1.0), "#c9824a", dict(spec=0.4))}
    return p

def escalones(n=6):
    return {"piedra": (unir(*[caja(1.4, 0.3 * (k + 1), 0.5, z=-k * 0.5) for k in range(n)]), "#bdb6aa", {})}

def cohete():
    cuerpo = torno([(0, 0), (0.25, 0), (0.3, 0.3), (0.3, 1.2), (0.22, 1.6), (0.0, 1.95)], seg=24)
    ventana = transformar(cil(0.1, 0.04, seg=20), _T(0, 1.15, 0.29) @ _Rx(PI / 2))
    aletas = unir(*[transformar(prisma([(0.2, 0.0), (0.55, -0.05), (0.5, 0.35), (0.2, 0.6)], 0.05), _Ry(a)) for a in (0, 2.09, 4.19)])
    llama = transformar(torno([(0, 0), (0.2, -0.05), (0, -0.6)], seg=12), _T(0, 0.02, 0))
    return {"cuerpo": (cuerpo, "#f2f2f5", dict(spec=0.7)), "aletas": (aletas, "#e0313d", {}),
            "ventana": (ventana, "#3fb6ff", dict(spec=1.0, emis=0.3)), "llama": (transformar(llama, _T(0, 0.6, 0)), "#ffa21a", dict(emis=1.0))}

def bombilla():
    vidrio = torno([(0, 0.2), (0.08, 0.22), (0.18, 0.38), (0.2, 0.5), (0.15, 0.62), (0, 0.66)], seg=24)
    rosca = torno([(0, 0), (0.08, 0), (0.09, 0.05), (0.08, 0.1), (0.09, 0.15), (0.08, 0.2), (0, 0.2)], seg=16)
    return {"vidrio": (vidrio, "#fff3a0", dict(emis=1.0)), "rosca": (rosca, METAL, dict(spec=0.9))}

def mesa():
    tabla = caja(1.4, 0.06, 0.8, y=0.72)
    patas = unir(*[caja(0.07, 0.72, 0.07, x=x, z=z) for x in (-0.62, 0.62) for z in (-0.32, 0.32)])
    return {"madera": (unir(tabla, patas), "#a57449", {})}

def silla():
    asiento = caja(0.45, 0.05, 0.45, y=0.45)
    patas = unir(*[caja(0.05, 0.45, 0.05, x=x, z=z) for x in (-0.19, 0.19) for z in (-0.19, 0.19)])
    resp = unir(caja(0.45, 0.4, 0.04, y=0.6, z=-0.21), *[caja(0.05, 0.2, 0.05, x=x, y=0.45, z=-0.21) for x in (-0.19, 0.19)])
    return {"madera": (unir(asiento, patas, resp), "#8a5a32", {})}

def portatil():
    base = caja(0.36, 0.02, 0.25)
    pant = transformar(caja(0.36, 0.24, 0.012), _T(0, 0.02, -0.125) @ _Rx(-0.25))
    luz = transformar(caja(0.32, 0.2, 0.004), _T(0, 0.04, -0.115) @ _Rx(-0.25))
    return {"carcasa": (unir(base, pant), "#b7bcc6", dict(spec=0.8)), "pantalla": (luz, "#7fd0ff", dict(emis=0.8))}

def telefono():
    c = caja(0.08, 0.16, 0.01)
    p = caja(0.07, 0.14, 0.002, y=0.01, z=0.006)
    return {"carcasa": (c, "#1d1e22", dict(spec=0.8)), "pantalla": (p, "#7fd0ff", dict(emis=0.9))}

def taza():
    c = torno([(0, 0), (0.06, 0), (0.065, 0.12), (0.058, 0.12), (0.052, 0.012), (0, 0.012)], seg=20)
    asa = transformar(toro(0.035, 0.01), _T(0.07, 0.065, 0) @ _Rx(PI / 2))
    return {"ceramica": (unir(c, asa), "#f4efe2", dict(spec=0.6))}

def pala():
    mango = cil(0.025, 1.0, y=0.25, seg=8)
    hoja = transformar(prisma([(-0.12, 0.0), (0.12, 0.0), (0.13, 0.22), (0.0, 0.3), (-0.13, 0.22)], 0.02), _T(0, 0.0, 0))
    puno = caja(0.14, 0.03, 0.03, y=1.25)
    return {"madera": (unir(mango, puno), MADERA, {}), "metal": (transformar(hoja, _T(0, -0.02, 0)), METAL, dict(spec=0.8))}

def martillo():
    mango = cil(0.025, 0.4, seg=8)
    cabeza = caja(0.2, 0.07, 0.07, y=0.38)
    return {"madera": (mango, MADERA, {}), "metal": (cabeza, METAL, dict(spec=0.8))}

def yunque():
    base = torno([(0, 0), (0.25, 0), (0.18, 0.12), (0.1, 0.3), (0, 0.3)], seg=4, flat=True)
    top = unir(caja(0.5, 0.15, 0.22, y=0.3), transformar(prisma([(0.25, 0.0), (0.5, 0.1), (0.25, 0.15)], 0.16), _T(0, 0.3, 0)))
    return {"hierro": (unir(transformar(base, _Ry(PI / 4)), top), "#3b3d44", dict(spec=0.7))}

def diana():
    ps = {}
    for k, (r, c) in enumerate(((0.5, "#f4efe2"), (0.4, "#e0313d"), (0.3, "#f4efe2"), (0.2, "#e0313d"), (0.1, "#f2c230"))):
        ps["aro%d" % k] = (transformar(cil(r, 0.04, seg=32), _T(0, 0.55, 0.04 * k) @ _Rx(PI / 2)), c, {})
    ps["pata"] = (unir(caja(0.06, 0.6, 0.06, x=-0.25, z=-0.1), caja(0.06, 0.6, 0.06, x=0.25, z=-0.1)), MADERA, {})
    return ps

def bandera_meta():
    postes = unir(cil(0.04, 2.6, x=-1.4, seg=10), cil(0.04, 2.6, x=1.4, seg=10))
    tela = caja(2.8, 0.5, 0.02, y=2.1)
    cuad = unir(*[caja(0.35, 0.25, 0.024, x=-1.225 + i * 0.35, y=2.1 + 0.25 * ((i + j) % 2), z=0) for i in range(8) for j in range(1)])
    return {"poste": (postes, METAL, dict(spec=0.7)), "blanco": (tela, "#f4f4f4", {}), "negro": (cuad, "#1d1e22", {})}

def cubo_agua():
    c = torno([(0, 0), (0.14, 0), (0.18, 0.3), (0.17, 0.3), (0.13, 0.015), (0, 0.015)], seg=20)
    asa = transformar(toro(0.17, 0.008, lado=6), _T(0, 0.3, 0) @ _Rz(PI / 2) @ _S(1, 1, 1))
    return {"metal": (unir(c), "#8a8f99", dict(spec=0.7)), "asa": (asa, "#3b3d44", {})}

def balon():
    return {"cuero": (esfera(0.12, y=0.12, sub=2, flat=True), "#f4f4f4", dict(spec=0.4))}

def despertador():
    cuerpo = transformar(cil(0.12, 0.08, seg=24), _T(0, 0.14, -0.04) @ _Rx(PI / 2))
    esfera_ = transformar(cil(0.1, 0.01, seg=24), _T(0, 0.14, 0.04) @ _Rx(PI / 2))
    camp = unir(esfera(0.05, -0.08, 0.27, 0, sub=1, sy=0.7), esfera(0.05, 0.08, 0.27, 0, sub=1, sy=0.7))
    patas = unir(cil(0.015, 0.05, x=-0.07, seg=6), cil(0.015, 0.05, x=0.07, seg=6))
    agujas = unir(caja(0.012, 0.07, 0.006, y=0.14, z=0.05), caja(0.05, 0.012, 0.006, x=0.02, y=0.14, z=0.05))
    return {"metal": (unir(cuerpo, camp, patas), "#e0313d", dict(spec=0.8)), "esfera": (esfera_, "#f4efe2", {}),
            "agujas": (agujas, "#1d1e22", {})}

def cama():
    base = caja(1.0, 0.35, 2.0)
    colchon = caja(0.95, 0.18, 1.9, y=0.35)
    almohada = caja(0.6, 0.12, 0.3, y=0.53, z=-0.75)
    cabecero = caja(1.0, 0.9, 0.08, z=-1.0)
    manta = caja(0.98, 0.06, 1.2, y=0.5, z=0.35)
    return {"madera": (unir(base, cabecero), "#8a5a32", {}), "colchon": (unir(colchon, almohada), "#f4efe2", {}),
            "manta": (manta, "#3f6fd6", {})}

def corazon():
    V = []
    pts = [(16 * math.sin(t) ** 3 / 16 * 0.3, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16 * 0.3)
           for t in np.linspace(0, 2 * PI, 40, endpoint=False)]
    # el contorno no es convexo: abanico desde el centro
    Vv = [(0.0, 0.05, -0.06), (0.0, 0.05, 0.06)]; F = []
    for (x, y) in pts: Vv += [(x, y, -0.06), (x, y, 0.06)]
    n = len(pts)
    for k in range(n):
        a0, a1 = 2 + 2 * k, 2 + 2 * ((k + 1) % n)
        F += [(0, a1, a0), (1, a0 + 1, a1 + 1), (a0, a1, a1 + 1), (a0, a1 + 1, a0 + 1)]
    m = _tris_to_mesh(np.array(Vv), F, flat=False)
    return {"rojo": (transformar(m, _T(0, 0.35, 0)), "#ff3b5c", dict(spec=0.8, emis=0.2))}

def estrella():
    return {"oro": (estrella2d(0.35, 0.15, 0.12, y=0.35), ORO, dict(spec=1.0, emis=0.25))}

def mochila():
    cuerpo = unir(caja(0.34, 0.45, 0.2), esfera(0.17, 0, 0.45, 0, sub=2, sx=1.0, sy=0.5, sz=0.6))
    bolsillo = caja(0.26, 0.18, 0.06, y=0.06, z=0.12)
    return {"tela": (cuerpo, "#2fa36b", {}), "bolsillo": (bolsillo, "#24825a", {})}

def saco():
    m = torno([(0, 0), (0.25, 0.02), (0.3, 0.25), (0.22, 0.5), (0.08, 0.6), (0.12, 0.7), (0, 0.72)], seg=14)
    return {"tela": (m, "#c9a46b", {})}

def piramide_cajas():
    ps = []
    for fila, n in enumerate((3, 2, 1)):
        for i in range(n):
            ps.append(caja(0.6, 0.6, 0.6, x=(i - (n - 1) / 2) * 0.64, y=fila * 0.6))
    return {"tablas": (unir(*ps), "#c08a52", {})}

def tronera_mina():
    """Entrada de mina: marco de vigas."""
    vig = unir(caja(0.25, 2.3, 0.25, x=-1.0), caja(0.25, 2.3, 0.25, x=1.0), caja(2.6, 0.28, 0.3, y=2.3))
    return {"madera": (vig, "#6b4426", {})}

def vagoneta():
    cuerpo = torno([(0, 0.2), (0.45, 0.2), (0.55, 0.7), (0.5, 0.7), (0.42, 0.26), (0, 0.26)], seg=4, flat=True)
    ruedas = unir(*[transformar(cil(0.13, 0.05, seg=16), _T(x, 0.13, z) @ _Rz(PI / 2)) for x in (-0.38, 0.33) for z in (-0.3, 0.3)])
    return {"metal": (transformar(cuerpo, _Ry(PI / 4) @ _S(1.0, 1, 0.75)), "#6d737d", dict(spec=0.7)), "ruedas": (ruedas, "#2e2f35", {})}

def via_tren(largo=4.0):
    rails = unir(caja(0.06, 0.08, largo, x=-0.4, y=0.06), caja(0.06, 0.08, largo, x=0.4, y=0.06))
    trav = unir(*[caja(1.1, 0.06, 0.18, z=-largo / 2 + 0.2 + k * 0.5) for k in range(int(largo / 0.5))])
    return {"metal": (rails, "#8a8f99", dict(spec=0.8)), "madera": (trav, "#6b4426", {})}

def seta():
    pie = torno([(0, 0), (0.06, 0), (0.05, 0.18), (0, 0.18)], seg=12)
    som = torno([(0, 0.15), (0.2, 0.15), (0.18, 0.22), (0.1, 0.3), (0, 0.32)], seg=16)
    pts = unir(*[esfera(0.025, 0.12 * math.cos(a), 0.25, 0.12 * math.sin(a), sub=1) for a in np.linspace(0, 6, 6)])
    return {"pie": (pie, "#f4efe2", {}), "sombrero": (som, "#e0313d", {}), "puntos": (pts, "#ffffff", {})}

def flor():
    tallo = cil(0.012, 0.4, seg=6)
    pet = unir(*[esfera(0.05, 0.06 * math.cos(a), 0.42, 0.06 * math.sin(a), sub=1, sy=0.4) for a in np.linspace(0, 2 * PI, 6, endpoint=False)])
    centro = esfera(0.035, 0, 0.43, 0, sub=1)
    return {"tallo": (tallo, "#3f8a34", {}), "petalos": (pet, "#ff7fb0", {}), "centro": (centro, "#ffd23f", {})}

def globo():
    g = torno([(0, 0), (0.05, 0.02), (0.2, 0.15), (0.22, 0.3), (0.15, 0.45), (0, 0.5)], seg=20)
    hilo = cil(0.004, 0.8, y=-0.8, seg=4)
    return {"globo": (transformar(g, _T(0, 0.8, 0)), "#e0313d", dict(spec=1.0)), "hilo": (transformar(hilo, _T(0, 0.8, 0)), "#f4f4f4", {})}

def regalo():
    c = caja(0.4, 0.35, 0.4)
    cinta = unir(caja(0.42, 0.36, 0.06), caja(0.06, 0.36, 0.42))
    lazo = unir(esfera(0.06, -0.05, 0.38, 0, sub=1, sx=1.3, sy=0.7), esfera(0.06, 0.05, 0.38, 0, sub=1, sx=1.3, sy=0.7))
    return {"papel": (c, "#3f6fd6", {}), "cinta": (unir(cinta, lazo), ORO, dict(spec=0.6))}

def cama_elastica():
    aro = transformar(toro(0.9, 0.04), _T(0, 0.5, 0))
    lona = cil(0.88, 0.01, y=0.5, seg=32)
    patas = unir(*[cil(0.03, 0.5, 0.85 * math.cos(a), 0, 0.85 * math.sin(a), seg=6) for a in np.linspace(0, 2 * PI, 6, endpoint=False)])
    return {"metal": (unir(aro, patas), "#3f6fd6", dict(spec=0.6)), "lona": (lona, "#1d1e22", {})}

def pizarra():
    marco = caja(1.6, 1.0, 0.05, y=0.9)
    sup = caja(1.5, 0.9, 0.055, y=0.95)
    patas = unir(caja(0.06, 1.0, 0.06, x=-0.7), caja(0.06, 1.0, 0.06, x=0.7))
    return {"marco": (unir(marco, patas), MADERA, {}), "pizarra": (sup, "#2a4a3a", {})}

def nube_lluvia():
    n = unir(esfera(0.4, 0, 2.5, 0, sub=2), esfera(0.32, -0.45, 2.4, 0, sub=2), esfera(0.3, 0.45, 2.42, 0, sub=2), esfera(0.28, 0.1, 2.75, 0, sub=2))
    gotas = unir(*[caja(0.02, 0.18, 0.02, x=x, y=y) for x, y in ((-0.4, 1.8), (-0.1, 1.5), (0.2, 1.9), (0.45, 1.6), (0.0, 2.0))])
    return {"nube": (n, "#6c7480", {}), "gotas": (gotas, "#7fd0ff", dict(emis=0.3))}

def sol():
    disco = esfera(0.5, 0, 0, 0, sub=2)
    rayos = unir(*[transformar(cono(0.1, 0.3, seg=4, flat=True), _Rz(a) @ _T(0, 0.6, 0)) for a in np.linspace(0, 2 * PI, 10, endpoint=False)])
    return {"sol": (transformar(unir(disco, rayos), _T(0, 1.0, 0)), "#ffd23f", dict(emis=0.9))}

def pozo():
    muro = torno([(0.55, 0), (0.75, 0), (0.75, 0.7), (0.55, 0.7)], seg=16, flat=True)
    agua = cil(0.56, 0.02, y=0.45, seg=16)
    postes = unir(caja(0.1, 1.6, 0.1, x=-0.7, y=0.7), caja(0.1, 1.6, 0.1, x=0.7, y=0.7))
    techo = transformar(prisma([(-1.0, 2.2), (1.0, 2.2), (0.0, 2.8)], 1.2), _Ry(PI / 2))
    techo = prisma([(-1.0, 2.2), (1.0, 2.2), (0.0, 2.8)], 1.2)
    return {"piedra": (muro, "#9a948a", {}), "agua": (agua, "#2a6fb6", dict(spec=1.0)),
            "madera": (postes, MADERA2, {}), "techo": (techo, "#9c3b2c", {})}

def molino():
    torre = torno([(0, 0), (1.0, 0), (0.7, 3.5), (0, 3.5)], seg=8, flat=True)
    techo = transformar(cono(0.85, 1.0, seg=8, flat=True), _T(0, 3.5, 0))
    aspas = unir(*[transformar(caja(0.35, 1.8, 0.04, y=0.1), _T(0, 3.4, 0.85) @ _Rz(a)) for a in (0, PI / 2, PI, 3 * PI / 2)])
    return {"muro": (torre, "#efe6d6", {}), "techo": (techo, "#9c3b2c", {}), "aspas": (aspas, "#a57449", {})}

def tienda_puesto():
    mesa_ = caja(1.6, 0.9, 0.7)
    postes = unir(*[caja(0.07, 2.0, 0.07, x=x, z=z) for x in (-0.78, 0.78) for z in (-0.33, 0.33)])
    toldo = unir(*[transformar(caja(0.2, 0.04, 1.0), _T(-0.7 + k * 0.2, 2.0, 0.1) @ _Rx(0.25)) for k in range(8)])
    rayas = unir(*[transformar(caja(0.2, 0.045, 1.0), _T(-0.7 + k * 0.2, 2.0, 0.1) @ _Rx(0.25)) for k in range(0, 8, 2)])
    return {"madera": (unir(mesa_, postes), "#a57449", {}), "toldo": (toldo, "#f4efe2", {}), "rayas": (rayas, "#e0313d", {})}

def coche():
    chasis = caja(1.8, 0.45, 0.9, y=0.2)
    cabina = transformar(prisma([(-0.6, 0.0), (0.5, 0.0), (0.25, 0.4), (-0.4, 0.4)], 0.82), _T(-0.05, 0.65, 0))
    ruedas = unir(*[transformar(cil(0.2, 0.12, seg=16), _T(x, 0.2, z) @ _Rx(PI / 2)) for x in (-0.6, 0.6) for z in (-0.45, 0.57)])
    luces = unir(caja(0.04, 0.1, 0.18, x=0.9, y=0.45, z=-0.28), caja(0.04, 0.1, 0.18, x=0.9, y=0.45, z=0.28))
    return {"carroceria": (unir(chasis, cabina), "#e0313d", dict(spec=0.8)), "ruedas": (ruedas, "#1d1e22", {}),
            "luces": (luces, "#fff3b0", dict(emis=1.0))}

def bici():
    ruedas = unir(transformar(toro(0.32, 0.025), _T(-0.5, 0.34, 0) @ _Rx(PI / 2)), transformar(toro(0.32, 0.025), _T(0.5, 0.34, 0) @ _Rx(PI / 2)))
    cuadro = unir(*[transformar(cil(0.02, 1.0, seg=6), _T(*a) @ _Rz(r) @ _S(1, l, 1)) for a, r, l in
                    (((-0.5, 0.34, 0), -1.1, 0.6), ((0.0, 0.34, 0), -0.55, 0.5), ((0.0, 0.34, 0), 0.0, 0.42), ((0.0, 0.76, 0), -1.57, 0.4),
                     ((0.4, 0.76, 0), -2.9, 0.45))])
    sillin = caja(0.2, 0.04, 0.1, x=-0.02, y=0.8)
    manillar = caja(0.04, 0.04, 0.45, x=0.42, y=0.92)
    return {"ruedas": (ruedas, "#1d1e22", {}), "cuadro": (unir(cuadro, manillar), "#2f6fd6", dict(spec=0.7)), "sillin": (sillin, "#1d1e22", {})}

def maceta():
    m = torno([(0, 0), (0.15, 0), (0.2, 0.3), (0.22, 0.32), (0.0, 0.32)], seg=16)
    tierra = cil(0.19, 0.02, y=0.28, seg=16)
    planta = unir(esfera(0.18, 0, 0.5, 0, sub=1, flat=True), esfera(0.13, 0.1, 0.62, 0.05, sub=1, flat=True))
    return {"barro": (m, "#c2643a", {}), "tierra": (tierra, "#4a3423", {}), "hojas": (planta, "#4f9a3e", {})}

# ---------------------------------------------------------------- registro
CATALOGO = {
    "tesoro": ["cofre", "moneda", "monton_monedas", "gema", "diamante", "llave", "corona", "regalo"],
    "logros": ["trofeo", "medalla", "podio", "estrella", "bandera_meta", "diana", "corazon", "globo"],
    "esfuerzo": ["mancuerna", "barra_pesas", "escalera_mano", "escalones", "cama_elastica", "bici", "balon"],
    "estudio_trabajo": ["libro", "pila_libros", "pizarra", "portatil", "telefono", "taza", "bombilla", "reloj_arena", "despertador",
                        "mesa", "silla", "cama"],
    "herramientas": ["pala", "martillo", "yunque", "cubo_agua", "vagoneta", "via_tren", "tronera_mina", "mochila", "saco"],
    "pueblo": ["cabana", "tienda", "puerta", "valla", "cartel", "flecha_cartel", "banco", "farola", "barril", "caja_madera",
               "piramide_cajas", "pozo", "molino", "tienda_puesto", "coche", "hoguera", "maceta"],
    "naturaleza_cielo": ["seta", "flor", "nube_lluvia", "sol", "cohete"],
}
CATALOGO["esculpidos"] = ["moai", "moai_sombrero", "pato_goma", "pollo_goma", "gnomo", "flamenco", "retrete", "banera",
                          "platano", "pina", "sandia", "donut", "hamburguesa", "huevo_frito", "helado", "calabaza",
                          "cono_trafico", "semaforo", "extintor", "tostadora", "tele_antigua", "sofa", "nevera", "piano",
                          "guitarra", "maleta", "pesa_tonelada", "pesa_rusa", "cerebro", "fajo_billetes", "lingotes",
                          "bolsa_dinero", "cactus"]
CATALOGO["esculpidos2"] = ["moai_cabeza", "caca", "gafas_sol", "sombrero_copa", "bomba", "tarta", "espada", "espada_piedra",
                           "escudo", "tortuga", "caracol", "conejo", "dado", "rey_ajedrez", "roca_sisifo",
                           "muro_ladrillos", "brote", "ancla", "antorcha", "microfono", "zapatilla", "yunque_toon",
                           "megafono", "calavera", "reloj_pared"]
TODOS = [n for v in CATALOGO.values() for n in v]
_CACHE = {}

def piezas(nombre):
    import esculturas
    if nombre in esculturas.MODELOS:
        if nombre not in _CACHE: _CACHE[nombre] = esculturas.piezas(nombre)
        return _CACHE[nombre]
    if nombre not in _CACHE:
        _CACHE[nombre] = {k: (np.asarray(m, "f4"), c, o) for k, (m, c, o) in globals()[nombre]().items()}
    return _CACHE[nombre]

def medidas(nombre):
    allv = np.concatenate([m[:, :3] for m, _, _ in piezas(nombre).values()])
    return allv.min(0), allv.max(0)

# materiales fotográficos (Poly Haven, CC0) por nombre de pieza para el modo cine: (textura, metros por baldosa, tinte)
FOTO = {"piedra": ("lichen_rock", 2.4, (0.95, 0.9, 0.85)), "roca": ("rock_boulder_dry", 1.6, (0.8, 0.78, 0.75)),
        "madera": ("bark_brown_02", 0.8, (0.85, 0.8, 0.75)), "pukao": ("red_laterite_soil_stones", 1.2, (0.95, 0.75, 0.65)),
        "sombrero": ("red_laterite_soil_stones", 1.2, (0.95, 0.75, 0.65)),
        "ojos": ("lichen_rock", 1.8, (0.22, 0.2, 0.19))}

def poner_obj(R, out, nombre, Mat, colores=None, foto=None, **kw):
    """Coloca un objeto del catálogo. colores: {"nombre_pieza": "#hex"} para cambiar colores.
    foto: True para vestir las piezas con materiales fotográficos (FOTO) en proyección triplanar, o un dict propio
    {"pieza": (textura_polyhaven, metros, tinte)}."""
    from estudio import mesh_inst
    fmap = (FOTO if foto is True else foto) or {}
    for k, (m, c, o) in piezas(nombre).items():
        half = (m[:, :3].max(0) - m[:, :3].min(0)) / 2 + 1e-3
        op = dict(o); op.update(kw)
        f = fmap.get(k) or next((v for n_, v in fmap.items() if n_ in k), None)
        if f:
            from terreno import textura
            tl = R.layer(("phtex", f[0]), lambda a=f[0]: textura(a))
            op.update(tex=tl, texemis=-3.0, pat="none", pp=(f[1], 0, 0)); c = f[2]
        mesh_inst(R, out, ("prop", nombre, k), lambda m=m: m, Mat, (colores or {}).get(k, c), half, **op)
