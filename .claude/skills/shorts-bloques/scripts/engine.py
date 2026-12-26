"""Motor 3D mínimo (OpenGL por software vía moderngl + EGL) para shorts de bloques.

- Mallas: cubo, caja redondeada, cilindro/cono y prisma (tejado), con tamaño "horneado".
- Instancias: matriz, color, segundo color, patrón procedural, textura frontal (capa de un array).
- Luz de sol con sombras (shadow map + PCF), ambiente hemisférico, brillo tipo plástico,
  niebla, cielo con nubes procedurales y antialiasing MSAA.
"""
import math
import numpy as np
import moderngl
from PIL import Image

# ----------------------------------------------------------------- matemáticas
def T(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m

def S(x, y, z):
    return np.diag([x, y, z, 1.0])

def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.0]])

def Ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.0]])

def Rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])

def look_at(eye, target, up=(0, 1, 0)):
    eye, target, up = map(lambda v: np.asarray(v, float), (eye, target, up))
    f = target - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); n = np.linalg.norm(r)
    r = r / n if n > 1e-6 else np.array([1.0, 0, 0])
    u = np.cross(r, f)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = r, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m

def perspective(fovy_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fovy_deg) / 2)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect; m[1, 1] = f
    m[2, 2] = (far + near) / (near - far); m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m

def ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l); m[1, 1] = 2 / (t - b); m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l); m[1, 3] = -(t + b) / (t - b); m[2, 3] = -(f + n) / (f - n)
    return m

def hexcol(c):
    if c is None:
        return (1.0, 1.0, 1.0)
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if max(c) > 1.0:
        return tuple(v / 255 for v in c)
    return tuple(c)

# ----------------------------------------------------------------- mallas
def _axis_samples(h, r, k):
    """Muestras a lo largo de un eje: densas en las esquinas redondeadas."""
    if r <= 1e-6:
        return np.array([-h, h])
    a = [-h + r * (1 - math.cos(math.pi / 2 * i / k)) for i in range(k + 1)]
    b = [h - r + r * math.sin(math.pi / 2 * i / k) for i in range(k + 1)]
    return np.array(a + b)

def mesh_rbox(w, h, d, rx=0.0, ry=None, rz=None, k=5):
    """Caja con esquinas redondeadas (radios por eje). Devuelve array (N, 8): pos, normal, uv."""
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz
    half = np.array([w, h, d]) / 2
    R = np.maximum(np.array([rx, ry, rz]), 1e-6)
    R = np.minimum(R, half * 0.999)
    inner = half - R
    sx, sy, sz = (_axis_samples(half[i], R[i] if R[i] > 1e-5 else 0, k) for i in range(3))
    tris = []
    faces = [  # (eje fijo, signo, ejes u, v)
        (0, 1, 2, 1), (0, -1, 2, 1), (1, 1, 0, 2), (1, -1, 0, 2), (2, 1, 0, 1), (2, -1, 0, 1)]
    samples = [sx, sy, sz]
    for ax, sg, ua, va in faces:
        us, vs = samples[ua], samples[va]
        P = np.zeros((len(us), len(vs), 3))
        P[..., ax] = sg * half[ax]
        P[..., ua] = us[:, None]
        P[..., va] = vs[None, :]
        cl = np.clip(P, -inner, inner)
        dv = (P - cl) / R
        nrm = np.linalg.norm(dv, axis=-1, keepdims=True)
        nrm[nrm < 1e-9] = 1
        unit = dv / nrm
        pos = cl + unit * R
        nor = unit / R
        nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
        # caras planas puras (sin redondeo): normal del eje
        flat = (np.abs(dv).sum(-1) < 1e-9)
        if flat.any():
            fn = np.zeros(3); fn[ax] = sg
            nor[flat] = fn
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                tri_idx = [q[0], q[1], q[2], q[0], q[2], q[3]]
                # orientación hacia fuera
                a, b, c = pos[q[0]], pos[q[1]], pos[q[2]]
                cr = np.cross(b - a, c - a)
                if np.linalg.norm(cr) < 1e-12:
                    a, b, c = pos[q[0]], pos[q[2]], pos[q[3]]
                    cr = np.cross(b - a, c - a)
                out = np.dot(cr, nor[q[0]] + nor[q[2]]) >= 0
                if not out:
                    tri_idx = [q[0], q[2], q[1], q[0], q[3], q[2]]
                for t in tri_idx:
                    p = pos[t]; n = nor[t]
                    tris.append((*p, *n, p[0] / w + 0.5, p[1] / h + 0.5))
    return np.array(tris, dtype="f4")

def mesh_cyl(r1, r2, h, seg=24, caps=True):
    """Cilindro/cono a lo largo de Y, centrado (base en -h/2)."""
    out = []
    y0, y1 = -h / 2, h / 2
    slope = (r1 - r2) / h
    for i in range(seg):
        a0 = 2 * math.pi * i / seg; a1 = 2 * math.pi * (i + 1) / seg
        def v(a, r, y):
            x, z = math.sin(a) * r, math.cos(a) * r
            n = np.array([math.sin(a), slope, math.cos(a)]); n /= np.linalg.norm(n)
            rr = max(r1, r2)
            return (x, y, z, *n, x / (2 * rr) + 0.5, y / h + 0.5)
        A, B, C, D = v(a0, r1, y0), v(a1, r1, y0), v(a1, r2, y1), v(a0, r2, y1)
        out += [A, B, C, A, C, D]
        if caps:
            for (r, y, ny) in ((r1, y0, -1), (r2, y1, 1)):
                if r < 1e-4: continue
                c = (0, y, 0, 0, ny, 0, 0.5, 0.5)
                p0 = (math.sin(a0) * r, y, math.cos(a0) * r, 0, ny, 0, 0.5, 0.5)
                p1 = (math.sin(a1) * r, y, math.cos(a1) * r, 0, ny, 0, 0.5, 0.5)
                out += [c, p0, p1] if ny > 0 else [c, p1, p0]
    return np.array(out, dtype="f4")

def mesh_prism(w, h, d):
    """Prisma triangular (tejado a dos aguas), cumbrera a lo largo de X. Base en -h/2."""
    hw, hh, hd = w / 2, h / 2, d / 2
    out = []
    def quad(a, b, c, dd, n):
        n = np.array(n, float); n /= np.linalg.norm(n)
        for p in (a, b, c, a, c, dd):
            out.append((*p, *n, p[0] / w + 0.5, p[1] / h + 0.5))
    def tri(a, b, c, n):
        for p in (a, b, c):
            out.append((*p, *n, p[0] / w + 0.5, p[1] / h + 0.5))
    top = hh
    quad((-hw, -hh, hd), (hw, -hh, hd), (hw, top, 0), (-hw, top, 0), (0, hd, h))
    quad((hw, -hh, -hd), (-hw, -hh, -hd), (-hw, top, 0), (hw, top, 0), (0, hd, -h))
    tri((hw, -hh, hd), (hw, -hh, -hd), (hw, top, 0), (1, 0, 0))
    tri((-hw, -hh, -hd), (-hw, -hh, hd), (-hw, top, 0), (-1, 0, 0))
    quad((-hw, -hh, -hd), (hw, -hh, -hd), (hw, -hh, hd), (-hw, -hh, hd), (0, -1, 0))
    return np.array(out, dtype="f4")

# ----------------------------------------------------------------- shaders
VS = """
#version 330
uniform mat4 u_vp;
uniform mat4 u_lvp;
in vec3 in_pos; in vec3 in_norm; in vec2 in_uv;
in vec4 i_m0; in vec4 i_m1; in vec4 i_m2; in vec4 i_m3;
in vec3 i_col; in vec3 i_col2; in vec4 i_pat; in vec4 i_misc; in vec3 i_half; in vec3 i_scl; in vec4 i_ext;
out vec3 v_w; out vec3 v_n; out vec2 v_uv; out vec3 v_l; out vec3 v_lp; out vec3 v_ln;
flat out vec3 f_col; flat out vec3 f_col2; flat out vec4 f_pat; flat out vec4 f_misc; flat out vec3 f_half; flat out vec4 f_ext;
void main(){
  mat4 M = mat4(i_m0, i_m1, i_m2, i_m3);
  vec4 w = M * vec4(in_pos, 1.0);
  v_w = w.xyz;
  v_n = normalize(mat3(M) * (in_norm / i_scl));
  v_uv = in_uv; v_lp = in_pos * i_scl; v_ln = in_norm;
  vec4 l = u_lvp * w; v_l = l.xyz / l.w * 0.5 + 0.5;
  f_col = i_col; f_col2 = i_col2; f_pat = i_pat; f_misc = i_misc; f_half = i_half; f_ext = i_ext;
  gl_Position = u_vp * w;
}
"""

FS = """
#version 330
uniform sampler2DArray u_tex;
uniform sampler2D u_shadow;
uniform vec3 u_sun; uniform vec3 u_suncol; uniform vec3 u_sky; uniform vec3 u_gnd;
uniform vec3 u_fog; uniform float u_fogd; uniform vec3 u_cam; uniform float u_night; uniform float u_texel; uniform mat4 u_lvp2; uniform float u_fill;
in vec3 v_w; in vec3 v_n; in vec2 v_uv; in vec3 v_l; in vec3 v_lp; in vec3 v_ln;
uniform int u_cine; uniform float u_exp; uniform float u_giro; uniform sampler2D u_env; uniform vec3 u_sh[9];
uniform float u_tt;
uniform int u_npl; uniform vec3 u_plp[16]; uniform vec3 u_plc[16]; uniform float u_plr[16]; uniform vec3 u_rim;
vec2 eq_uv(vec3 d){ return vec2(0.5 + atan(d.x, -d.z) / 6.2831853 + u_giro / 6.2831853, acos(clamp(d.y, -1.0, 1.0)) / 3.1415927); }
vec3 aces(vec3 x){ x *= 0.6; return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
vec3 sh_irr(vec3 n){
  vec3 r = u_sh[0] * 0.282095 + u_sh[1] * 0.488603 * n.y + u_sh[2] * 0.488603 * n.z + u_sh[3] * 0.488603 * n.x
         + u_sh[4] * 1.092548 * n.x * n.y + u_sh[5] * 1.092548 * n.y * n.z + u_sh[6] * 0.315392 * (3.0 * n.z * n.z - 1.0)
         + u_sh[7] * 1.092548 * n.x * n.z + u_sh[8] * 0.546274 * (n.x * n.x - n.y * n.y);
  return max(r, vec3(0.0)); }
flat in vec3 f_col; flat in vec3 f_col2; flat in vec4 f_pat; flat in vec4 f_misc; flat in vec3 f_half; flat in vec4 f_ext;
out vec4 o;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
void main(){
  vec3 base = f_col; vec3 lp = v_lp; vec3 ln = v_ln; vec3 h = f_half;
  int pat = int(f_pat.x + 0.5); float emis = f_misc.y;
  vec3 an = abs(ln); vec2 fc; vec2 fh;
  if (an.x > an.y && an.x > an.z) { fc = vec2(lp.z, lp.y) + vec2(h.z, h.y); fh = vec2(h.z, h.y); }
  else if (an.y > an.z)          { fc = vec2(lp.x, lp.z) + vec2(h.x, h.z); fh = vec2(h.x, h.z); }
  else                           { fc = vec2(lp.x, lp.y) + vec2(h.x, h.y); fh = vec2(h.x, h.y); }
  bool side = an.y < 0.5;
  if (pat == 1 && side) {           // ventanas: y=ancho celda, z=alto piso, w=altura planta baja
    vec2 cell = vec2(f_pat.y, f_pat.z); vec2 id = floor((fc - vec2(0.0, f_pat.w)) / cell);
    vec2 q = fract((fc - vec2(0.0, f_pat.w)) / cell);
    bool inside = fc.y > f_pat.w && fc.y < 2.0*fh.y - 0.5 && fc.x > 0.5 && fc.x < 2.0*fh.x - 0.5;
    if (inside && q.x > 0.18 && q.x < 0.82 && q.y > 0.18 && q.y < 0.86) {
      if (q.x > 0.25 && q.x < 0.75 && q.y > 0.25 && q.y < 0.8) {
        float r = hash(id + f_col.rg * 17.0);
        base = mix(vec3(0.42, 0.6, 0.78), vec3(0.78, 0.9, 0.98), smoothstep(0.25, 0.8, q.y + 0.2*q.x));
        if (abs(q.x - 0.5) < 0.02 || abs(q.y - 0.55) < 0.02) base = f_col2;
        if (u_night > 0.5 && r > 0.4) { base = vec3(1.0, 0.82, 0.48); emis = 0.9; }
      } else base = f_col2;
    }
  }
  if (pat == 2 && f_pat.y > 1e-4) { float s = fract(fc.y / f_pat.y); base *= (s < 0.14) ? 0.8 : (0.96 + 0.06*s); }
  if (pat == 3) { vec2 id = floor(fc / f_pat.y); base = mod(id.x + id.y, 2.0) < 1.0 ? f_col : f_col2;
    vec2 q = fract(fc / f_pat.y); if (min(q.x, q.y) < 0.03) base *= 0.85; }
  if (pat == 4) { float row = floor(fc.y / f_pat.y); float off = hash(vec2(row, 1.0)) * 3.0;
    float seg = floor((fc.x + off) / 2.4); float k = hash(vec2(row, seg));
    base = f_col * (0.82 + 0.3 * k) * (0.93 + 0.07 * sin(fc.x * 7.0 + k * 20.0 + 3.0*noise(fc*vec2(0.5,8.0))));
    vec2 q = vec2(fract((fc.x + off) / 2.4), fract(fc.y / f_pat.y));
    if (q.y < 0.05 || q.x < 0.004) base *= 0.6; }
  if (pat == 5) { float n = noise(fc * 0.6) * 0.55 + noise(fc * 3.1) * 0.3 + noise(fc*11.0)*0.15; base = mix(f_col, f_col2, n); }
  if (pat == 6) { base = f_col * (0.88 + 0.18 * noise(fc * 1.7)); float cy = fc.y - fh.y;
    if (abs(cy) < 0.09 && fract(fc.x / 4.0) < 0.55) base = vec3(0.95, 0.78, 0.18);
    if (abs(abs(cy) - (fh.y - 0.3)) < 0.07) base = vec3(0.9); }
  if (pat == 7) { float bh = f_pat.y; float row = floor(fc.y / bh); float x = fc.x / (bh * 2.6) + mod(row, 2.0) * 0.5;
    vec2 q = vec2(fract(x), fract(fc.y / bh)); float k = hash(vec2(floor(x), row));
    base = f_col * (0.82 + 0.28 * k); if (q.y < 0.13 || q.x < 0.05) base = f_col2; }
  if (pat == 8) { base *= 0.94 + 0.08 * noise(fc * 7.0) + 0.04*noise(fc*30.0); }
  if (pat == 9) { vec2 q = fract(fc / f_pat.y); base = f_col * (0.93 + 0.08 * hash(floor(fc / f_pat.y)) + 0.05*noise(fc*4.0));
    if (min(q.x, q.y) < 0.02) base *= 0.72; }
  if (pat == 10) { float row = floor(fc.y / 0.28); float x = fc.x / 0.45 + mod(row, 2.0) * 0.5;
    vec2 q = vec2(fract(x), fract(fc.y / 0.28)); base = f_col * (0.8 + 0.3 * hash(vec2(floor(x), row)));
    if (q.y < 0.16) base *= 0.65; }
  if (pat == 11) { base *= 0.78 + 0.35 * noise(fc * 9.0 + lp.y*3.0); }           // pelo rizado / hojas
  if (pat == 12) { float n = noise(lp.xz*2.5+lp.y*1.5)*0.6 + noise(lp.xy*6.0)*0.4; base = mix(f_col, f_col2, n); } // follaje
  if (pat == 13) {   // piedra: manchas, vetas y poros (idea de las texturas procedurales de zach-d-films)
    vec3 p = lp * f_pat.y;
    float bl = noise(p.xy * 1.3 + 4.0) * 0.4 + noise(p.yz * 1.1 + 9.0) * 0.35 + noise(p.zx * 2.7) * 0.25;
    float fine = noise(p.xy * 9.0) * 0.5 + noise(p.yz * 11.0 + 3.0) * 0.5;
    base = mix(f_col2, f_col, smoothstep(0.15, 0.85, bl)) * (0.9 + 0.2 * fine);
    float sp = hash(floor(p.xy * 38.0) + floor(p.z * 38.0) * 7.13);
    if (sp > 0.985) base *= 0.6; else if (sp < 0.012) base *= 1.2;
  }
  if (pat == 14) {   // losa: baldosas grandes de piedra con juntas, tonos y grietas
    float s = f_pat.y; vec2 g = fc / s; vec2 id = floor(g); vec2 q = fract(g);
    float k = hash(id); float bl = noise(fc * 0.9 + id * 3.0) * 0.6 + noise(fc * 4.0) * 0.4;
    base = mix(f_col2, f_col, 0.35 + 0.5 * k) * (0.82 + 0.3 * bl);
    float e = min(min(q.x, 1.0 - q.x), min(q.y, 1.0 - q.y));
    base *= mix(0.45, 1.0, smoothstep(0.0, 0.025, e));
    float cr = abs(noise(fc * 2.3 + id * 5.0) - 0.5); if (cr < 0.012 && k > 0.55) base *= 0.6;
    if (hash(floor(fc * 30.0)) > 0.97) base *= 0.8;
  }
  if (pat == 15) {   // sillar: muro de bloques de piedra con mortero
    float bh = f_pat.y; float row = floor(fc.y / bh); float x = fc.x / (bh * 2.1) + mod(row, 2.0) * 0.5;
    vec2 q = vec2(fract(x), fract(fc.y / bh)); float k = hash(vec2(floor(x), row));
    float bl = noise(fc * 1.5 + k * 9.0) * 0.6 + noise(fc * 7.0) * 0.4;
    base = mix(f_col2, f_col, 0.3 + 0.6 * k) * (0.85 + 0.25 * bl);
    float e = min(min(q.x * 2.1, (1.0 - q.x) * 2.1), min(q.y, 1.0 - q.y));
    base *= mix(0.35, 1.0, smoothstep(0.0, 0.06, e));
  }
  if (pat == 16) {   // tierra: estratos según la profundidad (coordenadas de mundo, sin costuras entre piezas)
    vec3 w = v_w; float y = w.y + 0.35 * noise(vec2(w.x * 0.35, w.z * 0.35 + 3.0)) + 0.25 * sin(w.x * 0.7);
    vec3 c0 = vec3(0.30, 0.21, 0.14), c1 = vec3(0.36, 0.25, 0.17), c2 = vec3(0.30, 0.28, 0.28), c3 = vec3(0.21, 0.2, 0.24);
    vec3 c = mix(c0, c1, smoothstep(-0.8, -1.6, -y - 2.0 + 2.0));
    c = mix(c, c2, 1.0 - smoothstep(-5.2, -3.6, y));
    c = mix(c, c3, 1.0 - smoothstep(-11.0, -8.0, y));
    c = mix(c0, c, 1.0 - smoothstep(-1.4, -0.6, y));
    vec2 q = w.xy + w.z * 0.37;
    float n = noise(q * 1.7) * 0.5 + noise(q * 5.0) * 0.3 + noise(q * 17.0) * 0.2;
    base = c * (0.8 + 0.4 * n) * f_col / 0.5;
    if (abs(fract(y * 1.3 + 0.2 * noise(q * 2.0)) - 0.5) < 0.02) base *= 0.85;          // vetas
    vec2 g = floor(q * 4.0); float h2 = hash(g);
    if (h2 > 0.965 && length(fract(q * 4.0) - 0.5) < 0.22) base = mix(base, vec3(0.42, 0.4, 0.4) * (0.7 + 0.5 * hash(g + 3.0)), 0.7);
    if (hash(floor(q * 40.0)) > 0.975) base *= 0.7;
  }
  float tl = f_misc.x;
  if (tl >= 0.0 && (ln.z > 0.3 || f_misc.w < -0.5)) {   // texemis < 0: textura por UV del modelo en todas las caras
    vec4 t = texture(u_tex, vec3(v_uv.x, 1.0 - v_uv.y, tl));
    if (f_misc.w < -2.5) {   // texemis <= -3: proyección triplanar en coordenadas del mundo (esculturas sin UV)
      vec3 nw = abs(normalize(v_n)); nw = pow(nw, vec3(4.0)); nw /= (nw.x + nw.y + nw.z);
      float sc = 1.0 / (f_pat.y > 0.0 ? f_pat.y : 1.5);
      vec3 tx = texture(u_tex, vec3(v_w.zy * sc, tl)).rgb, ty = texture(u_tex, vec3(v_w.xz * sc, tl)).rgb,
           tz = texture(u_tex, vec3(v_w.xy * sc, tl)).rgb;
      t = vec4(tx * nw.x + ty * nw.y + tz * nw.z, 1.0);
    }
    if (f_misc.w < -1.5) {   // texemis <= -2: textura de suelo repetida, teñida y con variación grande (no se nota la repetición)
      float mv = 0.68 + 0.55 * noise(v_w.xz * 0.06) + 0.2 * noise(v_w.xz * 0.27);
      t.rgb = t.rgb * (f_col / 0.8) * mv; t.a = 1.0;
    }
    base = mix(base, t.rgb, t.a);
    if (f_misc.w > 0.5) emis = max(emis, t.a * f_misc.w);
  }
  if (f_misc.z > 0.5 && side) { vec2 d = min(fc, 2.0 * fh - fc); float e = min(d.x, d.y);
    base *= mix(0.72, 1.0, smoothstep(0.0, 0.05, e)); }
  vec3 n = normalize(v_n); if (!gl_FrontFacing) n = -n;
  float sh = 1.0;
  vec4 lq = u_lvp2 * vec4(v_w + n * 0.035, 1.0); vec3 v_l = lq.xyz / lq.w * 0.5 + 0.5;
  if (v_l.x > 0.0 && v_l.x < 1.0 && v_l.y > 0.0 && v_l.y < 1.0 && v_l.z < 1.0) {
    float ndl0 = max(dot(n, u_sun), 0.0);
    float bias = 0.0004 + 0.0008 * (1.0 - ndl0);
    float s = 0.0;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
      float d = texture(u_shadow, v_l.xy + vec2(i, j) * u_texel * 1.3).r;
      s += (v_l.z - bias > d) ? 0.0 : 1.0; }
    sh = s / 9.0;
  }
  float ndl = max(dot(n, u_sun), 0.0);
  if (u_cine == 1) {                     // modo cine: luz física en espacio lineal, cielo HDRI real, ACES
    if (pat == 20) {                     // agua: olas animadas que perturban la normal (reflejan el cielo real)
      vec2 q = v_w.xz;
      float e1 = 0.0, e2 = 0.0; float a = 1.0, f = 0.35; vec2 dir = vec2(1.0, 0.3);
      for (int i = 0; i < 5; i++) {
        float ph = dot(q, dir) * f + u_tt * (0.9 + 0.35 * float(i));
        e1 += a * cos(ph) * dir.x * f; e2 += a * cos(ph) * dir.y * f;
        dir = vec2(dir.x * 0.8 - dir.y * 0.6, dir.x * 0.6 + dir.y * 0.8); f *= 1.9; a *= 0.55; }
      float nn = noise(q * 3.0 + u_tt * 0.4) - 0.5;
      n = normalize(vec3(-e1 * 0.22 + nn * 0.08, 1.0, -e2 * 0.22 + nn * 0.08));
      ndl = max(dot(n, u_sun), 0.0);
    }
    vec3 alb = pow(clamp(base, 0.0, 1.0), vec3(2.2));
    vec3 V = normalize(u_cam - v_w); vec3 H = normalize(u_sun + V);
    float shin = f_ext.y > 0.0 ? f_ext.y : 40.0;
    float nv = max(dot(n, V), 0.0);
    float F = 0.04 + 0.96 * pow(1.0 - nv, 5.0);
    float ks = clamp(f_ext.x, 0.0, 1.0);
    vec3 dif = alb * (sh_irr(n) + u_suncol * ndl * sh / 3.1415927);
    for (int i = 0; i < 16; i++) {          // luces puntuales: velas, antorchas, faroles (caída física suavizada)
      if (i >= u_npl) break;
      vec3 Lv = u_plp[i] - v_w; float d2 = dot(Lv, Lv); vec3 L = Lv * inversesqrt(d2);
      float att = 1.0 / (d2 + 0.25) * clamp(1.0 - d2 / (u_plr[i] * u_plr[i]), 0.0, 1.0);
      float nl = max(dot(n, L), 0.0) * 0.85 + 0.15 * max(dot(n, L) * 0.5 + 0.5, 0.0);
      vec3 Hp = normalize(L + normalize(u_cam - v_w));
      float sp = (f_ext.y > 0.0 ? f_ext.y : 40.0) / 25.0 * pow(max(dot(n, Hp), 0.0), f_ext.y > 0.0 ? f_ext.y : 40.0) * clamp(f_ext.x, 0.0, 1.0) * 0.3;
      dif += (alb * nl + sp * nl) * u_plc[i] * att;
    }
    float spec = (shin + 8.0) / 25.13 * pow(max(dot(n, H), 0.0), shin) * (0.04 + 0.96 * pow(1.0 - max(dot(H, V), 0.0), 5.0));
    vec3 col = dif * (1.0 - F * ks) + u_suncol * spec * ndl * sh * ks / 3.1415927;
    vec3 rd = reflect(-V, n);                      // reflejo: nítido si es brillante, difuso (irradiancia) si es rugoso
    float lod = clamp(7.0 - log2(shin + 1.0), 0.0, 8.0);
    vec3 refl = mix(sh_irr(rd), textureLod(u_env, eq_uv(rd), lod).rgb, smoothstep(0.25, 0.7, ks));
    col += refl * F * ks;
    col = mix(col, alb * 1.6, emis);
    float d = length(v_w - u_cam);
    vec3 vd = normalize(v_w - u_cam); vd.y = max(vd.y, 0.02) * 0.4; vd = normalize(vd);
    vec3 air = textureLod(u_env, eq_uv(vd), 6.0).rgb;
    float fg = 1.0 - exp(-max(d - 4.0, 0.0) * u_fogd);
    fg *= 1.0 - 0.8 * smoothstep(0.9, 1.0, emis);   // fondos emisivos (ciudad, cielos pintados): casi sin niebla
    col = mix(col, air, clamp(fg, 0.0, 1.0));
    o = vec4(pow(aces(col * u_exp), vec3(1.0 / 2.2)), 1.0);
    return;
  }
  vec3 amb = mix(u_gnd, u_sky, n.y * 0.5 + 0.5);
  vec3 V = normalize(u_cam - v_w); vec3 H = normalize(u_sun + V);
  float spec = pow(max(dot(n, H), 0.0), f_ext.y > 0.0 ? f_ext.y : 40.0) * f_ext.x;
  vec3 col = base * (amb + u_suncol * ndl * sh) + u_suncol * spec * sh;
  col += pow(1.0 - max(dot(n, V), 0.0), 4.0) * 0.12 * u_sky * f_ext.z;
  col += pow(1.0 - max(dot(n, V), 0.0), 3.0) * u_rim * f_ext.z * (0.4 + 0.6 * max(dot(n, -u_sun) * 0.5 + 0.5, 0.0));  // contraluz
  col += base * u_fill * max(dot(n, V), 0.0);   // luz de relleno desde la cámara
  for (int i = 0; i < 16; i++) {          // luces prácticas (lámparas, farolas, antorchas, pantallas)
    if (i >= u_npl) break;
    vec3 Lv = u_plp[i] - v_w; float d2 = dot(Lv, Lv); vec3 L = Lv * inversesqrt(d2);
    float r2 = u_plr[i] * u_plr[i];
    float att = clamp(1.0 - d2 / r2, 0.0, 1.0); att *= att;
    float nl = max(dot(n, L), 0.0) * 0.8 + 0.2;
    vec3 Hp = normalize(L + V);
    float sp = pow(max(dot(n, Hp), 0.0), f_ext.y > 0.0 ? f_ext.y : 40.0) * f_ext.x * 0.6;
    col += (base * nl + sp) * u_plc[i] * att;
  }
  col = mix(col, base * 1.15, emis);
  float d = length(v_w - u_cam);
  float fg = 1.0 - exp(-max(d - 6.0, 0.0) * u_fogd);
  col = mix(col, u_fog, clamp(fg, 0.0, 1.0));
  o = vec4(col, 1.0);
}
"""

SHADOW_FS = """
#version 330
out vec4 o;
void main(){ o = vec4(1.0); }
"""

SKY_VS = """
#version 330
in vec2 in_p; out vec2 v_p;
void main(){ v_p = in_p; gl_Position = vec4(in_p, 0.9999, 1.0); }
"""
SKY_FS = """
#version 330
uniform mat4 u_inv; uniform vec3 u_top; uniform vec3 u_hor; uniform vec3 u_cloud; uniform float u_t; uniform float u_night;
uniform vec3 u_sun; uniform vec3 u_suncol;
in vec2 v_p; out vec4 o;
uniform int u_cine; uniform float u_exp; uniform float u_giro; uniform sampler2D u_env; uniform vec3 u_sh[9];
uniform float u_tt;
uniform int u_npl; uniform vec3 u_plp[16]; uniform vec3 u_plc[16]; uniform float u_plr[16]; uniform vec3 u_rim;
vec2 eq_uv(vec3 d){ return vec2(0.5 + atan(d.x, -d.z) / 6.2831853 + u_giro / 6.2831853, acos(clamp(d.y, -1.0, 1.0)) / 3.1415927); }
vec3 aces(vec3 x){ x *= 0.6; return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
vec3 sh_irr(vec3 n){
  vec3 r = u_sh[0] * 0.282095 + u_sh[1] * 0.488603 * n.y + u_sh[2] * 0.488603 * n.z + u_sh[3] * 0.488603 * n.x
         + u_sh[4] * 1.092548 * n.x * n.y + u_sh[5] * 1.092548 * n.y * n.z + u_sh[6] * 0.315392 * (3.0 * n.z * n.z - 1.0)
         + u_sh[7] * 1.092548 * n.x * n.z + u_sh[8] * 0.546274 * (n.x * n.x - n.y * n.y);
  return max(r, vec3(0.0)); }

float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float s=0.0, a=0.5; for(int i=0;i<5;i++){ s+=a*noise(p); p*=2.03; a*=0.5;} return s; }
void main(){
  vec4 a = u_inv * vec4(v_p, -1.0, 1.0); vec4 b = u_inv * vec4(v_p, 1.0, 1.0);
  vec3 d = normalize(b.xyz / b.w - a.xyz / a.w);
  if (u_cine == 1) { vec3 c = textureLod(u_env, eq_uv(d), 0.0).rgb; o = vec4(pow(aces(c * u_exp), vec3(1.0 / 2.2)), 1.0); return; }
  float y = clamp(d.y, -0.2, 1.0);
  vec3 col = mix(u_hor, u_top, pow(clamp(y, 0.0, 1.0), 0.55));
  float sd = max(dot(d, normalize(u_sun)), 0.0);
  col += u_suncol * (pow(sd, 12.0) * 0.18 + pow(sd, 90.0) * 0.35) * (1.0 - u_night * 0.6);
  col = mix(col, vec3(1.0, 0.98, 0.9) * (1.0 - u_night * 0.3), smoothstep(0.9993, 0.9997, sd));
  if (d.y > 0.01) {
    vec2 p = d.xz / (d.y + 0.08) * 1.3 + vec2(u_t * 0.02, 0.0);
    float c = fbm(p * 0.9);
    c = smoothstep(0.5, 0.78, c) * smoothstep(0.0, 0.25, d.y);
    float sh = fbm(p * 0.9 + vec2(0.06, 0.06));
    vec3 cc = mix(u_cloud, u_cloud * 0.78, smoothstep(0.45, 0.8, sh));
    col = mix(col, cc, c * 0.95);
    if (u_night > 0.5) { float st = step(0.9965, hash(floor(d.xz / (d.y + 0.05) * 140.0))); col += st * (1.0 - c) * 0.8; }
  }
  o = vec4(col, 1.0);
}
"""

POST_FS = """
#version 330
uniform sampler2D u_color; uniform sampler2D u_depth;
uniform vec2 u_texel; uniform vec2 u_res;
uniform float u_near; uniform float u_far; uniform float u_tanh; uniform float u_aspect;
uniform float u_ao; uniform float u_aor; uniform float u_focus; uniform float u_dof;
in vec2 v_p; out vec4 o;
float lin(vec2 uv){ float d = texture(u_depth, uv).r; float z = d * 2.0 - 1.0;
  return 2.0 * u_near * u_far / (u_far + u_near - z * (u_far - u_near)); }
vec3 vpos(vec2 uv){ float z = lin(uv); vec2 n = uv * 2.0 - 1.0; return vec3(n.x * u_tanh * u_aspect * z, n.y * u_tanh * z, -z); }
float coc_of(float z, float d){ if (d >= 0.99999) return 14.0 * min(u_dof, 1.0);
  if (z < u_focus + 0.35) return 0.0;
  return clamp((z - u_focus - 0.35) / max(z, 0.1) * u_dof * 10.0, 0.0, 12.0); }
void main(){
  vec2 uv = v_p * 0.5 + 0.5;
  float d0 = texture(u_depth, uv).r;
  vec3 col = texture(u_color, uv).rgb;
  float z = lin(uv);
  if (u_dof > 0.0) {                       // profundidad de campo
    float c0 = coc_of(z, d0);
    if (c0 > 0.6) {
      vec3 acc = vec3(0.0); float ws = 0.0;
      for (int i = 0; i < 20; i++) {
        float a = float(i) * 2.39996; float r = sqrt((float(i) + 0.5) / 20.0);
        vec2 suv = uv + vec2(cos(a), sin(a)) * r * c0 / u_res;
        float ds = texture(u_depth, suv).r; float zs = lin(suv); float cs = coc_of(zs, ds);
        float w = (zs < u_focus + 0.6) ? 0.0 : 1.0;
        acc += texture(u_color, suv).rgb * w; ws += w;
      }
      col = acc / max(ws, 1e-3);
    }
  }
  if (u_ao > 0.0 && d0 < 0.99999) {        // oclusión ambiental (SSAO)
    vec3 P = vpos(uv);
    vec3 px = vpos(uv + vec2(u_texel.x, 0.0)) - P; vec3 py = vpos(uv + vec2(0.0, u_texel.y)) - P;
    vec3 px2 = P - vpos(uv - vec2(u_texel.x, 0.0)); vec3 py2 = P - vpos(uv - vec2(0.0, u_texel.y));
    if (dot(px2, px2) < dot(px, px)) px = px2;
    if (dot(py2, py2) < dot(py, py)) py = py2;
    vec3 N = normalize(cross(px, py)); if (dot(N, -P) < 0.0) N = -N;
    float rr = u_aor / (z * u_tanh * 2.0);
    vec2 q4 = mod(floor(gl_FragCoord.xy), 4.0);
    float rnd = (q4.x * 4.0 + q4.y) / 16.0 * 6.2831;
    float occ = 0.0;
    for (int i = 0; i < 12; i++) {
      float a = rnd + float(i) * 2.39996; float r = (float(i) + 0.5) / 12.0;
      vec2 off = vec2(cos(a) / u_aspect, sin(a)) * r * rr;
      vec3 v = vpos(uv + off) - P; float vv = dot(v, v);
      occ += max(0.0, dot(v, N) - 0.035 * z - 0.015) / (vv + 0.03) * (1.0 - smoothstep(u_aor * u_aor, 4.0 * u_aor * u_aor, vv));
    }
    float ao = clamp(1.0 - u_ao * occ / 12.0 * u_aor * 1.6, 0.0, 1.0);
    col *= mix(1.0, ao, 0.85);
  }
  o = vec4(col, 1.0);
}
"""

INST_FMT = "4f 4f 4f 4f 3f 3f 4f 4f 3f 3f 4f/i"
INST_ATTRS = ["i_m0", "i_m1", "i_m2", "i_m3", "i_col", "i_col2", "i_pat", "i_misc", "i_half", "i_scl", "i_ext"]
INST_FLOATS = 16 + 3 + 3 + 4 + 4 + 3 + 3 + 4

PATTERNS = {"none": 0, "ventanas": 1, "siding": 2, "ajedrez": 3, "madera": 4, "cesped": 5, "carretera": 6,
            "ladrillo": 7, "tela": 8, "baldosa": 9, "tejas": 10, "rizos": 11, "follaje": 12,
            "piedra": 13, "losa": 14, "sillar": 15, "tierra": 16, "agua": 20}

class Renderer:
    def __init__(self, W=1080, H=1920, samples=4, shadow_size=2048, tex_size=512, max_layers=160):
        self.W, self.H = W, H
        self.ctx = moderngl.create_standalone_context(backend="egl")
        ctx = self.ctx
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.sprog = ctx.program(vertex_shader=VS, fragment_shader=SHADOW_FS)
        self.sky = ctx.program(vertex_shader=SKY_VS, fragment_shader=SKY_FS)
        quad = np.array([-1, -1, 3, -1, -1, 3], dtype="f4")
        self.sky_vao = ctx.vertex_array(self.sky, [(ctx.buffer(quad.tobytes()), "2f", "in_p")])
        self.msaa = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4, samples=samples)],
                                    depth_attachment=ctx.depth_renderbuffer((W, H), samples=samples))
        self.color_tex = ctx.texture((W, H), 4)
        self.color_tex.filter = (moderngl.LINEAR, moderngl.LINEAR); self.color_tex.repeat_x = self.color_tex.repeat_y = False
        self.resolve = ctx.framebuffer(color_attachments=[self.color_tex])
        dw, dh = W // 2, H // 2
        self.depth_tex = ctx.depth_texture((dw, dh))
        self.depth_tex.filter = (moderngl.NEAREST, moderngl.NEAREST); self.depth_tex.compare_func = ""
        self.depth_tex.repeat_x = self.depth_tex.repeat_y = False
        self.depth_fbo = ctx.framebuffer(depth_attachment=self.depth_tex)
        self.dsize = (dw, dh)
        self.post_fbo = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4)])
        self.post = ctx.program(vertex_shader=SKY_VS, fragment_shader=POST_FS)
        self.post_vao = ctx.vertex_array(self.post, [(ctx.buffer(quad.tobytes()), "2f", "in_p")])
        self.shadow_tex = ctx.depth_texture((shadow_size, shadow_size))
        self.shadow_tex.repeat_x = self.shadow_tex.repeat_y = False
        self.shadow_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.shadow_tex.compare_func = ""
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)
        self.shadow_size = shadow_size
        self.tex_size = tex_size
        self.max_layers = max_layers
        self.layers = []; self.layer_keys = {}
        self.texarr = None; self.tex_dirty = True
        self.meshes = {}   # key -> (vbo, nverts)
        self.vaos = {}

    # -- cielo HDRI (modo cine)
    def set_hdri(self, cielo):
        """Usa un cielo.Cielo como fondo, luz ambiente (armónicos esféricos) y reflejos."""
        if getattr(self, "_hdri_id", None) == (cielo.aid, cielo.giro): return
        img = cielo.img
        if img.shape[1] > 2048:
            k = img.shape[1] // 2048; img = img[: img.shape[0] // k * k, : img.shape[1] // k * k]
            img = img.reshape(img.shape[0] // k, k, img.shape[1] // k, k, 3).mean((1, 3))
        img = np.minimum(img, 60000.0).astype("f4")
        if getattr(self, "env_tex", None) is not None: self.env_tex.release()
        self.env_tex = self.ctx.texture((img.shape[1], img.shape[0]), 3, np.ascontiguousarray(img).tobytes(), dtype="f4")
        self.env_tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); self.env_tex.repeat_x = True
        self.env_tex.repeat_y = False; self.env_tex.build_mipmaps()
        self.env_sh = np.asarray(cielo.sh, "f4"); self.env_giro = float(cielo.giro); self._hdri_id = (cielo.aid, cielo.giro)

    # -- texturas
    def layer(self, key, maker):
        """Devuelve el índice de capa para 'key', creando la imagen con maker() si hace falta."""
        fr = getattr(self, "_frame_no", 0)
        if not hasattr(self, "_layer_used"): self._layer_used = {}
        if key in self.layer_keys:
            self._layer_used[self.layer_keys[key]] = fr
            return self.layer_keys[key]
        img = maker().convert("RGBA").resize((self.tex_size, self.tex_size), Image.LANCZOS)
        if len(self.layers) >= self.max_layers:
            # recicla la textura que lleva más tiempo sin usarse (nunca una de este fotograma)
            idx = min(range(len(self.layers)), key=lambda i: self._layer_used.get(i, -1))
            if self._layer_used.get(idx, -1) >= fr:
                raise RuntimeError("Demasiadas texturas en un mismo fotograma")
            for k_, v_ in list(self.layer_keys.items()):
                if v_ == idx: del self.layer_keys[k_]
            self.layers[idx] = img
        else:
            self.layers.append(img); idx = len(self.layers) - 1
        self.layer_keys[key] = idx; self._layer_used[idx] = fr
        if self.texarr is not None:
            self.texarr.write(np.asarray(img, dtype="u1").tobytes(),
                              viewport=(0, 0, idx, self.tex_size, self.tex_size, 1))
            self.tex_dirty = True
        else:
            self.tex_dirty = True
        return self.layer_keys[key]

    def _build_tex(self):
        if self.texarr is None:
            self.texarr = self.ctx.texture_array((self.tex_size, self.tex_size, self.max_layers), 4)
            self.texarr.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            self.texarr.anisotropy = 4.0
            data = np.zeros((self.max_layers, self.tex_size, self.tex_size, 4), "u1")
            for i, im in enumerate(self.layers):
                data[i] = np.asarray(im, dtype="u1")
            self.texarr.write(data.tobytes())
        self.texarr.build_mipmaps()
        self.tex_dirty = False

    # -- mallas
    def mesh(self, key, maker):
        if key not in self.meshes:
            data = maker()
            vbo = self.ctx.buffer(data.tobytes())
            self.meshes[key] = (vbo, len(data))
        return key

    def _vao(self, key, prog, ibuf):
        vbo, _ = self.meshes[key]
        return self.ctx.vertex_array(prog, [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv"),
                                            (ibuf, INST_FMT, *INST_ATTRS)])

    def render(self, instances, cam_eye, cam_target, env, fov=55, t=0.0, shadow_center=None, shadow_extent=22,
               ao=1.0, ao_radius=0.45, dof=0.0, focus=5.0):
        """instances: dict mesh_key -> lista de arrays float32 (INST_FLOATS)."""
        ctx = self.ctx
        self._frame_no = getattr(self, "_frame_no", 0) + 1
        if self.layers and (self.texarr is None or self.tex_dirty):
            self._build_tex()
        view = look_at(cam_eye, cam_target)
        proj = perspective(fov, self.W / self.H, 0.08, 400)
        vp = proj @ view
        sun = np.asarray(env["sun_dir"], float); sun /= np.linalg.norm(sun)
        c = np.asarray(shadow_center if shadow_center is not None else cam_target, float)
        e = shadow_extent
        lview = look_at(c + sun * 60, c, up=(0, 1, 0) if abs(sun[1]) < 0.99 else (0, 0, 1))
        e = shadow_extent
        lvp = ortho(-e, e, -e, e, 1, 140) @ lview

        # recorte: frustum para la cámara, distancia para las sombras
        planes = np.stack([vp[3] + vp[0], vp[3] - vp[0], vp[3] + vp[1], vp[3] - vp[1], vp[3] + vp[2], vp[3] - vp[2]])
        planes /= np.linalg.norm(planes[:, :3], axis=1, keepdims=True)
        bufs, sbufs = [], []
        for key, rows in instances.items():
            if not rows: continue
            arr = np.stack(rows) if isinstance(rows, list) else rows
            ctr = arr[:, 12:15]
            sc3 = np.linalg.norm(arr[:, 0:3], axis=1)  # escala extra en la matriz
            rad = np.linalg.norm(arr[:, 30:33], axis=1) * np.maximum(sc3 / np.maximum(arr[:, 33], 1e-6), 1.0) * 1.3 + 0.1
            vis = np.all(ctr @ planes[:, :3].T + planes[:, 3] > -rad[:, None], axis=1)
            dsh = (np.linalg.norm((ctr - c)[:, [0, 2]], axis=1) - rad < e * 1.45) & (arr[:, 39] < 0.5)
            if vis.any():
                a = np.ascontiguousarray(arr[vis].astype("f4")); bufs.append((key, ctx.buffer(a.tobytes()), len(a)))
            if dsh.any():
                a = np.ascontiguousarray(arr[dsh].astype("f4")); sbufs.append((key, ctx.buffer(a.tobytes()), len(a)))

        def put(prog, name, v):
            if name in prog:
                if isinstance(v, np.ndarray) and v.shape == (4, 4):
                    prog[name].write(v.T.astype("f4").tobytes())
                else:
                    prog[name].value = v

        # sombras
        self.shadow_fbo.use(); self.shadow_fbo.clear(depth=1.0)
        ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.CULL_FACE)
        put(self.sprog, "u_vp", lvp); put(self.sprog, "u_lvp", lvp)
        vaos = []
        for key, ib, n in sbufs:
            v = self._vao(key, self.sprog, ib); v.render(instances=n); vaos.append(v)
        # escena
        self.msaa.use(); self.msaa.clear(0, 0, 0, 1, depth=1.0)
        ctx.disable(moderngl.DEPTH_TEST)
        put(self.sky, "u_inv", np.linalg.inv(vp)); put(self.sky, "u_top", tuple(env["sky_top"]))
        put(self.sky, "u_hor", tuple(env["sky_hor"])); put(self.sky, "u_cloud", tuple(env["cloud"]))
        put(self.sky, "u_t", float(t)); put(self.sky, "u_night", float(env.get("night", 0)))
        put(self.sky, "u_sun", tuple(float(x) for x in sun)); put(self.sky, "u_suncol", tuple(env["sun_col"]))
        cine = int(env.get("cine", 0)) if getattr(self, "env_tex", None) is not None else 0
        if getattr(self, "env_tex", None) is None and getattr(self, "_env_vacio", None) is None:
            # sin cielo HDRI: textura vacía propia, para que u_env no comparta unidad con otros samplers
            self._env_vacio = self.ctx.texture((1, 1), 3, np.zeros(3, "f4").tobytes(), dtype="f4")
        for prog in (self.sky, self.prog):
            put(prog, "u_cine", cine); put(prog, "u_exp", float(env.get("exposicion", 1.0)))
            put(prog, "u_giro", float(getattr(self, "env_giro", 0.0))); put(prog, "u_tt", float(t))
            (self.env_tex if getattr(self, "env_tex", None) is not None else self._env_vacio).use(location=4)
            put(prog, "u_env", 4)
        if cine and "u_sh" in self.prog: self.prog["u_sh"].write(self.env_sh.tobytes())
        luces = list(env.get("luces", []))
        if len(luces) > 16:                    # las 16 más cercanas a la cámara
            ce = np.asarray(cam_target, float)
            luces = sorted(luces, key=lambda l: np.linalg.norm(np.asarray(l[0], float) - ce))[:16]
        put(self.prog, "u_rim", tuple(env.get("rim", (0.0, 0.0, 0.0))))
        put(self.prog, "u_npl", len(luces))
        if luces and "u_plp" in self.prog:
            pad = luces + [((0, -99, 0), (0, 0, 0), 1.0)] * (16 - len(luces))
            self.prog["u_plp"].write(np.array([l[0] for l in pad], "f4").tobytes())
            self.prog["u_plc"].write(np.array([l[1] for l in pad], "f4").tobytes())
            self.prog["u_plr"].write(np.array([l[2] for l in pad], "f4").tobytes())
        self.sky_vao.render()
        ctx.enable(moderngl.DEPTH_TEST)
        p = self.prog
        put(p, "u_vp", vp); put(p, "u_lvp", lvp); put(p, "u_lvp2", lvp)
        put(p, "u_sun", tuple(sun)); put(p, "u_suncol", tuple(env["sun_col"]))
        put(p, "u_sky", tuple(env["amb_sky"])); put(p, "u_gnd", tuple(env["amb_gnd"]))
        put(p, "u_fog", tuple(env["sky_hor"])); put(p, "u_fogd", float(env.get("fog", 0.012)))
        put(p, "u_cam", tuple(float(x) for x in cam_eye)); put(p, "u_night", float(env.get("night", 0)))
        put(p, "u_texel", 1.0 / self.shadow_size); put(p, "u_fill", float(env.get("fill", 0.22)))
        self.shadow_tex.use(location=1); put(p, "u_shadow", 1)
        if self.texarr is not None:
            self.texarr.use(location=0); put(p, "u_tex", 0)
        for key, ib, n in bufs:
            v = self._vao(key, p, ib); v.render(instances=n); vaos.append(v)
        ctx.copy_framebuffer(self.resolve, self.msaa)
        # profundidad (media resolución) para SSAO y desenfoque
        need_post = ao > 0 or dof > 0
        if need_post:
            self.depth_fbo.use(); self.depth_fbo.clear(depth=1.0)
            ctx.enable(moderngl.DEPTH_TEST)
            put(self.sprog, "u_vp", vp); put(self.sprog, "u_lvp", lvp)
            for key, ib, n in bufs:
                v = self._vao(key, self.sprog, ib); v.render(instances=n); vaos.append(v)
            ctx.disable(moderngl.DEPTH_TEST)
            self.post_fbo.use()
            q = self.post
            self.color_tex.use(location=2); put(q, "u_color", 2)
            self.depth_tex.use(location=3); put(q, "u_depth", 3)
            put(q, "u_texel", (1.0 / self.dsize[0], 1.0 / self.dsize[1])); put(q, "u_res", (float(self.W), float(self.H)))
            put(q, "u_near", 0.08); put(q, "u_far", 400.0)
            put(q, "u_tanh", math.tan(math.radians(fov) / 2)); put(q, "u_aspect", self.W / self.H)
            put(q, "u_ao", float(ao)); put(q, "u_aor", float(ao_radius))
            put(q, "u_focus", float(focus)); put(q, "u_dof", float(dof) * self.W / 1080)
            self.post_vao.render()
            data = self.post_fbo.read(components=3)
            self._zbuf = None; self._zinfo = (self.depth_tex, self.dsize)
        else:
            data = self.resolve.read(components=3)
        for v in vaos: v.release()
        for _, ib, _ in bufs + sbufs: ib.release()
        img = Image.frombytes("RGB", (self.W, self.H), data).transpose(Image.FLIP_TOP_BOTTOM)
        return img, vp

    def profundidad(self):
        """Profundidad lineal (distancia a lo largo del eje de la cámara) del último render, (alto, ancho) a media
        resolución, con la fila 0 arriba. Solo existe si el render usó ao o dof. Sirve para tapar los palitos 2D."""
        if getattr(self, "_zbuf", None) is None:
            if getattr(self, "_zinfo", None) is None: return None
            tex, (dw, dh) = self._zinfo
            d = np.frombuffer(tex.read(), dtype="f4").reshape(dh, dw)[::-1]
            n, f = 0.08, 400.0
            self._zbuf = (2 * n * f / (f + n - (d * 2 - 1) * (f - n))).astype("f4")
        return self._zbuf

def inst(M, col, col2=None, pat="none", pp=(0, 0, 0), tex=-1, emis=0.0, edge=0.0, texemis=0.0,
         half=(0.5, 0.5, 0.5), scl=(1, 1, 1), spec=0.25, shin=40.0, rim=1.0, sombra=True):
    col = hexcol(col); col2 = hexcol(col2) if col2 is not None else tuple(v * 0.7 for v in col)
    pid = PATTERNS[pat] if isinstance(pat, str) else pat
    row = np.empty(INST_FLOATS, "f4")
    row[0:16] = M.T.reshape(-1)
    row[16:19] = col; row[19:22] = col2
    row[22:26] = (pid, *pp)
    row[26:30] = (tex, emis, edge, texemis)
    row[30:33] = half; row[33:36] = scl
    row[36:40] = (spec, shin, rim, 0.0 if sombra else 1.0)        # sombra=False: no proyecta sombra (techos)
    return row
