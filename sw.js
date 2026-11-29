// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-29T02:35:22.180Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-DhgKEqak.js", "./assets/animaudio-B4rAAIvK.js", "./assets/artist-BGABUnJy.js", "./assets/artistic-DytaO_LU.js", "./assets/arw-ByZhCQzt.js", "./assets/audiostudio-BK_y0yzQ.js", "./assets/camera-8briml8S.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-BDfDctHQ.js", "./assets/create-kRkpVgjB.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-DS5osBIr.js", "./assets/dng-BltL1wxS.js", "./assets/expand-DUToQZ46.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-BGrm0c35.js", "./assets/gamedev-CalmJFzy.js", "./assets/gameui-BC4ODcM7.js", "./assets/gamextra-CYNU9c2L.js", "./assets/icc-BoBgzEP_.js", "./assets/index-B815AcYy.css", "./assets/index-D7vKH_QX.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-7LuJLY7c.js", "./assets/more2-DojkOVha.js", "./assets/nef-DRBAlFpO.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-s9VCH-wB.js", "./assets/patheffects-DMB__wBR.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-BF3AkeIe.js", "./assets/premium-Bc9ldgYr.js", "./assets/premium2-DRRx6lse.js", "./assets/psd-DkGm9ptR.js", "./assets/raster-Dfr87HfI.js", "./assets/rawdev-CwoIaz4w.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-DuKPgl2w.js", "./assets/rig-A8rvWjWG.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BPzCutnK.js", "./assets/sky-8PQpTlfk.js", "./assets/subject-q8Wq1XJ2.js", "./assets/svgimport-D453jpIQ.js", "./assets/swatches-DxKgC-tZ.js", "./assets/texdetails-Df7o6d2l.js", "./assets/textures-B34917l-.js", "./assets/tilemap-DP4EEjFc.js", "./assets/touchtour-BBO8cM1z.js", "./assets/trace-CuFRksth.js", "./assets/tutorial-Dl-nC5xM.js", "./assets/unique-CPG68BGv.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-Tu8Y__en.js", "./assets/wideangle-ByMvKSHg.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
