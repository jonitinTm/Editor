// Uso: node scripts/android-res.cjs (necesita Playwright). Genera los iconos de Android de Photocap a partir de public/icon.svg:
//  - mipmap-*/ic_launcher.png y ic_launcher_round.png (iconos clásicos, para Android 7)
//  - mipmap-*/ic_launcher_foreground.png (icono adaptable de Android 8+: el dibujo dentro de la zona segura de 66 dp de 108 dp)
// El fondo del icono adaptable y de la pantalla de inicio es un color (values/ic_launcher_background.xml y values/splash.xml).
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const RES = 'android/app/src/main/res';
const DENS = { mdpi: 1, hdpi: 1.5, xhdpi: 2, xxhdpi: 3, xxxhdpi: 4 };
(async () => {
  const svg = fs.readFileSync('public/icon.svg', 'utf8');
  const inner = svg.replace(/^<svg[^>]*>/, '').replace('</svg>', '');
  const art = inner.replace(/<rect width="512" height="512"[^>]*\/>/, '');
  // icono adaptable: 108 dp, la zona que siempre se ve es el círculo central de 66 dp (61 %); el dibujo ocupa ese 61 %
  const fg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><g transform="translate(256 256) scale(.61) translate(-256 -256)">${art}</g></svg>`;
  // icono redondo: el fondo del logo recortado en círculo
  const round = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs><clipPath id="c"><circle cx="256" cy="256" r="256"/></clipPath></defs><g clip-path="url(#c)">${inner.replace(/rx="112"/, '')}</g></svg>`;
  const b = await chromium.launch(); const p = await b.newPage();
  const shot = async (s, size, file) => {
    await p.setViewportSize({ width: size, height: size });
    await p.setContent(`<html><body style="margin:0;background:transparent">${s.replace('<svg ', `<svg width="${size}" height="${size}" `)}</body></html>`);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    await p.screenshot({ path: file, omitBackground: true });
  };
  for (const [d, k] of Object.entries(DENS)) {
    await shot(svg, Math.round(48 * k), `${RES}/mipmap-${d}/ic_launcher.png`);
    await shot(round, Math.round(48 * k), `${RES}/mipmap-${d}/ic_launcher_round.png`);
    await shot(fg, Math.round(108 * k), `${RES}/mipmap-${d}/ic_launcher_foreground.png`);
  }
  // icono de 512 × 512 para la ficha de Google Play
  await shot(svg.replace(/rx="112"/, ''), 512, 'docs/play-store/icono-512.png');
  await b.close();
  console.log('Iconos de Android generados');
})();
