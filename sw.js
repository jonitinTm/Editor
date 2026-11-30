// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-30T12:56:33.906Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-D2Lq3A2g.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-vxq4Yx-n.js", "./assets/animaudio-BuWhLFKW.js", "./assets/artist-D-1Yf6Wr.js", "./assets/artistic-DeD8BE2t.js", "./assets/arw-CLqTY7-U.js", "./assets/audiostudio-BIH263AR.js", "./assets/boot-DkxAi9BD.js", "./assets/camera-Dj9bfQ1L.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-B1vBbUf4.js", "./assets/create-CcTibNc5.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-CkByAWDs.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-DGUuwp2Y.js", "./assets/esm-Bp_4wSYn.js", "./assets/esm-DXLWgECT.js", "./assets/expand-Vc7emir8.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-B_DXQsOf.js", "./assets/gamedev-NAWXc2p3.js", "./assets/gameui-BumLUFaV.js", "./assets/gamextra-BjOZtruz.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-A-MpeZ1q.css", "./assets/index-R4Wi2mro.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-D4qLViFo.js", "./assets/more2-DbN2SLFQ.js", "./assets/nef-DdGZnbaJ.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-B4khlNM6.js", "./assets/patheffects-z-WKkCPv.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-BO0iTCM9.js", "./assets/play-D3fv5wh9.js", "./assets/premium-DyBWxMQv.js", "./assets/premium2-CBrKdC2B.js", "./assets/proui-Dh4NuDAh.js", "./assets/psd-OdXCB2Pj.js", "./assets/raster-dJvfalBw.js", "./assets/rawdev-dszrQZSM.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-C2F_3NyX.js", "./assets/rig-zpPJw2BC.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-CgJbKK4W.js", "./assets/sky-ChBAMNit.js", "./assets/subject-CnAwgTEA.js", "./assets/svgimport-D48LJ5wb.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-B_4hK6l9.js", "./assets/texdetails-C4IqMAXz.js", "./assets/textures-XxyoCwxV.js", "./assets/tilemap-DH3krgzl.js", "./assets/touchtour-BssB1WuK.js", "./assets/trace-w7pFjHwr.js", "./assets/tutorial-DWSAGAPB.js", "./assets/unique-CTgubjlL.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-BxszrqbS.js", "./assets/web-BbY_cRy-.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-MnDvUbDc.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
