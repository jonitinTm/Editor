// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-29T15:30:38.843Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-D87Zs2sq.js", "./assets/animaudio-6bCmuccm.js", "./assets/artist-Ck0Jj3Qe.js", "./assets/artistic-BTACXiB9.js", "./assets/arw-DizO11yg.js", "./assets/audiostudio-DIvTihqc.js", "./assets/camera-BKUijOqi.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-COoGOQpE.js", "./assets/create-CYIMpcdj.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-BwMczvAV.js", "./assets/dng-DvlZbpPy.js", "./assets/expand-vfUkxnWv.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-D9SD2qWZ.js", "./assets/gamedev-B_gqkBrW.js", "./assets/gameui-BVrhZ_j4.js", "./assets/gamextra-BOt72s2q.js", "./assets/godot-B2CtJoI_.js", "./assets/icc-BoBgzEP_.js", "./assets/index-CgwVeOfL.css", "./assets/index-DgDXwXio.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-CSPJLy8M.js", "./assets/more2-BFuA6fjo.js", "./assets/nef-_evYvBhP.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-CT-1SiZz.js", "./assets/patheffects-BjH27sEd.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-B0Q7byqJ.js", "./assets/premium-DFlyLCGn.js", "./assets/premium2-sCGc_cxv.js", "./assets/psd-C6JxsgWE.js", "./assets/raster-CbAkCBul.js", "./assets/rawdev-Vl0soQEm.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-Squ0qzZq.js", "./assets/rig-CTqUgveC.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-B1fIxoWa.js", "./assets/sky-DY3rYwNx.js", "./assets/subject-Dwsc00Qw.js", "./assets/svgimport-t8lNw6Nc.js", "./assets/swatches-DxKgC-tZ.js", "./assets/texdetails-BC9BnXD3.js", "./assets/textures-BErvEQ60.js", "./assets/tilemap-eaygpGhq.js", "./assets/touchtour-DeP5hXD0.js", "./assets/trace-B7y3RheS.js", "./assets/tutorial-B3hWRBKf.js", "./assets/unique-CIoan3rB.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-BQ3cH96N.js", "./assets/wideangle-DK8WLr9K.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
