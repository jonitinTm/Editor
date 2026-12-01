// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T13:19:00.654Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-Dvua_clb.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-BButHDyt.js", "./assets/animaudio-DVz2Wwuv.js", "./assets/artist-F9B0aL-3.js", "./assets/artistic-BriIss9n.js", "./assets/arw-BTAqbroL.js", "./assets/audiostudio-BcJ5vV32.js", "./assets/bgswap-DDp0na4X.js", "./assets/boot-DQaLL7_N.js", "./assets/camera-CzHBGpiK.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-BtDD7wwa.js", "./assets/create-DMy8nAOV.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-C8tzD70W.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-bJAE5xQd.js", "./assets/esm-B-IDDitQ.js", "./assets/esm-Bu6nR_dJ.js", "./assets/expand-B_KT3Pi6.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-B5LzL5cS.js", "./assets/gamedev-BsHPxgZT.js", "./assets/gameui-B7rshZ2P.js", "./assets/gamextra-DZ15TrJd.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-B5FmogfM.css", "./assets/index-C8S1o1ou.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-Bx-RA8HO.js", "./assets/more2-BGmC2OXv.js", "./assets/nef-hCMWPwo9.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-MiEjlUGj.js", "./assets/patheffects-DsOqCiDR.js", "./assets/pdfvector-CI_PEwou.js", "./assets/perf-CKsdAPmb.js", "./assets/play-Bs32r_Cg.js", "./assets/premium-asekJsnb.js", "./assets/premium2-ClHvehjh.js", "./assets/proui-YwinLpXx.js", "./assets/psd-vZ_zu-UT.js", "./assets/raster-BDgkUVa4.js", "./assets/rawdev-D7XnWUxQ.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BoXGG6ad.js", "./assets/rig-Cp1aGXFx.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-D9q9rJtJ.js", "./assets/sky-DglpKHpq.js", "./assets/subject-__QlBwdr.js", "./assets/svgexport-CZ2AxHeR.js", "./assets/svgimport-Cp4cBd0U.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-MK6r3YNj.js", "./assets/texdetails-BGyiymDR.js", "./assets/textures-D9rLp1r6.js", "./assets/tilemap-BsXxuq41.js", "./assets/touchtour-CZwTvv_b.js", "./assets/trace-DEBI9vWB.js", "./assets/tutorial-W3PkEQP3.js", "./assets/unique-BvG6Q8YZ.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-DypSRq5A.js", "./assets/watermark-Cgj-usGV.js", "./assets/web-5x-gPLpX.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-qKIGz48B.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
