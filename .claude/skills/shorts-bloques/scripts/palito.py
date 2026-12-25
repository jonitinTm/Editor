"""Palitos limpios con cinemática inversa (IK) para reels de vista lateral.

La animación se describe con OBJETIVOS en el mundo (dónde está la pelvis, adónde van las manos y los pies, cuánto se
inclina el torso, adónde mira la cabeza) y el esqueleto se resuelve con IK de dos huesos: los pies no patinan, las
manos llegan exactamente donde deben (el martillo cae sobre la barra, la mano escribe sobre el papel) y rodillas y
codos se doblan hacia el lado natural.

  P = dict(pelvis=..., lean=0.3, head=0.2, s=+1, hand_l=..., hand_r=..., foot_l=..., foot_r=...)
  J = esqueleto(P)                          # puntos 3D con los nombres de siempre (cabeza, mano_r, pie_l...)
  dibujar(img, vp, fov, J, items, color, ink)

Ayudas para animar: kf() (claves con suavizado), mezclar() (fundido entre posturas), ventana() (peso de una acción).
Objetos en la mano: martillo(), tenazas(), lapiz() devuelven «items» que se dibujan limpios con contorno.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

UP = np.array([0.0, 1.0, 0.0])
# medidas (m): figura de ~1,8 m
MUSLO, PIERNA = 0.42, 0.41
COLUMNA, CUELLO = 0.50, 0.25
BRAZO, ANTEBRAZO = 0.28, 0.27
R_CABEZA = 0.16
PIE = 0.14

def ss(a, b, x):
    if b == a: return 1.0 if x >= b else 0.0
    k = min(1.0, max(0.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)

def suave(k):
    k = min(1.0, max(0.0, k)); return k * k * k * (k * (6 * k - 15) + 10)

def lerp(a, b, k): return a + (b - a) * k

def v3(x, y, z): return np.array([x, y, z], float)

def kf(t, claves, curva=suave):
    """Interpola claves [(t0, v0), (t1, v1), ...] (v: número o vector) con un suavizado en cada tramo."""
    if t <= claves[0][0]: return claves[0][1]
    for (t0, a), (t1, b) in zip(claves, claves[1:]):
        if t < t1:
            return lerp(np.asarray(a, float), np.asarray(b, float), curva((t - t0) / (t1 - t0)))
    return claves[-1][1]

def ventana(t, a, b, fundido=0.3):
    """Peso 0..1 de una acción que ocurre entre a y b, con fundidos de entrada y salida."""
    return ss(a - fundido, a, t) * (1 - ss(b, b + fundido, t))

def mezclar(P1, P2, k):
    """Fundido entre dos posturas (dicts de objetivos)."""
    if k <= 0: return P1
    if k >= 1: return P2
    out = dict(P1)
    for key, b in P2.items():
        a = P1.get(key, b)
        if isinstance(a, (int, float, np.ndarray)) and isinstance(b, (int, float, np.ndarray)):
            out[key] = lerp(np.asarray(a, float), np.asarray(b, float), k) if isinstance(a, np.ndarray) else lerp(a, b, k)
        elif k >= 0.5: out[key] = b
    return out

def ik2(a, t, l1, l2, polo):
    """IK de dos huesos: articulación intermedia y extremo (el extremo se acerca al objetivo si no llega)."""
    d = t - a; L = np.linalg.norm(d)
    if L < 1e-6: d = UP * 1e-3; L = 1e-3
    u = d / L
    L = min(L, (l1 + l2) * 0.999); L = max(L, abs(l1 - l2) + 1e-3)
    fin = a + u * L
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = polo - u * np.dot(polo, u); n = np.linalg.norm(p)
    p = p / n if n > 1e-6 else np.cross(u, np.array([0, 0, 1.0]))
    return a + u * x + p * h, fin

def esqueleto(P):
    """Resuelve el esqueleto a partir de los objetivos. Claves: pelvis, lean (rad, + hacia delante), head (rad, + mira
    abajo), s (+1 mira a +x), hand_l/r, foot_l/r (tobillos), toe_l/r (rad, levanta la punta)."""
    s = P.get("s", 1.0); f = np.array([s, 0.0, 0.0]); der = np.array([0.0, 0.0, s])
    pel = np.asarray(P["pelvis"], float); lean = P.get("lean", 0.0)
    esp = math.cos(lean) * UP + math.sin(lean) * f
    cuello = pel + COLUMNA * esp
    hp = lean + P.get("head", 0.0)
    cab = cuello + CUELLO * (math.cos(hp) * UP + math.sin(hp) * f)
    J = {"pelvis": pel, "cuello": cuello, "cabeza": cab}
    for lado, sg in (("r", 1), ("l", -1)):
        hom = cuello - 0.04 * esp + 0.12 * sg * der
        cad = pel - 0.03 * UP + 0.08 * sg * der
        rod, tob = ik2(cad, np.asarray(P["foot_" + lado], float), MUSLO, PIERNA, f + 0.25 * UP)
        tl = P.get("toe_" + lado, 0.0)
        punta = tob + PIE * (math.cos(tl) * f + math.sin(tl) * UP) - 0.05 * UP * math.cos(tl)
        polo_codo = P.get("codo_" + lado, -0.7 * f - UP + 0.35 * sg * der)
        codo, mano = ik2(hom, np.asarray(P["hand_" + lado], float), BRAZO, ANTEBRAZO, polo_codo)
        J.update({"hombro_" + lado: hom, "cadera_" + lado: cad, "rodilla_" + lado: rod, "pie_" + lado: tob,
                  "punta_" + lado: punta, "codo_" + lado: codo, "mano_" + lado: mano})
    return J

def hombro(P, lado="r"):
    """Posición del hombro para una postura (útil para poner la mano en coordenadas relativas)."""
    s = P.get("s", 1.0); f = np.array([s, 0.0, 0.0]); der = np.array([0.0, 0.0, s]); lean = P.get("lean", 0.0)
    esp = math.cos(lean) * UP + math.sin(lean) * f
    return np.asarray(P["pelvis"], float) + (COLUMNA - 0.04) * esp + 0.12 * (1 if lado == "r" else -1) * der

# ------------------------------------------------------------------ objetos en la mano (items)
MADERA = (128, 86, 52); ACERO = (120, 126, 138); HIERRO = (118, 120, 128)

def martillo(mano, ang, s=1.0, z=None, mango=0.38, delante=True):
    """Martillo de herrero: mango desde la mano en el ángulo «ang» (rad, 0 = hacia delante, π/2 = arriba) y cabeza
    rectangular perpendicular al mango. Devuelve (items, punto_de_golpe)."""
    d = np.array([s * math.cos(ang), math.sin(ang), 0.0]); n = np.array([-d[1] * s * s, d[0], 0.0])
    n = np.array([-math.sin(ang) * s, math.cos(ang), 0.0])
    m = np.asarray(mano, float)
    a = m - d * 0.05; b = m + d * mango
    c1 = b + d * 0.035; c0 = b - d * 0.035
    cara = -n * 0.11; nuca = n * 0.07                           # la cara de golpe mira al lado contrario de n
    poli = [c0 + cara, c1 + cara, c1 + nuca, c0 + nuca]
    golpe = b + n * 0.11 * 0 - n * 0.0
    golpe = b + cara * 1.0
    return [dict(t="linea", a=a, b=b, w=0.035, col=MADERA, delante=delante),
            dict(t="poli", pts=poli, col=ACERO, delante=delante)], golpe

def tenazas(mano, punta, delante=False):
    """Tenazas de herrero de la mano a la punta (dos brazos que se abren un poco)."""
    m = np.asarray(mano, float); p = np.asarray(punta, float); d = p - m
    n = np.array([-d[1], d[0], 0.0]); n = n / (np.linalg.norm(n) + 1e-9)
    mid = m + d * 0.7
    return [dict(t="linea", a=m - d * 0.08, b=mid + n * 0.025, w=0.028, col=HIERRO, delante=delante),
            dict(t="linea", a=mid + n * 0.025, b=p + n * 0.012, w=0.028, col=HIERRO, delante=delante),
            dict(t="linea", a=m - d * 0.08 - n * 0.015, b=mid - n * 0.02, w=0.028, col=HIERRO, delante=delante),
            dict(t="linea", a=mid - n * 0.02, b=p - n * 0.012, w=0.028, col=HIERRO, delante=delante)]

def lapiz(mano, punta, delante=True):
    return [dict(t="linea", a=np.asarray(mano, float) + (np.asarray(mano) - np.asarray(punta)) * 0.25,
                 b=np.asarray(punta, float), w=0.018, col=(235, 185, 60), delante=delante)]

# ------------------------------------------------------------------ dibujo
def _pr(vp, p, W, H):
    q = vp @ np.array([p[0], p[1], p[2], 1.0])
    if q[3] <= 0.05: return None
    return ((q[0] / q[3] * 0.5 + 0.5) * W, (1 - (q[1] / q[3] * 0.5 + 0.5)) * H, q[3])

SEGMENTOS = []
for _l in ("l", "r"):
    SEGMENTOS += [("cadera_" + _l, "rodilla_" + _l), ("rodilla_" + _l, "pie_" + _l), ("pie_" + _l, "punta_" + _l),
                  ("hombro_" + _l, "codo_" + _l), ("codo_" + _l, "mano_" + _l)]
TRONCO = [("pelvis", "cuello"), ("hombro_l", "hombro_r"), ("cadera_l", "cadera_r")]

# grosor (m) de cada hueso en su extremo inicial y final: muslo > pierna, brazo > antebrazo (sin bultos)
GROSOR = {"cadera": 0.085, "rodilla": 0.068, "pie": 0.06, "hombro": 0.07, "codo": 0.058, "mano": 0.05,
          "pelvis": 0.088, "cuello": 0.08}
CADENAS = {"pierna_l": ["cadera_l", "rodilla_l", "pie_l", "punta_l"], "pierna_r": ["cadera_r", "rodilla_r", "pie_r", "punta_r"],
           "brazo_l": ["hombro_l", "codo_l", "mano_l"], "brazo_r": ["hombro_r", "codo_r", "mano_r"]}

def _grosor(nombre):
    base = nombre.split("_")[0]
    return GROSOR.get(base, 0.055 if base == "punta" else 0.07)

def _tono(col, k):
    return tuple(int(max(0, min(255, c * k))) for c in col)

def dibujar(img, vp, fov, J, items=(), color=(245, 245, 242), ink=(30, 28, 36), sombra=True):
    """Dibuja el palito en perspectiva real: cada hueso es una cápsula cuyo grosor sale de la profundidad de cada
    extremo (lo cercano más gordo, escorzo correcto), cabeza según su distancia, lado lejano en un tono más oscuro y
    orden de capas por profundidad real (un brazo por delante del cuerpo se pinta delante desde cualquier cámara).
    Contorno fino de grosor constante y juntas sin bultos. Los items marcados delante=False quedan detrás del cuerpo."""
    W, H = img.size
    foc = H / 2 / math.tan(math.radians(fov) / 2)
    P2 = {k: _pr(vp, v, W, H) for k, v in J.items()}
    if any(v is None for v in P2.values()): return
    zp = P2["pelvis"][2]
    its = []
    for it in items:
        pts = [it["a"], it["b"]] if it["t"] == "linea" else it["pts"]
        q = [_pr(vp, p, W, H) for p in pts]
        if all(q): its.append((it, q))
    allp = list(P2.values()) + [p for _, q in its for p in q]
    pad = 0.4 * foc / min(p[2] for p in allp)
    x0 = int(max(0, min(p[0] for p in allp) - pad)); y0 = int(max(0, min(p[1] for p in allp) - pad))
    x1 = int(min(W, max(p[0] for p in allp) + pad)); y1 = int(min(H, max(p[1] for p in allp) + pad))
    if x1 <= x0 + 2 or y1 <= y0 + 2: return
    SS = 3
    lay = Image.new("RGBA", ((x1 - x0) * SS, (y1 - y0) * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tp = lambda v: ((v[0] - x0) * SS, (v[1] - y0) * SS)
    px = lambda m, z=zp: m * foc / z * SS
    o = max(2.0, px(0.017))
    if sombra:                                                    # sombra de contacto bajo los pies
        pies = [J["pie_l"], J["pie_r"], J["punta_l"], J["punta_r"]]
        base = [np.array([p[0], 0.005, p[2]]) for p in pies]
        q = [_pr(vp, p + e, W, H) for p in base for e in (v3(-0.12, 0, 0), v3(0.12, 0, 0), v3(0, 0, -0.1), v3(0, 0, 0.1))]
        if all(q) and min(p[1] for p in pies) < 0.25:
            xs = [tp(v)[0] for v in q]; ys = [tp(v)[1] for v in q]
            sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([min(xs), min(ys), max(xs), max(ys)], fill=(0, 0, 0, 90))
            lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3 * SS)))
    def capsula(A_, B_, ra, rb, col):
        """Cápsula cónica: círculos de radio ra y rb unidos por sus tangentes."""
        (ax, ay), (bx, by) = tp(A_), tp(B_)
        dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
        d.ellipse([ax - ra, ay - ra, ax + ra, ay + ra], fill=col); d.ellipse([bx - rb, by - rb, bx + rb, by + rb], fill=col)
        if L <= abs(ra - rb) + 1e-6: return
        ux, uy = dx / L, dy / L
        c = (ra - rb) / L; sn = math.sqrt(max(0.0, 1 - c * c))
        nx1, ny1 = ux * c - uy * sn, uy * c + ux * sn
        nx2, ny2 = ux * c + uy * sn, uy * c - ux * sn
        d.polygon([(ax + nx1 * ra, ay + ny1 * ra), (bx + nx1 * rb, by + ny1 * rb),
                   (bx + nx2 * rb, by + ny2 * rb), (ax + nx2 * ra, ay + ny2 * ra)], fill=col)
    def linea(A_, B_, ww, col):
        d.line([tp(A_), tp(B_)], fill=col, width=int(round(ww)))
        for v in (A_, B_):
            x, y = tp(v); d.ellipse([x - ww / 2, y - ww / 2, x + ww / 2, y + ww / 2], fill=col)
    def item(it, q, contorno):
        col = tuple(ink) + (255,) if contorno else tuple(it["col"]) + (255,)
        if it["t"] == "linea":
            zm = (q[0][2] + q[1][2]) / 2
            ww = max(2.0, px(it["w"], zm)) + (2 * o if contorno else 0)
            linea(q[0], q[1], ww, col)
        else:
            pts = [tp(v) for v in q]
            if contorno:
                d.polygon(pts, fill=col)
                for i in range(len(pts)):
                    a_, b_ = pts[i], pts[(i + 1) % len(pts)]
                    d.line([a_, b_], fill=col, width=int(2 * o))
                    d.ellipse([a_[0] - o, a_[1] - o, a_[0] + o, a_[1] + o], fill=col)
            else: d.polygon(pts, fill=col)
    def rad(nombre): return max(1.5, px(_grosor(nombre), P2[nombre][2]) / 2)
    zl = (P2["hombro_l"][2] + P2["cadera_l"][2]) / 2; zr = (P2["hombro_r"][2] + P2["cadera_r"][2]) / 2
    lejos = "l" if zl > zr else "r"
    # cuánto se ve de lado (0 = de frente/espaldas, 1 = perfil): el lado lejano se oscurece más en perfil
    perfil = min(1.0, abs(zl - zr) / 0.3)
    luz = tuple(int(c + (255 - c) * 0.22) for c in color)        # brillo de volumen (luz desde arriba), opaco
    def brillo(A_, B_, ra, rb, tono):
        dx = -0.32 * ra / SS; dy = -0.32 * ra / SS
        a2 = (A_[0] + dx, A_[1] + dy); b2 = (B_[0] + dx * rb / max(ra, 1e-3), B_[1] + dy * rb / max(ra, 1e-3))
        capsula(a2, b2, ra * 0.3, rb * 0.3, _tono(luz, tono) + (255,))
    def cadena(nombres, contorno, tono):
        col = tuple(ink) + (255,) if contorno else _tono(color, tono) + (255,)
        ex = o if contorno else 0
        for a_, b_ in zip(nombres, nombres[1:]): capsula(P2[a_], P2[b_], rad(a_) + ex, rad(b_) + ex, col)
        if not contorno:
            for a_, b_ in zip(nombres, nombres[1:]): brillo(P2[a_], P2[b_], rad(a_), rad(b_), tono)
    def tronco(contorno):
        col = tuple(ink) + (255,) if contorno else tuple(color) + (255,)
        ex = o if contorno else 0
        capsula(P2["pelvis"], P2["cuello"], rad("pelvis") + ex, rad("cuello") + ex, col)
        for a_, b_ in (("hombro_l", "hombro_r"), ("cadera_l", "cadera_r")):
            capsula(P2[a_], P2[b_], rad(a_) * 0.95 + ex, rad(b_) * 0.95 + ex, col)
        if not contorno: brillo(P2["pelvis"], P2["cuello"], rad("pelvis"), rad("cuello"), 1.0)
        zc = P2["cabeza"][2]; hx, hy = tp(P2["cabeza"]); r = px(R_CABEZA, zc) + ex
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
        if not contorno:                                           # brillo de la cabeza (esfera)
            r2 = r * 0.3; cx_, cy_ = hx - r * 0.32, hy - r * 0.34
            d.ellipse([cx_ - r2, cy_ - r2, cx_ + r2, cy_ + r2], fill=luz + (255,))
    # grupos ordenados por profundidad (lejos → cerca); cada grupo con su contorno, así se separan al cruzarse
    grupos = []
    for nom, ch in CADENAS.items():
        lado = nom[-1]
        zm = sum(P2[n][2] for n in ch) / len(ch)
        tono = 1.0 - 0.2 * perfil if lado == lejos else 1.0
        grupos.append((zm, "cad", (ch, tono)))
    ztr = (P2["pelvis"][2] + P2["cuello"][2] + P2["cabeza"][2]) / 3
    grupos.append((ztr, "tr", None))
    for it, q in its:
        zm = sum(p[2] for p in q) / len(q)
        if not it.get("delante", True): zm = max(zm, ztr + 0.01)
        else: zm = min(zm, min(g_[0] for g_ in grupos) - 0.001) if it.get("delante") is True and it.get("forzar") else zm
        grupos.append((zm, "it", (it, q)))
    grupos.sort(key=lambda g_: -g_[0])
    for _, tipo, dato in grupos:
        for contorno in (True, False):
            if tipo == "cad": cadena(dato[0], contorno, dato[1])
            elif tipo == "tr": tronco(contorno)
            else: item(dato[0], dato[1], contorno)
    lay = lay.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    img.alpha_composite(lay, (x0, y0))
