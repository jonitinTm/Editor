"""Partículas 3D deterministas (se calculan de forma analítica a partir del tiempo)."""
import math, random
import numpy as np
from engine import T, Rx, Ry, Rz, S
from world import rbox, cube, cyl

G = -9.8
CONFETTI = ["#ff4d6d", "#ffd23f", "#3ec1d3", "#7ae582", "#b388eb", "#ff8c42", "#ffffff"]

class Emitter:
    """tipo: confeti, polvo, chispas, dinero, corazones, humo, fuego, lagrimas, estrellas, explosion, agua."""
    def __init__(self, tipo, t0, center, dur=1.5, n=None, seed=0, color=None, radio=1.0):
        self.tipo, self.t0, self.dur = tipo, t0, dur
        self.c = np.asarray(center, float)
        self.color = color
        rng = random.Random(seed * 7919 + int(t0 * 1000))
        defaults = {"confeti": 140, "polvo": 14, "chispas": 50, "dinero": 40, "corazones": 14, "humo": 18,
                    "lagrimas": 24, "estrellas": 24, "explosion": 60, "agua": 50, "escombros": 28, "fuego": 60}
        n = n or defaults.get(tipo, 30)
        self.p = []
        for i in range(n):
            ts = rng.uniform(0, dur * (0.15 if tipo in ("explosion", "chispas") else 0.85))
            if tipo == "confeti":
                p0 = self.c + [rng.uniform(-3, 3) * radio, rng.uniform(4, 7), rng.uniform(-2, 2) * radio]
                v = [rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.4), rng.uniform(-0.6, 0.6)]
            elif tipo == "polvo":
                a = rng.uniform(0, 2 * math.pi)
                p0 = self.c + [math.cos(a) * 0.2, 0.08, math.sin(a) * 0.2]
                v = [math.cos(a) * rng.uniform(0.6, 1.4), rng.uniform(0.3, 0.9), math.sin(a) * rng.uniform(0.6, 1.4)]
            elif tipo in ("chispas", "explosion", "estrellas"):
                d = np.array([rng.gauss(0, 1), abs(rng.gauss(0, 1)) + 0.4, rng.gauss(0, 1)])
                d /= np.linalg.norm(d)
                sp = rng.uniform(3, 7) * (1.6 if tipo == "explosion" else 1)
                p0 = self.c.copy(); v = list(d * sp)
            elif tipo == "dinero":
                p0 = self.c + [rng.uniform(-2.5, 2.5) * radio, rng.uniform(3.5, 6), rng.uniform(-1.5, 1.5) * radio]
                v = [rng.uniform(-0.3, 0.3), -0.2, rng.uniform(-0.3, 0.3)]
            elif tipo == "corazones":
                p0 = self.c + [rng.uniform(-0.5, 0.5), rng.uniform(0, 0.3), rng.uniform(-0.3, 0.3)]
                v = [rng.uniform(-0.3, 0.3), rng.uniform(0.6, 1.1), rng.uniform(-0.2, 0.2)]
            elif tipo == "humo":
                p0 = self.c + [rng.uniform(-0.3, 0.3), 0.1, rng.uniform(-0.3, 0.3)]
                v = [rng.uniform(-0.2, 0.2), rng.uniform(0.6, 1.2), rng.uniform(-0.2, 0.2)]
            elif tipo == "fuego":
                p0 = self.c + [rng.uniform(-0.35, 0.35) * radio, rng.uniform(0, 0.15), rng.uniform(-0.25, 0.25) * radio]
                v = [rng.uniform(-0.15, 0.15), rng.uniform(1.1, 2.0), rng.uniform(-0.15, 0.15)]
            elif tipo == "lagrimas":
                side = rng.choice([-1, 1])
                p0 = self.c + [side * 0.15, 0.0, 0.3]
                v = [side * rng.uniform(0.6, 1.2), rng.uniform(1.0, 2.0), rng.uniform(0.2, 0.6)]
            elif tipo == "aura":
                a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.45, 0.8) * radio
                p0 = self.c + [math.cos(a) * r, rng.uniform(0.0, 0.6), math.sin(a) * r]
                v = [-math.cos(a) * 0.2, rng.uniform(1.6, 3.0), -math.sin(a) * 0.2]
            elif tipo == "escombros":
                p0 = self.c + [rng.uniform(-0.2, 0.2), rng.uniform(0.2, 2.4), rng.uniform(-0.5, 0.5)]
                v = [rng.uniform(-3.5, 0.5), rng.uniform(0.5, 4), rng.uniform(-1.2, 1.2)]
            elif tipo == "agua":
                a = rng.uniform(0, 2 * math.pi)
                p0 = self.c.copy(); v = [math.cos(a) * rng.uniform(0.5, 2), rng.uniform(3, 5.5), math.sin(a) * rng.uniform(0.5, 2)]
            else:
                p0 = self.c.copy(); v = [0, 1, 0]
            rot = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(4, 12))
            col = self.color or (rng.choice(CONFETTI) if tipo in ("confeti",) else None)
            self.p.append((ts, np.array(p0, float), np.array(v, float), rot, col, rng.uniform(0.7, 1.3)))
        self.life = {"confeti": 4.0, "polvo": 0.8, "chispas": 0.9, "explosion": 1.3, "dinero": 4.0, "corazones": 1.8,
                     "humo": 2.2, "fuego": 0.75, "lagrimas": 0.8, "estrellas": 1.0, "agua": 1.4, "escombros": 1e9, "aura": 0.7}.get(tipo, 1.5)

    def alive(self, t):
        return t - self.t0 < self.dur + self.life + 0.1

    def build(self, R, out, t):
        tt = t - self.t0
        for (ts, p0, v, rot, col, k) in self.p:
            a = tt - ts
            if a < 0 or a > self.life: continue
            life = a / self.life
            tipo = self.tipo
            if tipo in ("confeti", "dinero"):
                drag = 1.6 if tipo == "confeti" else 1.1
                pos = p0 + v * a + np.array([math.sin(a * 3 + rot[0]) * 0.35, -drag * a, math.cos(a * 2.5 + rot[1]) * 0.3])
                if pos[1] < 0.02: pos[1] = 0.02
                M = T(*pos) @ Rx(rot[0] + a * rot[2]) @ Rz(rot[1] + a * rot[2] * 0.7)
                if tipo == "confeti":
                    cube(R, out, M, (0.12 * k, 0.012, 0.08 * k), col, edge=0.0, spec=0.3)
                else:
                    rbox(R, out, M, (0.32, 0.01, 0.16), 0.004, "#4caf50", spec=0.2)
            elif tipo == "polvo":
                pos = p0 + v * a * (1 - life * 0.5)
                s = 0.18 + life * 0.35
                s *= (1 - life) ** 0.5
                rbox(R, out, T(*pos), (s, s, s), s * 0.48, self.color or "#d8d2c4", spec=0.0, rim=0.5)
            elif tipo in ("chispas", "explosion", "estrellas"):
                pos = p0 + v * a + np.array([0, 0.5 * G * 0.5 * a * a, 0])
                if pos[1] < 0.03: pos[1] = 0.03
                s = (0.09 if tipo != "explosion" else 0.2) * (1 - life) * k
                c = self.color or ("#ffd54a" if tipo != "explosion" else ("#ff8a00" if life < 0.4 else "#555555"))
                if tipo == "estrellas":
                    rbox(R, out, T(*pos) @ Rz(a * 6), (s * 2.2, s * 2.2, s * 0.6), s * 0.2, c, emis=1.0)
                else:
                    rbox(R, out, T(*pos), (s, s, s), s * 0.45, c, emis=1.0 if life < 0.5 else 0.3)
            elif tipo == "corazones":
                pos = p0 + v * a + np.array([math.sin(a * 4 + rot[0]) * 0.15, 0, 0])
                s = 0.22 * k * min(1, a * 6) * (1 - life * 0.6)
                M = T(*pos) @ Rz(math.pi / 4)
                c = self.color or "#ff3b6b"
                rbox(R, out, M, (s, s, s * 0.4), s * 0.15, c, emis=0.4)
                rbox(R, out, M @ T(-s * 0.5, 0, 0), (s, s, s * 0.4), s * 0.5, c, emis=0.4)
                rbox(R, out, M @ T(0, s * 0.5, 0), (s, s, s * 0.4), s * 0.5, c, emis=0.4)
            elif tipo == "humo":
                pos = p0 + v * a
                s = 0.3 + life * 0.9
                s *= (1 - life) ** 0.35
                g = 0.6 + 0.25 * life
                rbox(R, out, T(*pos), (s, s, s), s * 0.48, self.color or (g, g, g), spec=0.0)
            elif tipo == "fuego":     # llamas: cubos que suben, se encogen y pasan de amarillo a rojo
                pos = p0 + v * a + np.array([math.sin(a * 9 + rot[0]) * 0.06, 0, 0])
                s = 0.26 * k * (1 - life) ** 0.8 * min(1, a * 12)
                c = (1.0, 0.92 - 0.6 * life, 0.35 * (1 - life) ** 2)
                rbox(R, out, T(*pos) @ Ry(rot[0] + a * 2) @ Rz(0.3 * math.sin(a * 5 + rot[1])), (s, s * 1.5, s), s * 0.35,
                     c, emis=1.0)
            elif tipo == "aura":
                pos = p0 + v * a
                s = 0.11 * k * (1 - life)
                rbox(R, out, T(*pos) @ Ry(rot[0] + a * 3), (s, s * 2.2, s), s * 0.3, self.color or "#ffd54a", emis=1.0)
            elif tipo == "escombros":
                tl = max(0.0, (-v[1] - math.sqrt(max(0, v[1] ** 2 - 2 * G * p0[1]))) / G) if True else 0
                tland = (v[1] + math.sqrt(v[1] ** 2 - 2 * G * (p0[1] - 0.1))) / -G
                tland = abs(tland)
                aa = min(a, tland)
                pos = p0 + v * aa + np.array([0, 0.5 * G * aa * aa, 0])
                if a > tland:   # se desliza un poco y se queda en el suelo
                    slide = min(a - tland, 0.4)
                    pos = pos + np.array([v[0], 0, v[2]]) * slide * 0.4 * (1 - slide)
                    pos[1] = 0.1 * k
                rr = rot[2] * min(a, tland)
                sz = 0.22 * k
                rbox(R, out, T(*pos) @ Rx(rot[0] + rr) @ Rz(rot[1] + rr * 0.6), (sz, sz * 0.7, sz * 0.9), 0.03,
                     self.color or "#6f747c", spec=0.4)
            elif tipo in ("lagrimas", "agua"):
                pos = p0 + v * a + np.array([0, 0.5 * G * a * a, 0])
                if pos[1] < 0: continue
                s = 0.07 * k if tipo == "lagrimas" else 0.09 * k
                rbox(R, out, T(*pos), (s, s * 1.3, s), s * 0.48, self.color or "#7cc4ff", spec=1.0, shin=80, emis=0.2)

class Weather:
    """Lluvia o nieve alrededor de la cámara."""
    def __init__(self, tipo, n=500, seed=1):
        rng = np.random.default_rng(seed)
        self.tipo = tipo
        self.off = rng.uniform([-12, 0, -12], [12, 14, 12], (n, 3))
        self.ph = rng.uniform(0, 1, n)

    def build(self, R, out, t, cam):
        cx, cz = cam[0], cam[2]
        if self.tipo == "lluvia":
            speed = 14.0
            for o, ph in zip(self.off, self.ph):
                y = (o[1] - speed * t - ph * 14) % 14
                cube(R, out, T(cx + o[0], y, cz + o[2]), (0.02, 0.5, 0.02), "#b9d3ee", edge=0.0, emis=0.3)
        else:
            speed = 1.2
            for o, ph in zip(self.off, self.ph):
                y = (o[1] - speed * t - ph * 14) % 14
                x = cx + o[0] + math.sin(t * 0.8 + ph * 6) * 0.4
                rbox(R, out, T(x, y, cz + o[2]), (0.09, 0.09, 0.09), 0.045, "#ffffff", emis=0.4)
