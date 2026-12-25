"""Animación con IK de los dos herreros de «La forja» (ver palito.py).

Herrero («HOY»): pies plantados, tenazas en la izquierda sujetando la barra al rojo, martillo en la derecha. Cada golpe
tiene rebote, subida con anticipación (el codo sube, la muñeca se monta hacia atrás) y bajada acelerada que termina
EXACTAMENTE sobre la barra; las rodillas ceden en el impacto. Más prisa = arco más corto.
Pensador («MAÑANA EMPIEZO»): sentado en el taburete escribe sobre la hoja; de vez en cuando arruga la hoja con las dos
manos y la lanza por encima del hombro; mira la luna con la barbilla en la mano; al final se levanta apoyándose en la
mesa y coge el martillo que estuvo todo el rato sobre su mesa.
"""
import math, random
import numpy as np
import palito as PL
from palito import kf, mezclar, ventana, ss, lerp, v3, hombro, esqueleto, martillo, tenazas, lapiz

def _dir(a): return np.array([math.cos(a), math.sin(a), 0.0])

class Herrero:
    def __init__(self, golpes, contacto, t_fin, x=2.5, z=0.0):
        self.H = sorted(golpes); self.C = np.asarray(contacto, float); self.t_fin = t_fin; self.x = x; self.z = z
        self.pie_l = v3(x + 0.16, 0.08, z - 0.08); self.pie_r = v3(x - 0.2, 0.08, z + 0.08)

    def _fase(self, t):
        hp = next((h for h in reversed(self.H) if h <= t), None)
        hn = next((h for h in self.H if h > t), None)
        if hn is None: return hp, None, 0.0, 1.0
        dt = (hn - hp) if hp is not None else 1.07
        dt = min(dt, 1.2)
        u = (t - (hn - dt)) / dt
        if u < 0: return hp, hn, 0.0, dt
        if u < 0.15: g = 0.07 * math.sin(math.pi * u / 0.15) if hp is not None and t - hp < 0.3 else 0.0
        elif u < 0.65: g = PL.suave((u - 0.15) / 0.5)
        elif u < 0.72: g = 1.0
        else: g = 1.0 - ((u - 0.72) / 0.28) ** 2.2
        return hp, hn, g, dt

    def _forja(self, t):
        hp, hn, g, dt = self._fase(t)
        a_ = (t - hp) if hp is not None else 9.0
        imp = math.exp(-a_ * 9)
        rebote = math.exp(-a_ * 7) * math.cos(a_ * 20)                 # el cuerpo se aplasta y rebota (exagerado)
        A = float(np.interp(dt, [0.27, 0.53, 1.07], [1.35, 2.0, 2.45]))
        P = dict(s=1.0, pelvis=v3(self.x + 0.05 * imp - 0.03 * g, 0.86 - 0.12 * rebote + 0.06 * g, self.z),
                 lean=0.3 - 0.42 * g + 0.25 * imp, foot_l=self.pie_l, foot_r=self.pie_r, toe_l=0.0, toe_r=0.0)
        P["head"] = 0.55 - P["lean"] - 0.2 * g
        S = hombro(P, "r"); C = self.C
        b = C.copy()                                                    # mano en el impacto: la cara cae sobre C
        for _ in range(4):
            psi0 = math.atan2(b[1] - S[1], b[0] - S[0])
            n = np.array([-math.sin(psi0), math.cos(psi0), 0.0])
            b = C + n * 0.11; b[2] = C[2]
        rel = b - S; phi0 = math.atan2(rel[1], rel[0]); rt = math.hypot(rel[0], rel[1])
        rh0 = rt - 0.38
        phi = phi0 + A * g; psi = phi + 1.0 * g; rh = rh0 - 0.22 * g
        P["hand_r"] = S + rh * _dir(phi); P["hand_r"][2] = -0.08
        P["psi"] = psi
        P["codo_r"] = lerp(v3(-0.3, -1, 0.3), v3(0.6, 0.7, 0.3), g)
        Sl = hombro(P, "l")
        P["hand_l"] = v3(C[0] - 0.52, 0.98 - 0.05 * rebote, self.z - 0.14)
        P["tenazas"] = 1.0
        return P

    def _victoria(self, t):
        """Salto de celebración: se agacha, salta con el martillo arriba, aterriza aplastándose y bombea el puño."""
        a = t - self.t_fin
        agacha = 0.16 * ss(0.0, 0.14, a) * (1 - ss(0.14, 0.2, a))
        h = 0.5 * math.sin(math.pi * (a - 0.18) / 0.5) if 0.18 <= a < 0.68 else 0.0
        aterriza = 0.14 * math.exp(-(a - 0.68) * 6) * math.cos((a - 0.68) * 14) if a >= 0.68 else 0.0
        bote = 0.04 * abs(math.sin(a * 4.5)) if a > 1.1 else 0.0
        P = dict(s=1.0, pelvis=v3(self.x - 0.02, 0.94 + h - agacha - aterriza + bote, self.z),
                 lean=-0.12 + 0.25 * agacha / 0.16 + 0.2 * aterriza / 0.14, head=-0.4,
                 foot_l=self.pie_l + v3(0, 0.75 * h, 0), foot_r=self.pie_r + v3(0, 0.75 * h, 0))
        S = hombro(P, "r"); Sl = hombro(P, "l")
        bomb = 0.1 * math.sin(a * 9) if a > 0.9 else 0.0
        P["hand_r"] = S + v3(0.06, 0.55 + bomb, -0.15); P["psi"] = math.pi / 2 + 0.12 + 1.5 * bomb
        P["codo_r"] = v3(0.5, 0.2, 0.4)
        P["hand_l"] = Sl + v3(0.22, 0.34 + 0.12 * math.sin(a * 9 + 1), 0.0); P["codo_l"] = v3(0.2, -1, -0.4)
        P["tenazas"] = 0.0
        return P

    def pose(self, t):
        P = self._forja(min(t, self.t_fin - 1e-3))
        if t >= self.t_fin:
            k = PL.suave((t - self.t_fin) / 0.2)
            P = mezclar(P, self._victoria(t), k)
        J = esqueleto(P)
        items, golpe = martillo(J["mano_r"], P["psi"], delante=True)
        if P.get("tenazas", 0) > 0.5:
            items += tenazas(J["mano_l"], v3(self.C[0] - 0.27, 0.8, self.C[2]), delante=False)
        else:
            items += tenazas(v3(self.C[0] - 0.55, 0.82, self.C[2] + 0.1), v3(self.C[0] - 0.15, 0.8, self.C[2] + 0.1), delante=False)
        return J, items

class Pensador:
    def __init__(self, x, z, mesa_x, lanzamientos, t_viaje, t_levanta, t_cambio, rng_seed=7):
        self.x, self.z, self.mx = x, z, mesa_x                          # mesa_x: borde de la mesa más cercano
        self.L = sorted(lanzamientos); self.tv, self.tl, self.tc = t_viaje, t_levanta, t_cambio
        self.g0 = t_cambio - 1.3                                        # empieza a coger el martillo
        self.pie_l = v3(x + 0.38, 0.08, z - 0.08); self.pie_r = v3(x + 0.44, 0.08, z + 0.08)
        self.papel = (mesa_x + 0.26, 0.86, z - 0.15)
        self.mart = v3(mesa_x + 0.3, 0.83, z - 0.32)                    # martillo olvidado sobre la mesa
        rng = random.Random(rng_seed)
        self.dest = [v3(x - rng.uniform(0.7, 1.4), 0.06, rng.uniform(-0.9, 0.3)) for _ in self.L]
        self.lunas = []

    # -------- posturas base
    def _sentado(self, t, lean=0.45, head=0.25):
        return dict(s=1.0, pelvis=v3(self.x, 0.5, self.z), lean=lean + 0.04 * math.sin(t * 1.3), head=head,
                    foot_l=self.pie_l, foot_r=self.pie_r)

    def _escribe(self, t):
        P = self._sentado(t, lean=0.5, head=0.3 + 0.1 * math.sin(t * 7.3))
        px, py, pz = self.papel
        P["hand_r"] = v3(px - 0.04 + 0.06 * math.sin(t * 7.3) + 0.025 * math.sin(t * 3.1), py + 0.025 * max(0, math.sin(t * 14)),
                         pz)
        P["hand_l"] = v3(self.mx + 0.1, 0.84, self.z - 0.32)
        P["lapiz"] = 1.0
        return P

    def _luna(self, t):
        """Codo en la mesa, barbilla en la mano, mirando la ventana (la luna)."""
        sus = math.sin(t * 1.4)                                         # suspiros profundos
        P = self._sentado(t, lean=0.45 + 0.1 * sus, head=-1.05 + 0.15 * sus)
        J = esqueleto(dict(P, hand_l=v3(0, 1, 0), hand_r=v3(0, 1, 0)))
        P["hand_r"] = J["cabeza"] - v3(0, 0.15, 0) + v3(0.1, 0, 0.0)
        P["codo_r"] = v3(0.9, -1, 0.0)
        P["hand_l"] = v3(self.mx + 0.12, 0.84, self.z - 0.32)
        return P

    def _mira(self, t):
        P = self._sentado(t, lean=0.12, head=-0.15)
        P["hand_r"] = v3(self.x + 0.33, 0.62, self.z + 0.08); P["hand_l"] = v3(self.x + 0.3, 0.62, self.z - 0.08)
        return P

    def _de_pie(self, t):
        P = dict(s=1.0, pelvis=v3(self.x + 0.3, 0.9 + 0.004 * math.sin(t * 1.7), self.z), lean=0.05, head=-0.05,
                 foot_l=self.pie_l, foot_r=self.pie_r)
        S = hombro(P, "r"); Sl = hombro(P, "l")
        P["hand_r"] = S + v3(0.04, -0.52, 0.02); P["hand_l"] = Sl + v3(0.04, -0.52, -0.02)
        return P

    # -------- acciones
    def _arruga(self, t, tl):
        r = t - (tl - 0.75)
        P = self._sentado(t)
        P["lean"] = float(kf(r, [(0, 0.5), (0.2, 0.6), (0.35, 0.2), (0.55, 0.25), (0.66, 0.7), (0.75, -0.3), (0.92, -0.1), (1.3, 0.5)]))
        P["head"] = float(kf(r, [(0, 0.3), (0.35, 0.25), (0.55, 0.4), (0.66, 0.2), (0.75, -0.55), (1.0, -0.1), (1.3, 0.3)]))
        S = hombro(P, "r"); Sl = hombro(P, "l")
        E = self._escribe(t)
        px, py, pz = self.papel
        jit = v3(0.035 * math.sin(t * 60), 0.035 * math.cos(t * 47), 0) if 0.35 < r < 0.55 else v3(0, 0, 0)
        P["hand_r"] = kf(r, [(0, E["hand_r"]), (0.2, v3(px, py, pz)), (0.35, S + v3(0.3, -0.18, -0.12)),
                              (0.55, S + v3(0.3, -0.16, -0.12)), (0.66, S + v3(0.38, -0.38, -0.05)),
                              (0.75, S + v3(-0.2, 0.48, 0)), (0.88, S + v3(-0.32, 0.22, 0)), (1.3, E["hand_r"])]) + jit
        P["hand_l"] = kf(r, [(0, E["hand_l"]), (0.2, v3(px - 0.1, py, pz - 0.05)), (0.35, Sl + v3(0.3, -0.18, 0.12)),
                              (0.55, Sl + v3(0.3, -0.16, 0.12)), (0.68, Sl + v3(0.15, -0.3, 0.0)),
                              (0.78, Sl + v3(0.35, -0.12, 0.0)), (1.25, E["hand_l"])]) - jit
        P["codo_r"] = kf(r, [(0.6, v3(-0.7, -1, 0.35)), (0.72, v3(0.4, 0.8, 0.3)), (0.95, v3(-0.7, -1, 0.35))])
        P["lapiz"] = 1.0 if r < 0.12 or r > 1.15 else 0.0
        return P

    def _levanta(self, t):
        r = t - self.tl
        P = self._sentado(t)
        P["pelvis"] = kf(r, [(0, v3(self.x, 0.5, self.z)), (0.35, v3(self.x + 0.1, 0.52, self.z)),
                              (0.85, v3(self.x + 0.3, 0.95, self.z)), (1.02, v3(self.x + 0.3, 0.86, self.z)),
                              (1.2, v3(self.x + 0.3, 0.9, self.z))])
        P["lean"] = float(kf(r, [(0, 0.12), (0.15, -0.08), (0.42, 0.9), (0.9, 0.2), (1.2, 0.05)]))
        P["head"] = float(kf(r, [(0, -0.15), (0.35, 0.1), (1.2, -0.05)]))
        D = self._de_pie(t); M = self._mira(t)
        borde = v3(self.mx + 0.05, 0.84, self.z - 0.05)
        P["hand_r"] = kf(r, [(0, M["hand_r"]), (0.25, borde + v3(0, 0, 0.1)), (0.7, borde + v3(0, 0, 0.1)), (1.2, D["hand_r"])])
        P["hand_l"] = kf(r, [(0, M["hand_l"]), (0.25, borde - v3(0, 0, 0.12)), (0.7, borde - v3(0, 0, 0.12)), (1.2, D["hand_l"])])
        return P

    def _coge(self, t):
        r = t - self.g0
        P = self._de_pie(t)
        P["lean"] = float(kf(r, [(0, 0.05), (0.5, 0.75), (0.9, 0.1), (1.3, -0.12)]))
        P["head"] = float(kf(r, [(0, -0.05), (0.4, 0.35), (0.9, 0.0), (1.3, -0.3)]))
        P["pelvis"] = kf(r, [(0, P["pelvis"]), (0.5, P["pelvis"] - v3(0, 0.05, 0)), (1.3, P["pelvis"] + v3(0, 0.03, 0))])
        S = hombro(P, "r"); Sl = hombro(P, "l")
        D = self._de_pie(t)
        P["hand_r"] = kf(r, [(0, D["hand_r"]), (0.5, self.mart + v3(0, 0.03, 0)), (0.6, self.mart + v3(0, 0.03, 0)),
                              (0.95, S + v3(0.25, -0.05, 0)), (1.3, S + v3(0.06, 0.55, -0.1))])
        P["psi"] = float(kf(r, [(0, 0.0), (0.6, 0.0), (0.95, 0.9), (1.3, math.pi / 2 + 0.12)]))
        P["hand_l"] = kf(r, [(0, D["hand_l"]), (1.0, D["hand_l"]), (1.3, Sl + v3(0.22, 0.3, 0))])
        P["codo_r"] = kf(r, [(0.6, v3(-0.7, -1, 0.35)), (1.3, v3(0.5, 0.2, 0.4))])
        P["codo_l"] = kf(r, [(1.0, v3(-0.7, -1, -0.35)), (1.3, v3(0.2, -1, -0.4))])
        P["tiene"] = 1.0 if r >= 0.55 else 0.0
        if r > 1.3:                                                     # salto de alegría con el martillo arriba
            a = r - 1.3
            agacha = 0.13 * ss(0.0, 0.12, a) * (1 - ss(0.12, 0.17, a))
            h = 0.32 * math.sin(math.pi * (a - 0.15) / 0.42) if 0.15 <= a < 0.57 else 0.0
            aterriza = 0.1 * math.exp(-(a - 0.57) * 6) * math.cos((a - 0.57) * 14) if a >= 0.57 else 0.0
            P["pelvis"] = P["pelvis"] + v3(0, h - agacha - aterriza, 0)
            P["foot_l"] = self.pie_l + v3(0, 0.75 * h, 0); P["foot_r"] = self.pie_r + v3(0, 0.75 * h, 0)
            P["lean"] += 0.25 * agacha / 0.13
            S2 = hombro(P, "r"); Sl2 = hombro(P, "l")
            P["hand_r"] = S2 + v3(0.06, 0.55, -0.1)
            P["hand_l"] = Sl2 + v3(0.22, 0.3 + 0.1 * math.sin(a * 9), 0)
        return P

    # -------- línea de tiempo
    def postura(self, t):
        if t >= self.tl:
            if t >= self.g0: P = self._coge(t)
            elif t >= self.tl + 1.2: P = self._de_pie(t)
            else: P = self._levanta(t)
            return P
        P = self._escribe(t)
        for i, tl in enumerate(self.L):                               # mirar la luna tras algunos lanzamientos
            if i % 2 == 0:
                a, b = tl + 0.85, tl + 1.9
                w = ventana(t, a, b, 0.4)
                if w > 0: P = mezclar(P, self._luna(t), w)
        for tl in self.L:
            if tl - 0.75 <= t < tl + 0.55:
                P = mezclar(P, self._arruga(t, tl), ventana(t, tl - 0.72, tl + 0.52, 0.03)); break
        if t >= self.tv - 0.45:
            P = mezclar(P, self._mira(t), PL.suave((t - self.tv + 0.45) / 0.45))
        return P

    def pose(self, t):
        P = self.postura(t)
        J = esqueleto(P)
        items = []
        if P.get("lapiz", 0) > 0.5: items += lapiz(J["mano_r"], J["mano_r"] + v3(0.03, -0.07, 0.0))
        if P.get("tiene", 0) > 0.5:
            its, _ = martillo(J["mano_r"], P.get("psi", 0.0), delante=True); items += its
        else:
            its, _ = martillo(self.mart, 0.0, delante=False); items += its
        return J, items

    # -------- papeles
    def hoja_visible(self, t):
        for tl in self.L:
            if tl - 0.55 <= t < tl + 0.65: return False
        return t < self.tl + 0.3

    def bolas(self, t):
        """Posiciones de las bolas de papel: en la mano mientras se arruga, en vuelo y en el suelo."""
        out = []
        for i, tl in enumerate(self.L):
            if t < tl - 0.42: continue
            if t < tl:
                J = esqueleto(self.postura(t)); out.append((J["mano_r"] + v3(0, 0, 0.05), i)); continue
            J0 = esqueleto(self.postura(tl)); p0 = J0["mano_r"]; p1 = self.dest[i]
            k = min(1.0, (t - tl) / 0.6)
            p = p0 + (p1 - p0) * k + v3(0, 0.6 * 4 * k * (1 - k), 0)
            out.append((p, i))
        return out
