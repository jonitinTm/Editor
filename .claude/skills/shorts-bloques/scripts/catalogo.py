"""Hoja de contacto de la biblioteca de modelos: una miniatura por modelo con su nombre.

    python3 scripts/catalogo.py props salida.jpg        # objetos procedurales (props.py)
    python3 scripts/catalogo.py quaternius salida.jpg   # pack de naturaleza CC0 incluido
    python3 scripts/catalogo.py polyhaven salida.jpg ID1 ID2 ...
"""
import os, sys
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, T, Ry, S
from world import ENVS, cube
from reel_ritmo import _font

def main():
    tipo, salida = sys.argv[1], sys.argv[2]
    if tipo == "props" or tipo.startswith("esculpidos"):
        import props as P
        nombres = P.CATALOGO[tipo] if tipo.startswith("esculpidos") else P.TODOS
        def poner(R, out, n, M): P.poner_obj(R, out, n, M)
        def med(n): a, b = P.medidas(n); return b - a, (a + b) / 2
    else:
        import modelos_ext as X
        if tipo == "quaternius":
            nombres = sorted(f[:-4] for f in os.listdir(X.QUAT) if f.endswith(".obj"))
        else:
            nombres = sys.argv[3:]
        def poner(R, out, n, M): X.poner(R, out, n, M)
        def med(n):
            v = np.concatenate([p[0][:, :3] for p in X.modelo(n)]); a, b = v.min(0), v.max(0); return b - a, (a + b) / 2
    cel = 320; cols = 8
    R = Renderer(cel, cel, samples=4, shadow_size=1024)
    env = dict(ENVS["tarde"]); env.update(fog=0.0, sun_dir=(0.55, 0.7, 0.6), fill=0.35)
    filas = (len(nombres) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * cel, filas * cel), (30, 30, 36)); d = ImageDraw.Draw(hoja); f = _font(22)
    for i, n in enumerate(nombres):
        out = defaultdict(list)
        cube(R, out, T(0, -0.05, 0), (40, 0.1, 40), "#7fa65a", edge=0)
        try:
            sz, c = med(n); s = 1.6 / max(sz.max(), 1e-3)
            poner(R, out, n, T(-c[0] * s, 0, -c[2] * s) @ Ry(0.5) @ S(s, s, s))
        except Exception as e:
            print("fallo", n, e); continue
        img, _ = R.render(out, np.array([2.0, 1.7, 2.6]), np.array([0, 0.7, 0]), env, fov=40, t=1,
                          shadow_center=np.zeros(3), shadow_extent=3, ao=1)
        x, y = (i % cols) * cel, (i // cols) * cel
        hoja.paste(img.convert("RGB"), (x, y))
        d.text((x + 8, y + cel - 32), n, font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    hoja.save(salida, quality=88); print(salida, len(nombres))

if __name__ == "__main__":
    main()
