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
| `.../SaveFilePlugin.java` | Guardar con el «Guardar como» del sistema (Storage Access Framework), escribiendo por trozos. |
| `.../res/` | Iconos (normal, redondo y adaptable) y tema con la pantalla de inicio (API SplashScreen). Se generan con `npm run android:icons` a partir de `public/icon.svg`. |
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

| Comprobado aquí | Cómo |
|---|---|
| Lógica de Pro: comprar, cancelar, pendiente, error, sin conexión, reembolso, restaurar, guardado manipulado | `t270` con Play simulado y firmas RSA reales |
| Anuncios solo en la pantalla de inicio, nunca con documento o ventana, nunca para Pro, sin consentimiento no se piden | `t270` con AdMob simulado |
| Guardar por trozos, cancelar, fallo a medias borra el archivo | `t271` con el plugin simulado |
| Proyecto Android generado con Capacitor 8 y configurado | Revisión de archivos |

| **No comprobado** (no hay Android SDK ni dispositivo en este entorno) | Qué hacer |
|---|---|
| Que el proyecto compile (`assembleDebug` / `bundleRelease`) y el plugin Java | Ejecutar `npm run android:apk` en tu equipo |
| La app instalada: arranque, gestos, abrir/guardar, botón Atrás, micrófono | Probar en un móvil y una tableta reales |
| Compra real con Google Play y anuncio real de AdMob | Prueba interna/cerrada con una cuenta de pruebas de licencias |
| Posición del banner respecto a la barra de navegación (pantalla completa de Android 15+) | Mirarlo en un dispositivo; si tapara algo, ajustar `margin` en `src/platform/play.ts` |
