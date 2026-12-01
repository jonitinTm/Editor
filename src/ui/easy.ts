// Para que cualquiera pueda usar Editor sin saber de programas de imagen:
import { t as tr } from '../i18n/i18n';
// · Buscador «¿Qué quieres hacer?» (Ctrl+K): encuentra cualquier función, herramienta o filtro con palabras normales.
// · Tareas rápidas: botones grandes para lo más habitual (mejorar foto, quitar fondo, recortar para redes…).
// · Descripción de cada herramienta en una frase.
// · Guía de primera visita.

import { app } from './app';
import { h } from './dom';
import { icon } from './icons';
import { ACTIONS, actionById } from './actions';
import { menuPaths } from './menus';

const norm = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9ñ ]+/g, ' ');

import { TOOL_DESC } from './tooldesc';
export { TOOL_DESC };

// ---- Palabras con las que la gente busca las cosas -----------------------------------------------------
const SYN: Record<string, string> = {
  removeBg: 'quitar fondo borrar fondo eliminar fondo recortar persona sin fondo transparente png',
  aiRemoveBg: 'quitar fondo borrar fondo eliminar fondo ia inteligencia artificial recortar persona transparente', aiUpscale: 'ampliar agrandar aumentar resolucion calidad ia super resolucion nitidez', aiDepthBlur: 'desenfocar fondo retrato bokeh profundidad ia camara', aiPhoto3d: 'foto 3d animada paralaje movimiento ia', aiSelTool: 'seleccionar objeto clic ia inteligente', aiSubject: 'seleccionar persona sujeto ia', aiErase: 'borrar objeto quitar persona eliminar cable mancha ia borrar algo', aiFill: 'borrar seleccion rellenar segun contenido ia eliminar', 'filter:skinSmooth': 'suavizar piel retrato cara granos manchas arrugas belleza alisar cutis', 'filter:jpegClean': 'artefactos jpeg cuadros bloques compresion whatsapp mala calidad limpiar', aiRelight: 'iluminacion luz relight iluminar foco sol lampara ia sombra', aiFog: 'niebla bruma neblina profundidad ia ambiente', aiSky: 'seleccionar cielo ia nubes', pathEffects: 'efectos de trazado fruncir engordar rugoso zigzag retorcer redondear esquinas desplazar contorno forma', traceImage: 'vectorizar calcar calco svg vector logotipo convertir en vector trazar imagen', wideAngle: 'gran angular ojo de pez lente curvado torcido paredes curvas horizonte enderezar distorsion barril', revert: 'revertir volver al original deshacer todo',
  selectSubject: 'seleccionar persona objeto sujeto principal', selectSky: 'cielo', skyReplace: 'cambiar cielo poner nubes atardecer',
  'filter:gblur': 'desenfocar difuminar borroso blur', 'filter:huesat': 'saturacion colores mas vivos tono', 'filter:bw': 'blanco y negro gris sin color monocromo',
  'filter:curves': 'brillo contraste luz', 'filter:brightness': 'brillo contraste mas claro mas oscuro iluminar', 'filter:levels': 'niveles luz contraste',
  'filter:develop': 'revelar camera raw exposicion temperatura nitidez mejorar foto', 'filter:unsharp': 'enfocar nitidez detalle', 'filter:denoise': 'quitar ruido grano',
  imageSize: 'cambiar tamaño redimensionar escalar resolucion pixeles reducir ampliar', canvasSize: 'lienzo agrandar margen borde',
  'rot90': 'girar rotar', imgRot90: 'girar rotar imagen 90', imgFlipH: 'voltear espejo reflejar', autoStraighten: 'enderezar torcida horizonte nivelar',
  export: 'guardar como jpg png webp pdf descargar exportar', save: 'guardar proyecto', social: 'instagram facebook youtube tiktok redes historia tamaño',
  contentFill: 'rellenar según contenido borrar objeto eliminar', castShadow: 'sombra proyectada suelo realista', extrude3d: '3d volumen relieve texto 3d',
  palette: 'colores paleta extraer', contrast: 'legible accesibilidad contraste texto', compare: 'antes despues comparar original',
  timelapse: 'video proceso historial gif', layerStyle: 'sombra borde trazo resplandor efecto estilo bisel', newLayer: 'capa nueva', undo: 'deshacer volver atras',
  liquify: 'licuar adelgazar deformar cara', variations: 'colores variaciones tono', focusStack: 'enfoque apilar macro',
  filterGallery: 'efectos artisticos acuarela dibujo lapiz', 'filter:pencilsketch': 'dibujo lapiz boceto', 'filter:watercolor': 'acuarela pintura',
  cropSel: 'recortar seleccion', trim: 'recortar bordes', 'filter:vignette': 'viñeta bordes oscuros',
};
type Entry = { id: string; label: string; path: string; kind: 'action' | 'tool'; hay: string; run: () => void; enabled: () => boolean; keys?: string };
function entries(): Entry[] {
  const paths = menuPaths(), out: Entry[] = [];
  for (const a of ACTIONS) {
    const path = paths.get(a.id) ?? '';
    if (!path && !SYN[a.id]) continue; // acciones internas sin sitio en los menús
    out.push({ id: a.id, label: a.label.replace(/…$/, ''), path, kind: 'action', hay: norm(`${a.label} ${path} ${SYN[a.id] ?? ''} ${tr(a.label)} ${path.split(' › ').map(tr).join(' ')}`), run: a.run, enabled: () => (a.enabled ? a.enabled() : true), keys: a.keys?.[0] });
  }
  for (const t of app.tools.values()) {
    if (['transform', 'puppet', 'warp', 'perspWarp', 'vanish'].includes(t.id)) continue;
    out.push({ id: 'tool:' + t.id, label: t.name, path: 'Herramienta' + (TOOL_DESC[t.id] ? ' · ' + TOOL_DESC[t.id] : ''), kind: 'tool', hay: norm(`${t.name} herramienta ${TOOL_DESC[t.id] ?? ''} ${tr(t.name)} ${tr('Herramienta')} ${tr(TOOL_DESC[t.id] ?? '')}`), run: () => app.setTool(t.id), enabled: () => !!app.doc, keys: t.key });
  }
  return out;
}
export function searchEntries(q: string, list = entries()): Entry[] {
  const words = norm(q).split(' ').filter(Boolean); if (!words.length) return [];
  const scored: [number, Entry][] = [];
  for (const e of list) {
    const tokens = e.hay.split(' ');
    let s = 0, ok = true;
    for (const w of words) {
      const exact = tokens.some(t => t === w), pre = tokens.some(t => t.startsWith(w)), sub = e.hay.includes(w);
      if (!pre && !sub) { ok = false; break; }
      s += exact ? 3 : pre ? 2 : 1;
    }
    if (!ok) continue;
    const L = norm(tr(e.label));
    const nq = norm(q).trim();
    if (L.trim() === nq) s += 8; else if (L.startsWith(nq)) s += 4; else if (L.includes(words[0])) s += 2;
    if (e.kind === 'action' && !e.path.startsWith('Filtro')) s += 0.5;
    scored.push([s, e]);
  }
  return scored.sort((a, b) => b[0] - a[0]).map(x => x[1]).slice(0, 30);
}

// ---- Buscador --------------------------------------------------------------------------------------------
let openEl: HTMLElement | null = null;
export function openSearch() {
  if (openEl) { (openEl.querySelector('input') as HTMLInputElement)?.focus(); return; }
  const list = entries();
  const input = h('input', { type: 'search', class: 'cmd-input', placeholder: '¿Qué quieres hacer? (p. ej.: quitar fondo, girar, blanco y negro…)', autocomplete: 'off', enterkeyhint: 'go' }) as HTMLInputElement;
  const res = h('div', { class: 'cmd-results', role: 'listbox' });
  const tips = h('div', { class: 'cmd-tips' }, ...['quitar fondo', 'mejorar foto', 'recortar', 'texto', 'blanco y negro', 'desenfocar', 'tamaño', 'sombra'].map(t => { const b = h('button', { class: 'chip', type: 'button' }, t); b.onclick = () => { input.value = b.textContent || t; render(); input.focus(); }; return b; }));
  const box = h('div', { class: 'cmd-box' }, h('div', { class: 'cmd-top' }, h('span', { class: 'cmd-ico', html: icon('search') }), input, h('button', { class: 'btn icon-btn', type: 'button', title: 'Cerrar (Esc)', html: icon('close'), onclick: () => close() })), tips, res);
  const overlay = h('div', { class: 'cmd-overlay' }, box);
  overlay.addEventListener('pointerdown', e => { if (e.target === overlay) close(); });
  let items: Entry[] = [], sel = 0;
  const run = (e: Entry) => { if (!e.enabled()) { app.toast(app.doc ? 'Ahora no se puede: elige antes una capa o una selección adecuada' : 'Abre o crea antes una imagen', 'warn'); return; } close(); setTimeout(() => e.run(), 0); };
  const render = () => {
    items = input.value.trim() ? searchEntries(input.value, list) : QUICK.map(q => list.find(e => e.id === q)!).filter(Boolean);
    sel = 0; res.innerHTML = '';
    if (!items.length) res.append(h('div', { class: 'cmd-empty' }, 'No encuentro nada con esas palabras. Prueba con otras (por ejemplo «borrar» en vez de «eliminar»).'));
    items.forEach((e, i) => {
      const row = h('div', { class: 'cmd-item' + (i === sel ? ' on' : '') + (e.enabled() ? '' : ' off'), role: 'option' },
        h('span', { class: 'cmd-label' }, e.label), h('span', { class: 'cmd-path' }, e.path), e.keys ? h('kbd', {}, e.keys) : null);
      row.onclick = () => run(e); row.onpointerenter = () => { sel = i; mark(); };
      res.append(row);
    });
    tips.style.display = input.value.trim() ? 'none' : '';
  };
  const mark = () => [...res.children].forEach((c, i) => c.classList.toggle('on', i === sel));
  input.addEventListener('input', render);
  input.addEventListener('keydown', e => {
    e.stopPropagation();
    if (e.key === 'ArrowDown') { sel = Math.min(items.length - 1, sel + 1); mark(); res.children[sel]?.scrollIntoView({ block: 'nearest' }); e.preventDefault(); }
    else if (e.key === 'ArrowUp') { sel = Math.max(0, sel - 1); mark(); res.children[sel]?.scrollIntoView({ block: 'nearest' }); e.preventDefault(); }
    else if (e.key === 'Enter') { if (items[sel]) run(items[sel]); e.preventDefault(); }
    else if (e.key === 'Escape') close();
  });
  const close = () => { overlay.remove(); openEl = null; };
  document.body.append(overlay); openEl = overlay;
  render(); setTimeout(() => input.focus(), 30);
}
/** Lo que se ofrece antes de escribir nada. */
const QUICK = ['templates', 'open', 'new', 'removeBg', 'filter:develop', 'social', 'export', 'tool:text', 'tool:crop', 'tool:remove', 'imageSize'];

// ---- Tareas rápidas ----------------------------------------------------------------------------------------
type Task = { label: string; ic: string; desc: string; run: () => void | Promise<void>; needDoc?: boolean };
const act = (id: string) => () => { const a = actionById.get(id); if (!a) return; if (a.enabled && !a.enabled()) { app.toast('Ahora no se puede: elige antes la capa adecuada (por ejemplo, la de la foto)', 'warn'); return; } return a.run(); };
const tool = (id: string, hint: string) => () => { app.setTool(id); app.toast(hint); };
export const TASKS: Task[] = [
  { label: 'Abrir una foto', ic: 'folder', desc: 'Desde tu equipo o el móvil', run: act('open') },
  { label: 'Usar una plantilla', ic: 'comps', desc: 'Posts, historias, invitaciones…', run: act('templates') },
  { label: 'Hacer un collage', ic: 'swatches', desc: 'Varias fotos juntas', run: act('collage') },
  { label: 'Texturas para juegos', ic: 'swatches', desc: 'Ladrillo, piedra, madera… repetibles', run: act('texGen') },
  { label: 'Hacer pixel art', ic: 'pixel', desc: 'Dibujos de píxeles con paletas listas', run: act('newPixelArt') },
  { label: 'Mejorar la foto', ic: 'magic', desc: 'Luz y color automáticos', needDoc: true, run: () => autoEnhance() },
  { label: 'Quitar el fondo (IA)', ic: 'removeBg', desc: 'Deja solo a la persona u objeto', needDoc: true, run: act('aiRemoveBg') },
  { label: 'Cambiar el fondo', ic: 'image', desc: 'Pon a la persona sobre otra foto o un color', run: act('changeBg') },
  { label: 'Ampliar con IA', ic: 'resize', desc: 'Más grande sin perder nitidez', needDoc: true, run: act('aiUpscale') },
  { label: 'Foto 3D animada', ic: 'magic', desc: 'La foto cobra volumen (IA)', needDoc: true, run: act('aiPhoto3d') },
  { label: 'Borrar algo', ic: 'remove', desc: 'Pinta encima y desaparece (IA)', needDoc: true, run: tool('remove', 'Pinta sobre lo que quieras borrar y suelta') },
  { label: 'Recortar', ic: 'crop', desc: 'Encuadra o cambia la proporción', needDoc: true, run: tool('crop', 'Arrastra los bordes del marco y pulsa ✓ (o Intro)') },
  { label: 'Foto de perfil redonda', ic: 'marqueeEllipse', desc: 'Recorta en círculo con fondo transparente', needDoc: true, run: act('circleCrop') },
  { label: 'Marca de agua', ic: 'text', desc: 'Tu nombre o © en una esquina o repetido', needDoc: true, run: act('watermark') },
  { label: 'Para redes', ic: 'share', desc: 'Instagram, historias, YouTube…', needDoc: true, run: act('social') },
  { label: 'Añadir texto', ic: 'text', desc: 'Toca donde quieras escribir', needDoc: true, run: tool('text', 'Toca o haz clic donde quieras escribir') },
  { label: 'Efectos de texto', ic: 'fx', desc: 'Neón, 3D, dorado…', needDoc: true, run: act('textFx') },
  { label: 'Desenfocar el fondo', ic: 'drop', desc: 'Efecto retrato con IA', needDoc: true, run: act('aiDepthBlur') },
  { label: 'Suavizar la piel', ic: 'drop', desc: 'Retrato más limpio, sin parecer plástico', needDoc: true, run: act('filter:skinSmooth') },
  { label: 'Blanco y negro', ic: 'contrast', desc: 'Con ajuste de cada color', needDoc: true, run: act('filter:bw') },
  { label: 'Enderezar', ic: 'ruler', desc: 'Si la foto salió torcida', needDoc: true, run: act('autoStraighten') },
  { label: 'Cambiar el cielo', ic: 'cloud', desc: 'Atardecer, nubes, noche…', needDoc: true, run: act('skyReplace') },
  { label: 'Efectos artísticos', ic: 'brush', desc: 'Acuarela, lápiz, óleo…', needDoc: true, run: act('filterGallery') },
  { label: 'Cambiar el tamaño', ic: 'resize', desc: 'Más pequeña o más grande', needDoc: true, run: act('imageSize') },
  { label: 'Guardar / descargar', ic: 'download', desc: 'JPG, PNG, PDF…', needDoc: true, run: act('export') },
  { label: 'Compartir', ic: 'share', desc: 'WhatsApp, Instagram, correo…', needDoc: true, run: act('shareImage') },
];
/** Tareas de cada espacio de trabajo: salen primero en «Tareas rápidas» cuando estás en ese espacio. */
/** Pincel y el menú de simetría abierto (espejo, radial, mandala) junto a la barra de opciones. */
const symmetry = () => () => {
  app.setTool('brush');
  const d = ((app.tool as any)?.options ?? []).find((o: any) => o.key === 'symmetry');
  const anchor = document.querySelector<HTMLElement>('.options-bar, .optionsbar, .opts') ?? document.body;
  if (d) import('./optionsbar').then(m => m.pinMenu(anchor, d, 'brush')); else app.toast('Elige la simetría en la barra de opciones del pincel');
};
export const WS_TASKS: Record<string, Task[]> = {
  photo: [
    { label: 'Cambiar el fondo', ic: 'image', desc: 'Pon a la persona sobre otra foto o un color', run: act('changeBg') },
    { label: 'Todas las redes a la vez', ic: 'share', desc: 'Instagram, TikTok, YouTube… en un ZIP', needDoc: true, run: act('magicResize') },
    { label: 'Pegatina', ic: 'marqueeEllipse', desc: 'Con borde blanco y sombra, en PNG', needDoc: true, run: act('sticker') },
    { label: 'Antes y después', ic: 'swap', desc: 'Las dos versiones lado a lado', needDoc: true, run: act('beforeAfter') },
    { label: 'Foto en movimiento', ic: 'film', desc: 'Que se mueva solo el agua o el cielo', needDoc: true, run: act('cinemagraph') },
  ],
  illustration: [
    { label: 'Lienzo nuevo', ic: 'brush', desc: 'Para dibujar y pintar', run: act('wsNew') },
    { label: 'Dibujar con simetría', ic: 'symmetry', desc: 'Espejo, radial o mandala', needDoc: true, run: symmetry() },
    { label: 'Perspectiva', ic: 'persp', desc: 'Líneas de fuga para calles y edificios', needDoc: true, run: act('assist:p2') },
    { label: 'Imagen de referencia', ic: 'reference', desc: 'Una foto flotante para copiar de ella', run: act('reference') },
    { label: 'Rampa de color', ic: 'palette', desc: 'Sombras y luces que combinan', needDoc: true, run: act('colorRamp') },
    { label: 'Fusión entre dos formas', ic: 'shape', desc: 'Pasos intermedios de forma y color', needDoc: true, run: act('vecBlend') },
    { label: 'Repetir en círculo', ic: 'symmetry', desc: 'Flores, mandalas y logotipos', needDoc: true, run: act('vecRepeatRadial') },
  ],
  anim: [
    { label: 'Animación nueva', ic: 'film', desc: 'Fotograma a fotograma', run: act('wsNew') },
    { label: 'Animar con huesos', ic: 'puppet', desc: 'Un personaje por piezas que se mueve solo', needDoc: true, run: act('rig') },
    { label: 'Animaciones rápidas', ic: 'play', desc: 'Rebotar, flotar, latir… en un toque', needDoc: true, run: act('animPresets') },
    { label: 'Partículas y efectos', ic: 'magic', desc: 'Fuego, magia, nieve, explosiones…', run: act('particles') },
    { label: 'Cámara 2D', ic: 'frame', desc: 'Acercar y recorrer la escena', needDoc: true, run: act('camera2d') },
    { label: 'Sonido y voz', ic: 'music', desc: 'Música, efectos y bocas que hablan', needDoc: true, run: act('animSound') },
    { label: 'Exportar GIF o vídeo', ic: 'download', desc: 'También hoja de sprites para juegos', needDoc: true, run: act('animExport') },
  ],
  pixel: [
    { label: 'Pixel art nuevo', ic: 'pixel', desc: 'Con paletas listas', run: act('newPixelArt') },
    { label: 'Contorno de 1 píxel', ic: 'marqueeRect', desc: 'El borde de los sprites', needDoc: true, run: act('outline1px') },
    { label: 'Rotar sin píxeles sueltos', ic: 'rotateView', desc: 'Girar un sprite sin romperlo', needDoc: true, run: act('rotSprite') },
    { label: 'Rampa de color', ic: 'palette', desc: 'Sombras y luces de la paleta', needDoc: true, run: act('colorRamp') },
    { label: 'Animar el sprite', ic: 'film', desc: 'Fotogramas y papel cebolla', needDoc: true, run: act('animDock') },
    { label: 'Exportar nítido', ic: 'download', desc: 'Ampliado sin bordes borrosos', needDoc: true, run: act('pixelExport') },
  ],
  game: [
    { label: 'Texturas para juegos', ic: 'swatches', desc: 'Ladrillo, piedra, madera… repetibles', run: act('texGen') },
    { label: 'Mapa de tiles', ic: 'terrain', desc: 'Niveles con tu tileset y terrenos automáticos', needDoc: true, run: act('tileMap') },
    { label: 'Interfaz del juego', ic: 'gamepad', desc: 'Botones, barras de vida, paneles…', run: act('gameUi') },
    { label: 'Partículas y efectos', ic: 'magic', desc: 'Fuego, magia, nieve, explosiones…', run: act('particles') },
    { label: 'Iconos de la app', ic: 'image', desc: 'Android, iPhone, web y Steam de una vez', needDoc: true, run: act('iconSet') },
    { label: 'Cortar hoja de sprites', ic: 'slice', desc: 'Separar los fotogramas de una imagen', needDoc: true, run: act('sliceSheet') },
  ],
  audio: [
    { label: 'Estudio de sonido', ic: 'music', desc: 'Grabar, cortar y mejorar sonidos', run: act('audioStudio') },
    { label: 'Efectos para juegos', ic: 'gamepad', desc: 'Monedas, saltos, láseres… al momento', run: act('audioStudio') },
    { label: 'Sonido de la animación', ic: 'film', desc: 'Música o voz bajo los fotogramas', needDoc: true, run: act('animSound') },
  ],
};
export function quickTasks() {
  const overlay = h('div', { class: 'cmd-overlay' });
  const close = () => overlay.remove();
  const item = (t: Task) => {
    const b = h('button', { class: 'qt-item', type: 'button' }, h('span', { class: 'qt-ico', html: icon(t.ic) || icon('magic') }), h('b', {}, t.label), h('span', { class: 'qt-desc' }, t.desc));
    if (t.needDoc && !app.doc) b.classList.add('off');
    b.onclick = () => { if (t.needDoc && !app.doc) { app.toast('Abre o crea antes un documento', 'warn'); return; } close(); setTimeout(() => t.run(), 0); };
    return b;
  };
  // primero lo del espacio de trabajo en el que estás; después, lo de siempre
  let ws = 'photo'; try { ws = localStorage.getItem('editor.workspace') || 'photo'; } catch { /* */ }
  const mine = WS_TASKS[ws] ?? [], names: Record<string, string> = { photo: 'Fotografía', illustration: 'Ilustración', anim: 'Animación 2D', pixel: 'Pixel art', game: 'Videojuegos', audio: 'Audio' };
  const body = h('div', { class: 'qt-body' });
  if (mine.length) body.append(h('div', { class: 'qt-sec' }, names[ws] ?? ''), h('div', { class: 'qt-grid' }, ...mine.map(item)), h('div', { class: 'qt-sec' }, 'Más tareas'));
  body.append(h('div', { class: 'qt-grid' }, ...TASKS.map(item)));
  const box = h('div', { class: 'cmd-box qt-box' }, h('div', { class: 'cmd-top' }, h('b', { class: 'qt-title' }, '¿Qué quieres hacer?'), h('button', { class: 'btn', type: 'button', onclick: () => { close(); openSearch(); } }, 'Buscar otra cosa…'), h('button', { class: 'btn icon-btn', type: 'button', title: 'Cerrar', html: icon('close'), onclick: close })), body);
  overlay.append(box); overlay.addEventListener('pointerdown', e => { if (e.target === overlay) close(); });
  overlay.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
  document.body.append(overlay);
}
/** Mejora automática: tono, color y un poco de intensidad, en un solo paso. */
export async function autoEnhance() {
  const d = app.doc; if (!d) return;
  const { FILTERS } = await import('../filters/registry'); const ops = await import('./ops');
  const l = d.activeRaster(); if (!l) { app.toast('Elige una capa de imagen', 'warn'); return; }
  const n0 = d.history.index;
  for (const id of ['autotone', 'autocolor']) await ops.applyFilterDirect(FILTERS.find(f => f.id === id)!);
  const vib = FILTERS.find(f => f.id === 'vibrance'); if (vib) await ops.applyFilterDirect(vib, { vibrance: 20, sat: 0 });
  // los pasos quedan como uno solo
  const hs = d.history; if (hs.index > n0 + 1) { const last = hs.steps[hs.index]; hs.steps.splice(n0 + 1, hs.index - n0); hs.steps.splice(n0 + 1, 0, { ...last, name: 'Mejorar la foto' }); hs.index = n0 + 1; app.emit('doc'); }
  app.toast('Foto mejorada. Usa Vista › Comparar antes/después para verlo (o Ctrl+Z para deshacer)');
}
/** Efecto retrato: el sujeto queda nítido y el fondo se desenfoca, en una capa aparte. */
export async function blurBackground() {
  const d = app.doc; if (!d) return;
  const ops = await import('./ops'), { FILTERS } = await import('../filters/registry');
  if (!d.activeRaster()) { app.toast('Elige una capa de imagen', 'warn'); return; }
  app.toast('Buscando a la persona u objeto…');
  await ops.selectSubjectOp();
  if (!d.selection.mask) { app.toast('No encuentro un sujeto claro', 'warn'); return; }
  d.selection.invert(); d.selection.feather(4);
  await ops.applyFilterDirect(FILTERS.find(f => f.id === 'gblur')!, { radius: Math.max(6, Math.round(Math.min(d.width, d.height) / 90)) });
  d.selection.clear(); d.invalidate(); d.commit('Desenfocar el fondo');
}

// ---- Guía de primera visita -----------------------------------------------------------------------------
const TOUR_KEY = 'editor.tourDone';
let tourShown = false;
export function maybeTour() { if (tourShown) return; try { if (localStorage.getItem(TOUR_KEY)) return; } catch { return; } tourShown = true; setTimeout(startTour, 600); }
export function startTour() {
  const narrow = window.innerWidth <= 700;
  const steps: [string, string, string][] = [
    ['.toolbar', 'Herramientas', 'Aquí están las herramientas: pincel, borrar, recortar, texto… Mantén pulsado (o clic derecho) un botón con triángulo para ver más.'],
    ['.top-quick', 'Tareas rápidas', 'Lo más habitual en un toque: mejorar la foto, quitar el fondo, recortar para redes, añadir texto…'],
    ['.top-search', 'Buscar', 'Si no sabes dónde está algo, búscalo con tus palabras: «quitar fondo», «girar», «más brillo»…'],
    ['.top-undo', 'Deshacer y rehacer', 'Si algo no te gusta, vuelve atrás con esta flecha (y adelante con la otra). Puedes deshacer muchos pasos.'],
    [narrow ? '.side-handle' : '.side', 'Capas y paneles', narrow ? 'Desliza el dedo desde el borde derecho hacia la izquierda (o toca esta pestaña) para abrir las capas, el color y el historial. Desliza hacia la derecha para cerrarlos.' : 'Capas, colores, propiedades e historial. Cada pestaña es un panel.'],
  ];
  let i = 0;
  const bubble = h('div', { class: 'tour-bubble' }), ring = h('div', { class: 'tour-ring' }), shade = h('div', { class: 'tour-shade' });
  const end = () => { bubble.remove(); ring.remove(); shade.remove(); try { localStorage.setItem(TOUR_KEY, '1'); } catch { /* */ } };
  const show = () => {
    const [sel, title, text] = steps[i], el = document.querySelector(sel) as HTMLElement | null;
    if (sel === '.side-handle') try { localStorage.setItem('editor.swipeHint', '1'); } catch { /* la guía ya lo explica */ }
    if (!el || el.getBoundingClientRect().width === 0) { if (++i < steps.length) show(); else end(); return; }
    const r = el.getBoundingClientRect();
    Object.assign(ring.style, { left: r.left - 4 + 'px', top: r.top - 4 + 'px', width: r.width + 8 + 'px', height: Math.min(r.height, window.innerHeight - r.top - 8) + 8 + 'px' });
    bubble.innerHTML = '';
    bubble.append(h('b', {}, `${title} (${i + 1}/${steps.length})`), h('p', {}, text),
      h('div', { class: 'tour-btns' }, h('button', { class: 'btn', type: 'button', onclick: end }, 'Saltar'), h('button', { class: 'btn primary', type: 'button', onclick: () => { if (++i < steps.length) show(); else end(); } }, i < steps.length - 1 ? 'Siguiente' : 'Entendido')));
    // la burbuja al lado del elemento, sin salirse de la pantalla
    const bw = Math.min(300, window.innerWidth - 24);
    let left = r.right + 12, top = r.top;
    if (left + bw > window.innerWidth - 8) left = Math.max(12, r.left - bw - 12);
    if (left < 12 || r.width > window.innerWidth * 0.6) { left = Math.max(12, Math.min(window.innerWidth - bw - 12, r.left + r.width / 2 - bw / 2)); top = r.bottom + 12; }
    if (top + 170 > window.innerHeight) top = Math.max(12, r.top - 180);
    Object.assign(bubble.style, { left: left + 'px', top: Math.max(12, Math.min(top, window.innerHeight - 190)) + 'px', width: bw + 'px' });
  };
  document.body.append(shade, ring, bubble); show();
  // tocar en cualquier otro sitio cierra la guía (no bloquea nada)
  setTimeout(() => document.addEventListener('pointerdown', function out(e) { if (!bubble.contains(e.target as Node)) { end(); document.removeEventListener('pointerdown', out, true); } }, true), 0);
}
