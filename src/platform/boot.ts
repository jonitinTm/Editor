// Arranque de la parte de Android: se importa solo si isNative().
import { app } from '../ui/app';
import { prefs } from '../ui/prefs';
import { setupNative } from './native';
import { startPro } from './pro';
import { startAds } from './ads';

export async function bootNative(autosave: () => void) {
  await setupNative({ autosave: () => { if (prefs.autosave) autosave(); }, hasUnsaved: () => app.docs.some(d => d.modified), toast: (m, k) => app.toast(m, k as any) });
  const { playBilling, admob } = await import('./play');
  // primero Pro (solo comprueba la compra guardada: al momento y sin conexión), luego los anuncios, que ya saben si hay
  // que mostrarlos; la conexión con Google Play termina en segundo plano
  try { await startPro(await playBilling()); } catch (e) { console.warn('Google Play Billing no disponible', e); }
  const { welcomeProLink } = await import('./proui');
  welcomeProLink();
  try { await startAds(await admob()); } catch (e) { console.warn('Anuncios no disponibles', e); }
}
