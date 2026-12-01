// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T00:22:46.612Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-D7hUFx3Q.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-CgNK6gQn.js", "./assets/animaudio-CNXoGtbD.js", "./assets/artist-DjzGE9fY.js", "./assets/artistic-DXSem5i4.js", "./assets/arw-hv37duio.js", "./assets/audiostudio-CaX3kymE.js", "./assets/bgswap-Dk2x87il.js", "./assets/boot-DiT8xY2e.js", "./assets/camera-MXuk3hoO.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-Cl9C1ahN.js", "./assets/create-mN0Cz663.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-L3ji4E-E.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-lMg4gEHA.js", "./assets/esm-CieuSBdY.js", "./assets/esm-OF3fuPBS.js", "./assets/expand-DEKaBL45.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Yztw0-9p.js", "./assets/gamedev-CP8YlsOx.js", "./assets/gameui-DNq0Hjdc.js", "./assets/gamextra-BDhU4H52.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-BlIxbib-.js", "./assets/index-Irlc_iqm.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-rbWl81gk.js", "./assets/more2-DV6-NViA.js", "./assets/nef-DAyiNT89.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-B0oq-OIU.js", "./assets/patheffects-DusZkwCL.js", "./assets/pdfvector-DSx_obVl.js", "./assets/perf-DxW9khzl.js", "./assets/play-DxX4b33i.js", "./assets/premium-goNyfrVb.js", "./assets/premium2-D2eBtyQY.js", "./assets/proui-kSr6JS5J.js", "./assets/psd-DaOXC0t5.js", "./assets/raster-DkuxmeYc.js", "./assets/rawdev-CMahTVdi.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-B0Kmlh04.js", "./assets/rig-BonTTT-2.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-DAMDukPo.js", "./assets/sky-upnxtAgr.js", "./assets/subject-DY0SNsFb.js", "./assets/svgexport-ChRH7Abg.js", "./assets/svgimport-DsvgDTb7.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-C3HzQLHk.js", "./assets/texdetails-bNNpW3gs.js", "./assets/textures-By6pJ2iU.js", "./assets/tilemap-jtdR-nz1.js", "./assets/touchtour-Dy-K2CGC.js", "./assets/trace-C0Zux0Fz.js", "./assets/tutorial-BwsGOYxl.js", "./assets/unique-BLfubqAH.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-B65rAfQe.js", "./assets/watermark-Cc8XEGtK.js", "./assets/web-BJ__87QL.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-kK24yINC.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
