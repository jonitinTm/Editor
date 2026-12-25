"""Suelos realistas: texturas fotográficas CC0 de Poly Haven repetidas sobre una malla, con ondulación suave.

  from terreno import suelo, textura
  suelo(R, out, "aerial_grass_rock", centro=(0, 0, 6), tam=(80, 40), rep=8.0)

- textura(aid): descarga una vez la textura de color (Diffuse, 1k) y la deja en ~/.cache/shorts-bloques/polyhaven_tex.
- suelo(...): plano con la textura repetida «rep» metros por baldosa; el shader la varía a gran escala para que no
  se note la repetición. «ondula» sube el terreno lejos de la zona de acción (radio «llano» alrededor de «calma»).
- Texturas recomendadas (todas CC0): hierba aerial_grass_rock, leafy_grass, sparse_grass, grass_path_2;
  arena coast_sand_01, aerial_beach_01; tierra forest_ground_04, dirt_floor, brown_mud_rocks_01;
  roca rock_face, aerial_rocks_02, gray_rocks; nieve snow_02, snow_field_aerial; mina rock_wall_08.
"""
import os, json, math
import numpy as np
from PIL import Image
from engine import inst
from modelos_ext import _get, CACHE

def textura(aid, res="1k"):
    d = os.path.join(CACHE, "polyhaven_tex"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"{aid}_{res}.jpg")
    if not os.path.exists(p):
        info = json.loads(_get(f"https://api.polyhaven.com/files/{aid}"))
        open(p, "wb").write(_get(info["Diffuse"][res]["jpg"]["url"]))
    return Image.open(p).convert("RGB")

def _ruido(x, z, seed):
    v = 0.0
    for k, (f, a) in enumerate(((0.035, 1.0), (0.09, 0.4), (0.21, 0.15))):
        v += a * (math.sin(x * f * 6.3 + seed + k) * math.cos(z * f * 5.1 - seed * 0.7 + 2 * k))
    return v

def malla_suelo(tam, rep, n=96, ondula=0.0, llano=6.0, calma=(0, 0), centro=(0, 0, 0), seed=3):
    W, D = tam
    xs = np.linspace(-W / 2, W / 2, n + 1); zs = np.linspace(-D / 2, D / 2, n + 1)
    Y = np.zeros((n + 1, n + 1))
    if ondula:
        for i, z in enumerate(zs):
            for j, x in enumerate(xs):
                wx, wz = x + centro[0], z + centro[2]
                r = math.hypot(wx - calma[0], wz - calma[1])
                Y[i, j] = ondula * max(0.0, min(1.0, (r - llano) / 12.0)) * (0.6 + _ruido(wx, wz, seed))
    P = np.stack(np.meshgrid(xs, zs), -1)
    V = np.dstack([P[..., 0], Y, P[..., 1]])
    gx = np.gradient(Y, xs, axis=1); gz = np.gradient(Y, zs, axis=0)
    N = np.dstack([-gx, np.ones_like(Y), -gz]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    UV = np.dstack([(P[..., 0] + centro[0]) / rep, (P[..., 1] + centro[2]) / rep])
    idx = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, :-1], idx[1:, 1:]
    F = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
    flat = lambda A: A.reshape(-1, A.shape[-1])
    return np.c_[flat(V)[F.ravel()], flat(N)[F.ravel()], flat(UV)[F.ravel()]].astype("f4")

def suelo(R, out, aid, centro=(0, 0, 0), tam=(60, 60), rep=6.0, tinte=(0.8, 0.8, 0.8), ondula=0.0, llano=6.0,
          calma=(0, 0), n=96, **kw):
    key = R.mesh(("suelo", aid, tuple(centro), tuple(tam), rep, ondula, llano, tuple(calma), n),
                 lambda: malla_suelo(tam, rep, n, ondula, llano, calma, centro))
    tl = R.layer(("phtex", aid), lambda: textura(aid))
    from engine import T
    out[key].append(inst(T(*centro), tinte, tex=tl, texemis=-2.0, half=np.array([tam[0] / 2, 0.01, tam[1] / 2]),
                         spec=kw.pop("spec", 0.06), **kw))

# ----------------------------------------------------------------- hierba realista
def malla_mata(v=0, hojas=42, alto=0.42):
    """Mata de hierba: hojas finas, curvadas y afiladas, con normales suaves hacia arriba (luz de hierba)."""
    rng = np.random.default_rng(100 + v)
    tris = []
    for _ in range(hojas):
        a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(0, 0.09) ** 0.8
        h = alto * rng.uniform(0.45, 1.0); w = rng.uniform(0.012, 0.022); inc = rng.uniform(0.15, 0.75)
        d = np.array([math.cos(a), 0, math.sin(a)]); side = np.array([-d[2], 0, d[0]])
        base = d * r0
        pts = []
        for i in range(5):
            u = i / 4
            c = base + d * (inc * h * u * u) + np.array([0, h * (u - 0.18 * inc * u * u), 0])
            ww = w * (1 - u) ** 0.9 + 0.0008
            pts.append((c - side * ww, c + side * ww))
        nrm = lambda p: (lambda q: q / np.linalg.norm(q))(np.array([0, 1.0, 0]) + 0.6 * d)
        for i in range(4):
            (a0, b0), (a1, b1) = pts[i], pts[i + 1]
            for P_ in ((a0, b0, a1), (b0, b1, a1)):
                for p in P_: tris.append(np.r_[p, nrm(p), 0.5, 0.5])
    return np.array(tris, "f4")

HIERBA_COL = ("#5f8f3a", "#6e9c42", "#7aa64a", "#58843a", "#86a852", "#6a8f3c")

def mata(R, out, x, y, z, s=1.0, seed=0, col=None, **kw):
    from engine import T, Ry, S
    from estudio import mesh_inst
    mesh_inst(R, out, ("mata", seed % 4), lambda: malla_mata(seed % 4), T(x, y, z) @ Ry(seed * 2.3) @ S(s, s, s),
              col or HIERBA_COL[seed % len(HIERBA_COL)], (0.1, 0.2, 0.1), scl=(s,) * 3, spec=0.08, **kw)
