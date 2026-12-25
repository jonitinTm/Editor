"""Cielos fotográficos reales (HDRI de Poly Haven, CC0) para el modo cine del motor.

  from cielo import cargar_cielo
  cielo = cargar_cielo("kloofendal_48d_partly_cloudy_puresky")
  R.set_hdri(cielo)                         # fondo + luz ambiente (armónicos esféricos)
  env = cielo.env(exposicion=1.0)           # entorno listo para R.render (sol encontrado en la foto)

Convención de la proyección equirrectangular (igual en la CPU y en el shader):
  u = 0.5 + atan2(d.x, -d.z) / 2π + giro / 2π ;  v = acos(d.y) / π   (v = 0 arriba)
"""
import json, math, os
import numpy as np
from modelos_ext import _get, CACHE

def descargar_hdri(aid, res="2k"):
    d = os.path.join(CACHE, "hdri"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"{aid}_{res}.hdr")
    if not os.path.exists(p):
        info = json.loads(_get(f"https://api.polyhaven.com/files/{aid}"))
        open(p, "wb").write(_get(info["hdri"][res]["hdr"]["url"]))
    return p

def leer_hdr(path):
    """Lector de Radiance .hdr (RGBE con RLE nuevo). Devuelve float32 (alto, ancho, 3) en luz lineal."""
    data = open(path, "rb").read()
    i = data.index(b"\n\n") + 2
    j = data.index(b"\n", i); dims = data[i:j].split(); i = j + 1
    H, W = int(dims[1]), int(dims[3])
    buf = np.frombuffer(data, np.uint8)
    out = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        if buf[i] == 2 and buf[i + 1] == 2 and (int(buf[i + 2]) << 8 | int(buf[i + 3])) == W:
            i += 4
            for c in range(4):
                x = 0
                while x < W:
                    n = int(buf[i]); i += 1
                    if n > 128:
                        n -= 128; out[y, x:x + n, c] = buf[i]; i += 1
                    else:
                        out[y, x:x + n, c] = buf[i:i + n]; i += n
                    x += n
        else:                                                    # sin RLE
            out[y] = buf[i:i + W * 4].reshape(W, 4); i += W * 4
    e = out[..., 3].astype(np.float32)
    f = np.where(e > 0, np.ldexp(1.0, (e - 136).astype(np.int32)), 0.0).astype(np.float32)
    return out[..., :3].astype(np.float32) * f[..., None]

def _dirs(H, W, giro=0.0):
    v = (np.arange(H) + 0.5) / H; u = (np.arange(W) + 0.5) / W
    th = v * math.pi; ph = (u - 0.5) * 2 * math.pi - giro
    st = np.sin(th)[:, None]
    dx = st * np.sin(ph)[None, :]; dz = -st * np.cos(ph)[None, :]; dy = np.repeat(np.cos(th)[:, None], W, 1)
    return np.stack([dx, dy, dz], -1), (np.sin(th)[:, None] * np.ones((1, W)))

def sh9(img, giro=0.0):
    """Coeficientes de armónicos esféricos de orden 2 (9 x RGB) de la irradiancia, ya convolucionados (Ramamoorthi)."""
    H, W = img.shape[:2]
    d, st = _dirs(H, W, giro)
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    dw = (2 * math.pi / W) * (math.pi / H) * st
    Y = [0.282095 * np.ones_like(x), 0.488603 * y, 0.488603 * z, 0.488603 * x, 1.092548 * x * y, 1.092548 * y * z,
         0.315392 * (3 * z * z - 1), 1.092548 * x * z, 0.546274 * (x * x - y * y)]
    A = [math.pi, 2 * math.pi / 3, 2 * math.pi / 3, 2 * math.pi / 3, math.pi / 4, math.pi / 4, math.pi / 4, math.pi / 4, math.pi / 4]
    return np.array([(img * (Yk * dw)[..., None]).sum((0, 1)) * Ak / math.pi for Yk, Ak in zip(Y, A)], np.float32)

class Cielo:
    def __init__(self, aid, img, giro=0.0):
        self.aid, self.img, self.giro = aid, img, giro
        H, W = img.shape[:2]
        lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        d, st = _dirs(H, W, giro)
        # sol: los píxeles más brillantes (el disco puede estar saturado: usamos el 0,02 % superior)
        thr = np.quantile(lum, 0.9998); m = lum >= thr
        w = lum * m * st
        sd = (d * w[..., None]).sum((0, 1)); sd /= np.linalg.norm(sd) + 1e-9
        self.sol_dir = sd
        self.sol_energia = float((img * (m * st)[..., None]).sum((0, 1)).max() * (2 * math.pi / W) * (math.pi / H))
        cs = (img * (m * st)[..., None]).sum((0, 1)); self.sol_col = cs / (cs.max() + 1e-9)
        # sin el sol, para la luz ambiente (el sol va aparte con sombras)
        amb = img.copy(); amb[m] = np.median(img[~m], axis=0) if (~m).any() else 0
        # rebote del suelo: el hemisferio de abajo se sustituye por un suelo de hierba/tierra iluminado por cielo + sol
        sh_cielo = sh9(np.where((d[..., 1] > 0)[..., None], amb, 0), giro)
        Y0, Y1 = 0.282095, 0.488603
        e_cielo = math.pi * max(0.0, float((sh_cielo[0] * Y0 + sh_cielo[1] * Y1).mean()))
        e_sol = min(self.sol_energia, 7.0) * max(sd[1], 0.0)
        suelo_col = np.array([0.20, 0.22, 0.13], np.float32)               # albedo medio de hierba y tierra
        L_suelo = suelo_col * (e_cielo + e_sol) / math.pi
        amb = np.where((d[..., 1] > 0)[..., None], amb, L_suelo)
        self.sh = sh9(amb, giro)
        # color del horizonte (niebla / perspectiva aérea)
        band = slice(int(H * 0.47), int(H * 0.5))
        self.horizonte = np.median(amb[band].reshape(-1, 3), axis=0)
        self.cenit = np.median(amb[: int(H * 0.08)].reshape(-1, 3), axis=0)

    def env(self, exposicion=1.0, sol=None, niebla=0.004, sol_mult=1.0):
        """Entorno para R.render en modo cine. sol: intensidad del sol (lineal); por defecto la medida en la foto,
        recortada a un rango razonable (los HDRI recortan el disco)."""
        k = sol if sol is not None else float(np.clip(self.sol_energia, 2.0, 7.0))
        sd = self.sol_dir if self.sol_dir[1] > 0.03 else np.array([0.5, 0.35, -0.6])
        return dict(cine=1, hdri=self.aid, exposicion=exposicion, sun_dir=tuple(float(v) for v in sd),
                    sun_col=tuple(float(v) * k * sol_mult for v in self.sol_col), fog=niebla,
                    sky_hor=tuple(float(v) for v in self.horizonte), sky_top=tuple(float(v) for v in self.cenit),
                    amb_sky=(1, 1, 1), amb_gnd=(1, 1, 1), cloud=(1, 1, 1), night=0)

_CACHE = {}
def cargar_cielo(aid, res="2k", giro=0.0):
    key = (aid, res, giro)
    if key not in _CACHE:
        _CACHE[key] = Cielo(aid, leer_hdr(descargar_hdri(aid, res)), giro)
    return _CACHE[key]


def cielo_sintetico(nombre, arriba=(0.02, 0.03, 0.06), horizonte=(0.03, 0.035, 0.05), abajo=(0.012, 0.01, 0.01),
                    sol_dir=(0.6, 0.45, 0.66), sol=(0.25, 0.32, 0.5), H=128):
    """Ambiente sin foto (interiores, noche): degradado de cielo + «sol» (luna o ventana) como luz direccional.
    Devuelve un objeto con la misma interfaz que Cielo (set_hdri, env)."""
    W = H * 2
    v = (np.arange(H) + 0.5) / H
    y = np.cos(v * math.pi)
    a, h, b = (np.array(c_, np.float32) for c_ in (arriba, horizonte, abajo))
    fila = np.where(y[:, None] > 0, h + (a - h) * (y[:, None] ** 0.6), h + (b - h) * ((-y[:, None]) ** 0.5))
    img = np.repeat(fila[:, None, :], W, 1).astype(np.float32)
    c_ = Cielo.__new__(Cielo)
    c_.aid, c_.img, c_.giro = nombre, img, 0.0
    sd = np.array(sol_dir, float); c_.sol_dir = sd / np.linalg.norm(sd)
    s = np.array(sol, np.float32); c_.sol_energia = float(s.max()); c_.sol_col = s / max(float(s.max()), 1e-6)
    c_.sh = sh9(img); c_.horizonte = h; c_.cenit = a
    return c_
