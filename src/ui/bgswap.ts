// Cambiar el fondo, pensado sobre todo para el móvil: se quita el fondo de la foto y, con un toque, se pone detrás
// otra foto (escalada para cubrir todo), un color, la misma foto desenfocada o nada (transparente). Antes había que
// quitar el fondo, añadir la otra foto como capa (quedaba encima y tapaba a la persona) y arrastrar las capas para
// cambiar el orden, algo casi imposible con el dedo.
// La persona u objeto queda en su capa con una máscara (no se borra nada) y el fondo nuevo en una capa debajo.
import { app } from './app';
import { h } from './dom';
import { icon } from './icons';
import { showDialog } from './dialog';
import { ctx2d, makeCanvas } from '../core/canvas';
import { Layer, RasterLayer, GroupLayer, isRaster } from '../core/layers';
import type { EditorDocument } from '../core/document';

const ASK_KEY = 'editor.bgswap.ask';
/** ¿Se pregunta qué poner detrás después de quitar el fondo? (se puede apagar en la propia ventana) */
export function askAfterCutout() { try { return localStorage.getItem(ASK_KEY) !== '0'; } catch { return true; } }

/** Capa con la foto a recortar: la activa si es de píxeles; si no, la de más arriba que se vea. */
function subjectLayer(d: EditorDocument): RasterLayer | null {
  const a = d.active;
  if (a && isRaster(a) && a.kind !== 'text' && a.kind !== 'shape') return a as RasterLayer;
  const all = d.allLayers().filter(l => isRaster(l) && l.kind !== 'text' && l.kind !== 'shape' && l.isVisibleInTree());
  return (all.pop() as RasterLayer | undefined) ?? null;
}
/** ¿La capa ya tiene el fondo quitado (una máscara que oculta una parte apreciable)? */
function isCutOut(l: Layer) {
  const m = l.mask; if (!m || !m.enabled || m.isFull()) return false;
  const s = makeCanvas(64, 64), x = ctx2d(s); x.drawImage(m.canvas, 0, 0, 64, 64);
  const a = x.getImageData(0, 0, 64, 64).data; let hid = 0; for (let i = 3; i < a.length; i += 4) if (a[i] < 128) hid++;
  return hid > 64 * 64 * 0.04;
}

/** Quita el fondo de la capa: con IA si se puede (mejor borde, pelo…); si no hay IA o no se acepta descargarla, con el
 *  método sin IA. Devuelve true si se ha quitado. */
export async function cutout(l: RasterLayer): Promise<boolean> {
  const d = app.doc!; d.setActive(l, false);
  const before = d.history.steps[d.history.index];
  try { const ai = await import('../ai/aitools'); await ai.aiRemoveBackground({ ask: false }); } catch (e) { console.warn(e); }
  if (d.history.steps[d.history.index] !== before && isCutOut(l)) return true;
  const ops = await import('./ops');
  await ops.removeBackground({ ask: false });
  return d.history.steps[d.history.index] !== before && isCutOut(l);
}

/** Inserta `bg` justo debajo de `subject` (en el mismo grupo). */
function insertBelow(d: EditorDocument, subject: Layer, bg: Layer) {
  const parent = (subject.parent ?? d.root) as GroupLayer, i = parent.children.indexOf(subject);
  parent.add(bg, Math.max(0, i));
}
/** Dibuja `img` cubriendo todo el lienzo (como «cover»: sin bandas, recortando lo que sobre), centrada. */
function cover(c: HTMLCanvasElement, img: CanvasImageSource & { width: number; height: number }) {
  const k = Math.max(c.width / img.width, c.height / img.height), w = img.width * k, hh = img.height * k;
  const x = ctx2d(c); x.imageSmoothingQuality = 'high'; x.drawImage(img, (c.width - w) / 2, (c.height - hh) / 2, w, hh);
}
function finish(d: EditorDocument, subject: Layer, bg: RasterLayer, name: string) {
  bg.touch(); insertBelow(d, subject, bg);
  d.setActive(subject, false); d.editMask = false;
  d.invalidate(); d.commit(name);
  app.setTool('move');
}

/** Pone detrás de la persona otra foto (de la galería o del equipo), escalada para cubrir el lienzo. */
export async function photoBehind(subject: Layer, file?: File) {
  const d = app.doc; if (!d) return;
  const io = await import('../io/files');
  const f = file ?? (await io.pickFiles('image/*', false))[0]; if (!f) return;
  let img: HTMLCanvasElement;
  try { img = await io.imageToCanvas(f); } catch { app.toast(`No se pudo leer ${f.name}`, 'warn'); return; }
  const bg = new RasterLayer(io.baseName(f.name) || 'Fondo nuevo', d.width, d.height); cover(bg.canvas, img);
  finish(d, subject, bg, 'Poner otra foto de fondo');
  app.toast('Fondo cambiado. Arrastra para colocar a la persona u objeto (Ctrl+T o Transformar para cambiar su tamaño)');
}
/** Pone detrás un color liso. */
export function colorBehind(subject: Layer, color: string) {
  const d = app.doc; if (!d) return;
  const bg = new RasterLayer('Fondo de color', d.width, d.height), x = ctx2d(bg.canvas); x.fillStyle = color; x.fillRect(0, 0, d.width, d.height);
  finish(d, subject, bg, 'Poner un color de fondo');
}
/** Pone detrás la misma foto, muy desenfocada (efecto retrato). */
export function blurBehind(subject: RasterLayer) {
  const d = app.doc; if (!d) return;
  // desenfoque rápido y que funciona en todos los navegadores: reducir mucho y volver a ampliar con suavizado, dos veces
  const src = subject.fullContent(), k = Math.max(4, Math.round(Math.max(d.width, d.height) / 48));
  const small = makeCanvas(Math.max(1, Math.round(d.width / k)), Math.max(1, Math.round(d.height / k)));
  const sx = ctx2d(small); sx.imageSmoothingQuality = 'high'; sx.drawImage(src.canvas, src.x / k, src.y / k, src.canvas.width / k, src.canvas.height / k);
  const mid = makeCanvas(small.width * 4, small.height * 4), mx = ctx2d(mid); mx.imageSmoothingQuality = 'high'; mx.drawImage(small, 0, 0, mid.width, mid.height);
  const tiny = makeCanvas(small.width, small.height), tx = ctx2d(tiny); tx.imageSmoothingQuality = 'high'; tx.drawImage(mid, 0, 0, tiny.width, tiny.height);
  const bg = new RasterLayer('Fondo desenfocado', d.width, d.height), x = ctx2d(bg.canvas); x.imageSmoothingQuality = 'high';
  x.drawImage(tiny, 0, 0, d.width, d.height);
  finish(d, subject, bg, 'Fondo desenfocado');
}
/** Retocar el borde: se pinta en la máscara (negro oculta, blanco recupera) con un pincel suave. */
export function refineEdge(subject: Layer) {
  const d = app.doc; if (!d || !subject.mask) return;
  d.setActive(subject, false); d.editMask = true; d.changed();
  app.setTool('brush'); app.setColors('#000000', '#ffffff');
  const sz = Math.max(8, Math.round(Math.min(d.width, d.height) / 25));
  app.setOpt('brush', 'size', sz); app.setOpt('brush', 'hardness', 60); app.setOpt('brush', 'opacity', 100);
  app.toast('Pinta con «Ocultar» lo que sobre y con «Mostrar» lo que falte. «Capa» para terminar');
}

const SWATCHES = ['#ffffff', '#000000', '#f2f2f2', '#1d2a44', '#f4d9c6', '#ffd400', '#e63946', '#2a9d8f', '#4361ee', '#8e44ad'];

/** Ventana «¿Qué pongo detrás?» después de quitar el fondo. */
export function backgroundChoices(subject: RasterLayer) {
  const card = (ic: string, title: string, desc: string, run: () => void) => {
    const b = h('button', { class: 'qt-item', type: 'button' }, h('span', { class: 'qt-ico', html: icon(ic) }), h('b', {}, title), h('span', { class: 'qt-desc' }, desc));
    b.onclick = () => { dlg.close(); setTimeout(run, 0); }; return b;
  };
  const sw = (c: string) => { const b = h('button', { class: 'bgs-sw', type: 'button', title: c, 'aria-label': c }); b.style.background = c; b.onclick = () => { dlg.close(); colorBehind(subject, c); }; return b; };
  const custom = h('input', { type: 'color', value: '#88aacc', class: 'bgs-pick', title: 'Otro color' }) as HTMLInputElement;
  custom.onchange = () => { dlg.close(); colorBehind(subject, custom.value); };
  const ask = h('input', { type: 'checkbox' }) as HTMLInputElement; ask.checked = !askAfterCutout();
  ask.onchange = () => { try { localStorage.setItem(ASK_KEY, ask.checked ? '0' : '1'); } catch { /* */ } };
  const body = [
    h('div', { class: 'hint' }, 'La persona u objeto queda en su capa (con una máscara: no se ha borrado nada). Elige qué poner detrás:'),
    h('div', { class: 'qt-grid bgs-grid' },
      card('image', 'Otra foto', 'De la galería o del equipo, detrás', () => photoBehind(subject)),
      card('drop', 'Desenfocado', 'La misma foto, borrosa detrás (retrato)', () => blurBehind(subject)),
      card('brush', 'Retocar el borde', 'Pinta para quitar o recuperar zonas', () => refineEdge(subject)),
      card('download', 'Transparente', 'Sin fondo: guárdala como PNG', () => { app.toast('Sin fondo. Guárdala como PNG (Archivo › Exportar) para conservar la transparencia'); })),
    h('div', { class: 'bgs-sec' }, 'O un color:'),
    h('div', { class: 'bgs-sws' }, ...SWATCHES.map(sw), custom),
    h('label', { class: 'bgs-ask' }, ask, ' No volver a preguntar al quitar el fondo (está en Tareas › Cambiar el fondo)'),
  ];
  const dlg = showDialog({ title: 'Fondo quitado: ¿qué pongo detrás?', body, okLabel: 'Dejarlo así', cancelLabel: null, width: 460 });
  dlg.form.classList.add('bgs-dlg');
}

/** Tarea «Cambiar el fondo»: abre una foto si no hay ninguna, quita el fondo y pregunta qué poner detrás. */
export async function changeBackground() {
  if (!app.doc) {
    const io = await import('../io/files'), f = (await io.pickFiles('image/*', false))[0]; if (!f) return;
    const ops = await import('./ops'); await ops.openFiles([f]);
    if (!app.doc) return;
  }
  const d = app.doc!, l = subjectLayer(d);
  if (!l) { app.toast('No hay ninguna foto en el documento', 'warn'); return; }
  if (!isCutOut(l) && !(await cutout(l))) { app.toast('No se ha podido separar el fondo: prueba con Selección rápida y luego Añadir máscara', 'warn'); return; }
  backgroundChoices(l);
}
/** Después de quitar el fondo desde el menú o el panel: pregunta qué poner detrás (si no se ha apagado). */
export function afterCutout(l: Layer) {
  if (!askAfterCutout() || !isRaster(l)) return;
  backgroundChoices(l as RasterLayer);
}
