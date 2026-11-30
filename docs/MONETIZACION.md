# Monetización: Photocap Pro y anuncios

Modelo: **todas las herramientas gratis**. La app de Android gratuita muestra un anuncio discreto; **Photocap Pro**
(compra única de 3,99 €, sin suscripción) lo quita para siempre. La web no tiene anuncios ni compras.

## Photocap Pro (`src/platform/pro.ts`, `license.ts`, `play.ts`)

- Producto de Google Play no consumible `photocap_pro` (Billing Library 9 a través de `capacitor-plugin-cdv-purchase`).
- **Una compra solo cuenta si su firma es de Google.** Google firma el JSON de cada compra con la clave privada de la app;
  la app lo comprueba con la clave pública de licencias (RSA SHA-1, WebCrypto), y además que sea de este paquete y de
  este producto y que esté pagada. Cambiar un valor en el almacenamiento del dispositivo no desbloquea Pro (probado en
  `t270`: JSON cambiado, firma falsa, firmada con otra clave, de otra app o un simple `true`).
- **Sin conexión**: se guarda la última compra firmada y al abrir se vuelve a comprobar su firma.
- **Reinstalar u otro dispositivo**: Play devuelve la compra al arrancar; también «Restaurar compras».
- **Pendiente** (pagos en efectivo, etc.): se avisa; Pro se activa cuando Google confirma el pago.
- **Cancelada o error**: no cambia nada y se dice al usuario (sin cobro).
- **Reembolso**: cuando Play da su lista completa y la compra ya no está, se deja de ser Pro.
- **Confirmación** (acknowledge): obligatoria en 3 días o Google reembolsa; se hace al recibir una compra válida y, si
  falla, en el siguiente arranque.

**Límite conocido.** Sin servidor no se puede saber si una compra válida se ha copiado de otro dispositivo (la firma es
correcta). Para cerrarlo haría falta un servidor que consulte la API Google Play Developer (`purchases.products.get`) con
una cuenta de servicio: tiene coste de mantenimiento y no se ha añadido. Para un producto de 3,99 € que solo quita
anuncios, la comprobación local de la firma es la práctica habitual.

## Anuncios (`src/platform/ads.ts`)

- Un **banner adaptable** abajo, **solo en la pantalla de inicio** (sin documento abierto) y sin ventanas ni menús
  encima. La interfaz se encoge la altura del anuncio, así que no tapa ningún botón.
- Nunca: encima del lienzo, durante una edición o exportación, dentro de ventanas, a pantalla completa ni para Pro
  (con Pro ni siquiera se inicia AdMob).
- **Consentimiento** con la plataforma UMP de Google antes de pedir anuncios; «Ayuda › Photocap Pro › Opciones de
  privacidad de los anuncios» para cambiarlo cuando la normativa lo exige.
- Sin el identificador real del bloque de anuncios se usa el de pruebas de Google, y la compilación de publicación se
  niega a generarse (ver `docs/ANDROID.md`).

## IA y costes

Las funciones de IA se ejecutan **en el dispositivo** (modelos descargados una vez desde Hugging Face con aviso del
tamaño). No hay servidores de IA ni coste por uso, así que el precio único no tiene costes ocultos.
