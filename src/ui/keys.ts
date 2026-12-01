// Atajos de teclado: cómo se escribe una combinación de teclas.

export function keyString(e: KeyboardEvent) {
  const parts: string[] = [];
  if (e.altKey) parts.push('Alt');
  if (e.shiftKey) parts.push('Shift');
  if (e.ctrlKey || e.metaKey) parts.push('Ctrl');
  let k = e.key;
  if (e.code.startsWith('Numpad') && (e.code === 'NumpadAdd' || e.code === 'NumpadSubtract')) k = e.code;
  else if (k.length === 1) k = k.toUpperCase();
  // Con Mayús, algunas teclas cambian de símbolo; usamos el código físico
  if (e.code === 'BracketRight') k = ']'; if (e.code === 'BracketLeft') k = '[';
  if (e.code === 'Equal' && (e.ctrlKey || e.metaKey)) k = '=';
  if (e.code === 'Minus') k = '-';
  if (e.code.startsWith('Digit')) k = e.code.slice(5);
  if (/^Key[A-Z]$/.test(e.code)) k = e.code.slice(3);
  // signos que cambian con Mayús («;» → «:» en el teclado de EE. UU.): también por su tecla física
  const SIGN: Record<string, string> = { Semicolon: ';', Quote: "'", Comma: ',', Period: '.', Slash: '/' };
  if (SIGN[e.code] && (e.shiftKey || e.ctrlKey || e.metaKey || e.altKey)) k = SIGN[e.code];
  parts.push(k);
  return parts.join('+');
}
/** El mismo atajo según el carácter escrito (otras distribuciones de teclado: en la española «/» es Mayús+7): sin la
 *  Mayús que hace falta para escribir el signo. Solo para signos; null si no aplica. */
export function keyStringByChar(e: KeyboardEvent): string | null {
  if (e.key.length !== 1 || /[a-z0-9]/i.test(e.key) || e.key === ' ') return null;
  const parts: string[] = [];
  if (e.altKey) parts.push('Alt');
  if (e.ctrlKey || e.metaKey) parts.push('Ctrl');
  parts.push(e.key);
  return parts.join('+');
}
