// Uso: node scripts/feature-graphic.cjs (necesita Playwright). Gráfico destacado de Google Play (1024 × 500) con el logo
// de docs/logo/photocap-logo.png. Textos: PHOTOCAP_TITLE, PHOTOCAP_LINE1/2 (por defecto, en español).
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const logo = 'data:image/png;base64,' + fs.readFileSync('public/icon-512.png').toString('base64');
  const t = { title: process.env.PHOTOCAP_TITLE || 'Fotos, dibujo, pixel art y animación.', l1: process.env.PHOTOCAP_LINE1 || 'Capas, pinceles, vectores e IA en tu móvil.', l2: process.env.PHOTOCAP_LINE2 || 'Tus imágenes no salen de tu dispositivo.', out: process.env.PHOTOCAP_OUT || 'docs/play-store/grafico-destacado.png' };
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1024, height: 500 } });
  await p.setContent(`<html><body style="margin:0;width:1024px;height:500px;overflow:hidden;font-family:Inter,'Segoe UI',Roboto,Arial,sans-serif;background:radial-gradient(120% 140% at 85% 30%,#1b2f8f 0%,#071a52 45%,#03143f 100%);color:#fff">
  <div style="position:absolute;left:64px;top:84px;display:flex;align-items:center;gap:20px">
    <img src="${logo}" style="width:96px;height:96px;border-radius:22px;box-shadow:0 10px 30px rgba(0,0,0,.35)">
    <div style="font-size:58px;font-weight:800;letter-spacing:.5px">Photocap</div>
  </div>
  <div style="position:absolute;left:64px;top:220px;width:470px;font-size:31px;font-weight:700;line-height:1.25">${t.title}</div>
  <div style="position:absolute;left:64px;top:320px;width:470px;font-size:20px;line-height:1.5;color:#c9d4ff">${t.l1}<br>${t.l2}</div>
  <svg style="position:absolute;left:575px;top:70px" width="400" height="360" viewBox="0 0 400 360">
    <defs><linearGradient id="a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2a68ff"/><stop offset="1" stop-color="#7b2cff"/></linearGradient>
    <linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb347"/><stop offset="1" stop-color="#ff5f6d"/></linearGradient></defs>
    <g transform="rotate(-6 200 180)">
      <rect x="30" y="40" width="340" height="250" rx="18" fill="#0d1d5c" stroke="#3a5bd9" stroke-width="2"/>
      <rect x="46" y="56" width="308" height="218" rx="10" fill="url(#s)"/>
      <circle cx="270" cy="150" r="42" fill="#fff4c2" opacity=".9"/>
      <path d="M46 274 L130 170 L190 230 L250 160 L354 274 Z" fill="#3b1f6e"/>
      <path d="M46 274 L110 215 L170 260 L230 205 L300 250 L354 220 L354 274 Z" fill="#241245"/>
      <g fill="#fff" opacity=".95"><rect x="70" y="80" width="18" height="18"/><rect x="88" y="80" width="18" height="18" fill="#ffd166"/><rect x="70" y="98" width="18" height="18" fill="#ffd166"/><rect x="88" y="98" width="18" height="18"/></g>
      <path d="M120 120 C 160 70, 200 70, 230 110" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>
      <circle cx="120" cy="120" r="7" fill="#fff"/><circle cx="230" cy="110" r="7" fill="#fff"/>
    </g>
    <g transform="translate(250 250)"><rect width="150" height="96" rx="12" fill="#0b1748" stroke="#3a5bd9" stroke-width="2"/>
      ${[0, 1, 2].map(i => `<rect x="12" y="${12 + i * 26}" width="126" height="20" rx="5" fill="${['#2a68ff', '#7b2cff', '#334a9c'][i]}"/>`).join('')}</g>
  </svg></body></html>`);
  await p.waitForTimeout(200); await p.screenshot({ path: t.out });
  await b.close(); console.log('Gráfico destacado:', t.out);
})();
