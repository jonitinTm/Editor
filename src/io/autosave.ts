// Guardado automático en el propio navegador (IndexedDB), para recuperar el
// trabajo si se cierra la pestaña por accidente. Nada sale del equipo.

import type { EditorDocument } from '../core/document';
import { autosaveData, openProject, openProjectData } from './files';

const DB = 'editor', STORE = 'autosave';
function db(): Promise<IDBDatabase> {
  return new Promise((res, rej) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE);
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
}
async function tx<T>(mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const d = await db();
  return new Promise((res, rej) => { const rq = fn(d.transaction(STORE, mode).objectStore(STORE)); rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error); });
}

export interface Saved { key: string; name: string; date: number; size: string; /** versiones anteriores */ blob?: Blob; data?: any; }
const uids = new WeakMap<EditorDocument, string>();
const lastStep = new WeakMap<EditorDocument, unknown>();
const uid = (d: EditorDocument) => { if (!uids.has(d)) uids.set(d, Date.now().toString(36) + Math.random().toString(36).slice(2, 8)); return uids.get(d)!; };

/** Aviso (una vez por documento) cuando no se ha podido hacer la copia: lo pone la interfaz. */
let warn: ((msg: string) => void) | null = null;
export function setAutosaveWarning(f: typeof warn) { warn = f; }
const warned = new WeakSet<EditorDocument>();
const lastBig = new WeakMap<EditorDocument, number>();
/** Píxeles × capas a partir de los que la copia se hace cada 2 minutos (y al salir) en vez de cada 15 s; por encima
 *  del máximo no cabe con seguridad en el almacenamiento y se pide guardar a mano. */
const BIG = 120e6, HUGE = 1500e6, BIG_EVERY = 120_000;

/** Guarda los documentos con cambios desde la última copia. Con `now` (la app pasa a segundo plano) no espera. */
export async function autosave(docs: EditorDocument[], now = false) {
  for (const d of docs) {
    if (d.embedded || !d.modified) continue;
    const step = d.history.steps[d.history.index];
    if (lastStep.get(d) === step) continue;
    const size = d.width * d.height * d.allLayers().length;
    if (size > HUGE) {
      if (!warned.has(d)) { warned.add(d); warn?.(`«${d.name}» es demasiado grande para la copia de recuperación automática: guárdalo con Archivo › Guardar (Ctrl+S)`); }
      continue;
    }
    // documentos grandes: copia menos a menudo (cuesta más), pero nunca se dejan sin copia
    if (size > BIG && !now && Date.now() - (lastBig.get(d) ?? 0) < BIG_EVERY) continue;
    try {
      // imágenes como archivos binarios y solo se codifican las capas que han cambiado (antes: todo a texto, cada vez)
      const data = await autosaveData(d);
      await tx('readwrite', s => s.put({ name: d.name, date: Date.now(), size: `${d.width} × ${d.height}`, data }, uid(d)));
      lastStep.set(d, step); lastBig.set(d, Date.now());
    } catch {
      // sin espacio o almacenamiento no disponible: se avisa una vez (antes se callaba)
      if (!warned.has(d)) { warned.add(d); warn?.(`No se ha podido hacer la copia de recuperación de «${d.name}» (¿falta espacio?). Guárdalo con Archivo › Guardar (Ctrl+S)`); }
    }
  }
}
export async function forget(d: EditorDocument) { try { await tx('readwrite', s => s.delete(uid(d))); lastStep.delete(d); } catch { /* */ } }
export async function listSaved(): Promise<Saved[]> {
  try {
    const keys = await tx('readonly', s => s.getAllKeys()) as string[], vals = await tx('readonly', s => s.getAll()) as any[];
    return vals.map((v, i) => ({ key: keys[i], ...v })).sort((a, b) => b.date - a.date);
  } catch { return []; }
}
export async function removeSaved(key: string) { try { await tx('readwrite', s => s.delete(key)); } catch { /* */ } }
export async function restoreSaved(s: Saved): Promise<EditorDocument> {
  const d = s.data ? await openProjectData(s.data) : await openProject(s.blob!);
  uids.set(d, s.key);
  return d;
}
