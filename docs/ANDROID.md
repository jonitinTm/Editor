# Photocap para Android: compilar, configurar y publicar

## 1. Decisión técnica: Capacitor

| Opción | Por qué sí / por qué no |
|---|---|
| **Capacitor (elegida)** | Empaqueta la misma web (TypeScript + Canvas/WebGL) dentro de una app nativa con el WebView del sistema y permite código nativo donde hace falta: Google Play Billing, AdMob, guardar archivos, botón Atrás. No obliga a reescribir nada del editor. Licencia MIT. |
| TWA (Trusted Web Activity) | Era el plan anterior (`docs/PUBLICAR.md`). Descartado: no permite AdMob nativo ni Google Play Billing de forma sencilla, depende de que la web esté publicada y de un dominio propio con `assetlinks.json`. |
| Kotlin / Jetpack Compose | Reescribir el editor entero (≈150 módulos) en nativo: meses de trabajo y alto riesgo, sin ventaja demostrada (el motor ya va fluido con Canvas 2D y WebGL en el WebView). |

Consecuencias: el rendimiento depende del WebView de Chrome del dispositivo (Android 7+ con WebView actualizado). La app funciona sin conexión porque toda la web va dentro del APK/AAB (no se descarga nada al abrir).

## 2. Qué hay en el proyecto

| Archivo | Qué es |
|---|---|
| `capacitor.config.json` | Nombre (Photocap), id de paquete `io.github.jonitintm.photocap`, carpeta web `web-build/`, sin depuración remota ni registros. |
| `android/` | Proyecto Android (Gradle). `minSdk 24` (Android 7.0), `targetSdk`/`compileSdk 36` (Android 16, el que exige Google Play desde el 31-08-2026). |
| `android/app/src/main/AndroidManifest.xml` | Permisos: `INTERNET`, `RECORD_AUDIO` y `MODIFY_AUDIO_SETTINGS` (solo al pulsar «Grabar» en el estudio de sonido). Las bibliotecas de Google añaden `BILLING` y `AD_ID`. **Sin permisos de almacenamiento.** |
| `.../SaveFilePlugin.java` | Plugin propio (sin dependencias): guardar con el «Guardar como» del sistema (Storage Access Framework), escribiendo por trozos; **compartir** la imagen con el menú «Compartir» de Android (archivo temporal en la caché + FileProvider); **abrir fotos HEIC/HEIF** con el decodificador de Android (`ImageDecoder`, Android 9+); **recibir fotos** de otras apps («Compartir → Photocap», «Abrir con», «Editar con»), copiadas a la caché al llegar. |
| `.../res/` | Iconos (normal, redondo y adaptable) y tema con la pantalla de inicio (API SplashScreen). Se generan con `npm run android:icons` (`scripts/brand.cjs`) a partir del logo `docs/logo/photocap-logo.png`. |
| `src/platform/` | Parte web de Android: `native.ts` (guardar, Atrás, ciclo de vida, enlaces), `pro.ts` + `license.ts` (Photocap Pro), `ads.ts` (anuncios), `play.ts` (conexión real con Play y AdMob), `store-config.json` (identificadores). |

En la web (GitHub Pages y `app/Editor.html`) nada de esto se activa: no hay anuncios ni compras.

## 3. Lo que tiene que poner el propietario

Ningún dato de esta lista es secreto (van dentro de la app), salvo la clave de firma y sus contraseñas, que **nunca** van al repositorio.

1. **`src/platform/store-config.json`**
   - `proProductId`: `photocap_pro` (el mismo ID que el producto creado en Play Console).
   - `playLicenseKey`: Play Console › tu app › *Monetizar con Google Play › Configuración de monetización › Licencias* (texto Base64).
   - `admobBannerAndroid`: AdMob › Apps › Photocap › *Bloques de anuncios* › banner (`ca-app-pub-…/…`).
2. **ID de la app de AdMob** (`ca-app-pub-…~…`) en `~/.gradle/gradle.properties` (fuera del repositorio): `admobAppId=ca-app-pub-…~…`
3. **Clave de firma** (una vez, y guardarla con copia de seguridad: sin ella no se puede actualizar la app):
   ```bash
   keytool -genkeypair -v -keystore ~/photocap-upload.jks -alias photocap -keyalg RSA -keysize 4096 -validity 10000
   ```
   y crear `android/keystore.properties` (está en `.gitignore`):
   ```
   storeFile=/ruta/a/photocap-upload.jks
   storePassword=…
   keyAlias=photocap
   keyPassword=…
   ```
   Con *Play App Signing* (por defecto) esta es la «clave de subida»; Google guarda la de firma final.

Si falta cualquiera de estos datos, `./gradlew bundleRelease` **se niega a compilar** con un mensaje que dice qué falta: así nunca se publica una versión con anuncios de prueba o sin comprobación de compras. Las compilaciones de prueba (`assembleDebug`) usan los identificadores de ejemplo que Google publica para pruebas.

## 4. Compilar

### En GitHub (sin instalar nada)

Cada cambio en la rama compila la app en GitHub Actions (`.github/workflows/android.yml`):

- **APK de prueba**: en GitHub › *Actions* › la última ejecución de «Android» › *Artifacts* › `photocap-debug-apk`
  (un ZIP con `app-debug.apk`). Pásalo al móvil y ábrelo para instalarlo (Android pedirá permitir «instalar apps
  desconocidas»).
- **Prueba en un emulador de Android 14**: la misma ejecución instala el APK, abre la app, pulsa Atrás y comprueba que
  no hay cierres y que el anuncio de prueba sale en la pantalla de inicio. Las capturas están en
  `photocap-emulador-captura`.
- **AAB de publicación firmado**: se genera solo cuando existen estos secretos en *Settings › Secrets and variables ›
  Actions* (nunca en el código):
  - `ANDROID_KEYSTORE_BASE64`: la clave de subida en Base64 (`base64 -w0 photocap-upload.jks`).
  - `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`.
  - `ADMOB_APP_ID`: el ID de la app de AdMob (`ca-app-pub-…~…`).
  Además, `src/platform/store-config.json` debe tener `playLicenseKey` y `admobBannerAndroid` reales. El AAB aparece
  en *Artifacts* como `photocap-release-aab`; el `versionCode` es el número de la ejecución, así siempre sube.

### En tu ordenador

Necesitas Node.js 18+, JDK 21 y el Android SDK (Android Studio lo instala; o `ANDROID_HOME` apuntando a él con *platforms;android-36* y *build-tools*).

```bash
npm install
npm run android:apk     # compila la web, la copia al proyecto y genera android/app/build/outputs/apk/debug/app-debug.apk
npm run android:aab     # versión de publicación: android/app/build/outputs/bundle/release/app-release.aab
npx cap open android    # abrir en Android Studio (ejecutar en un móvil o emulador)
```

Número de versión: `versionName` sale de `package.json` (`version`); `versionCode` se sube en cada versión enviada a Play: `./gradlew bundleRelease -PversionCode=2`.

## 5. Publicar en Google Play (pasos en tu cuenta)

1. **Crear la app** en Play Console (nombre Photocap, app, gratuita) con el id de paquete de arriba.
2. **Producto**: *Monetizar › Productos › Productos de compra única* › crear `photocap_pro`, 3,99 €, activo.
3. **Pruebas de compras**: *Configuración › Pruebas de licencias*: añade tu cuenta de Google para comprar sin cobro real.
4. **Prueba cerrada**: las cuentas personales creadas después de nov. 2023 necesitan al menos 12 probadores durante 14 días seguidos antes de pedir el acceso a producción (comprobar las condiciones actuales en Play Console).
5. **Ficha**: textos e imágenes en `docs/play-store/` (`ficha.md`).
6. **Política de privacidad**: `https://jonitintm.github.io/Editor/privacidad.html` (sustituye antes `[CORREO DE CONTACTO]`).
7. **Contenido de la app**: anuncios = **sí**; seguridad de los datos (respuestas en `docs/play-store/seguridad-datos.md`); clasificación de contenido (cuestionario: editor de imágenes, sin contenido generado compartido); público objetivo **13+** (no dirigida a niños); ID de publicidad = sí (AdMob).
8. **AdMob**: vincular la app de AdMob con la de Play; *Privacidad y mensajes* › crear el mensaje del RGPD (y, si quieres, el de leyes de EE. UU.); publicar `app-ads.txt` en el sitio web del desarrollador que indiques en la ficha.

## 6. Qué se ha comprobado y qué no

| Comprobado | Cómo |
|---|---|
| El proyecto compila (web, plugins y el código Java propio) | GitHub Actions, `assembleDebug` correcto |
| APK: paquete `io.github.jonitintm.photocap`, versión 1.0.0, `targetSdk 36`, permisos, la web y los 11 idiomas dentro | `aapt2 dump badging` y lista del contenido en GitHub Actions |
| Se instala y arranca en Android 14 (emulador Pixel 6), sin cierres | Emulador en GitHub Actions: `adb install`, `am start`, registro del sistema |
| Pantalla de inicio y selector de idioma visibles; Atrás cierra el selector y luego deja la app en segundo plano sin cerrarla | Capturas leídas con OCR y estado de la actividad tras cada pulsación |
| Anuncio de prueba de AdMob en la pantalla de inicio («Test Ad»); se oculta al salir | OCR de la captura y llamadas `showBanner`/`hideBanner` en el registro |
| Lógica de Pro (comprar, cancelar, pendiente, sin conexión, reembolso, restaurar, guardado manipulado) | `t270` con Play simulado y firmas RSA reales |
| Guardar por trozos, cancelar, fallo a medias | `t271` con el plugin simulado |
| Compartir (por trozos), fotos HEIC (ida y vuelta) y fotos recibidas de otras apps, del lado de la web | `t291`, `t292`, `t293` con el plugin simulado; el código Java compila en GitHub Actions |

| **Sin comprobar todavía** | Qué hace falta |
|---|---|
| Compra real con Google Play | El emulador de GitHub no tiene Play Store: subir el AAB a una pista de prueba interna y comprar con una cuenta de pruebas de licencias |
| Guardar un archivo con el selector de Android y abrir fotos de la galería | Probarlo en un móvil con el APK de prueba |
| Compartir a WhatsApp/Instagram, «Compartir → Photocap» desde la galería y abrir una foto HEIC | Probarlo en un móvil con el APK de prueba (el emulador de GitHub no tiene esas apps ni fotos HEIC) |
| Móvil y tableta físicos (rendimiento, lápiz, gestos) | Instalar el APK de prueba |
| Anuncio real (no de prueba) y mensaje de consentimiento de Europa | Identificadores reales de AdMob y el mensaje RGPD creado en AdMob |
