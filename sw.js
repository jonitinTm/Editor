// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T14:00:48.947Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-BkJ2CNpr.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-z2BtK-79.js", "./assets/animaudio-JRI41c8k.js", "./assets/artist-C662Rnt9.js", "./assets/artistic-Lzfabww-.js", "./assets/arw-DwtfFR8z.js", "./assets/audiostudio-BiCJIoRp.js", "./assets/bgswap-CjYjbUH1.js", "./assets/boot-Coal0n85.js", "./assets/camera-D0i5mq03.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-BOz-uFBZ.js", "./assets/create-DIQKyMSS.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-CZnFAuoE.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-Dw3qMEoj.js", "./assets/esm-C-d7HYeA.js", "./assets/esm-DD-Wwqp-.js", "./assets/expand-D8SBdCek.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-DVWhA1KI.js", "./assets/gamedev-DKOYwVsv.js", "./assets/gameui-Dk1BiWMA.js", "./assets/gamextra-CVhoKtyw.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-ApMB8x7A.js", "./assets/index-D5zRBebX.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-Ct-xticw.js", "./assets/more2-Chtt5PQj.js", "./assets/nef-BGNstLtq.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-zY807GHv.js", "./assets/patheffects-CzGiJNbq.js", "./assets/pdfvector-r04GEThj.js", "./assets/perf-H1TkN1v3.js", "./assets/play-DSYXohBf.js", "./assets/premium-B_Udhf8e.js", "./assets/premium2-CcRDs_aP.js", "./assets/proui-COu6a7CX.js", "./assets/psd-DumvPewZ.js", "./assets/raster-JQ5aNsWr.js", "./assets/rawdev-DztbCPBd.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BMR9c4u_.js", "./assets/rig-DBsT4cnr.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BdWTEpPo.js", "./assets/sky-B1n_er2z.js", "./assets/subject-C06IEa7t.js", "./assets/svgexport-DwzXMEqj.js", "./assets/svgimport-Cf5JdcZq.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-BdAda-jU.js", "./assets/texdetails-C3BOmcD4.js", "./assets/textures-CaSwbGir.js", "./assets/tilemap-Bp-GdkJH.js", "./assets/touchtour-D_4wYuVS.js", "./assets/trace-zbHqfcg8.js", "./assets/tutorial-BjLGwIDy.js", "./assets/unique-ComFUYad.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-BfX8_jQa.js", "./assets/watermark-omRX0-Fs.js", "./assets/web-Cn3nOOaL.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-DTKfbF1q.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE && k.startsWith('editor-')).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
// «Compartir» de Android hacia el editor (fotos o proyectos enviados desde otro dispositivo): se guardan un momento y
// se abre el editor, que los recoge al arrancar
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method === 'POST' && u.origin === location.origin && u.searchParams.has('share-target')) {
    e.respondWith((async () => {
      try {
        const form = await e.request.formData(), files = form.getAll('files').filter(f => f && typeof f !== 'string');
        const c = await caches.open('editor-shared');
        for (const k of await c.keys()) await c.delete(k);
        let i = 0; for (const f of files) await c.put(`./shared/${i++}`, new Response(f, { headers: { 'content-type': f.type || 'application/octet-stream', 'x-name': encodeURIComponent(f.name || 'archivo') } }));
      } catch { /* sin archivos */ }
      return Response.redirect('./?shared=1', 303);
    })());
    return;
  }
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; }).catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || caches.match('./'))));
});
