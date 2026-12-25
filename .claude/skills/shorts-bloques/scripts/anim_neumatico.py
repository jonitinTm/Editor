"""Animación con IK de «El neumático»: voltear un neumático gigante (ver palito.py).

Volteo: agacharse con la espalda inclinada, agarrar el borde de abajo, tirón, levantar con las piernas (el neumático
gira sobre su borde contrario), empujar con los brazos y dejarlo caer: aterriza al pulso, rebota y levanta polvo.
Todo exagerado: sentadilla muy profunda, temblor de esfuerzo, rebotes, saltos de celebración.
"""
import math
import numpy as np
import palito as PL
from palito import kf, mezclar, ventana, ss, lerp, v3, hombro, esqueleto, suave

ESC_N = 2.2                       # escala del modelo old_tyre (0,6 m de diámetro → 1,32 m: neumático de tractor)
RN = 0.3 * ESC_N                  # radio del neumático
HN = 0.082 * ESC_N                # media altura (tumbado)

def ang_volteo(u):
    """Ángulo del neumático (rad) según la fase u del volteo (1 = aterriza)."""
    if u < 0.32: return 0.0
    if u < 0.70: return math.radians(75) * explosivo((u - 0.32) / 0.38)
    if u < 0.84: return math.radians(75 + 35 * explosivo((u - 0.70) / 0.14))
    if u < 1.0: return math.radians(110 + 70 * ((u - 0.84) / 0.16) ** 2)
    a = u - 1.0
    return math.pi - math.radians(7) * math.exp(-a * 8) * abs(math.sin(a * 22))

def explosivo(k):
    """Arranque rápido y llegada suave (fuerza explosiva)."""
    k = min(1.0, max(0.0, k)); return 1 - (1 - k) ** 2.6

PASO = 2 * RN + 2 * HN          # lo que avanza el neumático en cada volteo

def _giro(xc, s, th):
    """Matriz 4x4 del vuelco: gira sobre la arista inferior lejana hasta quedar de canto (90°) y luego cae girando
    sobre la otra arista, que es la que toca el suelo (así nunca atraviesa el suelo)."""
    from engine import T, Rz
    E = xc + s * RN
    M = T(E, 0, 0) @ Rz(-s * min(th, math.pi / 2)) @ T(-E, 0, 0)
    if th > math.pi / 2:
        E2 = E + s * 2 * HN
        M = T(E2, 0, 0) @ Rz(-s * (th - math.pi / 2)) @ T(-E2, 0, 0) @ M
    return M

def borde(xc, zc, s, th, lado):
    """Punto de agarre (cara de arriba, junto al borde cercano) con el neumático volcado th."""
    p = np.array([xc - s * (RN - 0.06), 2 * HN * 0.9, 0.0, 1.0])
    q = _giro(xc, s, th) @ p
    return v3(q[0], q[1], zc + (0.17 if lado == "r" else -0.17) * s)

def matriz_neumatico(xc, zc, s, th):
    from engine import T, Rx, S
    return (T(0, 0, zc) @ _giro(xc, s, th) @ T(xc, HN, 0) @ S(ESC_N, ESC_N, ESC_N) @ Rx(math.pi / 2) @ T(0, -0.3, 0))

def x_inicio(xc, s):
    """Pelvis al empezar el volteo (agachado frente al borde cercano)."""
    return xc - s * (RN - 0.06) - s * 0.5

def x_final(xc, s):
    """Pelvis al terminar el volteo (donde estaba el borde lejano, empujando)."""
    return xc + s * (RN - 0.1)

def pies_inicio(xc, s, zc):
    xb = x_inicio(xc, s)
    return v3(xb - 0.15 * s, 0.08, zc + 0.3 - 0.08 * s), v3(xb + 0.22 * s, 0.08, zc + 0.3 + 0.08 * s)

def pies_final(xc, s, zc):
    xf = x_final(xc, s)
    return v3(xf - 0.25 * s, 0.08, zc + 0.3 - 0.08 * s), v3(xf + 0.1 * s, 0.08, zc + 0.3 + 0.08 * s)

def _pie(t_, claves, ylev=0.14):
    """Posición de un pie con pasos: claves [(t, x)], el pie se levanta en arco mientras cambia de x."""
    x = float(kf(t_, claves)); y = 0.08
    for (t0, a), (t1, b) in zip(claves, claves[1:]):
        if t0 <= t_ < t1 and abs(b - a) > 1e-3: y += ylev * math.sin(math.pi * (t_ - t0) / (t1 - t0))
    return x, y

def pose_volteo(u, xc, zc, s=1.0, temblor=0.0, t=0.0, th_fn=ang_volteo):
    """Postura del atleta durante un volteo (u de 0 a 1) del neumático centrado en xc, empujándolo hacia s.
    Se agacha, agarra la cara de arriba junto al borde, sube con las piernas metiéndose debajo, empuja y lo suelta."""
    xb = x_inicio(xc, s); xf = x_final(xc, s)
    th = th_fn(u)
    tr = temblor * math.sin(t * 57) * (1 if 0.25 < u < 0.84 else 0)
    thg = min(th, math.radians(110))
    gr = borde(xc, zc, s, thg, "r"); gl = borde(xc, zc, s, thg, "l")
    gx = (gr[0] + gl[0]) / 2
    # pelvis: agachado → se mete bajo el neumático siguiendo las manos → embestida final
    if u < 0.32:
        px = xb; py = float(kf(u, [(0, 0.92), (0.22, 0.5), (0.27, 0.44), (0.32, 0.47)]))
        lean = float(kf(u, [(0, 0.1), (0.22, 1.0), (0.32, 1.02)]))
    elif u < 0.70:
        k = (u - 0.32) / 0.38
        dist = lerp(0.5, 0.4, k)
        px = gx - s * dist; py = lerp(0.47, 0.84, explosivo(k)); lean = lerp(1.02, 0.35, explosivo(k))
    elif u < 0.84:
        k = suave((u - 0.70) / 0.14)
        px = lerp(borde(xc, zc, s, math.radians(75), "r")[0] - s * 0.4, xf, k)
        py = lerp(0.84, 0.8, k); lean = lerp(0.35, 0.75, k)
    else:
        k = suave((u - 0.84) / 0.16)
        px = xf; py = lerp(0.8, 0.9, k); lean = lerp(0.75, 0.3, k)
    P = dict(s=s, pelvis=v3(px + 0.01 * tr, py + 0.012 * tr, zc + 0.3), lean=lean, head=0.4 - 0.45 * lean)
    fl0, fr0 = pies_inicio(xc, s, zc); fl1, fr1 = pies_final(xc, s, zc)
    a, b = fl0[0], fr0[0]
    L1 = a + s * 0.75; R1 = b + s * 0.95
    fl = _pie(u, [(0, a), (0.40, a), (0.52, L1), (0.70, L1), (0.82, fl1[0]), (1, fl1[0])])
    fr = _pie(u, [(0, b), (0.55, b), (0.67, R1), (0.84, R1), (0.94, fr1[0]), (1, fr1[0])])
    P["foot_l"] = v3(fl[0], fl[1], fl0[2]); P["foot_r"] = v3(fr[0], fr[1], fr0[2])
    S_ = hombro(P, "r"); Sl = hombro(P, "l")
    if u < 0.22:
        k = suave(u / 0.22)
        P["hand_r"] = lerp(S_ + v3(0.05 * s, -0.5, 0), gr, k); P["hand_l"] = lerp(Sl + v3(0.05 * s, -0.5, 0), gl, k)
    elif u < 0.84:
        P["hand_r"] = gr + v3(0, 0.01 * tr, 0); P["hand_l"] = gl + v3(0, 0.01 * tr, 0)
    else:
        k = suave((u - 0.84) / 0.16)
        P["hand_r"] = lerp(gr, S_ + v3(0.5 * s, 0.12, 0.05), k); P["hand_l"] = lerp(gl, Sl + v3(0.5 * s, 0.12, -0.05), k)
    P["codo_r"] = v3(-0.5 * s, -1, 0.5 * s); P["codo_l"] = v3(-0.5 * s, -1, -0.5 * s)
    return P, th

def pose_de_pie(t, x, zc, s=1.0, fl=None, fr=None, brazos="lado"):
    P = dict(s=s, pelvis=v3(x, 0.92 + 0.006 * math.sin(t * 2.2), zc + 0.3), lean=0.06 + 0.02 * math.sin(t * 2.2), head=-0.05)
    P["foot_l"] = fl if fl is not None else v3(x - 0.15 * s, 0.08, zc + 0.3 - 0.08 * s)
    P["foot_r"] = fr if fr is not None else v3(x + 0.18 * s, 0.08, zc + 0.3 + 0.08 * s)
    S = hombro(P, "r"); Sl = hombro(P, "l")
    if brazos == "palmadas":                                            # se frota las manos / magnesio
        o = 0.04 * math.sin(t * 16)
        P["hand_r"] = S + v3(0.3 * s, -0.2 + o, -0.1 * s); P["hand_l"] = Sl + v3(0.3 * s, -0.2 - o, 0.1 * s)
    else:
        P["hand_r"] = S + v3(0.05 * s, -0.52, 0.04 * s); P["hand_l"] = Sl + v3(0.05 * s, -0.52, -0.04 * s)
    return P

def pose_salto(a, x, zc, s, fl, fr, alto=0.5):
    """Celebración: agacharse, saltar con los brazos arriba, aterrizar aplastándose, botar."""
    agacha = 0.16 * ss(0.0, 0.14, a) * (1 - ss(0.14, 0.2, a))
    h = alto * math.sin(math.pi * (a - 0.18) / 0.5) if 0.18 <= a < 0.68 else 0.0
    aterriza = 0.14 * math.exp(-(a - 0.68) * 6) * math.cos((a - 0.68) * 14) if a >= 0.68 else 0.0
    bote = 0.04 * abs(math.sin(a * 4.5)) if a > 1.1 else 0.0
    P = dict(s=s, pelvis=v3(x, 0.94 + h - agacha - aterriza + bote, zc + 0.3), lean=-0.12 + 0.25 * agacha / 0.16 + 0.2 * aterriza / 0.14,
             head=-0.4, foot_l=fl + v3(0, 0.75 * h, 0), foot_r=fr + v3(0, 0.75 * h, 0))
    S = hombro(P, "r"); Sl = hombro(P, "l")
    bomb = 0.1 * math.sin(a * 9) if a > 0.9 else 0.0
    P["hand_r"] = S + v3(0.1 * s, 0.5 + bomb, 0.1 * s); P["hand_l"] = Sl + v3(0.1 * s, 0.5 - bomb, -0.1 * s)
    P["codo_r"] = v3(0.3 * s, 0.2, 0.6 * s); P["codo_l"] = v3(0.3 * s, 0.2, -0.6 * s)
    return P

def caminar(k, x0, x1, zc, s, fl0, fr0, fl1, fr1, t):
    """Dos pasos (pie lejano y luego cercano) de una postura de pie a otra; k de 0 a 1."""
    xl, yl = _pie(k, [(0, fl0), (0.5, fl1), (1, fl1)], 0.16)
    xr, yr = _pie(k, [(0, fr0), (0.5, fr0), (1, fr1)], 0.16)
    P = pose_de_pie(t, lerp(x0, x1, suave(k)), zc, s, v3(xl, yl, zc + 0.3 - 0.08 * s), v3(xr, yr, zc + 0.3 + 0.08 * s))
    P["pelvis"] = P["pelvis"] + v3(0, 0.035 * abs(math.sin(k * 2 * math.pi)), 0)
    P["lean"] = 0.15
    S = hombro(P, "r"); Sl = hombro(P, "l"); sw = 0.18 * math.sin(k * 2 * math.pi)
    P["hand_r"] = S + v3((0.05 + sw) * s, -0.5, 0.04 * s); P["hand_l"] = Sl + v3((0.05 - sw) * s, -0.5, -0.04 * s)
    return P

class Atleta:
    """«DISCIPLINA»: voltea su neumático una y otra vez, avanzando por la nave hacia +x."""
    def __init__(self, x0, zc, volteos, t_fin):
        self.x0, self.zc = x0, zc; self.V = volteos; self.t_fin = t_fin          # volteos: [(aterrizaje, duración)]

    def xc(self, k): return self.x0 + k * PASO

    def estado(self, t):
        """(P, centro_neumático, ángulo)"""
        zc = self.zc
        for k, (L, F) in enumerate(self.V):
            if t < L - F:                                                 # antes de este volteo: camina hasta él
                fl1, fr1 = pies_inicio(self.xc(k), 1.0, zc); xb = x_inicio(self.xc(k), 1.0)
                if k == 0:
                    return pose_de_pie(t, xb, zc, 1.0, fl1, fr1, "palmadas"), self.xc(0), 0.0
                Lp, Fp = self.V[k - 1]
                fl0, fr0 = pies_final(self.xc(k - 1), 1.0, zc); xf = x_final(self.xc(k - 1), 1.0)
                W = (L - F) - Lp; dur = min(W, 0.5)
                th = ang_volteo(1 + (t - Lp) / Fp)
                if t - Lp < dur:
                    P = caminar((t - Lp) / dur, xf, xb, zc, 1.0, fl0[0], fr0[0], fl1[0], fr1[0], t)
                    P = mezclar(pose_volteo(1.0, self.xc(k - 1), zc)[0], P, suave(min(1.0, (t - Lp) / 0.2)))
                else:
                    P = pose_de_pie(t, xb, zc, 1.0, fl1, fr1, "palmadas" if (L - F) - t < 0.45 else "lado")
                return P, self.xc(k - 1), th
            if t < L + 1e-6:
                u = (t - (L - F)) / F
                P, th = pose_volteo(u, self.xc(k), zc, 1.0, temblor=0.6, t=t)
                return P, self.xc(k), th
        k = len(self.V) - 1; L, F = self.V[-1]
        fl, fr = pies_final(self.xc(k), 1.0, zc); xf = x_final(self.xc(k), 1.0)
        th = ang_volteo(1 + (t - L) / F)
        P0, _ = pose_volteo(1.0, self.xc(k), zc, 1.0)
        if t >= self.t_fin:
            a = t - self.t_fin
            P = mezclar(P0, pose_salto(a, xf, zc, 1.0, fl, fr), suave(a / 0.15))
        else: P = P0
        return P, self.xc(k), th

    def pose(self, t):
        P, xc, th = self.estado(t)
        return esqueleto(P), []

    def neumatico(self, t):
        P, xc, th = self.estado(t)                                    # tras voltear: girado π sobre su borde (= una posición más allá)
        return xc, th

def movil(mano_r, mano_l, s=1.0):
    """Teléfono entre las manos: cuerpo oscuro y pantalla encendida (devuelve items y el centro de la pantalla)."""
    c = (np.asarray(mano_r) + np.asarray(mano_l)) / 2 + v3(0.03 * s, 0.04, 0)
    w, h = 0.05, 0.08
    cuerpo = [c + v3(-w * s, -h, 0), c + v3(w * s, -h + 0.03, 0), c + v3(w * s, h + 0.03, 0), c + v3(-w * s, h, 0)]
    pant = [c + v3(-w * 0.7 * s, -h * 0.8, 0.01), c + v3(w * 0.7 * s, -h * 0.8 + 0.03, 0.01),
            c + v3(w * 0.7 * s, h * 0.8 + 0.03, 0.01), c + v3(-w * 0.7 * s, h * 0.8, 0.01)]
    return [dict(t="poli", pts=cuerpo, col=(30, 30, 36), delante=True), dict(t="poli", pts=pant, col=(150, 210, 255), delante=True)], c

class Excusas:
    """«EXCUSAS»: sentado en su neumático mirando el móvil; un intento fallido; al final lo voltea con todo."""
    def __init__(self, xa, zc, risas, t_intento, t_alerta, t_fin_volteo, F_final=4.8):
        self.xa, self.zc = xa, zc; self.risas = risas; self.ti = t_intento; self.ta = t_alerta
        self.L = t_fin_volteo; self.F = F_final
        self.sent_fl = v3(xa + 0.62, 0.08, zc + 0.22); self.sent_fr = v3(xa + 0.7, 0.08, zc + 0.38)

    def _sentado(self, t, risa=0.0):
        sh = 0.07 * math.sin(t * 22) * risa
        P = dict(s=1.0, pelvis=v3(self.xa + 0.18, 0.42 + 0.01 * math.sin(t * 1.5) + 0.02 * abs(sh) * 3, self.zc + 0.3),
                 lean=0.42 + sh - 0.35 * risa, head=0.55 - 0.7 * risa, foot_l=self.sent_fl, foot_r=self.sent_fr)
        S = hombro(P, "r"); Sl = hombro(P, "l")
        tap = 0.012 * max(0.0, math.sin(t * 17))
        P["hand_r"] = S + v3(0.26, -0.24 + tap, -0.1); P["hand_l"] = Sl + v3(0.26, -0.24, 0.1)
        P["codo_r"] = v3(-0.2, -1, 0.6); P["codo_l"] = v3(-0.2, -1, -0.6)
        P["movil"] = 1.0
        return P

    def _risa(self, t):
        return max((ventana(t, r, r + 0.6, 0.15) for r in self.risas), default=0.0)

    # -- de pie, girado hacia -x, delante del borde frontal del neumático
    def _frente(self, t):
        fl, fr = pies_inicio(self.xa, -1.0, self.zc)                      # pelvis para agacharse (mirando a -x)
        return x_inicio(self.xa, -1.0), fl, fr

    def _levantarse(self, r, t):
        """De sentado a de pie (mirando a +x) y salto con giro para quedar mirando a -x; r de 0 a 0.55."""
        xb, flb, frb = self._frente(t)
        if r < 0.35:
            k = suave(r / 0.35)
            P = self._sentado(t)
            P["pelvis"] = lerp(P["pelvis"], v3(self.xa + 0.7, 0.92, self.zc + 0.3), k)
            P["lean"] = float(kf(r, [(0, 0.42), (0.12, 0.85), (0.35, 0.1)])); P["head"] = 0.0
            S = hombro(P, "r"); Sl = hombro(P, "l")
            P["hand_r"] = lerp(P["hand_r"], S + v3(0.05, -0.5, 0.05), k); P["hand_l"] = lerp(P["hand_l"], Sl + v3(0.05, -0.5, -0.05), k)
            P["movil"] = 1.0 if r < 0.1 else 0.0
            return P
        k = (r - 0.35) / 0.2                                              # saltito con giro
        h = 0.14 * math.sin(math.pi * min(1.0, k))
        s = 1.0 if k < 0.5 else -1.0
        x = lerp(self.xa + 0.7, xb, suave(k))
        fl = v3(lerp(self.sent_fl[0], flb[0], suave(k)), 0.08 + 0.8 * h, self.zc + 0.3 - 0.08 * s)
        fr = v3(lerp(self.sent_fr[0], frb[0], suave(k)), 0.08 + 0.8 * h, self.zc + 0.3 + 0.08 * s)
        P = pose_de_pie(t, x, self.zc, s, fl, fr); P["pelvis"] = P["pelvis"] + v3(0, h, 0)
        return P

    def _intento(self, t):
        r = (t - self.ti) / 0.72                                          # todo más rápido
        xb, flb, frb = self._frente(t)
        if r < 0.55: return self._levantarse(r, t), 0.0
        if r < 1.75:                                                      # se agacha, tira con todo... y casi nada
            u = (r - 0.55) / 1.2
            th_fn = lambda uu: math.radians(9) * math.sin(math.pi * min(1.0, max(0.0, (uu - 0.3) / 0.55))) * (1 + 0.15 * math.sin(t * 50))
            uu = min(u * 0.6, 0.6)                                         # solo la parte de agacharse y tirar
            P, _ = pose_volteo(uu, self.xa, self.zc, -1.0, temblor=1.0, t=t, th_fn=lambda q: 0.0)
            th = th_fn(u) if u > 0.3 else 0.0
            if u > 0.3:
                P["hand_r"] = borde(self.xa, self.zc, -1.0, th, "r"); P["hand_l"] = borde(self.xa, self.zc, -1.0, th, "l")
                P["pelvis"] = P["pelvis"] + v3(0.0, 0.015 * math.sin(t * 50), 0)
                P["lean"] = 0.85 + 0.05 * math.sin(t * 50)
            return P, th
        if r < 2.2:                                                       # se le escapa: dos pasitos atrás y sacude las manos
            k = (r - 1.75) / 0.45
            xl, yl = _pie(k, [(0, flb[0]), (0.45, flb[0] + 0.3), (1, flb[0] + 0.3)], 0.1)
            xr, yr = _pie(k, [(0, frb[0]), (0.35, frb[0]), (0.8, frb[0] + 0.3), (1, frb[0] + 0.3)], 0.1)
            P = pose_de_pie(t, xb + 0.3 * suave(k), self.zc, -1.0, v3(xl, yl, flb[2]), v3(xr, yr, frb[2]))
            P["lean"] = float(kf(k, [(0, 0.6), (0.3, -0.35), (1, 0.05)])); P["head"] = 0.2
            S = hombro(P, "r"); Sl = hombro(P, "l"); sh = 0.07 * math.sin(t * 40)
            P["hand_r"] = S + v3(-0.28, -0.05 + sh, 0.05); P["hand_l"] = Sl + v3(-0.28, -0.05 - sh, -0.05)
            return P, math.radians(9) * math.exp(-(r - 1.75) * 9) * abs(math.cos((r - 1.75) * 30))
        if r < 2.6:                                                       # saltito con giro de vuelta
            k = (r - 2.2) / 0.4; s = -1.0 if k < 0.5 else 1.0; h = 0.12 * math.sin(math.pi * k)
            P = pose_de_pie(t, lerp(xb + 0.3, self.xa + 0.7, suave(k)), self.zc, s)
            P["pelvis"] = P["pelvis"] + v3(0, h, 0)
            return P, 0.0
        k = suave((r - 2.6) / 0.6)                                        # vuelve a sentarse
        P = mezclar(pose_de_pie(t, self.xa + 0.7, self.zc, 1.0, self.sent_fl, self.sent_fr), self._sentado(t), k)
        P["movil"] = 1.0 if k > 0.6 else 0.0
        return P, 0.0

    def _final(self, t):
        r = (t - self.ta) / 0.6                                           # reacción rápida
        if r < 1.0:                                                       # levanta la vista de golpe y guarda el móvil
            P = self._sentado(t)
            P["head"] = float(kf(r, [(0, 0.55), (0.12, -0.35), (1.0, -0.2)])); P["lean"] = float(kf(r, [(0, 0.42), (0.15, -0.1), (1.0, 0.15)]))
            S = hombro(P, "r")
            if r > 0.5:
                k = suave((r - 0.5) / 0.4)
                P["hand_r"] = lerp(P["hand_r"], P["pelvis"] + v3(0.12, 0.02, 0.18), k)
                P["hand_l"] = lerp(P["hand_l"], P["pelvis"] + v3(0.25, 0.08, -0.15), k)
                P["movil"] = 1.0 if k < 0.6 else 0.0
            return P, 0.0, False
        r2 = r - 1.0
        if r2 < 0.55: return self._levantarse(r2, t), 0.0, False
        t0 = self.ta + 1.55 * 0.6; F = self.L - t0
        u = (t - t0) / F
        def th_fn(q):                                                     # esfuerzo enorme: sube a trompicones
            if q < 0.32: return 0.0
            if q < 0.8:
                k = (q - 0.32) / 0.48
                return math.radians(78) * (suave(k) + 0.04 * math.sin(k * 20) * (1 - k))
            if q < 0.88: return math.radians(78 + 32 * suave((q - 0.8) / 0.08))
            if q < 1.0: return math.radians(110 + 70 * ((q - 0.88) / 0.12) ** 2)
            a = q - 1.0
            return math.pi - math.radians(7) * math.exp(-a * 24) * abs(math.sin(a * 66))
        uu = u if u < 1 else 1.0
        # reparto de tiempos: el tramo de subida dura mucho más (u 0.32-0.8)
        P, _ = pose_volteo(self._remap(uu), self.xa, self.zc, -1.0, temblor=1.8, t=t)
        th = th_fn(u)
        if 0.32 <= u < 0.88:
            P["hand_r"] = borde(self.xa, self.zc, -1.0, th, "r"); P["hand_l"] = borde(self.xa, self.zc, -1.0, th, "l")
        if u >= 1.0:
            a = t - self.L
            fl, fr = pies_final(self.xa, -1.0, self.zc)
            P0, _ = pose_volteo(1.0, self.xa, self.zc, -1.0)
            P = mezclar(P0, pose_salto(a, x_final(self.xa, -1.0), self.zc, -1.0, fl, fr, alto=0.4), suave(a / 0.15))
        return P, th, True

    @staticmethod
    def _remap(q):
        """La fase visual del cuerpo sigue a la del neumático estirada (subida larga)."""
        if q < 0.32: return q
        if q < 0.8: return 0.32 + (q - 0.32) / 0.48 * 0.38
        if q < 0.88: return 0.70 + (q - 0.8) / 0.08 * 0.12
        return 0.82 + (q - 0.88) / 0.12 * 0.18

    def estado(self, t):
        if t >= self.ta:
            P, th, volteando = self._final(t)
            return P, th
        if self.ti <= t < self.ti + 3.2 * 0.72:
            return self._intento(t)
        return self._sentado(t, self._risa(t)), 0.0

    def pose(self, t):
        P, th = self.estado(t)
        J = esqueleto(P)
        items, pant = [], None
        if P.get("movil", 0) > 0.5:
            items, pant = movil(J["mano_r"], J["mano_l"])
        return J, items, pant

    def neumatico(self, t):
        P, th = self.estado(t)
        return self.xa, th, -1.0

    def volteado(self, t):
        return t >= self.L
