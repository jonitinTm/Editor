// Utilidades compartidas por las herramientas que modifican píxeles:
// a qué lienzo se pinta (capa o máscara) y el motor de trazos.

import { app } from '../ui/app';
import { cloneCanvas, ctx2d, makeCanvas, Rect, rectInt, rectIntersect, luminance, borrowCanvas, returnCanvas } from '../core/canvas';
import type { EditorDocument } from '../core/document';
import { Layer, RasterLayer, isRaster, isParametric } from '../core/layers';

export interface PaintTarget {
  layer: Layer;
  isMask: boolean;
  canvas: HTMLCanvasElement;
  /** Máscara rápida: el "lienzo" es la propia selección. */
  quick?: boolean;
  /** La capa tiene la transparencia bloqueada. */
  lockAlpha?: boolean;
}

/** Selección que limita la pintura (no aplica en máscara rápida, donde se pinta la selección misma). */
export function clipMask(t: PaintTarget): HTMLCanvasElement | null { return t.quick ? null : app.doc!.selection.mask; }

/** Convierte una capa de texto en una capa normal de píxeles. */
export function rasterizeLayer(l: RasterLayer): RasterLayer {
  const doc = app.doc!;
  const r = new RasterLayer(l.name, doc.width, doc.height);
  r.canvas = cloneCanvas(l.canvas);
  r.id = l.id; r.visible = l.visible; r.opacity = l.opacity; r.blendMode = l.blendMode; r.locked = l.locked; r.lockPos = l.lockPos; r.lockPixels = l.lockPixels; r.fillOpacity = l.fillOpacity; r.mask = l.mask;
  const parent = l.parent!;
  const i = parent.children.indexOf(l);
  parent.remove(l); parent.add(r, i);
  if (doc.active === l) doc.active = r;
  strays.push({ doc, r, l, step: doc.history.steps[doc.history.index], ver: r.version, tool: app.tool, n: ++strayN, t: performance.now() });
  return r;
}

// Red de seguridad: varias herramientas convierten el texto o la forma en píxeles al EMPEZAR (pincel, títere, mover
// con selección…). Si la operación se cancela (Esc, otra herramienta, un segundo dedo para hacer zoom) no se guarda
// ningún paso y el texto se quedaba convertido sin poder deshacerlo. Aquí se vuelve a poner el texto o la forma original
// si no se ha guardado nada ni se ha pintado nada en la capa desde que se convirtió.
const strays: { doc: EditorDocument; r: RasterLayer; l: RasterLayer; step: unknown; ver: number; tool: unknown; n: number; t: number }[] = [];
let strayN = 0;
/** Marca para revertStrayRasters(…, desde): las ventanas (Licuar…) la toman al abrirse. Cuenta también lo convertido
 *  justo antes de abrirse (la acción que abre la ventana suele convertir la capa y luego mostrarla). */
export function strayMark(lag = 0) { const t = performance.now() - lag - 400; let n = strayN; for (const s of strays) if (s.t >= t) n = Math.min(n, s.n - 1); return n; }
/** `force`: la operación de la herramienta actual se ha cancelado. Si no, solo las de otras herramientas.
 *  `since`: solo las convertidas después de esa marca (al cerrarse una ventana, lo que convirtió ella). */
export function revertStrayRasters(force = false, since = -1) {
  for (let k = strays.length - 1; k >= 0; k--) {
    const s = strays[k], d = s.doc;
    if (s.n <= since) continue;
    const committed = d.history.steps[d.history.index] !== s.step;
    if (committed || !s.r.parent || s.r.version !== s.ver || d.overrides.has(s.r)) { if (committed || !s.r.parent || s.r.version !== s.ver) strays.splice(k, 1); continue; }
    if (!force && s.tool === app.tool) continue; // la herramienta que la convirtió sigue trabajando
    const parent = s.r.parent, i = parent.children.indexOf(s.r);
    parent.remove(s.r); parent.add(s.l, i); s.l.mask = s.r.mask;
    if (d.active === s.r) d.active = s.l;
    strays.splice(k, 1); d.invalidate(); d.changed();
  }
}
app.on('tool', () => revertStrayRasters());

/**
 * Lienzo sobre el que pintar ahora mismo. Muestra un aviso y devuelve null si
 * no se puede (capa bloqueada, grupo, oculta…).
 */
export function getPaintTarget(opts: { allowText?: boolean } = {}): PaintTarget | null {
  const doc = app.doc;
  if (!doc) return null;
  if (doc.quickMask) {
    if (!doc.selection.mask) { doc.selection.selectAll(); }
    return { layer: doc.active ?? doc.root, isMask: true, canvas: doc.selection.mask!, quick: true };
  }
  let layer = doc.active;
  if (!layer) { app.toast('No hay ninguna capa seleccionada', 'warn'); return null; }
  if (layer.isLocked()) { app.toast('La capa está bloqueada', 'warn'); return null; }
  if (!layer.isVisibleInTree()) { app.toast('La capa está oculta', 'warn'); return null; }
  if (doc.editMask && layer.mask) return { layer, isMask: true, canvas: layer.mask.canvas };
  if (layer.lockPixels) { app.toast('Los píxeles de la capa están bloqueados', 'warn'); return null; }
  if (!isRaster(layer)) { app.toast(layer.kind === 'group' ? 'Selecciona una capa de píxeles (no un grupo)' : 'Las capas de ajuste no tienen píxeles: pinta en su máscara', 'warn'); return null; }
  if (isParametric(layer) && !opts.allowText) {
    app.toast(layer.kind === 'text' ? 'Capa de texto rasterizada para poder editarla' : layer.kind === 'smart' ? 'Objeto inteligente rasterizado para poder pintar en él (para conservarlo, edita su contenido con doble clic)' : 'Forma rasterizada para poder editarla');
    layer = rasterizeLayer(layer);
  }
  return { layer, isMask: false, canvas: (layer as RasterLayer).canvas, lockAlpha: layer.lockAlpha };
}

/** Marca el objetivo como modificado (para el historial). */
export function touchTarget(t: PaintTarget) {
  if (t.quick) return;
  if (t.isMask) t.layer.mask!.touch(); else t.layer.touch();
}

/** Sustituye el contenido del objetivo por un lienzo nuevo. Si se sabe que el lienzo nuevo solo difiere del
 *  anterior dentro de `region` (un relleno, un filtro con selección…), el historial guarda solo esa zona. */
/** Rectángulo donde dos lienzos del mismo tamaño se diferencian (null si son iguales). Para herramientas de retoque
 *  cuyo resultado puede salirse un poco de lo pintado (quitar con IA, parche…): así el historial guarda solo eso. */
export function diffBounds(a: HTMLCanvasElement, b: HTMLCanvasElement): Rect | null {
  const W = a.width, H = a.height;
  const A = new Uint32Array(ctx2d(a).getImageData(0, 0, W, H).data.buffer), B = new Uint32Array(ctx2d(b).getImageData(0, 0, W, H).data.buffer);
  let y0 = -1, y1 = -1;
  for (let y = 0; y < H && y0 < 0; y++) for (let i = y * W, e = i + W; i < e; i++) if (A[i] !== B[i]) { y0 = y; break; }
  if (y0 < 0) return null;
  for (let y = H - 1; y >= y0 && y1 < 0; y--) for (let i = y * W, e = i + W; i < e; i++) if (A[i] !== B[i]) { y1 = y; break; }
  let x0 = W, x1 = -1;
  for (let y = y0; y <= y1; y++) { const r = y * W; for (let x = 0; x < x0; x++) if (A[r + x] !== B[r + x]) { x0 = x; break; } for (let x = W - 1; x > x1; x--) if (A[r + x] !== B[r + x]) { x1 = x; break; } }
  return { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 };
}

/** Devuelve la zona cambiada si se conoce (para pasársela a commit y recomponer solo eso). */
export function setTargetCanvas(t: PaintTarget, c: HTMLCanvasElement, region?: Rect | null | 'auto'): Rect | undefined {
  // el lienzo pasa a ser el de la capa: se deja su estado de dibujo como nuevo (modo normal, opacidad 1)
  { const x = ctx2d(c); x.globalCompositeOperation = 'source-over'; x.globalAlpha = 1; x.filter = 'none'; x.setTransform(1, 0, 0, 1, 0, 0); }
  if (t.quick) { app.doc!.selection.setMask(c); t.canvas = app.doc!.selection.mask ?? c; return undefined; }
  const owner = t.isMask ? t.layer.mask! : t.layer instanceof RasterLayer ? t.layer : null, old = owner?.canvas;
  if (region === 'auto') region = old && old !== c && old.width === c.width && old.height === c.height ? diffBounds(old, c) ?? { x: 0, y: 0, w: 0, h: 0 } : null;
  let r: Rect | null = null, before: HTMLCanvasElement | undefined;
  if (region && owner && old && old.width === c.width && old.height === c.height) {
    const x0 = Math.max(0, Math.floor(region.x)), y0 = Math.max(0, Math.floor(region.y)), x1 = Math.min(c.width, Math.ceil(region.x + region.w)), y1 = Math.min(c.height, Math.ceil(region.y + region.h));
    if (x1 > x0 && y1 > y0) { r = { x: x0, y: y0, w: x1 - x0, h: y1 - y0 }; before = makeCanvas(r.w, r.h); ctx2d(before).drawImage(old, -r.x, -r.y); }
    else r = { x: 0, y: 0, w: 0, h: 0 };
  }
  if (t.isMask) t.layer.mask!.canvas = c; else (t.layer as RasterLayer).canvas = c;
  t.canvas = c;
  if (r && owner && r.w > 0) { owner.touchRect(r, before); return r; }
  touchTarget(t);
  return r && r.w === 0 ? r : undefined;
}

/**
 * Cambia el objetivo directamente, sin copiar la capa entera: solo se guardan los píxeles de antes de la zona
 * (para deshacer al instante) y solo se avisa de esa zona. `draw` recibe el contexto ya recortado a la zona y la
 * zona. Sin zona conocida (o en máscara rápida) se hace como siempre: copia, dibujo y cambio de lienzo.
 */
export function editInPlace(t: PaintTarget, region: Rect | null | undefined, draw: (c: CanvasRenderingContext2D, r: Rect) => void): Rect | undefined {
  const owner = t.quick ? null : t.isMask ? t.layer.mask! : t.layer instanceof RasterLayer ? t.layer : null;
  const W = t.canvas.width, H = t.canvas.height;
  const R = region ?? { x: 0, y: 0, w: W, h: H };
  const x0 = Math.max(0, Math.floor(R.x)), y0 = Math.max(0, Math.floor(R.y)), x1 = Math.min(W, Math.ceil(R.x + R.w)), y1 = Math.min(H, Math.ceil(R.y + R.h));
  const r = { x: x0, y: y0, w: Math.max(0, x1 - x0), h: Math.max(0, y1 - y0) };
  if (!owner || owner.canvas !== t.canvas) {
    const out = cloneCanvas(t.canvas), c = ctx2d(out);
    c.save(); c.beginPath(); c.rect(r.x, r.y, r.w, r.h); c.clip(); draw(c, r); c.restore();
    return setTargetCanvas(t, out, region ? r : undefined);
  }
  if (!r.w || !r.h) return r;
  // los píxeles de antes solo sirven si el historial va a guardar un parche (zona menor que media capa)
  let before: HTMLCanvasElement | undefined;
  if (r.w * r.h < W * H * 0.5) { before = makeCanvas(r.w, r.h); ctx2d(before).drawImage(t.canvas, -r.x, -r.y); }
  const c = ctx2d(t.canvas);
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; c.filter = 'none';
  c.beginPath(); c.rect(r.x, r.y, r.w, r.h); c.clip();
  draw(c, r);
  c.restore();
  owner.touchRect(r, before);
  return r;
}

/** Aplica la previsualización temporal al compositor. */
export function setPreview(t: PaintTarget, c: HTMLCanvasElement | null) {
  // sin documento (se cerró el último con la herramienta a medias) no hay vista previa que quitar
  const doc = app.doc; if (!doc) return;
  if (t.quick) { doc.quickPreview = c; return; }
  const ov = doc.overrides.get(t.layer) ?? {};
  if (t.isMask) ov.mask = c ?? undefined; else ov.canvas = c ?? undefined;
  if (!ov.mask && !ov.canvas && !ov.extra && !ov.offset) doc.overrides.delete(t.layer);
  else doc.overrides.set(t.layer, ov);
}

// ---- Puntas de pincel ---------------------------------------------------

/** Puntas ya dibujadas, de la menos a la más usada recientemente; se limita por memoria (píxeles), no por número. */
const tipCache = new Map<string, HTMLCanvasElement>();
let tipPixels = 0;
const TIP_BUDGET = 12_000_000; // ~48 MB
function tipGet(key: string) { const c = tipCache.get(key); if (c) { tipCache.delete(key); tipCache.set(key, c); } return c; }
function tipPut(key: string, c: HTMLCanvasElement) {
  tipCache.set(key, c); tipPixels += c.width * c.height;
  for (const [k, v] of tipCache) { if (tipPixels <= TIP_BUDGET || tipCache.size <= 8) break; tipCache.delete(k); tipPixels -= v.width * v.height; }
}
/** Tamaño de punta redondeado a escalones del 2 % (invisibles): con la presión del lápiz el tamaño cambia en cada
 *  pincelada y, sin esto, había que dibujar una punta nueva (lienzo y degradado) cada vez. */
export function quantSize(s: number) {
  if (s <= 4) return Math.max(0.25, Math.round(s * 4) / 4);
  if (s <= 16) return Math.round(s * 2) / 2;
  const L = Math.log(1.02); return Math.round(Math.exp(Math.round(Math.log(s) / L) * L) * 4) / 4;
}
export function brushTip(size: number, hardness: number, color: string, aliased = false, roundness = 1, angle = 0): HTMLCanvasElement {
  size = aliased ? Math.max(1, Math.round(size)) : quantSize(size);
  if (!aliased && (roundness < 0.999 || (angle % 180) !== 0) && roundness < 0.999) {
    // Punta elíptica: la redonda, aplastada y girada
    const key = `e|${size}|${hardness}|${color}|${roundness}|${angle}`;
    let e = tipGet(key);
    if (e) return e;
    const base = brushTip(size, hardness, color), d = base.width;
    e = makeCanvas(d, d); const c = ctx2d(e);
    c.translate(d / 2, d / 2); c.rotate(-angle * Math.PI / 180); c.scale(1, Math.max(0.01, roundness)); c.drawImage(base, -d / 2, -d / 2);
    tipPut(key, e);
    return e;
  }
  const d = Math.max(1, Math.ceil(size));
  const key = `${d}|${hardness}|${color}|${aliased}|${size}`;
  let c = tipGet(key);
  if (c) return c;
  c = makeCanvas(d + 2, d + 2);
  const ctx = ctx2d(c);
  const r = size / 2, cx = (d + 2) / 2;
  if (aliased) {
    // píxeles duros: se escribe la imagen de una vez (antes era un fillRect por píxel)
    const rr = Math.max(0.5, r), W = d + 2, img = ctx.createImageData(W, W), D = img.data;
    const [cr, cg, cb] = /^#[0-9a-f]{6}$/i.test(color) ? [1, 3, 5].map(i => parseInt(color.slice(i, i + 2), 16)) : [0, 0, 0];
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
      const dx = x + .5 - cx, dy = y + .5 - cx;
      if (d <= 1 ? (x === 1 && y === 1) : dx * dx + dy * dy <= rr * rr) { const i = (y * W + x) * 4; D[i] = cr; D[i + 1] = cg; D[i + 2] = cb; D[i + 3] = 255; }
    }
    ctx.putImageData(img, 0, 0);
  } else if (hardness >= 0.99) {
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(cx, cx, Math.max(0.5, r), 0, Math.PI * 2); ctx.fill();
  } else {
    const g = ctx.createRadialGradient(cx, cx, 0, cx, cx, Math.max(0.5, r));
    const [cr, cg, cb] = [1, 3, 5].map(i => parseInt(color.slice(i, i + 2), 16));
    const steps = 12;
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      const alpha = t <= hardness ? 1 : smooth((1 - t) / (1 - hardness));
      g.addColorStop(t, `rgba(${cr},${cg},${cb},${alpha})`);
    }
    ctx.fillStyle = g; ctx.fillRect(0, 0, d + 2, d + 2);
  }
  tipPut(key, c);
  return c;
}
const smooth = (x: number) => x * x * (3 - 2 * x);

// ---- Motor de trazos ------------------------------------------------------

export type StrokeMode = 'paint' | 'erase' | 'mask';

/**
 * Un trazo pinta "toques" (dabs) en un búfer; la vista previa combina el
 * original con el búfer usando la opacidad del trazo, que así no se acumula
 * al pasar varias veces por el mismo sitio (como en los editores profesionales).
 */
// Lienzo de trabajo del trazo: se reutiliza de un trazo al siguiente (crear uno del tamaño de la imagen en cada
// trazo cuesta mucho con imágenes grandes). Al devolverlo se recuerda qué zona se ensució para limpiar solo esa.
let spareBuf: { c: HTMLCanvasElement; dirty: Rect | null } | null = null;
function borrowBuffer(w: number, h: number): HTMLCanvasElement {
  const sp = spareBuf; spareBuf = null;
  if (sp && sp.c.width === w && sp.c.height === h) {
    const x = ctx2d(sp.c); x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.filter = 'none';
    if (sp.dirty) x.clearRect(sp.dirty.x - 2, sp.dirty.y - 2, sp.dirty.w + 4, sp.dirty.h + 4); else x.clearRect(0, 0, w, h);
    return sp.c;
  }
  return makeCanvas(w, h);
}
function returnBuffer(c: HTMLCanvasElement, dirty: Rect | null) { spareBuf = { c, dirty }; }
/** Dibuja solo la zona `r` de `img` en el mismo sitio. Con un recorte (clip) y la imagen entera, el navegador procesa
 *  igualmente toda la imagen (12 MP en cada fotograma del trazo); así solo trabaja con lo que cambia. */
function drawSub(ctx: CanvasRenderingContext2D, img: HTMLCanvasElement, r: Rect) {
  const x = Math.max(0, Math.floor(r.x)), y = Math.max(0, Math.floor(r.y)), x1 = Math.min(img.width, Math.ceil(r.x + r.w)), y1 = Math.min(img.height, Math.ceil(r.y + r.h));
  if (x1 > x && y1 > y) ctx.drawImage(img, x, y, x1 - x, y1 - y, x, y, x1 - x, y1 - y);
}

// El primer trazo sobre una foto grande se paraba un momento (≈0,4 s en un móvil medio con 12 MP): el navegador crea
// y prepara por primera vez los lienzos de trabajo del tamaño de la foto. Con una herramienta de pintar elegida, se
// preparan antes, en un momento libre, para que el primer trazo salga tan fluido como los demás.
let warmTimer = 0;
function prewarm() {
  clearTimeout(warmTimer);
  warmTimer = window.setTimeout(() => {
    const d = app.doc, t = app.tool; if (!d || !t || typeof app.opt('size', t.id) !== 'number') return;
    const go = () => {
      if (app.doc !== d || (spareBuf && spareBuf.c.width === d.width && spareBuf.c.height === d.height)) return;
      const c = makeCanvas(d.width, d.height), x = ctx2d(c); x.fillRect(0, 0, 1, 1); x.clearRect(0, 0, 1, 1);
      spareBuf = { c, dirty: null };
      const tmp = borrowCanvas(d.width, d.height); ctx2d(tmp).fillRect(0, 0, 1, 1); returnCanvas(tmp);
    };
    const ric = (window as any).requestIdleCallback as ((f: () => void, o?: { timeout: number }) => number) | undefined;
    if (ric) ric(go, { timeout: 800 }); else go();
  }, 250);
}
app.on('tool', prewarm); app.on('docs', prewarm);

export class Stroke {
  buffer: HTMLCanvasElement;
  original: HTMLCanvasElement;
  /** Capa resultante; en modo rápido solo se crea al terminar (ver ensurePreview). */
  preview!: HTMLCanvasElement;
  /** Modo rápido: pintura normal; el búfer se dibuja encima de la capa sin copiarla. */
  private fast: boolean;
  dirty: Rect | null = null;
  bounds: Rect | null = null;
  /** Retoque del trazo entero al terminar (p. ej. bordes húmedos). */
  post?: (buffer: HTMLCanvasElement, bounds: Rect) => void;
  private last: { x: number; y: number; p: number } | null = null;
  private residue = 0;
  private sel: HTMLCanvasElement | null;
  private tmp: HTMLCanvasElement | null = null;
  constructor(
    public target: PaintTarget,
    public mode: StrokeMode,
    public opacity: number,
    /** Valor de gris (0-1) al pintar en máscaras. */
    public maskValue = 1,
    /** Modo de fusión de la pintura (Multiplicar, Color…); «source-over» = normal. */
    public blend: GlobalCompositeOperation = 'source-over',
  ) {
    const w = target.canvas.width, h = target.canvas.height;
    this.buffer = borrowBuffer(w, h);
    // El lienzo de la capa no se modifica durante el trazo (se pinta sobre la vista previa), así que no hace falta copiarlo
    this.original = target.canvas;
    this.sel = clipMask(target);
    // modo rápido (pintar normal y borrar): el búfer se aplica al vuelo al componer, sin copiar la capa en cada fotograma
    this.fast = (mode === 'paint' || mode === 'erase') && !target.lockAlpha && !target.quick && !target.isMask && blend === 'source-over';
    if (this.fast) {
      const doc = app.doc!, ov = doc.overrides.get(target.layer) ?? {}, erase = mode === 'erase';
      ov.extra = ctx => { ctx.save(); ctx.globalAlpha = this.opacity; if (erase) ctx.globalCompositeOperation = 'destination-out'; ctx.drawImage(this.sel ? this.tmp! : this.buffer, 0, 0); ctx.restore(); };
      doc.overrides.set(target.layer, ov);
    } else {
      this.preview = cloneCanvas(target.canvas);
      setPreview(target, this.preview);
    }
  }
  /** Limita todo el trazo con una máscara más (p. ej. la textura del pincel), además de la selección. */
  addMask(m: HTMLCanvasElement) {
    if (this.sel) { const c = cloneCanvas(this.sel), x = ctx2d(c); x.globalCompositeOperation = 'destination-in'; x.drawImage(m, 0, 0); this.sel = c; } else this.sel = m;
  }
  private clearExtra() {
    const doc = app.doc!, ov = doc.overrides.get(this.target.layer);
    if (!ov) return;
    delete ov.extra;
    if (!ov.mask && !ov.canvas && !ov.offset) doc.overrides.delete(this.target.layer);
  }
  /** Crea la capa resultante (si aún no existe) y deja de usar el modo rápido. */
  ensurePreview() {
    if (!this.fast) return;
    this.clearExtra(); this.fast = false;
    this.preview = cloneCanvas(this.original);
    if (this.bounds) this.composeInto(this.preview, this.bounds);
    setPreview(this.target, this.preview);
  }

  /** Recorre el segmento desde el último punto colocando toques cada `spacing` píxeles. */
  lineTo(x: number, y: number, pressure: number, spacing: number, dab: (x: number, y: number, p: number) => Rect) {
    if (!this.last) {
      this.addDirty(dab(x, y, pressure));
      this.last = { x, y, p: pressure };
      return;
    }
    const l = this.last;
    const dist = Math.hypot(x - l.x, y - l.y);
    let t = spacing - this.residue;
    while (t <= dist) {
      const k = t / dist;
      this.addDirty(dab(l.x + (x - l.x) * k, l.y + (y - l.y) * k, l.p + (pressure - l.p) * k));
      t += spacing;
    }
    this.residue = dist - (t - spacing);
    this.last = { x, y, p: pressure };
  }

  private addDirty(r: Rect | null) {
    if (!r) return; // el toque cayó fuera del lienzo
    const ri = rectInt(r);
    const d = this.dirty;
    this.dirty = d ? { x: Math.min(d.x, ri.x), y: Math.min(d.y, ri.y), w: Math.max(d.x + d.w, ri.x + ri.w) - Math.min(d.x, ri.x), h: Math.max(d.y + d.h, ri.y + ri.h) - Math.min(d.y, ri.y) } : ri;
  }

  /** Actualiza la vista previa en la zona modificada desde la última vez. */
  update() {
    const d0 = this.dirty;
    if (!d0) return;
    this.dirty = null;
    const r = rectIntersect(d0, { x: 0, y: 0, w: this.buffer.width, h: this.buffer.height });
    if (!r) return;
    const b = this.bounds;
    this.bounds = b ? { x: Math.min(b.x, r.x), y: Math.min(b.y, r.y), w: Math.max(b.x + b.w, r.x + r.w) - Math.min(b.x, r.x), h: Math.max(b.y + b.h, r.y + r.h) - Math.min(b.y, r.y) } : r;
    if (this.fast) { if (this.sel) this.clipToSelection(r); }
    else this.composeInto(this.preview, r);
    app.doc!.invalidate(r);
  }
  /** Búfer recortado por la selección, en la zona r. */
  private clipToSelection(r: Rect) {
    this.tmp ??= makeCanvas(this.buffer.width, this.buffer.height);
    const t = ctx2d(this.tmp);
    t.save(); t.beginPath(); t.rect(r.x, r.y, r.w, r.h); t.clip();
    t.globalCompositeOperation = 'copy'; t.drawImage(this.buffer, 0, 0);
    t.globalCompositeOperation = 'destination-in'; t.drawImage(this.sel!, 0, 0);
    t.restore();
  }

  private composeInto(dest: HTMLCanvasElement, r: Rect) {
    const ctx = ctx2d(dest);
    ctx.save();
    ctx.beginPath(); ctx.rect(r.x, r.y, r.w, r.h); ctx.clip();
    // sobre la propia capa (al terminar el trazo) ya está lo de debajo; en la vista previa hay que copiarlo
    if (dest !== this.original) { ctx.globalCompositeOperation = 'copy'; drawSub(ctx, this.original, r); }
    // Búfer recortado por la selección
    let src = this.buffer;
    if (this.sel) { this.clipToSelection(r); src = this.tmp!; }
    ctx.globalAlpha = this.opacity;
    if (this.mode === 'paint') {
      if (this.blend !== 'source-over' && !this.target.isMask && !this.target.quick) {
        // con modo de fusión: la pintura se mezcla con lo que ya hay (solo en la zona que cambia)
        const rx = Math.floor(r.x), ry = Math.floor(r.y), rw = Math.ceil(r.w) + 1, rh = Math.ceil(r.h) + 1;
        const k = makeCanvas(rw, rh), kx = ctx2d(k);
        kx.drawImage(this.original, -rx, -ry); kx.globalAlpha = this.opacity; kx.globalCompositeOperation = this.blend; kx.drawImage(src, -rx, -ry);
        if (this.target.lockAlpha) { kx.globalAlpha = 1; kx.globalCompositeOperation = 'destination-in'; kx.drawImage(this.original, -rx, -ry); }
        ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'copy'; ctx.drawImage(k, rx, ry);
      } else { ctx.globalCompositeOperation = this.target.lockAlpha ? 'source-atop' : 'source-over'; drawSub(ctx, src, r); }
    } else if (this.mode === 'erase') {
      ctx.globalCompositeOperation = 'destination-out'; drawSub(ctx, src, r);
    } else {
      ctx.globalCompositeOperation = 'destination-out'; drawSub(ctx, src, r);
      ctx.globalAlpha = this.opacity * this.maskValue;
      ctx.globalCompositeOperation = 'lighter'; drawSub(ctx, src, r);
    }
    ctx.restore();
  }

  /** Termina el trazo y devuelve true si cambió algo. */
  finish(): boolean {
    this.update();
    if (this.post && this.bounds) {
      this.post(this.buffer, this.bounds);
      if (this.sel) { const t = this.tmp ?? (this.tmp = makeCanvas(this.buffer.width, this.buffer.height)), x = ctx2d(t); x.clearRect(0, 0, t.width, t.height); x.drawImage(this.buffer, 0, 0); x.globalCompositeOperation = 'destination-in'; x.drawImage(this.sel, 0, 0); x.globalCompositeOperation = 'source-over'; }
      if (this.fast) { this.clearExtra(); this.fast = false; }
      this.preview = cloneCanvas(this.original);
      this.composeInto(this.preview, this.bounds);
    } else if (!this.target.quick) {
      const wasFast = this.fast;
      if (wasFast) { this.clearExtra(); this.fast = false; }
      if (!this.bounds) { setPreview(this.target, null); app.doc!.invalidate(); returnBuffer(this.buffer, null); return false; }
      // pintura normal: se aplica directamente sobre la capa, solo en la zona del trazo (sin copiar la capa
      // entera; el historial ya guarda su propia copia del estado anterior)
      // solo cambia la zona del trazo: el historial guardará solo ese parche (y lo que había antes, para deshacer)
      // (también en máscaras, con «bloquear transparencia» y con modos de fusión)
      const tl = this.target.isMask ? (this.target.layer.mask && this.target.layer.mask.canvas === this.original ? this.target.layer.mask : null)
        : this.target.layer instanceof RasterLayer && this.target.layer.canvas === this.original ? this.target.layer : null;
      let before: HTMLCanvasElement | undefined;
      if (tl) { const b = this.bounds; before = makeCanvas(b.w, b.h); ctx2d(before).drawImage(this.original, -b.x, -b.y); }
      if (wasFast) this.applyInPlace(this.bounds); else this.composeInto(this.original, this.bounds);
      setPreview(this.target, null);
      if (tl) tl.touchRect(this.bounds, before); else touchTarget(this.target);
      app.doc!.invalidate(this.bounds);
      returnBuffer(this.buffer, this.bounds);
      return true;
    }
    setPreview(this.target, null);
    returnBuffer(this.buffer, this.bounds);
    if (!this.bounds) return false;
    setTargetCanvas(this.target, this.preview);
    app.doc!.invalidate(this.bounds);
    return true;
  }
  private applyInPlace(r: Rect) {
    let src = this.buffer;
    if (this.sel) { this.clipToSelection(r); src = this.tmp!; }
    const ctx = ctx2d(this.original);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.beginPath(); ctx.rect(r.x, r.y, r.w, r.h); ctx.clip();
    ctx.globalAlpha = this.opacity; ctx.globalCompositeOperation = this.mode === 'erase' ? 'destination-out' : 'source-over';
    drawSub(ctx, src, r);
    ctx.restore();
  }
  cancel() {
    if (this.fast) this.clearExtra();
    setPreview(this.target, null);
    app.doc!.invalidate();
    returnBuffer(this.buffer, null);
  }
}

/** Color con el que pinta el pincel según el objetivo (en máscaras, gris). */
export function strokeSetup(t: PaintTarget, erase: boolean): { mode: StrokeMode; color: string; maskValue: number } {
  if (t.isMask) {
    const col = erase ? app.bg : app.fg;
    return { mode: 'mask', color: '#ffffff', maskValue: luminance(col) };
  }
  // Con la transparencia bloqueada, el borrador pinta con el color de fondo
  if (erase && t.lockAlpha) return { mode: 'paint', color: app.bg, maskValue: 1 };
  return { mode: erase ? 'erase' : 'paint', color: app.fg, maskValue: 1 };
}
