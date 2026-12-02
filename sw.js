// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-02T16:04:38.133Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-Bf2xWd_h.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-CNNSsCv6.js", "./assets/animaudio-DhAzPHQa.js", "./assets/artist-zATGSiUF.js", "./assets/artistic-CY7P_NU2.js", "./assets/arw-DEwlWcbD.js", "./assets/audiostudio-CXtq15da.js", "./assets/bgswap-CQpjf78f.js", "./assets/boot-CJZ0vHlU.js", "./assets/camera-BPDF_wGN.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-D9j_Sj82.js", "./assets/create-DEwjOmMs.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-htmyORrq.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-Px6e6zYq.js", "./assets/esm-DXQn1GC_.js", "./assets/esm-R8Y42YcE.js", "./assets/expand-DXHx6S6L.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Ce9N3Ap7.js", "./assets/gamedev-DV80O4ZW.js", "./assets/gameui-D4HMDpCj.js", "./assets/gamextra-D61ApZTS.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-B2qoaetT.js", "./assets/index-D5zRBebX.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-C650cDX7.js", "./assets/more2-C8Bh4yOF.js", "./assets/nef-UxRHDKaF.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-BYNAT2gD.js", "./assets/patheffects-v5tKV0K-.js", "./assets/pdfvector-Cx525eFS.js", "./assets/perf-DqqSMrV_.js", "./assets/play-D6vJZiue.js", "./assets/premium-CQ6lprmS.js", "./assets/premium2-DmAkDmlD.js", "./assets/proui-CQ-yB8ps.js", "./assets/psd-BJJKZyhx.js", "./assets/raster-CwQGVlnG.js", "./assets/rawdev-DaJ3sq1N.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-DpsKvWHb.js", "./assets/rig-DroWo7c7.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BG6GuFbl.js", "./assets/sky-NFW8SRep.js", "./assets/subject-B7zs67dS.js", "./assets/svgexport-DmC05rV9.js", "./assets/svgimport-DOYxSAMf.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks--F23wgmQ.js", "./assets/texdetails-B5MbzwML.js", "./assets/textures-COQih0Ti.js", "./assets/tilemap-CfjedINl.js", "./assets/touchtour-9h8gFe2p.js", "./assets/trace-COFFyjNn.js", "./assets/tutorial-D38jxV_m.js", "./assets/unique-DXyQ-XYB.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-DggCdbAT.js", "./assets/watermark-_uSbCawm.js", "./assets/web-Dj9j8YhF.js", "./assets/web-s60sPL6n.js", "./assets/wideangle-D139P9ub.js", "./assets/worker-BH-ywzYG.js"]).catch(() => {}))); });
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
