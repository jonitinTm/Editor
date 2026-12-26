#!/usr/bin/env python3
"""Genera un short vertical (9:16) de historieta con personajes de bloques a partir de un guion JSON.

Uso:  python3 render_short.py guion.json salida.mp4 [--rapido] [--miniatura miniatura.png] [--desde N --hasta M]
"""
import argparse, json, math, os, re, subprocess, sys, time
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Ry, Rx, Rz, hexcol
from world import (Character, build_set, build_prop, pose_for, root_matrix, ENVS, ACTION_FACE, DISFRACES, FONT, merge, rbox, cyl)
import random
import audio as A
from particles import Emitter, Weather

PI = math.pi
SPEEDS = {"caminar": 1.7, "correr": 4.6, "correr_asustado": 5.0, "flotar": 3.0, "agitarse": 9.0}

# ================================================================ texto con colores
MARKS = {"**": (255, 214, 10), "##": (255, 70, 70), "++": (95, 175, 255)}   # amarillo, rojo, azul

def tokenize(text):
    """Divide en palabras y asigna color según marcas **amarillo** ##rojo## ++verde++."""
    words = []; active = None
    for raw in text.split():
        w = raw; col = active
        for m in MARKS:
            if w.startswith(m):
                active = m; col = m; w = w[len(m):]
                break
        closing = None
        for m in MARKS:
            idx = w.find(m)
            if idx >= 0:
                closing = m; w = w[:idx] + w[idx + len(m):]
        if closing:
            col = closing; active = None
        if w:
            words.append((w, MARKS[col] if col else (255, 255, 255)))
    return words

MARCA_RE = re.compile(r"^\[(?:(\w+):)?([\wñáéíóú_]+)\]$")

PARTICULAS_CARA = {   # cara -> (partícula, cantidad, duración, color)
    "furia": ("humo", 16, 1.2, (0.95, 0.95, 0.95)), "enojado": ("humo", 8, 0.8, (0.95, 0.95, 0.95)),
    "llanto": ("lagrimas", 30, 1.6, None), "llorar": ("lagrimas", 18, 1.2, None),
    "emocionado": ("estrellas", 18, 0.6, None), "orgulloso": ("estrellas", 12, 0.5, None),
    "amor": ("corazones", 14, 1.2, None), "beso": ("corazones", 10, 1.0, None),
    "dinero": ("dinero", 24, 1.0, None), "carcajada": ("lagrimas", 10, 0.8, None),
    "terror": ("chispas", 14, 0.25, (0.6, 0.75, 1.0)), "monstruo": ("humo", 10, 1.4, (0.25, 0.15, 0.35)), "shock": ("chispas", 10, 0.2, (1.0, 1.0, 1.0)),
}

def extraer_marcas(text, who):
    """Caras dentro de la frase: «Pero entonces [terror] vi a [poli:furia] la policía». Sin nombre = quien habla.
    Devuelve el texto limpio y [(índice de palabra, personaje, cara)]."""
    out, marcas = [], []
    for w in text.split():
        m = MARCA_RE.match(w)
        if m:
            marcas.append((len(out), m.group(1) or who, m.group(2)))
        else:
            out.append(w)
    return " ".join(out), marcas

def word_times(words, dur):
    weights = []
    for w, _ in words:
        k = len(re.sub(r"[^\wáéíóúñü]", "", w.lower())) + 1.5
        if re.search(r"[.!?…]$", w): k += 4
        elif re.search(r"[,;:]$", w): k += 2
        weights.append(k)
    tot = sum(weights) or 1
    out = []; acc = 0.0
    for k in weights:
        out.append(acc / tot * dur); acc += k
    return out

# ================================================================ overlays
class Overlay:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.fonts = {}
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
        self.vig = np.clip(1.0 - 0.5 * np.clip(d - 0.3, 0, 1) ** 1.5, 0, 1)[..., None].astype(np.float32)

    def font(self, sz, path=FONT):
        k = (sz, path)
        if k not in self.fonts:
            self.fonts[k] = ImageFont.truetype(path, sz)
        return self.fonts[k]

    def text_img(self, text, sz, fill, stroke=14):
        f = self.font(sz)
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        bb = tmp.textbbox((0, 0), text, font=f, stroke_width=stroke)
        w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        # sombra
        d.text((20 - bb[0] + 6, 20 - bb[1] + 8), text, font=f, fill=(0, 0, 0, 120), stroke_width=stroke, stroke_fill=(0, 0, 0, 120))
        d.text((20 - bb[0], 20 - bb[1]), text, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        return im

    def caption(self, img, words_cols, age, y_frac=0.69, sz=96):
        """words_cols: lista de (palabra, color). age: segundos desde que apareció (para el 'pop')."""
        if not words_cols: return
        # dibuja cada palabra con su color, en una línea (o dos si es largo)
        parts = [self.text_img(w, sz, c) for w, c in words_cols]
        space = int(sz * 0.18)
        lines = [[]]; lw = 0
        for p in parts:
            if lines[-1] and lw + p.width > self.W * 0.9:
                lines.append([]); lw = 0
            lines[-1].append(p); lw += p.width + space
        k = 1.0 + 0.22 * math.exp(-age * 22) if age < 0.4 else 1.0
        y = self.H * y_frac - (len(lines) * sz * 1.05) / 2
        for ln in lines:
            tw = sum(p.width for p in ln) + space * (len(ln) - 1)
            hh = max(p.height for p in ln)
            row = Image.new("RGBA", (tw, hh), (0, 0, 0, 0)); x = 0
            for p in ln:
                row.alpha_composite(p, (x, (hh - p.height) // 2)); x += p.width + space
            if abs(k - 1) > 0.01:
                row = row.resize((int(row.width * k), int(row.height * k)), Image.BICUBIC)
            img.alpha_composite(row, (int((self.W - row.width) / 2), int(y - (row.height - hh) / 2)))
            y += sz * 1.05

    def card(self, img, text, age, color=(255, 214, 10)):
        """Rótulo grande centrado (p. ej. 'AL DÍA SIGUIENTE...')."""
        a = min(1.0, age / 0.15)
        dim = Image.new("RGBA", img.size, (0, 0, 0, int(110 * a)))
        img.alpha_composite(dim)
        lines = text.upper().split("\n")
        y = self.H * 0.45 - len(lines) * 75
        for ln in lines:
            im = self.text_img(ln, 128, color, stroke=16)
            if im.width > self.W * 0.92:
                im = im.resize((int(self.W * 0.92), int(im.height * self.W * 0.92 / im.width)), Image.BICUBIC)
            img.alpha_composite(im, (int((self.W - im.width) / 2), int(y))); y += 150

    def header(self, img, text):
        im = self.text_img(text, 78, (255, 255, 255), stroke=10)
        img.alpha_composite(im, (int((self.W - im.width) / 2), int(self.H * 0.09)))

    def pop_word(self, img, text, x, y, age, sz=76, fill=(255, 255, 255)):
        """Palabra pequeña clavada a un punto 3D (p. ej. "oof" sobre alguien que se rompe)."""
        if age < 0: return
        im = self.text_img(text, sz, fill, stroke=9)
        k = 1.0 + 0.45 * math.exp(-age * 14) * math.cos(age * 30)
        k = max(0.3, min(1.6, k * min(1.0, age * 9)))
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.BILINEAR)
        img.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2 - 40 * min(age, 1.5))))

    def icon(self, img, kind, x, y, age, sz=110):
        """Icono de reacción sobre la cabeza: ! ? !? ... zzz enfado sudor idea corazon."""
        if age < 0: return
        k = max(0.0, min(1.0, age * 7)); k = k * (1 + 0.35 * math.exp(-age * 9) * math.sin(age * 28))
        S_ = max(8, int(sz * k))
        im = Image.new("RGBA", (S_ * 2, S_ * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S_
        wob = math.sin(age * 9) * 0.06
        if kind in ("!", "?", "!?", "...", "zzz", "!!"):
            col = {"!": (255, 214, 40), "!!": (255, 70, 60), "?": (120, 200, 255), "!?": (255, 140, 40),
                   "...": (255, 255, 255), "zzz": (190, 210, 255)}[kind]
            t_ = kind if kind != "zzz" else "z z z"
            ti = self.text_img(t_, int(S_ * (1.1 if len(kind) < 3 else 0.6)), col, stroke=max(4, S_ // 9))
            ti = ti.rotate(-wob * 180 / PI * 2, resample=Image.BICUBIC, expand=True)
            img.alpha_composite(ti, (int(x - ti.width / 2), int(y - ti.height / 2 - age * 6)))
            return
        if kind == "enfado":   # marca de enfado: cuatro arcos rojos
            r = S_ * 0.42; w = max(5, S_ // 7)
            for a in range(4):
                ang = a * 90 + 45
                cx_, cy_ = c + math.cos(math.radians(ang)) * r * 0.75, c + math.sin(math.radians(ang)) * r * 0.75
                d.arc([cx_ - r * 0.6, cy_ - r * 0.6, cx_ + r * 0.6, cy_ + r * 0.6], ang + 90, ang + 270,
                      fill=(20, 20, 20, 255), width=w + 6)
                d.arc([cx_ - r * 0.6, cy_ - r * 0.6, cx_ + r * 0.6, cy_ + r * 0.6], ang + 90, ang + 270,
                      fill=(235, 40, 40, 255), width=w)
        elif kind == "sudor":
            dy = (age * 0.6 % 1.0) * S_ * 0.5
            d.ellipse([c - S_ * 0.28, c - S_ * 0.05 + dy, c + S_ * 0.28, c + S_ * 0.5 + dy], fill=(120, 195, 255, 255),
                      outline=(20, 40, 80, 255), width=max(3, S_ // 18))
            d.polygon([(c, c - S_ * 0.5 + dy), (c - S_ * 0.25, c + S_ * 0.08 + dy), (c + S_ * 0.25, c + S_ * 0.08 + dy)],
                      fill=(120, 195, 255, 255))
            d.ellipse([c - S_ * 0.12, c + S_ * 0.08 + dy, c - S_ * 0.02, c + S_ * 0.22 + dy], fill=(255, 255, 255, 230))
        elif kind == "idea":
            glow = 0.5 + 0.5 * math.sin(age * 10)
            d.ellipse([c - S_ * 0.55, c - S_ * 0.75, c + S_ * 0.55, c + S_ * 0.35], fill=(255, 235, 120, int(120 * glow)))
            d.ellipse([c - S_ * 0.35, c - S_ * 0.6, c + S_ * 0.35, c + S_ * 0.15], fill=(255, 225, 60, 255),
                      outline=(30, 30, 30, 255), width=max(3, S_ // 16))
            d.rectangle([c - S_ * 0.16, c + S_ * 0.12, c + S_ * 0.16, c + S_ * 0.35], fill=(150, 150, 160, 255),
                        outline=(30, 30, 30, 255), width=max(3, S_ // 18))
        elif kind == "corazon":
            s_ = S_ * 0.4
            d.polygon([(c, c + s_), (c - s_ * 1.05, c - s_ * 0.1), (c - s_ * 0.6, c - s_ * 0.75), (c, c - s_ * 0.35),
                       (c + s_ * 0.6, c - s_ * 0.75), (c + s_ * 1.05, c - s_ * 0.1)], fill=(235, 40, 70, 255))
            d.ellipse([c - s_ * 1.05, c - s_ * 0.85, c, c + s_ * 0.15], fill=(235, 40, 70, 255))
            d.ellipse([c, c - s_ * 0.85, c + s_ * 1.05, c + s_ * 0.15], fill=(235, 40, 70, 255))
        im = im.rotate(-wob * 180 / PI, resample=Image.BICUBIC)
        img.alpha_composite(im, (int(x - S_), int(y - S_)))

    def speed_lines(self, img, fi, age):
        """Líneas de acción tipo manga desde los bordes hacia el centro."""
        rs = random.Random(fi // 2)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        cx, cy = self.W / 2, self.H * 0.42; Rm = math.hypot(self.W, self.H) * 0.62
        a_ = int(min(1.0, age * 8) * 200)
        for _ in range(70):
            ang = rs.uniform(0, 2 * PI); r0 = rs.uniform(0.42, 0.62) * self.W; w = rs.uniform(0.004, 0.012)
            p1 = (cx + math.cos(ang) * r0, cy + math.sin(ang) * r0 * 1.3)
            pa = (cx + math.cos(ang - w) * Rm, cy + math.sin(ang - w) * Rm * 1.3)
            pb = (cx + math.cos(ang + w) * Rm, cy + math.sin(ang + w) * Rm * 1.3)
            d.polygon([p1, pa, pb], fill=(255, 255, 255, a_))
        img.alpha_composite(lay)

    def whip(self, img, p, sign=1):
        """Transición en barrido (de claude-animation-skills/stick-figure, MIT): desplaza y emborrona en horizontal."""
        if p <= 0.001: return img
        arr = np.asarray(img.convert("RGB"), np.float32)
        dx = int(sign * p * 0.39 * self.W); blur = p * 0.24 * self.W
        n = 9; acc = np.zeros_like(arr)
        for k in range(n):
            off = int(dx + (k / (n - 1) - 0.5) * blur)
            acc += np.roll(arr, off, axis=1)
        return Image.fromarray(np.clip(acc / n, 0, 255).astype(np.uint8)).convert("RGBA")

    def grain(self, img, fi, amt=0.06):
        if not hasattr(self, "_grains"):
            rs = np.random.RandomState(3)
            self._grains = [rs.normal(0, 1, (self.H // 2, self.W // 2)).astype(np.float32) for _ in range(4)]
        g = self._grains[fi % 4]
        g = np.repeat(np.repeat(g, 2, 0), 2, 1)[:self.H, :self.W, None]
        arr = np.asarray(img.convert("RGB"), np.float32)
        arr = arr + g * 255 * amt * (1 - np.abs(arr / 255 - 0.5) * 1.2)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

    def nametag(self, img, text, x, y, sz=46):
        im = self.text_img(text, sz, (255, 255, 255), stroke=7)
        img.alpha_composite(im, (int(x - im.width / 2), int(y - im.height)))

    def bubble(self, img, text, x, y):
        f = self.font(52)
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        words = text.split(); lines = []; cur = ""
        for w in words:
            t = (cur + " " + w).strip()
            if d0.textlength(t, font=f) < 620: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
        tw = max(d0.textlength(l, font=f) for l in lines) + 60
        th = len(lines) * 62 + 40
        x0 = int(min(max(30, x - tw / 2), self.W - tw - 30)); y0 = int(max(40, y - th - 50))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([x0, y0, x0 + tw, y0 + th], 30, fill=(255, 255, 255, 235), outline=(0, 0, 0, 255), width=5)
        cx = min(max(x, x0 + 40), x0 + tw - 40)
        d.polygon([(cx - 22, y0 + th - 3), (cx + 22, y0 + th - 3), (cx, y0 + th + 35)], fill=(255, 255, 255, 235))
        d.line([(cx - 22, y0 + th), (cx, y0 + th + 35), (cx + 22, y0 + th)], fill=(0, 0, 0, 255), width=5)
        for i, l in enumerate(lines):
            d.text((x0 + 30, y0 + 20 + i * 62), l, font=f, fill=(20, 20, 20, 255))

    tono_sombras = (-0.025, 0.012, 0.045)
    tono_luces = (0.045, 0.018, -0.03)

    def grade(self, img, bw=False, tint=None):
        arr = np.asarray(img, dtype=np.float32)
        if bw:
            g = arr @ np.array([0.3, 0.59, 0.11], np.float32)
            arr = np.repeat(g[..., None], 3, -1) * np.array([1.05, 1.0, 0.9], np.float32)
        else:
            g = arr.mean(-1, keepdims=True)
            arr = g + (arr - g) * 1.12
        arr = (arr - 128) * 1.04 + 128
        if getattr(self, "cine_grade", True) and not bw:     # look de película: curva en S y tonos partidos
            x = np.clip(arr / 255.0, 0, 1)
            x = x * 0.72 + (x * x * (3 - 2 * x)) * 0.28
            lum = x @ np.array([0.3, 0.59, 0.11], np.float32)
            sh_ = ((1 - lum) ** 2)[..., None]; hi_ = (lum ** 2)[..., None]
            x = x + sh_ * np.array(self.tono_sombras, np.float32) + hi_ * np.array(self.tono_luces, np.float32)
            arr = x * 255.0
        # resplandor (bloom) de zonas muy brillantes
        small = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((self.W // 6, self.H // 6), Image.BILINEAR)
        sa = np.asarray(small, np.float32)
        lum = sa.max(-1, keepdims=True)
        br = np.clip((lum - 215) / 40, 0, 1) * sa
        bl = Image.fromarray(np.clip(br, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
        bl = np.asarray(bl.resize((self.W, self.H), Image.BILINEAR), np.float32)
        arr = arr + bl * 1.1
        arr *= self.vig
        if tint is not None:
            c, a = tint
            arr = arr * (1 - a) + np.array(c, np.float32) * a
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

# ================================================================ cámara
def smoothstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def head_pos(st, ch):
    sc = ch.scale
    ly = st.get("lying", 0.0)
    f = np.array([math.sin(st["yaw"]), 0, math.cos(st["yaw"])])
    ln_ = st.get("lean", 0.0)
    up = np.array([st["x"], 0.92 * sc + 1.17 * sc * math.cos(ln_) + st.get("bob", 0) + st.get("sit", 0) + st.get("y", 0.0)
                   + st.get("fly", 0.0), st["z"]]) + f * 1.17 * sc * math.sin(ln_)
    down = np.array([st["x"], 0.45, st["z"]]) - f * 2.09 * sc
    return up * (1 - ly) + down * ly

def camera_for(spec, states, chars, elapsed, default_actor):
    spec = spec or {}
    plano = spec.get("plano", "medio")
    who = spec.get("de", default_actor)
    ang = math.radians(spec.get("angulo", 0))
    distk = spec.get("dist", 1.0)
    alt = spec.get("altura", 0.0)
    mov = spec.get("mov", "suave")
    fov = spec.get("fov", 50)
    e = elapsed
    if mov == "suave": distk *= 1 - min(0.12, 0.03 * e)
    elif mov == "acercar": distk *= 1 - min(0.45, 0.16 * e)
    elif mov == "alejar": distk *= 1 + min(0.8, 0.22 * e)
    elif mov == "orbita": ang += math.radians(min(60, 14 * e))
    elif mov == "subir": alt += min(2.0, 0.5 * e)
    if plano == "fija":
        return np.array(spec["pos"], float), np.array(spec["mira"], float), fov
    if who not in states:
        c = np.array([0, 1.6, 0.0]); eye = c + np.array([math.sin(ang), 0, math.cos(ang)]) * 9 * distk + [0, 1.0 + alt, 0]
        return eye, c, fov
    st = states[who]; ch = chars[who]
    yaw = st["yaw"] + ang
    fd = np.array([math.sin(yaw), 0, math.cos(yaw)])
    rt = np.array([-math.cos(yaw), 0, math.sin(yaw)])
    hp = head_pos(st, ch)
    base = np.array([st["x"], 0, st["z"]])
    sc = ch.scale
    if plano == "cara":
        dz_ = 1.22 if getattr(ch, "s", {}).get("sombrero") in DISFRACES else 1.0     # con disfraz: que quepa la capucha
        tgt = hp + [0, -0.22 + 0.1 * (dz_ - 1) * 4, 0]; eye = hp + fd * 2.0 * distk * sc * dz_ + [0, -0.05 + alt + 0.1 * (dz_ - 1) * 4, 0]
        fov = spec.get("fov", 44)
    elif plano == "medio":
        tgt = base + [0, 1.62 * sc, 0]; tgt[1] = hp[1] - 0.47 * sc; eye = tgt + fd * 3.0 * distk * sc + [0, 0.15 + alt, 0]
    elif plano == "cuerpo":
        tgt = base + [0, 1.2 * sc, 0]; eye = tgt + fd * 5.0 * distk * sc + [0, 0.45 + alt, 0]
    elif plano == "amplio":
        tgt = base + [0, 1.5, 0]; eye = tgt + fd * 11.0 * distk + [0, 2.6 + alt, 0]; fov = spec.get("fov", 52)
    elif plano == "picado":
        tgt = hp + [0, -0.3, 0]; eye = tgt + fd * 1.9 * distk + [0, 2.4 + alt, 0]
    elif plano == "contrapicado":
        tgt = hp + [0, 0.05, 0]; eye = base + fd * 2.3 * distk + [0, 0.5 + alt, 0]; fov = spec.get("fov", 56)
    elif plano == "lado":
        fd2 = np.array([math.sin(yaw + PI / 2), 0, math.cos(yaw + PI / 2)])
        tgt = base + [0, 1.6 * sc, 0]; eye = tgt + fd2 * 3.2 * distk + [0, 0.2 + alt, 0]
    elif plano == "espalda":
        tgt = hp + fd * 2.0 + [0, -0.3, 0]; eye = hp - fd * 1.6 * distk + rt * 0.5 + [0, 0.25 + alt, 0]
    elif plano == "aereo":
        tgt = base + [0, 0.5, 0]; eye = tgt + fd * 6 * distk + [0, 13 + alt, 0]; fov = spec.get("fov", 55)
    elif plano in ("hombro", "dos"):
        other = spec.get("a")
        if other not in states:
            others = [k for k in states if k != who and states[k].get("visible", True)]
            other = others[0] if others else who
        so = states[other]; ho = head_pos(so, chars[other])
        if plano == "hombro":
            d = ho - hp; d[1] = 0; n = np.linalg.norm(d); d = d / n if n > 1e-6 else fd
            r2 = np.array([-d[2], 0, d[0]])
            eye = hp - d * 1.1 * distk + r2 * 0.55 + [0, 0.2 + alt, 0]
            tgt = ho + [0, -0.12, 0]; fov = spec.get("fov", 46)
        else:
            mid = (hp + ho) / 2; mid[1] -= 0.4
            d = ho - hp; d[1] = 0; sep = np.linalg.norm(d)
            n = np.array([-d[2], 0, d[0]]) / (sep + 1e-9)
            pref = np.array([math.sin(ang), 0, math.cos(ang)])
            if np.dot(n, pref) < 0: n = -n
            # diagonal: gira 40° hacia el primer personaje para que se solapen en profundidad
            dd = d / (sep + 1e-9); rot = math.radians(spec.get("giro", 40))
            n = n * math.cos(rot) - dd * math.sin(rot); n /= np.linalg.norm(n)
            perp = abs(np.dot(d, np.array([-n[2], 0, n[0]])))
            half = math.atan(math.tan(math.radians(fov) / 2) * 0.5625)
            dist_ = (perp / 2 + 0.8) / math.tan(half)
            eye = mid + n * max(3.0, dist_) * distk + [0, 0.45 + alt, 0]; tgt = mid
    elif plano == "pov":
        eye = hp + fd * 0.35; tgt = hp + fd * 4 + [0, -0.3, 0]
    else:
        raise ValueError(f"Plano desconocido: {plano}")
    # cámara en mano
    hh = 0.012 if plano == "cara" else 0.025
    eye = eye + np.array([math.sin(e * 1.3) * hh, math.sin(e * 1.7 + 1) * hh, 0])
    return eye, tgt, fov

# ================================================================ guion → línea de tiempo
def build_timeline(story, fps, fast=False):
    chars = {cid: Character(cid, spec) for cid, spec in story.get("personajes", {}).items()}
    narr = story.get("narrador", {})
    vcfg = {"narrador": narr}
    for cid, spec in story.get("personajes", {}).items():
        vcfg[cid] = spec.get("voz", {})
    lines = []
    t = 0.0
    cache = {}
    for si, sc in enumerate(story["escenas"]):
        for li, ln in enumerate(sc.get("lineas", [])):
            who = ln.get("quien", "narrador")
            text, marcas = extraer_marcas(ln.get("texto", ""), who)
            wav = None
            if text and who != "nadie":
                vc = vcfg.get(who, {}) or {}
                key = (text, json.dumps(vc, sort_keys=True), ln.get("emocion"))
                if ln.get("audio"):
                    wav = A.load_line_audio(ln["audio"])
                else:
                    if key not in cache:
                        dflt_v = 1.3 if who == "narrador" else 1.25
                        dflt_t = 0.94 if who == "narrador" else 1.0
                        ins = vc.get("instrucciones")
                        if ln.get("emocion"):
                            ins = ((ins + "\n") if ins else "") + "Emotion for this line: " + ln["emocion"]
                        cache[key] = A.tts(text, vc.get("voz", narr.get("voz", "em_alex")),
                                           vc.get("velocidad", dflt_v), vc.get("tono", dflt_t), vc.get("hablante"),
                                           estilo=story.get("procesado_voz", "locutor"), instrucciones=ins,
                                           respaldo=vc.get("respaldo", "em_alex"))
                    wav = cache[key]
            vdur = len(wav) / A.SR if wav is not None else 0.0
            dur = max(vdur + ln.get("pausa", story.get("pausa", 0.04)), ln.get("duracion", 0.0), 0.4)
            words = tokenize(text) if text else []
            wt = word_times(words, vdur) if words else []
            caras_t = [((wt[i] if i < len(wt) else vdur) - 0.06, q, ex) for i, q, ex in marcas]
            lines.append(dict(scene=si, idx=li, t0=t, dur=dur, who=who, wav=wav, vdur=vdur, words=words, wt=wt, caras_t=caras_t,
                              env=A.envelope(wav, fps) if wav is not None else None, spec=ln))
            t += dur
    return chars, lines, t

def build_audio(story, lines, total, tmpdir):
    n = int((total + 0.5) * A.SR)
    voice = np.zeros(n); fx = np.zeros(n)
    for L in lines:
        if L["wav"] is not None:
            A._place(voice, L["wav"] * L["spec"].get("volumen", 1.0), L["t0"] + 0.03)
        s = L["spec"].get("sfx")
        if s:
            for name in (s if isinstance(s, list) else [s]):
                delay = 0.0
                if isinstance(name, dict):
                    delay = name.get("t", 0.0); vol = name.get("vol", 1.0); name = name["nombre"]
                else:
                    vol = 1.0
                A._place(fx, A.sfx(name) * 0.8 * vol, L["t0"] + delay)
        # tecleo para las pantallas que escriben solas ("escribir")
        for p in story["escenas"][L["scene"]].get("props", []):
            if p.get("escribir") and p.get("texto") and p.get("aparece", 0) == L["idx"]:
                last = p["texto"].split("\n")[-1]; nk = max(1, len(last) // 2)
                dt = float(p["escribir"]) / nk
                clk = A.sfx("toc")
                for k in range(nk):
                    A._place(fx, clk[: int(0.06 * A.SR)] * (0.22 + 0.1 * ((k * 7) % 3)), L["t0"] + 0.15 + k * dt)
    mus = story.get("musica", "misterio")
    if mus and mus != "ninguna":
        if os.path.exists(str(mus)):
            m = A.load_audio_file(mus)
            reps = int(math.ceil(n / len(m)))
            m = np.tile(m, reps)[:n]
            m = m / (np.abs(m).max() + 1e-9) * 0.8
        else:
            m = A.music(mus, n / A.SR)
            m = np.pad(m, (0, max(0, n - len(m))))[:n]
        # ducking bajo la voz
        env = np.abs(voice)
        k = int(A.SR * 0.25)
        env = np.convolve(env, np.ones(k) / k, mode="same")
        env = np.clip(env / 0.15, 0, 1)
        vol = story.get("volumen_musica", 0.28)
        m = m * vol * (1 - 0.45 * env)
        # silencios de música por línea
        for L in lines:
            if L["spec"].get("musica") == "parar":
                a = int(L["t0"] * A.SR); b = int((L["t0"] + L["dur"]) * A.SR)
                m[a:b] *= 0.0
    else:
        m = np.zeros(n)
    mix = voice * 1.0 + fx * 0.9 + m
    mix = mix / max(1.0, np.abs(mix).max() / 0.98)
    path = os.path.join(tmpdir, "mezcla.wav")
    A.write_wav(path, mix)
    return path

# ================================================================ simulación de escena
def init_states(scene, chars):
    states = {}
    for cid, a in scene.get("actores", {}).items():
        if cid not in chars:
            raise ValueError(f"Actor '{cid}' no está en 'personajes'")
        pos = a.get("pos", [0, 0])
        yaw = a.get("mira", 0)
        states[cid] = dict(x=float(pos[0]), z=float(pos[1]), yaw=math.radians(yaw) if not isinstance(yaw, str) else 0.0,
                           look=yaw if isinstance(yaw, str) else None, action=a.get("accion", "quieto"), at0=0.0,
                           expr=a.get("cara"), hold=a.get("objeto"), visible=a.get("visible", True),
                           target=None, speed=1.7, after="quieto", lying=0.0, bob=0.0, y=float(a.get("altura", 0.0)))
        extra = {k: a[k] for k in ("aura", "brillo", "color_pelo", "color_objeto") if k in a}
        if extra: apply_cmd(states[cid], extra, 0.0)
    return states

def apply_cmd(st, cmd, t):
    if "pos" in cmd:
        st["x"], st["z"] = map(float, cmd["pos"]); st["target"] = None
    if "accion" in cmd:
        st["action"] = cmd["accion"]; st["at0"] = t
    if "a" in cmd:
        st["target"] = (float(cmd["a"][0]), float(cmd["a"][1]))
        st["speed"] = cmd.get("velocidad", SPEEDS.get(st["action"], 1.7))
        if st["action"] not in SPEEDS:
            st["action"] = "caminar"; st["at0"] = t
        st["after"] = cmd.get("despues", "quieto")
    if "salir_volando" in cmd:      # empujón: vuela hacia atrás agitándose y cae tumbado
        st["target"] = (float(cmd["salir_volando"][0]), float(cmd["salir_volando"][1]))
        st["speed"] = cmd.get("velocidad", 9.0); st["action"] = "agitarse"; st["at0"] = t
        st["after"] = cmd.get("despues", "tumbado"); st["no_turn"] = True
    if "cara" in cmd:
        st["expr"] = cmd["cara"]
    if "mira" in cmd:
        m = cmd["mira"]
        if isinstance(m, str): st["look"] = m
        else: st["look"] = None; st["yaw_goal"] = math.radians(m)
    if "objeto" in cmd:
        st["hold"] = cmd["objeto"]
    if "color_objeto" in cmd:
        st["hold_color"] = cmd["color_objeto"]
    if "aura" in cmd:
        st["aura"] = cmd["aura"]          # color o null
    if "brillo" in cmd:
        st["glow"] = float(cmd["brillo"])
    if "color_pelo" in cmd:
        st["hair_color"] = cmd["color_pelo"]
    if "altura" in cmd:
        st["y"] = float(cmd["altura"])
    if "visible" in cmd:
        st["visible"] = cmd["visible"]

def step_states(states, dt, t):
    for cid, st in states.items():
        goal = st.get("yaw_goal")
        if st["target"] is not None:
            tx, tz = st["target"]; dx, dz = tx - st["x"], tz - st["z"]
            d = math.hypot(dx, dz)
            if d < 0.05:
                st["target"] = None; st["action"] = st["after"]; st["at0"] = t; st["no_turn"] = False
            else:
                stp = min(d, st["speed"] * dt)
                st["x"] += dx / d * stp; st["z"] += dz / d * stp
                if not st.get("no_turn"): goal = math.atan2(dx, dz)
        elif st["look"] in states and st["look"] != cid:
            o = states[st["look"]]
            goal = math.atan2(o["x"] - st["x"], o["z"] - st["z"])
        if goal is not None:
            diff = (goal - st["yaw"] + PI) % (2 * PI) - PI
            st["yaw"] += diff * min(1.0, dt * 10)
            if st.get("yaw_goal") is not None and abs(diff) < 0.01:
                st["yaw_goal"] = None

# ================================================================ principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guion"); ap.add_argument("salida")
    ap.add_argument("--rapido", action="store_true", help="Borrador: 540x960, menos calidad")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--miniatura", default=None)
    ap.add_argument("--fotos", default=None, help="Carpeta: guarda un fotograma por línea para revisar")
    args = ap.parse_args()
    story = json.load(open(args.guion, encoding="utf-8"))
    W, H = (540, 960) if args.rapido else (1080, 1920)
    fps = args.fps
    tmpdir = os.path.join(os.path.dirname(os.path.abspath(args.salida)), ".tmp_short")
    os.makedirs(tmpdir, exist_ok=True)
    t_start = time.time()
    print("· Generando voces...", flush=True)
    chars, lines, total = build_timeline(story, fps)
    print(f"  duración total: {total:.1f}s, {len(lines)} líneas", flush=True)
    wav = build_audio(story, lines, total, tmpdir)
    R = Renderer(W, H, samples=4 if not args.rapido else 2, shadow_size=2048 if not args.rapido else 1024)
    ov = Overlay(W, H)
    scale_txt = W / 1080
    nframes = int(math.ceil(total * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18" if not args.rapido else "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", args.salida], stdin=subprocess.PIPE)
    sets_cache = {}
    cur_scene = -1; states = {}; props_state = []
    li = 0; cam_spec = None; cam_t0 = 0.0
    fx_state = {}
    last_line = -1; caras_pend = []
    emitters = []; dust_t = {}; weather = None; extras = []
    key_clicks = []
    if args.fotos: os.makedirs(args.fotos, exist_ok=True)
    header = story.get("cabecera")
    for fi in range(nframes):
        t = fi / fps
        while li + 1 < len(lines) and t >= lines[li + 1]["t0"]:
            li += 1
        L = lines[li]
        scene = story["escenas"][L["scene"]]
        if L["scene"] != cur_scene:
            cur_scene = L["scene"]
            states = init_states(scene, chars)
            for st in states.values(): st["at0"] = t
            props_state = []
            for p in scene.get("props", []):
                props_state.append(dict(p=p, pos=np.array(p.get("pos", [0, 0]), float), t_start=None, dist=0.0))
            cam_spec = None
            emitters = []; dust_t = {}
            clima = scene.get("clima")
            extras = []
            rr_ = random.Random(L["scene"] * 31 + 5)
            for k_ in range(int(scene.get("extras", 0))):
                spec_ = dict(pelo=rr_.choice(["corto", "largo", "despeinado", "moño", "afro", "coletas", "rapado"]),
                             color_pelo=rr_.choice(["#2b1a12", "#5a3a22", "#d9a441", "#111111", "#a0522d", "#e8e0d0"]),
                             piel=rr_.choice(["clara", "media", "morena", "oscura"]),
                             camisa=rr_.choice(["camiseta", "rayas", "sudadera", "camisa", "vestido"]),
                             color_camisa=rr_.choice(["#e74c3c", "#3498db", "#f1c40f", "#9b59b6", "#1abc9c", "#ecf0f1", "#e67e22"]),
                             color2=rr_.choice(["#ffffff", "#2c3e50", "#c0392b"]),
                             pantalon=rr_.choice(["#2c3e70", "#3d3d3d", "#6b4a2f", "#1f3a5f"]),
                             escala=rr_.uniform(0.8, 1.05))
                zr = scene.get("zona_extras", [-3.2, -2.4])
                extras.append(dict(ch=Character(f"extra{L['scene']}_{k_}", spec_), x0=rr_.uniform(-18, -4),
                                   len=rr_.uniform(10, 22), v=rr_.uniform(1.2, 1.9), off=rr_.uniform(0, 30),
                                   z=rr_.uniform(*zr), cara=rr_.choice(["normal", "feliz", "normal", "sospecha"])))
            weather = Weather(clima) if clima in ("lluvia", "nieve") else None
        if li != last_line:
            last_line = li
            spec = L["spec"]
            for cid, cmd in (spec.get("hacer") or {}).items():
                if cid in states: apply_cmd(states[cid], cmd, t)
            for cid, ex in (spec.get("cara") or {}).items():
                if cid in states: states[cid]["expr"] = ex
            caras_pend = list(L.get("caras_t", []))
            if spec.get("camara") is not None:
                cam_spec = spec["camara"]; cam_t0 = t
            elif cam_spec is None:
                first = next(iter(states), None)
                cam_spec = {"plano": "amplio" if first is None else "medio", "de": L["who"] if L["who"] in states else first}
                cam_t0 = t
            for pi, ps in enumerate(props_state):
                if ps["p"].get("desde", 0) == L["idx"] and ps["t_start"] is None and "a" in ps["p"]:
                    ps["t_start"] = t
            rom = spec.get("romper")
            for rdef in (rom if isinstance(rom, list) else ([rom] if rom else [])):
                if isinstance(rdef, str): rdef = {"quien": rdef}
                q_ = rdef.get("quien")
                if q_ in states:
                    states[q_]["broken_t"] = t + rdef.get("t", 0.0)
                    states[q_]["broken_txt"] = rdef.get("texto", "oof")
                    states[q_]["broken_face"] = rdef.get("cara", "mareado")
            fx_state = {"fx": spec.get("fx"), "t0": t}
            pl = spec.get("particulas")
            for pdef in (pl if isinstance(pl, list) else ([pl] if pl else [])):
                if isinstance(pdef, str): pdef = {"tipo": pdef}
                en = pdef.get("en", L["who"] if L["who"] in states else next(iter(states), None))
                tipo = pdef["tipo"]
                if isinstance(en, str) and en in states:
                    st_ = states[en]; hp_ = head_pos(st_, chars[en])
                    if tipo in ("lagrimas",): c = hp_ + [0, -0.05, 0]
                    elif tipo in ("corazones", "estrellas"): c = hp_ + [0, 0.45, 0]
                    elif tipo in ("chispas", "explosion", "humo", "agua"): c = np.array([st_["x"], 1.0 if tipo != "humo" else 0.2, st_["z"]])
                    else: c = np.array([st_["x"], 0.0, st_["z"]])
                    if tipo == "lagrimas":
                        f_ = np.array([math.sin(st_["yaw"]), 0, math.cos(st_["yaw"])]); c = c + f_ * 0.2
                elif isinstance(en, list):
                    c = np.array(en if len(en) == 3 else [en[0], 0.0, en[1]], float)
                else:
                    c = np.array([0, 0, 0.0])
                emitters.append(Emitter(tipo, t + pdef.get("t", 0.0), c, dur=pdef.get("duracion", 1.5),
                                        n=pdef.get("cantidad"), seed=len(emitters) + li, color=pdef.get("color"),
                                        radio=pdef.get("radio", 1.0)))
            if spec.get("cam_corte_desde_hablante") and L["who"] in states:
                cam_spec = dict(cam_spec, de=L["who"])
        while caras_pend and t - L["t0"] >= caras_pend[0][0]:
            _, q_, ex_ = caras_pend.pop(0)
            if q_ in states: states[q_]["expr"] = ex_
        if story.get("particulas_auto", True):
            for cid_, st_ in states.items():
                ex_ = st_.get("expr")
                if ex_ != st_.get("_ex_fx"):
                    st_["_ex_fx"] = ex_
                    tipo_ = PARTICULAS_CARA.get(ex_)
                    if tipo_ and fi > 0:
                        hp_ = head_pos(st_, chars[cid_]) + [0, 0.25 * chars[cid_].scale, 0]
                        tp_, n_, dur_, col_ = tipo_
                        emitters.append(Emitter(tp_, t, list(hp_), dur=dur_, n=n_, seed=fi + len(cid_), color=col_))
        step_states(states, 1.0 / fps, t)
        # --- escenario
        lugar = scene.get("lugar", "barrio"); hora = scene.get("hora", "dia")
        opts = {k: scene[k] for k in ("pizarra", "letrero") if k in scene}
        skey = (lugar, hora == "noche", json.dumps(opts, sort_keys=True))
        if skey not in sets_cache:
            sets_cache[skey] = build_set(R, lugar, night=hora == "noche", opts=opts)
        static, info = sets_cache[skey]
        env = dict(ENVS["interior"] if info["interior"] else ENVS.get(hora, ENVS["dia"]))
        if info["interior"] and hora == "noche":
            env.update(sun_col=(0.35, 0.33, 0.3), amb_sky=(0.32, 0.3, 0.3), amb_gnd=(0.18, 0.15, 0.12),
                       sky_top=ENVS["noche"]["sky_top"], sky_hor=ENVS["noche"]["sky_hor"], night=1)
        if info.get("cam_ymax") and hora != "noche":                  # interior con techo de día: menos sol directo
            env.update(sun_col=tuple(v * 0.55 for v in env["sun_col"]), amb_sky=tuple(v * 0.72 for v in env["amb_sky"]),
                       amb_gnd=tuple(v * 0.72 for v in env["amb_gnd"]))
        if lugar == "playa" and hora != "noche":
            env.update(sun_col=tuple(v * 0.82 for v in env["sun_col"]))
        k_l = 1.0 if hora == "noche" else 0.0
        env["luces"] = [(p_, tuple(c_ * k_l for c_ in col_), r_) for p_, col_, r_ in info.get("luces", [])] if k_l else []
        env["rim"] = story.get("contraluz", {"noche": (0.22, 0.3, 0.5), "atardecer": (0.5, 0.32, 0.2)}.get(hora, (0.28, 0.26, 0.22)))
        dyn = defaultdict(list)
        night = hora == "noche"
        for ps in props_state:
            p = ps["p"]; pos = ps["pos"].copy()
            if "hasta" in p and L["idx"] >= p["hasta"]: continue
            if L["idx"] < p.get("aparece", 0): continue
            yaw = math.radians(p.get("mira", 0))
            if ps["t_start"] is not None:
                a0 = np.array(p.get("pos", [0, 0]), float); a1 = np.array(p["a"], float)
                d = np.linalg.norm(a1 - a0); v = p.get("velocidad", 6.0)
                k = min(d, v * (t - ps["t_start"]))
                pos = a0 + (a1 - a0) / (d + 1e-9) * k
                ps["dist"] = k
                if "mira" not in p: yaw = math.atan2(a1[0] - a0[0], a1[1] - a0[1])
            p2 = dict(p); p2["_dist"] = ps["dist"]
            if p.get("escribir") and p.get("texto"):
                if ps.get("t_on") is None: ps["t_on"] = t
                full = p["texto"]; lines_ = full.split("\n"); last = lines_[-1]
                kk = min(1.0, (t - ps["t_on"] - 0.15) / float(p["escribir"]))
                n_ = int(max(0.0, kk) * len(last))
                n_ = n_ - n_ % 2 if n_ < len(last) else n_
                cur = "\n".join(lines_[:-1] + [last[:n_] + ("_" if (n_ < len(last) or int(t * 2.5) % 2 == 0) else "")])
                p2["texto"] = cur
                if n_ != ps.get("_n") and 0 < n_ < len(last) and t - ps.get("_tk", -9) > 0.07:
                    ps["_tk"] = t
                ps["_n"] = n_
            build_prop(R, dyn, p2, t, pos, yaw, night)
        for cid, st in states.items():
            if st.get("visible", True) and st["action"] in ("correr", "correr_asustado") and st["target"] is not None:
                if t - dust_t.get(cid, -9) > 0.22:
                    dust_t[cid] = t
                    emitters.append(Emitter("polvo", t, [st["x"], 0.0, st["z"]], dur=0.1, n=5, seed=fi))
        for cid, st in states.items():
            if st.get("aura") and st.get("visible", True):
                if t - st.get("aura_t", -9) > 0.07:
                    st["aura_t"] = t
                    emitters.append(Emitter("aura", t, [st["x"], st.get("fly", 0.0) + st.get("y", 0.0), st["z"]],
                                            dur=0.07, n=5, seed=fi, color=st["aura"], radio=chars[cid].scale))
                pul = 1 + 0.08 * math.sin(t * 12)
                cyl(R, dyn, T(st["x"], 0.03, st["z"]), 0.9 * pul, 0.9 * pul, 0.02, st["aura"], seg=28, emis=0.85)
        ray = L["spec"].get("rayo")
        for rdef in (ray if isinstance(ray, list) else ([ray] if ray else [])):
            a_, b_ = rdef.get("de"), rdef.get("a")
            if a_ in states and b_ in states and t - L["t0"] >= rdef.get("t", 0.0):
                sa_, sb_ = states[a_], states[b_]
                fa = np.array([math.sin(sa_["yaw"]), 0, math.cos(sa_["yaw"])])
                p0 = np.array([sa_["x"], 1.45 * chars[a_].scale + sa_.get("fly", 0) + sa_.get("y", 0), sa_["z"]]) + fa * 1.0
                p1 = np.array([sb_["x"], 1.45 * chars[b_].scale + sb_.get("fly", 0) + sb_.get("y", 0), sb_["z"]])
                dv = p1 - p0; Ln = float(np.linalg.norm(dv))
                if Ln > 0.1:
                    dn = dv / Ln
                    yaw_ = math.atan2(dn[0], dn[2]); pit = math.acos(max(-1, min(1, dn[1])))
                    M = T(*(p0 + dv / 2)) @ Ry(yaw_) @ Rx(pit)
                    w_ = 1 + 0.15 * math.sin(t * 40)
                    col_ = rdef.get("color", "#9b5cff")
                    cyl(R, dyn, M, 0.22 * w_, 0.22 * w_, Ln, col_, seg=16, emis=1.0)
                    cyl(R, dyn, M, 0.1 * w_, 0.1 * w_, Ln + 0.05, "#ffffff", seg=12, emis=1.0)
                    rbox(R, dyn, T(*p0), (0.6 * w_,) * 3, 0.3 * w_, col_, emis=1.0)
                    if t - rdef.get("_spark", -9) > 0.08:
                        rdef["_spark"] = t
                        emitters.append(Emitter("chispas", t, list(p1), dur=0.05, n=8, seed=fi, color=col_))
        if scene.get("extras"):
            for ex in extras:
                ph_ = (t * ex["v"] + ex["off"]) % (2 * ex["len"])
                xx = ex["x0"] + (ph_ if ph_ < ex["len"] else 2 * ex["len"] - ph_)
                yaw_ = PI / 2 if ph_ < ex["len"] else -PI / 2
                pose_ = pose_for("caminar", t, t * ex["v"] / 1.7 + ex["off"])
                ex["ch"].build(R, dyn, root_matrix(xx, ex["z"], yaw_, pose_), pose_, ex["cara"], 0, t)
        emitters = [e for e in emitters if e.alive(t)]
        for e in emitters:
            e.build(R, dyn, t)
        speaker = L["who"]
        for cid, st in states.items():
            if not st.get("visible", True): continue
            ch = chars[cid]
            speaking = (cid == speaker and L["env"] is not None)
            amp = 0.0
            if speaking:
                k = int((t - L["t0"] - 0.03) * fps)
                if 0 <= k < len(L["env"]): amp = float(L["env"][k])
            pose = pose_for(st["action"], t, t - st["at0"], speaking, amp)
            # transición suave entre acciones (anticipación + asentamiento) en lugar de saltar de golpe
            if st.get("_last_action") != st["action"]:
                if st.get("_pose_last") is not None:
                    st["_pose_from"] = st["_pose_last"]; st["_blend_t0"] = t
                st["_last_action"] = st["action"]
            if st.get("_pose_from") is not None:
                kb = (t - st["_blend_t0"]) / 0.22
                if kb >= 1: st["_pose_from"] = None
                else:
                    kb = 1 - (1 - kb) ** 3
                    pf = st["_pose_from"]
                    for k_ in set(pose) | set(pf):
                        if k_ in ("hold", "lying"): continue
                        a_, b_ = pf.get(k_, 0.0), pose.get(k_, 0.0)
                        if isinstance(a_, (int, float)) and isinstance(b_, (int, float)):
                            pose[k_] = a_ + (b_ - a_) * kb
            st["_pose_last"] = {k_: v_ for k_, v_ in pose.items() if isinstance(v_, (int, float))}
            # mirar a quien habla
            look = 0.0
            if speaker in states and speaker != cid and states[speaker].get("visible", True) and not st.get("broken_t"):
                so_ = states[speaker]
                d_ = math.atan2(so_["x"] - st["x"], so_["z"] - st["z"]) - st["yaw"]
                d_ = (d_ + PI) % (2 * PI) - PI
                if abs(d_) < 1.9: look = max(-0.65, min(0.65, d_)) * 0.85
            st["_look"] = st.get("_look", 0.0) + (look - st.get("_look", 0.0)) * 0.12
            pose["head_y"] = pose.get("head_y", 0.0) + st["_look"]
            pose["hold"] = st.get("hold")
            st["lying"] = pose.get("lying", 0.0)
            st["lean"] = pose.get("lean", 0.0); st["fly"] = pose.get("fly", 0.0); st["bob"] = pose.get("bob", 0.0)
            ch.glow = st.get("glow", 0.0); ch.hold_color = st.get("hold_color")
            st["sit"] = -0.46 if st["action"] == "sentado" else 0.0
            expr = st["expr"] or ACTION_FACE.get(st["action"], "normal")
            talk = 0
            if speaking and amp > 0.18 and (fi // 2) % 3 != 2:
                talk = 2 if amp > 0.62 else 1
            if st.get("hair_color"): ch.s["color_pelo"] = st["hair_color"]
            if st.get("broken_t") is not None and t >= st["broken_t"]:
                ab = t - st["broken_t"]
                if not st.get("_broken_fx"):
                    st["_broken_fx"] = True
                    emitters.append(Emitter("polvo", t, [st["x"], 0.6, st["z"]], dur=0.12, n=14, seed=fi))
                    emitters.append(Emitter("estrellas", t, [st["x"], 1.6, st["z"]], dur=0.15, n=10, seed=fi + 1))
                ch.build_pieces(R, dyn, st["x"], st["z"], st["yaw"], ab, st.get("broken_face", "mareado"), t)
                continue
            ch.build(R, dyn, T(0, st.get("y", 0.0), 0) @ root_matrix(st["x"], st["z"], st["yaw"], pose), pose, expr, talk, t)
        # --- cámara
        el = t - cam_t0
        cspec = cam_spec
        if (story.get("cortes_auto", True) and L["spec"].get("corte_auto", True) and L["dur"] > 2.3
                and t - L["t0"] > L["dur"] * 0.5 and (cam_spec or {}).get("plano") not in ("fija", None)):
            cspec = dict(cam_spec)
            sg = 1 if li % 2 else -1
            cspec["angulo"] = cam_spec.get("angulo", 0) + 28 * sg
            cspec["dist"] = cam_spec.get("dist", 1.0) * (0.8 if cam_spec.get("plano") != "cara" else 0.92)
            el = t - (L["t0"] + L["dur"] * 0.5)
        eye, tgt, fov = camera_for(cspec, states, chars, el, L["who"] if L["who"] in states else next(iter(states), None))
        xb0, xb1, zb0, zb1 = info.get("cam_bounds", (-300, 300, -300, 300))
        if not (xb0 <= eye[0] <= xb1 and zb0 <= eye[2] <= zb1):
            dv = eye - tgt; k_ = 1.0
            for i_, (lo, hi) in ((0, (xb0, xb1)), (2, (zb0, zb1))):
                if dv[i_] > 1e-6 and eye[i_] > hi: k_ = min(k_, (hi - tgt[i_]) / dv[i_])
                if dv[i_] < -1e-6 and eye[i_] < lo: k_ = min(k_, (lo - tgt[i_]) / dv[i_])
            eye = tgt + dv * max(0.15, k_)
        if "cam_ymax" in info and eye[1] > info["cam_ymax"]:          # interiores: la cámara no atraviesa el techo
            eye = eye.copy(); eye[1] = info["cam_ymax"]
        if weather is not None:
            weather.build(R, dyn, t, eye)
            env.update(sky_top=(0.42, 0.47, 0.55), sky_hor=(0.66, 0.69, 0.74), cloud=(0.7, 0.72, 0.76),
                       sun_col=tuple(v * 0.45 for v in env["sun_col"]), fog=env.get("fog", 0.01) + 0.02)
        fx = fx_state.get("fx"); fxa = t - fx_state.get("t0", t)
        fxl = fx if isinstance(fx, list) else ([fx] if fx else [])
        if "zoom" in fxl:
            fov *= 1 - (0.15 if (cam_spec or {}).get("plano") == "cara" else 0.28) * smoothstep(0, 0.18, fxa)
        if "temblor" in fxl:
            a = 0.08 * math.exp(-fxa * 2.5)
            eye = eye + np.array([math.sin(t * 61) * a, math.sin(t * 47) * a, 0])
            tgt = tgt + np.array([math.sin(t * 53) * a, math.sin(t * 59) * a, 0])
        pl_ = (cspec or {}).get("plano")
        dof_ = (cspec or {}).get("desenfoque", story.get("desenfoque", 1.0)) * {"cara": 1.9, "hombro": 1.6, "medio": 1.3,
               "cuerpo": 0.9, "dos": 1.0, "espalda": 1.1, "picado": 1.0, "contrapicado": 1.0, "amplio": 0.4}.get(pl_, 0.3)
        img, vp = R.render(merge(static, dyn), eye, tgt, env, fov=fov, t=t, shadow_center=tgt * [1, 0, 1],
                           shadow_extent=info["shadow_extent"], ao=story.get("oclusion", 1.0),
                           dof=dof_, focus=float(np.linalg.norm(eye - tgt)))
        tint = None
        if "rojo" in fxl: tint = ((255, 0, 0), 0.25 * math.exp(-fxa * 1.5))
        img = ov.grade(img, bw="bn" in fxl, tint=tint).convert("RGBA")
        if "flash" in fxl and fxa < 0.35:
            img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(255 * (1 - fxa / 0.35)))))
        if "fundido" in fxl and fxa < 0.5:
            img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, int(255 * (1 - fxa / 0.5)))))
        end_left = L["t0"] + L["dur"] - t
        WT = 0.2
        tr_out = L["spec"].get("transicion", story.get("transicion") if li + 1 < len(lines) and lines[li + 1]["scene"] != L["scene"] else None)
        if tr_out == "barrido" and li + 1 < len(lines) and end_left < WT:
            p_ = (1 - end_left / WT) ** 2
            img = ov.whip(img, p_, -1)
        if li > 0:
            Lp = lines[li - 1]
            tr_in = Lp["spec"].get("transicion", story.get("transicion") if Lp["scene"] != L["scene"] else None)
            if tr_in == "barrido" and t - L["t0"] < WT:
                p_ = 1 - (t - L["t0"]) / WT; p_ = 1 - (1 - p_) ** 2
                img = ov.whip(img, p_ if p_ > 0 else 0, 1)
        if story.get("grano"):
            img = ov.grain(img, fi, 0.022 if story["grano"] is True else float(story["grano"]))
        if "lineas" in fxl:
            ov.speed_lines(img, fi, fxa)
        for cid, ic in (L["spec"].get("icono") or {}).items():
            if cid in states and states[cid].get("visible", True) and not states[cid].get("broken_t"):
                hp = head_pos(states[cid], chars[cid]) + [0.25, 0.62 * chars[cid].scale, 0]
                q = vp @ np.array([*hp, 1.0])
                if q[3] > 0.2:
                    sx = (q[0] / q[3] * 0.5 + 0.5) * W; sy = (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                    dist = float(np.linalg.norm(hp - eye))
                    ov.icon(img, ic, sx, sy, t - L["t0"], sz=int(max(60, min(170, 330 / max(dist, 0.6))) * scale_txt))
        for cid, st in states.items():
            if st.get("broken_t") is not None and t >= st["broken_t"] + 0.1 and st.get("broken_txt"):
                q = vp @ np.array([st["x"], 2.0, st["z"], 1.0])
                if q[3] > 0.2:
                    sx = (q[0] / q[3] * 0.5 + 0.5) * W; sy = (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                    ov.pop_word(img, st["broken_txt"], sx, sy, t - st["broken_t"] - 0.1, sz=int(84 * scale_txt))
        if L["spec"].get("fundido_salida") and end_left < 0.5:
            img.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, int(255 * (1 - end_left / 0.5)))))
        # --- etiquetas de nombre
        if story.get("etiquetas", False):
            for cid, st in states.items():
                ch = chars[cid]
                if not st.get("visible", True) or ch.s.get("etiqueta") is False or not ch.nombre: continue
                hp = head_pos(st, ch) + [0, 0.62 * ch.scale, 0]
                q = vp @ np.array([*hp, 1.0])
                if q[3] <= 0.3: continue
                sx = (q[0] / q[3] * 0.5 + 0.5) * W; sy = (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                if -100 < sx < W + 100 and 0 < sy < H:
                    dist = float(np.linalg.norm(hp - eye))
                    ov.nametag(img, ch.nombre.upper() if story.get("estilo_subtitulos") == "mayusculas" else ch.nombre,
                               sx, sy, sz=int(max(30, min(56, 140 / max(dist, 0.5))) * scale_txt))
        # --- textos
        if header:
            ov.header(img, header)
        spec = L["spec"]
        if spec.get("rotulo"):
            ov.card(img, spec["rotulo"], t - L["t0"])
        elif L["words"] and spec.get("subtitulos", story.get("subtitulos", True)):
            n = int(story.get("palabras_por_subtitulo", 1))
            lt = t - L["t0"] - 0.03
            k = max(0, sum(1 for x in L["wt"] if x <= lt) - 1)
            g0 = (k // n) * n
            grp = L["words"][g0:g0 + n]
            upper = story.get("estilo_subtitulos") == "mayusculas"
            if upper: grp = [(w.upper(), c) for w, c in grp]
            age = lt - L["wt"][g0] if lt >= 0 else 0
            if lt <= L["vdur"] + 0.25:
                ov.caption(img, grp, age, sz=int((92 if upper else 118) * scale_txt),
                           y_frac=story.get("altura_subtitulos", 0.69))
        if spec.get("burbuja") and speaker in states:
            hp = head_pos(states[speaker], chars[speaker]) + [0, 0.45, 0]
            q = vp @ np.array([*hp, 1.0])
            if q[3] > 0:
                sx = (q[0] / q[3] * 0.5 + 0.5) * W; sy = (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                ov.bubble(img, A.clean_text(spec.get("texto", "")), sx, sy)
        frame = img.convert("RGB")
        ff.stdin.write(frame.tobytes())
        if args.miniatura and fi == int(story.get("miniatura_t", 0.6) * fps):
            th = frame.copy()
            if story.get("titulo"):
                th = th.convert("RGBA")
                ov.card(th, story["titulo"], 1.0)
                th = th.convert("RGB")
            th.save(args.miniatura)
        if args.fotos and abs(t - (L["t0"] + min(L["dur"] * 0.5, 1.0))) < 0.5 / fps:
            frame.resize((W // 2, H // 2)).save(os.path.join(args.fotos, f"linea_{li:03d}.jpg"), quality=85)
        if fi % (fps * 2) == 0:
            el_t = time.time() - t_start
            print(f"  fotograma {fi}/{nframes}  ({el_t:.0f}s)", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"✔ Listo: {args.salida}  ({total:.1f}s de vídeo en {time.time() - t_start:.0f}s)")

if __name__ == "__main__":
    main()
