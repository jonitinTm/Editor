// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-30T05:45:10.876Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-JVMUesAP.js", "./assets/animaudio-Qg7uvYEp.js", "./assets/artist-LOwPOhCl.js", "./assets/artistic-GEHAVGAE.js", "./assets/arw-BPwh2q0b.js", "./assets/audiostudio-ByuLseyc.js", "./assets/camera-ClHS7wog.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-DcwGazuI.js", "./assets/create-pHhC6y3X.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-CIrf-GRr.js", "./assets/dng-DUzgkCry.js", "./assets/expand-Ch1nkEl3.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-C56xexeX.js", "./assets/gamedev-DXYvqFiv.js", "./assets/gameui-BhbmsTsA.js", "./assets/gamextra-Cwems2jk.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-DXGaWIy1.js", "./assets/index-cfhE1AQX.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-CM1YFkFY.js", "./assets/more2-CQf7M7xd.js", "./assets/nef-BEIDyH20.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-BTrBkRbD.js", "./assets/patheffects-C6YQaZ9E.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-DVMORGhi.js", "./assets/premium-BuHCIPd3.js", "./assets/premium2-BVtrbvbt.js", "./assets/psd-D6z2ARWl.js", "./assets/raster-CQk6V286.js", "./assets/rawdev-CCtaVWu6.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-Cch8RjRn.js", "./assets/rig-DeVEbEfw.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-CAbW9G6g.js", "./assets/sky-D3jMHtaE.js", "./assets/subject-BL3IHRxz.js", "./assets/svgimport-B1l925bm.js", "./assets/swatches-DxKgC-tZ.js", "./assets/texdetails-BvhfiRO1.js", "./assets/textures-Bv-X7fL0.js", "./assets/tilemap-CoSgXV6E.js", "./assets/touchtour-DFT5gDby.js", "./assets/trace-C-MDnlDd.js", "./assets/tutorial-cJyhF5DH.js", "./assets/unique-BYrigN2q.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-CfRb8lA2.js", "./assets/wideangle-CGuKleTO.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
