// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-29T17:11:45.335Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-nht5aqdG.js", "./assets/animaudio-BGrS_VrW.js", "./assets/artist-D7vJeYoB.js", "./assets/artistic-DgAVo7p1.js", "./assets/arw-Dj1FSYQV.js", "./assets/audiostudio-dRj0sM-N.js", "./assets/camera-DXpF06Z-.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-DDt2W5tT.js", "./assets/create-wo1-MQ5c.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-C1FYzCy0.js", "./assets/dng-DGB8Y0aT.js", "./assets/expand-CO0evAsT.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Lp4Etbhj.js", "./assets/gamedev-_qZIVXql.js", "./assets/gameui-B6ultBAJ.js", "./assets/gamextra-xf6zInUD.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-BAXj68lK.js", "./assets/index-JYYbbyY8.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-CQ-mtJQq.js", "./assets/more2-y9juCMKR.js", "./assets/nef-Dt7n7K3o.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-B4kMFCwF.js", "./assets/patheffects-Bk9V-t8S.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-BWajUWHn.js", "./assets/premium-Co7YlPNb.js", "./assets/premium2-BCLhk9s9.js", "./assets/psd-BYQteshL.js", "./assets/raster-DyDr7qPZ.js", "./assets/rawdev-5mAHHMr8.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BkQ9eRKK.js", "./assets/rig-_nFtXA8I.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-Dsm68ou-.js", "./assets/sky-B83S9NBx.js", "./assets/subject-3vOnrOo6.js", "./assets/svgimport-DF_p_YCe.js", "./assets/swatches-DxKgC-tZ.js", "./assets/texdetails-7SwvgVpK.js", "./assets/textures-CZ-z2vkZ.js", "./assets/tilemap-shjbWI6z.js", "./assets/touchtour-DHWl5N45.js", "./assets/trace-TdEPQwsT.js", "./assets/tutorial-DM_ZW7wy.js", "./assets/unique-DekEZguK.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-DxFEfzby.js", "./assets/wideangle-C7Np9Eje.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
