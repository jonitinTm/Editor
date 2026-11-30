// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-30T13:08:22.025Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-C6Qao1jj.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-BYlfcbSH.js", "./assets/animaudio-B2QySWwz.js", "./assets/artist-eekSN2jf.js", "./assets/artistic-D7JEag4z.js", "./assets/arw-BPgIKhoF.js", "./assets/audiostudio-onbP8EY9.js", "./assets/boot-lpiA9KXZ.js", "./assets/camera-Bbu2aAmX.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-C0QNkisp.js", "./assets/create-xdydnR9A.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-q_WKFlve.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-DRTW4WhG.js", "./assets/esm-AJFt8mEk.js", "./assets/esm-Bu1yNHfx.js", "./assets/expand-DUB_t2ka.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-4AXPqRv0.js", "./assets/gamedev-D8C7b1Sk.js", "./assets/gameui-4alrkFH9.js", "./assets/gamextra-DOo6Y3AW.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-A-MpeZ1q.css", "./assets/index-C6tk20kS.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-BjN0QFLi.js", "./assets/more2-Bu0EH9rL.js", "./assets/nef-B9ev4k6Z.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-tRqnBVwb.js", "./assets/patheffects-Lf8JMoIM.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-CUP3LrKw.js", "./assets/play-BNAFNya6.js", "./assets/premium-d32PRbzP.js", "./assets/premium2-C89zEC_n.js", "./assets/proui-9tN5poA0.js", "./assets/psd-yIsarMBG.js", "./assets/raster-DbOcAF-2.js", "./assets/rawdev-Bzj7nXf5.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-Bm8aJBoC.js", "./assets/rig-DxCaHkTt.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-D2g3c4rX.js", "./assets/sky-xB1Rw-Q5.js", "./assets/subject-DYjXJ_IH.js", "./assets/svgimport-Ndyir_f6.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-BLkiyHrZ.js", "./assets/texdetails-W9efEncI.js", "./assets/textures-BYKxmNbg.js", "./assets/tilemap-D0DOAF5S.js", "./assets/touchtour-CZ1mtzoy.js", "./assets/trace-D-Y2KC6k.js", "./assets/tutorial-rr60BXgh.js", "./assets/unique-BwlhQCVq.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-oTG1t5uC.js", "./assets/web-Dj9j8YhF.js", "./assets/web-DqVQJ2Ma.js", "./assets/wideangle-Pk7hDoRO.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
