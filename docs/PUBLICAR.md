# Publicar Photocap en Google Play, paso a paso

Quién hace cada cosa: **[TÚ]** en tus cuentas de Google y GitHub, **[CLAUDE]** en el código.
Nunca envíes por chat la clave de firma (.jks) ni sus contraseñas. Los identificadores de AdMob y la clave de licencia
de Google Play sí se pueden enviar: son públicos (van dentro de la app).

## Fase 1. Cuentas (1–3 días, por la verificación de Google)

**Paso 1 [TÚ]. Cuenta de desarrollador de Google Play**
1. Entra en https://play.google.com/console/signup con la cuenta de Google que quieras usar para la app.
2. Elige **Personal** (o Organización si tienes empresa con número D-U-N-S).
3. Paga la cuota única de 25 US$.
4. Verifica tu identidad (documento oficial) y tu teléfono.
5. Instala la app **Google Play Console** en tu móvil Android e inicia sesión: Google pide verificar que tienes un dispositivo Android.
6. Espera el correo de «identidad verificada» (suele tardar de horas a un par de días).

**Paso 2 [TÚ]. Crear la app en Play Console**
1. Play Console › **Crear aplicación**.
2. Nombre: `Photocap`. Idioma predeterminado: Español (España). Tipo: **Aplicación**. **Gratis**.
3. Marca las dos declaraciones (políticas y leyes de exportación) › Crear.

**Paso 3 [TÚ]. AdMob**
1. Entra en https://admob.google.com con la misma cuenta de Google y acepta las condiciones (pide datos de pago: es para cobrarte lo que ganes).
2. **Apps › Añadir app › Android**. A «¿Está publicada?» responde **No**. Nombre: Photocap.
3. Copia el **ID de aplicación**: tiene la forma `ca-app-pub-XXXXXXXXXXXXXXXX~YYYYYYYYYY` (con `~`).
4. **Bloques de anuncios › Añadir › Banner**, nombre «Banner inferior». Copia su **ID de bloque**: `ca-app-pub-XXXXXXXXXXXXXXXX/ZZZZZZZZZZ` (con `/`).
5. **Privacidad y mensajes › RGPD › Crear mensaje**: elige la app Photocap, idiomas español e inglés, URL de la política
   de privacidad (la del paso 4) y **Publicar**. Sin esto, en Europa no aparece la ventana de consentimiento y casi no salen anuncios.

**Paso 4 [TÚ]. Política de privacidad**
1. Abre en el navegador https://jonitintm.github.io/Editor/privacidad.html y comprueba que carga.
2. Decide un correo de contacto que pueda ser público (mejor uno solo para la app) y envíamelo.

**Envíame:** ID de aplicación de AdMob, ID del bloque banner, correo de contacto y si la página de privacidad carga.

## Fase 2. Clave de firma y primer archivo para Google Play

**Paso 5 [TÚ]. Crear la clave de subida** (en tu ordenador; necesitas Java o Android Studio)
```
keytool -genkeypair -v -keystore photocap-upload.jks -alias photocap -keyalg RSA -keysize 2048 -validity 10000
```
- Si no encuentra `keytool`: en Windows está en `C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe`.
- Te pide una contraseña (la de la clave y la del almacén pueden ser la misma) y tus datos (nombre, país).
- **Guarda `photocap-upload.jks` y la contraseña en dos sitios seguros** (por ejemplo, un pendrive y un gestor de
  contraseñas). Si los pierdes, se puede pedir a Google que cambie la clave, pero tarda días.

**Paso 6 [TÚ]. Pasar la clave a texto**
- Windows (PowerShell): `[Convert]::ToBase64String([IO.File]::ReadAllBytes("photocap-upload.jks")) | Set-Clipboard`
- Mac: `base64 -i photocap-upload.jks | pbcopy`
- Linux: `base64 -w0 photocap-upload.jks`

Queda copiado un texto muy largo: es lo que va en el primer secreto.

**Paso 7 [TÚ]. Secretos en GitHub**
En https://github.com/jonitinTm/Editor › **Settings › Secrets and variables › Actions › New repository secret**, crea:

| Nombre | Valor |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | el texto del paso 6 |
| `ANDROID_KEYSTORE_PASSWORD` | la contraseña del almacén |
| `ANDROID_KEY_ALIAS` | `photocap` |
| `ANDROID_KEY_PASSWORD` | la contraseña de la clave |
| `ADMOB_APP_ID` | el ID de aplicación de AdMob (el que tiene `~`) |

Avísame cuando estén.

**Paso 8 [CLAUDE].** Pongo el banner y el correo en la app, compilo y GitHub Actions genera `photocap-release-aab`.
Te digo el enlace de la ejecución.

**Paso 9 [TÚ]. Descargar el AAB**
GitHub › pestaña **Actions** › la ejecución «Android» que te diga › abajo, en **Artifacts**, descarga
`photocap-release-aab` (es un .zip: dentro está `app-release.aab`).

## Fase 3. Prueba cerrada (obligatoria: 12 probadores durante 14 días)

**Paso 10 [TÚ]. Subir a prueba cerrada**
1. Play Console › Photocap › **Probar y publicar › Pruebas › Prueba cerrada** › crea un canal (o usa «Alpha»).
2. **Probadores**: crea una lista de correo con al menos **12 personas** (cuentas de Gmail). Copia el **enlace de participación**.
3. **Crear versión** › acepta **Firma de aplicaciones de Google Play** (Google guarda la clave final; la tuya es solo para subir).
4. Sube `app-release.aab`. Nombre de la versión: `1.0.0`. Notas: «Primera versión de prueba».
5. Países: los que quieras (por ejemplo, todos).
6. Revisar y **Enviar a revisión**. La primera revisión puede tardar unos días.

**Paso 11 [TÚ]. Crear «Photocap Pro»** (solo se puede después de subir un AAB)
1. **Monetizar con Play › Productos › Productos de compra única** (o «Productos integrados en la aplicación») › Crear.
2. ID del producto: **`photocap_pro`** (exactamente así). Nombre: «Photocap Pro». Descripción: «Quita los anuncios para siempre».
3. Precio: **3,99 EUR** › deja que calcule los demás países › Guardar › **Activar**.
4. **Monetizar con Play › Configuración de la monetización › Licencias**: copia la **clave pública** (texto largo que empieza por `MIIB…`).
5. **Configuración › Licencias de prueba**: añade tu correo, para comprar Pro en pruebas sin que te cobren.

**Envíame** la clave pública. **[CLAUDE]** la pongo en la app y se genera un AAB nuevo; lo subes al mismo canal
cerrado (Crear versión › subir). Las actualizaciones no reinician los 14 días.

**Paso 12 [TÚ]. Que prueben los 12**
- Manda el enlace de participación a los probadores. Cada uno: abre el enlace › «Convertirse en probador» › instala desde Google Play.
- Tienen que seguir apuntados **14 días seguidos**. Pídeles que la abran varias veces y que te cuenten fallos.
- Tú: compra Pro con tu cuenta de licencia de prueba y comprueba que desaparecen los anuncios y que «Restaurar compra» funciona.

## Fase 4. Ficha y formularios (hazlo durante los 14 días)

**Paso 13 [TÚ].** Play Console › Photocap › **Panel** › «Configurar la aplicación». Rellena cada apartado:

| Apartado | Qué poner |
|---|---|
| Política de privacidad | `https://jonitintm.github.io/Editor/privacidad.html` |
| Acceso a la aplicación | Toda la funcionalidad está disponible sin restricciones (no hay inicio de sesión) |
| Anuncios | **Sí, contiene anuncios** |
| Clasificación de contenido | Cuestionario: categoría «Utilidad, productividad, comunicación u otros»; responde **No** a violencia, sexo, drogas, apuestas, etc.; usuarios pueden compartir contenido: No |
| Público objetivo | **13 años o más** (no marques menores de 13) |
| Seguridad de los datos | copia las respuestas de `docs/play-store/seguridad-datos.md` |
| ID de publicidad | **Sí**, se usa para **Publicidad o marketing** |
| Apps gubernamentales, financieras, de salud, noticias | No |
| Ficha principal | textos de `docs/play-store/ficha.md` (español) y `listing-en.md` (añádelo como traducción al inglés); las demás traducciones están en `fichas-traducidas.md` (revísalas antes de publicarlas) |
| Gráficos | icono `icono-512.png`, gráfico destacado `grafico-destacado.png`, capturas `movil-*.png` (teléfono) y `tableta-*.png` (tablets de 7 y 10 pulgadas) |
| Categoría | Fotografía. Correo de contacto: el del paso 4 |

## Fase 5. Producción

**Paso 14 [TÚ].** Pasados los 14 días con 12 probadores, en el Panel aparece **Solicitar acceso a producción**.
Responde el cuestionario (cómo reclutaste a los probadores, qué te dijeron, qué cambiaste). Google responde en unos días.

**Paso 15 [TÚ].** Con el acceso concedido: **Producción › Crear versión** › «Añadir desde biblioteca» (el último AAB)
› países › **Enviar a revisión**. Cuando Google la apruebe, se publica (puedes elegir publicarla a mano).

**Paso 16 [TÚ]. Después de publicar**
- En AdMob › Apps › Photocap › **Vincular a tienda** (buscar Photocap en Google Play).
- Opcional: `app-ads.txt` en tu web de desarrollador (AdMob te da el texto) para mejorar lo que pagan los anuncios.

## Anexo: notas de la guía anterior (siguen valiendo)

- **Licencia.** Si vas a vender la app o una suscripción, lo normal es no publicar el código con una licencia
   libre. Al menos añade un archivo `LICENSE` con «Todos los derechos reservados». Si el repositorio de GitHub es
   público, cualquiera puede ver el código; puedes hacerlo privado (GitHub Pages en repositorios privados requiere
   un plan de pago de GitHub).
- **Nombre.** Elegido: **Photocap** (en la ficha de Google Play se puede titular «Photocap – Editor de fotos»).
   Antes de publicar, comprobar que no hay otra app o marca registrada con ese nombre o uno muy parecido
   (buscar en Google Play y en el registro de marcas de la EUIPO); se cree que existió un programa de Windows
   llamado «PhotoCap», pero no se ha podido confirmar.

### La web

La versión web se publica con GitHub Pages desde la rama principal (`main`). La web ya pasa la comprobación de Chrome
de «aplicación instalable» (manifiesto, iconos y service worker).

Para publicar:

1. Fusiona esta rama de trabajo en `main`.
2. En GitHub: *Settings › Pages › Build and deployment › Deploy from a branch › `main` / (root)*.
3. La dirección será `https://<usuario>.github.io/Editor/`.

#### Dominio propio (recomendado para la Play Store)

Para que la app de Android abra la web a pantalla completa, sin barra del navegador, Google comprueba un archivo
`/.well-known/assetlinks.json` en la **raíz del dominio**. En `https://<usuario>.github.io/Editor/` ese archivo
tendría que estar en `https://<usuario>.github.io/.well-known/`, que pertenece a otro repositorio.

Hay dos soluciones:

- **Un dominio propio** (unos 10–15 € al año), configurado en *Settings › Pages › Custom domain*. Es lo más
  sencillo y además da una dirección con tu marca.
- Publicar la web en un repositorio llamado `<usuario>.github.io`, de modo que la app quede en la raíz.

