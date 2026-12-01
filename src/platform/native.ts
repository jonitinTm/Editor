// Integración con la app de Android (Capacitor). En la web nada de esto se carga: isNative() es falso y el resto del
// módulo solo se importa cuando la app corre dentro de Android.
//
// - Guardar archivos: el WebView de Android no guarda las descargas de la web, así que se usa el diálogo «Guardar como»
//   del sistema (plugin propio PhotocapFiles, ver android/.../SaveFilePlugin.java), escribiendo por trozos.
// - Botón «Atrás»: cierra primero lo que esté abierto (ventana, menú); nunca cierra la app de golpe con trabajo sin
//   guardar.
// - Ciclo de vida: al pasar a segundo plano se hace la copia de recuperación al momento.
// - Enlaces: los de otras webs se abren en el navegador; la política de privacidad, en su página pública.

export const PUBLIC_SITE = 'https://jonitintm.github.io/Editor/';

/** ¿Corre dentro de la app de Android? (Capacitor inyecta window.Capacitor antes de cargar la web) */
export function isNative(): boolean {
  if (typeof __NATIVE__ !== 'undefined' && !__NATIVE__) return false; // versión de un solo archivo: nunca
  try { return !!(window as any).Capacitor?.isNativePlatform?.(); } catch { return false; }
}

type FilesPlugin = {
  create(o: { name: string; mime: string }): Promise<{ id: string }>;
  write(o: { id: string; data: string }): Promise<void>;
  close(o: { id: string }): Promise<{ uri: string }>;
  abort(o: { id: string }): Promise<void>;
  shareCreate(o: { name: string }): Promise<{ id: string }>;
  shareSend(o: { id: string; mime: string; title: string }): Promise<void>;
  decodeCreate(o: Record<string, never>): Promise<{ id: string }>;
  decodeRun(o: { id: string; maxPixels: number }): Promise<{ size: number; width: number; height: number }>;
  decodeRead(o: { id: string; offset: number }): Promise<{ data: string; last: boolean }>;
  incomingList(o: Record<string, never>): Promise<{ files: { id: string; name: string; mime: string; size: number }[] }>;
  incomingRead(o: { id: string; offset: number }): Promise<{ data: string; last: boolean }>;
  addListener?(ev: 'incoming', fn: () => void): Promise<unknown>;
};
let files: FilesPlugin | null = null;
async function filesPlugin(): Promise<FilesPlugin> {
  if (!files) { const { registerPlugin } = await import('@capacitor/core'); files = registerPlugin<FilesPlugin>('PhotocapFiles'); }
  return files;
}
/** Solo para las pruebas automáticas (plugin simulado). */
export const __setFilesPlugin = (f: FilesPlugin | null) => { files = f; };
const CHUNK = 3 * 1024 * 1024; // 3 MB por trozo (4 MB en base64): no llena la memoria con archivos grandes
function base64(b: Blob): Promise<string> {
  return new Promise((res, rej) => { const r = new FileReader(); r.onload = () => { const s = String(r.result); res(s.slice(s.indexOf(',') + 1)); }; r.onerror = () => rej(r.error); r.readAsDataURL(b); });
}

/** Guarda con el diálogo del sistema. Si se cancela, lanza AbortError (como el «Guardar como» de la web). */
export async function nativeSave(blob: Blob, filename: string): Promise<void> {
  const p = await filesPlugin();
  let id: string;
  try { ({ id } = await p.create({ name: filename, mime: blob.type || 'application/octet-stream' })); }
  catch (e: any) {
    if (e?.code === 'CANCELLED' || /cancel/i.test(String(e?.message))) throw new DOMException('Cancelado', 'AbortError');
    throw e;
  }
  try {
    for (let i = 0; i < blob.size; i += CHUNK) await p.write({ id, data: await base64(blob.slice(i, i + CHUNK)) });
    await p.close({ id });
  } catch (e) {
    // a medias: se borra el archivo incompleto para que no parezca bueno
    try { await p.abort({ id }); } catch { /* */ }
    throw e;
  }
}

/** Comparte con el menú «Compartir» de Android (WhatsApp, Instagram, Quick Share…): el archivo va a la caché de la
 *  app, por trozos, y Android solo deja leerlo a la app que se elija. */
export async function nativeShare(blob: Blob, filename: string, title: string): Promise<void> {
  const p = await filesPlugin();
  const { id } = await p.shareCreate({ name: filename });
  try {
    for (let i = 0; i < blob.size; i += CHUNK) await p.write({ id, data: await base64(blob.slice(i, i + CHUNK)) });
    await p.shareSend({ id, mime: blob.type || 'image/png', title });
  } catch (e) { try { await p.abort({ id }); } catch { /* */ } throw e; }
}

/** Abre con Android una foto que el WebView no entiende (HEIC/HEIF de iPhone o de Samsung): va y vuelve por trozos y
 *  llega como JPG de alta calidad (ya girada según la foto y, si es enorme, reducida a `maxPixels`). */
export async function nativeDecodeImage(blob: Blob, maxPixels: number): Promise<Blob> {
  const p = await filesPlugin();
  const { id } = await p.decodeCreate({});
  try {
    for (let i = 0; i < blob.size; i += CHUNK) await p.write({ id, data: await base64(blob.slice(i, i + CHUNK)) });
    await p.decodeRun({ id, maxPixels });
  } catch (e) { try { await p.abort({ id }); } catch { /* */ } throw e; }
  const parts: BlobPart[] = []; let off = 0;
  for (let k = 0; k < 10000; k++) {
    const r = await p.decodeRead({ id, offset: off });
    const bin = atob(r.data), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    parts.push(u); off += u.length; if (r.last || !u.length) break;
  }
  return new Blob(parts, { type: 'image/jpeg' });
}

const fromB64 = (b: string) => { const bin = atob(b), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; };
/** Fotos que han llegado de otras apps («Compartir → Photocap», «Abrir con»), ya copiadas por Android a la caché. */
export async function takeIncoming(): Promise<File[]> {
  const p = await filesPlugin(), { files: list } = await p.incomingList({}), out: File[] = [];
  for (const f of list) {
    try {
      const parts: BlobPart[] = []; let off = 0;
      for (let k = 0; k < 10000; k++) { const r = await p.incomingRead({ id: f.id, offset: off }); const u = fromB64(r.data); parts.push(u); off += u.length; if (r.last || !u.length) break; }
      out.push(new File(parts, f.name || 'Foto', { type: f.mime || '' }));
    } catch (e) { console.warn('No se pudo leer una foto recibida', e); }
  }
  return out;
}
/** Abre lo que llegue de otras apps: lo que había al arrancar y lo que llegue con la app ya abierta. */
export async function watchIncoming(open: (files: File[]) => void) {
  const p = await filesPlugin();
  const take = async () => { const f = await takeIncoming(); if (f.length) open(f); };
  try { await p.addListener?.('incoming', () => { take(); }); } catch { /* */ }
  await take();
}

/** Qué hace el botón «Atrás»: cerrar lo que esté encima (ventana, menú); con trabajo sin guardar, la primera vez solo
 *  avisa; si no, la app pasa a segundo plano (no se cierra: Android la conserva y la copia de recuperación ya está hecha). */
let lastBack = 0;
/** Todo lo que se abre encima y se cierra con Esc: ventanas, menús, guías, buscador, selector de idioma, color rápido… */
export const OVERLAYS = '.modal-overlay, .menu.open, .mm-overlay, .first-lang-ov, .tt-overlay, .cmd-overlay, .color-pop';
/** Lo que está encima de todo (el último que se abrió), o null. */
export function topOverlay(): HTMLElement | null {
  const all = [...document.querySelectorAll<HTMLElement>(OVERLAYS)].filter(e => e.isConnected && getComputedStyle(e).display !== 'none');
  return all.pop() ?? null;
}
/** Cierra lo de arriba con Esc sobre ello (o su campo activo): así lo recibe quien escucha en el propio elemento y también el documento. */
export function closeTop() {
  const top = topOverlay(), act = document.activeElement as HTMLElement | null;
  const target = top && act && top.contains(act) ? act : top ?? document.body;
  target.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
}
export function backAction(unsaved: boolean, now = Date.now()): 'close' | 'confirm' | 'exit' {
  if (topOverlay()) return 'close';
  if (unsaved && now - lastBack > 2500) { lastBack = now; return 'confirm'; }
  return 'exit';
}

/** Se llama al arrancar, solo dentro de Android. */
export async function setupNative(o: { autosave: () => void; hasUnsaved: () => boolean; toast: (m: string, k?: string) => void }) {
  document.documentElement.classList.add('native-app');
  const { App } = await import('@capacitor/app');

  App.addListener('backButton', () => {
    const a = backAction(o.hasUnsaved());
    if (a === 'close') { closeTop(); return; }
    o.autosave();
    if (a === 'confirm') { o.toast('Pulsa «Atrás» otra vez para salir. Tu trabajo queda en la copia de recuperación.'); return; }
    App.minimizeApp();
  });
  // a segundo plano: copia de recuperación al momento (Android puede cerrar la app sin avisar)
  App.addListener('pause', () => o.autosave());
  App.addListener('appStateChange', s => { if (!s.isActive) o.autosave(); });

  // Enlaces que abren otra ventana: en Android se abren en el navegador (las páginas propias, en la web pública)
  document.addEventListener('click', e => {
    const a = (e.target as HTMLElement).closest?.('a[target="_blank"]') as HTMLAnchorElement | null;
    if (!a || !a.href) return;
    e.preventDefault();
    const u = new URL(a.href, location.href);
    const ext = u.origin === location.origin ? new URL(u.pathname.replace(/^\/+/, ''), PUBLIC_SITE).href : u.href;
    // Capacitor abre en el navegador del sistema las direcciones que no son de la app
    window.location.href = ext;
  }, true);
}
