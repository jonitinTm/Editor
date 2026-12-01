// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T02:38:06.764Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-CON6wLxQ.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-B8w7qdsL.js", "./assets/animaudio-BzSD7NSd.js", "./assets/artist-DLxC0b1w.js", "./assets/artistic-Bc5MSOy8.js", "./assets/arw-DfvDx767.js", "./assets/audiostudio-B7ctve4_.js", "./assets/bgswap-D_GtTcg5.js", "./assets/boot-eDXi_4Y7.js", "./assets/camera-3-ep4PLu.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-CxK-Q08r.js", "./assets/create-gKtloE6v.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-DuKmQGlC.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-D_UvSpaN.js", "./assets/esm-BgJ8Dd3t.js", "./assets/esm-DJDewVkO.js", "./assets/expand-CEuC0y_V.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-BgHI3ExB.js", "./assets/gamedev-CP1OSc0I.js", "./assets/gameui-BJhfATQV.js", "./assets/gamextra-D6Ppo5Cv.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-BDUFkGhc.js", "./assets/index-Irlc_iqm.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-Wp2qoCf9.js", "./assets/more2-CjDjPLW1.js", "./assets/nef-SI51O2e2.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-B2Rp6qOj.js", "./assets/patheffects-Ctm6vo0l.js", "./assets/pdfvector-CNgDBi2e.js", "./assets/perf-DbZfPQ5p.js", "./assets/play-CQZWVm_t.js", "./assets/premium-BmtxeJjH.js", "./assets/premium2-B5XJq_-z.js", "./assets/proui-BOVuLJmk.js", "./assets/psd-B0t1cIdj.js", "./assets/raster-Cj8RJ5CW.js", "./assets/rawdev-CTZldSjt.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-oP15FdWt.js", "./assets/rig-CKFCY-3n.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BIsqMJxr.js", "./assets/sky-DpNH43dl.js", "./assets/subject-BRQEHqEI.js", "./assets/svgexport-CDeTaL3q.js", "./assets/svgimport-PFjbK9Nu.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-BOcD5G9Q.js", "./assets/texdetails-DJ2Ln-M2.js", "./assets/textures-DuAaKDAo.js", "./assets/tilemap-BQMCFpkC.js", "./assets/touchtour-q6hnJ2JM.js", "./assets/trace-CSIUu4mo.js", "./assets/tutorial-Be19xfPe.js", "./assets/unique-DLTDuR1a.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-BtkotsVz.js", "./assets/watermark-CmKVT5Vk.js", "./assets/web-CoXQFbqb.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-CcEaS_rl.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
