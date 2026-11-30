// Ventana «Photocap Pro» y enlace «Quitar anuncios» de la pantalla de inicio (solo en la app de Android).
import { app } from '../ui/app';
import { h } from '../ui/dom';
import { showDialog } from '../ui/dialog';
import { t as tr } from '../i18n/i18n';
import { buyPro, restorePro, proState, proPrice, billingError, onProChange, isPro } from './pro';
import { adsState, showAdPrivacyOptions } from './ads';

export function proDialog() {
  const status = h('p', { class: 'pro-status' });
  const buy = h('button', { class: 'btn primary', type: 'button' }, 'Comprar Photocap Pro');
  const restore = h('button', { class: 'btn', type: 'button' }, 'Restaurar compras');
  const privacy = h('button', { class: 'btn', type: 'button', title: 'Cambiar el consentimiento de los anuncios personalizados' }, 'Opciones de privacidad de los anuncios');
  let working = false;
  const render = () => {
    const s = proState(), price = proPrice(), err = billingError();
    status.className = 'pro-status' + (s === 'pro' ? ' ok' : s === 'pending' ? ' warn' : '');
    status.textContent = s === 'pro' ? tr('Tienes Photocap Pro: no se muestran anuncios. Gracias por apoyar Photocap.')
      : s === 'pending' ? tr('Pago pendiente: Photocap Pro se activará en cuanto Google Play confirme el pago.')
        : price ? tr(`Precio: ${price}. Pago único, sin suscripción.`)
          : err ? tr('No se puede conectar con Google Play ahora mismo. Comprueba la conexión e inténtalo más tarde.')
            : tr('Conectando con Google Play…');
    buy.style.display = s === 'pro' ? 'none' : '';
    (buy as HTMLButtonElement).disabled = working || s !== 'free' || !price;
    (restore as HTMLButtonElement).disabled = working;
    privacy.style.display = adsState().privacyOptions && !isPro() ? '' : 'none';
  };
  buy.onclick = async () => {
    working = true; render();
    const r = await buyPro();
    working = false; render();
    if (r === 'cancelled') app.toast('Compra cancelada: no se ha cobrado nada');
    else if (r !== 'ok' && r !== 'pro') app.toast(`No se ha podido completar la compra: ${r}`, 'warn');
  };
  restore.onclick = async () => {
    working = true; render();
    const err = await restorePro();
    working = false; render();
    if (err) app.toast(`No se han podido restaurar las compras: ${err}`, 'warn');
    else app.toast(isPro() ? 'Photocap Pro restaurado' : proState() === 'pending' ? 'La compra sigue pendiente de pago' : 'Esta cuenta de Google no tiene Photocap Pro');
  };
  privacy.onclick = () => { showAdPrivacyOptions().catch(() => app.toast('No se pueden abrir ahora las opciones de privacidad', 'warn')); };
  const off = onProChange(render);
  render();
  showDialog({
    title: 'Photocap Pro', cancelLabel: null, okLabel: 'Cerrar', width: 420,
    body: [
      h('p', {}, 'Todas las herramientas de Photocap son gratis. Photocap Pro es una compra única (sin suscripción) que quita los anuncios para siempre.'),
      h('ul', { class: 'pro-list' },
        h('li', {}, 'Sin anuncios en ningún sitio de la app.'),
        h('li', {}, 'Se conserva al reinstalar y en tus otros dispositivos con la misma cuenta de Google («Restaurar compras»).'),
        h('li', {}, 'El pago lo gestiona Google Play; Photocap no ve tus datos de pago.')),
      status,
      h('div', { class: 'pro-actions' }, buy, restore, privacy),
    ],
    onOk: () => { off(); },
    onCancel: () => { off(); },
  });
}

/** Enlace discreto en la pantalla de inicio (mientras no se tenga Pro). */
export function welcomeProLink() {
  const card = document.querySelector('.welcome-card'); if (!card || card.querySelector('.pro-link')) return;
  const a = h('button', { class: 'pro-link', type: 'button', title: 'Photocap Pro: compra única para quitar los anuncios' }, 'Quitar anuncios');
  a.onclick = () => proDialog();
  const sync = () => { a.style.display = isPro() ? 'none' : ''; };
  onProChange(sync); sync();
  card.append(a);
}
