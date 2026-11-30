// Conexión real con Google Play Billing (capacitor-plugin-cdv-purchase, Billing Library 9) y con AdMob
// (@capacitor-community/admob, con el consentimiento UMP de Google). Solo se carga dentro de la app de Android.

import storeCfg from './store-config.json';
import type { BillingBridge } from './pro';
import type { AdsBridge } from './ads';
import type { SignedPurchase } from './license';

// Bloque de anuncios de EJEMPLO que publica Google para pruebas (muestra anuncios de prueba, no genera ingresos).
// Solo se usa si no se ha puesto el identificador real; la compilación de publicación se niega a generarse sin él.
const TEST_BANNER = 'ca-app-pub-3940256099942544/6300978111';

export async function playBilling(): Promise<BillingBridge> {
  const { store, ProductType, Platform, ErrorCode, LogLevel } = await import('capacitor-plugin-cdv-purchase');
  const id = storeCfg.proProductId;
  store.verbosity = LogLevel.ERROR; // sin datos de compras en el registro
  const signed = (t: any): SignedPurchase | null => {
    const n = t?.nativePurchase; return n?.receipt && n?.signature ? { receipt: n.receipt, signature: n.signature } : null;
  };
  const mine = (t: any) => (t?.products ?? []).some((p: any) => p.id === id);
  const all = () => store.localReceipts.flatMap((r: any) => r.transactions).filter(mine).map(signed).filter(Boolean) as SignedPurchase[];
  return {
    async start(cb) {
      store.register([{ id, type: ProductType.NON_CONSUMABLE, platform: Platform.GOOGLE_PLAY }]);
      store.when()
        .productUpdated((p: any) => { if (p.id === id && p.pricing?.price) cb.price(p.pricing.price); })
        .approved((t: any) => { if (mine(t)) cb.purchases(all(), false); })
        .pending((t: any) => { if (mine(t)) cb.purchases(all(), false); })
        .receiptsReady(() => cb.purchases(all(), true));
      const errs = await store.initialize([Platform.GOOGLE_PLAY]);
      return errs?.length ? errs.map((e: any) => e.message).join('; ') : null;
    },
    async buy() {
      const offer = store.get(id, Platform.GOOGLE_PLAY)?.getOffer();
      if (!offer) return 'Photocap Pro no está disponible ahora mismo en Google Play';
      const err: any = await store.order(offer);
      if (!err) return 'ok';
      return err.code === ErrorCode.PAYMENT_CANCELLED ? 'cancelled' : String(err.message || err.code);
    },
    async restore() { const err: any = await store.restorePurchases(); return err ? String(err.message || err.code) : null; },
    async finish(p) {
      for (const r of store.localReceipts as any[]) for (const t of r.transactions) { const s = signed(t); if (s && s.signature === p.signature) await t.finish(); }
    },
  };
}

export async function admob(): Promise<AdsBridge> {
  const { AdMob, BannerAdPosition, BannerAdSize, BannerAdPluginEvents, AdmobConsentStatus } = await import('@capacitor-community/admob');
  const adId = storeCfg.admobBannerAndroid || TEST_BANNER, testing = !storeCfg.admobBannerAndroid;
  let created = false; // el anuncio se crea una vez; después solo se oculta y se vuelve a mostrar
  return {
    async init() {
      // consentimiento (Europa y otros sitios donde la ley lo pide): se pregunta antes de pedir ningún anuncio
      let info = await AdMob.requestConsentInfo();
      if (info.status === AdmobConsentStatus.REQUIRED && info.isConsentFormAvailable) info = await AdMob.showConsentForm();
      if (info.canRequestAds) await AdMob.initialize({ initializeForTesting: testing });
      return { canRequestAds: info.canRequestAds, privacyOptions: String(info.privacyOptionsRequirementStatus) === 'REQUIRED' };
    },
    async show() {
      if (created) return AdMob.resumeBanner();
      await AdMob.showBanner({ adId, adSize: BannerAdSize.ADAPTIVE_BANNER, position: BannerAdPosition.BOTTOM_CENTER, margin: 0, isTesting: testing });
      created = true;
    },
    hide: () => AdMob.hideBanner(),
    async remove() { created = false; await AdMob.removeBanner(); },
    onHeight(cb) { AdMob.addListener(BannerAdPluginEvents.SizeChanged, (s: any) => cb(s?.height ?? 0)); },
    privacyOptions: () => AdMob.showPrivacyOptionsForm(),
  };
}
