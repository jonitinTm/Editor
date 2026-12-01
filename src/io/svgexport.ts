// Exportar el documento a SVG vectorial (como Illustrator): las formas, los trazados de la pluma, los grupos, la opacidad
// y los modos de fusión se escriben como vectores (se pueden ampliar sin perder calidad y editar en otros programas);
// los textos sencillos, como texto. Lo que SVG no puede representar igual (capas de ajuste, máscaras de recorte, modos
// de fusión propios, estilos de capa, textos deformados o con varios estilos…) se guarda como imagen, y se dice cuáles.

import type { EditorDocument } from '../core/document';
import { GroupLayer, ShapeLayer, TextLayer, AdjustmentLayer, isRaster, hasStyles, shapeOutline, dashPattern, strokeCap, arrowHeads, type Layer, type PathSink, type PathPoint } from '../core/layers';
import { renderComposite } from '../core/compositor';
import { contentBounds, ctx2d, makeCanvas } from '../core/canvas';
import { shapeD } from '../core/customshapes';

const n = (v: number) => +v.toFixed(2);
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** Modos de fusión que SVG (CSS) dibuja igual que el editor. */
const CSS_BLEND = new Set(['multiply', 'screen', 'overlay', 'darken', 'lighten', 'color-dodge', 'color-burn', 'hard-light', 'soft-light', 'difference', 'exclusion', 'hue', 'saturation', 'color', 'luminosity']);
const normalBlend = (b: string) => b === 'source-over' || b === 'pass-through';
/** Capas de relleno (color, degradado, motivo): no dependen de lo que hay debajo. */
export const FILL_IDS = new Set(['solidfill', 'gradfill', 'patternfill']);
export const isFill = (l: Layer) => l instanceof AdjustmentLayer && FILL_IDS.has(l.filterId);

/** Graba un trazado del lienzo como «d» de SVG (incluidos arcTo, elipses y rectángulos redondeados). */
export class SvgPath implements PathSink {
  d: string[] = []; private cx = 0; private cy = 0; private sx = 0; private sy = 0;
  moveTo(x: number, y: number) { this.d.push(`M${n(x)} ${n(y)}`); this.cx = this.sx = x; this.cy = this.sy = y; }
  lineTo(x: number, y: number) { this.d.push(`L${n(x)} ${n(y)}`); this.cx = x; this.cy = y; }
  closePath() { this.d.push('Z'); this.cx = this.sx; this.cy = this.sy; }
  bezierCurveTo(a: number, b: number, c: number, d: number, e: number, f: number) { this.d.push(`C${n(a)} ${n(b)} ${n(c)} ${n(d)} ${n(e)} ${n(f)}`); this.cx = e; this.cy = f; }
  arcTo(x1: number, y1: number, x2: number, y2: number, r: number) {
    const ax = this.cx - x1, ay = this.cy - y1, bx = x2 - x1, by = y2 - y1, la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
    const cross = ax * by - ay * bx;
    if (!(r > 0) || !la || !lb || Math.abs(cross) < 1e-9) { this.lineTo(x1, y1); return; }
    const ang = Math.acos(Math.max(-1, Math.min(1, (ax * bx + ay * by) / (la * lb)))), dist = r / Math.tan(ang / 2);
    const t1x = x1 + ax / la * dist, t1y = y1 + ay / la * dist, t2x = x1 + bx / lb * dist, t2y = y1 + by / lb * dist;
    this.lineTo(t1x, t1y);
    // el arco gira hacia donde gira el trazado en la esquina
    const sweep = cross < 0 ? 1 : 0;
    this.d.push(`A${n(r)} ${n(r)} 0 0 ${sweep} ${n(t2x)} ${n(t2y)}`); this.cx = t2x; this.cy = t2y;
  }
  ellipse(x: number, y: number, rx: number, ry: number) {
    this.d.push(`M${n(x + rx)} ${n(y)}`, `A${n(rx)} ${n(ry)} 0 1 1 ${n(x - rx)} ${n(y)}`, `A${n(rx)} ${n(ry)} 0 1 1 ${n(x + rx)} ${n(y)}`, 'Z');
    this.cx = this.sx = x + rx; this.cy = this.sy = y;
  }
  rect(x: number, y: number, w: number, h: number) { this.d.push(`M${n(x)} ${n(y)}`, `h${n(w)}`, `v${n(h)}`, `h${n(-w)}`, 'Z'); this.cx = this.sx = x; this.cy = this.sy = y; }
  roundRect(x: number, y: number, w: number, h: number, r: number) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    if (!r) { this.rect(x, y, w, h); return; }
    this.d.push(`M${n(x + r)} ${n(y)}`, `H${n(x + w - r)}`, `A${n(r)} ${n(r)} 0 0 1 ${n(x + w)} ${n(y + r)}`, `V${n(y + h - r)}`, `A${n(r)} ${n(r)} 0 0 1 ${n(x + w - r)} ${n(y + h)}`,
      `H${n(x + r)}`, `A${n(r)} ${n(r)} 0 0 1 ${n(x)} ${n(y + h - r)}`, `V${n(y + r)}`, `A${n(r)} ${n(r)} 0 0 1 ${n(x + r)} ${n(y)}`, 'Z');
    this.cx = this.sx = x + r; this.cy = this.sy = y;
  }
  toString() { return this.d.join(' '); }
}

/** «d» de SVG de un trazado de la pluma (curvas Bézier). */
export function pathD(pts: PathPoint[], closed: boolean) {
  if (!pts.length) return '';
  const s: string[] = [`M${n(pts[0].x)} ${n(pts[0].y)}`];
  for (let i = 1; i < pts.length; i++) s.push(`C${n(pts[i - 1].ox)} ${n(pts[i - 1].oy)} ${n(pts[i].ix)} ${n(pts[i].iy)} ${n(pts[i].x)} ${n(pts[i].y)}`);
  if (closed && pts.length > 1) { const a = pts[pts.length - 1], b = pts[0]; s.push(`C${n(a.ox)} ${n(a.oy)} ${n(b.ix)} ${n(b.iy)} ${n(b.x)} ${n(b.y)}`, 'Z'); }
  return s.join(' ');
}

export interface SvgExport { svg: string; /** capas que han tenido que ir como imagen */ rasterized: string[]; vectors: number; }
export interface SvgOptions { /** textos como imagen (se ven igual aunque falte la fuente) */ textAsImage?: boolean; /** solo averiguar qué irá como imagen (sin dibujarlo), para avisar antes de exportar */ dryRun?: boolean }

/** El texto se puede escribir como <text> sin que cambie su aspecto. */
function simpleText(l: TextLayer) {
  const p = l.props;
  return !p.onPath && !(p as any).vertical && !p.runs?.length && !p.area && p.align !== 'justify' && !(p.warp && p.warp.style !== 'none' && p.warp.bend !== 0)
    && (p.hScale ?? 1) === 1 && (p.vScale ?? 1) === 1 && !p.baseline && !p.smallCaps && p.antialias !== 'none' && !p.keepPixels;
}

export function documentSVG(d: EditorDocument, o: SvgOptions = {}): SvgExport {
  const W = d.width, H = d.height, rasterized: string[] = [], defs: string[] = [];
  let vectors = 0;
  const attrs = (l: Layer) => {
    const op = l.opacity * ((l as any).fillOpacity ?? 1), a: string[] = [];
    if (op < 1) a.push(`opacity="${n(op)}"`);
    if (!normalBlend(l.blendMode)) a.push(`style="mix-blend-mode:${l.blendMode}"`);
    return a.length ? ' ' + a.join(' ') : '';
  };
  /** Varias capas tal como se ven juntas, como una sola imagen recortada a lo que tiene dibujo. */
  const image = (layers: Layer[], names: string[]) => {
    if (o.dryRun) { rasterized.push(...names); return ''; }
    const c = makeCanvas(W, H);
    renderComposite({ children: layers } as unknown as GroupLayer, c, {});
    const b = contentBounds(c); if (!b) return '';
    const crop = makeCanvas(b.w, b.h); ctx2d(crop).drawImage(c, -b.x, -b.y);
    rasterized.push(...names);
    return `<image x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}" href="${crop.toDataURL('image/png')}"/>`;
  };
  const needsBelow = (l: Layer) => l.visible && ((l.kind === 'adjust' && !isFill(l)) || l.clip || (!normalBlend(l.blendMode) && !CSS_BLEND.has(l.blendMode)));
  const shapeSvg = (l: ShapeLayer): string | null => {
    const p = l.props, cap = strokeCap(p), join = p.join ?? 'round';
    const dash = p.dash && p.dash !== 'solid' ? ` stroke-dasharray="${dashPattern(p.dash, p.strokeWidth).map(n).join(' ')}"` : '';
    const strokeAttrs = (c: string) => ` stroke="${c}" stroke-width="${n(p.strokeWidth)}" stroke-linejoin="${join}"${cap !== 'butt' ? ` stroke-linecap="${cap}"` : ''}${dash}`;
    // las puntas de flecha van como triángulos del color del trazo, junto a la línea, en un grupo con la opacidad de la capa
    const heads = arrowHeads(p).map(t => `<path d="M${t.map(([x, y]) => `${n(x)} ${n(y)}`).join(' L')} Z" fill="${p.stroke ?? p.fill ?? '#000'}"/>`);
    const wrap = (el: string) => heads.length ? `<g${attrs(l)}>${el}${heads.join('')}</g>` : el.replace('/>', `${attrs(l)}/>`);
    if (p.shape === 'line') return wrap(`<path d="M${n(p.x0)} ${n(p.y0)} L${n(p.x1)} ${n(p.y1)}" fill="none"${strokeAttrs(p.stroke ?? p.fill ?? '#000')}/>`);
    if (p.shape === 'custom') {
      const dd = p.customD ?? shapeD(p.custom ?? ''); if (!dd) return null;
      const x = Math.min(p.x0, p.x1), y = Math.min(p.y0, p.y1), w = Math.abs(p.x1 - p.x0), h = Math.abs(p.y1 - p.y0);
      // la forma de la biblioteca está en una caja de 100 × 100 y se estira a la de la capa (el trazo no se estira)
      return `<path d="${esc(dd)}" transform="matrix(${n(w / 100)} 0 0 ${n(h / 100)} ${n(x)} ${n(y)})" fill="${p.fill ?? 'none'}" fill-rule="evenodd"${p.stroke ? strokeAttrs(p.stroke) + ' vector-effect="non-scaling-stroke"' : ''}${attrs(l)}/>`;
    }
    const rec = new SvgPath(); shapeOutline(p, rec);
    const open = p.shape === 'path' && !p.path?.closed;
    return wrap(`<path d="${rec}" fill="${open ? 'none' : p.fill ?? 'none'}"${p.stroke ? strokeAttrs(p.stroke) : ''}/>`);
  };
  const textSvg = (l: TextLayer): string => {
    const p = l.props, L = l.layout(), lh = L.lh, po = (l as any).paraOffsets(L.lines) as { off: number[] };
    const left = p.boxWidth ? p.x : p.align === 'center' ? p.x - L.width / 2 : p.align === 'right' ? p.x - L.width : p.x;
    const il = p.indentLeft ?? 0, ir = p.indentRight ?? 0, ifl = p.indentFirst ?? 0;
    // línea base: el editor dibuja desde la parte de arriba de la caja de la letra
    const m = ctx2d(makeCanvas(1, 1)); m.font = l.fontString(); m.textBaseline = 'alphabetic';
    const tm = m.measureText('Hg') as any, asc = tm.emHeightAscent ?? tm.fontBoundingBoxAscent ?? p.size * 0.8;
    const tspans = L.lines.map((line: any, i: number) => {
      const ind = il + (line.first ? ifl : 0), room = L.width - (p.boxWidth ? ind + ir : 0), x0 = left + (p.boxWidth ? ind : 0);
      const lx = p.align === 'center' ? x0 + (room - line.w) / 2 : p.align === 'right' ? x0 + room - line.w : x0;
      const ty = p.y + i * lh + (lh - p.size) / 2 + po.off[i] + asc;
      return `<tspan x="${n(lx)}" y="${n(ty)}">${esc(line.text)}</tspan>`;
    }).join('');
    const deco = [p.underline ? 'underline' : '', p.strike ? 'line-through' : ''].filter(Boolean).join(' ');
    // texto girado, escalado o volteado: la misma matriz que en el editor
    const mt = l.matrix ? ` transform="matrix(${l.matrix.map(v => +v.toFixed(6)).join(' ')})"` : '';
    return `<text${mt} font-family="${esc(p.font)}, sans-serif" font-size="${n(p.size)}"${p.bold ? ' font-weight="bold"' : ''}${p.italic ? ' font-style="italic"' : ''}${p.tracking ? ` letter-spacing="${n(p.tracking / 1000 * p.size)}"` : ''}${deco ? ` text-decoration="${deco}"` : ''} fill="${p.color}" xml:space="preserve"${attrs(l)}>${tspans}</text>`;
  };
  const emit = (children: Layer[]): string[] => {
    const out: string[] = [];
    // lo que depende de lo que hay debajo (ajustes, recortes, modos propios) se combina con ello en una imagen
    let cut = -1; children.forEach((l, i) => { if (needsBelow(l)) cut = i; });
    if (cut >= 0) { const slice = children.slice(0, cut + 1); const img = image(slice, slice.filter(l => l.visible).map(l => l.name)); if (img) out.push(img); }
    for (const l of children.slice(cut + 1)) {
      if (!l.visible) continue;
      const styled = hasStyles((l as any).styles) || !!l.mask || !!(l as any).vmask;
      if (l instanceof GroupLayer) {
        if (styled) { const img = image([l], [l.name]); if (img) out.push(img); continue; }
        out.push(`<g id="${esc('g' + l.id)}"${attrs(l)}>`, ...emit(l.children).map(s => '  ' + s), '</g>');
        continue;
      }
      if (!styled && l instanceof ShapeLayer) { const s = shapeSvg(l); if (s) { out.push(s); vectors++; continue; } }
      if (isFill(l)) {
        const a = l as AdjustmentLayer, vm = a.vmask, color = a.params?.color ?? '#000';
        const pixOnly = hasStyles((l as any).styles) || !!l.mask;
        if (a.filterId === 'solidfill' && !pixOnly && (!vm || !vm.enabled)) { out.push(`<rect width="${W}" height="${H}" fill="${color}"${attrs(l)}/>`); vectors++; continue; }
        if (a.filterId === 'solidfill' && !pixOnly && vm && !vm.invert) {
          const ops = vm.subpaths.map(sp => sp.op);
          if (ops.every(o => o === undefined)) { out.push(`<path d="${vm.subpaths.map(sp => pathD(sp.pts, true)).join(' ')}" fill="${color}" fill-rule="evenodd"${attrs(l)}/>`); vectors++; continue; }
          if (ops.every(o => o === 1 || o === 2)) {
            // formas combinadas (Unir / Restar): una máscara con cada trazado en blanco (suma) o negro (resta), en orden
            const id = 'm' + l.id;
            defs.push(`<mask id="${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}">${vm.subpaths.map(sp => `<path d="${pathD(sp.pts, true)}" fill="${sp.op === 2 ? '#000' : '#fff'}"/>`).join('')}</mask>`);
            out.push(`<rect width="${W}" height="${H}" fill="${color}" mask="url(#${id})"${attrs(l)}/>`); vectors++; continue;
          }
        }
        const img = image([l], [l.name]); if (img) out.push(img); continue;
      }
      if (!styled && l instanceof TextLayer && !o.textAsImage && simpleText(l) && l.props.text.trim()) { out.push(textSvg(l)); vectors++; continue; }
      if (isRaster(l) || l instanceof TextLayer || l instanceof ShapeLayer) {
        // píxeles (fotos, pinceladas): son imagen por naturaleza; no cuentan como «convertidas»
        const pixels = l.kind === 'raster' || l.kind === 'smart';
        const img = image([l], pixels ? [] : [l.name]); if (img) out.push(img);
      }
    }
    return out;
  };
  const body = emit(d.root.children);
  const svg = `<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">\n${defs.length ? `<defs>${defs.join('')}</defs>\n` : ''}${body.join('\n')}\n</svg>\n`;
  return { svg, rasterized, vectors };
}
