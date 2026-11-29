// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-29T15:09:30.698Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-DV-_GumE.js", "./assets/animaudio-kblDpzNw.js", "./assets/artist-DdALeaq7.js", "./assets/artistic-Bi6NZQUg.js", "./assets/arw-D2NQp10Y.js", "./assets/audiostudio-B1Q7D4pe.js", "./assets/camera-CmlKfN2J.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-CSLfhFw6.js", "./assets/create-DTcGmjLH.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-4wdbWhVQ.js", "./assets/dng-BpupSHYS.js", "./assets/expand-Bo3WP7l-.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-COl0FenE.js", "./assets/gamedev-DTg0Heeu.js", "./assets/gameui-B_4nu7nJ.js", "./assets/gamextra-CpB8OFlN.js", "./assets/godot-CMN18uPk.js", "./assets/icc-BoBgzEP_.js", "./assets/index-B815AcYy.css", "./assets/index-CKdVrqgN.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-CQXjbtA_.js", "./assets/more2-n6Ka2QCl.js", "./assets/nef-DpLVvlcB.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-mjJNAC6n.js", "./assets/patheffects-DCOWJl0k.js", "./assets/pdf-Brfj7UaP.js", "./assets/perf-CUemoCkA.js", "./assets/premium-B8FVsWeX.js", "./assets/premium2-CHL1SbCY.js", "./assets/psd-DXdGM6Lb.js", "./assets/raster--lOOWmrm.js", "./assets/rawdev-BjruFUag.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-CN8Lxlpc.js", "./assets/rig-BEh1Toaf.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BBEpL4V-.js", "./assets/sky-B6ZSjhIx.js", "./assets/subject-BUI3zCrQ.js", "./assets/svgimport-CEIUFR6t.js", "./assets/swatches-DxKgC-tZ.js", "./assets/texdetails-C7OdM3ee.js", "./assets/textures-C5e_PiMn.js", "./assets/tilemap-BP6DnKIf.js", "./assets/touchtour-BRl1G1JG.js", "./assets/trace-BXHITade.js", "./assets/tutorial-1Ept5mOK.js", "./assets/unique-CV7SboIb.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-DvzAxtM-.js", "./assets/wideangle-DKrSVo2w.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
