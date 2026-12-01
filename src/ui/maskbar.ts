// Barra sobre el lienzo mientras se pinta en una máscara de capa. Sin ella no se nota (sobre todo en el móvil) que el
// pincel está pintando en la máscara y no en la foto, ni cómo volver a la capa: la miniatura de la máscara es pequeña.
// · Ocultar: pinta en negro (lo pintado desaparece)   · Mostrar: pinta en blanco (vuelve a verse)
// · Invertir: lo oculto se ve y al revés               · Capa: vuelve a pintar en la foto
import { app } from './app';
import { h } from './dom';
import { icon } from './icons';

export function buildMaskBar(host: HTMLElement) {
  const btn = (ic: string, label: string, title: string, run: () => void) => {
    const b = h('button', { class: 'mb-btn', type: 'button', title, 'aria-label': title }, h('span', { class: 'mb-ico', html: icon(ic) }), h('span', {}, label)) as HTMLButtonElement;
    b.onclick = e => { e.stopPropagation(); run(); paint(); }; return b;
  };
  const paintWith = (col: string) => {
    app.setColors(col, col === '#000000' ? '#ffffff' : '#000000');
    const id = app.tool?.id;
    if (!['brush', 'pencil', 'airbrush', 'eraser', 'gradient', 'bucket', 'mixer'].includes(id ?? '')) app.setTool('brush');
    else if (id === 'eraser') app.setTool('brush');
  };
  const hide = btn('eye', 'Ocultar', 'Pinta en negro sobre la máscara: lo que pintes desaparece', () => paintWith('#000000'));
  const show = btn('eyeBright', 'Mostrar', 'Pinta en blanco sobre la máscara: lo que pintes vuelve a verse', () => paintWith('#ffffff'));
  const inv = btn('contrast', 'Invertir', 'Invierte la máscara: lo oculto se ve y lo visible se oculta', () => { const l = app.doc?.active; if (l) import('./ops').then(o => { o.invertMask(l); app.viewport?.requestRender(); }); });
  const back = btn('layers', 'Capa', 'Deja de editar la máscara y vuelve a pintar en la foto', () => { const d = app.doc; if (d) { d.editMask = false; d.changed(); } });
  const label = h('span', { class: 'mb-label', title: 'Estás pintando en la máscara de la capa, no en la foto' }, h('span', { class: 'mb-ico', html: icon('mask') }), h('span', { class: 'mb-txt' }, 'Máscara'));
  const bar = h('div', { class: 'mask-bar', role: 'toolbar', 'aria-label': 'Editando la máscara de capa' }, label, hide, show, back, inv);
  hide.classList.add('mb-hide'); show.classList.add('mb-show'); inv.classList.add('mb-inv');
  function paint() {
    const d = app.doc, on = !!d && d.editMask && !!d.active?.mask && !d.quickMask;
    bar.classList.toggle('on', on); if (!on) return;
    const fg = app.fg.toLowerCase(), dark = parseInt(fg.slice(1, 3), 16) + parseInt(fg.slice(3, 5), 16) + parseInt(fg.slice(5, 7), 16) < 384;
    hide.classList.toggle('sel', dark); show.classList.toggle('sel', !dark);
    bar.title = d!.active!.mask!.enabled ? '' : 'La máscara está desactivada: actívala en Propiedades para ver su efecto';
  }
  host.append(bar);
  app.on('doc', paint); app.on('docs', paint); app.on('colors', paint); app.on('tool', paint);
  paint();
}
