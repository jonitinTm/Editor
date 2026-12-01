// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-12-01T03:21:45.824Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-BhJlvYx3.js", "./assets/aicore-CW4p2KPS.js", "./assets/aitools2-Uj3NYfEL.js", "./assets/animaudio-JJJFqzMz.js", "./assets/artist-C1th_0mT.js", "./assets/artistic-DE9Vvg_Q.js", "./assets/arw--K9zPteW.js", "./assets/audiostudio-D34-CRo1.js", "./assets/bgswap-GFU0Gmmp.js", "./assets/boot-DS7leWrO.js", "./assets/camera-CAjah_Gj.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-1YW50FvF.js", "./assets/create-D735bKRd.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-BBuGigEw.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-BB2N2551.js", "./assets/esm-BUfFrpIo.js", "./assets/esm-C2rEOdOJ.js", "./assets/expand-D-07eKbx.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-DRE7zoFA.js", "./assets/gamedev-ib8tXzsU.js", "./assets/gameui-qkFCHeYU.js", "./assets/gamextra-czS3z9sS.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-B5FmogfM.css", "./assets/index-DTHFZG-r.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-LIaZSztD.js", "./assets/more2-DJ5bE230.js", "./assets/nef-Dg6zFaXW.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-CXiA1Mdb.js", "./assets/patheffects-DiY0O8Cr.js", "./assets/pdfvector-CIQGtS5q.js", "./assets/perf-Deu94BDd.js", "./assets/play-Dv76L1ne.js", "./assets/premium-D-3ViM5e.js", "./assets/premium2-Cg5WfX7A.js", "./assets/proui-CeZ-pKex.js", "./assets/psd-BnJcC0Te.js", "./assets/raster-33d17SnC.js", "./assets/rawdev-DqW5uCu-.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-BK4p7TMl.js", "./assets/rig-DNRZ8hdj.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-BhHNn6MI.js", "./assets/sky-DWnmrOku.js", "./assets/subject-D_5TFXVs.js", "./assets/svgexport-sxY4sKTj.js", "./assets/svgimport-BpN50nVJ.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-Buma4vHJ.js", "./assets/texdetails-CbiBMiIH.js", "./assets/textures-5_vZVqem.js", "./assets/tilemap-jjJnbWkF.js", "./assets/touchtour-B2ovBUtJ.js", "./assets/trace-rWvQuHfC.js", "./assets/tutorial-BzBSVacF.js", "./assets/unique-C_lnk--q.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/vectortools-BkWd1u_-.js", "./assets/watermark-Ctd_pWlt.js", "./assets/web-BWlNukjC.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-CaV9DRlj.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
