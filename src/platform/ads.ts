// Publicidad discreta de la versión gratuita de Android (AdMob).
//
// Reglas (comprobadas por las pruebas automáticas):
// - Un único anuncio de banda (banner) abajo, SOLO en la pantalla de inicio (sin documento abierto). Nunca encima del
//   lienzo, dentro de una ventana o menú, durante una exportación ni sobre botones: la interfaz se encoge la altura del
//   anuncio, así que no tapa nada.
// - Sin anuncios a pantalla completa ni que interrumpan el trabajo.
// - Para usuarios Pro no se carga ningún anuncio (ni siquiera se inicia AdMob).
// - Antes de pedir anuncios se pide el consentimiento cuando la ley lo exige (UMP de Google: Europa, Reino Unido…), y
//   desde Ajustes se puede cambiar («Opciones de privacidad de los anuncios»).

import { isPro, onProChange } from './pro';
import { OVERLAYS } from './native';

export interface AdsBridge {
  /** Consentimiento (UMP) e inicio de AdMob. canRequestAds: si se pueden pedir anuncios; privacyOptions: si hay que ofrecer el botón para cambiar el consentimiento. */
  init(): Promise<{ canRequestAds: boolean; privacyOptions: boolean }>;
  show(): Promise<void>;
  hide(): Promise<void>;
  remove(): Promise<void>;
  /** Altura del anuncio en píxeles CSS cuando cambia (0 = oculto). */
  onHeight(cb: (h: number) => void): void;
  privacyOptions(): Promise<void>;
}

let bridge: AdsBridge | null = null, ready = false, canRequest = false, privacyOpt = false, shown = false, height = 0, busy = false;
let exporting = 0;
const listeners = new Set<() => void>();
export const adsState = () => ({ ready, canRequest, shown, height, privacyOptions: privacyOpt });
export function onAdsChange(f: () => void) { listeners.add(f); return () => listeners.delete(f); }

/** Mientras se exporta o se guarda no se muestra ningún anuncio. */
export async function duringExport<T>(f: () => Promise<T>): Promise<T> { exporting++; update(); try { return await f(); } finally { exporting--; update(); } }

/** ¿Es un buen momento para el anuncio? Solo la pantalla de inicio, sin ventanas ni menús encima. */
export function adAllowedNow(): boolean {
  if (isPro() || exporting) return false;
  if (document.visibilityState !== 'visible') return false;
  const w = document.querySelector<HTMLElement>('.welcome');
  if (!w || w.style.display === 'none' || !w.offsetParent) return false;
  if (document.querySelector(OVERLAYS + ', .recover-busy')) return false;
  return true;
}

function applyHeight() {
  const h = shown ? height : 0;
  document.body.classList.toggle('has-ad', h > 0);
  document.documentElement.style.setProperty('--ad-h', h + 'px');
}

let timer = 0;
export function update() {
  clearTimeout(timer);
  timer = window.setTimeout(async () => {
    if (!bridge || !ready || !canRequest || busy) return;
    const want = adAllowedNow();
    if (want === shown) return;
    busy = true;
    try {
      if (want) { await bridge.show(); shown = true; }
      else { shown = false; applyHeight(); await (isPro() ? bridge.remove() : bridge.hide()); }
    } catch { shown = false; }
    busy = false; applyHeight(); listeners.forEach(f => f());
    if (adAllowedNow() !== shown) update(); // cambió mientras tanto
  }, 150);
}

export async function startAds(b: AdsBridge) {
  bridge = b;
  b.onHeight(hh => { height = Math.max(0, Math.round(hh)); applyHeight(); listeners.forEach(f => f()); });
  onProChange(() => { if (isPro()) { shown = false; applyHeight(); bridge?.remove().catch(() => {}); } update(); });
  if (isPro()) return; // Pro: ni siquiera se inicia AdMob
  try { const r = await b.init(); canRequest = r.canRequestAds; privacyOpt = r.privacyOptions; } catch { canRequest = false; }
  ready = true;
  // cuándo volver a mirar: al abrir o cerrar documentos, ventanas o menús y al volver a la app
  // (solo cambios en el primer nivel de body —ventanas— y en la pantalla de inicio: nada que vigilar mientras se pinta)
  const mo = new MutationObserver(update);
  mo.observe(document.body, { childList: true });
  const w = document.querySelector('.welcome'); if (w) mo.observe(w, { attributes: true, attributeFilter: ['style'] });
  for (const ev of ['visibilitychange', 'click', 'keydown']) document.addEventListener(ev, update, true);
  update(); listeners.forEach(f => f());
}

export async function showAdPrivacyOptions() { if (bridge) await bridge.privacyOptions(); }
/** Solo para las pruebas automáticas en la web. */
export const __test = { reset: () => { bridge = null; ready = canRequest = privacyOpt = shown = false; height = 0; exporting = 0; listeners.clear(); applyHeight(); } };
