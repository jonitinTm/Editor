"""Personajes de bloques (originales), caras, ropa, accesorios, escenarios y props."""
import math, os, random
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import T, S, Rx, Ry, Rz, inst, hexcol, mesh_rbox, mesh_cyl, mesh_prism

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "fuentes", "LilitaOne-Regular.ttf")
FONT_SIGN = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
if not os.path.exists(FONT_SIGN):
    FONT_SIGN = FONT
PI = math.pi

# ============================================================ primitivas
def _r(v):
    return tuple(round(float(x), 3) for x in v)

def cube(R, out, M, size, col, edge=1.0, **kw):
    size = np.asarray(size, float)
    key = R.mesh("cube", lambda: mesh_rbox(1, 1, 1, 0))
    out[key].append(inst(M @ S(*size), col, half=size / 2, scl=size, edge=edge, **kw))

def rbox(R, out, M, dims, r, col, **kw):
    dims = _r(dims)
    r = _r(r if isinstance(r, (tuple, list)) else (r, r, r))
    rm = max(r)
    k = 1 if rm < 0.025 else (2 if rm < 0.06 else (3 if rm < 0.2 else 4))
    key = R.mesh(("rb", dims, r, k), lambda: mesh_rbox(*dims, *r, k=k))
    out[key].append(inst(M, col, half=np.array(dims) / 2, **kw))

def cyl(R, out, M, r1, r2, h, col, seg=24, **kw):
    key = R.mesh(("cy", _r((r1, r2, h)), seg), lambda: mesh_cyl(r1, r2, h, seg))
    rr = max(r1, r2)
    out[key].append(inst(M, col, half=(rr, h / 2, rr), **kw))

def prism(R, out, M, dims, col, **kw):
    dims = _r(dims)
    key = R.mesh(("pr", dims), lambda: mesh_prism(*dims))
    out[key].append(inst(M, col, half=np.array(dims) / 2, **kw))

def merge(*ds):
    o = defaultdict(list)
    for d in ds:
        for k, v in d.items():
            o[k].extend(v)
    return o

# ============================================================ texturas 2D
def _font(sz, path=FONT):
    return ImageFont.truetype(path, sz)

def _ell(d, cx, cy, rx, ry, **kw):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kw)

def face_img(expr="normal", talk=0, blink=False, extras=()):
    """Cara en 1024x1024 (transparente). talk: 0 cerrada, 1 abierta."""
    N = 1024
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    K = (18, 18, 18, 255); W_ = (255, 255, 255, 255); RED = (225, 45, 40, 255); TONG = (255, 120, 120, 255)
    ex, ey, sep = 512, 470, 118
    lw = 16
    big_eyes = expr in ("shock", "miedo", "asustado")
    closed = blink and expr not in ("shock", "miedo", "amor", "muerto")

    def eye_default(cx, lid=0.0, look=(0, 0)):
        if closed:
            d.arc([cx - 46, ey - 20, cx + 46, ey + 40], 200, 340, fill=K, width=lw); return
        _ell(d, cx + look[0], ey + look[1], 36, 60, fill=K)
        _ell(d, cx + 12 + look[0], ey - 24 + look[1], 13, 16, fill=W_)
        _ell(d, cx - 12 + look[0], ey + 22 + look[1], 6, 7, fill=(255, 255, 255, 200))
        if lid > 0:   # párpado (ojos entrecerrados)
            d.rectangle([cx - 60, ey - 80, cx + 60, ey - 58 + 116 * lid], fill=(0, 0, 0, 0))
            d.line([cx - 48, ey - 58 + 116 * lid, cx + 48, ey - 58 + 116 * lid], fill=K, width=lw)

    def eye_big(cx, pupil=22):
        if closed:
            d.line([cx - 55, ey, cx + 55, ey], fill=K, width=lw); return
        _ell(d, cx, ey - 5, 82, 92, fill=W_, outline=K, width=lw)
        _ell(d, cx, ey - 5, pupil, pupil, fill=K)

    def heart(cx, cy, s, col):
        d.polygon([(cx, cy + s), (cx - s * 1.05, cy - s * 0.1), (cx - s * 0.6, cy - s * 0.75), (cx, cy - s * 0.35),
                   (cx + s * 0.6, cy - s * 0.75), (cx + s * 1.05, cy - s * 0.1)], fill=col)
        _ell(d, cx - s * 0.5, cy - s * 0.35, s * 0.55, s * 0.5, fill=col)
        _ell(d, cx + s * 0.5, cy - s * 0.35, s * 0.55, s * 0.5, fill=col)

    L, Rr = ex - sep, ex + sep
    if expr in CARAS_NUEVAS:
        _cara_nueva(d, expr, talk, closed, L=ex - sep, Rr=ex + sep, ex=ex, ey=ey, lw=lw)
    else:
        # ---- ojos y cejas
        L, Rr = ex - sep, ex + sep
        if expr in ("risa", "celebrar"):
            for cx in (L, Rr):
                d.line([cx - 50, ey + 20, cx, ey - 30, cx + 50, ey + 20], fill=K, width=lw + 4, joint="curve")
        elif expr in ("llorar", "dormido"):
            for cx in (L, Rr):
                d.arc([cx - 50, ey - 40, cx + 50, ey + 30], 20, 160, fill=K, width=lw)
            if expr == "llorar":
                for cx in (L, Rr):
                    d.rounded_rectangle([cx - 22, ey + 10, cx + 22, ey + 300], 20, fill=(90, 170, 255, 230))
        elif expr == "muerto":
            for cx in (L, Rr):
                d.line([cx - 45, ey - 45, cx + 45, ey + 45], fill=K, width=lw + 4)
                d.line([cx - 45, ey + 45, cx + 45, ey - 45], fill=K, width=lw + 4)
        elif expr == "amor":
            for cx in (L, Rr):
                heart(cx, ey + 5, 62, (235, 40, 70, 255))
        elif big_eyes:
            eye_big(L); eye_big(Rr)
            if expr == "miedo":
                d.line([L - 70, ey - 125, L + 40, ey - 150], fill=K, width=lw)
                d.line([Rr + 70, ey - 125, Rr - 40, ey - 150], fill=K, width=lw)
        elif expr in ("sospecha", "presumido"):
            eye_default(L, 0.45); eye_default(Rr, 0.45)
        elif expr == "malvado":
            for cx, sg in ((L, 1), (Rr, -1)):
                if closed:
                    d.line([cx - 45, ey + 10, cx + 45, ey + 10], fill=K, width=lw); continue
                d.polygon([(cx - 60, ey - 30 + sg * 0 - (25 if sg < 0 else 0)), (cx + 60, ey - 30 - (25 if sg > 0 else 0)),
                           (cx + 45, ey + 35), (cx - 45, ey + 35)], fill=W_, outline=K, width=lw)
                _ell(d, cx + sg * 8, ey + 8, 20, 22, fill=(170, 40, 255, 255))
            d.line([L - 75, ey - 120, L + 55, ey - 55], fill=K, width=lw + 10)
            d.line([Rr + 75, ey - 120, Rr - 55, ey - 55], fill=K, width=lw + 10)
        elif expr in ("poder", "dorado"):
            gc = (140, 230, 255, 160) if expr == "poder" else (255, 200, 40, 190)
            gi = (235, 252, 255, 255) if expr == "poder" else (255, 248, 200, 255)
            for cx in (L, Rr):
                _ell(d, cx, ey, 62, 70, fill=gc)
                _ell(d, cx, ey, 44, 54, fill=gi)
            d.line([L - 70, ey - 110, L + 55, ey - 78], fill=K, width=lw + 8)
            d.line([Rr + 70, ey - 110, Rr - 55, ey - 78], fill=K, width=lw + 8)
        elif expr == "pensativo":
            eye_default(L, look=(18, -22)); eye_default(Rr, look=(18, -22))
        elif expr in ("de_lado", "incomodo"):
            eye_default(L, 0.2 if expr == "de_lado" else 0.0, look=(-30, 10)); eye_default(Rr, 0.2 if expr == "de_lado" else 0.0, look=(-30, 10))
        elif expr == "mareado":
            for cx in (L, Rr):
                d.line([cx - 45, ey - 45, cx + 45, ey + 45], fill=K, width=lw + 6)
                d.line([cx - 45, ey + 45, cx + 45, ey - 45], fill=K, width=lw + 6)
        elif expr == "mueca":
            for cx, sg in ((L, 1), (Rr, -1)):
                d.line([cx - sg * 50, ey - 40, cx + sg * 40, ey, cx - sg * 50, ey + 40], fill=K, width=lw + 6, joint="curve")
        else:
            eye_default(L); eye_default(Rr)
        if expr in ("enojado",):
            d.line([L - 60, ey - 120, L + 50, ey - 75], fill=K, width=lw + 8)
            d.line([Rr + 60, ey - 120, Rr - 50, ey - 75], fill=K, width=lw + 8)
        if expr == "de_lado":
            d.line([L - 55, ey - 105, L + 45, ey - 110], fill=K, width=lw)
            d.line([Rr + 55, ey - 140, Rr - 45, ey - 125], fill=K, width=lw)
        if expr == "mueca":
            d.line([L - 60, ey - 105, L + 50, ey - 80], fill=K, width=lw + 6)
            d.line([Rr + 60, ey - 105, Rr - 50, ey - 80], fill=K, width=lw + 6)
        if expr in ("triste", "nervioso", "incomodo"):
            d.line([L - 55, ey - 85, L + 45, ey - 115], fill=K, width=lw)
            d.line([Rr + 55, ey - 85, Rr - 45, ey - 115], fill=K, width=lw)
        if expr == "sospecha":
            d.line([L - 55, ey - 100, L + 50, ey - 95], fill=K, width=lw)
            d.line([Rr + 55, ey - 120, Rr - 50, ey - 95], fill=K, width=lw)
        if expr == "nervioso":
            d.polygon([(Rr + 150, ey - 150), (Rr + 120, ey - 60), (Rr + 180, ey - 60)], fill=(110, 190, 255, 255))
            _ell(d, Rr + 150, ey - 60, 30, 30, fill=(110, 190, 255, 255))
        if expr == "amor":
            for cx in (L - 40, Rr + 40):
                _ell(d, cx, ey + 120, 60, 30, fill=(255, 120, 140, 120))
        elif expr not in ("muerto", "poder", "dorado", "malvado", "mareado", "monstruo"):   # mejillas
            for cx in (L - 45, Rr + 45):
                _ell(d, cx, ey + 135, 52, 26, fill=(255, 130, 120, 60))

        # ---- boca
        my = 690
        def open_mouth(w=120, h=110, y=my):
            d.chord([ex - w, y - h, ex + w, y + h], 0, 180, fill=RED, outline=K, width=lw)
            d.chord([ex - w * 0.55, y + h * 0.25, ex + w * 0.55, y + h * 0.95], 180, 360, fill=TONG)
            d.chord([ex - w, y - h, ex + w, y + h], 0, 180, outline=K, width=lw)
            d.line([ex - w, y, ex + w, y], fill=K, width=lw)
        if expr == "malvado":
            w_, h_ = 150, 90 if talk else 70
            d.chord([ex - w_, my - h_ - 20, ex + w_, my + h_], 0, 180, fill=W_, outline=K, width=lw)
            d.line([ex - w_ + 10, my - 10, ex + w_ - 10, my - 10], fill=K, width=lw)
            for x in range(-100, 101, 50):
                d.line([ex + x, my - 10, ex + x * 0.8, my + h_ - 10], fill=K, width=8)
        elif expr in ("poder", "dorado"):
            if talk: open_mouth(100, 80)
            else: d.line([ex - 80, my, ex + 80, my - 6], fill=K, width=lw + 4)
        elif expr in ("shock", "miedo", "asustado"):
            h = 120 if talk else 100
            _ell(d, ex, my + 20, 78, h, fill=RED, outline=K, width=lw)
            _ell(d, ex, my + 20 + h * 0.55, 45, h * 0.3, fill=TONG)
            _ell(d, ex, my + 20, 78, h, outline=K, width=lw)
        elif expr in ("risa", "celebrar"):
            open_mouth(150, 150 if talk else 130, my - 40)
        elif expr == "mareado":
            pts = [(ex - 110 + i * 27.5, my + (12 if i % 2 else -12)) for i in range(9)]
            d.line(pts, fill=K, width=lw, joint="curve")
            d.chord([ex + 10, my - 10, ex + 90, my + 110], 0, 180, fill=TONG, outline=K, width=lw - 4)
        elif expr in ("incomodo", "mueca"):
            w_, h_ = (130, 48 if talk else 36) if expr == "incomodo" else (115, 44)
            y_ = my + (10 if expr == "incomodo" else 0)
            d.rounded_rectangle([ex - w_, y_ - h_, ex + w_, y_ + h_], 26, fill=W_, outline=K, width=lw)
            d.line([ex - w_ + 14, y_, ex + w_ - 14, y_], fill=K, width=8)
            for x in range(-w_ + 45, w_ - 30, 45):
                d.line([ex + x, y_ - h_ + 8, ex + x, y_ + h_ - 8], fill=K, width=7)
        elif talk:
            if expr in ("triste", "llorar", "enojado"):
                w, h = 95, 70
                d.chord([ex - w, my - h + 30, ex + w, my + h + 30], 180, 360, fill=RED, outline=K, width=lw)
                d.line([ex - w, my + 30, ex + w, my + 30], fill=K, width=lw)
                if expr == "enojado":
                    d.rectangle([ex - w + 20, my - 15, ex + w - 20, my + 10], fill=W_)
            else:
                open_mouth(125, 118) if talk == 2 else open_mouth(105, 85)
        else:
            if expr in ("feliz", "amor"):
                d.arc([ex - 140, my - 170, ex + 140, my + 60], 25, 155, fill=K, width=lw + 4)
            elif expr in ("triste", "llorar"):
                d.arc([ex - 110, my - 10, ex + 110, my + 120], 205, 335, fill=K, width=lw + 2)
            elif expr == "enojado":
                d.rounded_rectangle([ex - 100, my - 30, ex + 100, my + 30], 12, fill=W_, outline=K, width=lw)
                for x in (-50, 0, 50):
                    d.line([ex + x, my - 30, ex + x, my + 30], fill=K, width=8)
            elif expr in ("sospecha", "pensativo"):
                d.line([ex - 50, my + 10, ex + 70, my - 5], fill=K, width=lw + 2)
            elif expr == "presumido":
                d.arc([ex - 30, my - 120, ex + 160, my + 30], 30, 120, fill=K, width=lw + 4)
            elif expr in ("nervioso", "muerto"):
                pts = [(ex - 100 + i * 25, my + (14 if i % 2 else -14)) for i in range(9)]
                d.line(pts, fill=K, width=lw, joint="curve")
            elif expr == "dormido":
                _ell(d, ex, my, 26, 30, outline=K, width=lw)
            elif expr == "de_lado":
                d.line([ex - 90, my + 5, ex + 10, my + 15], fill=K, width=lw + 2)
            else:  # normal
                d.arc([ex - 110, my - 120, ex + 110, my + 40], 30, 150, fill=K, width=lw + 2)

    # ---- extras
    if "lentes" in extras:
        for cx in (L, Rr):
            d.rounded_rectangle([cx - 92, ey - 80, cx + 92, ey + 70], 34, outline=K, width=22)
        d.line([L + 92, ey - 20, Rr - 92, ey - 20], fill=K, width=20)
    if "bigote" in extras:
        d.chord([ex - 150, my - 140, ex, my - 30], 180, 360, fill=(60, 35, 20, 255))
        d.chord([ex, my - 140, ex + 150, my - 30], 180, 360, fill=(60, 35, 20, 255))
    if "mascara" in extras:
        d.rounded_rectangle([L - 160, ey - 110, Rr + 160, ey + 90], 60, fill=(20, 20, 25, 255))
        for cx in (L, Rr):
            _ell(d, cx, ey - 5, 60, 48, fill=(0, 0, 0, 0))
        im2 = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d2 = ImageDraw.Draw(im2)
        d2.rounded_rectangle([L - 160, ey - 110, Rr + 160, ey + 90], 60, fill=(20, 20, 25, 255))
        for cx in (L, Rr):
            _ell(d2, cx, ey - 5, 62, 50, fill=(0, 0, 0, 0))
        tmp = Image.new("RGBA", (N, N), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp)
        face2 = im.copy()
        im = Image.alpha_composite(face2, im2)
        # volver a dibujar ojos sobre la máscara
        d = ImageDraw.Draw(im)
        if not closed:
            for cx in (L, Rr):
                _ell(d, cx, ey, 30, 46, fill=W_); _ell(d, cx, ey, 16, 24, fill=K)
    if "pecas" in extras:
        for cx in (L, Rr):
            for i in range(4):
                _ell(d, cx + (i - 1.5) * 28, ey + 120 + (i % 2) * 14, 8, 8, fill=(170, 100, 60, 200))
    return im

# ---------------------------------------------------------------- caras nuevas (más expresivas)
CARAS_NUEVAS = ("monstruo", "emocionado", "carcajada", "guiño", "furia", "asco", "hambre", "aburrido", "confundido", "terror",
                "beso", "dinero", "llanto", "travieso", "orgulloso", "verguenza", "decidido")

def _cara_nueva(d, expr, talk, closed, L, Rr, ex, ey, lw):
    K = (18, 18, 18, 255); W_ = (255, 255, 255, 255); RED = (225, 45, 40, 255); TONG = (255, 120, 120, 255)
    my = 690
    def estrella(cx, cy, r, col):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        d.polygon(pts, fill=col, outline=K, width=10)
    def ojo(cx, rx=36, ry=60, look=(0, 0), brillo=True):
        if closed: d.arc([cx - 46, ey - 20, cx + 46, ey + 40], 200, 340, fill=K, width=lw); return
        _ell(d, cx + look[0], ey + look[1], rx, ry, fill=K)
        if brillo:
            _ell(d, cx + 12 + look[0], ey - 24 + look[1], 13, 16, fill=W_)
            _ell(d, cx - 12 + look[0], ey + 22 + look[1], 6, 7, fill=(255, 255, 255, 200))
    def ojo_blanco(cx, rx=80, ry=90, pupila=14, look=(0, 0)):
        if closed: d.line([cx - 55, ey, cx + 55, ey], fill=K, width=lw); return
        _ell(d, cx, ey - 5, rx, ry, fill=W_, outline=K, width=lw)
        _ell(d, cx + look[0], ey - 5 + look[1], pupila, pupila, fill=K)
    def ceja(cx, a, b, grosor=0):          # a, b: alturas relativas de los extremos interior/exterior
        sg = 1 if cx > ex else -1
        d.line([cx - sg * 45, ey - 110 + a, cx + sg * 55, ey - 110 + b], fill=K, width=lw + grosor)
    def boca_abierta(w=120, h=110, y=my):
        d.chord([ex - w, y - h, ex + w, y + h], 0, 180, fill=RED, outline=K, width=lw)
        d.chord([ex - w * 0.55, y + h * 0.25, ex + w * 0.55, y + h * 0.95], 180, 360, fill=TONG)
        d.chord([ex - w, y - h, ex + w, y + h], 0, 180, outline=K, width=lw)
        d.line([ex - w, y, ex + w, y], fill=K, width=lw)
    def dientes_apretados(w=120, h=40, y=my):
        d.rounded_rectangle([ex - w, y - h, ex + w, y + h], 22, fill=W_, outline=K, width=lw)
        d.line([ex - w + 12, y, ex + w - 12, y], fill=K, width=8)
        for x in range(-w + 40, w - 20, 40): d.line([ex + x, y - h + 6, ex + x, y + h - 6], fill=K, width=7)
    def rubor(alfa=110, rayas=False):
        for cx in (L - 45, Rr + 45):
            _ell(d, cx, ey + 135, 62, 30, fill=(255, 110, 110, alfa))
            if rayas:
                for k in (-25, 0, 25): d.line([cx + k - 10, ey + 120, cx + k + 10, ey + 150], fill=(200, 60, 60, 255), width=8)
    if expr == "monstruo":                 # villano: ojos enormes que brillan y sonrisa de dientes afilados
        for cx in (L, Rr):
            _ell(d, cx, ey, 92, 92, fill=(255, 190, 40, 255))
            _ell(d, cx, ey, 60, 60, fill=(255, 240, 150, 255))
            _ell(d, cx, ey, 14, 48 if not closed else 6, fill=(30, 10, 0, 255))
            sg = 1 if cx > ex else -1
            d.line([cx - sg * 90, ey - 150, cx + sg * 70, ey - 105], fill=(10, 5, 15, 255), width=lw + 16)
        w_ = 210; y0 = my - 40; h_ = 120 if talk else 80
        d.chord([ex - w_, y0 - h_, ex + w_, y0 + h_], 0, 180, fill=(20, 5, 10, 255))
        n_ = 9
        for k in range(n_):
            x0 = ex - w_ + k * (2 * w_ / n_); x1 = x0 + 2 * w_ / n_
            d.polygon([(x0, y0), (x1, y0), ((x0 + x1) / 2, y0 + 55)], fill=(245, 240, 225, 255))
            if talk:
                d.polygon([(x0 + 10, y0 + h_ * 0.9), (x1 - 10, y0 + h_ * 0.9), ((x0 + x1) / 2, y0 + h_ * 0.9 - 40)], fill=(245, 240, 225, 255))
        return
    if expr == "emocionado":
        estrella(L, ey, 78, (255, 210, 40, 255)); estrella(Rr, ey, 78, (255, 210, 40, 255))
        ceja(L, -20, -30); ceja(Rr, -20, -30)
        boca_abierta(150, 140 if talk else 125, my - 30); rubor(80)
    elif expr == "carcajada":
        for cx in (L, Rr):
            d.line([cx - 55, ey + 15, cx, ey - 35, cx + 55, ey + 15], fill=K, width=lw + 6, joint="curve")
            d.polygon([(cx + 60, ey + 10), (cx + 85, ey + 75), (cx + 40, ey + 75)], fill=(110, 190, 255, 255))
            _ell(d, cx + 62, ey + 85, 24, 22, fill=(110, 190, 255, 255))
        boca_abierta(160, 155, my - 40)
    elif expr == "guiño":
        ojo(Rr); d.line([L - 55, ey + 5, L + 50, ey - 5], fill=K, width=lw + 6)
        ceja(Rr, -10, -25); ceja(L, 10, 15)
        d.arc([ex - 40, my - 130, ex + 150, my + 30], 25, 125, fill=K, width=lw + 4)
        if talk: boca_abierta(95, 70)
        else: d.chord([ex + 40, my - 10, ex + 110, my + 70], 0, 180, fill=TONG, outline=K, width=lw - 4)
    elif expr == "furia":
        for cx in (L, Rr): ojo_blanco(cx, 62, 50, 13)
        ceja(L, 40, -20, 14); ceja(Rr, 40, -20, 14)
        dientes_apretados(140, 55 if talk else 45)
        for k, (x, y) in enumerate(((760, 210), (790, 240))):       # vena
            d.arc([x - 40, y - 40, x + 40, y + 40], 200 + k * 90, 320 + k * 90, fill=(170, 20, 20, 255), width=16)
    elif expr == "asco":
        for cx in (L, Rr):
            d.line([cx - 50, ey - 5, cx + 50, ey + 5], fill=K, width=lw + 6)
        ceja(L, 25, -10, 6); ceja(Rr, 25, -10, 6)
        pts = [(ex - 110 + i * 27.5, my + (16 if i % 2 else -16)) for i in range(9)]
        d.line(pts, fill=K, width=lw, joint="curve")
        d.chord([ex - 30, my, ex + 60, my + 120], 0, 180, fill=(150, 210, 110, 255), outline=K, width=lw - 4)
    elif expr == "hambre":
        for cx in (L, Rr):
            if closed: d.line([cx - 50, ey, cx + 50, ey], fill=K, width=lw); continue
            _ell(d, cx, ey, 60, 72, fill=K)
            _ell(d, cx + 18, ey - 26, 22, 26, fill=W_); _ell(d, cx - 18, ey + 24, 12, 12, fill=W_)
        ceja(L, -15, -25); ceja(Rr, -15, -25)
        boca_abierta(120, 95)
        d.rounded_rectangle([ex + 80, my + 20, ex + 115, my + 190], 16, fill=(150, 205, 255, 230))
        _ell(d, ex + 97, my + 195, 26, 26, fill=(150, 205, 255, 230))
    elif expr == "aburrido":
        for cx in (L, Rr):
            if closed: d.line([cx - 50, ey, cx + 50, ey], fill=K, width=lw); continue
            _ell(d, cx, ey + 12, 36, 42, fill=K)
            d.rectangle([cx - 60, ey - 60, cx + 60, ey + 8], fill=(0, 0, 0, 0))
            d.line([cx - 52, ey + 8, cx + 52, ey + 8], fill=K, width=lw)
        if talk: boca_abierta(70, 45)
        else: d.line([ex - 70, my + 10, ex + 60, my + 18], fill=K, width=lw + 2)
    elif expr == "confundido":
        ojo(L, 30, 46); ojo(Rr, 40, 66)
        ceja(L, 15, 25); d.arc([Rr - 60, ey - 190, Rr + 60, ey - 90], 200, 340, fill=K, width=lw)
        pts = [(ex - 90 + i * 30, my + 10 + (12 if i % 2 else -12)) for i in range(7)]
        if talk: boca_abierta(70, 55)
        else: d.line(pts, fill=K, width=lw, joint="curve")
    elif expr == "terror":
        for cx in (L, Rr): ojo_blanco(cx, 86, 100, 10)
        for x in range(260, 780, 70): d.line([x, 120, x, 280], fill=(90, 110, 220, 150), width=12)
        h = 130 if talk else 115
        pts = [(ex - 90 + i * 22.5, my - 20 + (10 if i % 2 else -10)) for i in range(9)]
        _ell(d, ex, my + 30, 80, h, fill=(60, 10, 20, 255), outline=K, width=lw)
        d.line(pts, fill=W_, width=10)
    elif expr == "beso":
        for cx in (L, Rr): d.arc([cx - 50, ey - 20, cx + 50, ey + 50], 200, 340, fill=K, width=lw + 2)
        _ell(d, ex + 20, my, 48, 40, fill=(230, 60, 90, 255), outline=K, width=lw)
        d.line([ex - 5, my, ex + 45, my], fill=K, width=8)
        rubor(150)
    elif expr == "dinero":
        f = _font(200)
        for cx in (L, Rr): d.text((cx, ey), "$", font=f, fill=(40, 170, 70, 255), anchor="mm", stroke_width=10, stroke_fill=K)
        boca_abierta(150, 120, my - 20) if talk else d.arc([ex - 150, my - 190, ex + 150, my + 70], 25, 155, fill=K, width=lw + 6)
    elif expr == "llanto":
        for cx in (L, Rr):
            d.line([cx - 50, ey - 10, cx + 50, ey + 10], fill=K, width=lw + 4)
            d.polygon([(cx - 30, ey + 10), (cx + 30, ey + 10), (cx + 55, 1024), (cx - 55, 1024)], fill=(90, 170, 255, 220))
        ceja(L, -35, 15); ceja(Rr, -35, 15)
        d.polygon([(ex - 120, my + 90), (ex - 80, my - 40), (ex + 80, my - 40), (ex + 120, my + 90)], fill=RED, outline=K, width=lw)
        d.chord([ex - 60, my + 30, ex + 60, my + 110], 180, 360, fill=TONG)
    elif expr == "travieso":
        ojo(L, look=(-16, 6)); ojo(Rr, look=(-16, 6))
        ceja(L, 15, 10); d.line([Rr - 45, ey - 150, Rr + 60, ey - 120], fill=K, width=lw + 4)
        d.chord([ex - 110, my - 60, ex + 140, my + 60], 0, 180, fill=W_, outline=K, width=lw)
        d.line([ex - 105, my, ex + 135, my - 4], fill=K, width=8)
    elif expr == "orgulloso":
        for cx in (L, Rr): d.arc([cx - 50, ey - 30, cx + 50, ey + 40], 200, 340, fill=K, width=lw + 4)
        ceja(L, -10, -30); ceja(Rr, -10, -30)
        d.arc([ex - 150, my - 190, ex + 150, my + 60], 25, 155, fill=K, width=lw + 6)
        for (x, y, r) in ((800, 260, 40), (860, 340, 24)): estrella(x, y, r, (255, 230, 120, 255))
    elif expr == "verguenza":
        ojo(L, 30, 46, look=(0, 22)); ojo(Rr, 30, 46, look=(0, 22))
        ceja(L, -25, 10); ceja(Rr, -25, 10)
        rubor(170, rayas=True)
        pts = [(ex - 60 + i * 20, my + 20 + (8 if i % 2 else -8)) for i in range(7)]
        d.line(pts, fill=K, width=lw - 2, joint="curve")
    elif expr == "decidido":
        for cx in (L, Rr):
            if closed: d.line([cx - 50, ey, cx + 50, ey], fill=K, width=lw); continue
            _ell(d, cx, ey + 6, 40, 52, fill=K); d.rectangle([cx - 60, ey - 70, cx + 60, ey - 22], fill=(0, 0, 0, 0))
            d.line([cx - 52, ey - 22, cx + 52, ey - 22], fill=K, width=lw)
            _ell(d, cx + 12, ey + 4, 11, 13, fill=W_)
        ceja(L, 30, -5, 10); ceja(Rr, 30, -5, 10)
        if talk: boca_abierta(100, 70)
        else: d.line([ex - 80, my + 10, ex + 80, my], fill=K, width=lw + 6)

def shirt_img(style, col, col2, skin):
    """Textura frontal del torso (1024x1024). Base del torso = color de camisa."""
    N = 1024
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = tuple(int(v * 255) for v in hexcol(col)); c2 = tuple(int(v * 255) for v in hexcol(col2))
    sk = tuple(int(v * 255) for v in hexcol(skin))
    dark = tuple(int(v * 0.72) for v in c) + (255,)
    fold = (0, 0, 0, 38)
    # pliegues suaves
    for x0, x1 in ((300, 360), (660, 720)):
        d.line([(x0, 700), (x1, 1010)], fill=fold, width=10)
    if style in ("camiseta", "rayas", "deporte"):
        d.chord([400, -110, 624, 120], 0, 180, fill=sk + (255,))
        d.arc([392, -118, 632, 128], 0, 180, fill=dark, width=18)
        if style == "rayas":
            for y in range(170, 1000, 150):
                d.rectangle([0, y, N, y + 60], fill=c2 + (255,))
        if style == "deporte":
            f = _font(380)
            d.text((512, 560), "7", font=f, fill=c2 + (255,), anchor="mm", stroke_width=14, stroke_fill=(255, 255, 255, 255))
    elif style == "sudadera":
        d.polygon([(330, 0), (694, 0), (512, 230)], fill=dark)
        d.polygon([(380, 0), (644, 0), (512, 160)], fill=sk + (255,))
        # cordones y bolsillo canguro son 3D (Character.build); aquí solo costuras suaves
        for y in (330, 520):
            d.line([(150, y + 300), (874, y + 300)], fill=tuple(int(v * 0.93) for v in c) + (255,), width=4)
    elif style == "camisa":
        d.polygon([(420, 0), (604, 0), (512, 170)], fill=sk + (255,))
        d.polygon([(330, 0), (480, 0), (512, 170), (400, 210)], fill=tuple(min(255, int(v * 1.1)) for v in c) + (255,), outline=dark)
        d.polygon([(694, 0), (544, 0), (512, 170), (624, 210)], fill=tuple(min(255, int(v * 1.1)) for v in c) + (255,), outline=dark)
        for y in range(260, 1000, 150):
            _ell(d, 512, y, 16, 16, fill=dark)
        d.line([(512, 170), (512, 1024)], fill=dark, width=6)
        d.rectangle([600, 300, 760, 440], outline=dark, width=8)
    elif style in ("traje", "policia"):
        shirt = (245, 245, 245, 255) if style == "traje" else tuple(int(v * 1.15) for v in c) + (255,)
        d.polygon([(380, 0), (644, 0), (512, 560)], fill=shirt)
        d.polygon([(470, 40), (554, 40), (540, 110), (484, 110)], fill=c2 + (255,))
        d.polygon([(484, 110), (540, 110), (566, 470), (512, 540), (458, 470)], fill=c2 + (255,))
        lap = tuple(int(v * 0.85) for v in c) + (255,)
        d.polygon([(380, 0), (512, 560), (420, 420), (300, 120)], fill=lap)
        d.polygon([(644, 0), (512, 560), (604, 420), (724, 120)], fill=lap)
        for y in (650, 820):
            _ell(d, 512, y, 18, 18, fill=(30, 30, 30, 255))
        if style == "policia":
            d.polygon([(700, 300), (790, 300), (800, 380), (745, 430), (690, 380)], fill=(240, 200, 60, 255), outline=(150, 110, 20, 255))
            _ell(d, 745, 360, 20, 20, outline=(150, 110, 20, 255), width=6)
            d.rectangle([230, 330, 360, 430], outline=lap, width=10)
    elif style == "vestido":
        d.chord([400, -110, 624, 120], 0, 180, fill=sk + (255,))
        d.rectangle([0, 820, N, 880], fill=c2 + (255,))
        for (x, y) in ((260, 400), (760, 300), (500, 620), (300, 760), (720, 700)):
            _ell(d, x, y, 34, 34, fill=c2 + (200,))
    elif style == "delantal":
        d.chord([400, -110, 624, 120], 0, 180, fill=sk + (255,))
        d.rounded_rectangle([280, 250, 744, 1024], 40, fill=(250, 250, 250, 255), outline=(200, 200, 200, 255), width=8)
        d.rectangle([380, 600, 644, 760], outline=(200, 200, 200, 255), width=8)
    elif style == "doctor":
        d.polygon([(400, 0), (624, 0), (512, 380)], fill=c2 + (255,))
        d.line([(512, 380), (512, 1024)], fill=(200, 200, 200, 255), width=8)
        d.rectangle([640, 330, 780, 470], outline=(200, 200, 200, 255), width=8)
        d.line([(380, 120), (330, 520)], fill=(40, 40, 40, 255), width=14)
        d.line([(644, 120), (690, 520)], fill=(40, 40, 40, 255), width=14)
        _ell(d, 690, 545, 34, 34, fill=(160, 160, 170, 255))
    return im

def sign_img(text, w, h, bg="#f4f4f0", fg="#151515", border="#1a1a1a", font=None, emissive=False):
    """Cartel con texto ajustado automáticamente (aspecto w:h)."""
    Wp = 1024; Hp = max(64, int(1024 * h / w))
    im = Image.new("RGBA", (Wp, Hp), hexcol_255(bg) + (255,)); d = ImageDraw.Draw(im)
    bw = max(10, int(min(Wp, Hp) * 0.04))
    if border:
        d.rectangle([bw // 2, bw // 2, Wp - bw // 2, Hp - bw // 2], outline=hexcol_255(border) + (255,), width=bw)
    lines = text.upper().split("\n")
    # encuentra tamaño que cabe
    best = None
    for sz in range(int(Hp * 0.6), 12, -4):
        f = _font(sz, font or FONT_SIGN)
        wrapped = []
        for ln in lines:
            words = ln.split(); cur = ""
            for wd in words:
                tst = (cur + " " + wd).strip()
                if d.textlength(tst, font=f) <= Wp * 0.86: cur = tst
                else:
                    if cur: wrapped.append(cur)
                    cur = wd
            wrapped.append(cur)
        lh = sz * 1.12
        if all(d.textlength(x, font=f) <= Wp * 0.88 for x in wrapped) and lh * len(wrapped) <= Hp * 0.8:
            best = (f, wrapped, lh); break
    if best:
        f, wrapped, lh = best
        y0 = Hp / 2 - lh * len(wrapped) / 2 + lh / 2
        for i, ln in enumerate(wrapped):
            d.text((Wp / 2, y0 + i * lh), ln, font=f, fill=hexcol_255(fg) + (255,), anchor="mm")
    return im

FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
if not os.path.exists(FONT_MONO):
    FONT_MONO = FONT_SIGN

def poster_img(kind, w=600, h=820):
    """Pósters originales dibujados por código para habitaciones: planeta, montaña, cohete."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    if kind == "planeta":
        for y in range(h):
            k = y / h; d.line([(0, y), (w, y)], fill=(int(20 + 40 * k), int(16 + 20 * k), int(60 + 70 * k)))
        rr = random.Random(3)
        for _ in range(90): x, y = rr.uniform(0, w), rr.uniform(0, h); d.point((x, y), fill=(255, 255, 255))
        d.ellipse([w * 0.18, h * 0.22, w * 0.82, h * 0.69], fill=(240, 140, 70))
        d.ellipse([w * 0.3, h * 0.3, w * 0.62, h * 0.5], fill=(255, 175, 100))
        d.arc([w * 0.02, h * 0.38, w * 0.98, h * 0.55], 160, 380, fill=(255, 225, 160), width=14)
        d.polygon([(w * 0.7, h * 0.86), (w * 0.76, h * 0.72), (w * 0.82, h * 0.86)], fill=(235, 235, 240))
        d.rectangle([w * 0.735, h * 0.86, w * 0.785, h * 0.92], fill=(255, 140, 40))
    elif kind == "montana":
        for y in range(h):
            k = y / h; d.line([(0, y), (w, y)], fill=(int(255 - 60 * k), int(150 + 40 * k), int(120 + 90 * k)))
        d.ellipse([w * 0.55, h * 0.18, w * 0.8, h * 0.36], fill=(255, 236, 170))
        d.polygon([(0, h), (w * 0.35, h * 0.45), (w * 0.7, h), ], fill=(70, 60, 110))
        d.polygon([(w * 0.3, h), (w * 0.68, h * 0.52), (w, h * 0.85), (w, h)], fill=(50, 45, 90))
        d.polygon([(w * 0.35, h * 0.45), (w * 0.29, h * 0.55), (w * 0.41, h * 0.55)], fill=(245, 245, 250))
    d.rectangle([0, 0, w - 1, h - 1], outline=(250, 250, 250, 255), width=18)
    return im

def _latido_img(w=512, h=360):
    im = Image.new("RGBA", (w, h), (8, 20, 16, 255)); d = ImageDraw.Draw(im)
    for x in range(0, w, 32): d.line([(x, 0), (x, h)], fill=(20, 50, 40, 255), width=2)
    for y in range(0, h, 32): d.line([(0, y), (w, y)], fill=(20, 50, 40, 255), width=2)
    pts = []
    for x in range(0, w, 4):
        u = (x % 170) / 170
        y = h * 0.55 - (120 if 0.42 < u < 0.46 else -50 if 0.46 <= u < 0.5 else 18 if 0.2 < u < 0.28 else 0)
        pts.append((x, y))
    d.line(pts, fill=(60, 255, 140, 255), width=8)
    d.text((w - 150, 20), "72", font=_font(80), fill=(60, 255, 140, 255))
    return im

def screen_img(text, bg="#11151c", fg="#3dff7a"):
    """Pantalla de ordenador tipo terminal (texto tal cual, alineado a la izquierda). '\\n' separa líneas."""
    Wp, Hp = 1024, 640
    im = Image.new("RGBA", (Wp, Hp), hexcol_255(bg) + (255,)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, Wp, 46], fill=(40, 44, 52, 255))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse([18 + i * 38, 12, 42 + i * 38, 36], fill=c + (255,))
    lines = text.split("\n")
    sz = 64
    f = _font(sz, FONT_MONO)
    while sz > 20 and (max(d.textlength(l, font=f) for l in lines) > Wp - 70 or len(lines) * sz * 1.25 > Hp - 90):
        sz -= 4; f = _font(sz, FONT_MONO)
    y = 80
    for ln in lines:
        col = fg
        if ln.startswith("!"): ln, col = ln[1:], "#ff4d4d"
        d.text((36, y), ln, font=f, fill=hexcol_255(col) + (255,))
        y += sz * 1.25
    return im


def hexcol_255(c):
    return tuple(int(round(v * 255)) for v in hexcol(c))

# ============================================================ personaje
EXPR_ALIAS = {"cansado": "triste", "sorprendido": "shock", "sorpresa": "shock", "contento": "feliz", "alegre": "feliz",
              "asustado": "miedo", "furioso": "enojado", "enfadado": "enojado", "llorando": "llorar", "riendo": "risa",
              "enamorado": "amor", "pensando": "pensativo", "malvado": "presumido",
              "serio": "sospecha", "dormida": "dormido", "muerta": "muerto", "malo": "malvado", "villano": "malvado",
              "brillo": "poder", "poderoso": "poder",
              "sideeye": "de_lado", "estrellas": "emocionado", "wow": "emocionado", "risa_llorar": "carcajada",
              "guino": "guiño", "rabia": "furia", "ira": "furia", "asqueado": "asco", "hambriento": "hambre",
              "aburrida": "aburrido", "panico_total": "terror", "aterrado": "terror", "besito": "beso", "rico": "dinero",
              "llorar_fuerte": "llanto", "pillo": "travieso", "orgullosa": "orgulloso", "vergüenza": "verguenza",
              "avergonzado": "verguenza", "determinado": "decidido", "incómodo": "incomodo", "awkward": "incomodo", "dizzy": "mareado", "wince": "mueca"}

DISFRACES = ("rana", "dino", "gato", "tiburon", "oso")

SKINS = {"clara": "#f3d2b3", "media": "#d9a37a", "morena": "#8d5a3b", "oscura": "#5b3a29", "amarilla": "#f5cd30"}

DEFAULT = dict(nombre="", piel="clara", pelo="despeinado", color_pelo="#3a2416", camisa="camiseta",
               color_camisa="#2f9e57", color2="#1f2f6b", pantalon="#2c3e70", zapatos="#f0f0f0",
               sombrero=None, color_sombrero=None, accesorios=[], mangas="cortas", escala=1.0)

class Character:
    # dimensiones (metros)
    HEAD = (0.62, 0.6, 0.6)
    TORSO = (0.92, 0.86, 0.46)
    ARM_W, ARM_D = 0.36, 0.42
    LEG_W, LEG_D = 0.42, 0.44
    HIP_Y = 0.92

    def __init__(self, cid, spec):
        s = dict(DEFAULT); s.update(spec or {})
        self.id = cid; self.s = s
        self.nombre = s["nombre"] or cid
        skin = s["piel"]; self.skin = SKINS.get(skin, skin)
        self.scale = float(s.get("escala", 1.0))
        rng = random.Random(hash(cid) & 0xffff)
        self.hair_var = [(rng.uniform(-0.25, 0.25), rng.uniform(-0.2, 0.2)) for _ in range(8)]
        self.blink_off = rng.uniform(0, 3)
        self.glow = 0.0          # brillo del pelo (transformación)
        self.hold_color = None

    def face_layer(self, R, expr, talk, blink):
        expr = EXPR_ALIAS.get(expr, expr)
        ex = tuple(a for a in self.s["accesorios"] if a in ("lentes", "bigote", "mascara", "pecas"))
        key = ("face", expr, int(talk), bool(blink), ex)
        return R.layer(key, lambda: face_img(expr, talk, blink, ex))

    def shirt_layer(self, R):
        st = self.s["camisa"]
        key = ("shirt", st, self.s["color_camisa"], self.s["color2"], self.skin)
        return R.layer(key, lambda: shirt_img(st, self.s["color_camisa"], self.s["color2"], self.skin))

    # ---------------------------------------------------------------
    def build(self, R, out, root, pose, expr, talk, t):
        """root: matriz 4x4 en los pies. pose: dict de ángulos (radianes)."""
        s = self.s; P = pose.get
        sc = self.scale
        root = root @ S(sc, sc, sc) if sc != 1.0 else root
        skin, shirt, pants, shoes = self.skin, s["color_camisa"], s["pantalon"], s["zapatos"]
        long_sleeves = s["mangas"] == "largas" or s["camisa"] in ("sudadera", "traje", "policia", "doctor")
        fab = dict(pat="tela", spec=0.12, shin=20)
        base = root @ T(0, P("bob", 0.0), 0)
        # --- piernas
        for side, sx in (("l", 1), ("r", -1)):
            hip = base @ T(sx * 0.23, self.HIP_Y, 0) @ Rx(-P("hip_" + side, 0.0)) @ Rz(sx * P("hipz_" + side, 0.0))
            rbox(R, out, hip @ T(0, -0.23, 0), (self.LEG_W, 0.5, self.LEG_D), 0.07, pants, **fab)
            knee = hip @ T(0, -0.46, 0) @ Rx(P("knee_" + side, 0.0))
            rbox(R, out, knee @ T(0, -0.2, 0), (self.LEG_W * 0.97, 0.42, self.LEG_D * 0.97), 0.07, pants, **fab)
            rbox(R, out, knee @ T(0, -0.37, 0.05), (self.LEG_W * 1.02, 0.12, self.LEG_D * 1.2), 0.05, shoes, spec=0.3)
            rbox(R, out, knee @ T(0, -0.375, self.LEG_D * 0.5 + 0.06), (self.LEG_W * 0.98, 0.1, 0.14), 0.04,
                 "#f4f4f2" if shoes not in ("#f2f2f2", "#ffffff", "#f4f4f2") else "#d8d8d8", spec=0.3)   # puntera
            rbox(R, out, knee @ T(sx * self.LEG_W * 0.5, -0.36, 0.0), (0.012, 0.05, self.LEG_D * 0.7), 0.004,
                 s.get("color_raya", "#d33b3b"), spec=0.3)                                     # raya lateral
            rbox(R, out, knee @ T(0, -0.29, 0), (self.LEG_W * 1.0, 0.06, self.LEG_D * 1.0), 0.025,
                 tuple(min(1.0, v * 1.22 + 0.04) for v in hexcol(pants)), **fab)              # dobladillo vuelto
            rbox(R, out, hip @ T(sx * self.LEG_W * 0.5, -0.23, 0), (0.006, 0.46, 0.02), 0.002,
                 tuple(v * 0.75 for v in hexcol(pants)))                                       # costura lateral
            rbox(R, out, knee @ T(0, -0.445, 0.055), (self.LEG_W * 1.06, 0.04, self.LEG_D * 1.24), 0.015,
                 "#f2f0ea" if shoes not in ("#f2f2f2", "#ffffff") else "#3a3a3a", spec=0.2)   # suela
            rbox(R, out, knee @ T(0, -0.33, self.LEG_D * 0.62 + 0.05), (self.LEG_W * 0.7, 0.025, 0.02), 0.008,
                 "#f4f4f4", spec=0.1)   # cordones
        # --- torso
        tor = base @ T(0, self.HIP_Y, 0) @ Ry(P("twist", 0.0)) @ Rx(P("lean", 0.0)) @ Rz(P("sway", 0.0))
        tl = self.shirt_layer(R)
        rbox(R, out, tor @ T(0, self.TORSO[1] / 2, 0), self.TORSO, (0.1, 0.08, 0.1), shirt, tex=tl, **fab)
        if s["camisa"] == "sudadera":         # sudadera: bajo elástico, bolsillo canguro y capucha alrededor del cuello
            dk = tuple(v * 0.82 for v in hexcol(shirt))
            rbox(R, out, tor @ T(0, 0.05, 0), (self.TORSO[0] + 0.03, 0.11, self.TORSO[2] + 0.03), 0.04, dk, **fab)
            rbox(R, out, tor @ T(0, 0.27, self.TORSO[2] / 2 + 0.012), (0.56, 0.24, 0.03), 0.02,
                 tuple(v * 0.94 for v in hexcol(shirt)), **fab)
            rbox(R, out, tor @ T(0, 0.27, self.TORSO[2] / 2 + 0.028), (0.5, 0.012, 0.004), 0.0, dk)
            for sx in (1, -1):
                rbox(R, out, tor @ T(sx * 0.27, 0.86, -0.02) @ Rz(sx * 0.25), (0.14, 0.2, 0.42), 0.06, shirt, **fab)
                cord = tor @ T(sx * 0.09, self.TORSO[1] - 0.2, self.TORSO[2] / 2 + 0.03) @ Rz(sx * 0.06)
                rbox(R, out, cord, (0.022, 0.3, 0.022), 0.01, "#ededed", spec=0.2)
                rbox(R, out, cord @ T(0, -0.17, 0), (0.03, 0.05, 0.03), 0.01, "#9a9a9a", spec=0.8)
            rbox(R, out, tor @ T(0, 0.92, -0.16), (0.56, 0.16, 0.2), 0.07, shirt, **fab)
        elif s["camisa"] not in ("vestido",):   # cinturón con hebilla
            rbox(R, out, tor @ T(0, 0.04, 0), (self.TORSO[0] + 0.02, 0.09, self.TORSO[2] + 0.02), 0.03,
                 s.get("cinturon", "#3a2a20"), spec=0.4)
            rbox(R, out, tor @ T(0, 0.04, self.TORSO[2] / 2 + 0.012), (0.14, 0.08, 0.02), 0.01, "#d9b44a",
                 spec=1.2, shin=90)
        # cuello de la camiseta
        rbox(R, out, tor @ T(0, self.TORSO[1] - 0.01, 0), (0.46, 0.05, 0.34), 0.025,
             tuple(v * 0.85 for v in hexcol(shirt)), **fab)
        if s["camisa"] == "vestido":   # falda
            cyl(R, out, tor @ T(0, -0.12, 0), 0.62, 0.48, 0.42, shirt, seg=20, **fab)
        if s["camisa"] == "sudadera":  # capucha en la espalda
            rbox(R, out, tor @ T(0, 0.8, -0.3), (0.6, 0.3, 0.2), 0.08, shirt, **fab)
        if "mochila" in s["accesorios"]:
            rbox(R, out, tor @ T(0, 0.45, -0.36), (0.7, 0.62, 0.28), 0.08, s.get("color_mochila", "#d94040"), **fab)
        # --- brazos
        for side, sx in (("l", 1), ("r", -1)):
            sh = tor @ T(sx * (self.TORSO[0] / 2 + self.ARM_W / 2 + 0.01), self.TORSO[1] - 0.08, 0) \
                 @ Rz(sx * P("shz_" + side, 0.06)) @ Rx(-P("sh_" + side, 0.0)) @ Ry(sx * P("shy_" + side, 0.0))
            rbox(R, out, sh @ T(0, -0.2, 0), (self.ARM_W, 0.46, self.ARM_D), 0.07, shirt, **fab)
            el = sh @ T(0, -0.42, 0) @ Rx(-P("el_" + side, 0.0))
            if long_sleeves:
                rbox(R, out, el @ T(0, -0.13, 0), (self.ARM_W * 0.97, 0.28, self.ARM_D * 0.97), 0.07, shirt, **fab)
                rbox(R, out, el @ T(0, -0.27, 0), (self.ARM_W * 1.01, 0.06, self.ARM_D * 1.01), 0.025,
                     tuple(v * 0.85 for v in hexcol(shirt)), **fab)   # puño
            else:
                rbox(R, out, sh @ T(0, -0.37, 0), (self.ARM_W * 1.02, 0.06, self.ARM_D * 1.02), 0.025,
                     tuple(v * 0.88 for v in hexcol(shirt)), **fab)   # borde de manga
                rbox(R, out, el @ T(0, -0.14, 0), (self.ARM_W * 0.93, 0.3, self.ARM_D * 0.9), 0.07, skin, spec=0.2)
            # mano con pulgar
            hand = el @ T(0, -0.36, 0)
            rbox(R, out, hand, (self.ARM_W * 0.92, 0.17, self.ARM_D * 0.86), 0.07, skin, spec=0.22)
            rbox(R, out, hand @ T(-sx * self.ARM_W * 0.42, 0.02, self.ARM_D * 0.2) @ Rz(sx * 0.3), (0.07, 0.12, 0.08),
                 0.03, skin, spec=0.22)
            if side == "r" and P("hold"):
                self._held(R, out, el @ T(0, -0.44, 0.08), P("hold"), t)
        # --- cabeza
        neck = tor @ T(0, self.TORSO[1], 0) @ Ry(P("head_y", 0.0)) @ Rx(P("head_x", 0.0)) @ Rz(P("head_z", 0.0))
        head = neck @ T(0, 0.31, 0)
        blink = ((t + self.blink_off) % 3.3) < 0.12
        fl = self.face_layer(R, expr, talk, blink)
        rbox(R, out, head, self.HEAD, (0.25, 0.12, 0.25), skin, tex=fl, spec=0.22, shin=30,
             texemis=1.0 if expr in ("poder", "dorado", "monstruo") else 0.0)
        if s["sombrero"] not in DISFRACES:
            self._hair(R, out, head, s["pelo"], s["color_pelo"])
        if s["sombrero"]:
            self._hat(R, out, head, s["sombrero"], s.get("color_sombrero"))

    # ---- romperse en seis bloques (idea de popPieces de claude-animation-skills/roblox, MIT)
    # (pieza, posición local [m], velocidad inicial [m/s], giro final [grados], altura en reposo)
    PIECES = (("cabeza", (0, 2.3, 0), (-0.4, 6.9, -0.45), (-34, 14, 8), 0.30),
              ("torso", (0, 1.35, 0), (0.25, 4.8, -1.1), (-78, 8, 14), 0.23),
              ("brazo_i", (0.66, 1.45, 0), (0.6, 6.1, -0.1), (20, 30, 84), 0.19),
              ("brazo_d", (-0.66, 1.45, 0), (-1.25, 5.9, -0.4), (-30, -24, -72), 0.19),
              ("pierna_i", (0.23, 0.5, 0), (0.75, 4.9, 1.6), (-68, 40, 10), 0.22),
              ("pierna_d", (-0.23, 0.5, 0), (-0.05, 4.6, 2.3), (-74, -52, 0), 0.22))

    def build_pieces(self, R, out, x, z, yaw, a, expr, t, floor=0.0, G=17.0):
        """Dibuja al personaje deshecho en 6 bloques que saltan, caen, rebotan y se quedan meciéndose.
        a = segundos desde que se rompió."""
        if a < 0: return
        s = self.s; sc = self.scale
        skin, shirt, pants, shoes = self.skin, s["color_camisa"], s["pantalon"], s["zapatos"]
        fab = dict(pat="tela", spec=0.12, shin=20)
        base = T(x, 0, z) @ Ry(yaw)
        D = PI / 180
        for i, (name, at, v, rest, fh) in enumerate(self.PIECES):
            y0 = at[1] * sc; vy = v[1]; f = floor + fh * sc
            hit = (vy + math.sqrt(max(0.0, vy * vy + 2 * G * (y0 - f)))) / G
            b = a - hit; k = min(1.0, max(0.0, a / hit))
            go = a if b < 0 else hit + (1 - math.exp(-3.2 * b)) / 3.2 * 0.45
            wob = math.exp(-3.4 * b) * math.sin(9 * b) if b > 0 else 0.0
            y = y0 + vy * a - G * a * a / 2 if b < 0 else f - 0.37 * sc * wob + 0.035 * sc * math.sin(b * 3.1 + i * 2)
            px = at[0] * 0.8 * sc + v[0] * go * 0.5; pz = at[2] * sc + v[2] * go * 0.5
            sp = 1 - min(1.0, k * (1.5 if i == 0 else 1.15)); spin = 1 if i % 2 else -1
            rock = 10 * math.exp(-1.2 * b) * math.sin(b * 7 + i) + 4 * math.sin(b * 2.6 + i) if b > 0 else 0.0
            if i == 0:
                k2 = min(1.0, max(0.0, (a / hit - 0.75) / 0.35))
                rx = rest[0] * k2 * 0.5 + 9 * math.sin(a * 9) * sp + rock * 0.6
                ry = rest[1] + 26 * math.sin(a * 7) * sp
                rz = rest[2] * k - 30 * math.sin(a * 8) * (1 - k) + rock
            else:
                rx = rest[0] * k + 400 * spin * sp * k * 1.6 + rock
                ry = rest[1] * k + 200 * spin * sp * k
                rz = rest[2] * k + 240 * spin * sp * k + rock
            pop = 1 + 0.22 * math.exp(-11 * a) * math.sin(min(a * 30, PI))
            M = base @ T(px, y, pz) @ Rx(rx * D) @ Ry(ry * D) @ Rz(rz * D) @ S(sc * pop, sc * pop, sc * pop)
            if name == "cabeza":
                fl = self.face_layer(R, expr, 0, False)
                rbox(R, out, M, self.HEAD, (0.25, 0.12, 0.25), skin, tex=fl, spec=0.22, shin=30)
                self._hair(R, out, M, s["pelo"], s["color_pelo"])
                if s["sombrero"]: self._hat(R, out, M, s["sombrero"], s.get("color_sombrero"))
            elif name == "torso":
                rbox(R, out, M, self.TORSO, (0.1, 0.08, 0.1), shirt, tex=self.shirt_layer(R), **fab)
                rbox(R, out, M @ T(0, -self.TORSO[1] / 2 + 0.04, 0), (self.TORSO[0] + 0.02, 0.09, self.TORSO[2] + 0.02),
                     0.03, s.get("cinturon", "#3a2a20"), spec=0.4)
            elif name.startswith("brazo"):
                rbox(R, out, M @ T(0, 0.2, 0), (self.ARM_W, 0.46, self.ARM_D), 0.07, shirt, **fab)
                rbox(R, out, M @ T(0, -0.12, 0), (self.ARM_W * 0.93, 0.26, self.ARM_D * 0.9), 0.07, skin, spec=0.2)
                rbox(R, out, M @ T(0, -0.3, 0), (self.ARM_W * 0.92, 0.17, self.ARM_D * 0.86), 0.07, skin, spec=0.22)
            else:
                rbox(R, out, M @ T(0, 0.1, 0), (self.LEG_W, 0.8, self.LEG_D), 0.07, pants, **fab)
                rbox(R, out, M @ T(0, -0.36, 0.05), (self.LEG_W * 1.02, 0.14, self.LEG_D * 1.2), 0.05, shoes, spec=0.3)

    def _hair(self, R, out, H, style, col):
        if style in (None, "calvo", "ninguno"):
            return
        hp = dict(pat="tela", spec=0.18, shin=25, emis=self.glow)
        c2 = tuple(min(1, v * 1.25 + 0.03) for v in hexcol(col))
        v = self.hair_var
        hat = self.s["sombrero"] in ("gorra", "policia", "chef", "casco")
        if style == "afro":
            rbox(R, out, H @ T(0, 0.28, -0.08), (0.9, 0.5, 0.82), (0.25, 0.22, 0.25), col, pat="rizos")
            rbox(R, out, H @ T(0, 0.04, -0.24), (0.84, 0.55, 0.42), (0.22, 0.2, 0.18), col, pat="rizos")
            return
        # casquete
        if not hat:
            rbox(R, out, H @ T(0, 0.23, -0.02), (0.68, 0.24, 0.66), (0.14, 0.1, 0.14), col, **hp)
        rbox(R, out, H @ T(0, 0.04, -0.23), (0.68, 0.48, 0.22), (0.1, 0.1, 0.09), col, **hp)
        for sx in (1, -1):
            rbox(R, out, H @ T(sx * 0.32, 0.1, -0.04), (0.08, 0.32, 0.44), 0.035, col, **hp)
        if style == "rapado":
            return
        if style in ("despeinado", "corto", "punta", "moño", "coletas", "largo") and not hat:
            n = 4 if style == "despeinado" else 3
            for i in range(n):
                x = -0.22 + i * (0.44 / (n - 1))
                a, b = v[i]
                rbox(R, out, H @ T(x, 0.21, 0.25) @ Rz(a) @ Rx(0.35 + b), (0.24, 0.17, 0.15), 0.06,
                     col if i % 2 else c2, **hp)
        if style == "despeinado" and not hat:
            for i in range(4):
                a, b = v[4 + i]
                rbox(R, out, H @ T(-0.18 + i * 0.12, 0.33, -0.02 - 0.06 * (i % 2)) @ Rz(a * 1.4) @ Rx(b * 2),
                     (0.24, 0.16, 0.3), 0.07, c2 if i % 2 else col, **hp)
        if style == "punta" and not hat:
            for i in range(5):
                ang = (i - 2) * 0.35
                cyl(R, out, H @ T((i - 2) * 0.12, 0.38, -0.05) @ Rz(-ang) @ Rx(-0.3), 0.11, 0.0, 0.32, col, seg=8, **hp)
        if style == "largo":
            rbox(R, out, H @ T(0, -0.22, -0.24), (0.7, 0.62, 0.2), 0.08, col, **hp)
            for sx in (1, -1):
                rbox(R, out, H @ T(sx * 0.33, -0.12, 0.02), (0.1, 0.62, 0.34), 0.04, col, **hp)
        if style == "moño":
            rbox(R, out, H @ T(0, 0.3, -0.3), (0.3, 0.3, 0.3), 0.14, col, **hp)
        if style == "coletas":
            for sx in (1, -1):
                rbox(R, out, H @ T(sx * 0.42, -0.02, -0.12) @ Rz(sx * 0.25), (0.18, 0.42, 0.18), 0.08, col, **hp)

    def _hat(self, R, out, H, kind, col):
        if kind == "gorra":
            c = col or "#d33b3b"
            rbox(R, out, H @ T(0, 0.27, -0.01), (0.68, 0.22, 0.66), (0.16, 0.1, 0.16), c, pat="tela")
            rbox(R, out, H @ T(0, 0.2, 0.4) @ Rx(0.08), (0.5, 0.04, 0.32), 0.02, c)
        elif kind == "policia":
            c = col or "#26355a"
            cyl(R, out, H @ T(0, 0.29, 0), 0.34, 0.35, 0.14, "#15192a", seg=28)
            rbox(R, out, H @ T(0, 0.42, -0.02) @ Rx(-0.06), (0.82, 0.14, 0.8), 0.07, c, pat="tela")
            rbox(R, out, H @ T(0, 0.23, 0.38) @ Rx(0.12), (0.52, 0.04, 0.26), 0.02, "#111111", spec=0.6)
            rbox(R, out, H @ T(0, 0.38, 0.38), (0.13, 0.15, 0.03), 0.02, "#f0c23a", spec=0.8, shin=60)
        elif kind == "chef":
            cyl(R, out, H @ T(0, 0.33, 0), 0.32, 0.33, 0.16, "#fafafa", seg=28, pat="tela")
            rbox(R, out, H @ T(0, 0.56, 0), (0.74, 0.38, 0.72), (0.3, 0.17, 0.3), "#ffffff", pat="tela")
        elif kind == "corona":
            g = col or "#f2c230"
            cyl(R, out, H @ T(0, 0.38, 0), 0.3, 0.3, 0.14, g, seg=28, spec=0.9, shin=70)
            for i in range(6):
                a = i * PI / 3
                cyl(R, out, H @ T(math.sin(a) * 0.27, 0.52, math.cos(a) * 0.27), 0.07, 0.0, 0.16, g, seg=8, spec=0.9, shin=70)
        elif kind == "casco":
            c = col or "#f2c21b"
            rbox(R, out, H @ T(0, 0.3, 0), (0.72, 0.3, 0.72), (0.3, 0.2, 0.3), c, spec=0.5)
            rbox(R, out, H @ T(0, 0.18, 0.08), (0.84, 0.04, 0.84), 0.02, c)
        elif kind in DISFRACES:
            self._disfraz(R, out, H, kind, col)
        elif kind == "capucha":
            c = col or self.s["color_camisa"]
            rbox(R, out, H @ T(0, 0.08, -0.06), (0.78, 0.76, 0.72), (0.3, 0.22, 0.3), c, pat="tela")

    def _disfraz(self, R, out, H, kind, col):
        """Gorro-disfraz que enmarca la cara (look icónico del protagonista): rana, dino, gato, tiburon, oso."""
        base = col or {"rana": "#5cbf3a", "dino": "#f08a24", "gato": "#4a4a55", "tiburon": "#5d7fa3", "oso": "#8a5a36"}[kind]
        c = hexcol(base); claro = tuple(min(1.0, v * 1.25 + 0.06) for v in c); osc = tuple(v * 0.8 for v in c)
        rb = lambda M, d, r, cc, **k: rbox(R, out, H @ M, d, r, cc, pat="tela", **k)
        rb(T(0, 0.37, -0.03), (0.8, 0.16, 0.74), 0.07, c)                       # capucha: techo, nuca y lados
        rb(T(0, 0.02, -0.37), (0.8, 0.8, 0.12), 0.06, c)
        for sx in (-1, 1):
            rb(T(sx * 0.38, 0.0, -0.03), (0.1, 0.78, 0.74), 0.05, c)
            rb(T(sx * 0.345, 0.0, 0.335), (0.07, 0.62, 0.07), 0.03, claro)        # ribete alrededor de la cara
            rb(T(sx * 0.3, -0.42, 0.08) @ Rz(sx * 0.12), (0.16, 0.2, 0.42), 0.06, c)   # orejeras que caen
        rb(T(0, 0.31, 0.335), (0.76, 0.08, 0.07), 0.03, claro)
        if kind == "rana":
            for sx in (-1, 1):
                rbox(R, out, H @ T(sx * 0.2, 0.52, 0.1), (0.3, 0.28, 0.28), 0.13, c, pat="tela")
                rbox(R, out, H @ T(sx * 0.2, 0.54, 0.2), (0.22, 0.22, 0.12), 0.06, "#ffffff", spec=0.5)
                rbox(R, out, H @ T(sx * 0.2, 0.54, 0.265), (0.1, 0.12, 0.03), 0.015, "#141414", spec=0.9, shin=90)
                rbox(R, out, H @ T(sx * 0.2 + 0.025, 0.58, 0.28), (0.035, 0.035, 0.01), 0.005, "#ffffff", emis=0.6)
            for sx in (-1, 1):
                rbox(R, out, H @ T(sx * 0.3, 0.42, -0.3), (0.1, 0.06, 0.06), 0.02, osc)
        elif kind == "dino":
            for k, (z_, s_) in enumerate(((0.18, 0.1), (-0.02, 0.14), (-0.22, 0.13), (-0.4, 0.1))):
                y_ = 0.47 if z_ > -0.35 else 0.3
                M = H @ T(0, y_ + s_ * 0.5, z_) @ (Rx(-0.5) if z_ < -0.35 else np.eye(4))
                cyl(R, out, M, s_, 0.0, s_ * 1.6, "#ffd23a", seg=4, spec=0.4)
            for k in range(7):
                x_ = -0.27 + k * 0.09
                cyl(R, out, H @ T(x_, 0.255, 0.36) @ Rx(PI), 0.03, 0.0, 0.07, "#ffffff", seg=4, spec=0.5)
            for sx in (-1, 1):
                rbox(R, out, H @ T(sx * 0.18, 0.43, 0.3), (0.12, 0.1, 0.05), 0.04, "#ffffff")
                rbox(R, out, H @ T(sx * 0.18, 0.43, 0.33), (0.05, 0.06, 0.01), 0.01, "#141414")
        elif kind == "gato":
            for sx in (-1, 1):
                M = H @ T(sx * 0.24, 0.5, -0.02) @ Rz(-sx * 0.25)
                cyl(R, out, M, 0.15, 0.0, 0.26, c, seg=4, pat="tela")
                cyl(R, out, M @ T(0, -0.02, 0.05), 0.09, 0.0, 0.18, "#f4a6b8", seg=4)
            for sx in (-1, 1):
                for k in range(2):
                    rbox(R, out, H @ T(sx * 0.33, -0.05 + k * 0.08, 0.37) @ Rz(sx * (0.15 - k * 0.3)), (0.18, 0.012, 0.01), 0.0, "#202020")
        elif kind == "tiburon":
            rbox(R, out, H @ T(0, 0.56, -0.08) @ Rx(-0.35), (0.06, 0.34, 0.3), 0.03, c, pat="tela")
            rbox(R, out, H @ T(0, 0.31, 0.37), (0.62, 0.05, 0.02), 0.0, "#f2f2f2")
            for k in range(8):
                cyl(R, out, H @ T(-0.28 + k * 0.08, 0.26, 0.37) @ Rx(PI), 0.028, 0.0, 0.08, "#ffffff", seg=4)
            for sx in (-1, 1):
                for k in range(3):
                    cyl(R, out, H @ T(sx * 0.345, 0.18 - k * 0.12, 0.38) @ Rz(sx * PI / 2), 0.028, 0.0, 0.07, "#ffffff", seg=4)
                rbox(R, out, H @ T(sx * 0.3, 0.45, 0.25), (0.1, 0.1, 0.04), 0.03, "#141414", spec=0.9)
        elif kind == "oso":
            for sx in (-1, 1):
                cyl(R, out, H @ T(sx * 0.27, 0.5, -0.05) @ Rx(PI / 2), 0.13, 0.13, 0.08, c, seg=16, pat="tela")
                cyl(R, out, H @ T(sx * 0.27, 0.5, -0.0) @ Rx(PI / 2), 0.08, 0.08, 0.04, "#e8c9a0", seg=16)

    def _held(self, R, out, M, item, t):
        if item == "celular":
            rbox(R, out, M @ Rx(-0.4), (0.14, 0.26, 0.03), 0.015, "#151515", spec=0.8)
            rbox(R, out, M @ Rx(-0.4) @ T(0, 0, 0.017), (0.12, 0.22, 0.003), 0.0, "#4fa3ff", emis=0.8)
        elif item == "pesa":
            Mp = M @ T(0, -0.04, 0.02) @ Rz(PI / 2)
            cyl(R, out, Mp, 0.025, 0.025, 0.34, "#b8bec6", seg=8, spec=1.0)
            for sy in (-1, 1): cyl(R, out, Mp @ T(0, sy * 0.15, 0), 0.1, 0.1, 0.08, "#1f2226", seg=6)
        elif item == "sarten":
            cyl(R, out, M @ T(0, -0.05, 0.3) , 0.22, 0.2, 0.06, "#2b2b2b", seg=20, spec=0.8)
            rbox(R, out, M @ T(0, -0.05, 0.06), (0.05, 0.04, 0.3), 0.02, "#7a4f2c")
        elif item == "microfono":
            cyl(R, out, M @ T(0, 0.05, 0.03), 0.03, 0.04, 0.25, "#1f2226", seg=10, spec=0.8)
            rbox(R, out, M @ T(0, 0.22, 0.03), (0.12, 0.12, 0.12), 0.06, "#9aa3ad", spec=1.0)
        elif item == "trofeo":
            cyl(R, out, M @ T(0, -0.02, 0.04), 0.07, 0.09, 0.08, "#6b4a2f", seg=12)
            cyl(R, out, M @ T(0, 0.1, 0.04), 0.03, 0.03, 0.12, "#e6b422", seg=8, spec=1.0)
            cyl(R, out, M @ T(0, 0.26, 0.04), 0.14, 0.06, 0.22, "#e6b422", seg=16, spec=1.0, shin=90)
        elif item == "mando":
            rbox(R, out, M @ T(0, 0, 0.06) @ Rx(-0.5), (0.3, 0.06, 0.16), 0.04, "#2b2f36", spec=0.6)
            for k, c in enumerate(("#e74c3c", "#3498db", "#2ecc71")):
                rbox(R, out, M @ T(0.07 + k * 0.03, 0.03, 0.06) @ Rx(-0.5), (0.025, 0.02, 0.025), 0.01, c)
        elif item == "hamburguesa":
            for k, (c, h_) in enumerate((("#d9953f", 0.05), ("#6b3a1f", 0.05), ("#f1c40f", 0.02), ("#4caf50", 0.02), ("#e8a94f", 0.07))):
                cyl(R, out, M @ T(0, -0.04 + k * 0.045, 0.1), 0.13, 0.13, h_, c, seg=16)
        elif item == "cartel":
            cyl(R, out, M @ T(0, 0.2, 0.02), 0.02, 0.02, 0.9, "#a3693c", seg=6)
            rbox(R, out, M @ T(0, 0.75, 0.02), (0.8, 0.5, 0.03), 0.01, "#ffffff")
        elif item == "libro":
            rbox(R, out, M @ T(0, -0.05, 0.05), (0.06, 0.36, 0.28), 0.01, "#b03a2e")
        elif item == "dinero":
            for i in range(3):
                rbox(R, out, M @ T(0, -0.02 + i * 0.03, 0.08) @ Ry(i * 0.2), (0.3, 0.025, 0.16), 0.004, "#4caf50")
        elif item == "helado":
            cyl(R, out, M @ T(0, 0.08, 0.06) @ Rx(PI), 0.07, 0.0, 0.22, "#d99a4e", seg=12)
            rbox(R, out, M @ T(0, 0.22, 0.06), (0.17, 0.17, 0.17), 0.08, "#ff9ec7")
        elif item == "pizza":
            rbox(R, out, M @ T(0, 0.02, 0.15), (0.5, 0.06, 0.5), 0.02, "#e0c08a")
        elif item == "taza":
            cyl(R, out, M @ T(0, 0.05, 0.08), 0.08, 0.08, 0.18, "#f5f5f5", seg=16)
        elif item == "linterna":
            cyl(R, out, M @ T(0, 0, 0.1) @ Rx(PI / 2), 0.05, 0.07, 0.3, "#333333", seg=12)
        elif item == "fruta":
            fruit(R, out, M @ T(0, 0.02, 0.1), self.hold_color or "#e23b3b", size=0.3, t=t, glow=0.25)
        elif item == "bolsa":
            rbox(R, out, M @ T(0, -0.2, 0.05), (0.36, 0.4, 0.2), 0.03, "#c9a26b")
        elif item == "martillo":   # mazo de escultor: el mango sigue al brazo y la cabeza golpea hacia delante
            H_ = M @ T(0, 0.0, -0.08)
            rbox(R, out, H_ @ T(0, -0.22, 0), (0.07, 0.62, 0.07), 0.03, "#8a5a33", pat="madera", pp=(0.1, 0, 0))
            rbox(R, out, H_ @ T(0, -0.56, 0), (0.2, 0.2, 0.46), 0.04, "#5d6470", spec=1.0, shin=70)
            rbox(R, out, H_ @ T(0, -0.56, 0.235), (0.17, 0.17, 0.02), 0.01, "#aeb6c2", spec=1.4, shin=90)
        elif item == "lapiz":
            H_ = M @ T(0, 0.0, -0.08)
            rbox(R, out, H_ @ T(0, -0.14, 0.03), (0.045, 0.3, 0.045), 0.015, "#f2c230")
            rbox(R, out, H_ @ T(0, -0.31, 0.03), (0.03, 0.06, 0.03), 0.012, "#3a3a3a")
        elif item == "cincel":
            H_ = M @ T(0, 0.0, -0.08)
            rbox(R, out, H_ @ T(0, -0.1, 0.0), (0.06, 0.22, 0.06), 0.02, "#8a5a33")
            rbox(R, out, H_ @ T(0, -0.3, 0.0), (0.04, 0.2, 0.04), 0.01, "#aeb6c2", spec=1.2, shin=90)

# ============================================================ animación
def _sw(t, f, a):
    return math.sin(t * f * 2 * PI) * a

ACTION_FACE = {"sorpresa": "shock", "asustado": "miedo", "correr_asustado": "miedo", "llorar": "llorar",
               "reir": "risa", "enojado": "enojado", "celebrar": "celebrar", "dormir": "dormido",
               "pensar": "pensativo", "bailar": "feliz", "tumbado": "muerto", "levantar": "enojado",
               "levantar_fuerte": "enojado", "lanzar": "enojado", "lanzar_flotando": "enojado", "poder": "poder", "empujar": "enojado", "golpear": "enojado", "jadear": "triste",
               "encogerse": "incomodo", "panico": "miedo", "agitarse": "miedo", "brazos_cruzados": "sospecha"}

GESTOS = (
    {"sh_r": 0.9, "el_r": 1.0, "shz_r": 0.25},                                   # palma abierta (dcha)
    {"sh_l": 0.8, "el_l": 1.1, "shz_l": 0.3, "sh_r": 0.8, "el_r": 1.1, "shz_r": 0.3},  # ambos brazos abiertos
    {"sh_r": 1.45, "el_r": 0.15, "shz_r": 0.05},                                 # señala al frente
    {"sh_l": 0.7, "el_l": 2.0, "shy_l": -0.6},                                   # mano al pecho
    {"sh_l": 0.35, "el_l": 1.5, "shz_l": 0.55, "sh_r": 0.35, "el_r": 1.5, "shz_r": 0.55},  # encogerse de hombros
    {"sh_l": 1.0, "el_l": 1.3, "shz_l": 0.1},                                    # palma abierta (izda)
)

def pose_for(action, t, at, speaking=False, amp=0.0):
    """Devuelve (pose, offset_y). t: tiempo global, at: tiempo desde que empezó la acción."""
    p = {}
    br = math.sin(t * 2.2) * 0.012
    p["bob"] = br
    p["shz_l"] = p["shz_r"] = 0.07 + math.sin(t * 2.2) * 0.02
    if action in ("caminar", "correr", "correr_asustado"):
        run = action != "caminar"
        f = 1.5 if run else 0.95
        a = 0.85 if run else 0.5
        ph = at * f * 2 * PI
        s = math.sin(ph)
        p["hip_l"] = s * a; p["hip_r"] = -s * a
        p["knee_l"] = max(0, -math.cos(ph)) * a * 1.3 + 0.1
        p["knee_r"] = max(0, math.cos(ph)) * a * 1.3 + 0.1
        p["sh_l"] = -s * a * 0.9; p["sh_r"] = s * a * 0.9
        p["el_l"] = p["el_r"] = 0.35 if not run else 1.2
        p["bob"] = abs(math.cos(ph)) * (0.08 if run else 0.04)
        p["lean"] = 0.18 if run else 0.03
        p["twist"] = s * 0.08
        if action == "correr_asustado":
            p["sh_l"] = p["sh_r"] = 2.8 + _sw(at, 3, 0.25); p["shz_l"] = p["shz_r"] = 0.35
            p["el_l"] = p["el_r"] = 0.2
    elif action == "saludar":
        p["sh_r"] = 0.3; p["shz_r"] = 2.6; p["el_r"] = 0.3 + _sw(at, 1.6, 0.45)
        p["head_z"] = 0.06
    elif action == "saltar":
        ph = (at * 1.3) % 1.0
        h = 4 * ph * (1 - ph)
        p["bob"] = h * 0.9
        p["sh_l"] = p["sh_r"] = 0.4 + h * 2.2; p["shz_l"] = p["shz_r"] = 0.3
        p["hip_l"] = p["hip_r"] = 0.3 * h; p["knee_l"] = p["knee_r"] = 0.6 * (1 - h)
    elif action == "bailar":
        s = math.sin(at * 2 * PI * 1.1)
        p["sh_l"] = 1.5 + s * 1.0; p["sh_r"] = 1.5 - s * 1.0
        p["shz_l"] = p["shz_r"] = 0.5; p["el_l"] = p["el_r"] = 0.9
        p["sway"] = s * 0.12; p["head_z"] = -s * 0.15; p["bob"] = abs(s) * 0.12
        p["hip_l"] = max(0, s) * 0.5; p["knee_l"] = max(0, s) * 0.8
        p["hip_r"] = max(0, -s) * 0.5; p["knee_r"] = max(0, -s) * 0.8
    elif action == "sorpresa":
        k = min(1, at * 6)
        p["sh_l"] = p["sh_r"] = 0.8 * k; p["shz_l"] = p["shz_r"] = 1.3 * k
        p["el_l"] = p["el_r"] = 1.3 * k; p["lean"] = -0.12 * k; p["head_x"] = -0.12 * k
        p["bob"] = 0.06 * math.exp(-at * 5) * math.sin(at * 30)
    elif action in ("asustado",):
        sh = _sw(at, 9, 0.03)
        p["sh_l"] = p["sh_r"] = 1.2; p["el_l"] = p["el_r"] = 2.0; p["shz_l"] = p["shz_r"] = 0.25
        p["lean"] = 0.15; p["sway"] = sh; p["knee_l"] = p["knee_r"] = 0.25; p["hip_l"] = p["hip_r"] = 0.12
        p["bob"] = -0.04
    elif action == "llorar":
        p["sh_l"] = p["sh_r"] = 1.6; p["el_l"] = p["el_r"] = 2.2; p["shz_l"] = p["shz_r"] = -0.15
        p["head_x"] = 0.25 + _sw(at, 3, 0.05); p["lean"] = 0.12; p["sway"] = _sw(at, 2.5, 0.04)
    elif action == "sentado":
        p["hip_l"] = p["hip_r"] = PI / 2; p["knee_l"] = p["knee_r"] = PI / 2
        p["bob"] = -0.46 + br
        p["sh_l"] = p["sh_r"] = 0.35; p["el_l"] = p["el_r"] = 0.6
    elif action in ("tumbado", "dormir"):
        p["lying"] = 1.0
        p["sh_l"] = p["sh_r"] = 0.1; p["shz_l"] = p["shz_r"] = 0.25
    elif action == "caer":
        k = min(1.0, at / 0.45)
        p["lying"] = k * k
        p["sh_l"] = p["sh_r"] = 2.4 * (1 - k); p["shz_l"] = p["shz_r"] = 0.6
    elif action == "señalar":
        k = min(1, at * 5)
        p["sh_r"] = 1.55 * k; p["shz_r"] = 0.05; p["el_r"] = 0.0
    elif action == "enojado":
        p["sh_l"] = p["sh_r"] = 0.25; p["shz_l"] = p["shz_r"] = 0.5; p["el_l"] = p["el_r"] = 1.9
        p["shy_l"] = p["shy_r"] = -0.4
        p["sway"] = _sw(at, 5, 0.02); p["lean"] = 0.08; p["head_x"] = 0.1
    elif action == "reir":
        p["sh_l"] = p["sh_r"] = 0.8; p["el_l"] = p["el_r"] = 1.8; p["shz_l"] = p["shz_r"] = -0.05
        p["head_x"] = -0.25 + _sw(at, 4, 0.06); p["lean"] = -0.1 + _sw(at, 4, 0.05)
        p["bob"] = abs(_sw(at, 4, 0.04))
    elif action == "pensar":
        p["sh_r"] = 0.9; p["el_r"] = 2.3; p["shz_r"] = -0.1
        p["sh_l"] = 0.5; p["el_l"] = 1.6; p["shz_l"] = -0.25
        p["head_z"] = 0.12; p["head_x"] = -0.08
    elif action == "celebrar":
        s = abs(math.sin(at * 2 * PI * 1.3))
        p["sh_l"] = p["sh_r"] = 2.6 + s * 0.4; p["shz_l"] = p["shz_r"] = 0.35
        p["el_l"] = p["el_r"] = 0.3 + s * 0.6; p["bob"] = s * 0.25
        p["knee_l"] = p["knee_r"] = (1 - s) * 0.4; p["hip_l"] = p["hip_r"] = (1 - s) * 0.2
    elif action == "leer":
        p["sh_l"] = p["sh_r"] = 0.9; p["el_l"] = p["el_r"] = 1.1; p["shz_l"] = p["shz_r"] = -0.12
        p["head_x"] = 0.3
    elif action == "levantar":      # sostener/empujar algo por encima de la cabeza
        f = 0.5 + 0.5 * math.sin(at * 7)
        p["sh_l"] = p["sh_r"] = 2.75; p["shz_l"] = p["shz_r"] = 0.32; p["el_l"] = p["el_r"] = 0.55 + 0.1 * f
        p["knee_l"] = p["knee_r"] = 0.55 + 0.1 * f; p["hip_l"] = p["hip_r"] = 0.3; p["bob"] = -0.12 - 0.03 * f
        p["head_x"] = -0.3; p["sway"] = _sw(at, 6, 0.02)
    elif action == "levantar_fuerte":
        f = 0.5 + 0.5 * math.sin(at * 14)
        p["sh_l"] = p["sh_r"] = 2.85; p["shz_l"] = p["shz_r"] = 0.3; p["el_l"] = p["el_r"] = 0.2
        p["knee_l"] = 0.2; p["knee_r"] = 0.9; p["hip_l"] = -0.25; p["hip_r"] = 0.6
        p["bob"] = -0.05 - 0.04 * f; p["head_x"] = -0.4; p["sway"] = _sw(at, 13, 0.035)
    elif action == "empujar":
        f = 0.5 + 0.5 * math.sin(at * 8)
        p["sh_l"] = p["sh_r"] = 1.6; p["shz_l"] = p["shz_r"] = 0.15; p["el_l"] = p["el_r"] = 0.35 + 0.15 * f
        p["lean"] = 0.45; p["hip_l"] = 0.6; p["knee_l"] = 0.5; p["hip_r"] = -0.45; p["knee_r"] = 0.2
        p["bob"] = -0.1; p["head_x"] = -0.35
    elif action == "golpear":
        ph = (at * 3.2) % 1.0; side = int(at * 3.2) % 2
        hit = math.sin(ph * PI)
        p["sh_l"] = 1.5 if side == 0 else 0.9; p["sh_r"] = 0.9 if side == 0 else 1.5
        p["el_l"] = 0.2 + (1 - hit) * 1.4 if side == 0 else 1.9; p["el_r"] = 1.9 if side == 0 else 0.2 + (1 - hit) * 1.4
        p["lean"] = 0.2 + 0.1 * hit; p["twist"] = (0.25 if side == 0 else -0.25) * hit
        p["hip_l"] = 0.35; p["knee_l"] = 0.3; p["hip_r"] = -0.25; p["knee_r"] = 0.2
    elif action == "jadear":         # manos en las rodillas
        f = 0.5 + 0.5 * math.sin(at * 5)
        p["lean"] = 0.75; p["hip_l"] = p["hip_r"] = -0.2; p["knee_l"] = p["knee_r"] = 0.35
        p["sh_l"] = p["sh_r"] = 0.55; p["el_l"] = p["el_r"] = 0.1; p["bob"] = -0.12 - 0.02 * f
        p["head_x"] = -0.45 - 0.05 * f
    elif action == "arrodillado":
        p["hip_l"] = 1.45; p["knee_l"] = 1.55; p["hip_r"] = -0.1; p["knee_r"] = 1.6
        p["bob"] = -0.42; p["sh_l"] = p["sh_r"] = 0.25; p["el_l"] = p["el_r"] = 0.4; p["head_x"] = 0.3
    elif action == "flotar":
        f = math.sin(at * 2.2)
        p["lying"] = 0.0; p["fly"] = 0.9 + 0.12 * f
        p["sh_l"] = p["sh_r"] = 0.35; p["shz_l"] = p["shz_r"] = 0.55; p["el_l"] = p["el_r"] = 0.3
        p["hip_l"] = 0.15; p["knee_l"] = 0.5; p["hip_r"] = 0.05; p["knee_r"] = 0.25; p["head_x"] = 0.05
    elif action == "lanzar":       # ataque de energía con ambas manos
        k = min(1, at * 6); f = math.sin(at * 30) * 0.03
        p["sh_l"] = p["sh_r"] = 1.55 * k; p["shz_l"] = p["shz_r"] = -0.18 * k; p["el_l"] = p["el_r"] = 0.05
        p["lean"] = 0.15 * k + f; p["hip_l"] = 0.55; p["knee_l"] = 0.45; p["hip_r"] = -0.4; p["knee_r"] = 0.15
        p["bob"] = -0.08 * k
    elif action == "lanzar_flotando":
        f = math.sin(at * 2.2); k = min(1, at * 6)
        p["fly"] = 0.9 + 0.1 * f
        p["sh_l"] = p["sh_r"] = 1.55 * k; p["shz_l"] = p["shz_r"] = -0.18 * k; p["el_l"] = p["el_r"] = 0.05
        p["hip_l"] = 0.15; p["knee_l"] = 0.5; p["hip_r"] = 0.05; p["knee_r"] = 0.25
    elif action == "comer":
        ph = (at * 1.4) % 1.0; k = math.sin(ph * PI)
        p["sh_r"] = 1.0 + 1.2 * k; p["el_r"] = 1.2 + 1.0 * k; p["shz_r"] = -0.15
        p["head_x"] = -0.05 * k
    elif action == "poder":        # cargando energía, puños abajo
        f = math.sin(at * 18) * 0.025
        p["sh_l"] = p["sh_r"] = 0.25; p["shz_l"] = p["shz_r"] = 0.45; p["el_l"] = p["el_r"] = 1.3
        p["hip_l"] = 0.25; p["hip_r"] = 0.25; p["hipz_l"] = p["hipz_r"] = 0.2; p["knee_l"] = p["knee_r"] = 0.45
        p["bob"] = -0.12 + f; p["head_x"] = -0.12; p["sway"] = f
    elif action == "temblar":
        p["sway"] = _sw(at, 11, 0.04); p["sh_l"] = p["sh_r"] = 0.2; p["el_l"] = p["el_r"] = 0.5
    elif action == "encogerse":     # "¿y yo qué?": hombros arriba, palmas fuera, cabeza ladeada
        k = min(1, at * 6); o = 1 + 0.12 * math.exp(-at * 7) * math.sin(at * 30)
        p["sh_l"] = p["sh_r"] = 0.55 * k * o; p["shz_l"] = p["shz_r"] = 0.75 * k; p["el_l"] = p["el_r"] = 1.15 * k
        p["shy_l"] = p["shy_r"] = 0.6 * k
        p["head_z"] = 0.16 * k; p["head_x"] = -0.05; p["sway"] = 0.05 * k; p["bob"] = 0.03 * k
    elif action == "panico":        # brazos arriba agitándose
        b = math.sin(at * 21)
        p["sh_l"] = 2.35 + 0.09 * b; p["sh_r"] = 2.35 - 0.09 * b; p["shz_l"] = p["shz_r"] = 0.35
        p["el_l"] = 1.0 + 0.1 * b; p["el_r"] = 1.0 - 0.1 * b
        p["twist"] = 0.17 * b; p["head_y"] = 0.17 * b; p["lean"] = 0.08
        p["hip_l"] = 0.2; p["hip_r"] = 0.2; p["knee_l"] = 0.38 + 0.14 * b; p["knee_r"] = 0.38 - 0.14 * b
        p["bob"] = abs(b) * 0.06 - 0.06
    elif action == "agitarse":      # en el aire, brazos dando vueltas
        b = at * 24
        p["sh_l"] = (b / 1.0) % (2 * PI); p["sh_r"] = (b + 2.6) % (2 * PI); p["shz_l"] = p["shz_r"] = 0.6
        p["hip_l"] = 0.75 * math.sin(b * 0.9); p["hip_r"] = -0.75 * math.sin(b * 0.9)
        p["knee_l"] = p["knee_r"] = 0.7; p["lean"] = -0.17; p["head_z"] = 0.14 * math.sin(b * 0.5)
        p["fly"] = 0.35 + 0.08 * math.sin(at * 5)
    elif action == "teclear":       # manos en el teclado
        p["sh_l"] = p["sh_r"] = 0.95; p["el_l"] = 0.75 + _sw(at, 9, 0.12); p["el_r"] = 0.75 + _sw(at + 0.3, 11, 0.12)
        p["shz_l"] = p["shz_r"] = -0.05; p["lean"] = 0.1; p["head_x"] = 0.12
    elif action == "brazos_cruzados":
        p["sh_l"] = p["sh_r"] = 0.95; p["el_l"] = p["el_r"] = 1.95; p["shy_l"] = p["shy_r"] = -0.75
        p["shz_l"] = p["shz_r"] = -0.08; p["head_x"] = -0.06; p["lean"] = -0.04
    if speaking and action in ("quieto", "hablar", "señalar", "enojado", "pensar"):
        if action in ("quieto", "hablar"):
            # gestos de frase: cambian cada ~1.4 s con transición suave, y laten con la voz
            per = 1.4; k = int(t / per); u = (t % per) / per
            env_ = min(1.0, u / 0.18) * min(1.0, (1 - u) / 0.2)
            env_ = env_ * env_ * (3 - 2 * env_)
            beat = 0.6 + 0.4 * amp
            gesto = GESTOS[(k * 7 + 3) % len(GESTOS)]
            for kk, v in gesto.items():
                base_ = p.get(kk, 0.0)
                p[kk] = base_ + (v * (beat if kk.startswith(("sh", "el")) else 1.0) - base_ * 0) * env_
            p["lean"] = p.get("lean", 0) + 0.06 * amp * env_
        p["head_x"] = p.get("head_x", 0) + math.sin(t * 7) * 0.05 * amp - 0.04 * amp
        p["head_y"] = p.get("head_y", 0) + math.sin(t * 2.3) * 0.1
        p["head_z"] = p.get("head_z", 0) + math.sin(t * 1.7) * 0.06
    return p

def root_matrix(x, z, yaw, pose):
    M = T(x, pose.get("fly", 0.0), z) @ Ry(yaw)
    ly = pose.get("lying", 0.0)
    if ly > 0:
        M = M @ T(0, 0.23 * ly, -0.0) @ Rx(-PI / 2 * ly)
    return M

# ============================================================ entornos
ENVS = {
    "dia": dict(sun_dir=(0.45, 0.85, 0.6), sun_col=(0.92, 0.86, 0.76), amb_sky=(0.44, 0.5, 0.63), fill=0.14,
                amb_gnd=(0.3, 0.28, 0.24), sky_top=(0.13, 0.42, 0.88), sky_hor=(0.66, 0.83, 0.98),
                cloud=(1.0, 1.0, 1.0), fog=0.006, night=0),
    "tarde": dict(sun_dir=(-0.75, 0.32, 0.55), sun_col=(1.15, 0.72, 0.45), amb_sky=(0.42, 0.38, 0.5),
                  amb_gnd=(0.28, 0.2, 0.16), sky_top=(0.24, 0.3, 0.62), sky_hor=(1.0, 0.62, 0.42),
                  cloud=(1.0, 0.78, 0.66), fog=0.01, night=0),
    "noche": dict(sun_dir=(0.35, 0.7, 0.45), sun_col=(0.24, 0.29, 0.45), amb_sky=(0.13, 0.16, 0.28),
                  amb_gnd=(0.05, 0.05, 0.07), sky_top=(0.015, 0.025, 0.08), sky_hor=(0.07, 0.09, 0.19),
                  cloud=(0.12, 0.13, 0.2), fog=0.012, night=1),
    "interior": dict(sun_dir=(0.25, 0.9, 0.45), sun_col=(0.72, 0.68, 0.6), amb_sky=(0.62, 0.62, 0.66),
                     amb_gnd=(0.36, 0.32, 0.28), sky_top=(0.3, 0.55, 0.9), sky_hor=(0.75, 0.86, 0.98),
                     cloud=(1, 1, 1), fog=0.0, night=0),
}

# ============================================================ elementos de escenario
PASTEL = ["#9fb7d8", "#e8d9b5", "#c9ddc0", "#e7c4bd", "#d9d4e9", "#f0e6c8", "#b9d3d0", "#e9cfa8"]

def window(R, out, M, w=1.3, h=1.5, frame="#f7f7f7"):
    rbox(R, out, M, (w, h, 0.14), 0.02, frame)
    rbox(R, out, M @ T(0, 0, 0.04), (w * 0.82, h * 0.84, 0.1), 0.0, "#7fa8c9", spec=1.0, shin=90)
    rbox(R, out, M @ T(0, 0, 0.09), (0.06, h * 0.84, 0.04), 0.0, frame)
    rbox(R, out, M @ T(0, 0.0, 0.09), (w * 0.82, 0.06, 0.04), 0.0, frame)
    rbox(R, out, M @ T(0, -h / 2 - 0.05, 0.08), (w * 1.1, 0.1, 0.24), 0.02, frame)

def door(R, out, M, col="#7a4a2b", w=1.2, h=2.3):
    rbox(R, out, M @ T(0, h / 2, 0), (w + 0.25, h + 0.15, 0.12), 0.02, "#f4f4f4")
    rbox(R, out, M @ T(0, h / 2 - 0.02, 0.05), (w, h, 0.1), 0.01, col, spec=0.3)
    for yy in (0.6, 1.5):
        rbox(R, out, M @ T(0, yy, 0.1), (w * 0.7, 0.6, 0.04), 0.01, tuple(v * 0.85 for v in hexcol(col)))
    rbox(R, out, M @ T(w * 0.36, 1.1, 0.14), (0.08, 0.08, 0.08), 0.03, "#e6c25a", spec=0.9)

def tree(R, out, x, z, s=1.0, kind="redondo", rng=None):
    rng = rng or random.Random(int(x * 13 + z * 7))
    M = T(x, 0, z) @ Ry(rng.uniform(0, 6.28)) @ S(s, s, s)
    if kind == "pino":
        cyl(R, out, M @ T(0, 0.8, 0), 0.22, 0.18, 1.6, "#5b3b24", seg=10)
        for i, (r, y) in enumerate(((2.0, 2.4), (1.6, 3.6), (1.1, 4.7))):
            cyl(R, out, M @ T(0, y, 0), r, 0.05, 2.2, "#2f6b3a" if i % 2 else "#357a41", seg=10, spec=0.05)
        return
    cyl(R, out, M @ T(0, 1.4, 0), 0.26, 0.2, 2.8, "#6b4a2f", seg=12, pat="tela")
    g1, g2 = ("#3f8f3a", "#6cb84a") if rng.random() > 0.3 else ("#4c9a40", "#8cc657")
    blobs = [((0, 3.6, 0), 2.6), ((0.9, 3.0, 0.4), 1.8), ((-0.8, 3.1, -0.3), 1.9), ((0.2, 4.5, 0.2), 1.8)]
    for (bx, by, bz), r in blobs:
        rr = r * rng.uniform(0.9, 1.1)
        rbox(R, out, M @ T(bx, by, bz), (rr, rr * 0.85, rr), rr * 0.42, g1, col2=g2, pat="follaje", spec=0.05)

def lamp(R, out, x, z, night):
    cyl(R, out, T(x, 2.2, z), 0.09, 0.07, 4.4, "#2b2f36", seg=10, spec=0.5)
    rbox(R, out, T(x, 4.45, z + 0.35), (0.12, 0.1, 0.8), 0.03, "#2b2f36")
    rbox(R, out, T(x, 4.35, z + 0.7), (0.4, 0.18, 0.4), 0.06, "#fff2c0" if night else "#e8e8e0", emis=1.0 if night else 0.2)

def bench(R, out, M):
    for x in (-0.8, 0.8):
        rbox(R, out, M @ T(x, 0.25, 0), (0.1, 0.5, 0.5), 0.02, "#2d2d2d")
    for i in range(3):
        rbox(R, out, M @ T(0, 0.5, -0.15 + i * 0.16), (1.9, 0.06, 0.13), 0.02, "#a3693c", pat="madera", pp=(0.13, 0, 0))
    for i in range(2):
        rbox(R, out, M @ T(0, 0.8 + i * 0.18, -0.3) @ Rx(-0.15), (1.9, 0.12, 0.05), 0.02, "#a3693c")

def car(R, out, M, col="#d23c3c", police=False, t=0.0, night=False, wheel_rot=0.0):
    body = "#f5f5f5" if police else col
    rbox(R, out, M @ T(0, 0.65, 0), (1.95, 0.62, 4.3), (0.18, 0.2, 0.25), body, spec=0.8, shin=80)
    if police:
        rbox(R, out, M @ T(0, 0.58, 0), (1.97, 0.3, 2.4), 0.08, "#151820", spec=0.8, shin=80)
    rbox(R, out, M @ T(0, 1.2, -0.2), (1.75, 0.6, 2.2), (0.15, 0.15, 0.3), "#253445", spec=1.2, shin=100)
    rbox(R, out, M @ T(0, 1.5, -0.2), (1.66, 0.1, 1.8), 0.05, body, spec=0.8)
    for sx in (1, -1):
        for zz in (1.35, -1.35):
            w = M @ T(sx * 0.9, 0.38, zz) @ Rz(PI / 2) @ Rx(0) @ Ry(wheel_rot)
            cyl(R, out, w, 0.38, 0.38, 0.32, "#1b1b1b", seg=18, spec=0.1)
            cyl(R, out, w @ T(0, sx * 0.0, 0), 0.2, 0.2, 0.34, "#b8bcc4", seg=12, spec=0.8)
    for sx in (1, -1):
        rbox(R, out, M @ T(sx * 0.65, 0.72, 2.14), (0.38, 0.16, 0.06), 0.03, "#fff8d0", emis=1.0 if night else 0.4)
        rbox(R, out, M @ T(sx * 0.7, 0.75, -2.14), (0.32, 0.14, 0.06), 0.03, "#e02020", emis=0.7)
    if police:
        on = int(t * 4) % 2
        rbox(R, out, M @ T(0.32, 1.62, -0.2), (0.55, 0.14, 0.3), 0.05, "#ff2a2a", emis=1.0 if on else 0.2)
        rbox(R, out, M @ T(-0.32, 1.62, -0.2), (0.55, 0.14, 0.3), 0.05, "#2a5bff", emis=0.2 if on else 1.0)

def sign(R, out, M, text, w, h, bg="#f4f4f0", fg="#151515", posts=True, border="#1a1a1a", depth=0.12, glow=False):
    lay = R.layer(("sign", text, w, h, bg, fg, border), lambda: sign_img(text, w, h, bg, fg, border))
    rbox(R, out, M, (w, h, depth), 0.02, "#2a2a2a" if border else bg, tex=lay, spec=0.15, texemis=0.6 if glow else 0.0)
    if posts:
        for sx in (-1, 1):
            cyl(R, out, M @ T(sx * w * 0.35, -h / 2 - 0.0, -0.08) @ T(0, -1.0, 0), 0.07, 0.07, 2.0 + h * 0.2, "#3a3a3a", seg=8)

def house(R, out, M, col, rng, night, roof="#4a4f5a"):
    w, h, d = 10.0, 5.6, 8.0
    cube(R, out, M @ T(0, h / 2, 0), (w, h, d), col, pat="siding", pp=(0.32, 0, 0), edge=0.0)
    cube(R, out, M @ T(0, 0.25, 0), (w + 0.2, 0.5, d + 0.2), "#cfcac0", edge=1.0)
    prism(R, out, M @ T(0, h + 1.4, 0), (w + 0.8, 2.8, d + 1.2), roof, pat="tejas")
    for sx in (-1, 1):  # esquineras
        cube(R, out, M @ T(sx * (w / 2), h / 2, d / 2), (0.25, h, 0.25), "#f4f4f4")
    cube(R, out, M @ T(0, h, d / 2 + 0.05), (w + 0.3, 0.25, 0.3), "#f4f4f4")
    for x in (-3.2, 3.2):
        window(R, out, M @ T(x, 3.9, d / 2 + 0.05), 1.4, 1.5)
    window(R, out, M @ T(-3.2, 1.6, d / 2 + 0.05), 1.6, 1.4)
    window(R, out, M @ T(0, 3.9, d / 2 + 0.05), 1.1, 1.3)
    door(R, out, M @ T(1.6, 0.5, d / 2 + 0.02), rng.choice(["#7a4a2b", "#2f4f7f", "#8b2f2f", "#2f6b4a"]))
    # porche
    cube(R, out, M @ T(1.6, 0.35, d / 2 + 1.0), (3.0, 0.3, 2.0), "#d8d2c6")
    cube(R, out, M @ T(1.6, 0.12, d / 2 + 2.2), (2.2, 0.24, 0.5), "#d8d2c6")
    cube(R, out, M @ T(1.6, 3.0, d / 2 + 1.1), (3.4, 0.2, 2.3), "#f4f4f4")
    for sx in (-1.4, 1.4):
        cube(R, out, M @ T(1.6 + sx, 1.75, d / 2 + 2.0), (0.2, 2.5, 0.2), "#f4f4f4")
    cube(R, out, M @ T(-3.4, h + 2.2, -1.5), (0.9, 2.6, 0.9), "#8b4a3a", pat="ladrillo", pp=(0.12, 0, 0),
         col2="#d9d0c4", edge=0.0)
    cube(R, out, M @ T(0, h + 0.02, d / 2 + 0.62), (w + 0.9, 0.16, 0.18), "#e9e9e9", spec=0.6)   # canalón
    for sx in (-1, 1):
        cube(R, out, M @ T(sx * (w / 2 + 0.3), h / 2, d / 2 + 0.62), (0.12, h, 0.12), "#e9e9e9", spec=0.6)
    for x in (-3.2, 3.2):   # jardinera bajo ventana
        rbox(R, out, M @ T(x, 2.98, d / 2 + 0.3), (1.4, 0.24, 0.32), 0.03, "#8b5a3a", pat="madera", pp=(0.12, 0, 0))
        for k in range(5):
            rbox(R, out, M @ T(x - 0.5 + k * 0.25, 3.15, d / 2 + 0.3), (0.2, 0.18, 0.2), 0.08,
                 rng.choice(["#ff5a7a", "#ffd23f", "#ffffff", "#b06cff"]), spec=0.3)
    # luces de porche
    rbox(R, out, M @ T(0.4, 2.4, d / 2 + 0.12), (0.2, 0.3, 0.16), 0.05, "#fff2c0" if night else "#f0ead8",
         emis=1.0 if night else 0.15)

def mountains(R, out, rng, r0=170, r1=230, n=26, cz=0.0, col="#6f8a6a", rock="#8c8f96", snow=True):
    """Anillo de montañas low-poly lejanas con picos nevados (dan profundidad al horizonte)."""
    for i in range(n):
        a = i * 2 * PI / n + rng.uniform(-0.08, 0.08)
        rr = rng.uniform(r0, r1); h = rng.uniform(22, 48); w = h * rng.uniform(1.2, 1.7)
        x, z = math.cos(a) * rr, math.sin(a) * rr + cz
        M = T(x, 0, z) @ Ry(rng.uniform(0, 6.28))
        cyl(R, out, M @ T(0, h / 2, 0), w, w * 0.08, h, rock if rng.random() < 0.5 else col, seg=rng.choice([5, 6, 7]),
            col2="#5f6f5a", pat="follaje", spec=0.0)
        if snow and h > 34:
            k = 0.26
            cyl(R, out, M @ T(0, h * (1 - k / 2) + 0.2, 0), w * 0.08 + (w - w * 0.08) * k * 1.04, w * 0.07, h * k,
                "#f4f6fa", seg=7, spec=0.3)
        # colina verde delante
        hh = rng.uniform(8, 18)
        cyl(R, out, T(math.cos(a + 0.12) * (r0 - 40), hh / 2, math.sin(a + 0.12) * (r0 - 40) + cz), hh * 2.4, hh * 0.9,
            hh, "#4f8a3e", seg=9, col2="#6aa84a", pat="follaje", spec=0.0)

def grass(R, out, rng, x0, x1, z0, z1, n=120, avoid=None, flowers=0.25, cols=("#3f8a35", "#5fae43")):
    """Matas de hierba en cruz y flores pequeñas sobre el césped."""
    for _ in range(n):
        x = rng.uniform(x0, x1); z = rng.uniform(z0, z1)
        if avoid and any(a0 <= x <= a1 and b0 <= z <= b1 for a0, a1, b0, b1 in avoid):
            continue
        h = rng.uniform(0.18, 0.34); M = T(x, h / 2, z) @ Ry(rng.uniform(0, 3.14))
        c = rng.choice(cols)
        for k in range(3):
            cube(R, out, M @ Ry(k * 1.05) @ Rz(rng.uniform(-0.25, 0.25)), (0.26, h, 0.02), c, edge=0.0, spec=0.05)
        if rng.random() < flowers:
            fc = rng.choice(["#ff5a7a", "#ffd23f", "#ffffff", "#b06cff", "#ff8a3d"])
            cube(R, out, T(x + 0.05, h + 0.06, z), (0.035, 0.16, 0.035), "#2f7a2f", edge=0.0)
            rbox(R, out, T(x + 0.05, h + 0.16, z), (0.15, 0.07, 0.15), 0.03, fc, spec=0.3)
            rbox(R, out, T(x + 0.05, h + 0.19, z), (0.06, 0.04, 0.06), 0.02, "#ffe066")

def bush(R, out, x, z, s=1.0, rng=None, berries=None):
    rng = rng or random.Random(int(x * 31 + z * 17))
    g1, g2 = rng.choice([("#3f8a35", "#62a845"), ("#357a30", "#5a9a3a"), ("#4a9440", "#7cbf55")])
    for bx, by, bz, r in ((0, 0.45, 0, 1.0), (0.45, 0.35, 0.15, 0.75), (-0.42, 0.38, -0.1, 0.8), (0.1, 0.72, -0.05, 0.7)):
        rr = r * s * rng.uniform(0.9, 1.1)
        rbox(R, out, T(x + bx * s, by * s, z + bz * s), (rr, rr * 0.85, rr), rr * 0.4, g1, col2=g2, pat="follaje", spec=0.05)
    if berries:
        for _ in range(6):
            a = rng.uniform(0, 6.28)
            rbox(R, out, T(x + math.cos(a) * 0.5 * s, rng.uniform(0.35, 0.8) * s, z + math.sin(a) * 0.4 * s + 0.15),
                 (0.09, 0.09, 0.09), 0.04, berries, spec=0.8)

def mailbox(R, out, M, col="#3d5a99", flag="#d93a3a"):
    rbox(R, out, M @ T(0, 0.55, 0), (0.1, 1.1, 0.1), 0.02, "#5a3b22", pat="madera", pp=(0.1, 0, 0))
    rbox(R, out, M @ T(0, 1.22, 0), (0.36, 0.32, 0.6), (0.14, 0.14, 0.02), col, spec=0.7, shin=60)
    rbox(R, out, M @ T(0.2, 1.3, -0.1), (0.03, 0.26, 0.06), 0.01, flag)
    rbox(R, out, M @ T(0.2, 1.4, -0.02), (0.03, 0.1, 0.16), 0.01, flag)


def fence(R, out, x0, x1, z, col="#f7f7f7"):
    n = int((x1 - x0) / 0.32)
    for i in range(n):
        x = x0 + i * 0.32
        cube(R, out, T(x, 0.5, z), (0.14, 1.0, 0.05), col, edge=1.0)
        cube(R, out, T(x, 1.0, z) @ Rz(PI / 4), (0.1, 0.1, 0.05), col, edge=0.0)
    for y in (0.3, 0.75):
        cube(R, out, T((x0 + x1) / 2, y, z - 0.05), (x1 - x0, 0.08, 0.04), col)

def fruit(R, out, M, col, size=0.5, t=0.0, glow=0.35, forma="redonda", espiral=None):
    """Fruta mágica: cuerpo con remolinos, tallo y hoja."""
    c2 = espiral or tuple(max(0, v * 0.55) for v in hexcol(col))
    if forma == "estrella":
        for i in range(5):
            a = i * 2 * PI / 5
            rbox(R, out, M @ Ry(a) @ T(0, 0, size * 0.22), (size * 0.42, size * 0.9, size * 0.5), size * 0.2, col,
                 col2=c2, pat="siding", pp=(size * 0.18, 0, 0), emis=glow, spec=1.0, shin=70)
    else:
        rbox(R, out, M, (size, size * 0.92, size), size * 0.46, col, col2=c2, pat="siding", pp=(size * 0.16, 0, 0),
             emis=glow, spec=1.0, shin=70)
    cyl(R, out, M @ T(0, size * 0.52, 0) @ Rz(0.3), size * 0.05, size * 0.035, size * 0.25, "#5a3b22", seg=8)
    rbox(R, out, M @ T(size * 0.15, size * 0.58, 0) @ Rz(-0.6), (size * 0.32, size * 0.04, size * 0.18), size * 0.02,
         "#3fa34d", spec=0.3)

# ============================================================ escenarios
def build_set(R, name, night=False, opts=None):
    """Devuelve (instancias estáticas, info). Los actores se mueven alrededor de x∈[-6,6], z∈[-2,3]."""
    opts = opts or {}
    out = defaultdict(list)
    rng = random.Random(7)
    info = {"interior": False, "shadow_extent": 18, "cam_bounds": (-300, 300, -300, 300), "luces": []}
    def luz(p, col, r=6.0, k=1.0):           # luz práctica: (posición, color lineal, radio)
        c = hexcol(col) if isinstance(col, str) else col
        info["luces"].append((tuple(float(v) for v in p), tuple(float(v) * k for v in c), float(r)))
    if name == "barrio":
        cube(R, out, T(0, -0.1, 0), (400, 0.2, 400), "#4f8f3c", col2="#6aa84a", pat="cesped", edge=0)
        cube(R, out, T(0, 0.01, 4.6), (400, 0.04, 7.6), "#3b3d42", pat="carretera", edge=0)
        cube(R, out, T(0, 0.06, 0.0), (400, 0.12, 1.8), "#c9c6c0", pat="baldosa", pp=(1.5, 0, 0), edge=0)
        cube(R, out, T(0, 0.06, 9.4), (400, 0.12, 1.8), "#c9c6c0", pat="baldosa", pp=(1.5, 0, 0), edge=0)
        for i, x in enumerate(range(-64, 65, 16)):
            col = PASTEL[i % len(PASTEL)]
            house(R, out, T(x, 0, -9.5), col, rng, night)
            cube(R, out, T(x + 1.6, 0.03, -3.0), (2.4, 0.06, 4.6), "#bdb8ae", edge=0)  # camino
            fence(R, out, x - 7.6, x + 0.2, -1.3)
            fence(R, out, x + 3.0, x + 7.6, -1.3)
            mailbox(R, out, T(x + 4.2, 0, -1.0), rng.choice(["#3d5a99", "#2b2b2b", "#a33a3a", "#e8e8e8"]))
            for bx in (-5.0, -1.2, 4.2, 6.4):
                bush(R, out, x + bx, -7.7 + rng.uniform(-0.2, 0.2), rng.uniform(0.7, 1.0), rng=rng,
                     berries="#e04a5a" if rng.random() < 0.25 else None)
            tree(R, out, x - 6.5, -4.5, rng.uniform(0.9, 1.2), rng=rng)
            house(R, out, T(x + 8, 0, 19.5) @ Ry(PI), PASTEL[(i + 3) % len(PASTEL)], rng, night)
            tree(R, out, x + 1.5, 12.5, rng.uniform(0.8, 1.1), rng=rng)
            if i % 2 == 0:
                lamp(R, out, x + 6.0, 0.7, night)
        for i in range(60):
            a = rng.uniform(0, 2 * PI); rr = rng.uniform(55, 90)
            tree(R, out, math.cos(a) * rr, math.sin(a) * rr, rng.uniform(1.5, 2.4), kind="pino", rng=rng)
        grass(R, out, rng, -45, 45, -7.4, -1.6, n=900, avoid=[(x - 0.2 + 1.6 - 1.4, x + 1.6 + 1.4, -5.4, -0.6) for x in range(-64, 65, 16)])
        grass(R, out, rng, -45, 45, 10.4, 16.0, n=500)
        mountains(R, out, rng)
        info["shadow_extent"] = 20; info["cam_bounds"] = (-300, 300, -4.6, 12.5)
    elif name == "calle":
        cube(R, out, T(0, -0.1, 0), (400, 0.2, 400), "#8a8f96", pat="baldosa", pp=(2.0, 0, 0), edge=0)
        cube(R, out, T(0, 0.01, 6.0), (400, 0.04, 8.0), "#36383d", pat="carretera", edge=0)
        cube(R, out, T(0, 0.08, -0.6), (400, 0.16, 5.2), "#c8c4bc", pat="baldosa", pp=(1.2, 0, 0), edge=0)
        cube(R, out, T(0, 0.08, 11.6), (400, 0.16, 3.2), "#c8c4bc", pat="baldosa", pp=(1.2, 0, 0), edge=0)
        for k in range(8):   # paso de cebra
            cube(R, out, T(9 + k * 0.0, 0.035, 2.6 + k * 0.95), (3.0, 0.02, 0.5), "#f0f0f0", edge=0)
        shops = ["CAFÉ", "PIZZA", "BANCO", "TIENDA", "LIBROS", "FARMACIA", "PANADERÍA", "JUGUETES"]
        x = -60
        i = 0
        while x < 60:
            bw = rng.choice([8, 10, 12])
            bh = rng.choice([9, 12, 15, 18, 22])
            brick = rng.random() < 0.45
            col = rng.choice(["#a5503c", "#9b4535", "#b8664a"]) if brick else rng.choice(PASTEL + ["#cfc8b8", "#a9b8c8"])
            cx = x + bw / 2
            M = T(cx, 0, -3.2 - 6)
            cube(R, out, M @ T(0, bh / 2, 0), (bw, bh, 12), col, col2="#e9e4da" if brick else "#f4f4f4",
                 pat="ladrillo" if brick else "none", pp=(0.11, 0, 0), edge=0)
            cube(R, out, M @ T(0, bh / 2, 6.01), (bw, bh, 0.02), col, col2="#f2efe8", pat="ventanas",
                 pp=(2.0, 3.0, 4.2), edge=0)
            cube(R, out, M @ T(0, bh + 0.3, 6.1), (bw + 0.3, 0.6, 0.4), "#e8e2d6")
            cube(R, out, M @ T(0, 4.0, 6.1), (bw, 0.35, 0.35), "#e8e2d6")
            # escaparate
            rbox(R, out, M @ T(-bw * 0.18, 1.8, 6.05), (bw * 0.45, 2.4, 0.12), 0.02, "#2b2f36")
            rbox(R, out, M @ T(-bw * 0.18, 1.8, 6.1), (bw * 0.42, 2.2, 0.06), 0.0, "#ffd590" if night else "#86aecb",
                 spec=1.0, shin=90, emis=0.75 if night else 0.0)
            for yy in (1.2, 2.0):                                         # baldas del escaparate
                rbox(R, out, M @ T(-bw * 0.18, yy, 6.15), (bw * 0.38, 0.05, 0.04), 0.0, "#6b4a2f")
                for k in range(4):
                    rbox(R, out, M @ T(-bw * 0.18 - bw * 0.15 + k * bw * 0.1, yy + 0.16, 6.16), (0.22, 0.28, 0.04), 0.02,
                         rng.choice(["#c0392b", "#2980b9", "#27ae60", "#f39c12", "#ecf0f1"]))
            for sx in (-1, 1):                                            # macetas junto a la puerta
                cyl(R, out, M @ T(bw * 0.25 + sx * 0.85, 0.42, 6.5), 0.22, 0.17, 0.5, "#c9773a", seg=12)
                rbox(R, out, M @ T(bw * 0.25 + sx * 0.85, 0.9, 6.5), (0.5, 0.55, 0.5), 0.22, "#3f8a35", col2="#62a845", pat="follaje")
            door(R, out, M @ T(bw * 0.25, 0.16, 6.06), rng.choice(["#2f4f7f", "#6b3a22", "#2b2b2b"]))
            sign(R, out, M @ T(0, 3.35, 6.25), shops[i % len(shops)], min(bw * 0.7, 6.0), 0.9,
                 bg=rng.choice(["#1f4e8c", "#a8322d", "#22663f", "#f1c232", "#2b2b2b"]), fg="#ffffff", posts=False,
                 border=None, glow=night)
            # toldo
            aw = rng.choice(["#c0392b", "#27ae60", "#2c3e50", "#e67e22"])
            rbox(R, out, M @ T(-bw * 0.18, 3.0, 6.6) @ Rx(0.45), (bw * 0.5, 0.08, 1.4), 0.02, aw, col2="#f7f7f7",
                 pat="siding", pp=(0.0, 0, 0))
            # edificio de enfrente
            M2 = T(cx + 3, 0, 13.2 + 6) @ Ry(PI)
            cube(R, out, M2 @ T(0, bh / 2 + 2, 0), (bw, bh + 4, 12), rng.choice(PASTEL), col2="#f4f4f4", edge=0)
            cube(R, out, M2 @ T(0, bh / 2 + 2, 6.01), (bw, bh + 4, 0.02), rng.choice(PASTEL), col2="#f4f4f4",
                 pat="ventanas", pp=(2.0, 3.0, 3.5), edge=0)
            x += bw + 0.2; i += 1
        for xx in range(-48, 49, 12):
            lamp(R, out, xx, 1.6, night)
            luz((xx, 4.0, 2.3), "#ffd59a", 8.0, 0.9)
            if night:                                                     # charco de luz bajo la farola
                for rr_, ee_ in ():                                         # (la farola ya ilumina de verdad)
                    cyl(R, out, T(xx, 0.162 + rr_ * 0.001, 0.4), rr_, rr_, 0.004, "#b9ad95", seg=32, emis=ee_, sombra=False)
            if xx < 48:                                                   # guirnalda entre farolas
                for k in range(1, 24):
                    u = k / 24; yy = 4.6 - 0.9 * math.sin(PI * u)
                    cyl(R, out, T(xx + 12 * u, yy, 1.6), 0.06, 0.06, 0.1, ["#ffd36b", "#ff8f6b", "#fff0c0"][k % 3], seg=8,
                        emis=0.95 if night else 0.2, sombra=False)
            bench(R, out, T(xx - 3.5, 0.16, -2.4))
            rbox(R, out, T(xx + 2.8, 0.6, -2.6), (0.55, 0.9, 0.55), 0.08, "#2f5f3f", spec=0.4)      # papelera
            rbox(R, out, T(xx + 2.8, 1.08, -2.6), (0.6, 0.06, 0.6), 0.03, "#25302a")
            tree(R, out, xx + 6, 1.2, 0.75, rng=rng)
            rbox(R, out, T(xx + 6, 0.25, 1.2), (1.2, 0.5, 1.2), 0.05, "#9a948a")
        for xx in (-22, -9, 15, 27):
            car(R, out, T(xx, 0, 3.1) @ Ry(PI / 2), rng.choice(["#d23c3c", "#2f6fd6", "#f2c230", "#3a3a3a", "#ececec"]), night=night)
        rbox(R, out, T(-3.5, 0.45, 1.6), (0.36, 0.7, 0.36), 0.12, "#d02f2f", spec=0.6)  # hidrante
        cyl(R, out, T(5.2, 1.4, -2.3), 0.45, 0.45, 2.5, "#2b3a4a", seg=20)              # columna de carteles
        lay = R.layer(("poster", "montana"), lambda: poster_img("montana"))
        rbox(R, out, T(5.2, 1.5, -1.84), (0.6, 0.82, 0.02), 0.0, "#ffffff", tex=lay)
        cyl(R, out, T(5.2, 2.75, -2.3), 0.52, 0.4, 0.2, "#1f2a36", seg=20)
        info["shadow_extent"] = 20; info["cam_bounds"] = (-300, 300, -2.9, 10.6)
    elif name == "parque":
        cube(R, out, T(0, -0.1, 0), (400, 0.2, 400), "#4f8f3c", col2="#73b04f", pat="cesped", edge=0)
        cube(R, out, T(0, 0.02, 0.5), (400, 0.04, 3.2), "#d8c08f", col2="#c9ad78", pat="cesped", edge=0)
        cube(R, out, T(-7, 0.02, -6), (3.0, 0.04, 14), "#d8c08f", col2="#c9ad78", pat="cesped", edge=0)
        # fuente
        cyl(R, out, T(-7, 0.3, -9), 2.6, 2.6, 0.6, "#b9b4aa", seg=32)
        cyl(R, out, T(-7, 0.55, -9), 2.3, 2.3, 0.12, "#5aa9e6", seg=32, spec=1.2, shin=120)
        cyl(R, out, T(-7, 1.2, -9), 0.35, 0.3, 1.4, "#b9b4aa", seg=16)
        cyl(R, out, T(-7, 1.95, -9), 1.0, 0.8, 0.25, "#b9b4aa", seg=24)
        cyl(R, out, T(-7, 2.4, -9), 0.18, 0.05, 0.8, "#9fd4ff", seg=12, emis=0.3)
        for xx in (-12, 4, 12):
            bench(R, out, T(xx, 0, -1.6))
        for i in range(40):
            x = rng.uniform(-40, 40); z = rng.choice([rng.uniform(-30, -4), rng.uniform(5, 30)])
            if abs(x + 7) < 4 and abs(z + 9) < 4: continue
            tree(R, out, x, z, rng.uniform(0.8, 1.3), rng=rng)
        for i in range(30):   # flores
            x = rng.uniform(-14, 14); z = rng.uniform(-4, -2.2)
            c = rng.choice(["#ff5a7a", "#ffd23f", "#ffffff", "#b06cff"])
            rbox(R, out, T(x, 0.25, z), (0.22, 0.22, 0.22), 0.1, c)
            cube(R, out, T(x, 0.08, z), (0.05, 0.16, 0.05), "#2f7a2f")
        for xx in range(-30, 31, 10):
            lamp(R, out, xx, 2.6, night)
        grass(R, out, rng, -30, 30, -8, -2.2, n=700, avoid=[(-10.5, -3.5, -12.5, -5.5), (-8.6, -5.4, -8, -2)], flowers=0.35)
        grass(R, out, rng, -30, 30, 2.2, 10, n=500, flowers=0.35)
        for xx in (-16, -9.5, 6.5, 15.5):
            bush(R, out, xx, -2.8, 0.8, rng=rng, berries="#e04a5a" if xx > 0 else None)
        mountains(R, out, rng)
        for i in range(50):
            a = rng.uniform(0, 2 * PI); rr = rng.uniform(55, 90)
            tree(R, out, math.cos(a) * rr, math.sin(a) * rr, rng.uniform(1.5, 2.4), kind="pino", rng=rng)
    elif name == "bosque":
        cube(R, out, T(0, -0.1, 0), (400, 0.2, 400), "#3d7a32", col2="#5d9a40", pat="cesped", edge=0)
        cube(R, out, T(0, 0.015, 0.3), (400, 0.03, 2.6), "#8a6a45", col2="#a5865c", pat="cesped", edge=0)
        for i in range(140):
            x = rng.uniform(-45, 45); z = rng.uniform(-40, 30)
            if -3.0 < z < 4.0 and abs(x) < 40: continue
            if z > 4 and abs(x) < 9: continue
            tree(R, out, x, z, rng.uniform(0.9, 1.6), kind="pino" if rng.random() < 0.35 else "redondo", rng=rng)
        for i in range(30):
            x = rng.uniform(-20, 20); z = rng.choice([rng.uniform(-6, -2.2), rng.uniform(2.5, 5)])
            s_ = rng.uniform(0.4, 1.3)
            rbox(R, out, T(x, s_ * 0.3, z) @ Ry(rng.uniform(0, 6)) @ Rz(rng.uniform(-0.3, 0.3)), (s_ * 1.3, s_ * 0.8, s_),
                 s_ * 0.25, "#8a8f94", col2="#5f6b5a", pat="follaje", spec=0.1)
        for i in range(40):
            x = rng.uniform(-18, 18); z = rng.uniform(-7, -2.0)
            rbox(R, out, T(x, 0.35, z), (1.0, 0.75, 0.9), 0.35, "#3f8a35", col2="#62a845", pat="follaje", spec=0.05)
        for i in range(14):   # setas
            x = rng.uniform(-10, 10); z = rng.uniform(-2.6, -1.6)
            cyl(R, out, T(x, 0.12, z), 0.05, 0.05, 0.24, "#f2ead8", seg=8)
            rbox(R, out, T(x, 0.27, z), (0.3, 0.14, 0.3), (0.13, 0.07, 0.13), "#d63a2f", spec=0.6)
        cyl(R, out, T(-5, 0.35, -2.6) @ Rz(PI / 2) @ Ry(0.3), 0.35, 0.32, 4.0, "#6b4a2f", seg=14, pat="tela")
        grass(R, out, rng, -30, 30, -8, -1.6, n=900, flowers=0.15, cols=("#2f7a2a", "#4f9a3a", "#5d9a40"))
        grass(R, out, rng, -30, 30, 1.8, 8, n=600, flowers=0.15, cols=("#2f7a2a", "#4f9a3a", "#5d9a40"))
        for i in range(25):   # helechos
            x = rng.uniform(-20, 20); z = rng.choice([rng.uniform(-5, -2.0), rng.uniform(2.2, 5)])
            for k in range(6):
                a = k * PI / 3 + rng.uniform(-0.2, 0.2)
                cube(R, out, T(x, 0.22, z) @ Ry(a) @ T(0, 0, 0.3) @ Rx(0.7), (0.16, 0.03, 0.7), "#3f8a35", edge=0.0)
        mountains(R, out, rng, r0=150, n=22, rock="#7d8590")
        info["shadow_extent"] = 16; info["cam_bounds"] = (-38, 38, -1.9, 3.8)
    elif name == "templo":
        cube(R, out, T(0, -0.1, 0), (400, 0.2, 400), "#4a8236", col2="#6a9e48", pat="cesped", edge=0)
        cube(R, out, T(0, 0.05, -2), (16, 0.2, 16), "#b9ab8e", pat="baldosa", pp=(1.4, 0, 0), edge=0)
        for k in range(3):    # escalinata y plataforma
            cube(R, out, T(0, 0.25 + k * 0.3, -6.5 - k * 0.6), (9 - k * 1.2, 0.3, 3.0), "#a89a7c", pat="baldosa", pp=(0.8, 0, 0), edge=1)
        cube(R, out, T(0, 0.8, -9.5), (8, 1.4, 5), "#a89a7c", pat="baldosa", pp=(0.8, 0, 0))
        cube(R, out, T(0, 3.5, -11.5), (10, 7, 1.0), "#9c8f74", col2="#6f6552", pat="ladrillo", pp=(0.45, 0, 0), edge=0)
        prism(R, out, T(0, 7.6, -11.5), (11, 1.4, 1.6), "#8d8167")
        rbox(R, out, T(0, 3.4, -10.95), (2.6, 4.2, 0.1), 0.02, "#2a241c")
        for i, x in enumerate((-6.5, -4.0, 4.0, 6.5)):
            broken = i in (0, 3)
            hgt = 3.2 if broken else 5.2
            for z in (-1.0, -5.0):
                cyl(R, out, T(x, hgt / 2, z), 0.45, 0.42, hgt, "#c9bc9f", seg=16, pat="siding", pp=(0.0, 0, 0))
                cube(R, out, T(x, 0.2, z), (1.2, 0.4, 1.2), "#b3a688")
                if not broken:
                    cube(R, out, T(x, hgt + 0.15, z), (1.2, 0.3, 1.2), "#b3a688")
                rbox(R, out, T(x + 0.3, hgt * 0.6, z + 0.3), (0.5, 0.9, 0.5), 0.2, "#3f7f34", col2="#5d9a40", pat="follaje")
        cube(R, out, T(-6.0, 0.3, 1.5) @ Ry(0.4), (0.9, 0.6, 2.6), "#c9bc9f")   # columna caída
        # pedestal central
        cyl(R, out, T(0, 0.55, -3.0), 0.75, 0.9, 1.1, "#b3a688", seg=8)
        cyl(R, out, T(0, 1.15, -3.0), 0.95, 0.95, 0.15, "#c9bc9f", seg=8)
        for i in range(50):
            a = rng.uniform(0, 2 * PI); rr = rng.uniform(16, 50)
            tree(R, out, math.cos(a) * rr, math.sin(a) * rr - 5, rng.uniform(1.0, 1.8), rng=rng)
        grass(R, out, rng, -14, 14, 6, 14, n=350, flowers=0.2)
        grass(R, out, rng, -14, -8.2, -12, 6, n=200, flowers=0.2)
        grass(R, out, rng, 8.2, 14, -12, 6, n=200, flowers=0.2)
        for xx, zz in ((-9, -9), (9, -8), (-10, 3), (10, 4)):
            bush(R, out, xx, zz, 1.1, rng=rng)
        for i in range(10):   # piedras sueltas
            x = rng.uniform(-8, 8); z = rng.uniform(1, 7)
            if abs(x) < 2.5: continue
            s_ = rng.uniform(0.15, 0.4)
            rbox(R, out, T(x, s_ * 0.3, z) @ Ry(rng.uniform(0, 6)), (s_ * 1.4, s_, s_), s_ * 0.3, "#b3a688")
        mountains(R, out, rng, r0=140, n=22, cz=-5)
        info["shadow_extent"] = 16; info["cam_bounds"] = (-12, 12, -8.5, 12)
    elif name in ("casa", "escuela", "tienda", "habitacion", "oficina", "cocina", "gimnasio", "hospital"):
        info["interior"] = True; info["shadow_extent"] = 10; info["cam_bounds"] = (-6.5, 6.5, -5.1, 10.6)
        W_, D_ = 14.0, 11.0
        wall = {"casa": "#efe3cf", "habitacion": "#cfe0ef", "escuela": "#f1ecd8", "tienda": "#f3f3f0", "oficina": "#e9ecf1",
                "cocina": "#f6eedd", "gimnasio": "#4a4f57", "hospital": "#e4f1ee"}[name]
        if name in ("casa", "habitacion"):
            cube(R, out, T(0, -0.1, 0), (W_, 0.2, D_ * 2), "#b07a4a", pat="madera", pp=(0.22, 0, 0), edge=0)
        elif name == "cocina":
            cube(R, out, T(0, -0.1, 0), (W_, 0.2, D_ * 2), "#d6cebe", col2="#2f3640", pat="ajedrez", pp=(0.7, 0, 0), edge=0)
        elif name == "gimnasio":
            cube(R, out, T(0, -0.1, 0), (W_, 0.2, D_ * 2), "#33363b", pat="baldosa", pp=(1.0, 0, 0), edge=0)
        elif name == "hospital":
            cube(R, out, T(0, -0.1, 0), (W_, 0.2, D_ * 2), "#c6d0d4", pat="baldosa", pp=(0.6, 0, 0), edge=0)
        elif name == "escuela":
            cube(R, out, T(0, -0.1, 0), (W_, 0.2, D_ * 2), "#d9d3c4", col2="#c4bcaa", pat="ajedrez", pp=(0.6, 0, 0), edge=0)
        else:
            cube(R, out, T(0, -0.1, 0), (W_, 0.2, D_ * 2), "#f0f0f0", col2="#b9c2cc", pat="ajedrez", pp=(0.6, 0, 0), edge=0)
        cube(R, out, T(0, -0.3, 0), (300, 0.2, 300), "#5b8f45", col2="#6ea050", pat="cesped", edge=0)
        H_ = 4.2
        cube(R, out, T(0, H_ / 2, -D_ / 2), (W_, H_, 0.3), wall, edge=0)
        cube(R, out, T(-W_ / 2, H_ / 2, 0), (0.3, H_, D_ * 2), wall, edge=0)
        cube(R, out, T(W_ / 2, H_ / 2, 0), (0.3, H_, D_ * 2), wall, edge=0)
        cube(R, out, T(0, H_ / 2, D_ + 0.5), (W_, H_, 0.3), wall, edge=0)
        for (M, L) in ((T(0, 0.12, -D_ / 2 + 0.17), W_), ):
            cube(R, out, M, (L, 0.24, 0.06), "#f7f7f7")
        cube(R, out, T(-W_ / 2 + 0.17, 0.12, 0), (0.06, 0.24, D_ * 2), "#f7f7f7")
        cube(R, out, T(W_ / 2 - 0.17, 0.12, 0), (0.06, 0.24, D_ * 2), "#f7f7f7")
        # techo (no proyecta sombra, para que entre la luz) con moldura
        techo = {"habitacion": "#f3efe6", "oficina": "#f2f3f5", "gimnasio": "#2b2e33", "hospital": "#f6fafa"}.get(name, "#f4f1ea")
        cube(R, out, T(0, H_ + 0.1, 0), (W_ + 0.4, 0.2, D_ * 2 + 1.2), techo, edge=0, sombra=False,
             emis=0.2 if night else 0.06)                               # el techo recibe la luz rebotada
        cube(R, out, T(0, H_ - 0.06, -D_ / 2 + 0.2), (W_, 0.12, 0.1), "#fbfbf8", sombra=False)
        for sx in (-1, 1): cube(R, out, T(sx * (W_ / 2 - 0.2), H_ - 0.06, 0), (0.1, 0.12, D_ * 2), "#fbfbf8", sombra=False)
        info["cam_ymax"] = H_ - 0.35
        # ventanas en la pared trasera
        for x in {"tienda": (), "cocina": (3.2,), "gimnasio": (-4.5, 0.0, 4.5)}.get(name, (-4.5, 4.5)):
            window(R, out, T(x, 2.3, -D_ / 2 + 0.16), 2.2, 1.8)
        if name == "casa":
            rbox(R, out, T(0, 0.03, -1.2), (5.0, 0.04, 3.4), 0.02, "#b84a4a", col2="#d9a066", pat="siding", pp=(0.5, 0, 0))
            M = T(0, 0, -4.2)
            rbox(R, out, M @ T(0, 0.45, 0), (3.6, 0.5, 1.2), 0.12, "#4a6fa5", pat="tela")
            rbox(R, out, M @ T(0, 1.0, -0.45), (3.6, 1.0, 0.35), 0.14, "#4a6fa5", pat="tela")
            for sx in (-1, 1):
                rbox(R, out, M @ T(sx * 1.85, 0.75, 0), (0.35, 0.9, 1.2), 0.14, "#4a6fa5", pat="tela")
            for sx in (-0.85, 0.85):
                rbox(R, out, M @ T(sx, 0.8, 0.05), (1.6, 0.25, 1.0), 0.1, "#5a80b8", pat="tela")
            rbox(R, out, T(0, 0.35, -1.0), (2.0, 0.1, 1.0), 0.03, "#7a5233", pat="madera", pp=(0.2, 0, 0))
            for sx in (-0.85, 0.85):
                for sz in (-0.4, 0.4):
                    cube(R, out, T(sx, 0.15, -1.0 + sz), (0.08, 0.3, 0.08), "#5a3b22")
            # tele
            rbox(R, out, T(5.6, 0.4, -2.0), (1.0, 0.8, 2.6), 0.04, "#6b4a2f", pat="madera", pp=(0.2, 0, 0))
            rbox(R, out, T(5.6, 1.5, -2.0) @ Ry(-PI / 2), (2.4, 1.4, 0.1), 0.03, "#111111", spec=0.8)
            rbox(R, out, T(5.54, 1.5, -2.0) @ Ry(-PI / 2), (2.2, 1.2, 0.02), 0.0, "#3b6fd1", emis=0.6)
            # estantería
            M = T(-6.2, 0, -2.5) @ Ry(PI / 2)
            rbox(R, out, M @ T(0, 1.3, 0), (2.4, 2.6, 0.6), 0.03, "#7a5233", pat="madera", pp=(0.2, 0, 0))
            for row in range(3):
                for k in range(8):
                    c = rng.choice(["#c0392b", "#2980b9", "#27ae60", "#f39c12", "#8e44ad", "#ecf0f1"])
                    rbox(R, out, M @ T(-1.0 + k * 0.27, 0.55 + row * 0.8, 0.12), (0.2, rng.uniform(0.45, 0.6), 0.4), 0.02, c)
            # planta y lámpara
            cyl(R, out, T(-5.8, 0.35, -4.6), 0.35, 0.28, 0.7, "#c9773a", seg=16)
            rbox(R, out, T(-5.8, 1.15, -4.6), (1.1, 1.0, 1.1), 0.45, "#3f8f3a", col2="#6cb84a", pat="follaje")
            cyl(R, out, T(3.0, 0.9, -4.6), 0.04, 0.04, 1.8, "#333333", seg=8)
            cyl(R, out, T(3.0, 1.9, -4.6), 0.25, 0.4, 0.45, "#f4e6c4", seg=16, emis=0.5)
            for x in (-2.0, 2.0):
                rbox(R, out, T(x, 2.8, -D_ / 2 + 0.2), (1.0, 0.8, 0.06), 0.01, "#2b2b2b")
                rbox(R, out, T(x, 2.8, -D_ / 2 + 0.24), (0.85, 0.65, 0.02), 0.0, rng.choice(["#86b6e0", "#e0b486", "#9ad08a"]))
            door(R, out, T(W_ / 2 - 0.16, 0, 1.5) @ Ry(-PI / 2), "#8b5a35")
        elif name == "habitacion":
            M = T(-3.5, 0, -3.4)
            rbox(R, out, M @ T(0, 0.3, 0), (2.4, 0.6, 3.6), 0.05, "#7a5233", pat="madera", pp=(0.2, 0, 0))
            rbox(R, out, M @ T(0, 0.72, 0.1), (2.3, 0.3, 3.3), 0.12, "#f5f5f5", pat="tela")
            rbox(R, out, M @ T(0, 0.88, 0.5), (2.32, 0.1, 2.5), 0.05, "#d94f4f", pat="tela")
            rbox(R, out, M @ T(0, 0.95, -1.2), (1.2, 0.25, 0.6), 0.12, "#ffffff", pat="tela")
            rbox(R, out, M @ T(0, 1.0, -1.85), (2.4, 2.0, 0.16), 0.05, "#6b4a2f", pat="madera", pp=(0.2, 0, 0))
            rbox(R, out, T(-1.6, 0.4, -4.8), (0.8, 0.8, 0.7), 0.03, "#8a6040", pat="madera", pp=(0.2, 0, 0))
            cyl(R, out, T(-1.6, 1.05, -4.8), 0.12, 0.08, 0.5, "#e9e1cf", seg=12)
            cyl(R, out, T(-1.6, 1.45, -4.8), 0.2, 0.3, 0.35, "#ffe6a8", seg=16, emis=0.6)
            rbox(R, out, T(2.8, 0.03, -1.0), (3.0, 0.04, 2.2), 0.4, "#7fb3d5", pat="tela")
            rbox(R, out, T(5.6, 0.75, -3.0), (0.8, 1.5, 2.2), 0.03, "#d9c6a5", pat="madera", pp=(0.3, 0, 0))
            rbox(R, out, T(5.0, 0.75, -3.0), (0.4, 0.06, 0.4), 0.02, "#333333")
            door(R, out, T(W_ / 2 - 0.16, 0, 1.5) @ Ry(-PI / 2), "#f0f0f0")
            # zócalo alto de madera pintada (pared en dos tonos)
            zc_ = "#8fb0cf"
            cube(R, out, T(0, 0.6, -D_ / 2 + 0.17), (W_ - 0.3, 1.2, 0.04), zc_, edge=0)
            cube(R, out, T(0, 1.22, -D_ / 2 + 0.19), (W_ - 0.3, 0.06, 0.06), "#f7f7f7")
            for sx in (-1, 1):
                cube(R, out, T(sx * (W_ / 2 - 0.17), 0.6, 0), (0.04, 1.2, D_ * 2), zc_, edge=0)
                cube(R, out, T(sx * (W_ / 2 - 0.19), 1.22, 0), (0.06, 0.06, D_ * 2), "#f7f7f7")
            # cortinas en las ventanas
            for x in (-4.5, 4.5):
                cyl(R, out, T(x, 3.4, -D_ / 2 + 0.32) @ Rz(PI / 2), 0.03, 0.03, 3.2, "#5a4632", seg=8)
                for sx in (-1, 1):
                    rbox(R, out, T(x + sx * 1.35, 2.15, -D_ / 2 + 0.32), (0.5, 2.5, 0.12), 0.05, "#e9c46a", pat="tela")
            # pósters originales
            for x, kind in ((-1.2, "planeta"), (0.9, "montana")):
                lay = R.layer(("poster", kind), lambda kind=kind: poster_img(kind))
                rbox(R, out, T(x, 2.45, -D_ / 2 + 0.17), (1.1, 1.5, 0.03), 0.005, "#ffffff", tex=lay, spec=0.15)
            # escritorio con ordenador, flexo y silla
            Md = T(2.6, 0, -4.75)
            rbox(R, out, Md @ T(0, 0.78, 0), (2.2, 0.07, 0.9), 0.02, "#f2efe8", spec=0.3)
            for sx in (-1, 1): rbox(R, out, Md @ T(sx * 1.0, 0.39, 0), (0.08, 0.78, 0.8), 0.02, "#d8d2c4")
            rbox(R, out, Md @ T(-0.1, 1.25, -0.2), (1.0, 0.6, 0.05), 0.02, "#15171c", spec=0.8)
            rbox(R, out, Md @ T(-0.1, 1.25, -0.17), (0.94, 0.54, 0.01), 0.0, "#2a6fd6" if not night else "#3d86ff",
                 emis=0.85 if night else 0.5)
            rbox(R, out, Md @ T(-0.1, 0.9, -0.2), (0.08, 0.22, 0.06), 0.02, "#15171c")
            rbox(R, out, Md @ T(-0.1, 0.83, 0.15), (0.7, 0.03, 0.22), 0.01, "#2b2f36")
            rbox(R, out, Md @ T(0.55, 0.83, 0.15), (0.12, 0.03, 0.18), 0.03, "#2b2f36")
            cyl(R, out, Md @ T(0.85, 0.82, -0.2), 0.1, 0.1, 0.03, "#333333", seg=12)
            rbox(R, out, Md @ T(0.85, 1.08, -0.2) @ Rz(0.3), (0.04, 0.5, 0.04), 0.015, "#333333")
            cyl(R, out, Md @ T(0.75, 1.32, -0.1) @ Rx(0.6), 0.12, 0.05, 0.16, "#f2c230", seg=12, emis=0.6 if night else 0.0)
            luz((3.3, 1.2, -4.4), "#ffcf87", 3.5, 1.4); luz((2.5, 1.3, -4.6), "#5a9bff", 3.0, 1.0)
            luz((0, 3.4, -0.5), "#ffe4b8", 8.0, 0.55); luz((-4.6, 1.3, -4.2), "#ffc37a", 3.5, 1.2)
            luz((-3, 3.6, -4.8), "#ff9ad0", 4.0, 0.5); luz((3, 3.6, -4.8), "#8fd0ff", 4.0, 0.5)
            Mc = Md @ T(-0.1, 0, 0.95) @ Ry(0.25)
            rbox(R, out, Mc @ T(0, 0.48, 0), (0.6, 0.1, 0.6), 0.05, "#d94040", pat="tela")
            rbox(R, out, Mc @ T(0, 0.95, 0.28), (0.6, 0.85, 0.1), 0.06, "#d94040", pat="tela")
            cyl(R, out, Mc @ T(0, 0.24, 0), 0.04, 0.04, 0.44, "#9aa3ad", seg=8)
            for k in range(5):
                a_ = k * 2 * PI / 5; rbox(R, out, Mc @ T(math.sin(a_) * 0.28, 0.04, math.cos(a_) * 0.28) @ Ry(a_), (0.06, 0.05, 0.3), 0.02, "#2b2f36")
            # estante con libros sobre el escritorio
            rbox(R, out, T(2.6, 2.25, -D_ / 2 + 0.3), (2.0, 0.06, 0.32), 0.01, "#8a6040", pat="madera", pp=(0.2, 0, 0))
            for k in range(11):
                c = rng.choice(["#c0392b", "#2980b9", "#27ae60", "#f39c12", "#8e44ad", "#ecf0f1", "#16a085"])
                hh = rng.uniform(0.28, 0.4)
                rbox(R, out, T(1.75 + k * 0.13, 2.28 + hh / 2, -D_ / 2 + 0.3), (0.1, hh, 0.26), 0.01, c)
            # reloj de pared y planta
            cyl(R, out, T(-2.9, 3.25, -D_ / 2 + 0.18) @ Rx(PI / 2), 0.32, 0.32, 0.05, "#fafafa", seg=28)
            cyl(R, out, T(-2.9, 3.25, -D_ / 2 + 0.2) @ Rx(PI / 2), 0.34, 0.34, 0.03, "#2b2b2b", seg=28)
            rbox(R, out, T(-2.9, 3.33, -D_ / 2 + 0.23), (0.03, 0.18, 0.01), 0.0, "#2b2b2b")
            rbox(R, out, T(-2.84, 3.25, -D_ / 2 + 0.23) @ Rz(-1.2), (0.025, 0.14, 0.01), 0.0, "#2b2b2b")
            cyl(R, out, T(6.1, 0.3, -4.9), 0.3, 0.22, 0.6, "#e8e2d6", seg=14)
            rbox(R, out, T(6.1, 1.05, -4.9), (0.8, 0.9, 0.8), 0.32, "#3f8a35", col2="#62a845", pat="follaje")
            # guirnalda de luces a lo largo de la pared del fondo
            for k in range(26):
                x_ = -6.4 + k * 0.5; y_ = 3.85 - 0.18 * math.sin(PI * ((k % 9) / 8.0))
                cyl(R, out, T(x_, y_, -D_ / 2 + 0.28), 0.045, 0.045, 0.08,
                    ["#ffd36b", "#ff7b7b", "#7bd3ff", "#9bff8a"][k % 4], seg=8, emis=0.95 if night else 0.3, sombra=False)
            # lámpara de techo y ropa por el suelo
            cyl(R, out, T(0, H_ - 0.12, -0.5), 0.45, 0.45, 0.1, "#fff3d6", seg=24, emis=0.9 if night else 0.4, sombra=False)
            for (x_, z_, c_, a_) in ((1.6, 0.9, "#e74c3c", 0.4), (-0.6, 2.2, "#34495e", -0.7), (3.4, 1.6, "#f1c40f", 1.1)):
                rbox(R, out, T(x_, 0.03, z_) @ Ry(a_), (0.7, 0.05, 0.5), 0.03, c_, pat="tela")
        elif name == "oficina":
            # ventanal con ciudad de fondo
            cube(R, out, T(0, 2.3, -D_ / 2 + 0.17), (W_ - 1.0, 2.8, 0.04), "#8fb8d8", col2="#d9e8f3", pat="ventanas",
                 pp=(1.2, 1.4, 4.0), edge=0, spec=1.0, shin=90)
            for x in range(-6, 7, 2):
                cube(R, out, T(x, 2.3, -D_ / 2 + 0.2), (0.08, 2.8, 0.08), "#f4f4f4")
            board = opts.get("pizarra", "SPRINT 42")
            lay = R.layer(("wboard", board), lambda: sign_img(board, 3.6, 1.6, bg="#fbfbf8", fg="#2050c8", border="#9aa3ad",
                                                               font=FONT))
            rbox(R, out, T(W_ / 2 - 0.25, 1.9, -1.5) @ Ry(-PI / 2), (3.6, 1.6, 0.06), 0.02, "#fbfbf8", tex=lay, spec=0.3)
            cube(R, out, T(0, -0.09, 0), (W_ - 0.4, 0.02, D_ * 2 - 0.4), "#6d7682", col2="#7d8692", pat="ajedrez",
                 pp=(0.5, 0, 0), edge=0)
            for row, z in enumerate((-3.2, 0.6)):
                for col_, x in enumerate((-4.2, -1.4, 3.0)):
                    if row == 0 and col_ == 1: continue      # hueco para la mesa principal
                    M = T(x, 0, z)
                    rbox(R, out, M @ T(0, 0.76, 0), (2.0, 0.06, 1.0), 0.02, "#f2f2f0", spec=0.4)
                    for sx in (-0.9, 0.9):
                        cube(R, out, M @ T(sx, 0.38, 0), (0.06, 0.76, 0.9), "#9aa3ad")
                    rbox(R, out, M @ T(0, 0.8, -0.3), (0.24, 0.04, 0.18), 0.02, "#2b2f36")
                    rbox(R, out, M @ T(0, 0.98, -0.32), (0.06, 0.34, 0.05), 0.02, "#2b2f36")
                    rbox(R, out, M @ T(0, 1.3, -0.3), (0.9, 0.55, 0.05), 0.02, "#1b1e24", spec=0.8)
                    rbox(R, out, M @ T(0, 1.3, -0.27), (0.84, 0.49, 0.01), 0.004,
                         ["#1e3a5f", "#203020", "#3a1f4a", "#1f2f3f"][(row * 3 + col_) % 4], emis=0.55)
                    rbox(R, out, M @ T(0.1, 0.8, 0.12), (0.6, 0.03, 0.2), 0.01, "#30343c")
                    rbox(R, out, M @ T(0.65, 0.42, 0.75), (0.6, 0.08, 0.6), 0.04, "#30343c")   # silla
                    rbox(R, out, M @ T(0.65, 0.85, 1.02), (0.6, 0.7, 0.08), 0.04, "#30343c")
                    cyl(R, out, M @ T(0.65, 0.2, 0.75), 0.04, 0.04, 0.4, "#9aa3ad", seg=8)
            for x, z in ((-6.0, -4.6), (5.9, 3.5), (-6.0, 3.0)):   # plantas
                cyl(R, out, T(x, 0.3, z), 0.3, 0.22, 0.6, "#e8e2d6", seg=14)
                rbox(R, out, T(x, 1.05, z), (0.8, 0.9, 0.8), 0.32, "#3f8a35", col2="#62a845", pat="follaje")
            # dispensador de agua
            rbox(R, out, T(5.7, 0.55, -4.4), (0.5, 1.1, 0.5), 0.05, "#e8e8ea", spec=0.5)
            cyl(R, out, T(5.7, 1.4, -4.4), 0.2, 0.2, 0.6, "#8ec9f2", seg=16, spec=1.2, shin=100, emis=0.1)
        elif name == "escuela":
            board = opts.get("pizarra", "2 + 2 = ?")
            lay = R.layer(("board", board), lambda: sign_img(board, 6.0, 2.2, bg="#2f5a3a", fg="#f2f2e8", border="#7a5233",
                                                              font=FONT))
            rbox(R, out, T(0, 2.2, -D_ / 2 + 0.2), (6.0, 2.2, 0.1), 0.02, "#2f5a3a", tex=lay, spec=0.05)
            rbox(R, out, T(0, 1.05, -D_ / 2 + 0.3), (6.0, 0.06, 0.16), 0.01, "#7a5233")
            rbox(R, out, T(3.5, 0.45, -3.6), (2.2, 0.9, 1.0), 0.03, "#8a6040", pat="madera", pp=(0.2, 0, 0))
            for row in range(3):
                for col_ in range(3):
                    M = T(-4.2 + col_ * 2.6, 0, -0.8 + row * 2.4)
                    rbox(R, out, M @ T(0, 0.75, 0), (1.4, 0.06, 0.8), 0.01, "#c79a62", pat="madera", pp=(0.2, 0, 0))
                    for sx in (-0.6, 0.6):
                        for sz in (-0.3, 0.3):
                            cube(R, out, M @ T(sx, 0.37, sz), (0.06, 0.74, 0.06), "#555555")
                    rbox(R, out, M @ T(0, 0.45, 0.75), (0.6, 0.06, 0.55), 0.01, "#3d6fb5")
                    rbox(R, out, M @ T(0, 0.8, 1.02), (0.6, 0.6, 0.05), 0.02, "#3d6fb5")
                    for sx in (-0.25, 0.25):
                        cube(R, out, M @ T(sx, 0.22, 0.75), (0.05, 0.44, 0.05), "#555555")
            cyl(R, out, T(-4.5, 3.4, -D_ / 2 + 0.2) @ Rx(PI / 2), 0.35, 0.35, 0.08, "#ffffff", seg=24)
            for x in (-5.5, 5.5):
                window(R, out, T(x, 2.3, -D_ / 2 + 0.16), 1.6, 1.6)
            door(R, out, T(W_ / 2 - 0.16, 0, 3.5) @ Ry(-PI / 2), "#5d7fa8")
        elif name == "tienda":
            txt = opts.get("letrero", "SUPER")
            sign(R, out, T(0, 3.4, -D_ / 2 + 0.25), txt, 5.0, 1.0, bg="#d83a3a", fg="#ffffff", posts=False, border=None)
            for k, x in enumerate((-4.5, -1.5, 1.5, 4.5)):
                M = T(x, 0, -4.4)
                rbox(R, out, M @ T(0, 1.1, 0), (2.6, 2.2, 0.9), 0.03, "#d0d4d9", spec=0.4)
                for row in range(4):
                    rbox(R, out, M @ T(0, 0.3 + row * 0.55, 0.15), (2.6, 0.05, 0.75), 0.01, "#e9ecef")
                    for j in range(7):
                        c = rng.choice(["#e74c3c", "#3498db", "#2ecc71", "#f1c40f", "#9b59b6", "#e67e22", "#ecf0f1"])
                        rbox(R, out, M @ T(-1.1 + j * 0.36, 0.5 + row * 0.55, 0.25), (0.28, rng.uniform(0.25, 0.4), 0.3), 0.03, c, spec=0.4)
            for z in (-1.5, 1.5):  # neveras
                M = T(-6.3, 0, z) @ Ry(PI / 2)
                rbox(R, out, M @ T(0, 1.2, 0), (2.4, 2.4, 0.9), 0.04, "#e8e8e8", spec=0.5)
                rbox(R, out, M @ T(0, 1.25, 0.46), (2.2, 2.1, 0.04), 0.0, "#bfe6ff", emis=0.55, spec=1.0, shin=90)
            M = T(4.2, 0, 1.0) @ Ry(-PI / 2)
            rbox(R, out, M @ T(0, 0.55, 0), (3.0, 1.1, 0.9), 0.04, "#7a5233", pat="madera", pp=(0.2, 0, 0))
            rbox(R, out, M @ T(0.8, 1.3, 0), (0.6, 0.4, 0.5), 0.04, "#333333", spec=0.6)
            rbox(R, out, M @ T(0.8, 1.48, 0.18) @ Rx(-0.4), (0.5, 0.25, 0.02), 0.0, "#5cff8f", emis=0.7)
            # paneles de luz en el techo
            for x_ in (-4.0, 0.0, 4.0):
                for z_ in (-3.0, 1.0, 5.0):
                    rbox(R, out, T(x_, H_ - 0.03, z_), (1.6, 0.05, 0.7), 0.01, "#fbfdff", emis=0.95, sombra=False)
                    if z_ < 4: luz((x_, H_ - 0.4, z_), "#e8f0ff", 5.5, 0.55)
            # friso de madera en las paredes laterales
            for sx in (-1, 1):
                cube(R, out, T(sx * (W_ / 2 - 0.17), 0.55, 0), (0.04, 1.1, D_ * 2), "#8a5a33", pat="madera", pp=(0.3, 0, 0), edge=0)
                cube(R, out, T(sx * (W_ / 2 - 0.19), 1.12, 0), (0.07, 0.05, D_ * 2), "#6b4426")
            # alfombra roja, banderas, cuadros y librería
            rbox(R, out, T(0, 0.02, -0.6), (3.6, 0.03, 4.6), 0.02, "#9e2b2b", col2="#c9a646", pat="siding", pp=(0.0, 0, 0))
            for x_, c_ in ((-2.4, "#c0392b"), (2.4, "#2a5bd7")):
                cyl(R, out, T(x_, 1.2, -4.9), 0.03, 0.03, 2.4, "#d9b44a", seg=8, spec=1.0)
                rbox(R, out, T(x_ + 0.4, 2.0, -4.9) @ Rz(-0.05), (0.75, 0.55, 0.02), 0.01, c_, pat="tela")
                cyl(R, out, T(x_, 2.45, -4.9), 0.06, 0.06, 0.06, "#d9b44a", seg=8, spec=1.0)
            for x_, c_ in ((-6.75, "#86b6e0"), (6.75, "#e0b486")):
                rbox(R, out, T(x_, 2.6, -2.2) @ Ry(PI / 2), (1.2, 0.9, 0.06), 0.01, "#c9a646", spec=0.8)
                rbox(R, out, T(x_ - 0.04 * (1 if x_ > 0 else -1), 2.6, -2.2) @ Ry(PI / 2), (1.0, 0.7, 0.02), 0.0, c_)
            Mb = T(-6.5, 0, 1.6) @ Ry(PI / 2)
            rbox(R, out, Mb @ T(0, 1.2, 0), (2.4, 2.4, 0.5), 0.03, "#6b4426", pat="madera", pp=(0.2, 0, 0))
            for row in range(3):
                for k in range(9):
                    c = rng.choice(["#7a1f1f", "#1f3b7a", "#2f5f2f", "#7a5a1f", "#3a3a3a", "#e8e0d0"])
                    rbox(R, out, Mb @ T(-1.0 + k * 0.24, 0.5 + row * 0.75, 0.1), (0.18, rng.uniform(0.42, 0.56), 0.36), 0.02, c)
        elif name == "cocina":
            # muebles bajos con encimera a lo largo de la pared del fondo
            zc = -D_ / 2 + 0.55
            rbox(R, out, T(-0.6, 0.45, zc), (11.9, 0.9, 0.8), 0.02, "#f7f5f0", spec=0.3)
            for k in range(14):
                x_ = -6.2 + k * 0.85
                rbox(R, out, T(x_, 0.47, zc + 0.405), (0.8, 0.78, 0.02), 0.01, "#ffffff", spec=0.4)
                rbox(R, out, T(x_ + 0.28, 0.72, zc + 0.43), (0.05, 0.16, 0.03), 0.01, "#8d939b", spec=1.0)
            rbox(R, out, T(-0.6, 0.94, zc + 0.03), (12.0, 0.08, 0.88), 0.02, "#3b3f46", col2="#555a63", pat="piedra", spec=0.8, shin=80)
            cube(R, out, T(-0.6, 1.4, -D_ / 2 + 0.17), (12.0, 0.84, 0.03), "#ffffff", col2="#d8e7ee", pat="baldosa", pp=(0.2, 0, 0), edge=0)
            # muebles altos (a la izquierda de la ventana)
            rbox(R, out, T(-3.0, 2.85, -D_ / 2 + 0.42), (7.0, 1.1, 0.55), 0.02, "#f7f5f0", spec=0.3)
            for k in range(8):
                rbox(R, out, T(-6.1 + k * 0.88, 2.85, -D_ / 2 + 0.71), (0.84, 1.02, 0.02), 0.01, "#ffffff", spec=0.4)
            # placa, horno y campana
            for dx, dz in ((-0.25, -0.15), (0.25, -0.15), (-0.25, 0.18), (0.25, 0.18)):
                cyl(R, out, T(-2.0 + dx, 0.99, zc + dz), 0.13, 0.13, 0.01, "#ff4a2a" if night else "#2a2a2a", seg=20,
                    emis=0.5 if night else 0.0)
            rbox(R, out, T(-2.0, 0.985, zc), (1.0, 0.02, 0.7), 0.01, "#111111", spec=1.0, shin=120)
            rbox(R, out, T(-2.0, 0.45, zc + 0.42), (0.9, 0.7, 0.03), 0.02, "#1d1f24", spec=0.9)
            rbox(R, out, T(-2.0, 0.42, zc + 0.44), (0.65, 0.4, 0.01), 0.0, "#ffb347", emis=0.35)
            prism(R, out, T(-2.0, 2.05, -D_ / 2 + 0.5), (1.2, 0.5, 0.7), "#c9ced6", spec=1.0)
            rbox(R, out, T(-2.0, 2.7, -D_ / 2 + 0.35), (0.35, 0.9, 0.3), 0.02, "#c9ced6", spec=1.0)
            # cazuela con vapor, fregadero bajo la ventana, microondas, tostadora y frutero
            cyl(R, out, T(-2.25, 1.1, zc - 0.15), 0.2, 0.2, 0.22, "#c0392b", seg=20, spec=0.8)
            rbox(R, out, T(3.2, 0.985, zc), (1.2, 0.02, 0.6), 0.04, "#aab2bb", spec=1.0)
            rbox(R, out, T(3.2, 1.2, zc - 0.25) @ Rx(-0.4), (0.05, 0.45, 0.05), 0.02, "#d0d5dc", spec=1.0)
            rbox(R, out, T(0.6, 1.17, zc - 0.05), (0.8, 0.42, 0.5), 0.04, "#2b2f36", spec=0.6)
            rbox(R, out, T(0.5, 1.17, zc + 0.21), (0.5, 0.3, 0.01), 0.0, "#4a5260", spec=1.0)
            rbox(R, out, T(-4.6, 1.1, zc), (0.4, 0.26, 0.25), 0.06, "#d94040", spec=0.7)
            cyl(R, out, T(1.7, 1.03, zc), 0.28, 0.2, 0.1, "#e8e2d6", seg=16)
            for k, c in enumerate(("#e74c3c", "#f1c40f", "#27ae60", "#e67e22")):
                cyl(R, out, T(1.62 + (k % 2) * 0.16, 1.14, zc - 0.07 + (k // 2) * 0.14), 0.08, 0.08, 0.13, c, seg=12)
            # barra con utensilios colgados
            cyl(R, out, T(-4.6, 1.7, -D_ / 2 + 0.26) @ Rz(PI / 2), 0.02, 0.02, 1.8, "#9aa3ad", seg=8, spec=1.0)
            for k in range(5):
                rbox(R, out, T(-5.3 + k * 0.35, 1.55, -D_ / 2 + 0.28), (0.06, 0.3 if k % 2 else 0.24, 0.02), 0.01, "#5a5f66", spec=0.8)
            # nevera grande con imanes
            rbox(R, out, T(6.25, 1.25, -4.65), (1.1, 2.5, 1.1), 0.05, "#d6dbe1", spec=0.9, shin=70)
            rbox(R, out, T(6.25, 1.62, -4.09), (1.04, 0.02, 0.02), 0.0, "#8d939b")
            rbox(R, out, T(5.85, 1.3, -4.07), (0.05, 0.6, 0.04), 0.02, "#8d939b", spec=1.0)
            for k, c in enumerate(("#e74c3c", "#3498db", "#f1c40f", "#2ecc71")):
                rbox(R, out, T(6.1 + (k % 2) * 0.3, 1.9 + (k // 2) * 0.25, -4.08), (0.12, 0.12, 0.02), 0.02, c)
            # mesa redonda con sillas, lámparas colgantes, reloj y planta
            cyl(R, out, T(4.0, 0.78, -0.6), 0.85, 0.85, 0.06, "#b98654", seg=28, pat="madera", pp=(0.2, 0, 0))
            cyl(R, out, T(4.0, 0.4, -0.6), 0.08, 0.08, 0.76, "#3b3f46", seg=10)
            cyl(R, out, T(4.0, 0.03, -0.6), 0.4, 0.4, 0.05, "#3b3f46", seg=16)
            for a_ in (0.4, 2.5, 4.4):
                Ms = T(4.0 + math.sin(a_) * 1.2, 0, -0.6 + math.cos(a_) * 1.2) @ Ry(a_ + PI)
                rbox(R, out, Ms @ T(0, 0.48, 0), (0.55, 0.06, 0.55), 0.03, "#e9c46a")
                rbox(R, out, Ms @ T(0, 0.85, -0.25), (0.55, 0.6, 0.06), 0.03, "#e9c46a")
                for sx_ in (-1, 1):
                    for sz_ in (-1, 1): cyl(R, out, Ms @ T(sx_ * 0.22, 0.23, sz_ * 0.22), 0.025, 0.025, 0.46, "#3b3f46", seg=6)
            for x_ in (-3.0, 0.0, 4.0):
                cyl(R, out, T(x_, H_ - 0.6, -0.6 if x_ == 4.0 else -2.4), 0.01, 0.01, 1.2, "#222222", seg=4, sombra=False)
                cyl(R, out, T(x_, H_ - 1.25, -0.6 if x_ == 4.0 else -2.4), 0.12, 0.38, 0.3, "#2b2f36", seg=20, sombra=False)
                cyl(R, out, T(x_, H_ - 1.42, -0.6 if x_ == 4.0 else -2.4), 0.3, 0.3, 0.02, "#fff1cf", seg=20, emis=0.95, sombra=False)
                luz((x_, H_ - 1.6, -0.6 if x_ == 4.0 else -2.4), "#ffd9a0", 5.0, 1.2)
            cyl(R, out, T(5.4, 3.0, -D_ / 2 + 0.18) @ Rx(PI / 2), 0.3, 0.3, 0.05, "#fafafa", seg=28)
            cyl(R, out, T(5.4, 3.0, -D_ / 2 + 0.2) @ Rx(PI / 2), 0.32, 0.32, 0.03, "#c0392b", seg=28)
            cyl(R, out, T(-6.2, 0.3, 1.5), 0.3, 0.22, 0.6, "#c9773a", seg=14)
            rbox(R, out, T(-6.2, 1.05, 1.5), (0.8, 0.9, 0.8), 0.32, "#3f8a35", col2="#62a845", pat="follaje")
        elif name == "gimnasio":
            # franja de color y gran espejo en la pared izquierda
            for sx in (-1, 1):
                cube(R, out, T(sx * (W_ / 2 - 0.17), 1.35, 0), (0.03, 0.3, D_ * 2), "#f2c230", edge=0)
            cube(R, out, T(0, 1.35, -D_ / 2 + 0.17), (W_ - 0.3, 0.3, 0.03), "#f2c230", edge=0)
            rbox(R, out, T(-W_ / 2 + 0.2, 2.5, 0.5), (0.04, 1.9, 7.0), 0.0, "#b9d6e6", spec=1.0, shin=150, rim=0.2)
            sign(R, out, T(0, 3.45, -D_ / 2 + 0.25), opts.get("letrero", "ENTRENA DURO"), 4.4, 0.7,
                 bg="#151515", fg="#f2c230", posts=False, border=None, glow=True)
            # estantería de mancuernas
            Mr = T(0.0, 0, -D_ / 2 + 0.75)
            rbox(R, out, Mr @ T(0, 0.45, 0), (4.6, 0.06, 0.7), 0.02, "#2b2e33", spec=0.6)
            rbox(R, out, Mr @ T(0, 0.85, -0.12), (4.6, 0.06, 0.5), 0.02, "#2b2e33", spec=0.6)
            for sx in (-1, 0, 1): rbox(R, out, Mr @ T(sx * 2.2, 0.45, 0), (0.08, 0.9, 0.7), 0.02, "#1d1f23")
            for k in range(8):
                for fila, (yy, zz) in enumerate(((0.58, 0.12), (0.98, -0.1))):
                    r_ = 0.09 + k * 0.012
                    Mm = Mr @ T(-1.95 + k * 0.56, yy + r_ - 0.09, zz) @ Rz(PI / 2)
                    cyl(R, out, Mm, 0.03, 0.03, 0.4, "#b8bec6", seg=8, spec=1.0)
                    for sy in (-1, 1): cyl(R, out, Mm @ T(0, sy * 0.16, 0), r_, r_, 0.09, "#1f2226", seg=6, spec=0.5)
            # cintas de correr
            for z_ in (-2.2, 0.6):
                Mt = T(-5.2, 0, z_) @ Ry(PI / 2)
                rbox(R, out, Mt @ T(0, 0.15, 0), (2.0, 0.22, 0.85), 0.06, "#2b2e33", spec=0.5)
                rbox(R, out, Mt @ T(0, 0.27, 0), (1.8, 0.02, 0.6), 0.0, "#111111")
                for sx in (-1, 1): rbox(R, out, Mt @ T(0.75, 0.75, sx * 0.4) @ Rz(-0.15), (0.06, 1.1, 0.06), 0.02, "#9aa3ad", spec=1.0)
                rbox(R, out, Mt @ T(0.88, 1.32, 0) @ Rz(0.5), (0.1, 0.4, 0.85), 0.03, "#2b2e33")
                rbox(R, out, Mt @ T(0.92, 1.35, 0) @ Rz(0.5), (0.02, 0.25, 0.4), 0.0, "#3dd6ff", emis=0.8)
            # banco de press con barra
            Mb = T(4.6, 0, -2.4)
            rbox(R, out, Mb @ T(0, 0.48, 0.3), (0.45, 0.12, 1.7), 0.05, "#c0392b", pat="tela")
            for sz in (-0.4, 0.9): rbox(R, out, Mb @ T(0, 0.22, sz), (0.12, 0.44, 0.12), 0.02, "#2b2e33")
            for sx in (-1, 1): rbox(R, out, Mb @ T(sx * 0.55, 0.65, -0.45), (0.08, 1.3, 0.08), 0.02, "#2b2e33")
            Mbar = Mb @ T(0, 1.2, -0.45) @ Rz(PI / 2)
            cyl(R, out, Mbar, 0.025, 0.025, 2.1, "#c9ced6", seg=8, spec=1.0)
            for sy in (-1, 1):
                for k, rr_ in enumerate((0.3, 0.24)):
                    cyl(R, out, Mbar @ T(0, sy * (0.78 + k * 0.08), 0), rr_, rr_, 0.06, "#1f2226" if k == 0 else "#c0392b", seg=20, spec=0.5)
            # saco de boxeo colgado, pesas rusas, colchonetas y discos
            cyl(R, out, T(5.4, 3.6, 1.5), 0.015, 0.015, 1.2, "#555555", seg=4)
            cyl(R, out, T(5.4, 2.1, 1.5), 0.36, 0.36, 1.6, "#b03a2e", seg=20, pat="tela", spec=0.4)
            cyl(R, out, T(5.4, 2.92, 1.5), 0.3, 0.36, 0.08, "#1f2226", seg=20)
            for k, c in enumerate(("#f2c230", "#2ecc71", "#3498db", "#e74c3c")):
                x_ = 2.6 + k * 0.6
                cyl(R, out, T(x_, 0.18, -4.6), 0.18, 0.18, 0.34, c, seg=14, spec=0.4)
                rbox(R, out, T(x_, 0.42, -4.6), (0.22, 0.14, 0.06), 0.03, "#2b2e33")
            for k, c in enumerate(("#3498db", "#8e44ad", "#16a085")):
                rbox(R, out, T(-2.0 + k * 1.3, 0.03, 2.4), (1.1, 0.05, 2.0), 0.03, c, pat="tela")
            for k in range(4):
                cyl(R, out, T(6.4, 0.35 + k * 0.001, -0.6 + k * 0.08) @ Rx(PI / 2) @ Rz(0.1 * k), 0.35, 0.35, 0.06, "#1f2226", seg=20)
            # tiras de luz en el techo
            for z_ in (-3.5, -0.5, 2.5, 5.5):
                rbox(R, out, T(0, H_ - 0.04, z_), (10.0, 0.05, 0.22), 0.01, "#f5fbff", emis=1.0 if night else 0.6, sombra=False)
                for x_ in (-4, 0, 4): luz((x_, H_ - 0.5, z_), "#dfeaff", 4.5, 0.45)
            luz((0, 3.2, -4.6), "#ffcf3a", 3.5, 1.2)
        elif name == "hospital":
            # zócalo menta y pasamanos
            for sx in (-1, 1):
                cube(R, out, T(sx * (W_ / 2 - 0.17), 0.55, 0), (0.03, 1.1, D_ * 2), "#9fd6c9", edge=0)
                rbox(R, out, T(sx * (W_ / 2 - 0.22), 1.0, 0), (0.08, 0.08, D_ * 2), 0.03, "#d9dee2", spec=0.8)
            cube(R, out, T(0, 0.55, -D_ / 2 + 0.17), (W_ - 0.3, 1.1, 0.03), "#9fd6c9", edge=0)
            sign(R, out, T(0, 3.45, -D_ / 2 + 0.25), opts.get("letrero", "SILENCIO"), 2.6, 0.6,
                 bg="#ffffff", fg="#2a8f7a", posts=False, border="#2a8f7a")
            # cama de hospital
            Mh = T(-3.3, 0, -3.3)
            rbox(R, out, Mh @ T(0, 0.55, 0), (1.5, 0.22, 3.0), 0.06, "#e9eef2", spec=0.5)
            rbox(R, out, Mh @ T(0, 0.72, 0.1), (1.42, 0.14, 2.7), 0.06, "#ffffff", pat="tela")
            rbox(R, out, Mh @ T(0, 0.82, 0.5), (1.46, 0.08, 1.9), 0.04, "#8cc3e8", pat="tela")
            rbox(R, out, Mh @ T(0, 0.88, -1.05), (0.9, 0.16, 0.5), 0.07, "#ffffff", pat="tela")
            rbox(R, out, Mh @ T(0, 0.95, -1.5), (1.5, 0.9, 0.08), 0.04, "#c9d1d8", spec=0.6)
            for sx in (-1, 1):
                rbox(R, out, Mh @ T(sx * 0.8, 0.98, 0.3), (0.04, 0.3, 1.4), 0.02, "#b8bec6", spec=1.0)
                for sz in (-1.3, 1.3): cyl(R, out, Mh @ T(sx * 0.65, 0.2, sz), 0.04, 0.04, 0.4, "#9aa3ad", seg=8, spec=1.0)
            # suero y monitor con latido
            cyl(R, out, T(-4.5, 1.0, -4.3), 0.02, 0.02, 2.0, "#c9ced6", seg=8, spec=1.0)
            cyl(R, out, T(-4.5, 0.03, -4.3), 0.3, 0.3, 0.05, "#9aa3ad", seg=5)
            rbox(R, out, T(-4.5, 1.85, -4.22), (0.22, 0.32, 0.08), 0.05, "#d6f0ff", spec=1.0, rim=0.4)
            Mmon = T(-1.6, 0, -4.7)
            cyl(R, out, Mmon @ T(0, 0.8, 0), 0.03, 0.03, 1.6, "#9aa3ad", seg=8)
            rbox(R, out, Mmon @ T(0, 1.75, 0), (0.8, 0.6, 0.2), 0.04, "#2b2f36", spec=0.6)
            lay = R.layer(("pantalla", "latido"), lambda: _latido_img())
            rbox(R, out, Mmon @ T(0, 1.75, 0.105), (0.7, 0.5, 0.01), 0.0, "#ffffff", tex=lay, emis=0.9)
            # cortina, butaca, armario con cruz, flores y desinfectante
            cyl(R, out, T(-0.6, 3.6, -2.6), 0.02, 0.02, 4.0, "#c9ced6", seg=8)
            for k in range(6):
                rbox(R, out, T(-0.6, 2.0, -4.4 + k * 0.6) @ Ry(0.35 * (1 if k % 2 else -1)), (0.06, 3.1, 0.62), 0.03, "#7fc4b5", pat="tela")
            Ma = T(1.6, 0, -4.0) @ Ry(-0.5)
            rbox(R, out, Ma @ T(0, 0.45, 0), (0.95, 0.4, 0.85), 0.12, "#4a8fbf", pat="tela")
            rbox(R, out, Ma @ T(0, 0.95, -0.38), (0.95, 0.8, 0.18), 0.1, "#4a8fbf", pat="tela")
            for sx in (-1, 1): rbox(R, out, Ma @ T(sx * 0.48, 0.72, 0), (0.15, 0.35, 0.85), 0.07, "#3d7aa5", pat="tela")
            rbox(R, out, T(5.6, 1.0, -4.7), (1.6, 2.0, 0.7), 0.03, "#f4f6f7", spec=0.5)
            rbox(R, out, T(5.6, 1.6, -4.34), (0.36, 0.1, 0.02), 0.0, "#d33b3b")
            rbox(R, out, T(5.6, 1.6, -4.34), (0.1, 0.36, 0.02), 0.0, "#d33b3b")
            cyl(R, out, T(5.2, 2.15, -4.7), 0.1, 0.13, 0.3, "#9fd6c9", seg=12)
            for k, c in enumerate(("#ff6b8a", "#ffd36b", "#ff8f6b")):
                rbox(R, out, T(5.1 + k * 0.1, 2.45 + (k % 2) * 0.08, -4.7), (0.14, 0.12, 0.14), 0.06, c)
            rbox(R, out, T(W_ / 2 - 0.25, 1.4, 2.6), (0.1, 0.35, 0.18), 0.03, "#ffffff")
            rbox(R, out, T(W_ / 2 - 0.3, 1.32, 2.6), (0.04, 0.08, 0.06), 0.01, "#2a8f7a")
            door(R, out, T(W_ / 2 - 0.16, 0, 0.0) @ Ry(-PI / 2), "#cfe6e1")
            for x_ in (-4.0, 0.0, 4.0):
                for z_ in (-3.0, 1.0, 5.0):
                    rbox(R, out, T(x_, H_ - 0.03, z_), (1.4, 0.05, 1.4), 0.01, "#fbfdff", emis=0.95 if night else 0.5, sombra=False)
                    if z_ < 4: luz((x_, H_ - 0.4, z_), "#eafff8", 5.5, 0.5)
            luz((-1.6, 1.8, -4.3), "#5cff9a", 2.5, 1.0)
    elif name == "playa":
        info["shadow_extent"] = 20; info["cam_bounds"] = (-60, 60, -9.0, 30)
        cube(R, out, T(0, -0.1, 8), (400, 0.2, 32), "#d9bd86", col2="#c9a974", pat="cesped", edge=0)
        cube(R, out, T(0, -0.13, -10), (400, 0.2, 4.2), "#cfb27a", col2="#c2a46c", pat="cesped", edge=0)   # arena mojada
        cube(R, out, T(0, -0.12, -111), (600, 0.1, 198), "#2f8fb5", pat="agua", spec=1.0, shin=120, edge=0)
        for k in range(14):                                                               # espuma de las olas
            x_ = -60 + k * 9 + rng.uniform(-2, 2)
            rbox(R, out, T(x_, -0.05, -12.1 + rng.uniform(-0.3, 0.3)), (rng.uniform(4, 8), 0.04, 0.35), 0.02, "#f4fbff",
                 emis=0.2, sombra=False)
        # paseo de madera
        cube(R, out, T(0, 0.06, 12.5), (300, 0.12, 2.6), "#a3693c", pat="madera", pp=(0.25, 0, 0), edge=0)
        def palmera(x, z, s=1.0):
            M = T(x, 0, z) @ Ry(rng.uniform(0, 6.28)) @ S(s, s, s); inc = rng.uniform(0.12, 0.25)
            pos = np.zeros(3)
            for k in range(9):
                Mk = M @ T(math.sin(inc) * k * 0.62 * 0.6, 0.31 + k * 0.62, 0)
                cyl(R, out, Mk @ Rz(-inc), 0.22 - k * 0.012, 0.2 - k * 0.012, 0.64, "#8b6a45" if k % 2 else "#7a5c3a", seg=10)
            top = M @ T(math.sin(inc) * 8 * 0.62 * 0.6, 5.7, 0)
            for k in range(8):
                a_ = k * 2 * PI / 8
                rbox(R, out, top @ Ry(a_) @ T(0, 0, 1.05) @ Rx(0.45), (0.5, 0.06, 2.2), 0.03,
                     "#3f9a3a" if k % 2 else "#5cb848", pat="follaje")
            for k in range(3):
                rbox(R, out, top @ T(0.15 * math.cos(k * 2.1), -0.2, 0.15 * math.sin(k * 2.1)), (0.24, 0.24, 0.24), 0.1, "#6b4a2f")
        for x_, z_ in ((-9, 8), (-4.5, 10.5), (7.5, 9), (13, 7.5), (-16, 9.5), (20, 10),
                       (-7.5, -5.5), (-11, -3.5), (8.5, -6.0), (12, -3.0), (-19, -5), (22, -4.5)):
            palmera(x_, z_, rng.uniform(0.9, 1.15))
        def sombrilla(x, z, c1, c2, toalla):
            cyl(R, out, T(x, 1.2, z) @ Rz(0.1), 0.04, 0.04, 2.4, "#eeeeee", seg=8)
            for k in range(8):
                a_ = k * 2 * PI / 8
                prism(R, out, T(x + 0.12, 2.35, z) @ Ry(a_) @ T(0, 0, 0.55) @ Rx(0.25), (0.86, 0.12, 1.1), c1 if k % 2 else c2)
            rbox(R, out, T(x + 1.0, 0.02, z + 0.4) @ Ry(0.2), (1.0, 0.03, 2.0), 0.02, toalla, col2="#ffffff", pat="siding", pp=(0.0, 0, 0))
        sombrilla(-6.0, 2.0, "#e74c3c", "#ffffff", "#3498db")
        sombrilla(-4.2, -4.5, "#2980b9", "#ffffff", "#f1c40f")
        sombrilla(4.6, -5.2, "#e84393", "#ffffff", "#2ecc71")
        sombrilla(5.0, 1.0, "#f1c40f", "#2980b9", "#e67e22")
        sombrilla(14.0, 2.5, "#2ecc71", "#ffffff", "#e74c3c")
        # tumbonas, pelota, castillo de arena, cubo y pala
        for x_ in (-3.2, 7.6):
            Mt = T(x_, 0, 3.0) @ Ry(0.15)
            rbox(R, out, Mt @ T(0, 0.35, 0.3), (0.7, 0.06, 1.3), 0.02, "#ffffff", col2="#2f8fb5", pat="siding", pp=(0.0, 0, 0))
            rbox(R, out, Mt @ T(0, 0.65, -0.55) @ Rx(-0.9), (0.7, 0.06, 0.8), 0.02, "#ffffff")
            for sx in (-1, 1):
                for sz in (-0.3, 0.8): rbox(R, out, Mt @ T(sx * 0.3, 0.17, sz), (0.04, 0.34, 0.04), 0.01, "#9aa3ad")
        for k, c in enumerate(("#e74c3c", "#ffffff", "#3498db", "#ffffff", "#f1c40f", "#ffffff")):   # pelota de gajos
            rbox(R, out, T(2.6, 0.32, -1.8) @ Ry(k * PI / 6), (0.64, 0.64, 0.12), 0.3, c)
        Mc = T(-2.4, 0, -2.4)
        rbox(R, out, Mc @ T(0, 0.3, 0), (1.2, 0.6, 1.2), 0.05, "#d9bd82", pat="tierra")
        for sx in (-1, 1):
            for sz in (-1, 1):
                cyl(R, out, Mc @ T(sx * 0.55, 0.5, sz * 0.55), 0.18, 0.18, 1.0, "#d9bd82", seg=10, pat="tierra")
                prism(R, out, Mc @ T(sx * 0.55, 1.12, sz * 0.55), (0.36, 0.25, 0.36), "#d9bd82")
        cyl(R, out, T(-1.2, 0.2, -2.2), 0.18, 0.14, 0.4, "#e74c3c", seg=12)
        # chiringuito de madera con tejado de paja
        Mq = T(-12.5, 0, -2.0)
        rbox(R, out, Mq @ T(0, 0.6, 0), (4.0, 1.2, 1.4), 0.04, "#a3693c", pat="madera", pp=(0.25, 0, 0))
        rbox(R, out, Mq @ T(0, 1.24, -0.2), (4.2, 0.08, 1.9), 0.02, "#7a4f2c")
        for sx in (-1, 1):
            for sz in (-1, 1): cyl(R, out, Mq @ T(sx * 1.9, 1.6, sz * 0.9), 0.08, 0.08, 3.2, "#7a4f2c", seg=8)
        prism(R, out, Mq @ T(0, 3.55, 0), (5.2, 0.9, 3.0), "#d9b56a", pat="tela")
        sign(R, out, Mq @ T(0, 2.85, 0.95), opts.get("letrero", "ZUMOS"), 2.4, 0.55, bg="#2f8fb5", fg="#ffffff",
             posts=False, border="#ffffff")
        for k in range(4):
            cyl(R, out, Mq @ T(-1.4 + k * 0.9, 0.42, 1.2), 0.2, 0.2, 0.06, "#e74c3c", seg=14)
            cyl(R, out, Mq @ T(-1.4 + k * 0.9, 0.2, 1.2), 0.04, 0.04, 0.4, "#9aa3ad", seg=6)
        # torre de socorrista y tablas de surf
        Mz = T(10.5, 0, -2.0)
        for sx in (-1, 1):
            for sz in (-1, 1): rbox(R, out, Mz @ T(sx * 0.7, 1.2, sz * 0.7), (0.12, 2.4, 0.12), 0.03, "#ffffff")
        rbox(R, out, Mz @ T(0, 2.45, 0), (1.8, 0.12, 1.8), 0.03, "#ffffff")
        rbox(R, out, Mz @ T(0, 3.0, -0.8), (1.8, 1.0, 0.1), 0.03, "#e74c3c")
        prism(R, out, Mz @ T(0, 3.85, 0), (2.2, 0.6, 2.2), "#e74c3c")
        for k in range(6): rbox(R, out, Mz @ T(0, 0.4 + k * 0.35, 1.05) @ Rx(-0.35), (0.9, 0.05, 0.14), 0.02, "#ffffff")
        for k, c in enumerate(("#f39c12", "#16a085", "#e84393")):
            rbox(R, out, T(-9.6 + k * 0.6, 1.1, 2.6) @ Rx(-0.2), (0.5, 2.2, 0.1), 0.24, c, spec=0.8, shin=80)
        if night:                                                         # antorchas y hoguera
            for x_, z_ in ((-5.0, -1.0), (5.5, -0.5), (-9.5, 1.5), (9.0, 2.0), (-2.0, 4.5), (3.0, 5.0)):
                cyl(R, out, T(x_, 0.9, z_), 0.05, 0.06, 1.8, "#7a4f2c", seg=8)
                cyl(R, out, T(x_, 1.85, z_), 0.12, 0.09, 0.18, "#3a2a1a", seg=10)
                rbox(R, out, T(x_, 2.08, z_), (0.16, 0.3, 0.16), 0.08, "#ffb03a", emis=1.0, sombra=False)
                luz((x_, 2.1, z_), "#ff9a3c", 4.5, 0.8)
            for k in range(5):
                rbox(R, out, T(2.0, 0.12, -3.6) @ Ry(k * PI / 5), (1.0, 0.16, 0.16), 0.06, "#5a3a22")
            luz((2.0, 1.0, -3.6), "#ff7a26", 6.5, 1.2)
            for k, (h_, c) in enumerate(((0.9, "#ff6a1a"), (0.6, "#ffb03a"), (0.35, "#fff0a0"))):
                prism(R, out, T(2.0, 0.2 + h_ / 2, -3.6) @ Ry(k * 0.7), (0.7 - k * 0.18, h_, 0.7 - k * 0.18), c, emis=1.0, sombra=False)
        # barco a lo lejos y gaviotas fijas
        Mbt = T(-30, 0, -60) @ S(3, 3, 3)
        rbox(R, out, Mbt @ T(0, 0.3, 0), (3.0, 0.6, 1.0), 0.2, "#ffffff")
        prism(R, out, Mbt @ T(0.2, 1.7, 0), (0.08, 2.2, 1.6), "#f7f7f7")
    else:
        raise ValueError(f"Escenario desconocido: {name}")
    return out, info

# ============================================================ props
def build_prop(R, out, p, t, pos, yaw, night):
    tipo = p["tipo"]; col = p.get("color")
    M = T(pos[0], p.get("altura", 0.0), pos[1]) @ Ry(yaw)
    sc = p.get("escala", 1.0)
    if sc != 1.0:
        M = M @ S(sc, sc, sc)
    if tipo in ("auto", "patrulla"):
        car(R, out, M, col or "#d23c3c", police=tipo == "patrulla", t=t, night=night, wheel_rot=p.get("_dist", 0) / 0.38)
    elif tipo == "arbol":
        tree(R, out, pos[0], pos[1], sc)
    elif tipo == "pino":
        tree(R, out, pos[0], pos[1], sc, kind="pino")
    elif tipo == "banca":
        bench(R, out, M)
    elif tipo == "cartel":
        w = p.get("ancho", 3.2); h = p.get("alto", 2.0)
        sign(R, out, M @ T(0, p.get("y", 2.2), 0), p.get("texto", "HOLA"), w, h, bg=p.get("fondo", "#f4f4f0"),
             fg=p.get("letra", "#151515"), posts=True)
    elif tipo == "letrero":
        w = p.get("ancho", 3.0); h = p.get("alto", 1.0)
        sign(R, out, M @ T(0, p.get("y", 3.0), 0), p.get("texto", "HOLA"), w, h, bg=p.get("fondo", "#1f4e8c"),
             fg=p.get("letra", "#ffffff"), posts=False, border=None, glow=night)
    elif tipo == "dinero":
        for i in range(int(p.get("cantidad", 6))):
            rbox(R, out, M @ T((i % 3) * 0.34 - 0.34, 0.03 + (i // 3) * 0.05, 0) @ Ry(i * 0.3), (0.3, 0.05, 0.16), 0.005, "#4caf50")
    elif tipo == "regalo":
        c = col or "#e74c3c"
        rbox(R, out, M @ T(0, 0.35, 0), (0.7, 0.7, 0.7), 0.04, c, spec=0.4)
        rbox(R, out, M @ T(0, 0.35, 0), (0.72, 0.72, 0.16), 0.02, "#f1c40f")
        rbox(R, out, M @ T(0, 0.35, 0), (0.16, 0.72, 0.72), 0.02, "#f1c40f")
    elif tipo == "pelota":
        rbox(R, out, M @ T(0, 0.3, 0), (0.6, 0.6, 0.6), 0.3, col or "#ff6b3d", spec=0.6)
    elif tipo == "cono":
        cyl(R, out, M @ T(0, 0.4, 0), 0.25, 0.04, 0.8, "#ff7a1a", seg=16)
        cube(R, out, M @ T(0, 0.03, 0), (0.6, 0.06, 0.6), "#ff7a1a")
    elif tipo == "basurero":
        cyl(R, out, M @ T(0, 0.5, 0), 0.35, 0.4, 1.0, col or "#4a5a4a", seg=16)
    elif tipo == "caja":
        rbox(R, out, M @ T(0, 0.35, 0), (0.8, 0.7, 0.8), 0.03, col or "#c9a26b", pat="madera", pp=(0.2, 0, 0))
    elif tipo == "mesa":
        rbox(R, out, M @ T(0, 0.78, 0), (1.6, 0.08, 1.0), 0.02, col or "#a3693c", pat="madera", pp=(0.2, 0, 0))
        for sx in (-0.7, 0.7):
            for sz in (-0.4, 0.4):
                cube(R, out, M @ T(sx, 0.38, sz), (0.08, 0.76, 0.08), "#5a3b22")
    elif tipo == "computadora":   # monitor + teclado (ponlo encima de una mesa con "altura": 0.82)
        txt = p.get("texto", "$ git push")
        lay = R.layer(("screen", txt, p.get("fondo", "#11151c")), lambda: screen_img(txt, p.get("fondo", "#11151c"),
                                                                                    p.get("letra", "#3dff7a")))
        rbox(R, out, M @ T(0, 0.02, -0.15), (0.36, 0.04, 0.26), 0.02, "#2b2f36", spec=0.6)
        rbox(R, out, M @ T(0, 0.2, -0.2), (0.08, 0.34, 0.06), 0.02, "#2b2f36", spec=0.6)
        rbox(R, out, M @ T(0, 0.58, -0.17), (1.12, 0.72, 0.07), 0.03, "#1b1e24", spec=0.8, shin=80)
        rbox(R, out, M @ T(0, 0.6, -0.13), (1.04, 0.65, 0.01), 0.004, "#ffffff", tex=lay, texemis=0.9, spec=0.6)
        rbox(R, out, M @ T(0, 0.02, 0.22), (0.8, 0.035, 0.26), 0.01, "#30343c", col2="#4a4f58", pat="ajedrez",
             pp=(0.045, 0, 0), spec=0.3)
        rbox(R, out, M @ T(0.58, 0.02, 0.22), (0.12, 0.04, 0.18), 0.04, "#30343c", spec=0.5)
        rbox(R, out, M @ T(-0.62, 0.06, 0.05), (0.14, 0.12, 0.14), 0.03, "#f0ede6")   # taza
    elif tipo == "servidor":     # rack de servidores con luces que parpadean ("roto": true = luces rojas)
        roto = p.get("roto", False)
        rbox(R, out, M @ T(0, 1.05, 0), (0.9, 2.1, 0.8), 0.04, "#23262d", spec=0.7, shin=60)
        for i in range(7):
            y = 0.3 + i * 0.27
            rbox(R, out, M @ T(0, y, 0.41), (0.78, 0.2, 0.02), 0.01, "#353a44", col2="#2a2e36", pat="siding",
                 pp=(0.05, 0, 0), spec=0.5)
            for j in range(4):
                on = math.sin(t * (7 + i * 1.7 + j * 2.3) + i * 3 + j) > -0.2
                c = ("#ff3b30" if (on or int(t * 4) % 2) else "#4a1010") if roto else ("#3dff7a" if on else "#14401f")
                if j == 3 and not roto: c = "#3db4ff" if on else "#12304a"
                rbox(R, out, M @ T(0.22 + j * 0.05, y, 0.425), (0.025, 0.025, 0.01), 0.005, c, emis=1.0)
        rbox(R, out, M @ T(-0.2, 2.18, 0), (0.4, 0.05, 0.4), 0.02, "#4a4f58", col2="#2a2e36", pat="ajedrez", pp=(0.05, 0, 0))
    elif tipo == "sofa":
        c_ = col or "#4a6fa5"
        rbox(R, out, M @ T(0, 0.3, 0), (2.4, 0.45, 1.0), 0.1, c_, pat="tela")
        rbox(R, out, M @ T(0, 0.62, 0.05), (2.0, 0.2, 0.85), 0.1, tuple(min(1, v * 1.15) for v in hexcol(c_)), pat="tela")
        rbox(R, out, M @ T(0, 0.95, -0.4), (2.4, 0.8, 0.25), 0.12, c_, pat="tela")
        for sx in (-1, 1): rbox(R, out, M @ T(sx * 1.15, 0.6, 0.0), (0.3, 0.65, 1.0), 0.12, c_, pat="tela")
    elif tipo == "tele":
        rbox(R, out, M @ T(0, 0.3, 0), (2.0, 0.6, 0.55), 0.03, "#2b2f36")
        rbox(R, out, M @ T(0, 1.25, 0), (2.2, 1.25, 0.08), 0.03, "#111111", spec=0.9)
        rbox(R, out, M @ T(0, 1.25, 0.045), (2.08, 1.15, 0.01), 0.0, col or "#3d86ff", emis=0.8)
    elif tipo == "nevera":
        rbox(R, out, M @ T(0, 1.1, 0), (1.0, 2.2, 0.9), 0.05, col or "#d6dbe1", spec=0.9)
        rbox(R, out, M @ T(0, 1.45, 0.455), (0.96, 0.02, 0.02), 0.0, "#8d939b")
        rbox(R, out, M @ T(-0.38, 1.1, 0.47), (0.05, 0.5, 0.04), 0.02, "#8d939b", spec=1.0)
    elif tipo == "camilla":
        rbox(R, out, M @ T(0, 0.75, 0), (0.9, 0.12, 2.1), 0.04, "#e9eef2", spec=0.5)
        rbox(R, out, M @ T(0, 0.85, 0.1), (0.85, 0.1, 1.9), 0.04, col or "#8cc3e8", pat="tela")
        for sx in (-1, 1):
            for sz in (-1, 1): cyl(R, out, M @ T(sx * 0.35, 0.37, sz * 0.9), 0.03, 0.03, 0.74, "#9aa3ad", seg=8)
    elif tipo == "pesa":
        Mp = M @ T(0, 0.12, 0) @ Rz(PI / 2)
        cyl(R, out, Mp, 0.03, 0.03, 0.45, "#b8bec6", seg=8, spec=1.0)
        for sy in (-1, 1): cyl(R, out, Mp @ T(0, sy * 0.18, 0), 0.12, 0.12, 0.1, col or "#1f2226", seg=6)
    elif tipo == "sombrilla":
        cyl(R, out, M @ T(0, 1.2, 0), 0.04, 0.04, 2.4, "#eeeeee", seg=8)
        for k in range(8):
            prism(R, out, M @ T(0, 2.35, 0) @ Ry(k * 2 * PI / 8) @ T(0, 0, 0.55) @ Rx(0.25), (0.86, 0.12, 1.1),
                  (col or "#e74c3c") if k % 2 else "#ffffff")
    elif tipo == "trofeo":
        rbox(R, out, M @ T(0, 0.3, 0), (0.6, 0.6, 0.6), 0.03, "#2b2f36")
        cyl(R, out, M @ T(0, 0.75, 0), 0.06, 0.06, 0.3, "#e6b422", seg=8, spec=1.0)
        cyl(R, out, M @ T(0, 1.15, 0), 0.32, 0.12, 0.5, "#e6b422", seg=20, spec=1.0, shin=90)
    elif tipo == "planta":
        cyl(R, out, M @ T(0, 0.25, 0), 0.24, 0.18, 0.5, col or "#e8e2d6", seg=14, spec=0.4)
        for k in range(7):
            a = k * 2 * PI / 7
            rbox(R, out, M @ T(math.cos(a) * 0.15, 0.75, math.sin(a) * 0.15) @ Ry(-a) @ Rz(0.5),
                 (0.1, 0.55, 0.03), 0.02, "#3f8a35" if k % 2 else "#5fae43")
    elif tipo == "silla":
        rbox(R, out, M @ T(0, 0.46, 0), (0.6, 0.06, 0.6), 0.02, col or "#a3693c")
        rbox(R, out, M @ T(0, 0.85, -0.28), (0.6, 0.8, 0.06), 0.02, col or "#a3693c")
        for sx in (-0.25, 0.25):
            for sz in (-0.25, 0.25):
                cube(R, out, M @ T(sx, 0.22, sz), (0.05, 0.44, 0.05), "#5a3b22")
    elif tipo == "cama":
        rbox(R, out, M @ T(0, 0.3, 0), (2.2, 0.6, 3.4), 0.05, "#7a5233")
        rbox(R, out, M @ T(0, 0.7, 0.1), (2.1, 0.25, 3.1), 0.12, "#f5f5f5", pat="tela")
        rbox(R, out, M @ T(0, 0.85, 0.5), (2.12, 0.1, 2.3), 0.05, col or "#d94f4f", pat="tela")
    elif tipo == "puerta":
        door(R, out, M, col or "#7a4a2b")
    elif tipo == "muro":
        w = p.get("ancho", 4.0); h = p.get("alto", 3.0)
        cube(R, out, M @ T(0, h / 2, 0), (w, h, 0.4), col or "#a5503c", col2="#e3dbcf", pat="ladrillo", pp=(0.12, 0, 0), edge=0)
    elif tipo == "fruta":
        bob = math.sin(t * 2.0 + pos[0]) * 0.08
        alt = p.get("altura", 1.0)
        Mf = T(pos[0], alt + bob, pos[1]) @ Ry(t * 0.9 + yaw)
        size = p.get("tam", 0.5)
        forma = p.get("forma", "redonda")
        if forma == "ancestral":
            fruit(R, out, Mf, col or "#f5c542", size=size, t=t, glow=0.6, espiral=p.get("espiral", "#7b3fe4"))
            for i in range(8):   # anillo de runas
                a = t * 1.2 + i * PI / 4
                rbox(R, out, T(pos[0] + math.cos(a) * size * 1.3, alt + bob + math.sin(t * 2 + i) * 0.1,
                               pos[1] + math.sin(a) * size * 1.3) @ Ry(-a),
                     (0.12, 0.2, 0.04), 0.02, p.get("espiral", "#b388ff"), emis=1.0)
        else:
            fruit(R, out, Mf, col or "#e23b3b", size=size, t=t, glow=p.get("brillo", 0.35), forma=forma,
                  espiral=p.get("espiral"))
    elif tipo == "roca":
        s_ = p.get("escala", 1.0)
        rbox(R, out, T(pos[0], 0.35 * s_, pos[1]) @ Ry(yaw), (1.3 * s_, 0.8 * s_, 1.0 * s_), 0.25 * s_, col or "#8a8f94",
             col2="#5f6b5a", pat="follaje", spec=0.1)
    elif tipo == "columna":
        h = p.get("alto", 4.0)
        cyl(R, out, T(pos[0], h / 2, pos[1]), 0.45, 0.42, h, col or "#c9bc9f", seg=16)
        cube(R, out, T(pos[0], 0.2, pos[1]), (1.2, 0.4, 1.2), "#b3a688")
    elif tipo == "libro":
        rbox(R, out, M @ T(0, 0.04, 0), (0.4, 0.08, 0.55), 0.01, col or "#b03a2e")
    else:
        raise ValueError(f"Prop desconocido: {tipo}")

# ============================================================ estilo "palito" (stickman)
# Cara y proporciones adaptadas de la skill stick-figure de claude-animation-skills (Artem Novitckii, MIT):
# cabeza blanca grande, ojos blancos con contorno de tinta, cejas y bocas expresivas, torso "judía" de color.
INK = (34, 28, 34, 255)
STICK_WHITE = "#f4f1ea"

def face_stick(expr="normal", blink=False, extras=()):
    """Cara de palito sobre transparente (la cabeza pone el blanco). 512 px = 0.62 m."""
    S_ = 4; W = 512 * S_
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    u = 256 / 0.19 * 1.08 * S_            # unidades de la skill (radio de cabeza .19) -> píxeles
    cx = cy = W / 2
    e = EXPR_ALIAS.get(expr, expr)
    eyes, mouth, brow_ang, brow_up, look = "normal", "flat", 0.0, 0.0, (0, 0)
    if e in ("feliz", "amor"): eyes, mouth = "happy", "smile"
    elif e in ("risa", "celebrar"): eyes, mouth = "happy", "grin"
    elif e in ("enojado", "malvado"): mouth, brow_ang = "teeth", 0.45
    elif e in ("shock", "miedo"): eyes, mouth, brow_up = "wide", "o", 1.0
    elif e in ("triste", "llorar", "incomodo", "nervioso"): mouth, brow_ang = "frown", -0.4
    elif e in ("sospecha", "presumido"): eyes, mouth = "half", "smirk"
    elif e == "pensativo": look, mouth, brow_up = (0.6, -0.6), "flat", 0.4
    elif e in ("mareado",): eyes, mouth = "spiral", "o"
    elif e in ("muerto",): eyes, mouth = "x", "flat"
    elif e in ("dormido",): eyes, mouth = "happy", "flat"
    elif e == "normal": mouth = "smile"
    if blink and eyes in ("normal", "wide", "half"): eyes = "blink"
    lw = int(0.015 * u)
    ex, ey, er = 0.072 * u, cy - 0.005 * u, 0.042 * u
    for side in (-1, 1):
        x = cx + side * ex
        if eyes == "happy":
            d.arc([x - 0.032 * u, ey - 0.017 * u, x + 0.032 * u, ey + 0.047 * u], 198, 342, fill=INK, width=lw)
        elif eyes == "blink":
            d.line([(x - er, ey), (x + er, ey)], fill=INK, width=lw)
        elif eyes == "x":
            for a in (1, -1):
                d.line([(x - 0.03 * u, ey - a * 0.03 * u), (x + 0.03 * u, ey + a * 0.03 * u)], fill=INK, width=int(lw * 1.2))
        elif eyes == "spiral":
            pts = [(x + math.cos(a) * (0.004 + a * 0.0032) * u, ey + math.sin(a) * (0.004 + a * 0.0032) * u)
                   for a in np.arange(0, 14, 0.3)]
            d.line(pts, fill=INK, width=int(lw * 0.75))
        else:
            r = er * (1.3 if eyes == "wide" else 1.0)
            d.ellipse([x - r, ey - r, x + r, ey + r], fill=(255, 255, 255, 255), outline=INK, width=int(0.013 * u))
            pr = r * (0.3 if eyes == "wide" else 0.45)
            px, py = x + look[0] * r * 0.45, ey + look[1] * r * 0.45
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=INK)
            d.ellipse([px - pr * 0.65, py - pr * 0.65, px - pr * 0.05, py - pr * 0.05], fill=(255, 255, 255, 255))
            if eyes == "half":
                d.rectangle([x - r - 4, ey - r - 4, x + r + 4, ey - r * 0.05], fill=(244, 241, 234, 255))
                d.line([(x - r, ey - r * 0.05), (x + r, ey - r * 0.05)], fill=INK, width=int(0.014 * u))
    # cejas
    by = ey - (0.07 + brow_up * 0.03) * u
    for side in (-1, 1):
        x = cx + side * ex
        k = brow_ang * 0.03 * u            # >0: enfado (extremo interior más bajo); <0: tristeza
        pi_ = (x - side * 0.032 * u, by + k); po = (x + side * 0.032 * u, by - k)
        mid = (x, (pi_[1] + po[1]) / 2 - 0.009 * u)
        d.line([pi_, mid, po], fill=INK, width=int(0.014 * u), joint="curve")
    # boca
    mx, my = cx, cy + 0.085 * u
    mw = int(0.014 * u)
    if mouth == "smile":
        d.arc([mx - 0.045 * u, my - 0.085 * u, mx + 0.045 * u, my + 0.005 * u], 29, 151, fill=INK, width=mw)
    elif mouth == "flat":
        d.line([(mx - 0.03 * u, my), (mx + 0.03 * u, my)], fill=INK, width=mw)
    elif mouth == "frown":
        d.arc([mx - 0.04 * u, my, mx + 0.04 * u, my + 0.08 * u], 214, 326, fill=INK, width=mw)
    elif mouth == "smirk":
        d.line([(mx - 0.035 * u, my + 0.005 * u), (mx + 0.01 * u, my + 0.012 * u), (mx + 0.045 * u, my - 0.02 * u)],
               fill=INK, width=mw, joint="curve")
    elif mouth == "o":
        d.ellipse([mx - 0.02 * u, my - 0.021 * u, mx + 0.02 * u, my + 0.031 * u], fill=(90, 30, 36, 255), outline=INK,
                  width=int(0.012 * u))
    elif mouth == "grin":
        w, h = 0.058 * u, 0.042 * u
        d.chord([mx - w, my - 0.06 * u, mx + w, my + h * 1.3], 0, 180, fill=(122, 38, 48, 255), outline=INK,
                width=int(0.013 * u))
        d.rectangle([mx - w * 0.8, my - 0.015 * u, mx + w * 0.8, my + 0.0 * u], fill=(255, 255, 255, 255))
    elif mouth == "teeth":
        w, h = 0.06 * 1.4 * u / 2, 0.045 * u / 2
        d.rounded_rectangle([mx - w, my - h, mx + w, my + h], radius=0.012 * u, fill=(255, 255, 255, 255), outline=INK,
                            width=int(0.013 * u))
        d.line([(mx - w, my), (mx + w, my)], fill=INK, width=int(0.008 * u))
        for i in range(-2, 3):
            d.line([(mx + i * 0.017 * u, my - h), (mx + i * 0.017 * u, my + h)], fill=INK, width=int(0.008 * u))
    if "lentes" in extras:
        for side in (-1, 1):
            x = cx + side * ex; r = er * 1.45
            d.rounded_rectangle([x - r, ey - r * 0.85, x + r, ey + r * 0.85], radius=r * 0.3, outline=INK,
                                width=int(0.012 * u))
        d.line([(cx - ex + er * 1.45, ey), (cx + ex - er * 1.45, ey)], fill=INK, width=int(0.012 * u))
    return im.resize((512, 512), Image.LANCZOS)

class Stickman(Character):
    """Personaje de palito: misma API (poses, objetos en la mano) que Character."""
    def face_layer(self, R, expr, talk, blink):
        ex = tuple(a for a in self.s["accesorios"] if a in ("lentes",))
        key = ("stickface", expr, bool(blink), ex)
        return R.layer(key, lambda: face_stick(expr, blink, ex))

    def build(self, R, out, root, pose, expr, talk, t):
        s = self.s; P = pose.get; sc = self.scale
        root = root @ S(sc, sc, sc) if sc != 1.0 else root
        Wc = s.get("color_palito", STICK_WHITE)
        kw = dict(spec=0.35, shin=40)
        base = root @ T(0, P("bob", 0.0), 0)
        HIP = 0.92
        for side, sx in (("l", 1), ("r", -1)):
            hip = base @ T(sx * 0.09, HIP, 0) @ Rx(-P("hip_" + side, 0.0)) @ Rz(sx * P("hipz_" + side, 0.0))
            rbox(R, out, hip @ T(0, -0.22, 0), (0.11, 0.55, 0.11), 0.054, Wc, **kw)
            knee = hip @ T(0, -0.44, 0) @ Rx(P("knee_" + side, 0.0))
            rbox(R, out, knee @ T(0, -0.21, 0), (0.105, 0.52, 0.105), 0.052, Wc, **kw)
            rbox(R, out, knee @ T(0, -0.43, 0.06), (0.15, 0.1, 0.25), 0.05, Wc, **kw)
        tor = base @ T(0, HIP, 0) @ Ry(P("twist", 0.0)) @ Rx(P("lean", 0.0)) @ Rz(P("sway", 0.0))
        rbox(R, out, tor @ T(0, 0.34, 0), (0.11, 0.72, 0.11), 0.054, Wc, **kw)        # columna
        shirt = s.get("color_camisa")
        if s.get("torso", True) and shirt:
            rbox(R, out, tor @ T(0, 0.38, 0), (0.34, 0.52, 0.24), (0.15, 0.12, 0.11), shirt, spec=0.2, shin=20)
            if s.get("cinturon_palito", True):
                rbox(R, out, tor @ T(0, 0.16, 0), (0.35, 0.05, 0.25), (0.02, 0.02, 0.1), "#4a2c1c", spec=0.3)
                rbox(R, out, tor @ T(0, 0.16, 0.125), (0.06, 0.055, 0.02), 0.01, "#e8c04a", spec=1.0)
        for side, sx in (("l", 1), ("r", -1)):
            sh = tor @ T(sx * 0.13, 0.6, 0) @ Rz(sx * P("shz_" + side, 0.06)) @ Rx(-P("sh_" + side, 0.0)) \
                 @ Ry(sx * P("shy_" + side, 0.0))
            rbox(R, out, sh @ T(0, -0.19, 0), (0.1, 0.48, 0.1), 0.05, Wc, **kw)
            el = sh @ T(0, -0.38, 0) @ Rx(-P("el_" + side, 0.0))
            rbox(R, out, el @ T(0, -0.18, 0), (0.095, 0.46, 0.095), 0.047, Wc, **kw)
            rbox(R, out, el @ T(0, -0.39, 0), (0.15, 0.15, 0.15), 0.074, Wc, **kw)
            if side == "r" and P("hold"):
                self._held(R, out, el @ T(0, -0.47, 0.08), P("hold"), t)
        neck = tor @ T(0, 0.7, 0) @ Ry(P("head_y", 0.0)) @ Rx(P("head_x", 0.0)) @ Rz(P("head_z", 0.0))
        head = neck @ T(0, 0.33, 0)
        blink = ((t + self.blink_off) % 3.3) < 0.12
        fl = self.face_layer(R, expr, talk, blink)
        rbox(R, out, head, (0.64, 0.62, 0.6), (0.315, 0.305, 0.295), Wc, tex=fl, spec=0.3, shin=40)
        if "bandana" in s["accesorios"]:
            bc = s.get("color_bandana", "#d8312b")
            cyl(R, out, head @ T(0, 0.13, 0) @ Rx(-0.08), 0.305, 0.29, 0.12, bc, seg=28, spec=0.2)
            for k_, a in enumerate((0.5, -0.3)):
                rbox(R, out, head @ T(-0.06 + 0.1 * k_, 0.08 - 0.06 * k_, -0.33) @ Rz(a) @ Rx(0.3), (0.22, 0.08, 0.03),
                     0.015, bc, spec=0.2)
        if s["sombrero"]:
            self._hat(R, out, head @ T(0, -0.02, 0), s["sombrero"], s.get("color_sombrero"))

def make_character(cid, spec):
    spec = spec or {}
    return Stickman(cid, spec) if spec.get("estilo") == "palito" else Character(cid, spec)
