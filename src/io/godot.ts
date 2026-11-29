// Archivos de texto de Godot 4 (formato 3 de .tscn/.tres) para abrir directamente en el motor lo que se exporta:
// - SpriteFrames (.tres) con una animación por etiqueta, y una escena con un AnimatedSprite2D que la reproduce.
// - Una escena con un TileMap (TileSet + capas) a partir del editor de mapas de tiles.
// Las imágenes se enlazan con rutas relativas (mismo directorio), así que basta con copiar la carpeta al proyecto.

/** Texto entre comillas como lo escribe Godot. */
const str = (s: string) => '"' + s.replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\n/g, '\\n') + '"';
/** Nombre de nodo válido (Godot no admite . : @ / " % en los nombres). */
export const nodeName = (s: string) => s.replace(/[.:@/"%]/g, '_').trim() || 'Nodo';
const num = (v: number) => (Number.isInteger(v) ? v.toFixed(1) : String(+v.toFixed(4)));

export type GdFrame = { x: number; y: number; w: number; h: number; delay: number };
export type GdAnim = { name: string; from: number; to: number; loop: boolean };

/** SpriteFrames: la velocidad de cada animación sale del retardo más común; los fotogramas más largos o cortos llevan su duración relativa. */
export function spriteFramesTres(image: string, frames: GdFrame[], anims: GdAnim[]): string {
  const subs = frames.map((f, i) => `[sub_resource type="AtlasTexture" id="AtlasTexture_${i}"]\natlas = ExtResource("1_img")\nregion = Rect2(${f.x}, ${f.y}, ${f.w}, ${f.h})\n`);
  const list = (anims.length ? anims : [{ name: 'default', from: 0, to: frames.length - 1, loop: true }]).map(a => {
    const idx = []; for (let i = Math.max(0, a.from); i <= Math.min(frames.length - 1, a.to); i++) idx.push(i);
    const counts = new Map<number, number>(); idx.forEach(i => counts.set(frames[i].delay, (counts.get(frames[i].delay) ?? 0) + 1));
    const base = [...counts.entries()].sort((p, q) => q[1] - p[1] || p[0] - q[0])[0]?.[0] || 100;
    const fr = idx.map(i => `{\n"duration": ${num(Math.max(0.01, frames[i].delay / base))},\n"texture": SubResource("AtlasTexture_${i}")\n}`).join(', ');
    return `{\n"frames": [${fr}],\n"loop": ${a.loop},\n"name": &${str(a.name)},\n"speed": ${num(1000 / base)}\n}`;
  });
  return `[gd_resource type="SpriteFrames" load_steps=${frames.length + 2} format=3]\n\n[ext_resource type="Texture2D" path=${str(image)} id="1_img"]\n\n${subs.join('\n')}\n[resource]\nanimations = [${list.join(', ')}]\n`;
}

/** Escena con un AnimatedSprite2D que usa el SpriteFrames y empieza a reproducir la primera animación. Con pivote (los pies,
 *  por ejemplo), el origen del nodo queda en ese punto: el sprite se coloca y gira desde ahí. */
export function spriteSceneTscn(name: string, tres: string, firstAnim: string, pixel: boolean, pivot?: { x: number; y: number }): string {
  const piv = pivot ? `centered = false\noffset = Vector2(${num(-pivot.x)}, ${num(-pivot.y)})\n` : '';
  return `[gd_scene load_steps=2 format=3]\n\n[ext_resource type="SpriteFrames" path=${str(tres)} id="1_sf"]\n\n[node name=${str(nodeName(name))} type="AnimatedSprite2D"]\n${pixel ? 'texture_filter = 1\n' : ''}sprite_frames = ExtResource("1_sf")\nanimation = &${str(firstAnim)}\nautoplay = ${str(firstAnim)}\n${piv}`;
}

export type GdMap = { cols: number; rows: number; tile: number; tsCols: number; /** tiles que hay en la imagen */ count: number; layers: { name: string; data: number[]; visible?: boolean; /** volteo de cada casilla: 1 horizontal, 2 vertical, 4 diagonal (como Tiled) */ flip?: number[] }[] };

/** Celdas de una capa en el formato 2 del TileMap: (y << 16 | x), (origen | columna << 16), (fila | alternativa << 16).
 *  Los volteos van en la alternativa con las marcas de Godot 4.2+ (4096 horizontal, 8192 vertical, 16384 trasponer). */
export function tileData(m: GdMap, li: number): number[] {
  const out: number[] = [], data = m.layers[li].data;
  for (let y = 0; y < m.rows; y++) for (let x = 0; x < m.cols; x++) {
    const id = data[y * m.cols + x]; if (id == null || id < 0 || id >= m.count) continue;
    const f = m.layers[li].flip?.[y * m.cols + x] ?? 0, alt = (f & 1 ? 4096 : 0) | (f & 2 ? 8192 : 0) | (f & 4 ? 16384 : 0);
    out.push(((y << 16) | (x & 0xffff)) | 0, (0 | ((id % m.tsCols) << 16)) | 0, Math.floor(id / m.tsCols) | (alt << 16));
  }
  return out;
}

/** Escena de Godot con el mapa: TileSet (un atlas con los tiles usados) y una capa del TileMap por cada capa del mapa. */
export function tileMapTscn(name: string, image: string, m: GdMap, pixel: boolean): string {
  const used = new Set<number>(); m.layers.forEach(l => l.data.forEach(id => { if (id >= 0 && id < m.count) used.add(id); }));
  const tiles = [...used].sort((a, b) => a - b).map(id => `${id % m.tsCols}:${Math.floor(id / m.tsCols)}/0 = 0`).join('\n');
  const layers = m.layers.map((l, i) => `layer_${i}/name = ${str(l.name)}\n${l.visible === false ? `layer_${i}/enabled = false\n` : ''}layer_${i}/tile_data = PackedInt32Array(${tileData(m, i).join(', ')})`).join('\n');
  return `[gd_scene load_steps=4 format=3]\n\n[ext_resource type="Texture2D" path=${str(image)} id="1_ts"]\n\n` +
    `[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_1"]\ntexture = ExtResource("1_ts")\ntexture_region_size = Vector2i(${m.tile}, ${m.tile})\n${tiles}${tiles ? '\n' : ''}\n` +
    `[sub_resource type="TileSet" id="TileSet_1"]\ntile_size = Vector2i(${m.tile}, ${m.tile})\nsources/0 = SubResource("TileSetAtlasSource_1")\n\n` +
    `[node name=${str(nodeName(name))} type="TileMap"]\n${pixel ? 'texture_filter = 1\n' : ''}tile_set = SubResource("TileSet_1")\nformat = 2\n${layers}\n`;
}
