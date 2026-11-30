// Uso: node scripts/brand.cjs (necesita Playwright). A partir del logo (docs/logo/photocap-logo.png: cuadrado, dibujo
// centrado sobre fondo de color liso) genera todos los iconos de Photocap:
//  - web: public/icon-192.png, icon-512.png, icon-maskable-512.png, apple-touch-icon.png, icon.svg
//  - Android: mipmap-*/ic_launcher.png (cuadrado redondeado), ic_launcher_round.png (círculo) e ic_launcher_foreground.png
//    (icono adaptable: solo el dibujo, con fondo transparente, dentro de la zona segura); color de fondo en values/
//  - Google Play: docs/play-store/icono-512.png
//  - el logo de dentro de la app (barra superior y pantalla de inicio): src/ui/brandlogo.ts (dibujo sin fondo)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const SRC = 'docs/logo/photocap-logo.png', RES = 'android/app/src/main/res';
const DENS = { mdpi: 1, hdpi: 1.5, xhdpi: 2, xxhdpi: 3, xxxhdpi: 4 };
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.setContent('<html><body></body></html>');
  const src = 'data:image/png;base64,' + fs.readFileSync(SRC).toString('base64');
  const out = await p.evaluate(async ({ src, DENS }) => {
    const img = await new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = src; });
    const N = img.width, c0 = document.createElement('canvas'); c0.width = c0.height = N; const x0 = c0.getContext('2d'); x0.drawImage(img, 0, 0);
    const D = x0.getImageData(0, 0, N, N), d = D.data;
    // color de fondo: la media de las cuatro esquinas
    const bg = [0, 1, 2].map(k => Math.round([0, N - 1].flatMap(y => [0, N - 1].map(x => d[(y * N + x) * 4 + k])).reduce((a, v) => a + v, 0) / 4));
    const hex = '#' + bg.map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase();
    // dibujo sin fondo: la transparencia sale de cuánto se aparta cada píxel del color de fondo (bordes suaves incluidos)
    const fg = new ImageData(N, N), f = fg.data; let minX = N, minY = N, maxX = 0, maxY = 0;
    for (let i = 0; i < N * N; i++) {
      const r = d[i * 4], g = d[i * 4 + 1], bl = d[i * 4 + 2], dist = Math.hypot(r - bg[0], g - bg[1], bl - bg[2]);
      const a = Math.max(0, Math.min(1, (dist - 8) / 90));
      if (a > 0) {
        // se quita el fondo mezclado en los bordes (color «sin premultiplicar»)
        f[i * 4] = Math.max(0, Math.min(255, Math.round((r - (1 - a) * bg[0]) / a)));
        f[i * 4 + 1] = Math.max(0, Math.min(255, Math.round((g - (1 - a) * bg[1]) / a)));
        f[i * 4 + 2] = Math.max(0, Math.min(255, Math.round((bl - (1 - a) * bg[2]) / a)));
        f[i * 4 + 3] = Math.round(a * 255);
        if (a > 0.05) { const x = i % N, y = (i / N) | 0; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; }
      }
    }
    const fgC = document.createElement('canvas'); fgC.width = fgC.height = N; fgC.getContext('2d').putImageData(fg, 0, 0);
    const box = { x: minX, y: minY, w: maxX - minX + 1, h: maxY - minY + 1 };
    const png = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; draw(x, w, h); return c.toDataURL('image/png'); };
    // el dibujo centrado y escalado para que su lado mayor ocupe `frac` del lado
    const placeFg = (x, s, frac, bgColor) => {
      if (bgColor) { x.fillStyle = bgColor; x.fillRect(0, 0, s, s); }
      const k = s * frac / Math.max(box.w, box.h), w = box.w * k, h = box.h * k;
      x.drawImage(fgC, box.x, box.y, box.w, box.h, (s - w) / 2, (s - h) / 2, w, h);
    };
    const full = (x, s) => x.drawImage(img, 0, 0, s, s);
    const files = {};
    files['public/icon-512.png'] = png(512, 512, (x, s) => full(x, s));
    files['public/icon-192.png'] = png(192, 192, (x, s) => full(x, s));
    // «maskable»: Android lo recorta en círculo o en otras formas: el dibujo dentro del 72 % central
    files['public/icon-maskable-512.png'] = png(512, 512, (x, s) => placeFg(x, s, 0.72, hex));
    files['public/apple-touch-icon.png'] = png(180, 180, (x, s) => full(x, s));
    files['docs/play-store/icono-512.png'] = png(512, 512, (x, s) => full(x, s));
    for (const [dn, k] of Object.entries(DENS)) {
      const s = Math.round(48 * k), fs108 = Math.round(108 * k);
      files[`RES/mipmap-${dn}/ic_launcher.png`] = png(s, s, (x, w) => { x.beginPath(); x.roundRect(0, 0, w, w, w * 0.2); x.clip(); full(x, w); });
      files[`RES/mipmap-${dn}/ic_launcher_round.png`] = png(s, s, (x, w) => { x.beginPath(); x.arc(w / 2, w / 2, w / 2, 0, Math.PI * 2); x.clip(); full(x, w); });
      // adaptable: 108 dp con la zona que siempre se ve en el círculo central de 66 dp; el dibujo ocupa el 60 %
      files[`RES/mipmap-${dn}/ic_launcher_foreground.png`] = png(fs108, fs108, (x, w) => placeFg(x, w, 0.60, null));
    }
    // logo de la app (sin fondo, recortado al dibujo), a 2× del tamaño mayor en pantalla (64 px de alto)
    const lh = 128, lw = Math.round(box.w * lh / box.h);
    const logo = png(lw, lh, (x, w, h) => x.drawImage(fgC, box.x, box.y, box.w, box.h, 0, 0, w, h));
    return { files, hex, box, logo, lw, lh };
  }, { src, DENS });
  for (const [f, url] of Object.entries(out.files)) {
    const file = f.replace('RES', RES); fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, Buffer.from(url.split(',')[1], 'base64'));
  }
  // icono SVG (para el navegador): la imagen de 512 dentro
  fs.writeFileSync('public/icon.svg', `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><image width="512" height="512" href="${out.files['public/icon-512.png']}"/></svg>\n`);
  fs.writeFileSync(`${RES}/values/ic_launcher_background.xml`, `<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">${out.hex}</color>\n</resources>\n`);
  fs.writeFileSync('src/ui/brandlogo.ts', `// Generado por scripts/brand.cjs a partir de docs/logo/photocap-logo.png: no editar a mano.\nexport const LOGO_PNG = '${out.logo}';\nexport const LOGO_RATIO = ${(out.lw / out.lh).toFixed(4)};\nexport const BRAND_BG = '${out.hex}';\n`);
  console.log('Logo aplicado. Fondo', out.hex, 'dibujo', out.box);
  await b.close();
})();
