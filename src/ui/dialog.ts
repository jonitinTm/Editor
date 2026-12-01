// Ventanas modales sencillas y arrastrables.

import { h } from './dom';
import { t } from '../i18n/i18n';

export interface DialogOptions {
  title: string;
  body: HTMLElement | HTMLElement[];
  okLabel?: string;
  cancelLabel?: string | null;
  onOk?: () => boolean | void | Promise<boolean | void>;
  onCancel?: () => void;
  width?: number;
  extraButtons?: HTMLElement[];
  /** Ventana a un lado y sin oscurecer la imagen (para ajustes con vista previa). */
  side?: boolean;
  /** Si devuelve true (hay cambios sin guardar), cancelar o pulsar Esc pregunta antes de cerrar. */
  dirty?: () => boolean;
}

let open = 0, dlgN = 0;
export function dialogOpen() { return open > 0; }

export function showDialog(o: DialogOptions) {
  const overlay = h('div', { class: 'modal-overlay' + (o.side ? ' at-side' : '') });
  const okBtn = h('button', { class: 'btn primary', type: 'submit' }, o.okLabel ?? 'Aceptar');
  const cancelBtn = o.cancelLabel === null ? null : h('button', { class: 'btn', type: 'button' }, o.cancelLabel ?? 'Cancelar');
  const tid = 'dlg-t' + (++dlgN);
  const header = h('div', { class: 'modal-title', id: tid }, o.title);
  // para los lectores de pantalla: es una ventana, con este título, y lo de detrás no se puede usar
  const form = h('form', { class: 'modal', novalidate: true, role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': tid, style: { width: (o.width ?? 380) + 'px' } },
    header,
    h('div', { class: 'modal-body' }, ...(Array.isArray(o.body) ? o.body : [o.body])),
    h('div', { class: 'modal-buttons' }, ...(o.extraButtons ?? []), h('span', { style: { flex: '1' } }), cancelBtn, okBtn));
  overlay.append(form);
  document.body.append(overlay);
  open++;
  // los deslizadores y casillas de número llevan su etiqueta al lado pero no unida: se les da como nombre accesible
  nameControls(form);
  const mo = new MutationObserver(() => nameControls(form)); mo.observe(form, { childList: true, subtree: true });
  // lo que esta ventana convierta en píxeles (texto, formas) y no llegue a guardar se devuelve a como estaba al cerrarla
  const opened = performance.now(); let mark = -1; import('../tools/paint').then(m => { mark = m.strayMark(performance.now() - opened); }).catch(() => {});
  const close = () => {
    mo.disconnect(); overlay.remove(); open--; document.removeEventListener('keydown', onKey, true);
    if (mark >= 0) setTimeout(() => import('../tools/paint').then(m => m.revertStrayRasters(true, mark)).catch(() => {}), 0);
  };
  let asking = false;
  const cancel = () => {
    if (asking) return;
    // editores con trabajo hecho (huesos, mapas…): no se pierde por un Esc o un toque sin querer
    if (o.dirty?.()) { asking = true; confirmDialog(t('¿Salir sin guardar?'), t('Se perderán los cambios que has hecho en esta ventana.'), t('Salir sin guardar')).then(ok => { asking = false; if (ok) { o.onCancel?.(); close(); } }); return; }
    o.onCancel?.(); close();
  };
  // solo la ventana de más arriba responde a Esc (si hay otra encima, es la suya)
  const onTop = () => { const all = document.querySelectorAll('.modal-overlay'); return all[all.length - 1] === overlay; };
  const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape' && onTop()) { e.preventDefault(); e.stopPropagation(); cancel(); } };
  document.addEventListener('keydown', onKey, true);
  cancelBtn?.addEventListener('click', cancel);
  let working = false;
  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (working) return;
    // mientras se aplica (p. ej. un filtro en una foto grande) los botones se bloquean y se ve que está trabajando
    working = true;
    const btns = ([...form.querySelectorAll('button')] as HTMLButtonElement[]).filter(b => !b.disabled);
    const slow = window.setTimeout(() => { form.classList.add('working'); btns.forEach(b => b.disabled = true); }, 120);
    try {
      const r = await o.onOk?.();
      if (r !== false) close();
    } finally {
      clearTimeout(slow); working = false; form.classList.remove('working'); btns.forEach(b => b.disabled = false);
    }
  });
  // Arrastrar por la barra de título
  header.addEventListener('pointerdown', e => {
    const r = form.getBoundingClientRect();
    const ox = e.clientX - r.left, oy = e.clientY - r.top;
    form.style.position = 'fixed';
    const mv = (ev: PointerEvent) => { form.style.left = ev.clientX - ox + 'px'; form.style.top = ev.clientY - oy + 'px'; form.style.margin = '0'; };
    const up = () => { window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); };
    window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up);
  });
  // en pantallas táctiles no se enfoca nada: abriría el teclado y taparía medio cuadro
  if (!matchMedia('(pointer: coarse)').matches) setTimeout(() => (form.querySelector('input:not([type=range]):not([type=checkbox]), select') as HTMLElement | null)?.focus(), 0);
  return { close, form };
}

/** Da nombre (aria-label) a los controles sin nombre de cada fila, a partir de la etiqueta de esa fila. */
export function nameControls(root: HTMLElement) {
  for (const el of root.querySelectorAll<HTMLElement>('input:not([type=hidden]), select, textarea')) {
    if (el.getAttribute('aria-label') || el.title || el.closest('label:not(.num-slider)') || (el.id && root.querySelector(`label[for="${el.id}"]`))) continue;
    const lab = el.closest('.form-row')?.querySelector(':scope > label:not(.num-slider), :scope > .lbl')?.textContent?.trim();
    if (lab) el.setAttribute('aria-label', lab);
  }
}

export function row(label: string, ...controls: (HTMLElement | string)[]) {
  return h('div', { class: 'form-row' }, h('span', { class: 'lbl' }, label), ...controls);
}

export function alertDialog(title: string, message: string) {
  showDialog({ title, body: h('p', {}, message), cancelLabel: null });
}

export function confirmDialog(title: string, message: string, okLabel = 'Aceptar'): Promise<boolean> {
  return new Promise(res => showDialog({ title, body: h('p', {}, message), okLabel, onOk: () => res(true), onCancel: () => res(false) }));
}

export function promptDialog(title: string, label: string, value: string): Promise<string | null> {
  return new Promise(res => {
    const inp = h('input', { type: 'text', value, class: 'wide' });
    showDialog({ title, body: row(label, inp), onOk: () => res(inp.value), onCancel: () => res(null) });
    setTimeout(() => inp.select(), 10);
  });
}
