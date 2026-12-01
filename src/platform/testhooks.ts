// Ganchos para las pruebas automáticas (solo se exponen en la web, nunca en la app de Android): permiten probar la
// lógica de Pro, de los anuncios y del botón Atrás con un Google Play y un AdMob simulados.
import * as pro from './pro';
import * as ads from './ads';
import * as license from './license';
import { backAction, nativeSave, nativeShare, nativeDecodeImage, takeIncoming, __setFilesPlugin, topOverlay, closeTop } from './native';
export { pro, ads, license, backAction, nativeSave, nativeShare, nativeDecodeImage, takeIncoming, __setFilesPlugin, topOverlay, closeTop };
export const proui = () => import('./proui');
