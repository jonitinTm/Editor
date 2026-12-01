// Contorno de las formas como trazados de la pluma (anclas con tiradores) y formas transformadas que siguen siendo
// vectores. Aquí y no en ui/vectortools para que lo use la transformación (Ctrl+T, girar la imagen) sin cargar al
// arrancar las herramientas vectoriales ni la exportación a PDF.
import { shapeOutline, type PathPoint, type PathSink, type ShapeProps } from './layers';

export function arcToBeziers(x1: number, y1: number, rx: number, ry: number, phi: number, large: number, sweep: number, x2: number, y2: number): number[][] {
  if (!rx || !ry) return [[x1, y1, x2, y2, x2, y2]];
  rx = Math.abs(rx); ry = Math.abs(ry);
  const cp = Math.cos(phi), sp = Math.sin(phi), dx = (x1 - x2) / 2, dy = (y1 - y2) / 2;
  const x1p = cp * dx + sp * dy, y1p = -sp * dx + cp * dy;
  const lam = x1p * x1p / (rx * rx) + y1p * y1p / (ry * ry); if (lam > 1) { rx *= Math.sqrt(lam); ry *= Math.sqrt(lam); }
  const num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p, den = rx * rx * y1p * y1p + ry * ry * x1p * x1p;
  const co = (large === sweep ? -1 : 1) * Math.sqrt(Math.max(0, num / den));
  const cxp = co * rx * y1p / ry, cyp = -co * ry * x1p / rx;
  const cx = cp * cxp - sp * cyp + (x1 + x2) / 2, cy = sp * cxp + cp * cyp + (y1 + y2) / 2;
  const ang = (ux: number, uy: number, vx: number, vy: number) => { const a = Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy); return a; };
  const t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry);
  let dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry);
  if (!sweep && dt > 0) dt -= 2 * Math.PI; else if (sweep && dt < 0) dt += 2 * Math.PI;
  const segs = Math.max(1, Math.ceil(Math.abs(dt) / (Math.PI / 2))), d = dt / segs, k = 4 / 3 * Math.tan(d / 4), out: number[][] = [];
  const pt = (t: number) => [cx + rx * Math.cos(t) * cp - ry * Math.sin(t) * sp, cy + rx * Math.cos(t) * sp + ry * Math.sin(t) * cp];
  const dr = (t: number) => [-rx * Math.sin(t) * cp - ry * Math.cos(t) * sp, -rx * Math.sin(t) * sp + ry * Math.cos(t) * cp];
  for (let i = 0; i < segs; i++) {
    const a = t1 + i * d, b = a + d, [ax, ay] = pt(a), [bx, by] = pt(b), [dax, day] = dr(a), [dbx, dby] = dr(b);
    out.push([ax + k * dax, ay + k * day, bx - k * dbx, by - k * dby, bx, by]);
  }
  return out;
}

export type Sub = { closed: boolean; pts: PathPoint[] };
export const P = (x: number, y: number): PathPoint => ({ x, y, ix: x, iy: y, ox: x, oy: y });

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

export const mapPt = (q: PathPoint, m: DOMMatrix): PathPoint => {
  const t = (x: number, y: number) => { const r = m.transformPoint(new DOMPoint(x, y)); return [r.x, r.y]; };
  const [x, y] = t(q.x, q.y), [ix, iy] = t(q.ix, q.iy), [ox, oy] = t(q.ox, q.oy);
  return { x, y, ix, iy, ox, oy };
};

/** Forma con un giro, escala o volteo (Ctrl+T, girar o voltear la imagen…) que sigue siendo vector: los rectángulos y
 *  elipses que solo se mueven o escalan conservan su tipo (y sus esquinas redondeadas); lo demás pasa a trazado con
 *  los puntos transformados. null si no se puede (formas personalizadas o de varios contornos): entonces, píxeles. */
export function transformShapeProps(p: ShapeProps, D: [number, number, number, number, number, number]): ShapeProps | null {
  if (p.shape === 'custom') return null;
  const k = Math.sqrt(Math.abs(D[0] * D[3] - D[1] * D[2]));
  const axis = Math.abs(D[1]) < 1e-9 && Math.abs(D[2]) < 1e-9 && D[0] > 0 && D[3] > 0;
  if (axis && (p.shape === 'rect' || p.shape === 'round' || p.shape === 'ellipse')) {
    const q: ShapeProps = JSON.parse(JSON.stringify(p));
    q.x0 = D[0] * p.x0 + D[4]; q.x1 = D[0] * p.x1 + D[4]; q.y0 = D[3] * p.y0 + D[5]; q.y1 = D[3] * p.y1 + D[5];
    q.strokeWidth = p.strokeWidth * k; if (q.radius) q.radius *= k;
    return q;
  }
  const subs = shapeToSubs(p); if (subs.length !== 1) return null;
  const m = new DOMMatrix(D), sub = subs[0];
  const q: ShapeProps = { ...JSON.parse(JSON.stringify(p)), shape: 'path', path: { closed: sub.closed, pts: sub.pts.map(pt => mapPt(pt, m)) }, strokeWidth: p.strokeWidth * k };
  const xs = q.path!.pts.map(pt => pt.x), ys = q.path!.pts.map(pt => pt.y);
  q.x0 = Math.min(...xs); q.x1 = Math.max(...xs); q.y0 = Math.min(...ys); q.y1 = Math.max(...ys);
  return q;
}
