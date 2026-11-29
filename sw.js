// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-29T16:19:37.092Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-Bqsdl3tZ.js", "./assets/animaudio-wSphkeMv.js", "./assets/artist-DTFXgxC6.js", "./assets/artistic-CfqKk63d.js", "./assets/arw-IJ1b3k7_.js", "./assets/audiostudio-ZWF94Kop.js", "./assets/camera-P-FykH77.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-DRY2SLXA.js", "./assets/create-Bv3C3ss6.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-BpLZi17G.js", "./assets/dng-D-mkHFMp.js", "./assets/expand-DGyAU3Co.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-Dt7EufyD.js", "./assets/gamedev-Bkxx60LY.js", "./assets/gameui-CFfCpvvQ.js", "./assets/gamextra-DOiFozNq.js", "./assets/godot-B2CtJoI_.js", "./assets/icc-BoBgzEP_.js", "./assets/index-ClOCHJhL.js", "./assets/index-JYYbbyY8.css", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-HeyclCyU.js", "./assets/more2-DKaUxurO.js", "./assets/nef-B9gkBfad.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-q22oDutz.js", "./assets/patheffects-CDKy_stX.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-CxOc_qEX.js", "./assets/premium-BYtXfVD3.js", "./assets/premium2-DCXB6tYs.js", "./assets/psd-BVSeg3pt.js", "./assets/raster-BWWHazNB.js", "./assets/rawdev-DXWNJjyn.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BGuXoj6Z.js", "./assets/rig-CnVs9hZw.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-D1MiJ0Vw.js", "./assets/sky-CafMGufs.js", "./assets/subject-B_fz-3qs.js", "./assets/svgimport-DZ7_u3OB.js", "./assets/swatches-DxKgC-tZ.js", "./assets/texdetails-gtg4BYiB.js", "./assets/textures-Ba-Mx9Ki.js", "./assets/tilemap-C-ZSMQMa.js", "./assets/touchtour-B_RW0uFW.js", "./assets/trace-BC80Z9n9.js", "./assets/tutorial-DAbKO89a.js", "./assets/unique-DDJHZ0Q4.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-M-5zkeQ_.js", "./assets/wideangle-CSdezQ1W.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
