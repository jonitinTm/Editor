# Cómo protege Photocap tu trabajo y cómo recuperarlo

## Lo que se hace solo

| Protección | Cómo funciona |
|---|---|
| **Copia de recuperación automática** | Cada 15 s, de los documentos con cambios (solo las capas que han cambiado). En documentos grandes (más de 120 millones de píxeles × capas) cada 2 minutos. Siempre al pasar la app a segundo plano o cambiar de pestaña. Se guarda en el dispositivo (IndexedDB). |
| **Aviso si no se puede** | Si falta espacio, o el documento es enorme (más de 1500 millones de píxeles × capas), se avisa una vez para que lo guardes a mano. Antes, esos casos se saltaban sin decir nada. |
| **Al volver a abrir** | Si la app se cerró con trabajo sin guardar, la pantalla de inicio muestra «Trabajo sin guardar de una sesión anterior» con «Recuperar» y «Descartar». |
| **Cierre inesperado** | Se anota mientras el editor está a la vista; si la sesión no terminó bien, se avisa al abrir y queda en *Ayuda › Informe de errores*. |
| **Mis proyectos** | Biblioteca en el dispositivo con carpetas y hasta 10 versiones anteriores de cada proyecto (como mucho una cada 5 minutos). Copia de seguridad de toda la biblioteca en un ZIP. |
| **Historial** | Deshacer/rehacer con parches (solo la zona que cambió), configurable en Preferencias. |
| **Guardar en Android** | El «Guardar como» del sistema; si la escritura falla a medias, el archivo incompleto se borra para que no parezca bueno. |
| **Botón Atrás (Android)** | Cierra primero ventanas y menús; con trabajo sin guardar pide pulsarlo dos veces y hace la copia de recuperación antes de salir. |

## Lo que conviene hacer

- Guardar los trabajos importantes como **proyecto `.edp`** (Archivo › Guardar) o en **Mis proyectos**: la copia de
  recuperación es para emergencias, no sustituye a guardar.
- Exportar a PSD si vas a seguir en otro programa (lo que el PSD no admite se convierte a píxeles y se avisa antes).
- Hacer de vez en cuando la copia de seguridad ZIP de Mis proyectos y guardarla fuera del dispositivo.

## Si algo va mal

- **No aparece la recuperación**: la copia está en el almacenamiento del navegador o de la app. Si se borraron los datos
  del sitio o de la app (o se desinstaló), la copia se pierde.
- **Un proyecto no abre**: abre *Mis proyectos › Versiones* y prueba una versión anterior.
- **Falta espacio**: borra proyectos o versiones antiguas en Mis proyectos, o modelos de IA descargados.
