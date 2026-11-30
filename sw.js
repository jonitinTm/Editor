// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-30T07:02:44.635Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-BoL8rOLC.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-ByZhOCLM.js", "./assets/animaudio-1d1WLHSy.js", "./assets/artist-BfA1Td_D.js", "./assets/artistic-BZEK4Luw.js", "./assets/arw-CiP8Hoh8.js", "./assets/audiostudio-BRYY9rls.js", "./assets/boot-N-_C4ryY.js", "./assets/camera-CcLIziuB.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-Qn7KkB6Q.js", "./assets/create-C0WcRkhI.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-Btn2UA0G.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-DZx1fy1i.js", "./assets/esm-B4NzR_2W.js", "./assets/esm-q7lD6mPS.js", "./assets/expand-CJgs7Qn8.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-CgBwE3Um.js", "./assets/gamedev-Bi7gzMVw.js", "./assets/gameui-BOrzU2Yw.js", "./assets/gamextra-C7rdWSHT.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-BMSEsfsP.css", "./assets/index-BsoEo6Ek.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-DrcaD0bd.js", "./assets/more2-BCfKwBxY.js", "./assets/nef-otkOJ0VP.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-DxUu3CVZ.js", "./assets/patheffects-bJ5xjlQX.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-8nTwwD91.js", "./assets/play-BfV_ptms.js", "./assets/premium-DB0zPac0.js", "./assets/premium2-BR9hxu62.js", "./assets/proui-CqBEq6jc.js", "./assets/psd-mRbgljI8.js", "./assets/raster-B6Fht9e3.js", "./assets/rawdev-DC746MOc.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-DBnnDklu.js", "./assets/rig-BsaqaGPi.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-DICxZorM.js", "./assets/sky-Q8YD0G3r.js", "./assets/subject-BTdwiBya.js", "./assets/svgimport-mSw9WuG_.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-dXACoWbF.js", "./assets/texdetails-B5y0GAik.js", "./assets/textures-DJgsRKiS.js", "./assets/tilemap-B2Wl7JB5.js", "./assets/touchtour-Ca-Fg3Ai.js", "./assets/trace-Fe-8a2Nk.js", "./assets/tutorial-BrUUrFc3.js", "./assets/unique-BwqUcxM_.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-BQR4URka.js", "./assets/web-CC4clOHm.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-CJXyyFV7.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
