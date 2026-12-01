// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T13:48:01.801Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-Bww8W2cT.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-CYe6SJYi.js", "./assets/animaudio-DWnuPF7g.js", "./assets/artist-C0urDiMl.js", "./assets/artistic-9bozAMm3.js", "./assets/arw-DiUUC9aW.js", "./assets/audiostudio-B3Yy1P6t.js", "./assets/bgswap-Br2YWvKB.js", "./assets/boot-46ogWiYx.js", "./assets/camera-BlYWG5b6.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-Dmz8K9hh.js", "./assets/create-CQwAU8JL.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-DSxj5EWp.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-6TqbLuf4.js", "./assets/esm-CwqgkzKN.js", "./assets/esm-Ya3SN4VS.js", "./assets/expand-CsxWq_pE.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Db6SUdvW.js", "./assets/gamedev-BfPMgzgV.js", "./assets/gameui-BTGTa9w6.js", "./assets/gamextra-CC5F0Akr.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-B0Xeq9_z.js", "./assets/index-D5zRBebX.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-dk_eMtPK.js", "./assets/more2-CB2TNdFd.js", "./assets/nef-B0Nsmd_h.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-DS6N0OUt.js", "./assets/patheffects-Bh46dJx7.js", "./assets/pdfvector-BgtRYODc.js", "./assets/perf-DvKks0bN.js", "./assets/play-l1-C-uKl.js", "./assets/premium-VdQUwfGv.js", "./assets/premium2-3IB82ow1.js", "./assets/proui-BjmTmurv.js", "./assets/psd-B8T-HZOz.js", "./assets/raster-DkifNU4_.js", "./assets/rawdev-DktWD7Rj.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-DUzO0zui.js", "./assets/rig-Cz3G_ibH.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BBSlBYei.js", "./assets/sky-CZ7leYjL.js", "./assets/subject-2dezzhk4.js", "./assets/svgexport-BSqVwQEh.js", "./assets/svgimport-DEbUsqQE.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-W2RjfNCw.js", "./assets/texdetails-DhKCeRxb.js", "./assets/textures-CtzXt9KS.js", "./assets/tilemap-DZpYmkg9.js", "./assets/touchtour-D6jYLNZT.js", "./assets/trace-DAe1yEPE.js", "./assets/tutorial-BfvpMD-T.js", "./assets/unique-BVPJ9903.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-N1iTDQjG.js", "./assets/watermark-CvNEHR3Z.js", "./assets/web-CN9p0mMY.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-BlqQ0MCH.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
