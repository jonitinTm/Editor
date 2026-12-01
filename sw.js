// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T00:48:43.828Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-C1t6nzuW.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-DW9nUxbs.js", "./assets/animaudio-DMbJsRmQ.js", "./assets/artist-0gzNRt3U.js", "./assets/artistic-BPKycQjd.js", "./assets/arw-CXyc-8pr.js", "./assets/audiostudio-Cv_VFxcL.js", "./assets/bgswap-DmoQJlTl.js", "./assets/boot-B7LhBjdE.js", "./assets/camera-CaZ6FWvw.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-DA5KxZDX.js", "./assets/create-DoEOtrWG.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-Cvmdl9wi.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-XSJEJveY.js", "./assets/esm-CjytG6O6.js", "./assets/esm-Cve3tVGT.js", "./assets/expand-1n30kExC.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-DW9Z9lyx.js", "./assets/gamedev-2DwAUi6R.js", "./assets/gameui-DavLdbxY.js", "./assets/gamextra-o5vW3PmX.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-Irlc_iqm.css", "./assets/index-vJaJuI_Y.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-B6Gr89v1.js", "./assets/more2-TpJ_Fo5r.js", "./assets/nef-CxaCJB9t.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-BiJAPIIs.js", "./assets/patheffects-BFXVsRw1.js", "./assets/pdfvector-BBpry3tf.js", "./assets/perf-CPaBwy9A.js", "./assets/play-Dp5JVyo9.js", "./assets/premium-BWpzYGch.js", "./assets/premium2-DKsgPtyT.js", "./assets/proui-DlEAdudi.js", "./assets/psd-CL180jzx.js", "./assets/raster-CW59pvMK.js", "./assets/rawdev-Bg3a1Zhf.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BUp5Agec.js", "./assets/rig-k9Bv_abz.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BXAz0Oi7.js", "./assets/sky-AGZyquYl.js", "./assets/subject-dhggSOcU.js", "./assets/svgexport-Cm99DkcT.js", "./assets/svgimport-knfISW60.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-ClFsQhe-.js", "./assets/texdetails-Bp6tT_Ov.js", "./assets/textures-Bq99ekyZ.js", "./assets/tilemap-y39lGuXz.js", "./assets/touchtour-DjUkSUhv.js", "./assets/trace-OQ6MJdLd.js", "./assets/tutorial-lB9GZtO3.js", "./assets/unique-NmlemiY-.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-CL7dtQ1O.js", "./assets/watermark-vJrw-9Km.js", "./assets/web-BHBFR3e7.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-9DqZcqSL.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
