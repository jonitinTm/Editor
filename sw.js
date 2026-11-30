// Service worker: permite usar Photocap sin conexión una vez abierto.
// Siempre intenta primero la red (para tener la última versión) y, si falla, usa la copia guardada.
const CACHE = 'editor-2026-11-30T18:19:07.833Z';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', './manifest.webmanifest', './icon.svg', './icon-192.png', './icon-512.png', './privacidad.html', "./assets/abr-tSRbQMpZ.js", "./assets/ads-BKE71_rN.js", "./assets/aicore-0ZCt0LQJ.js", "./assets/aitools2-CR15pqvg.js", "./assets/animaudio-DZ_79j3K.js", "./assets/artist-BwREZntL.js", "./assets/artistic-B0SyaK5n.js", "./assets/arw-D1JM2utg.js", "./assets/audiostudio-DVasWmMT.js", "./assets/boot-DC3vDhZA.js", "./assets/camera-BKE94pQx.js", "./assets/contour-BVoPIrf3.js", "./assets/cr2-BMZfPg9m.js", "./assets/create-CRLiFddR.js", "./assets/cropscan-VA4xhty7.js", "./assets/dialogs-BJbavKdu.js", "./assets/dist-CQSexxjK.js", "./assets/dist-DRm3mHeb.js", "./assets/dng-CTU19MfT.js", "./assets/esm-DYxp5FUz.js", "./assets/esm-fZr4DlHw.js", "./assets/expand-CxJxFvlE.js", "./assets/expfusion-cmIp5zHO.js", "./assets/gallery-CgGUA3ms.js", "./assets/gamedev-DmGFdshR.js", "./assets/gameui-kH63vlWG.js", "./assets/gamextra-BTg9eWux.js", "./assets/godot-Cj3pSW3Z.js", "./assets/icc-BoBgzEP_.js", "./assets/index-A-MpeZ1q.css", "./assets/index-CAXU1pbl.js", "./assets/inpaint-C9XrkcfX.js", "./assets/mobilemenu-DQxo8r55.js", "./assets/more2-CszhJotx.js", "./assets/nef-CNDV9t3E.js", "./assets/panorama-Bt6ds7uT.js", "./assets/particles-DtNBlmK2.js", "./assets/patheffects-D_feQQsM.js", "./assets/pdfvector-vke12Y6r.js", "./assets/perf-CdjXp3xD.js", "./assets/play-C2dm8pDU.js", "./assets/premium-B8m0Jair.js", "./assets/premium2-BZxYVXRT.js", "./assets/proui-C53dmLfB.js", "./assets/psd-B8Xt5pt_.js", "./assets/raster-DnT_Zp4F.js", "./assets/rawdev-rH30MvYo.js", "./assets/recent-BlVXv7CM.js", "./assets/render2-CJdxrGhm.js", "./assets/retouch-DtCKnm_F.js", "./assets/rig-BhhePg4E.js", "./assets/seamcarve-Bhdg6kjs.js", "./assets/shadow3d-DgD2zK6i.js", "./assets/sky-ByDYaGzF.js", "./assets/subject-CpnE_Nam.js", "./assets/svgexport-CGqPSWNn.js", "./assets/svgimport-DfWUHpde.js", "./assets/swatches-DxKgC-tZ.js", "./assets/testhooks-BtUPsuzO.js", "./assets/texdetails-D-s7Hqbt.js", "./assets/textures-Bq-UEge5.js", "./assets/tilemap-36Verw99.js", "./assets/touchtour-B_jRoXe8.js", "./assets/trace-vkbh9oJo.js", "./assets/tutorial-BtpX8tia.js", "./assets/unique-qN7n2-cB.js", "./assets/vectorcraft-MIT-C8832Oap.js", "./assets/watermark-BPyIt8n4.js", "./assets/web-CJfJhlUH.js", "./assets/web-Dj9j8YhF.js", "./assets/wideangle-DVL45Nhj.js", "./assets/worker-C2TpEWxD.js"]).catch(() => {}))); });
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
