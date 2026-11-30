# Formulario «Seguridad de los datos» de Google Play (app de Android)

Respuestas según lo que hace la app (ver `privacidad.html`). Photocap no tiene servidor propio: lo que se declara
viene de los SDK de Google (AdMob y Play Billing). Revisar antes de enviar la
[guía de Google sobre los datos que recoge el SDK de anuncios](https://developers.google.com/admob/android/privacy/play-data-disclosure),
porque cambia con las versiones del SDK.

| Pregunta | Respuesta |
|---|---|
| ¿La app recoge o comparte alguno de los tipos de datos de usuario obligatorios? | **Sí** (por el SDK de Google AdMob) |
| ¿Todos los datos se cifran en tránsito? | **Sí** (HTTPS) |
| ¿Ofreces una forma de solicitar que se eliminen los datos? | Los datos de la app están solo en el dispositivo (se borran desinstalando o con «Borrar datos»). Los de anuncios los gestiona Google (ajustes de Android › Privacidad › Anuncios). |

Datos que **recoge** el SDK de AdMob (compartidos con Google para publicidad):

| Tipo | ¿Recogido? | ¿Compartido? | Finalidad | ¿Opcional? |
|---|---|---|---|---|
| Ubicación aproximada (deducida de la IP) | Sí | Sí | Publicidad, prevención del fraude | No |
| Identificadores del dispositivo (ID de publicidad) | Sí | Sí | Publicidad, analíticas de anuncios, prevención del fraude | No |
| Actividad en la app: interacciones con los anuncios | Sí | Sí | Publicidad, analíticas | No |
| Información de la app y rendimiento: registros de fallos y diagnóstico del SDK | Sí | Sí | Analíticas, prevención del fraude | No |

**No** se recogen: fotos, vídeos, audio, archivos, contactos, mensajes, ubicación precisa, información personal
(nombre, correo), información financiera (los pagos los procesa Google Play fuera de la app), salud ni navegación web.

Las imágenes, proyectos y grabaciones de sonido se procesan solo en el dispositivo y nunca se envían a ningún
servidor (tampoco con la IA: los modelos se descargan y se ejecutan en el dispositivo).

Otras declaraciones de «Contenido de la app»:
- **Anuncios**: sí, contiene anuncios.
- **ID de publicidad**: sí, lo usa el SDK de AdMob (publicidad).
- **Público objetivo**: 13 años o más (no está dirigida a niños).
- **Acceso a la app**: toda la funcionalidad está disponible sin credenciales.
- **Permisos sensibles**: `RECORD_AUDIO` solo para grabar en el estudio de sonido cuando el usuario lo pide.
