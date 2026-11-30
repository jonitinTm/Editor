// Herramientas de diseño vectorial (como en Illustrator):
// - Fusión: pasos intermedios entre dos formas (cambian forma, color, trazo y opacidad poco a poco).
// - Repetir: copias en círculo (radial), en cuadrícula o en espejo.
// El resultado son capas de forma normales (editables con la pluma y exportables como vectores) dentro de un grupo.

import { app } from './app';
import { h, numberSlider } from './dom';
import { showDialog, row } from './dialog';
import { GroupLayer, RasterLayer, ShapeLayer, isRaster, shapeOutline, type Layer, type PathPoint, type PathSink, type ShapeProps } from '../core/layers';
import { ctx2d } from '../core/canvas';
import { arcToBeziers, cssColor } from '../io/pdfvector';
import { selectedLayers } from './ops';

type Sub = { closed: boolean; pts: PathPoint[] };
const P = (x: number, y: number): PathPoint => ({ x, y, ix: x, iy: y, ox: x, oy: y });

/** Graba el contorno de una forma como trazados de la pluma (anclas con tiradores), sin perder las curvas. */
class PointsSink implements PathSink {
  subs: Sub[] = []; private cur: Sub | null = null; private cx = 0; private cy = 0;
  private last() { return this.cur!.pts[this.cur!.pts.length - 1]; }
  moveTo(x: number, y: number) { this.cur = { closed: false, pts: [P(x, y)] }; this.subs.push(this.cur); this.cx = x; this.cy = y; }
  lineTo(x: number, y: number) { if (!this.cur) this.moveTo(this.cx, this.cy); this.cur!.pts.push(P(x, y)); this.cx = x; this.cy = y; }
  bezierCurveTo(a: number, b: number, c: number, d: number, e: number, f: number) {
    if (!this.cur) this.moveTo(this.cx, this.cy);
    const l = this.last(); l.ox = a; l.oy = b; this.cur!.pts.push({ x: e, y: f, ix: c, iy: d, ox: e, oy: f }); this.cx = e; this.cy = f;
  }
  closePath() {
    const s = this.cur; if (!s) return; s.closed = true;
    // si el último punto es el primero, se juntan (el tirador de entrada pasa al primero)
    const a = s.pts[0], z = s.pts[s.pts.length - 1];
    if (s.pts.length > 1 && Math.hypot(a.x - z.x, a.y - z.y) < 1e-6) { a.ix = z.ix; a.iy = z.iy; s.pts.pop(); }
    this.cx = a.x; this.cy = a.y; this.cur = null;
  }
  arcTo(x1: number, y1: number, x2: number, y2: number, r: number) {
    const ax = this.cx - x1, ay = this.cy - y1, bx = x2 - x1, by = y2 - y1, la = Math.hypot(ax, ay), lb = Math.hypot(bx, by), cross = ax * by - ay * bx;
    if (!(r > 0) || !la || !lb || Math.abs(cross) < 1e-9) { this.lineTo(x1, y1); return; }
    const ang = Math.acos(Math.max(-1, Math.min(1, (ax * bx + ay * by) / (la * lb)))), dist = r / Math.tan(ang / 2);
    const t1x = x1 + ax / la * dist, t1y = y1 + ay / la * dist, t2x = x1 + bx / lb * dist, t2y = y1 + by / lb * dist;
    this.lineTo(t1x, t1y);
    for (const c of arcToBeziers(t1x, t1y, r, r, 0, 0, cross < 0 ? 1 : 0, t2x, t2y)) this.bezierCurveTo(c[0], c[1], c[2], c[3], c[4], c[5]);
  }
  ellipse(x: number, y: number, rx: number, ry: number) {
    this.moveTo(x + rx, y);
    for (const c of [...arcToBeziers(x + rx, y, rx, ry, 0, 1, 1, x - rx, y), ...arcToBeziers(x - rx, y, rx, ry, 0, 1, 1, x + rx, y)]) this.bezierCurveTo(c[0], c[1], c[2], c[3], c[4], c[5]);
    this.closePath();
  }
  rect(x: number, y: number, w: number, h: number) { this.moveTo(x, y); this.lineTo(x + w, y); this.lineTo(x + w, y + h); this.lineTo(x, y + h); this.closePath(); }
  roundRect(x: number, y: number, w: number, h: number, r: number) {
    r = Math.max(0, Math.min(r, w / 2, h / 2)); if (!r) { this.rect(x, y, w, h); return; }
    this.moveTo(x + r, y); this.arcTo(x + w, y, x + w, y + h, r); this.arcTo(x + w, y + h, x, y + h, r); this.arcTo(x, y + h, x, y, r); this.arcTo(x, y, x + w, y, r); this.closePath();
  }
}

/** Contorno de una forma como trazados de pluma (un trazado por subcontorno). */
export function shapeToSubs(p: ShapeProps): Sub[] {
  if (p.shape === 'path' && p.path) return [JSON.parse(JSON.stringify(p.path))];
  if (p.shape === 'line') return [{ closed: false, pts: [P(p.x0, p.y0), P(p.x1, p.y1)] }];
  const s = new PointsSink(); shapeOutline(p, s);
  return s.subs.filter(sp => sp.pts.length > 1);
}

const mapPt = (q: PathPoint, m: DOMMatrix): PathPoint => {
  const t = (x: number, y: number) => { const r = m.transformPoint(new DOMPoint(x, y)); return [r.x, r.y]; };
  const [x, y] = t(q.x, q.y), [ix, iy] = t(q.ix, q.iy), [ox, oy] = t(q.ox, q.oy);
  return { x, y, ix, iy, ox, oy };
};

/** Copia de una capa con una transformación: las formas siguen siendo vectores; el resto se redibuja como píxeles. */
function transformedCopy(l: Layer, m: DOMMatrix, name: string): Layer | null {
  const d = app.doc!;
  if (l instanceof ShapeLayer && l.props.shape !== 'custom') {
    const subs = shapeToSubs(l.props); if (!subs.length) return null;
    const sub = subs[0], k = Math.sqrt(Math.abs(m.a * m.d - m.b * m.c));
    const props: ShapeProps = { ...JSON.parse(JSON.stringify(l.props)), shape: 'path', path: { closed: sub.closed, pts: sub.pts.map(q => mapPt(q, m)) }, strokeWidth: l.props.strokeWidth * k };
    const xs = props.path!.pts.map(q => q.x), ys = props.path!.pts.map(q => q.y);
    props.x0 = Math.min(...xs); props.x1 = Math.max(...xs); props.y0 = Math.min(...ys); props.y1 = Math.max(...ys);
    const c = new ShapeLayer(name, d.width, d.height, props); c.opacity = l.opacity; c.blendMode = l.blendMode;
    return c;
  }
  if (!isRaster(l)) return null;
  const f = (l as RasterLayer).fullContent(), c = new RasterLayer(name, d.width, d.height), x = ctx2d(c.canvas);
  x.setTransform(m); x.imageSmoothingQuality = 'high'; x.drawImage(f.canvas, f.x, f.y); x.setTransform(1, 0, 0, 1, 0, 0);
  c.touch(); c.opacity = l.opacity; c.blendMode = l.blendMode;
  return c;
}

function layerCenter(l: Layer): { x: number; y: number; w: number; h: number } | null {
  if (l instanceof ShapeLayer) {
    // del contorno real (en los trazados de la pluma la caja x0…y1 puede no estar al día)
    const subs = shapeToSubs(l.props), pts = [...subs.flatMap(sp => resample(sp, 256)), ...subs.flatMap(sp => sp.pts.map(q => ({ x: q.x, y: q.y })))];
    if (!pts.length) { const p = l.props; return { x: (p.x0 + p.x1) / 2, y: (p.y0 + p.y1) / 2, w: Math.abs(p.x1 - p.x0), h: Math.abs(p.y1 - p.y0) }; }
    const xs = pts.map(q => q.x), ys = pts.map(q => q.y), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    return { x: (x0 + x1) / 2, y: (y0 + y1) / 2, w: x1 - x0, h: y1 - y0 };
  }
  if (!isRaster(l)) return null;
  const f = (l as RasterLayer).fullContent(), c = ctx2d(f.canvas), id = c.getImageData(0, 0, f.canvas.width, f.canvas.height).data;
  let x0 = Infinity, y0 = Infinity, x1 = -1, y1 = -1;
  for (let y = 0; y < f.canvas.height; y++) for (let x = 0; x < f.canvas.width; x++) if (id[(y * f.canvas.width + x) * 4 + 3]) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 < 0) return null;
  return { x: f.x + (x0 + x1 + 1) / 2, y: f.y + (y0 + y1 + 1) / 2, w: x1 - x0 + 1, h: y1 - y0 + 1 };
}

// ---- Fusión ------------------------------------------------------------------------------------------------------

/** Puntos repartidos a la misma distancia a lo largo de un trazado (las curvas se siguen con precisión). */
function resample(sub: Sub, n: number): { x: number; y: number }[] {
  const poly: { x: number; y: number }[] = [], P0 = sub.pts, segs = sub.closed ? P0.length : P0.length - 1;
  for (let i = 0; i < segs; i++) {
    const a = P0[i], b = P0[(i + 1) % P0.length];
    for (let t = 0; t < 1; t += 1 / 24) {
      const u = 1 - t;
      poly.push({ x: u * u * u * a.x + 3 * u * u * t * a.ox + 3 * u * t * t * b.ix + t * t * t * b.x, y: u * u * u * a.y + 3 * u * u * t * a.oy + 3 * u * t * t * b.iy + t * t * t * b.y });
    }
  }
  if (!sub.closed) poly.push({ x: P0[P0.length - 1].x, y: P0[P0.length - 1].y }); else poly.push({ ...poly[0] });
  const cum = [0]; for (let i = 1; i < poly.length; i++) cum.push(cum[i - 1] + Math.hypot(poly[i].x - poly[i - 1].x, poly[i].y - poly[i - 1].y));
  const L = cum[cum.length - 1] || 1, out: { x: number; y: number }[] = [];
  const count = sub.closed ? n : n - 1;
  for (let k = 0, j = 0; k <= count; k++) {
    if (sub.closed && k === count) break;
    const s = L * k / count; while (j < cum.length - 2 && cum[j + 1] < s) j++;
    const t = (s - cum[j]) / ((cum[j + 1] - cum[j]) || 1);
    out.push({ x: poly[j].x + (poly[j + 1].x - poly[j].x) * t, y: poly[j].y + (poly[j + 1].y - poly[j].y) * t });
  }
  return out;
}
const area = (q: { x: number; y: number }[]) => q.reduce((s, p, i) => { const r = q[(i + 1) % q.length]; return s + p.x * r.y - r.x * p.y; }, 0) / 2;
/** Mismo sentido de giro y el mismo punto de partida (el que menos se desplaza), para que la fusión no se retuerza. */
function align(a: { x: number; y: number }[], b: { x: number; y: number }[], closed: boolean) {
  if (!closed) { const fwd = Math.hypot(a[0].x - b[0].x, a[0].y - b[0].y), rev = Math.hypot(a[0].x - b[b.length - 1].x, a[0].y - b[b.length - 1].y); return rev < fwd ? [...b].reverse() : b; }
  if (Math.sign(area(a)) !== Math.sign(area(b))) b = [...b].reverse();
  const ca = a.reduce((s, p) => ({ x: s.x + p.x / a.length, y: s.y + p.y / a.length }), { x: 0, y: 0 }), cb = b.reduce((s, p) => ({ x: s.x + p.x / b.length, y: s.y + p.y / b.length }), { x: 0, y: 0 });
  let best = 0, bd = Infinity;
  for (let s = 0; s < b.length; s++) { let dsum = 0; for (let i = 0; i < a.length; i += 4) { const q = b[(i + s) % b.length]; dsum += (a[i].x - ca.x - (q.x - cb.x)) ** 2 + (a[i].y - ca.y - (q.y - cb.y)) ** 2; } if (dsum < bd) { bd = dsum; best = s; } }
  return b.map((_, i) => b[(i + best) % b.length]);
}
const mixColor = (a: string | null, b: string | null, t: number): string | null => {
  if (!a && !b) return null;
  const A = cssColor(a ?? b!), B = cssColor(b ?? a!), al = (a ? A[3] : 0) + ((b ? B[3] : 0) - (a ? A[3] : 0)) * t;
  const c = [0, 1, 2].map(i => Math.round((A[i] + (B[i] - A[i]) * t) * 255));
  return `rgba(${c[0]}, ${c[1]}, ${c[2]}, ${+al.toFixed(3)})`;
};

/** Crea `steps` formas intermedias entre las dos formas elegidas (más las dos originales), todo en un grupo. */
export function blendShapes(a: ShapeLayer, b: ShapeLayer, steps: number): GroupLayer | null {
  const d = app.doc!, sa = shapeToSubs(a.props)[0], sb = shapeToSubs(b.props)[0]; if (!sa || !sb) return null;
  const closed = sa.closed && sb.closed;
  // con el mismo número de anclas se interpolan las curvas tal cual (exacto); si no, puntos repartidos por igual
  const exact = sa.closed === sb.closed && sa.pts.length === sb.pts.length;
  const N = 96, ra = exact ? null : resample(sa, N), rb = exact ? null : align(ra!, resample(sb, N), closed);
  const g = new GroupLayer('Fusión');
  const parent = b.parent!, idx = Math.max(parent.children.indexOf(a), parent.children.indexOf(b));
  parent.add(g, idx + 1);
  a.parent?.remove(a); b.parent?.remove(b); g.add(a);
  for (let s = 1; s <= steps; s++) {
    const t = s / (steps + 1), L = (u: number, v: number) => u + (v - u) * t;
    const pts: PathPoint[] = exact
      ? sa.pts.map((p, i) => { const q = sb.pts[i]; return { x: L(p.x, q.x), y: L(p.y, q.y), ix: L(p.ix, q.ix), iy: L(p.iy, q.iy), ox: L(p.ox, q.ox), oy: L(p.oy, q.oy) }; })
      : ra!.map((p, i) => P(L(p.x, rb![i].x), L(p.y, rb![i].y)));
    const xs = pts.map(q => q.x), ys = pts.map(q => q.y);
    const props: ShapeProps = { shape: 'path', path: { closed: exact ? sa.closed : closed, pts }, x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys),
      fill: mixColor(a.props.fill, b.props.fill, t), stroke: mixColor(a.props.stroke, b.props.stroke, t), strokeWidth: L(a.props.strokeWidth, b.props.strokeWidth), radius: 0, dash: a.props.dash };
    const l = new ShapeLayer(`Paso ${s}`, d.width, d.height, props); l.opacity = L(a.opacity, b.opacity);
    g.add(l);
  }
  g.add(b);
  return g;
}

export function blendDialog() {
  const d = app.doc; if (!d) return;
  const order = d.allLayers(), sel = selectedLayers().filter(l => l instanceof ShapeLayer && l.props.shape !== 'custom').sort((x, y) => order.indexOf(x) - order.indexOf(y)) as ShapeLayer[];
  if (sel.length !== 2) { app.toast('Selecciona dos formas (Ctrl+clic en el panel Capas): por ejemplo un círculo y una estrella', 'warn'); return; }
  let steps = 6;
  const sl = numberSlider({ min: 1, max: 100, value: steps, onInput: v => { steps = Math.round(v); } });
  showDialog({
    title: 'Fusión', okLabel: 'Crear',
    body: [h('p', { class: 'hint' }, 'Crea formas intermedias entre las dos elegidas: cambian poco a poco de forma, color, trazo y opacidad. Quedan en un grupo y siguen siendo vectores (se pueden editar con la pluma).'), row('Pasos', sl.el)],
    onOk: () => { const g = blendShapes(sel[0], sel[1], steps); if (!g) { app.toast('No se puede fusionar con estas formas', 'warn'); return; } d.setActive(g, false); d.selectedIds = new Set([g.id]); d.invalidate(); d.commit('Fusión'); app.emit('docs'); },
  });
}

// ---- Repetir -----------------------------------------------------------------------------------------------------

type RepeatMode = 'radial' | 'grid' | 'mirror';
export function repeatLayer(l: Layer, mode: RepeatMode, o: { count?: number; radius?: number; rows?: number; cols?: number; gapX?: number; gapY?: number; axis?: 'v' | 'h' }): GroupLayer | null {
  const d = app.doc!, c = layerCenter(l); if (!c) return null;
  const copies: Layer[] = [];
  if (mode === 'radial') {
    const n = Math.max(2, Math.round(o.count ?? 8)), r = o.radius ?? Math.max(c.w, c.h);
    // el centro del círculo queda debajo de la figura: la original es la de arriba y las demás giran alrededor
    const cx = c.x, cy = c.y + r;
    for (let i = 1; i < n; i++) copies.push(transformedCopy(l, new DOMMatrix().translate(cx, cy).rotate(360 * i / n).translate(-cx, -cy), `${l.name} ${i + 1}`)!);
  } else if (mode === 'grid') {
    const rows = Math.max(1, Math.round(o.rows ?? 3)), cols = Math.max(1, Math.round(o.cols ?? 3)), gx = o.gapX ?? 10, gy = o.gapY ?? 10;
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) if (i || j) copies.push(transformedCopy(l, new DOMMatrix().translate(i * (c.w + gx), j * (c.h + gy)), `${l.name} ${j * cols + i + 1}`)!);
  } else {
    // espejo: una copia volteada pegada al lado derecho (o debajo)
    const m = o.axis === 'h' ? new DOMMatrix().translate(0, 2 * (c.y + c.h / 2)).scale(1, -1) : new DOMMatrix().translate(2 * (c.x + c.w / 2), 0).scale(-1, 1);
    copies.push(transformedCopy(l, m, `${l.name} (espejo)`)!);
  }
  if (copies.some(x => !x)) return null;
  const g = new GroupLayer(mode === 'radial' ? 'Repetición radial' : mode === 'grid' ? 'Repetición en cuadrícula' : 'Repetición en espejo');
  const parent = l.parent!, idx = parent.children.indexOf(l);
  parent.add(g, idx + 1); parent.remove(l); g.add(l); for (const x of copies) g.add(x);
  return g;
}

export function repeatDialog(mode: RepeatMode) {
  const d = app.doc, l = d?.active;
  if (!d || !l || !(l instanceof ShapeLayer || isRaster(l)) || (l instanceof ShapeLayer && l.props.shape === 'custom')) { app.toast('Elige una forma o una capa con dibujo', 'warn'); return; }
  const c = layerCenter(l); if (!c) { app.toast('La capa está vacía', 'warn'); return; }
  const o: any = { count: 8, radius: Math.round(Math.max(c.w, c.h)), rows: 3, cols: 3, gapX: 10, gapY: 10, axis: 'v' };
  const body: HTMLElement[] = [];
  if (mode === 'radial') {
    body.push(h('p', { class: 'hint' }, 'Copias alrededor de un círculo, cada una girada: flores, mandalas, relojes, logotipos…'));
    body.push(row('Copias', numberSlider({ min: 2, max: 60, value: o.count, onInput: v => { o.count = v; } }).el), row('Radio', numberSlider({ min: 1, max: Math.max(d.width, d.height), value: o.radius, unit: 'px', onInput: v => { o.radius = v; } }).el));
  } else if (mode === 'grid') {
    body.push(h('p', { class: 'hint' }, 'Copias en filas y columnas: patrones, fondos, pegatinas…'));
    body.push(row('Filas', numberSlider({ min: 1, max: 30, value: 3, onInput: v => { o.rows = v; } }).el), row('Columnas', numberSlider({ min: 1, max: 30, value: 3, onInput: v => { o.cols = v; } }).el),
      row('Separación horizontal', numberSlider({ min: -200, max: 500, value: 10, unit: 'px', onInput: v => { o.gapX = v; } }).el), row('Separación vertical', numberSlider({ min: -200, max: 500, value: 10, unit: 'px', onInput: v => { o.gapY = v; } }).el));
  } else {
    const sel = h('select', {}, h('option', { value: 'v' }, 'A la derecha (eje vertical)'), h('option', { value: 'h' }, 'Debajo (eje horizontal)')) as HTMLSelectElement;
    sel.onchange = () => { o.axis = sel.value; };
    body.push(h('p', { class: 'hint' }, 'Una copia volteada, pegada a la original: figuras simétricas.'), row('Espejo', sel));
  }
  showDialog({
    title: mode === 'radial' ? 'Repetir en círculo' : mode === 'grid' ? 'Repetir en cuadrícula' : 'Repetir en espejo', okLabel: 'Crear', body,
    onOk: () => { const g = repeatLayer(l, mode, o); if (!g) { app.toast('No se puede repetir esta capa', 'warn'); return; } d.setActive(g, false); d.selectedIds = new Set([g.id]); d.invalidate(); d.commit('Repetir'); app.emit('docs'); },
  });
}
