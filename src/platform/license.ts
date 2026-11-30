// Comprobación de las compras de Google Play sin servidor.
//
// Google firma cada compra (el JSON original de la compra) con la clave privada de la app; la clave PÚBLICA aparece en
// Play Console › Monetizar › Configuración de monetización («Licencias»). Aquí se comprueba esa firma (RSA con SHA-1,
// como hace Google Play) con WebCrypto: una compra solo cuenta si la firma es válida, es de este paquete y de este
// producto y está pagada (no pendiente). Así, cambiar un valor guardado en el dispositivo no desbloquea Pro: haría
// falta una compra firmada por Google.
//
// Límite conocido (documentado en docs/MONETIZACION.md): sin un servidor propio no se puede saber si una compra válida
// se ha copiado de otro dispositivo; para eso habría que consultar la API de Google Play Developer desde un servidor.

export type SignedPurchase = { receipt: string; signature: string };
export type PurchaseInfo = { orderId?: string; packageName: string; productId?: string; productIds?: string[]; purchaseTime: number; purchaseState: number; purchaseToken: string; acknowledged?: boolean };

const b64 = (s: string) => Uint8Array.from(atob(s.replace(/\s+/g, '')), c => c.charCodeAt(0));
const keys = new Map<string, Promise<CryptoKey>>();
function importKey(pem: string): Promise<CryptoKey> {
  const clean = pem.replace(/-----[^-]+-----/g, '').replace(/\s+/g, '');
  if (!keys.has(clean)) keys.set(clean, crypto.subtle.importKey('spki', b64(clean), { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-1' }, false, ['verify']));
  return keys.get(clean)!;
}

/** ¿Está firmada por Google con la clave de la app? (si la clave o la firma no son válidas: no) */
export async function verifySignature(p: SignedPurchase, publicKey: string): Promise<boolean> {
  if (!publicKey || !p?.receipt || !p?.signature || !crypto?.subtle) return false;
  try {
    const key = await importKey(publicKey);
    return await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64(p.signature), new TextEncoder().encode(p.receipt));
  } catch { return false; }
}

/** Lee el JSON de la compra (sin comprobar nada). */
export function parsePurchase(p: SignedPurchase): PurchaseInfo | null {
  try { const j = JSON.parse(p.receipt); return j && typeof j === 'object' ? j : null; } catch { return null; }
}

export type Verdict = 'valid' | 'pending' | 'invalid';
/** Compra válida de este producto y este paquete: firmada por Google y pagada. Pendiente: firmada pero aún sin pagar. */
export async function checkPurchase(p: SignedPurchase, o: { publicKey: string; packageName: string; productId: string }): Promise<Verdict> {
  const info = parsePurchase(p);
  if (!info) return 'invalid';
  const ids = info.productIds ?? (info.productId ? [info.productId] : []);
  if (info.packageName !== o.packageName || !ids.includes(o.productId)) return 'invalid';
  if (!(await verifySignature(p, o.publicKey))) return 'invalid';
  // purchaseState del JSON original: 0 comprada, 1 cancelada, 2 pendiente (4 en algunas versiones de la biblioteca)
  if (info.purchaseState === 0) return 'valid';
  if (info.purchaseState === 2 || info.purchaseState === 4) return 'pending';
  return 'invalid';
}
