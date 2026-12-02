// Catálogo de acciones: cada una tiene nombre, atajo y qué hace.
import { isNative } from '../platform/native';
import { assist, setAssist } from '../tools/assist';
import { t as tr } from '../i18n/i18n';
import '../filters/matchsrc';
// Menús y teclado se construyen a partir de esta lista.

import { app } from './app';
import * as ops from './ops';
// Las ventanas (dialogs.ts) no se cargan al abrir la app: se cargan la primera vez que se abre una, o en segundo
// plano cuando la app está libre (ver preloadDialogs). Mientras tanto, dlg.x(...) espera a que estén.
import { lazyModule } from './lazy';
type DlgMod = typeof import('./dialogs');
let dlgMod: DlgMod | null = null;
export const loadDialogs = () => Promise.all([import('./dialogs'), import('../filters/registry').then(r => r.loadFilterImpls()), ops.preloadFilterWorker()]).then(([m]) => (dlgMod = m));
const dlg = new Proxy({} as DlgMod, { get: (_t, k: string) => (...a: any[]) => dlgMod ? (dlgMod as any)[k](...a) : loadDialogs().then(m => (m as any)[k](...a)) });
import * as cmpv from './compare';
const uniq = lazyModule(() => import('./unique'));
const s3d = lazyModule(() => import('./shadow3d'));
import * as more from './more';
import * as more2 from './more2';
import * as more3 from './more3';
const cr = lazyModule(() => import('./create'));
import * as ai from '../ai/aitools';

import { FILTERS } from '../filters/registry';
import { quickTransform, TransformTool } from '../tools/transform';
import * as io from '../io/files';
import { promptDialog } from './dialog';
import { liquifyDialog } from './liquify';
import { recordAction } from './macros';
import { refineDialog } from './refine';
import { isParametric, hasStyles, BLEND_MODES, GroupLayer } from '../core/layers';

export interface Action {
  id: string;
  label: string;
  /** Atajos en formato "Ctrl+Shift+Z". El primero es el que se muestra. */
  keys?: string[];
  run: () => void;
  enabled?: () => boolean;
  checked?: () => boolean;
}

const hasDoc = () => !!app.doc;
const hasLayer = () => !!app.doc?.active;

/** Letras de Alt+Mayús+letra para los modos de fusión (las mismas que en Photoshop). */
const BLEND_KEYS: [string, string][] = [['N', 'source-over'], ['I', 'dissolve'], ['K', 'darken'], ['M', 'multiply'], ['B', 'color-burn'], ['A', 'linear-burn'], ['G', 'lighten'], ['S', 'screen'], ['D', 'color-dodge'], ['W', 'lighter'], ['O', 'overlay'], ['F', 'soft-light'], ['H', 'hard-light'], ['V', 'vivid-light'], ['J', 'linear-light'], ['Z', 'pin-light'], ['L', 'hard-mix'], ['E', 'difference'], ['X', 'exclusion'], ['U', 'hue'], ['T', 'saturation'], ['C', 'color'], ['Y', 'luminosity']];
/** Con una herramienta de pintar que tiene modo, cambia el modo de la herramienta; si no, el de la capa (como en Photoshop). */
function blendTarget(): { list: string[]; get: () => string; set: (v: string) => void; name: string } | null {
  const t = app.tool, o = t?.options?.find((x: any) => x.key === 'blendMode') as any;
  if (o) return { list: o.choices.map((c: any) => c.value), get: () => app.opt<string>('blendMode', t.id), set: v => app.setOpt(t.id, 'blendMode', v), name: t.name };
  const l = app.doc?.active; if (!l) return null;
  return { list: BLEND_MODES.filter(b => b.id !== 'pass-through' || l instanceof GroupLayer).map(b => b.id as string), get: () => l.blendMode as string, set: v => ops.setLayerProp(l, 'blendMode', v), name: l.name };
}
const blendLabel = (id: string) => BLEND_MODES.find(b => b.id === id)?.label ?? id;
function setBlend(id: string) {
  const b = blendTarget(); if (!b) return;
  if (!b.list.includes(id)) { app.toast('Este modo no está disponible aquí', 'warn'); return; }
  b.set(id); app.toast(tr('Modo de fusión') + ': ' + tr(blendLabel(id)));
}
function cycleBlend(dir: number) {
  const b = blendTarget(); if (!b) return;
  const i = b.list.indexOf(b.get()), n = b.list[(i + dir + b.list.length) % b.list.length];
  b.set(n); app.toast(tr('Modo de fusión') + ': ' + tr(blendLabel(n)));
}
/** Alt+[ / Alt+]: la capa de abajo o de arriba (en el orden del panel). */
function stepLayer(dir: number) {
  const d = app.doc; if (!d?.active) return;
  const all = d.allLayers(), i = all.indexOf(d.active); if (i < 0) return;
  const j = Math.max(0, Math.min(all.length - 1, i + dir)); if (j === i) return;
  d.setActive(all[j]);
}
const hasSel = () => !!app.doc?.selection.active;
const hasMask = () => !!app.doc?.active?.mask;

let styleClipboard: string | null = null;
export const ACTIONS: Action[] = [
  // Archivo
  { id: 'new', label: 'Nuevo…', keys: ['Alt+Ctrl+N', 'Ctrl+N'], run: dlg.newDocumentDialog },
  { id: 'open', label: 'Abrir…', keys: ['Ctrl+O'], run: async () => ops.openFiles(await io.pickFiles(io.OPEN_ACCEPT)) },
  // en tablets y móviles, «image/*» a secas abre la galería de fotos (con extensiones abriría el gestor de archivos)
  { id: 'openGallery', label: 'Abrir desde la galería…', run: async () => ops.openFiles(await io.pickFiles('image/*')) },
  { id: 'galleryLayer', label: 'Añadir foto de la galería como capa…', enabled: hasDoc, run: async () => ops.openAsLayers(await io.pickFiles('image/*')) },
  { id: 'openLayers', label: 'Abrir como capas…', run: async () => ops.openAsLayers(await io.pickFiles('image/*,.tif,.tiff,.tga')) },
  { id: 'projects', label: 'Mis proyectos…', keys: ['Shift+Ctrl+O'], run: () => import('./projects').then(m => m.projectsDialog()) },
  { id: 'sendProject', label: 'Enviar a otro dispositivo (con capas)…', enabled: hasDoc, run: () => import('./projects').then(m => m.sendCurrent()) },
  { id: 'recent', label: 'Abrir reciente…', run: () => dlg.recentDialog() },
  { id: 'place', label: 'Colocar imagen como objeto inteligente…', keys: ['Shift+Ctrl+P'], enabled: hasDoc, run: async () => ops.openFiles(await io.pickFiles('image/*,.psd,.psb,.tif,.tiff,.tga'), true) },
  { id: 'save', label: 'Guardar (en Mis proyectos)', keys: ['Ctrl+S'], enabled: hasDoc, run: () => ops.saveProject(false) },
  { id: 'saveAs', label: 'Guardar como archivo (.edp)…', keys: ['Alt+Ctrl+S'], enabled: hasDoc, run: () => ops.saveProject(true) },
  { id: 'export', label: 'Exportar como (PNG, JPG, TIFF, PSD, PDF…)…', keys: ['Shift+Ctrl+S', 'Alt+Shift+Ctrl+W'], enabled: hasDoc, run: dlg.exportDialog },
  { id: 'exportSlices', label: 'Exportar sectores…', enabled: hasDoc, run: () => dlg.exportSlicesDialog() },
  { id: 'exportLayers', label: 'Exportar capas a archivos…', enabled: hasDoc, run: dlg.exportLayersDialog },
  { id: 'batch', label: 'Automatizar › Lote…', enabled: () => true, run: dlg.batchDialog },
  { id: 'print', label: 'Imprimir…', keys: ['Ctrl+P'], enabled: hasDoc, run: ops.printImage },
  { id: 'revert', label: 'Revertir', keys: ['F12'], enabled: hasDoc, run: () => { ops.revertDocument(); } },
  { id: 'close', label: 'Cerrar', keys: ['Alt+Ctrl+W'], enabled: hasDoc, run: () => ops.closeDocument() },

  // Edición
  { id: 'undo', label: 'Deshacer', keys: ['Ctrl+Z', 'Alt+Ctrl+Z'], enabled: () => !!app.doc?.history.canUndo(), run: ops.undo },
  { id: 'redo', label: 'Rehacer', keys: ['Shift+Ctrl+Z', 'Ctrl+Y'], enabled: () => !!app.doc?.history.canRedo(), run: ops.redo },
  { id: 'cut', label: 'Cortar', keys: ['Ctrl+X'], enabled: hasSel, run: () => ops.cut() },
  { id: 'copy', label: 'Copiar', keys: ['Ctrl+C'], enabled: hasDoc, run: () => ops.copy(false) },
  { id: 'copyMerged', label: 'Copiar combinado', keys: ['Shift+Ctrl+C'], enabled: hasDoc, run: () => ops.copy(true) },
  { id: 'pasteInPlace', label: 'Pegar en el mismo sitio', keys: ['Shift+Ctrl+V'], run: async () => { if (!await ops.pasteInternal('inPlace')) app.toast('Copia algo primero, o pulsa Mayús+Ctrl+V') } },
  { id: 'pasteInto', label: 'Pegar dentro de la selección', keys: ['Alt+Shift+Ctrl+V'], enabled: () => !!app.doc?.selection.mask, run: async () => { if (!await ops.pasteInternal('into')) app.toast('Copia algo primero') } },
  { id: 'paste', label: 'Pegar', keys: ['Ctrl+V'], run: () => app.toast('Pulsa Ctrl+V para pegar (el navegador solo permite pegar con el teclado)') },
  { id: 'clear', label: 'Borrar', keys: ['Delete', 'Backspace'], enabled: hasSel, run: () => ops.clearSelection() },
  { id: 'fade', label: 'Transición…', keys: ['Shift+Ctrl+F'], enabled: () => !!app.doc?.history.canUndo(), run: dlg.fadeDialog },
  { id: 'findReplace', label: 'Buscar y reemplazar texto…', enabled: () => !!app.doc?.allLayers().some(l => l.kind === 'text'), run: () => dlg.findReplaceDialog() },
  { id: 'importPresets', label: 'Importar pinceles o motivos (.abr, .pat)…', run: async () => { for (const f of await io.pickFiles('.abr,.pat')) await ops.importPresets(f); } },
  { id: 'defineBrush', label: 'Definir pincel…', enabled: hasDoc, run: ops.defineBrush },
  { id: 'definePattern', label: 'Definir motivo…', enabled: hasDoc, run: async () => { const n = await promptDialog('Definir motivo', 'Nombre', 'Motivo ' + new Date().toLocaleTimeString(document.documentElement.lang || undefined)); if (n !== null) ops.definePattern(n || 'Motivo'); } },
  { id: 'stroke', label: 'Contornear…', enabled: hasSel, run: dlg.strokeDialog },
  { id: 'fill', label: 'Rellenar…', keys: ['Shift+F5'], enabled: hasLayer, run: dlg.fillDialog },
  { id: 'fillFg', label: 'Rellenar con color frontal', keys: ['Alt+Backspace', 'Alt+Delete'], enabled: hasLayer, run: () => ops.fill(app.fg) },
  { id: 'fillBg', label: 'Rellenar con color de fondo', keys: ['Ctrl+Backspace', 'Ctrl+Delete'], enabled: hasLayer, run: () => ops.fill(app.bg) },
  { id: 'freeTransform', label: 'Transformación libre', keys: ['Alt+Ctrl+T', 'Ctrl+T'], enabled: hasLayer, run: () => app.setTool('transform', true) },
  { id: 'distort', label: 'Distorsionar', enabled: hasLayer, run: () => { TransformTool.startMode = 'distort'; app.setTool('transform', true); } },
  { id: 'textOnPath', label: 'Texto sobre trazado', enabled: () => app.doc?.active?.kind === 'text', run: ops.textOnPath },
  { id: 'textToShape', label: 'Convertir en forma', enabled: () => app.doc?.active?.kind === 'text' || app.doc?.active?.kind === 'raster', run: () => ops.textToShape() },
  { id: 'textToPath', label: 'Crear trazado de trabajo', enabled: () => app.doc?.active?.kind === 'text' || app.doc?.active?.kind === 'raster', run: () => ops.layerToPath() },
  { id: 'textVertical', label: 'Texto vertical', enabled: () => app.doc?.active?.kind === 'text', checked: () => !!(app.doc?.active as any)?.props?.vertical, run: ops.toggleVerticalText },
  { id: 'warpText', label: 'Deformar texto…', enabled: () => app.doc?.active?.kind === 'text', run: () => dlg.warpTextDialog(app.doc!.active as any) },
  { id: 'skew', label: 'Sesgar', enabled: hasLayer, run: () => { TransformTool.startMode = 'skew'; app.setTool('transform', true); } },
  { id: 'caScale', label: 'Escala según el contenido…', enabled: hasLayer, run: dlg.contentAwareScaleDialog },
  { id: 'puppet', label: 'Deformación de posición libre', enabled: hasLayer, run: () => app.setTool('puppet', true) },
  { id: 'warp', label: 'Deformar', enabled: hasLayer, run: () => { TransformTool.startMode = 'warp'; app.setTool('transform', true); } },
  { id: 'perspective', label: 'Perspectiva', enabled: hasLayer, run: () => { TransformTool.startMode = 'perspective'; app.setTool('transform', true); } },
  { id: 'flipH', label: 'Voltear horizontal', enabled: hasLayer, run: () => quickTransform('flipH') },
  { id: 'flipV', label: 'Voltear vertical', enabled: hasLayer, run: () => quickTransform('flipV') },
  { id: 'rot90', label: 'Rotar 90° horario', enabled: hasLayer, run: () => quickTransform('rot90') },
  { id: 'rot-90', label: 'Rotar 90° antihorario', enabled: hasLayer, run: () => quickTransform('rot-90') },
  { id: 'rot180', label: 'Rotar 180°', enabled: hasLayer, run: () => quickTransform('rot180') },

  // Imagen
  { id: 'dupDoc', label: 'Duplicar…', enabled: hasDoc, run: () => ops.duplicateDocument() },
  { id: 'imageSize', label: 'Tamaño de imagen…', keys: ['Alt+Ctrl+I'], enabled: hasDoc, run: dlg.imageSizeDialog },
  { id: 'expandImage', label: 'Expandir imagen (rellenar según contenido)…', enabled: hasDoc, run: () => import('./expand').then(m => m.expandDialog()) },
  { id: 'canvasSize', label: 'Tamaño de lienzo…', keys: ['Alt+Ctrl+C'], enabled: hasDoc, run: dlg.canvasSizeDialog },
  { id: 'modeRgb', label: 'Color RGB', enabled: hasDoc, checked: () => app.doc?.mode !== 'gray', run: () => ops.setColorMode('rgb') },
  { id: 'modeGray', label: 'Escala de grises', enabled: hasDoc, checked: () => app.doc?.mode === 'gray', run: () => ops.setColorMode('gray') },
  { id: 'applyImage', label: 'Aplicar imagen…', enabled: hasLayer, run: () => dlg.applyImageDialog() },
  { id: 'imgRotArb', label: 'Rotar lienzo un ángulo…', enabled: hasDoc, run: dlg.rotateArbitraryDialog },
  { id: 'imgRot90', label: 'Rotar lienzo 90° horario', enabled: hasDoc, run: () => ops.transformImage('rot90') },
  { id: 'imgRot-90', label: 'Rotar lienzo 90° antihorario', enabled: hasDoc, run: () => ops.transformImage('rot-90') },
  { id: 'imgRot180', label: 'Rotar lienzo 180°', enabled: hasDoc, run: () => ops.transformImage('rot180') },
  { id: 'imgFlipH', label: 'Voltear lienzo horizontal', enabled: hasDoc, run: () => ops.transformImage('flipH') },
  { id: 'imgFlipV', label: 'Voltear lienzo vertical', enabled: hasDoc, run: () => ops.transformImage('flipV') },
  { id: 'cropSel', label: 'Recortar a la selección', enabled: hasSel, run: ops.cropToSelection },
  { id: 'trim', label: 'Recortar bordes…', enabled: hasDoc, run: () => dlg.trimDialog() },
  { id: 'revealAll', label: 'Revelar todo', enabled: hasDoc, run: ops.revealAll },

  // Capa
  { id: 'newLayer', label: 'Nueva capa', keys: ['Shift+Ctrl+N'], enabled: hasDoc, run: ops.newLayer },
  { id: 'newGroup', label: 'Nuevo grupo', enabled: hasDoc, run: ops.newGroup },
  { id: 'dupLayer', label: 'Duplicar capa', enabled: hasLayer, run: ops.duplicateLayer },
  { id: 'dupLayerTo', label: 'Duplicar capa en…', enabled: hasLayer, run: () => dlg.duplicateToDialog() },
  { id: 'layerViaCopy', label: 'Capa vía copiar', keys: ['Ctrl+J'], enabled: hasLayer, run: () => ops.layerVia(false) },
  { id: 'layerViaCut', label: 'Capa vía cortar', keys: ['Shift+Ctrl+J'], enabled: hasSel, run: () => ops.layerVia(true) },
  { id: 'delLayer', label: 'Eliminar capa', enabled: hasLayer, run: ops.deleteLayers },
  { id: 'renameLayer', label: 'Cambiar nombre…', enabled: hasLayer, run: async () => { const l = app.doc!.active!; const n = await promptDialog('Cambiar nombre de capa', 'Nombre', l.name); if (n !== null) ops.renameLayer(l, n); } },
  { id: 'copyCSS', label: 'Copiar CSS', enabled: hasLayer, run: ops.copyLayerCSS },
  { id: 'copySVG', label: 'Copiar SVG', enabled: hasLayer, run: ops.copyLayerSVG },
  { id: 'linkLayers', label: 'Vincular / desvincular capas', enabled: hasLayer, checked: () => app.doc?.active?.link != null, run: ops.toggleLinkLayers },
  { id: 'selectLinked', label: 'Seleccionar capas vinculadas', enabled: () => app.doc?.active?.link != null, run: ops.selectLinkedLayers },
  { id: 'group', label: 'Agrupar capas', keys: ['Ctrl+G'], enabled: hasLayer, run: ops.groupLayers },
  { id: 'ungroup', label: 'Desagrupar capas', keys: ['Shift+Ctrl+G'], enabled: () => app.doc?.active?.kind === 'group', run: ops.ungroup },
  { id: 'maskReveal', label: 'Mostrar todo', enabled: () => hasLayer() && !hasMask(), run: () => ops.addMask('reveal') },
  { id: 'maskHide', label: 'Ocultar todo', enabled: () => hasLayer() && !hasMask(), run: () => ops.addMask('hide') },
  { id: 'maskSel', label: 'Desde la selección', enabled: () => hasLayer() && !hasMask() && hasSel(), run: () => ops.addMask('selection') },
  { id: 'maskToggle', label: 'Desactivar / activar máscara', enabled: hasMask, run: ops.toggleMask },
  { id: 'maskInvert', label: 'Invertir máscara', enabled: hasMask, run: () => ops.invertMask(app.doc!.active!) },
  { id: 'maskApply', label: 'Aplicar máscara', enabled: hasMask, run: () => ops.deleteMask(true) },
  { id: 'maskDelete', label: 'Eliminar máscara', enabled: hasMask, run: () => ops.deleteMask(false) },
  { id: 'vmPath', label: 'Trazado actual', enabled: () => (app.doc?.activePath ?? -1) >= 0, run: ops.vectorMaskFromPath },
  { id: 'vmToggle', label: 'Desactivar / activar', enabled: () => !!app.doc?.active?.vmask, run: () => ops.vectorMaskOp('toggle') },
  { id: 'vmInvert', label: 'Invertir', enabled: () => !!app.doc?.active?.vmask, run: () => ops.vectorMaskOp('invert') },
  { id: 'vmRaster', label: 'Rasterizar (pasar a máscara de píxeles)', enabled: () => !!app.doc?.active?.vmask, run: () => ops.vectorMaskOp('rasterize') },
  { id: 'vmDelete', label: 'Eliminar', enabled: () => !!app.doc?.active?.vmask, run: () => ops.vectorMaskOp('delete') },
  { id: 'clip', label: 'Crear / soltar máscara de recorte', keys: ['Alt+Ctrl+G'], enabled: hasLayer, checked: () => !!app.doc?.active?.clip, run: ops.toggleClip },
  { id: 'label:rojo', label: 'Etiqueta: rojo', enabled: hasLayer, run: () => ops.setLayerLabel('rojo') },
  { id: 'label:naranja', label: 'Etiqueta: naranja', enabled: hasLayer, run: () => ops.setLayerLabel('naranja') },
  { id: 'label:amarillo', label: 'Etiqueta: amarillo', enabled: hasLayer, run: () => ops.setLayerLabel('amarillo') },
  { id: 'label:verde', label: 'Etiqueta: verde', enabled: hasLayer, run: () => ops.setLayerLabel('verde') },
  { id: 'label:azul', label: 'Etiqueta: azul', enabled: hasLayer, run: () => ops.setLayerLabel('azul') },
  { id: 'label:violeta', label: 'Etiqueta: violeta', enabled: hasLayer, run: () => ops.setLayerLabel('violeta') },
  { id: 'label:gris', label: 'Etiqueta: gris', enabled: hasLayer, run: () => ops.setLayerLabel('gris') },
  { id: 'label:none', label: 'Sin etiqueta', enabled: hasLayer, run: () => ops.setLayerLabel(null) },
  { id: 'snapshot', label: 'Nueva instantánea', enabled: hasDoc, run: ops.newSnapshot },
  { id: 'layerStyle', label: 'Estilo de capa (sombra, trazo, resplandor)…', enabled: hasLayer, run: dlg.layerStyleDialog },
  { id: 'copyStyle', label: 'Copiar estilo de capa', enabled: () => hasStyles(app.doc?.active?.styles), run: () => { styleClipboard = JSON.stringify(app.doc!.active!.styles); app.toast('Estilo copiado'); } },
  { id: 'pasteStyle', label: 'Pegar estilo de capa', enabled: () => !!styleClipboard && !!app.doc?.active, run: () => { const d = app.doc!; const sel = d.allLayers().filter(l => d.selectedIds.has(l.id) || l === d.active); for (const l of sel) if (l.kind !== 'group' && l.kind !== 'adjust') l.styles = JSON.parse(styleClipboard!); d.invalidate(); d.commit('Pegar estilo de capa'); } },
  { id: 'rasterizeStyle', label: 'Rasterizar estilo de capa', enabled: () => hasStyles(app.doc?.active?.styles), run: () => ops.rasterizeStyle() },
  { id: 'clearStyle', label: 'Quitar estilo de capa', enabled: () => !!app.doc?.active?.styles, run: () => ops.setLayerStyles(app.doc!.active!, null, true) },
  { id: 'align:left', label: 'Bordes izquierdos', enabled: hasLayer, run: () => ops.alignLayer('left') },
  { id: 'align:hcenter', label: 'Centros horizontales', enabled: hasLayer, run: () => ops.alignLayer('hcenter') },
  { id: 'align:right', label: 'Bordes derechos', enabled: hasLayer, run: () => ops.alignLayer('right') },
  { id: 'align:top', label: 'Bordes superiores', enabled: hasLayer, run: () => ops.alignLayer('top') },
  { id: 'align:vcenter', label: 'Centros verticales', enabled: hasLayer, run: () => ops.alignLayer('vcenter') },
  { id: 'align:bottom', label: 'Bordes inferiores', enabled: hasLayer, run: () => ops.alignLayer('bottom') },
  { id: 'dist:left', label: 'Bordes izquierdos', enabled: hasLayer, run: () => ops.distributeLayers('left') },
  { id: 'dist:hcenter', label: 'Centros horizontales', enabled: hasLayer, run: () => ops.distributeLayers('hcenter') },
  { id: 'dist:right', label: 'Bordes derechos', enabled: hasLayer, run: () => ops.distributeLayers('right') },
  { id: 'dist:top', label: 'Bordes superiores', enabled: hasLayer, run: () => ops.distributeLayers('top') },
  { id: 'dist:vcenter', label: 'Centros verticales', enabled: hasLayer, run: () => ops.distributeLayers('vcenter') },
  { id: 'dist:bottom', label: 'Bordes inferiores', enabled: hasLayer, run: () => ops.distributeLayers('bottom') },
  { id: 'dist:hspace', label: 'Espacio horizontal', enabled: hasLayer, run: () => ops.distributeLayers('hspace') },
  { id: 'dist:vspace', label: 'Espacio vertical', enabled: hasLayer, run: () => ops.distributeLayers('vspace') },
  { id: 'bringFront', label: 'Traer al frente', keys: ['Shift+Ctrl+]'], enabled: hasLayer, run: () => ops.arrangeLayer('top') },
  { id: 'bringForward', label: 'Hacia delante', keys: ['Ctrl+]'], enabled: hasLayer, run: () => ops.arrangeLayer('up') },
  { id: 'sendBackward', label: 'Hacia atrás', keys: ['Ctrl+['], enabled: hasLayer, run: () => ops.arrangeLayer('down') },
  { id: 'sendBack', label: 'Enviar al fondo', keys: ['Shift+Ctrl+['], enabled: hasLayer, run: () => ops.arrangeLayer('bottom') },
  { id: 'artboard', label: 'Nueva mesa de trabajo…', enabled: hasDoc, run: dlg.artboardDialog },
  { id: 'fill:solid', label: 'Color sólido…', enabled: hasDoc, run: () => ops.newFillLayer('solidfill') },
  { id: 'fill:gradient', label: 'Degradado…', enabled: hasDoc, run: () => ops.newFillLayer('gradfill') },
  { id: 'fill:pattern', label: 'Motivo…', enabled: hasDoc, run: () => ops.newFillLayer('patternfill') },
  { id: 'smartCopy', label: 'Nuevo objeto inteligente mediante copia', enabled: () => app.doc?.active?.kind === 'smart', run: ops.smartCopyIndependent },
  { id: 'exportSmart', label: 'Exportar contenido…', enabled: () => app.doc?.active?.kind === 'smart', run: ops.exportSmartContents },
  { id: 'replaceSmart', label: 'Reemplazar contenido…', enabled: () => app.doc?.active?.kind === 'smart', run: async () => { const fs = await io.pickFiles('image/*,.psd', false); if (fs[0]) ops.replaceSmartContents(fs[0]); } },
  { id: 'prefs', label: 'Preferencias…', keys: ['Ctrl+K'], run: dlg.prefsDialog },
  { id: 'keysEdit', label: 'Atajos de teclado…', keys: ['Alt+Shift+Ctrl+K'], run: () => dlg.keysDialog() },
  { id: 'toSmart', label: 'Convertir en objeto inteligente', enabled: hasLayer, run: ops.convertToSmart },
  { id: 'editSmart', label: 'Editar contenido', enabled: () => app.doc?.active?.kind === 'smart', run: () => ops.editSmartContents() },
  { id: 'rasterize', label: 'Rasterizar capa (texto, forma u objeto inteligente)', enabled: () => isParametric(app.doc?.active), run: ops.rasterize },
  { id: 'panorama', label: 'Panorámica…', run: async () => { const fs = await io.pickFiles('image/*'); if (fs.length) ops.makePanorama(fs, false); } },
  { id: 'cropScans', label: 'Recortar y enderezar fotos escaneadas', enabled: hasDoc, run: () => ops.cropScannedPhotos() },
  { id: 'freqSep', label: 'Separación de frecuencias…', enabled: hasLayer, run: async () => { const v = await promptDialog('Separación de frecuencias', 'Radio del desenfoque (px): más grande = separa detalles más gruesos', '6'); const r = parseFloat(v ?? ''); if (r > 0) ops.frequencySeparation(Math.min(200, r)); } },
  { id: 'autoAlign', label: 'Alinear capas automáticamente', enabled: hasDoc, run: () => ops.autoAlignLayers() },
  { id: 'shape:unite', label: 'Unir', enabled: hasDoc, run: () => ops.combineShapes('unite') },
  { id: 'shape:subtract', label: 'Restar la de encima', enabled: hasDoc, run: () => ops.combineShapes('subtract') },
  { id: 'shape:intersect', label: 'Intersecar (lo común)', enabled: hasDoc, run: () => ops.combineShapes('intersect') },
  { id: 'shape:exclude', label: 'Excluir (lo que no se solapa)', enabled: hasDoc, run: () => ops.combineShapes('exclude') },
  // diseño vectorial (como Illustrator): fusión entre dos formas y repeticiones
  { id: 'vecBlend', label: 'Fusión entre dos formas…', enabled: hasDoc, run: () => { import('./vectortools').then(m => m.blendDialog()); } },
  { id: 'vecRepeatRadial', label: 'Repetir en círculo…', enabled: hasLayer, run: () => { import('./vectortools').then(m => m.repeatDialog('radial')); } },
  { id: 'vecRepeatGrid', label: 'Repetir en cuadrícula…', enabled: hasLayer, run: () => { import('./vectortools').then(m => m.repeatDialog('grid')); } },
  { id: 'vecRepeatMirror', label: 'Repetir en espejo…', enabled: hasLayer, run: () => { import('./vectortools').then(m => m.repeatDialog('mirror')); } },
  { id: 'stack:median', label: 'Mediana (quita lo que se mueve)', enabled: hasDoc, run: () => ops.stackLayers('median') },
  { id: 'stack:mean', label: 'Media (reduce el ruido)', enabled: hasDoc, run: () => ops.stackLayers('mean') },
  { id: 'stack:max', label: 'Máximo (estelas de luz)', enabled: hasDoc, run: () => ops.stackLayers('max') },
  { id: 'stack:hdr', label: 'Fusión de exposiciones (HDR)', enabled: hasDoc, run: () => ops.fuseExposures() },
  { id: 'stack:min', label: 'Mínimo', enabled: hasDoc, run: () => ops.stackLayers('min') },
  { id: 'mergeDown', label: 'Combinar hacia abajo (o las seleccionadas)', keys: ['Ctrl+E'], enabled: hasLayer, run: ops.mergeDown },
  { id: 'mergeVisible', label: 'Combinar visibles', keys: ['Shift+Ctrl+E'], enabled: hasDoc, run: ops.mergeVisible },
  { id: 'stamp', label: 'Estampar visibles en una capa nueva', keys: ['Alt+Shift+Ctrl+E'], enabled: hasDoc, run: () => { const d = app.doc!; d.setActive(d.root.children[d.root.children.length - 1] ?? null, false); ops.placeImage(d.flatten(), 'Estampado', { x: 0, y: 0 }); } },
  { id: 'flatten', label: 'Acoplar imagen', enabled: hasDoc, run: ops.flattenImage },

  // Selección
  { id: 'selectAll', label: 'Todo', keys: ['Ctrl+A'], enabled: hasDoc, run: ops.selectAll },
  { id: 'deselect', label: 'Deseleccionar', keys: ['Ctrl+D'], enabled: hasSel, run: ops.deselect },
  { id: 'invertSel', label: 'Invertir', keys: ['Shift+Ctrl+I'], enabled: hasDoc, run: ops.invertSelection },
  { id: 'selFromLayer', label: 'Cargar selección desde la capa', enabled: hasLayer, run: () => ops.selectionFromLayer(app.doc!.active!) },
  { id: 'pathToSel', label: 'Trazado a selección', keys: ['Ctrl+Enter'], enabled: () => app.doc?.active?.kind === 'shape' || (app.doc?.activePath ?? -1) >= 0, run: ops.pathToSelection },
  { id: 'transformSel', label: 'Transformar selección', enabled: hasSel, run: () => { TransformTool.selectionOnly = true; app.setTool('transform', true); } },
  { id: 'selToPath', label: 'Selección a trazado', enabled: hasSel, run: ops.selectionToPath },
  { id: 'saveSel', label: 'Guardar selección…', enabled: hasSel, run: async () => { const n = await promptDialog('Guardar selección', 'Nombre del canal', `Alfa ${(app.doc!.channels.length + 1)}`); if (n !== null) ops.saveSelectionAsChannel(n); } },
  { id: 'loadSel', label: 'Cargar selección…', enabled: () => !!app.doc?.channels.length, run: dlg.loadSelectionDialog },
  { id: 'quickMask', label: 'Editar en modo máscara rápida', keys: ['Q'], enabled: hasDoc, checked: () => !!app.doc?.quickMask, run: ops.toggleQuickMask },
  { id: 'contentFill', label: 'Rellenar según contenido', keys: ['Shift+Backspace', 'Shift+Delete'], enabled: hasSel, run: () => ops.contentAwareFill() },
  { id: 'refine', label: 'Seleccionar y aplicar máscara…', keys: ['Alt+Ctrl+R'], enabled: hasSel, run: refineDialog },
  { id: 'removeBg', label: 'Quitar fondo', enabled: hasLayer, run: () => ops.removeBackground() },
  { id: 'lum:lights', label: 'Luces', keys: ['Alt+Ctrl+2'], enabled: hasDoc, run: () => ops.selectLuminosity('lights') },
  { id: 'lum:darks', label: 'Sombras', enabled: hasDoc, run: () => ops.selectLuminosity('darks') },
  { id: 'lum:mids', label: 'Medios tonos', enabled: hasDoc, run: () => ops.selectLuminosity('mids') },
  { id: 'selectSky', label: 'Cielo', enabled: hasDoc, run: ops.selectSkyOp },
  { id: 'skyReplace', label: 'Sustituir cielo…', enabled: hasDoc, run: () => dlg.skyReplaceDialog() },
  { id: 'focusArea', label: 'Área de enfoque…', enabled: hasDoc, run: () => dlg.focusAreaDialog() },
  { id: 'selectSubject', label: 'Sujeto', enabled: hasDoc, run: ops.selectSubjectOp },
  { id: 'colorRange', label: 'Gama de colores…', enabled: hasDoc, run: dlg.colorRangeDialog },
  { id: 'border', label: 'Borde…', enabled: () => !!app.doc?.selection.active, run: () => dlg.modifySelectionDialog('border') },
  { id: 'smoothSel', label: 'Suavizar…', enabled: () => !!app.doc?.selection.active, run: () => dlg.modifySelectionDialog('smooth') },
  { id: 'growSel', label: 'Extender', enabled: () => !!app.doc?.selection.active, run: () => ops.growSimilar(true) },
  { id: 'similarSel', label: 'Similar', enabled: () => !!app.doc?.selection.active, run: () => ops.growSimilar(false) },
  { id: 'feather', label: 'Calar…', keys: ['Shift+F6'], enabled: hasSel, run: () => dlg.modifySelectionDialog('feather') },
  { id: 'expand', label: 'Expandir…', enabled: hasSel, run: () => dlg.modifySelectionDialog('expand') },
  { id: 'contract', label: 'Contraer…', enabled: hasSel, run: () => dlg.modifySelectionDialog('contract') },

  // Filtro
  { id: 'liquify', label: 'Licuar…', keys: ['Shift+Ctrl+X'], enabled: hasLayer, run: liquifyDialog },
  { id: 'variations', label: 'Variaciones…', enabled: hasLayer, run: () => dlg.variationsDialog() },
  { id: 'compare', label: 'Comparar antes / después', keys: ['Shift+Ctrl+Y'], enabled: hasDoc, checked: () => cmpv.compareActive(), run: cmpv.toggleCompare },
  { id: 'comparePrev', label: 'Comparar con el paso anterior', enabled: hasDoc, run: () => cmpv.startCompare('prev') },
  ...cmpv.SIM_NAMES.map(([s, n]) => ({ id: 'sim:' + s, label: n, enabled: hasDoc, checked: () => cmpv.getSim() === s, run: () => cmpv.setSim(s) })),
  { id: 'contrast', label: 'Comprobar contraste de textos…', enabled: hasDoc, run: uniq.contrastDialog },
  { id: 'autoStraighten', label: 'Enderezar automáticamente', enabled: hasDoc, run: uniq.autoStraighten },
  { id: 'cmdSearch', label: 'Buscar una función…', run: () => { import('./easy').then(m => m.openSearch()); } },
  { id: 'quickTasks', label: 'Tareas rápidas…', run: () => { import('./easy').then(m => m.quickTasks()); } },
  { id: 'autoEnhance', label: 'Mejorar la foto (automático)', enabled: hasLayer, run: () => { import('./easy').then(m => m.autoEnhance()); } },
  { id: 'blurBg', label: 'Desenfocar el fondo (efecto retrato)', enabled: hasLayer, run: () => { import('./easy').then(m => m.blurBackground()); } },
  { id: 'tour', label: 'Ver la guía de bienvenida', run: () => { import('./easy').then(m => m.startTour()); } },
  { id: 'touchTour', label: 'Guía rápida de gestos (móvil y tableta)', run: () => { import('./touchtour').then(m => m.startTouchTour()); } },
  { id: 'perspWarp', label: 'Deformación de perspectiva', enabled: hasLayer, run: () => app.setTool('perspWarp', true) },
  { id: 'aiRemoveBg', label: 'Quitar fondo (IA)', enabled: hasLayer, run: () => { ai.aiRemoveBackground(); } },
  { id: 'changeBg', label: 'Cambiar el fondo…', run: () => { import('./bgswap').then(m => m.changeBackground()); } },
  { id: 'aiSubject', label: 'Seleccionar sujeto (IA)', enabled: hasDoc, run: () => { ai.aiSelectSubject(); } },
  { id: 'aiSelTool', label: 'Seleccionar objeto con un clic (IA)', enabled: hasDoc, run: () => app.setTool('aiSel') },
  { id: 'aiDepthBlur', label: 'Desenfoque por profundidad (IA)…', enabled: hasLayer, run: () => { ai.depthBlurDialog(); } },
  { id: 'aiPhoto3d', label: 'Foto 3D animada (IA)…', enabled: hasDoc, run: () => { ai.photo3DDialog(); } },
  { id: 'aiDepthLayer', label: 'Mapa de profundidad (IA)', enabled: hasDoc, run: () => { ai.depthLayer(); } },
  { id: 'aiErase', label: 'Borrar objetos con IA (pinta encima)', enabled: hasLayer, run: () => { app.setOpt('remove', 'ai', true); app.setTool('remove'); app.toast('Pinta sobre lo que quieras borrar y suelta'); } },
  { id: 'aiFill', label: 'Borrar la selección con IA', keys: ['Alt+Shift+Backspace'], enabled: hasSel, run: () => { ops.aiContentFill(); } },
  { id: 'aiRelight', label: 'Iluminación con IA (pon una luz)…', enabled: hasLayer, run: async () => (await import('../ai/aitools2')).relightDialog() },
  { id: 'aiFog', label: 'Niebla por profundidad (IA)…', enabled: hasLayer, run: async () => (await import('../ai/aitools2')).fogDialog() },
  { id: 'aiSky', label: 'Seleccionar cielo (IA)', enabled: hasDoc, run: async () => (await import('../ai/aitools2')).aiSelectSky() },
  { id: 'aiUpscale', label: 'Ampliar con IA (×2 / ×4)…', enabled: hasDoc, run: () => { ai.upscaleDialog(); } },
  { id: 'templates', label: 'Plantillas…', run: cr.templatesDialog },
  { id: 'collage', label: 'Collage…', run: cr.collageDialog },
  { id: 'framePhoto', label: 'Poner una foto en el marco', enabled: hasDoc, run: () => { cr.photoIntoFrame(); } },
  { id: 'textFx', label: 'Efectos de texto…', enabled: hasLayer, run: cr.textEffectsDialog },
  { id: 'genBg', label: 'Fondos generativos…', run: cr.backgroundDialog },
  { id: 'qr', label: 'Código QR…', enabled: hasDoc, run: cr.qrDialog },
  { id: 'harmony', label: 'Armonías de color…', run: cr.harmonyDialog },
  { id: 'textInShape', label: 'Texto dentro de la forma', enabled: hasLayer, run: () => { more3.textInShape(); } },
  { id: 'vanishing', label: 'Punto de fuga (pegar en perspectiva)…', enabled: hasLayer, run: more3.vanishingDialog },
  { id: 'pathBlur', label: 'Desenfoque de trazado…', enabled: hasLayer, run: more3.pathBlurDialog },
  { id: 'textStyles', label: 'Estilos de texto…', enabled: () => true, run: more3.textStylesDialog },
  { id: 'compareDoc', label: 'Comparar con otro documento…', enabled: () => app.docs.length > 1, run: more3.compareWithDoc },
  { id: 'calculations', label: 'Cálculos…', enabled: hasDoc, run: more3.calculationsDialog },
  { id: 'fileInfo', label: 'Información de archivo…', keys: ['Alt+Shift+Ctrl+I'], enabled: hasDoc, run: more2.fileInfoDialog },
  { id: 'quickPng', label: 'Exportación rápida como PNG', enabled: hasDoc, run: more2.quickExportPng },
  { id: 'shareImage', label: 'Compartir imagen…', enabled: hasDoc, run: more2.shareImage },
  { id: 'defineShape', label: 'Definir forma personalizada…', enabled: hasLayer, run: more2.defineCustomShape },
  { id: 'glyphs', label: 'Glifos (símbolos)…', enabled: () => true, run: more2.glyphsDialog },
  { id: 'reselect', label: 'Volver a seleccionar', keys: ['Shift+Ctrl+D'], enabled: () => !!app.doc?.selection.last, run: more.reselect },
  { id: 'selAllLayers', label: 'Todas las capas', keys: ['Alt+Ctrl+A'], enabled: hasDoc, run: more.selectAllLayers },
  { id: 'defringe', label: 'Quitar halo…', enabled: hasLayer, run: more.defringeDialog },
  { id: 'matteBlack', label: 'Quitar mate negro', enabled: hasLayer, run: () => more.removeMatte(false) },
  { id: 'matteWhite', label: 'Quitar mate blanco', enabled: hasLayer, run: () => more.removeMatte(true) },
  { id: 'rawDevelop', label: 'Revelado RAW (16 bits)…', enabled: () => !!app.doc?.raw16, run: () => { import('./rawdev').then(m => m.rawDevelopDialog()); } },
  { id: 'wsNew', label: 'Nuevo proyecto de este tipo', run: () => { import('./studio').then(m => m.newInWorkspace()); } },
  { id: 'wsMore', label: 'Más formas de empezar…', run: () => { import('./studio').then(m => m.startDialog(m.currentWorkspace().id)); } },
  { id: 'studio', label: '¿Qué quieres crear hoy? (espacios de trabajo)…', run: () => { import('./studio').then(m => m.studioDialog()); } },
  { id: 'sticker', label: 'Crear pegatina (WhatsApp, Telegram)…', enabled: hasDoc, run: () => { import('./premium2').then(m => m.stickerDialog()); } },
  { id: 'magicResize', label: 'Tamaño para todas las redes (Instagram, TikTok, YouTube…)…', enabled: hasDoc, run: () => { import('./premium2').then(m => m.magicResizeDialog()); } },
  { id: 'carousel', label: 'Carrusel panorámico para Instagram…', enabled: hasDoc, run: () => { import('./premium2').then(m => m.carouselDialog()); } },
  { id: 'beforeAfter', label: 'Antes y después…', enabled: hasDoc, run: () => { import('./premium2').then(m => m.beforeAfterDialog()); } },
  { id: 'cinemagraph', label: 'Foto en movimiento (agua, nubes, humo)…', enabled: hasDoc, run: () => { import('./premium2').then(m => m.cinemagraphDialog()); } },
  { id: 'rotSprite', label: 'Rotar pixel art (sin píxeles sueltos)…', enabled: hasLayer, run: () => { import('./premium2').then(m => m.rotSpriteDialog()); } },
  { id: 'newTexture', label: 'Nueva textura (repetible, la dibujas tú)…', run: () => { import('./texdetails').then(m => m.newTextureDialog()); } },
  { id: 'texDetails', label: 'Añadir detalles (musgo, grietas, suciedad, óxido, nieve…)…', enabled: hasDoc, run: () => { import('./texdetails').then(m => m.detailsDialog()); } },
  { id: 'animPresets', label: 'Animaciones rápidas (rebotar, flotar, girar…)…', enabled: hasLayer, run: () => { import('./gamextra').then(m => m.presetDialog()); } },
  { id: 'animPreview', label: 'Probar animación (tamaño real, fondos, bucle, ida y vuelta)…', enabled: hasDoc, run: () => { import('./anim').then(m => m.previewDialog()); } },
  { id: 'audioStudio', label: 'Estudio de sonido (grabar, editar, efectos para juegos)…', run: () => { import('./audiostudio').then(m => m.audioStudio()); } },
  { id: 'animSound', label: 'Sonido de la animación (voz, música, efectos)…', enabled: hasDoc, run: () => { import('./animaudio').then(m => m.audioDialog()); } },
  { id: 'particles', label: 'Partículas y efectos (explosión, fuego, humo, magia…)…', run: () => { import('./particles').then(m => m.particlesDialog()); } },
  { id: 'rig', label: 'Animar con huesos (personaje por piezas)…', enabled: hasDoc, run: () => { import('./rig').then(m => m.rigDialog()); } },
  { id: 'camera2d', label: 'Cámara 2D (acercar, recorrer, temblor)…', enabled: hasDoc, run: () => { import('./camera').then(m => m.cameraDialog()); } },
  { id: 'lipSync', label: 'Sincronía labial automática (bocas según la voz)…', enabled: hasDoc, run: () => { import('./animaudio').then(m => m.lipSyncDialog()); } },
  { id: 'animTag', label: 'Nombre de animación (andar, saltar…)…', enabled: hasDoc, run: () => { import('./gamextra').then(m => m.tagDialog()); } },
  { id: 'animReverse', label: 'Invertir orden de los fotogramas', enabled: hasDoc, run: () => { import('./gamextra').then(m => m.reverseFrames()); } },
  { id: 'paletteSnap', label: 'Ajustar a la paleta (con tramado)…', enabled: hasLayer, run: () => { import('./gamextra').then(m => m.snapDialog()); } },
  { id: 'colorRamp', label: 'Rampa de color (sombras y luces)…', run: () => { import('./gamextra').then(m => m.rampDialog()); } },
  { id: 'pixelScale', label: 'Ampliar pixel art (nítido o Scale2x)…', enabled: hasDoc, run: () => { import('./gamextra').then(m => m.scalePixelDialog()); } },
  { id: 'ditherGradient', label: 'Degradado tramado…', enabled: hasDoc, run: () => { import('./gamextra').then(m => m.ditherGradientDialog()); } },
  { id: 'iconSet', label: 'Iconos en todos los tamaños (Android, iPhone, web…)…', enabled: hasDoc, run: () => { import('./gamextra').then(m => m.iconSetDialog()); } },
  { id: 'pivotBoxes', label: 'Pivote y colisiones del sprite…', enabled: hasDoc, run: () => { import('./gameui').then(m => m.pivotDialog()); } },
  { id: 'gameUi', label: 'Interfaz del juego (botones, barras de vida, paneles)…', run: () => { import('./gameui').then(m => m.gameUiDialog()); } },
  { id: 'tileMap', label: 'Editor de mapas de tiles…', enabled: hasDoc, run: () => { import('./tilemap').then(m => m.tileMapDialog()); } },
  { id: 'texGen', label: 'Generador de texturas…', run: () => { import('./textures').then(m => m.textureDialog()); } },
  { id: 'seamless', label: 'Hacer repetible (sin costuras)…', enabled: hasDoc, run: () => { import('./textures').then(m => m.seamlessDialog()); } },
  { id: 'tilePreview', label: 'Vista en mosaico (ver la imagen repetida)', enabled: hasDoc, checked: () => !!(app.doc as any)?.tilePreview, run: () => { import('./textures').then(m => m.toggleTilePreview()); } },
  { id: 'texMaps', label: 'Mapas para videojuegos (normal, relieve, rugosidad, oclusión)…', enabled: hasDoc, run: () => { import('./textures').then(m => m.mapsDialog()); } },
  { id: 'animDock', label: 'Animación (fotogramas, papel cebolla)', enabled: hasDoc, checked: () => !!document.querySelector('.anim-dock') || !!app.doc?.meta.pixelArt && !!app.doc?.frames.some(f => f.own != null), run: () => { import('./anim').then(m => m.toggleAnimDock()); } },
  { id: 'animTween', label: 'Interpolar movimiento…', enabled: hasDoc, run: () => { import('./anim').then(m => m.tweenDialog()); } },
  { id: 'animExport', label: 'Exportar animación (GIF, vídeo, PNG, hoja de sprites)…', enabled: hasDoc, run: () => { import('./anim').then(m => m.exportAnimDialog()); } },
  { id: 'sliceSheet', label: 'Cortar hoja de sprites en fotogramas…', enabled: hasDoc, run: () => { import('./gamedev').then(m => m.sliceDialog()); } },
  { id: 'atlas', label: 'Atlas de sprites (capas a una imagen + JSON)…', enabled: hasDoc, run: () => { import('./gamedev').then(m => m.atlasDialog()); } },
  { id: 'outline1px', label: 'Contorno de 1 píxel (sprites)…', enabled: hasLayer, run: () => { import('./gamedev').then(m => m.outlineDialog()); } },
  { id: 'recolor', label: 'Cambiar colores del sprite (variantes)…', enabled: hasLayer, run: () => { import('./gamedev').then(m => m.recolorDialog()); } },
  { id: 'pot', label: 'Tamaño en potencia de 2…', enabled: hasDoc, run: () => { import('./gamedev').then(m => m.potDialog()); } },
  { id: 'tileGrid', label: 'Cuadrícula de tiles…', run: () => { import('./gamedev').then(m => m.tileGridDialog()); } },
  { id: 'paletteImport', label: 'Importar paleta (.gpl, .pal, .hex)…', run: () => { import('./pixelart').then(m => m.importPalette()); } },
  { id: 'paletteExport', label: 'Exportar paleta (.gpl)…', run: () => { import('./pixelart').then(m => m.exportPalette()); } },
  { id: 'copyAdj', label: 'Copiar ajustes (looks, curvas, niveles…)', enabled: hasDoc, run: () => { import('./premium').then(m => m.copyAdjustments()); } },
  { id: 'pasteAdj', label: 'Pegar ajustes', enabled: hasDoc, run: () => { import('./premium').then(m => m.pasteAdjustments(false)); } },
  { id: 'pasteAdjAll', label: 'Pegar ajustes en todas las fotos abiertas', enabled: hasDoc, run: () => { import('./premium').then(m => m.pasteAdjustments(true)); } },
  { id: 'doubleExposure', label: 'Doble exposición…', enabled: hasDoc, run: () => { import('./premium').then(m => m.doubleExposure()); } },
  { id: 'newPixelArt', label: 'Nuevo pixel art…', run: () => { import('./pixelart').then(m => m.newPixelArtDialog()); } },
  { id: 'pixelExport', label: 'Exportar pixel art ampliado…', enabled: hasDoc, run: () => { import('./pixelart').then(m => m.exportPixelDialog()); } },
  { id: 'pixelMode', label: 'Modo pixel art (paleta y exportación nítida)', enabled: hasDoc, checked: () => !!app.doc?.meta.pixelArt, run: () => { import('./pixelart').then(m => m.togglePixelMode()); } },
  { id: 'pixelGrid', label: 'Cuadrícula de píxeles', enabled: hasDoc, checked: () => more.viewOpts.pixelGrid, run: more.togglePixelGrid },
  { id: 'proof', label: 'Prueba de impresión (CMYK)', keys: ['Alt+Ctrl+Y'], enabled: hasDoc, checked: () => more.viewOpts.proof, run: more.toggleProof },
  { id: 'clipWarn', label: 'Avisar de luces quemadas y sombras empastadas', keys: ['Alt+Ctrl+J'], enabled: hasDoc, checked: () => more.viewOpts.clip, run: more.toggleClip },
  { id: 'gamut', label: 'Avisar de colores no imprimibles', enabled: hasDoc, checked: () => more.viewOpts.gamut, run: more.toggleGamut },
  { id: 'videoFrames', label: 'Fotogramas de vídeo a capas…', enabled: () => true, run: more.videoFramesDialog },
  { id: 'contactSheet', label: 'Hoja de contactos…', enabled: () => true, run: more.contactSheetDialog },
  { id: 'fitImage', label: 'Encajar imagen…', enabled: hasDoc, run: more.fitImageDialog },
  { id: 'displace', label: 'Desplazar (con otra capa)…', enabled: hasLayer, run: more.displaceDialog },
  { id: 'focusStack', label: 'Fusión de enfoque (apilar)', enabled: hasDoc, run: more.focusStack },
  { id: 'castShadow', label: 'Sombra proyectada…', enabled: hasLayer, run: s3d.castShadowDialog },
  { id: 'extrude3d', label: 'Extrusión 3D…', enabled: hasLayer, run: s3d.extrudeDialog },
  { id: 'social', label: 'Exportar para redes sociales…', enabled: hasDoc, run: uniq.socialDialog },
  { id: 'timelapse', label: 'Timelapse de la edición…', enabled: () => (app.doc?.history.index ?? 0) > 0, run: uniq.timelapseDialog },
  { id: 'palette', label: 'Paleta de la imagen…', enabled: hasDoc, run: uniq.paletteDialog },
  { id: 'pathEffects', label: 'Efectos de trazado (fruncir, rugoso, zigzag, retorcer…)…', enabled: () => !!app.doc?.active && (app.doc.active.kind === 'shape' || !!(app.doc.active as any).vmask), run: async () => (await import('./patheffects')).pathEffectsDialog() },
  { id: 'traceImage', label: 'Calco de imagen (vectorizar)…', enabled: hasDoc, run: async () => (await import('./trace')).traceDialog() },
  { id: 'wideAngle', label: 'Gran angular adaptable…', keys: ['Alt+Shift+Ctrl+A'], enabled: hasLayer, run: async () => (await import('./wideangle')).wideAngleDialog() },
  { id: 'filterGallery', label: 'Galería de filtros…', enabled: hasLayer, run: () => dlg.filterGalleryDialog() },
  { id: 'lastFilter', label: 'Repetir último filtro', keys: ['Alt+Ctrl+F'], enabled: () => !!ops.lastFilter && hasLayer(), run: ops.repeatLastFilter },

  // Vista
  { id: 'zoomIn', label: 'Acercar', keys: ['Ctrl+=', 'Ctrl++', 'Ctrl+NumpadAdd'], enabled: hasDoc, run: () => app.viewport.zoomStep(1) },
  { id: 'zoomOut', label: 'Alejar', keys: ['Ctrl+-', 'Ctrl+NumpadSubtract'], enabled: hasDoc, run: () => app.viewport.zoomStep(-1) },
  { id: 'fit', label: 'Ajustar a la pantalla', keys: ['Ctrl+0'], enabled: hasDoc, run: () => app.viewport.fit() },
  { id: 'actual', label: 'Píxeles reales (100 %)', keys: ['Ctrl+1'], enabled: hasDoc, run: () => app.viewport.setZoom(1, null) },
  { id: 'resetRot', label: 'Restablecer giro de la vista', enabled: () => !!app.doc?.view.rot, run: () => app.viewport.setRotation(0) },
  { id: 'rulers', label: 'Reglas', keys: ['Ctrl+R'], checked: () => app.showRulers, run: () => app.viewport.setRulers(!app.showRulers) },
  { id: 'guides', label: 'Mostrar guías', keys: ['Ctrl+;'], checked: () => app.showGuides, run: () => { app.showGuides = !app.showGuides; app.viewport.requestRender(); } },
  { id: 'snap', label: 'Ajustar (magnético)', keys: ['Shift+Ctrl+;'], checked: () => app.snapOn, run: () => { app.snapOn = !app.snapOn; app.toast(app.snapOn ? 'Ajuste magnético activado' : 'Ajuste magnético desactivado'); } },
  { id: 'extras', label: 'Extras (selección, guías, cuadrícula)', keys: ['Ctrl+H'], checked: () => !app.hideExtras, run: () => { app.hideExtras = !app.hideExtras; app.viewport.requestRender(); if (app.hideExtras) app.toast('Extras ocultos (Ctrl+H para volver a verlos)'); } },
  { id: 'grid', label: 'Cuadrícula', keys: ["Ctrl+'"], checked: () => app.showGrid, run: () => { app.showGrid = !app.showGrid; app.viewport.requestRender(); } },
  { id: 'guideLayout', label: 'Nueva disposición de guías…', enabled: hasDoc, run: () => dlg.guideLayoutDialog() },
  { id: 'newGuide', label: 'Nueva guía…', enabled: hasDoc, run: newGuideDialog },
  { id: 'clearGuides', label: 'Borrar guías', enabled: () => !!app.doc && (app.doc.guides.h.length + app.doc.guides.v.length > 0), run: () => { app.doc!.guides = { h: [], v: [] }; app.viewport.requestRender(); } },

  // Ventana
  ...([['color', 'Color y Muestras'], ['props', 'Propiedades e Historial'], ['layers', 'Capas']] as const).map(([g, label]): Action => ({
    id: 'win:' + g, label, checked: () => !(document.querySelector(`[data-group=${g}]`) as HTMLElement)?.classList.contains('closed'),
    run: () => { document.querySelector(`[data-group=${g}]`)?.classList.toggle('closed'); },
  })),
  { id: 'panel:Capas', label: 'Capas', keys: ['F7'], run: () => showPanel('Capas') },
  { id: 'panel:Canales', label: 'Canales', run: () => showPanel('Canales') },
  { id: 'panel:Carácter', label: 'Carácter', run: () => showPanel('Carácter') },
  { id: 'panel:Párrafo', label: 'Párrafo', run: () => showPanel('Párrafo') },
  { id: 'panel:Estilos', label: 'Estilos', run: () => showPanel('Estilos') },
  { id: 'panel:Composiciones', label: 'Composiciones de capas', run: () => showPanel('Composiciones') },
  { id: 'panel:Trazados', label: 'Trazados', run: () => showPanel('Trazados') },
  { id: 'panel:Acciones', label: 'Acciones', run: () => showPanel('Acciones') },
  { id: 'panel:Propiedades', label: 'Propiedades', run: () => showPanel('Propiedades') },
  { id: 'panel:Historial', label: 'Historial', run: () => showPanel('Historial') },
  { id: 'panel:Navegador', label: 'Navegador', run: () => showPanel('Navegador') },
  { id: 'panel:Histograma', label: 'Histograma', run: () => showPanel('Histograma') },
  { id: 'panel:Info', label: 'Info', keys: ['F8'], run: () => showPanel('Info') },
  { id: 'panel:Color', label: 'Color', keys: ['F6'], run: () => showPanel('Color') },
  { id: 'panel:Muestras', label: 'Muestras', run: () => showPanel('Muestras') },
  { id: 'panel:Pinceles', label: 'Pinceles', run: () => showPanel('Pinceles') },
  { id: 'win:timeline', label: 'Línea de tiempo (animación)', checked: () => !document.querySelector('.timeline')?.classList.contains('closed'), run: () => { document.querySelector('.timeline')?.classList.toggle('closed'); app.doc?.changed(); requestAnimationFrame(() => app.viewport.resize()); } },
  { id: 'win:tools', label: 'Herramientas', checked: () => !document.body.classList.contains('no-tools'), run: () => { document.body.classList.toggle('no-tools'); requestAnimationFrame(() => app.viewport.resize()); } },
  { id: 'win:options', label: 'Opciones', checked: () => !document.body.classList.contains('no-options'), run: () => { document.body.classList.toggle('no-options'); requestAnimationFrame(() => app.viewport.resize()); } },
  ...([['off', 'Sin asistente de perspectiva'], ['p1', 'Perspectiva de 1 punto de fuga'], ['p2', 'Perspectiva de 2 puntos de fuga']] as const).map(([m, label]) => ({
    id: 'assist:' + m, label, enabled: () => !!app.doc, checked: () => assist.mode === m,
    run: () => {
      setAssist(m);
      if (m === 'off') { app.toast('Asistente de perspectiva desactivado'); return; }
      if (!['brush', 'pencil', 'eraser'].includes(app.tool?.id)) app.setTool('brush');
      app.toast('Perspectiva: arrastra los puntos azules para colocarlos; al pintar, el trazo sigue las líneas de fuga o la vertical');
    },
  })),
  // ---- Atajos como en Photoshop: capas, fusión, vista ----
  { id: 'flipView', label: 'Voltear la vista en horizontal (espejo)', keys: ['Shift+H'], enabled: hasDoc, checked: () => !!app.doc?.view.flip, run: () => { app.viewport.toggleFlip(); app.toast(app.doc!.view.flip ? 'Vista en espejo: la imagen no cambia, solo cómo la ves' : 'Vista normal'); } },
  { id: 'layerAbove', label: 'Seleccionar la capa de arriba', keys: ['Alt+]'], enabled: hasLayer, run: () => stepLayer(1) },
  { id: 'layerBelow', label: 'Seleccionar la capa de abajo', keys: ['Alt+['], enabled: hasLayer, run: () => stepLayer(-1) },
  { id: 'layerTop', label: 'Seleccionar la capa superior', keys: ['Alt+.'], enabled: hasLayer, run: () => stepLayer(1e6) },
  { id: 'layerBottom', label: 'Seleccionar la capa inferior', keys: ['Alt+,'], enabled: hasLayer, run: () => stepLayer(-1e6) },
  { id: 'refLayer', label: 'Usar como capa de referencia (el bote y la varita miran sus líneas)', enabled: hasLayer, checked: () => !!app.doc?.active?.reference, run: () => { const l = app.doc!.active!; ops.setLayerProp(l, 'reference', !l.reference); app.toast(l.reference ? 'Capa de referencia: el bote de pintura y la varita rellenan según sus líneas aunque pintes en otra capa' : 'Ya no es capa de referencia'); } },
  { id: 'lockAlphaToggle', label: 'Bloquear o desbloquear la transparencia de la capa', keys: ['/'], enabled: hasLayer, checked: () => !!app.doc?.active?.lockAlpha, run: () => { const l = app.doc!.active!; ops.setLayerProp(l, 'lockAlpha', !l.lockAlpha); app.toast(l.lockAlpha ? 'Transparencia bloqueada: solo se pinta sobre lo que ya hay' : 'Transparencia desbloqueada'); } },
  { id: 'blendNext', label: 'Siguiente modo de fusión', keys: ['Shift++', 'Shift+NumpadAdd', 'Shift+='], enabled: hasLayer, run: () => cycleBlend(1) },
  { id: 'blendPrev', label: 'Modo de fusión anterior', keys: ['Shift+-', 'Shift+NumpadSubtract'], enabled: hasLayer, run: () => cycleBlend(-1) },
  ...BLEND_KEYS.map(([k, id]) => ({ id: 'blend:' + id, label: 'Modo de fusión: ' + (BLEND_MODES.find(b => b.id === id)?.label ?? id), keys: ['Alt+Shift+' + k], enabled: hasLayer, run: () => setBlend(id) })),
  { id: 'panelsOnlyTools', label: 'Ocultar los paneles (deja las herramientas)', keys: ['Shift+Tab'], run: () => { document.body.classList.toggle('hide-side-only'); requestAnimationFrame(() => app.viewport.resize()); } },
  { id: 'newLayerQuiet', label: 'Nueva capa (sin preguntar)', keys: ['Alt+Shift+Ctrl+N'], enabled: hasDoc, run: ops.newLayer },
  { id: 'watermark', label: 'Añadir marca de agua…', enabled: hasDoc, run: () => import('./watermark').then(m => m.watermarkDialog()) },
  { id: 'circleCrop', label: 'Recorte circular (foto de perfil)', enabled: hasDoc, run: () => import('./watermark').then(m => m.circleCrop()) },
  { id: 'drawMode', label: 'Modo dibujo (pantalla completa)', keys: ['F'], enabled: () => !!app.doc, run: () => import('./drawing').then(m => m.toggleDrawMode()) },
  { id: 'reference', label: 'Imagen de referencia', run: () => import('./artist').then(m => m.toggleReference()) },
  { id: 'quickBtnSettings', label: 'Botón rápido (tecla en pantalla)…', run: () => import('./quickbtn').then(m => m.quickBtnDialog()) },
  { id: 'errorLog', label: 'Informe de errores…', run: () => import('./perf').then(m => m.errorLogDialog()) },
  { id: 'perf', label: 'Rendimiento y memoria…', run: () => import('./perf').then(m => m.perfDialog()) },
  { id: 'screenCheck', label: 'Comprobar la pantalla…', run: () => import('./perf').then(m => m.screenCheckDialog()) },
  { id: 'penSettings', label: 'Ajustes del lápiz…', run: () => import('./drawing').then(m => m.penSettingsDialog()) },
  { id: 'win:all', label: 'Ocultar / mostrar todos los paneles', keys: ['Tab'], run: () => { document.body.classList.toggle('hide-panels'); requestAnimationFrame(() => app.viewport.resize()); } },

  // Ayuda
  { id: 'tutorial', label: 'Tutorial: cómo se hace cada cosa…', keys: ['F1'], run: () => { import('./tutorial').then(m => m.tutorialDialog()); } },
  { id: 'guide', label: 'Guía rápida', run: dlg.quickGuideDialog },
  { id: 'shortcuts', label: 'Lista de atajos de teclado', run: () => dlg.shortcutsDialog(shortcutList()) },
  { id: 'about', label: 'Acerca de Photocap', run: dlg.aboutDialog },
  { id: 'privacy', label: 'Privacidad', run: dlg.privacyDialog },
  // solo en la app de Android (en la web no hay anuncios ni compras)
  ...(__NATIVE__ && isNative() ? [{ id: 'photocapPro', label: 'Photocap Pro (quitar anuncios)…', run: () => { import('../platform/proui').then(m => m.proDialog()); } }] : []),
];

// Ajustes y filtros desde el registro
for (const f of FILTERS) if (!f.hidden) {
  ACTIONS.push({ id: 'filter:' + f.id, label: f.name, keys: f.shortcut ? [f.shortcut] : undefined, enabled: hasLayer, run: () => { f.prepare?.(); dlg.filterDialog(f); } });
}

for (const f of FILTERS) if (f.group === 'ajuste' && !f.noLayer) {
  ACTIONS.push({ id: 'adjust:' + f.id, label: f.name.replace('…', ''), enabled: hasDoc, run: () => ops.newAdjustmentLayer(f) });
}

// Las acciones que se pueden repetir quedan grabadas si hay una grabación en curso
for (const a of ACTIONS) { const run = a.run; a.run = () => { recordAction(a.id, a.label.replace('…', '')); return run(); }; }

export const actionById = new Map(ACTIONS.map(a => [a.id, a]));

async function newGuideDialog() {
  const v = await promptDialog('Nueva guía', 'Posición (px). Usa «v 100» para vertical u «h 100» para horizontal', 'v 100');
  if (!v || !app.doc) return;
  const m = v.trim().match(/^([vh])\s*(-?\d+(?:\.\d+)?)$/i);
  if (!m) { app.toast('Formato no válido. Ejemplo: v 100', 'warn'); return; }
  (m[1].toLowerCase() === 'v' ? app.doc.guides.v : app.doc.guides.h).push(+m[2]);
  app.viewport.requestRender();
}

export function shortcutList(): [string, string][] {
  const out: [string, string][] = [];
  for (const t of app.tools.values()) if (t.key) out.push([t.key, 'Herramienta: ' + t.name]);
  out.push(['Mayús + letra', 'Alternar herramientas del mismo grupo'], ['Espacio (mantener)', 'Desplazar con la mano'],
    ['[ y ]', 'Reducir / aumentar tamaño del pincel'], ['D', 'Colores por defecto'], ['X', 'Intercambiar colores'], ['1 … 9, 0', 'Opacidad 10 % … 90 %, 100 % (herramienta o capa)'], ['Dos cifras seguidas', 'Opacidad exacta (4 y 5 = 45 %)'], ['Mayús + 1 … 0', 'Flujo del pincel'], ['Mayús + [ y ]', 'Reducir / aumentar la dureza del pincel'], ['Alt + Mayús + clic derecho', 'Selector de color rápido junto al puntero'], ['Alt + clic derecho y arrastrar', 'Tamaño (horizontal) y dureza (vertical) del pincel'], ['F', 'Pantalla completa'],
    ['Alt + rueda', 'Zoom'], ['Flechas', 'Mover la capa 1 px (Mayús: 10 px)'], ['Intro / Esc', 'Aplicar / cancelar (recorte, transformación, texto)']);
  for (const a of ACTIONS) if (a.keys) out.push([a.keys[0], a.label.replace('…', '')]);
  return out;
}

/** Muestra un panel: abre su grupo si estaba cerrado y activa su pestaña. */
function showPanel(name: string) {
  document.body.classList.remove('hide-panels');
  const tab = [...document.querySelectorAll('.tg-tab')].find(t => t.textContent === name || t.textContent === tr(name)) as HTMLElement | undefined;
  if (!tab) return;
  tab.closest('.tab-group')?.classList.remove('closed');
  tab.click();
  requestAnimationFrame(() => app.viewport.resize());
}

// ---- Atajos personalizados ----------------------------------------------------------------
const KEYS_STORE = 'editor.keys';
const factoryKeys = new Map(ACTIONS.map(a => [a.id, a.keys ? [...a.keys] : undefined]));
/** Atajos cambiados por el usuario (id de la acción → combinaciones). */
export function customKeys(): Record<string, string[]> { try { return JSON.parse(localStorage.getItem(KEYS_STORE) || '{}'); } catch { return {}; } }
export function applyCustomKeys() {
  const c = customKeys();
  for (const a of ACTIONS) { const k = c[a.id] ?? factoryKeys.get(a.id); a.keys = k && k.length ? [...k] : undefined; }
  window.dispatchEvent(new Event('editor-keys'));
}
/** Asigna una combinación a una acción (se la quita a la que la tuviera). Devuelve el nombre de esa otra acción. */
export function setActionKey(id: string, combo: string | null): string | null {
  const c = customKeys(); let taken: string | null = null;
  if (combo) for (const a of ACTIONS) if (a.id !== id && (a.keys ?? []).includes(combo)) { c[a.id] = (a.keys ?? []).filter(k => k !== combo); taken = a.label.replace('…', ''); }
  c[id] = combo ? [combo] : [];
  try { localStorage.setItem(KEYS_STORE, JSON.stringify(c)); } catch { /* */ }
  applyCustomKeys(); return taken;
}
export function resetKeys() { try { localStorage.removeItem(KEYS_STORE); } catch { /* */ } applyCustomKeys(); }
applyCustomKeys();
