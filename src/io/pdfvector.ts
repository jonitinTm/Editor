// PDF vectorial de una página: las formas y los trazados de la pluma van como vectores (con su color, trazo,
// opacidad y modo de fusión), así se pueden ampliar o imprimir a cualquier tamaño sin perder calidad. Las fotos, las
// pinceladas, los textos (meter las fuentes dentro del PDF es otra cosa) y lo que el PDF no puede representar igual van
// como imágenes sin pérdida, con su transparencia.

import type { EditorDocument } from '../core/document';
import { GroupLayer, ShapeLayer, hasStyles, shapeOutline, dashPattern, strokeCap, arrowHeads, type Layer } from '../core/layers';
import { renderComposite } from '../core/compositor';
import { contentBounds, ctx2d, makeCanvas } from '../core/canvas';
import { shapeD } from '../core/customshapes';
import { SvgPath, pathD, isFill } from './svgexport';
import type { AdjustmentLayer } from '../core/layers';

const PDF_BLEND: Record<string, string> = { multiply: 'Multiply', screen: 'Screen', overlay: 'Overlay', darken: 'Darken', lighten: 'Lighten', 'color-dodge': 'ColorDodge', 'color-burn': 'ColorBurn', 'hard-light': 'HardLight', 'soft-light': 'SoftLight', difference: 'Difference', exclusion: 'Exclusion', hue: 'Hue', saturation: 'Saturation', color: 'Color', luminosity: 'Luminosity' };
const normalBlend = (b: string) => b === 'source-over' || b === 'pass-through';
const f = (v: number) => { const r = +v.toFixed(3); return Object.is(r, -0) ? '0' : String(r); };

/** Color CSS → r g b (0-1) y alfa, con el propio navegador (acepta #hex, rgb(), nombres…). */
const probe = ctx2d(makeCanvas(1, 1));
export function cssColor(c: string): [number, number, number, number] {
  probe.fillStyle = '#000'; probe.fillStyle = c; const v = String(probe.fillStyle);
  if (v.startsWith('#')) return [parseInt(v.slice(1, 3), 16) / 255, parseInt(v.slice(3, 5), 16) / 255, parseInt(v.slice(5, 7), 16) / 255, 1];
  const m = v.match(/[\d.]+/g)?.map(Number) ?? [0, 0, 0, 1];
  return [m[0] / 255, m[1] / 255, m[2] / 255, m[3] ?? 1];
}

/** Arco elíptico de SVG (forma de extremos) → curvas Bézier. */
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

/** Un trazado SVG («d») → operadores de trazado de PDF, con una transformación opcional. */
export function svgDToPdf(d: string, m: [number, number, number, number, number, number] = [1, 0, 0, 1, 0, 0]): string {
  const T = (x: number, y: number) => `${f(m[0] * x + m[2] * y + m[4])} ${f(m[1] * x + m[3] * y + m[5])}`;
  const tok = d.match(/[a-zA-Z]|-?(?:\d*\.\d+|\d+\.?)(?:e[-+]?\d+)?/g) ?? [];
  const out: string[] = []; let i = 0, cmd = '', x = 0, y = 0, sx = 0, sy = 0, lcx = 0, lcy = 0, lqx = 0, lqy = 0, prev = '';
  const num = () => +tok[i++];
  while (i < tok.length) {
    if (/[a-zA-Z]/.test(tok[i])) cmd = tok[i++];
    const rel = cmd === cmd.toLowerCase(), C = cmd.toUpperCase(), ox = rel ? x : 0, oy = rel ? y : 0;
    if (C === 'Z') { out.push('h'); x = sx; y = sy; prev = 'Z'; continue; }
    if (C === 'M') { x = ox + num(); y = oy + num(); sx = x; sy = y; out.push(T(x, y) + ' m'); cmd = rel ? 'l' : 'L'; prev = 'M'; continue; }
    if (C === 'L') { x = ox + num(); y = oy + num(); out.push(T(x, y) + ' l'); }
    else if (C === 'H') { x = ox + num(); out.push(T(x, y) + ' l'); }
    else if (C === 'V') { y = oy + num(); out.push(T(x, y) + ' l'); }
    else if (C === 'C') { const a = ox + num(), b = oy + num(), c = ox + num(), e = oy + num(); x = ox + num(); y = oy + num(); out.push(`${T(a, b)} ${T(c, e)} ${T(x, y)} c`); lcx = c; lcy = e; }
    else if (C === 'S') { const a = /[CS]/.test(prev) ? 2 * x - lcx : x, b = /[CS]/.test(prev) ? 2 * y - lcy : y, c = ox + num(), e = oy + num(); x = ox + num(); y = oy + num(); out.push(`${T(a, b)} ${T(c, e)} ${T(x, y)} c`); lcx = c; lcy = e; }
    else if (C === 'Q' || C === 'T') {
      let qx: number, qy: number; if (C === 'Q') { qx = ox + num(); qy = oy + num(); } else { qx = /[QT]/.test(prev) ? 2 * x - lqx : x; qy = /[QT]/.test(prev) ? 2 * y - lqy : y; }
      const nx = ox + num(), ny = oy + num();
      out.push(`${T(x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y))} ${T(nx + 2 / 3 * (qx - nx), ny + 2 / 3 * (qy - ny))} ${T(nx, ny)} c`);
      lqx = qx; lqy = qy; x = nx; y = ny;
    } else if (C === 'A') {
      const rx = num(), ry = num(), rot = num() * Math.PI / 180, la = num(), sw = num(), nx = ox + num(), ny = oy + num();
      for (const b of arcToBeziers(x, y, rx, ry, rot, la, sw, nx, ny)) out.push(`${T(b[0], b[1])} ${T(b[2], b[3])} ${T(b[4], b[5])} c`);
      x = nx; y = ny;
    } else { i++; continue; }
    prev = C;
  }
  return out.join('\n');
}

async function deflate(data: Uint8Array): Promise<Uint8Array> {
  const cs = new (window as any).CompressionStream('deflate');
  const stream = new Blob([data as BlobPart]).stream().pipeThrough(cs);
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

export interface PdfOptions { quality?: number; /** tamaño de la página respecto al documento (1 = a su resolución) */ scale?: number }

export async function documentPDF(d: EditorDocument, o: PdfOptions = {}): Promise<Blob> {
  const W = d.width, H = d.height, k = 72 / (d.ppi || 72) * (o.scale ?? 1), pw = W * k, ph = H * k;
  const ops: string[] = [`${f(k)} 0 0 ${f(-k)} 0 ${f(ph)} cm`];
  const images: { w: number; h: number; rgb: Uint8Array; alpha: Uint8Array | null }[] = [];
  const states: string[] = []; const stateKey = new Map<string, number>();
  const gs = (ca: number, CA: number, bm: string) => {
    const key = `${f(ca)}|${f(CA)}|${bm}`; let i = stateKey.get(key);
    if (i === undefined) { i = states.length; stateKey.set(key, i); states.push(`<< /Type /ExtGState /ca ${f(ca)} /CA ${f(CA)} /BM /${bm} >>`); }
    return `/GS${i} gs`;
  };
  const imageOp = (layers: Layer[]) => {
    const c = makeCanvas(W, H);
    renderComposite({ children: layers } as unknown as GroupLayer, c, {});
    const b = contentBounds(c); if (!b) return;
    const px = ctx2d(c).getImageData(b.x, b.y, b.w, b.h).data, rgb = new Uint8Array(b.w * b.h * 3), alpha = new Uint8Array(b.w * b.h);
    let opaque = true;
    for (let i = 0, j = 0; i < px.length; i += 4, j++) {
      const a = px[i + 3]; alpha[j] = a; if (a < 255) opaque = false;
      // el lienzo guarda el color ya mezclado con la transparencia del navegador: se usa tal cual (no premultiplicado)
      rgb[j * 3] = px[i]; rgb[j * 3 + 1] = px[i + 1]; rgb[j * 3 + 2] = px[i + 2];
    }
    images.push({ w: b.w, h: b.h, rgb, alpha: opaque ? null : alpha });
    ops.push(`q ${b.w} 0 0 ${-b.h} ${b.x} ${b.y + b.h} cm /Im${images.length - 1} Do Q`);
  };
  const needsBelow = (l: Layer) => l.visible && ((l.kind === 'adjust' && !isFill(l)) || l.clip || (!normalBlend(l.blendMode) && !PDF_BLEND[l.blendMode]));
  const shapeOp = (l: ShapeLayer): boolean => {
    const p = l.props, op = l.opacity * ((l as any).fillOpacity ?? 1), bm = PDF_BLEND[l.blendMode] ?? 'Normal';
    let path: string;
    if (p.shape === 'custom') {
      const dd = p.customD ?? shapeD(p.custom ?? ''); if (!dd) return false;
      const x = Math.min(p.x0, p.x1), y = Math.min(p.y0, p.y1), w = Math.abs(p.x1 - p.x0), h = Math.abs(p.y1 - p.y0);
      path = svgDToPdf(dd, [w / 100, 0, 0, h / 100, x, y]);
    } else if (p.shape === 'line') path = `${f(p.x0)} ${f(p.y0)} m ${f(p.x1)} ${f(p.y1)} l`;
    else { const rec = new SvgPath(); shapeOutline(p, rec); path = svgDToPdf(rec.toString()); }
    const fill = p.shape === 'line' ? null : (p.shape === 'path' && !p.path?.closed) ? null : p.fill;
    const stroke = p.shape === 'line' ? (p.stroke ?? p.fill ?? '#000') : p.stroke;
    if (!fill && !stroke) return true;
    const fc = fill ? cssColor(fill) : null, sc = stroke ? cssColor(stroke) : null;
    const s: string[] = ['q', gs(op * (fc?.[3] ?? 1), op * (sc?.[3] ?? 1), bm)];
    if (fc) s.push(`${f(fc[0])} ${f(fc[1])} ${f(fc[2])} rg`);
    if (sc) {
      const cap = strokeCap(p), join = p.join ?? 'round';
      s.push(`${f(sc[0])} ${f(sc[1])} ${f(sc[2])} RG`, `${f(p.strokeWidth)} w`, `${cap === 'round' ? 1 : cap === 'square' ? 2 : 0} J`, `${join === 'miter' ? 0 : join === 'round' ? 1 : 2} j`);
      if (p.dash && p.dash !== 'solid') s.push(`[${dashPattern(p.dash, p.strokeWidth).map(f).join(' ')}] 0 d`);
    }
    s.push(path, fc && sc ? (p.shape === 'custom' ? 'B*' : 'B') : fc ? (p.shape === 'custom' ? 'f*' : 'f') : 'S');
    // puntas de flecha: triángulos rellenos del color del trazo
    const heads = arrowHeads(p);
    if (heads.length && sc) { s.push('[] 0 d', `${f(sc[0])} ${f(sc[1])} ${f(sc[2])} rg`, gs(op * sc[3], op * sc[3], bm)); for (const t of heads) s.push(t.map(([x, y], i) => `${f(x)} ${f(y)} ${i ? 'l' : 'm'}`).join(' ') + ' h f'); }
    s.push('Q');
    ops.push(s.join('\n'));
    return true;
  };
  const emit = (children: Layer[]) => {
    let cut = -1; children.forEach((l, i) => { if (needsBelow(l)) cut = i; });
    if (cut >= 0) imageOp(children.slice(0, cut + 1));
    for (const l of children.slice(cut + 1)) {
      if (!l.visible) continue;
      const styled = hasStyles((l as any).styles) || !!l.mask || !!(l as any).vmask;
      if (l instanceof GroupLayer) {
        // un grupo con opacidad o modo propio se mezcla entero: como imagen, para que se vea igual
        if (styled || l.opacity * ((l as any).fillOpacity ?? 1) < 1 || !normalBlend(l.blendMode)) imageOp([l]); else emit(l.children);
        continue;
      }
      if (!styled && l instanceof ShapeLayer && shapeOp(l)) continue;
      if (isFill(l) && !hasStyles((l as any).styles) && !l.mask) {
        // relleno de color: sin trazado, toda la página; con trazado sin operaciones, ese trazado (par-impar)
        const a = l as AdjustmentLayer, vm = a.vmask;
        if (a.filterId === 'solidfill' && (!vm || !vm.enabled || (!vm.invert && vm.subpaths.every(sp => sp.op === undefined)))) {
          const c = cssColor(a.params?.color ?? '#000'), op = l.opacity * ((l as any).fillOpacity ?? 1);
          const path = vm && vm.enabled ? svgDToPdf(vm.subpaths.map(sp => pathD(sp.pts, true)).join(' ')) : `0 0 ${W} ${H} re`;
          ops.push(['q', gs(op * c[3], op * c[3], PDF_BLEND[l.blendMode] ?? 'Normal'), `${f(c[0])} ${f(c[1])} ${f(c[2])} rg`, path, vm && vm.enabled ? 'f*' : 'f', 'Q'].join('\n'));
          continue;
        }
      }
      if (l.kind !== 'adjust') imageOp([l]);
    }
  };
  emit(d.root.children);

  // ---- escribir el archivo ----
  const enc = new TextEncoder(), parts: Uint8Array[] = [], offsets: number[] = [];
  let size = 0;
  const push = (b: Uint8Array | string) => { const u = typeof b === 'string' ? enc.encode(b) : b; parts.push(u); size += u.length; };
  const obj = (num: number, body: string, stream?: Uint8Array) => {
    offsets[num] = size; push(`${num} 0 obj\n${body}\n`);
    if (stream) { push('stream\n'); push(stream); push('\nendstream\n'); }
    push('endobj\n');
  };
  push('%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');
  const content = await deflate(enc.encode(ops.join('\n')));
  // objetos: 1 catálogo, 2 páginas, 3 página, 4 contenido, 5… imágenes (y sus máscaras de transparencia)
  let next = 5; const imgRefs: string[] = []; const imgObjs: (() => Promise<void>)[] = [];
  images.forEach((im, i) => {
    const id = next++, sid = im.alpha ? next++ : 0;
    imgRefs.push(`/Im${i} ${id} 0 R`);
    imgObjs.push(async () => {
      if (im.alpha) { const a = await deflate(im.alpha); obj(sid, `<< /Type /XObject /Subtype /Image /Width ${im.w} /Height ${im.h} /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode /Length ${a.length} >>`, a); }
      const rgb = await deflate(im.rgb);
      obj(id, `<< /Type /XObject /Subtype /Image /Width ${im.w} /Height ${im.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode${im.alpha ? ` /SMask ${sid} 0 R` : ''} /Length ${rgb.length} >>`, rgb);
    });
  });
  const gsRefs = states.map((_, i) => `/GS${i} ${next + i} 0 R`);
  obj(1, '<< /Type /Catalog /Pages 2 0 R >>');
  obj(2, '<< /Type /Pages /Kids [3 0 R] /Count 1 >>');
  obj(3, `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${f(pw)} ${f(ph)}] /Resources << /XObject << ${imgRefs.join(' ')} >> /ExtGState << ${gsRefs.join(' ')} >> >> /Contents 4 0 R /Group << /Type /Group /S /Transparency /CS /DeviceRGB >> >>`);
  obj(4, `<< /Length ${content.length} /Filter /FlateDecode >>`, content);
  for (const w of imgObjs) await w();
  states.forEach((st, i) => obj(next + i, st));
  const total = next + states.length;
  const xref = size;
  let table = `xref\n0 ${total}\n0000000000 65535 f \n`;
  for (let i = 1; i < total; i++) table += String(offsets[i] ?? 0).padStart(10, '0') + ' 00000 n \n';
  push(table);
  push(`trailer\n<< /Size ${total} /Root 1 0 R /Info << /Producer (Photocap) >> >>\nstartxref\n${xref}\n%%EOF\n`);
  return new Blob(parts as BlobPart[], { type: 'application/pdf' });
}
