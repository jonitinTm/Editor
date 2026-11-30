// Photocap Pro: compra única (sin suscripción) que quita los anuncios de la app de Android.
//
// Quién decide si se es Pro: solo Google Play. Una compra cuenta si Google la ha firmado (ver license.ts) y está pagada.
// - Al abrir sin conexión se usa la última compra firmada guardada, comprobando otra vez su firma (cambiar un valor
//   guardado no basta).
// - Al reinstalar o en otro dispositivo con la misma cuenta de Google, Play devuelve la compra al arrancar y con
//   «Restaurar compras».
// - Si Play confirma que la compra ya no existe (reembolso), se deja de ser Pro.
// - Pago pendiente (p. ej. en efectivo en una tienda): se avisa y Pro se activa cuando Google lo confirme.
// En la web no hay anuncios ni compras: todo es gratis.

import storeCfg from './store-config.json';
import { checkPurchase, parsePurchase, type SignedPurchase } from './license';

export const PRO_PRODUCT_ID: string = storeCfg.proProductId;
export const PACKAGE_NAME = 'io.github.jonitintm.photocap';

/** Lo que necesita este módulo de Google Play (la implementación real está en play.ts; las pruebas usan una simulada). */
export interface BillingBridge {
  /** Conecta con Play. Llama a `purchases` con las compras del producto (complete = es la lista entera que tiene Play). */
  start(cb: { purchases(list: SignedPurchase[], complete: boolean): void; price(p: string): void }): Promise<string | null>;
  /** Abre la compra de Play: 'ok' (el resultado llega por `purchases`), 'cancelled' o un mensaje de error. */
  buy(): Promise<'ok' | 'cancelled' | string>;
  restore(): Promise<string | null>;
  /** Confirma la compra a Google (si no se confirma en 3 días, Google la devuelve). */
  finish(p: SignedPurchase): Promise<void>;
}

export type ProState = 'free' | 'pro' | 'pending';
const KEY = 'photocap.pro';
let state: ProState = 'free', price: string | null = null, bridge: BillingBridge | null = null, connectError: string | null = null;
let licenseKey: string = storeCfg.playLicenseKey;
const subs = new Set<() => void>();
const emit = () => subs.forEach(f => { try { f(); } catch { /* */ } });

export const proState = () => state;
export const isPro = () => state === 'pro';
export const proPrice = () => price;
export const billingError = () => connectError;
export function onProChange(f: () => void) { subs.add(f); return () => subs.delete(f); }
function set(s: ProState) { if (s !== state) { state = s; emit(); } }

const cfg = () => ({ publicKey: licenseKey, packageName: PACKAGE_NAME, productId: PRO_PRODUCT_ID });
function saveCache(p: SignedPurchase | null) { try { if (p) localStorage.setItem(KEY, JSON.stringify({ receipt: p.receipt, signature: p.signature })); else localStorage.removeItem(KEY); } catch { /* */ } }
function readCache(): SignedPurchase | null { try { const v = JSON.parse(localStorage.getItem(KEY) || 'null'); return v && typeof v.receipt === 'string' && typeof v.signature === 'string' ? v : null; } catch { return null; } }

/** Lo que devuelve Play: decide el estado. */
async function onPurchases(list: SignedPurchase[], complete: boolean) {
  let best: ProState = 'free', valid: SignedPurchase | null = null;
  for (const p of list) {
    const v = await checkPurchase(p, cfg());
    if (v === 'valid') { best = 'pro'; valid = p; break; }
    if (v === 'pending') best = 'pending';
  }
  if (valid) {
    saveCache(valid); set('pro');
    if (!parsePurchase(valid)?.acknowledged) { try { await bridge?.finish(valid); } catch { /* se reintenta en el próximo arranque */ } }
    return;
  }
  if (best === 'pending' && state !== 'pro') { set('pending'); return; }
  // Play ha dado su lista completa y no hay compra: reembolsada o anulada → se deja de ser Pro
  if (complete) { saveCache(null); set('free'); }
}

/** Arranque: primero la compra guardada (funciona sin conexión), luego Play. */
export async function startPro(b: BillingBridge) {
  bridge = b;
  const cached = readCache();
  if (cached && (await checkPurchase(cached, cfg())) === 'valid') set('pro');
  else if (cached) saveCache(null); // guardado manipulado o de otra app: no vale
  // la conexión con Google Play sigue en segundo plano: sin Play Store o con mala conexión puede tardar mucho (o no
  // terminar nunca) y no debe retrasar nada más (anuncios, enlace «Quitar anuncios», la propia app)
  (async () => {
    try { connectError = await b.start({ purchases: (l, c) => { onPurchases(l, c); }, price: p => { price = p; emit(); } }); }
    catch (e: any) { connectError = String(e?.message ?? e); }
    emit();
  })();
  emit();
}

export async function buyPro(): Promise<'ok' | 'cancelled' | 'pro' | string> {
  if (state === 'pro') return 'pro';
  if (!bridge) return 'Google Play no está disponible';
  try { return await bridge.buy(); } catch (e: any) { return String(e?.message ?? e); }
}
export async function restorePro(): Promise<string | null> {
  if (!bridge) return 'Google Play no está disponible';
  try { return await bridge.restore(); } catch (e: any) { return String(e?.message ?? e); }
}

/** Solo para las pruebas automáticas en la web (en Android no existe). */
export const __test = { setLicenseKey: (k: string) => { licenseKey = k; }, reset: () => { state = 'free'; price = null; bridge = null; connectError = null; subs.clear(); }, readCache };
