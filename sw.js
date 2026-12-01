// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T18:14:56.608Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-z6mYthbl.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-VJv5FuXX.js", "./assets/animaudio-BgLZ6Wv3.js", "./assets/artist-hycDU46O.js", "./assets/artistic-e93BX-ve.js", "./assets/arw-RtrQTgJ1.js", "./assets/audiostudio-CZFFd2qN.js", "./assets/bgswap-DTEy4LdE.js", "./assets/boot-CVGG7J-7.js", "./assets/camera-DpMo-t0v.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-Cmn-0o7_.js", "./assets/create-DoQbXmcu.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-CT7ihxgn.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-g14WYfXG.js", "./assets/esm-BUXakmzo.js", "./assets/esm-DxBJ8Tyl.js", "./assets/expand-D5nhO3Ur.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-DPDg9SnJ.js", "./assets/gamedev-I5KwZ5fO.js", "./assets/gameui-Yzt9xFy4.js", "./assets/gamextra-DN3G8HBN.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-D5zRBebX.css", "./assets/index-atYqyCwh.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-DZEKIKIy.js", "./assets/more2-DymZlB63.js", "./assets/nef-De8IKBCA.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-C_V_6Kum.js", "./assets/patheffects-Z6M8twmj.js", "./assets/pdfvector-RgblfgZp.js", "./assets/perf-BCLnsNa4.js", "./assets/play-C5Vesb5J.js", "./assets/premium-DqaR0WFz.js", "./assets/premium2-DKUv3a0P.js", "./assets/proui-BFiW3JR4.js", "./assets/psd-DEg_nnX6.js", "./assets/raster-Bjou1yma.js", "./assets/rawdev-DpNb-3PQ.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-B20hlPyD.js", "./assets/rig-CLbUWWak.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-ChFloodO.js", "./assets/sky-DomhYTjE.js", "./assets/subject-atN7qyEH.js", "./assets/svgexport-B0KhUpLM.js", "./assets/svgimport-BSPl-Dw6.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-ftvt7FUO.js", "./assets/texdetails-Cjxf1HqH.js", "./assets/textures-D8GFsX7F.js", "./assets/tilemap-BMdmTaxM.js", "./assets/touchtour-DqD0cwnx.js", "./assets/trace-BRuLUz3Z.js", "./assets/tutorial-B5vs5sWb.js", "./assets/unique-B-rYWcoW.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-BLg4Cn0q.js", "./assets/watermark-DQTmwqgr.js", "./assets/web-Dj9j8YhF.js", "./assets/web-W_NKZ1HS.js", "./assets/wideangle-m7GaenHo.js", "./assets/worker-CHw6M2Gs.js"]).catch(() => {}))); });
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
