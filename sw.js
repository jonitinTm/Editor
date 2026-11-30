// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-30T06:33:38.454Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-BoL8rOLC.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-yRLmqVcb.js", "./assets/animaudio-CnYraFm_.js", "./assets/artist-CYeCD4RX.js", "./assets/artistic-DuAyYPXC.js", "./assets/arw-pv3DzxRS.js", "./assets/audiostudio-DdfVnkK5.js", "./assets/boot-DykUr3Ii.js", "./assets/camera-Cpw93uKF.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-CZ3QH79I.js", "./assets/create-Bnvk4Tvz.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-CAqkmazr.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-q_SE7xjc.js", "./assets/esm-D7F4pdgA.js", "./assets/esm-DgYOIhRa.js", "./assets/expand-DWoh9ndA.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-C7nguFKY.js", "./assets/gamedev-HSX8H4BN.js", "./assets/gameui-DA4dtsQT.js", "./assets/gamextra-UnwmHM6P.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-BMSEsfsP.css", "./assets/index-frBdle5G.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-C2tMTThL.js", "./assets/more2-DQHInr8l.js", "./assets/nef-CbF6J9CV.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-BuFytO05.js", "./assets/patheffects-CltqPvUJ.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-DTYDOcGg.js", "./assets/play-Bpmxrk1K.js", "./assets/premium-BEve4L5U.js", "./assets/premium2-CQqzfdN9.js", "./assets/proui-BRoeAd3z.js", "./assets/psd-DRlb1nTJ.js", "./assets/raster-B36DcDb4.js", "./assets/rawdev-C70I29dH.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-qFzhb10T.js", "./assets/rig-DdgYGtQa.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-CNlQ6JZx.js", "./assets/sky-BDQYZyXQ.js", "./assets/subject-Dv2LoR59.js", "./assets/svgimport-Bs2maKoe.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-dj-psGjL.js", "./assets/texdetails-DEs5-zKT.js", "./assets/textures-BnjyCh13.js", "./assets/tilemap-Dk8xUp4E.js", "./assets/touchtour-Bj4rsSXs.js", "./assets/trace-B6hFrk4P.js", "./assets/tutorial-HCX3pdtW.js", "./assets/unique-BaWcxlQN.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-ChZHU1u0.js", "./assets/web-ChcXcL-2.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-VqRi0d9E.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
