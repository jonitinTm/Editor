# Photocap Creative Studio: especificación por módulos

Photocap es un estudio creativo 2D: fotografía (el núcleo), ilustración, animación 2D, pixel art y recursos para videojuegos. Cada área es un **espacio de trabajo**: la barra enseña solo sus herramientas y tiene sus formas de empezar. Los menús siempre lo tienen todo, así que ninguna función se pierde al cambiar de espacio.

**Modelo de negocio (decidido):** todas las funciones son gratis. La compra única de 3,99 € solo quita los anuncios discretos. No se bloquean herramientas profesionales. Las funciones de IA funcionan en el propio dispositivo, sin servidores ni créditos. Si algún día hubiera IA en la nube, iría aparte y con límites claros; nunca se prometería ilimitada por 3,99 €.

Estados: ✅ hecho y con prueba automática · 🟡 hecho en parte · ⬜ pendiente.

## 0. Pantalla de inicio y espacios de trabajo — ✅ (t247, t255, t263)

Cada tarjeta lleva directa a su parte (crea su proyecto) y cada espacio tiene su propio menú detrás de Archivo; los demás menús siguen ahí.

| Requisito | Prueba de aceptación |
|---|---|
| Al abrir sin documento se ve «¿Qué quieres crear hoy?» con 5 tarjetas | t247: hay 5 tarjetas en este orden: fotografía, ilustración, animación, pixel art y juegos |
| Cada tarjeta abre sus formas de empezar y deja elegido ese espacio | t247: pixel art ofrece 6 formas; «Personaje 32 × 32» crea un 32×32 de pixel art con la herramienta de píxeles |
| La barra enseña solo las herramientas del espacio | t247: en pixel art se ven menos botones; «Todas las herramientas» los vuelve a enseñar |
| Al cambiar de espacio, si la herramienta actual no está, se pasa a una que sí esté | t247: de píxeles a ilustración pasa al pincel |
| El espacio se recuerda entre sesiones y se cambia con el botón de arriba | t247 |
| Cabe en el móvil | captura en un Pixel 7 simulado |
| «Continuar donde lo dejaste» arriba en la pantalla de inicio (miniatura y nombre del último proyecto; en el móvil, sin bajar) | t264 |
| «Tareas rápidas» enseña primero las del espacio (Animación: huesos, partículas, cámara, sonido…; Videojuegos: texturas, mapas, interfaz, iconos…) | t263 |
| Todas las ventanas caben en el móvil y sus botones miden al menos 44 px con el dedo | recorrido de las 520 funciones en un Pixel 7 simulado; t263 |

## 1. Fotografía — ✅ (núcleo)
Capas, máscaras, capas de ajuste, objetos inteligentes, curvas y niveles, revelado RAW de 16 bits, separación de frecuencias, quitar objetos, relleno y ampliación según el contenido, IA en el dispositivo (fondo, cielo, sujeto, ampliar), procesamiento por lotes, acciones y macros, y exportación a PSD, TIFF, WebP, PNG y JPG. Para redes: pegatinas, tamaños para todas las redes, carrusel, antes y después y foto en movimiento (t246).

## 2. Ilustración — ✅
Pinceles con presión (activable), estabilizador, simetría, asistente de perspectiva, formas rápidas, pinceles propios e importación de .abr, capas vectoriales y trazados, calco de fotos (la foto se aclara y se bloquea y encima queda una capa para dibujar).
- 🟡 Modelos 3D de referencia: solo sombras y extrusión, no maniquíes.

## 3. Animación 2D

| Requisito | Estado / prueba |
|---|---|
| Lienzo y FPS configurables, línea de tiempo, fotograma a fotograma | ✅ t233, t237 |
| Papel cebolla (anterior, 2 anteriores, anterior y siguiente, en color) | ✅ t233 |
| Papel cebolla encendido de entrada (y se recuerda si se apaga); miniaturas de los fotogramas también en imágenes grandes; el botón de reproducir pasa a «Detener» mientras suena; el espacio Animación empieza con el pincel | ✅ t233, t235 |
| Barra de animación con los fotogramas en una fila entera (se ven 18 o más a la vez) y la imagen siempre por encima de la barra | ✅ t264 |
| Duplicar, mover, borrar y alargar fotogramas (×2, ×3…) | ✅ t237 |
| Interpolación con suavizado, estirar y aplastar, y punto de giro | ✅ t242 |
| 12 animaciones rápidas (rebotar, flotar, latido…) | ✅ t242 |
| Nombres de animación (etiquetas) | ✅ t242 |
| Reproducir en bucle, ida y vuelta, al revés, una vez o solo esta animación | ✅ t247 |
| Probador a tamaño real sobre distintos fondos | ✅ t247 |
| Exportar GIF, vídeo, PNG y hoja de sprites + JSON de Aseprite | ✅ t242 |
| Sonido: importar, onda bajo los fotogramas, desfase y volumen, suena al reproducir y sale en el vídeo | ✅ t248 |
| Cámara 2D: encuadre inicial y final, zoom, suavizado y temblor | ✅ t250 |
| Huesos sobre piezas (una capa por pieza), jerarquía automática, posturas clave con interpolación, cinemática inversa de dos huesos | ✅ t251 |
| Sincronía labial automática (bocas en capas según el volumen de la voz) | ✅ t253 |
| Partículas: 11 efectos, bucle sin salto, pixel art | ✅ t252 |
| Piezas que se doblan (curvatura a lo largo del hueso, sin rendijas; las hijas siguen la curva) | ✅ t254 |
| Deshacer y rehacer dentro del editor de huesos (botones y Ctrl+Z), papel cebolla con la postura anterior, y aviso antes de salir sin guardar | ✅ t263 |
| Mallas libres con puntos de control (3 × 3 a 5 × 5 por pieza; curva suave por los puntos, sin rendijas; se interpolan entre posturas y se combinan con huesos y doblado) | ✅ t261 |

## 4. Pixel art — ✅
Píxel perfecto, cuadrícula, paletas (importar y exportar .gpl, .pal y .hex), tramas, sombreado con la paleta, rampas de color, ajustar a la paleta, contorno de 1 píxel, cambiar colores, Scale2x, rotación sin píxeles sueltos (RotSprite), degradado tramado, mosaico repetible y exportación nítida (t229–t246).

## 5. Videojuegos

| Requisito | Estado / prueba |
|---|---|
| Texturas generadas y propias con detalles, repetibles | ✅ t236, t241 |
| Mapas normal, relieve, rugosidad y oclusión | ✅ t236 |
| Editor de mapas de tiles (Tiled .tmj, CSV, PNG) | ✅ t244 |
| Cortar hojas de sprites, atlas + JSON, potencia de 2 | ✅ t238 |
| Pivote y cajas de colisión por fotograma, en el JSON | ✅ t247 |
| Interfaz del juego: botones (4 estados), barras de vida, paneles, corazones | ✅ t247 |
| Iconos para todas las tiendas, con vista previa (círculo de Android, iPhone, Google Play, favicon a tamaño real) | ✅ t243 |
| Terrenos automáticos (bloque 3×3 + rincones 2×2) | ✅ t249 |
| Voltear y girar tiles (X, Y, R y botones; el bloque entero con la posición de cada tile), con el cuentagotas que copia el volteo, y exportado a Tiled (bits del GID) y Godot 4.2+ (marcas de la alternativa) | ✅ t266 |
| Pintura aleatoria (varios tiles elegidos: uno al azar en cada casilla, también con rectángulo y relleno) y, con el dedo, dos dedos para mover y acercar el mapa | ✅ t263 |
| Exportación directa para Godot 4: escena del mapa (TileSet + TileMap con sus capas) y SpriteFrames con una animación por etiqueta + escena con AnimatedSprite2D (con el pivote como origen) | ✅ t262, t263 (comprobado con un lector del formato; falta abrirlo en el propio Godot) |
| Exportación directa para Unity (.meta con la hoja cortada) | ⬜ por ahora JSON y PNG |

## 6. Audio — ✅ (t258)
Estudio de sonido: abrir, grabar con el micrófono, onda con selección, cortar, recortar, silencio, fundidos, volumen, normalizar, invertir, velocidad, eco y quitar ruido, con deshacer; generador de efectos retro para juegos (9 tipos, con variantes); WAV; usar como sonido de la animación.

## 7. Lo tuyo dentro de las herramientas — ✅ (t256, t257)
- Partículas: todos los parámetros editables, tu propio dibujo como partícula (teñido o no), «Mis efectos» (guardar, actualizar, borrar, exportar e importar) y aplicar sobre el dibujo o la animación abierta.
- «Mis ajustes» en el generador de texturas, los detalles, la interfaz del juego, la cámara, las animaciones rápidas y la interpolación.

## 8. Comunes

| Requisito | Estado |
|---|---|
| Historial de versiones | ✅ historial de pasos, instantáneas y «Mis proyectos» |
| Sincronización en la nube y colaboración | ⬜ necesita servidor; queda fuera de la primera versión de Google Play |
| Plugins | ⬜ |

## Orden de trabajo restante
1. Nube y colaboración, solo si el producto lo pide.
2. Unity: hoja de sprites ya cortada (.meta). Abrir las escenas exportadas en el propio Godot para confirmarlas.

Antes de cada fase: no romper lo que ya funciona (la batería completa de pruebas, más las pruebas al azar con ratón y con dedo) y medir en un móvil Android real con lienzos grandes.
