// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T14:03:09.567Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-rqViOyrQ.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-hfr0gqTX.js", "./assets/animaudio-DmhKY6so.js", "./assets/artist-DC-te6m2.js", "./assets/artistic-CNdeCJDf.js", "./assets/arw-CPlVjSo4.js", "./assets/audiostudio-hwLFT8Lf.js", "./assets/bgswap-CgH6YDhZ.js", "./assets/boot-ClDBJo8B.js", "./assets/camera-LzTL0I19.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-18NsYReb.js", "./assets/create-C4Cv1o3F.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-COREewAT.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-BlMKuQO1.js", "./assets/esm-D6yjbDhb.js", "./assets/esm-hnU5pPNj.js", "./assets/expand-DU1P5POG.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Dt2ySGUe.js", "./assets/gamedev-ClxQcwYm.js", "./assets/gameui-B1tUJOCX.js", "./assets/gamextra-FiAhdyKD.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-CwzAu5fx.js", "./assets/index-D5zRBebX.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-kFWrj8iL.js", "./assets/more2-DPr1zPyp.js", "./assets/nef-DecVPgTv.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-kxPsBJDx.js", "./assets/patheffects-DKOIrsN1.js", "./assets/pdfvector-_Eaeeg-j.js", "./assets/perf-CrZwxlYU.js", "./assets/play-jQP90SMw.js", "./assets/premium-Br31sdep.js", "./assets/premium2-CGOnh_A5.js", "./assets/proui-JVGcWThM.js", "./assets/psd-BscmhU2m.js", "./assets/raster-Ch42LG9u.js", "./assets/rawdev-BMjoh1GE.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BGsFkIUB.js", "./assets/rig-OcDp74eV.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BZ6pwZ1g.js", "./assets/sky-D-FM2ulO.js", "./assets/subject-Dj7xibGG.js", "./assets/svgexport-K6KZjIE4.js", "./assets/svgimport-DGy2AfTG.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-Cj4Y9pER.js", "./assets/texdetails-B1OTAbSU.js", "./assets/textures-ESUWsnXs.js", "./assets/tilemap-sJ3PDvvI.js", "./assets/touchtour-DK38xlTq.js", "./assets/trace-CRLQFAiV.js", "./assets/tutorial-DJ_fDaEP.js", "./assets/unique-DwVA_5um.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-C7gkbklv.js", "./assets/watermark-DV0adLT8.js", "./assets/web-6vT_g0DK.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-yG4yWezr.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
