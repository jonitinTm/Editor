// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-30T18:48:32.590Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-CEbut-Kn.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-DWo-ZDHk.js", "./assets/animaudio-CFg_VRgn.js", "./assets/artist-TzaPATdI.js", "./assets/artistic-BZmSSSEe.js", "./assets/arw-DLvACFEW.js", "./assets/audiostudio-Bbd2gfOj.js", "./assets/boot-CFx79e36.js", "./assets/camera-B9Yegd8j.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-BWq-spXb.js", "./assets/create-RaUCuFo5.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-Dz_uQnFG.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-3boTxmYD.js", "./assets/esm-BdMIF14x.js", "./assets/esm-CMLQzsy2.js", "./assets/expand-DsoSITKY.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Cgus2Ctw.js", "./assets/gamedev-DMd593Bb.js", "./assets/gameui-DFtygMkx.js", "./assets/gamextra-BD94J2-N.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-CCWjmo-H.css", "./assets/index-CL1Tq2xR.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-Bz7JorZQ.js", "./assets/more2-CsX4Zoju.js", "./assets/nef-9KRZp59j.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-RVR9-bSQ.js", "./assets/patheffects-DkrXIL9U.js", "./assets/pdfvector-BEDIwYkL.js", "./assets/perf-c3jMT7Qi.js", "./assets/play-BayELpim.js", "./assets/premium-B2zMaDCU.js", "./assets/premium2-DJIxJ-ZM.js", "./assets/proui-DeCW-32K.js", "./assets/psd-DDUFjooq.js", "./assets/raster-DkbIqXWi.js", "./assets/rawdev-KRJCU8MT.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BeVh0GiI.js", "./assets/rig-BbJCN-_V.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-xxSWYg1n.js", "./assets/sky-l6lpZv1W.js", "./assets/subject-CSlHThhU.js", "./assets/svgexport-BOEsS392.js", "./assets/svgimport-CTXF0U6S.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-yysNWrzS.js", "./assets/texdetails-Cu0SOKsU.js", "./assets/textures-B39FYm3y.js", "./assets/tilemap-DxfGjM-H.js", "./assets/touchtour-BA8NvzzH.js", "./assets/trace-Y1lqLVAU.js", "./assets/tutorial-BCoASiWm.js", "./assets/unique-CdIySyUE.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-jA02XIbz.js", "./assets/watermark-B4Y3Ashh.js", "./assets/web-Dj9j8YhF.js", "./assets/web-isBZiI7F.js", "./assets/wideangle-DQoB0eXc.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
