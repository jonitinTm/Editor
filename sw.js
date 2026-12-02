// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-02T15:33:48.021Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-CfRuCNhb.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-DJPgdOhc.js", "./assets/animaudio-DlwG_lFB.js", "./assets/artist-Bs1tKqyp.js", "./assets/artistic-Beh8IQq1.js", "./assets/arw-D3PXingJ.js", "./assets/audiostudio-BWMGQkrQ.js", "./assets/bgswap-C--DpJ_s.js", "./assets/boot-DDHS6_1z.js", "./assets/camera-C7z-cpXI.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-CORB-qgw.js", "./assets/create-C5fxYMpF.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-DsxWUSbM.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-BNebNYnl.js", "./assets/esm-D7l1nEj6.js", "./assets/esm-HKn6S74g.js", "./assets/expand-DOBrP4Oy.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-C_WfRj9T.js", "./assets/gamedev-DabcJqqv.js", "./assets/gameui-dGfX81Ha.js", "./assets/gamextra-CNOeyid2.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-CTeEe8Se.js", "./assets/index-D5zRBebX.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-CfJWx3eQ.js", "./assets/more2-fwH3fW3H.js", "./assets/nef-CqxzgGbL.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-D1UMYb_s.js", "./assets/patheffects-qa7RENXb.js", "./assets/pdfvector-DAAp6--D.js", "./assets/perf-veb8_NA-.js", "./assets/play-Cun0Uyds.js", "./assets/premium-YUrAID5B.js", "./assets/premium2-BD4kry3J.js", "./assets/proui-DORI6XY3.js", "./assets/psd-j_J5aZto.js", "./assets/raster-DxxEZ22r.js", "./assets/rawdev-B_M_xOWu.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-CqBaT5OO.js", "./assets/rig-BaN6tWQQ.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-CSWJhpCq.js", "./assets/sky-CHfYoKxr.js", "./assets/subject-Cj8ZmVVr.js", "./assets/svgexport-BIbEd8ag.js", "./assets/svgimport-BW548AxW.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-Ci8pXN5G.js", "./assets/texdetails-D5BRfNr3.js", "./assets/textures-CtoWDtzD.js", "./assets/tilemap-BZv3SmFM.js", "./assets/touchtour-GSkMEMaR.js", "./assets/trace-DnQ3-OGy.js", "./assets/tutorial-D9jRE4a4.js", "./assets/unique-xBgynDML.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-BiZZUrB9.js", "./assets/watermark-DMtxt31Q.js", "./assets/web-CqzyoilD.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-DtQZVPMM.js", "./assets/worker-CHw6M2Gs.js"]).catch(() => {}))); });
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
