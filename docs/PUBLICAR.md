# Cómo publicar Photocap (web y Google Play)

Esta guía resume los pasos que quedan para publicar. Lo técnico ya está preparado en el proyecto: manifiesto de
aplicación, iconos (también el adaptable de Android), funcionamiento sin conexión, política de privacidad
(`privacidad.html`) e imágenes para la ficha de la tienda (`docs/play-store/`).

> Las normas de Google Play cambian a menudo. Comprueba cada paso en la ayuda oficial de Play Console antes de hacerlo.

## Lo que tienes que decidir tú

1. **Correo de contacto.** Sustituye `[CORREO DE CONTACTO]` en `public/privacidad.html`. Google Play exige un
   correo de contacto en la ficha.
2. **Licencia.** Si vas a vender la app o una suscripción, lo normal es no publicar el código con una licencia
   libre. Al menos añade un archivo `LICENSE` con «Todos los derechos reservados». Si el repositorio de GitHub es
   público, cualquiera puede ver el código; puedes hacerlo privado (GitHub Pages en repositorios privados requiere
   un plan de pago de GitHub).
3. **Nombre.** Elegido: **Photocap** (en la ficha de Google Play se puede titular «Photocap – Editor de fotos»).
   Antes de publicar, comprobar que no hay otra app o marca registrada con ese nombre o uno muy parecido
   (buscar en Google Play y en el registro de marcas de la EUIPO); se cree que existió un programa de Windows
   llamado «PhotoCap», pero no se ha podido confirmar.
4. **Dominio.** Ver el apartado siguiente.

## 1. La web

La versión web se publica con GitHub Pages desde la rama principal (`main`). La web ya pasa la comprobación de Chrome
de «aplicación instalable» (manifiesto, iconos y service worker).

Para publicar:

1. Fusiona esta rama de trabajo en `main`.
2. En GitHub: *Settings › Pages › Build and deployment › Deploy from a branch › `main` / (root)*.
3. La dirección será `https://<usuario>.github.io/Editor/`.

### Dominio propio (recomendado para la Play Store)

Para que la app de Android abra la web a pantalla completa, sin barra del navegador, Google comprueba un archivo
`/.well-known/assetlinks.json` en la **raíz del dominio**. En `https://<usuario>.github.io/Editor/` ese archivo
tendría que estar en `https://<usuario>.github.io/.well-known/`, que pertenece a otro repositorio.

Hay dos soluciones:

- **Un dominio propio** (unos 10–15 € al año), configurado en *Settings › Pages › Custom domain*. Es lo más
  sencillo y además da una dirección con tu marca.
- Publicar la web en un repositorio llamado `<usuario>.github.io`, de modo que la app quede en la raíz.

## 2. Google Play

La app de Android ya no es una TWA: es un proyecto **Capacitor** con la web dentro, Google Play Billing y AdMob.
Todos los pasos (compilar, firmar, identificadores, ficha, seguridad de los datos) están en
[`docs/ANDROID.md`](ANDROID.md). Lo de abajo sobre TWA y `assetlinks.json` ya no hace falta.
