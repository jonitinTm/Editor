// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-03T13:23:43.294Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-CoGjxQTa.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-CGEBY9NN.js", "./assets/animaudio-Dq-WJvOp.js", "./assets/artist-CS8_OKBB.js", "./assets/artistic-DygXISmC.js", "./assets/arw-N_8ZZBiY.js", "./assets/audiostudio-twpNleUB.js", "./assets/bgswap-9E6ceFHE.js", "./assets/boot-CieuMNUY.js", "./assets/camera-BVclucdx.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-FBW3eJyp.js", "./assets/create-DWJFyvOS.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-ZK5xWtgw.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-C-kKYYQR.js", "./assets/esm-BngrB3AB.js", "./assets/esm-YUx3siQs.js", "./assets/expand-BL5DzH5m.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Cr5St7Wc.js", "./assets/gamedev-D2vecB76.js", "./assets/gameui-AmuxO6zP.js", "./assets/gamextra-C_EsdDFL.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-BoslvKKJ.js", "./assets/index-D5zRBebX.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-Bz0eQArg.js", "./assets/more2-D_ClMvBI.js", "./assets/nef-BJhJrdtw.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-Drwa3nNq.js", "./assets/patheffects-Dwspk4bd.js", "./assets/pdfvector-Cgc8O_0w.js", "./assets/perf-ANjPXIY9.js", "./assets/play-CA5YYo4-.js", "./assets/premium-C8S7u4LG.js", "./assets/premium2-Bo9bQYpZ.js", "./assets/proui-CDOLia3Y.js", "./assets/psd-BIsKeUrs.js", "./assets/raster-DMaLEjJY.js", "./assets/rawdev-C0dtgQoA.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BAB_bnJQ.js", "./assets/rig-CF9P7vho.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-xEpqDtes.js", "./assets/sky-CRiEGDxM.js", "./assets/subject-BW56CwI7.js", "./assets/svgexport-BZrDBAct.js", "./assets/svgimport-Cxe8upod.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-RaRrIVME.js", "./assets/texdetails-Bq4MaxNt.js", "./assets/textures-DD4FtZ8L.js", "./assets/tilemap-CDkP0hxl.js", "./assets/touchtour-BLx5-aUi.js", "./assets/trace-D5laaszM.js", "./assets/tutorial-DChdA9gn.js", "./assets/unique-CDT28_MO.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-75XLtdrb.js", "./assets/watermark-6C66xcyy.js", "./assets/web-Dj9j8YhF.js", "./assets/web-qP3oXCkO.js", "./assets/wideangle-tnZSeeVZ.js", "./assets/worker-BH-ywzYG.js"]).catch(() => {}))); });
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
