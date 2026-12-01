// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T13:10:27.960Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-BZ93QidR.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-D7lICO5t.js", "./assets/animaudio-C2LX0nF4.js", "./assets/artist-cxKwVTJQ.js", "./assets/artistic-BF1PjkX6.js", "./assets/arw-B9KCJD34.js", "./assets/audiostudio-BRmunC_z.js", "./assets/bgswap-ByUdCxlN.js", "./assets/boot-Xy4FuJzB.js", "./assets/camera-B-2eQhzu.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-BrPdeVtG.js", "./assets/create-DQR2Q7jT.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-DPP47S3L.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-e5PURSh1.js", "./assets/esm-DJ2vGIXX.js", "./assets/esm-DQKzzjkb.js", "./assets/expand-a_z_YDkl.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-lDO8auD2.js", "./assets/gamedev-BnlqH8IJ.js", "./assets/gameui-DjT82Dbp.js", "./assets/gamextra-ImIhXZtg.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-B5FmogfM.css", "./assets/index-CvPZQw1C.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-JLIxVWPs.js", "./assets/more2-5vKTfyqt.js", "./assets/nef-D2rw1Rol.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-C2DXFdRR.js", "./assets/patheffects-OOl5M-WB.js", "./assets/pdfvector-Vetr9LNj.js", "./assets/perf-Le9YX_AI.js", "./assets/play-CWVbW-0W.js", "./assets/premium-DZORIocP.js", "./assets/premium2-DlQZVqbu.js", "./assets/proui-D-34OqDG.js", "./assets/psd-PWB0wKxZ.js", "./assets/raster-D8_Zgx43.js", "./assets/rawdev-C37Y9vHF.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-DfMvBaPK.js", "./assets/rig-B7IwSauf.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-D6ZEdNW-.js", "./assets/sky-vmN0ElYU.js", "./assets/subject-kj3VCl4T.js", "./assets/svgexport-Br6-pCUz.js", "./assets/svgimport-CxLYpGee.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-Cm8ToaRw.js", "./assets/texdetails-ClyzphR0.js", "./assets/textures-qlG6MF9U.js", "./assets/tilemap-n-58PlkX.js", "./assets/touchtour-CnBPThj9.js", "./assets/trace-BeLlMaEI.js", "./assets/tutorial-BW-z6EMl.js", "./assets/unique-o6I8Oc3B.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-_szFURcR.js", "./assets/watermark-CAU0PTTx.js", "./assets/web-Dj9j8YhF.js", "./assets/web-DxjBhTDT.js", "./assets/wideangle-Dl6x4Y93.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
