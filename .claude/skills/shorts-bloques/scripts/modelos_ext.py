"""Modelos 3D externos gratuitos (CC0) con sus texturas reales.

- Poly Haven (polyhaven.com, CC0): rocas escaneadas, plantas y objetos. Se descargan en glTF 1k
  a una caché local (~/.cache/shorts-bloques/polyhaven) la primera vez.
- Quaternius (quaternius.com, CC0): packs low-poly; se cargan desde una carpeta local con los
  archivos del pack (OBJ/FBX/glTF) con cargar_archivo().

Uso:
    from modelos_ext import poner
    poner(R, out, "rock_07", T(x, y, z) @ Ry(a) @ S(s, s, s))
"""
import io, json, os, urllib.request
import numpy as np
from PIL import Image

CACHE = os.path.expanduser(os.environ.get("SHORTS_CACHE", "~/.cache/shorts-bloques"))
_MESH = {}

def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "shorts-bloques/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

def descargar_polyhaven(aid, res="1k"):
    """Descarga (una vez) el glTF de un modelo de Poly Haven y devuelve la ruta local del .gltf."""
    d = os.path.join(CACHE, "polyhaven", aid)
    meta = os.path.join(d, "files.json")
    if not os.path.exists(meta):
        os.makedirs(d, exist_ok=True)
        info = json.loads(_get(f"https://api.polyhaven.com/files/{aid}"))
        g = info["gltf"][res]["gltf"]
        for rel, inc in g["include"].items():
            p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            if not os.path.exists(p):
                open(p, "wb").write(_get(inc["url"]))
        open(os.path.join(d, os.path.basename(g["url"])), "wb").write(_get(g["url"]))
        json.dump(dict(gltf=os.path.basename(g["url"])), open(meta, "w"))
    return os.path.join(d, json.load(open(meta))["gltf"])

def cargar_archivo(path, suave=None, max_tris=None):
    """Carga un glTF/GLB/OBJ/FBX con trimesh. Devuelve [(malla (N,8) float32, textura PIL o None, color)]
    en metros, con la base en y=0 y centrada en x/z."""
    import trimesh
    sc = trimesh.load(path, force="scene", group_material=True, process=False) if path.endswith(".obj") \
        else trimesh.load(path, force="scene")
    parts = []
    for name, g in sc.geometry.items():
        for node in sc.graph.geometry_nodes.get(name, []):
            M, _ = sc.graph.get(node)
            m = g.copy(); m.apply_transform(M); parts.append(m)
    allv = np.concatenate([p.vertices for p in parts])
    mn, mx = allv.min(0), allv.max(0)
    off = np.array([-(mn[0] + mx[0]) / 2, -mn[1], -(mn[2] + mx[2]) / 2])
    out = []
    for m in parts:
        m.apply_translation(off)
        F = m.faces
        if max_tris and len(F) > max_tris:
            F = F[np.random.default_rng(0).choice(len(F), max_tris, replace=False)]
        V = m.vertices[F].reshape(-1, 3)
        if suave is None: suave = not path.endswith(".obj")      # low-poly: caras planas
        N = m.vertex_normals[F].reshape(-1, 3) if suave else np.repeat(m.face_normals[:len(F)] if len(F) == len(m.faces)
                                                                       else trimesh.triangles.normals(m.vertices[F])[0], 3, 0)
        uv = np.zeros((len(V), 2))
        tex = None; col = (0.7, 0.7, 0.7)
        vis = m.visual
        if hasattr(vis, "uv") and vis.uv is not None and len(vis.uv) == len(m.vertices):
            uv = vis.uv[F].reshape(-1, 2)
            mat = getattr(vis, "material", None)
            img = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None)
            if img is not None: tex = img.convert("RGB")
            bc = getattr(mat, "baseColorFactor", None)
            if bc is not None: col = tuple(np.asarray(bc[:3], float) / (255.0 if np.max(bc) > 1 else 1.0))
        mat = getattr(vis, "material", None)
        if tex is None and mat is not None:
            dif = getattr(mat, "diffuse", None)
            if dif is None: dif = getattr(mat, "baseColorFactor", None)
            if dif is not None:
                dif = np.asarray(dif[:3], float); dif = dif / 255.0 if dif.max() > 1 else dif
                if path.endswith(".obj"):      # los .mtl de Blender guardan color lineal: a sRGB suave y más saturado
                    dif = dif ** (1 / 1.7); g = dif.mean()
                    casi_gris = (dif.max() - dif.min()) / max(dif.max(), 1e-3) < 0.3     # nieve y roca: casi neutros
                    dif = g + (dif - g) * (0.35 if casi_gris else 1.45)
                    if casi_gris and g > 0.55: dif = dif * 1.12                         # nieve más blanca
                col = tuple(np.clip(dif, 0, 1))
        if tex is None and mat is None and hasattr(vis, "main_color"):
            col = tuple(np.asarray(vis.main_color[:3]) / 255.0)
        out.append((np.c_[V, N, uv].astype("f4"), tex, col))
    return out

QUAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modelos", "quaternius")

def modelo(aid, **kw):
    """aid: ruta a un archivo, nombre de un modelo de Quaternius incluido (p. ej. "PineTree_2"),
    o id de Poly Haven (p. ej. "rock_07"), que se descarga la primera vez."""
    if aid not in _MESH:
        q = os.path.join(QUAT, aid + ".obj")
        path = aid if os.path.exists(aid) else q if os.path.exists(q) else descargar_polyhaven(aid)
        _MESH[aid] = cargar_archivo(path, **kw)
    return _MESH[aid]

def medidas(aid):
    allv = np.concatenate([p[0][:, :3] for p in modelo(aid)])
    return allv.max(0) - allv.min(0)

def poner(R, out, aid, M, tinte=None, **kw):
    """Coloca el modelo con su textura real. tinte: color que sustituye a la textura (opcional)."""
    from engine import inst
    for i, (arr, tex, col) in enumerate(modelo(aid)):
        key = R.mesh(("ext", aid, i), lambda arr=arr: arr)
        half = (arr[:, :3].max(0) - arr[:, :3].min(0)) / 2
        c = np.asarray(col, float); gris = c.max() - c.min() < 0.12          # el tinte solo cambia las partes grises
        if tex is not None and tinte is None:
            tl = R.layer(("ext", aid, i), lambda tex=tex: tex)
            out[key].append(inst(M, (1, 1, 1), tex=tl, texemis=-1.0, half=half, **kw))
        else:
            out[key].append(inst(M, tinte if (tinte is not None and gris) else col, half=half, **kw))
