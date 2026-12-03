# Auditoría y estado del editor

Informe vivo: qué hay, cómo está hecho, qué se ha probado de verdad y qué falta. Se actualiza en cada fase.
Última revisión: 30-11-2026 (misión Google Play). Punto de vuelta antes de Android: etiqueta git `antes-de-android`. Revisión anterior: 26-11-2026. Copia de seguridad antes de esta fase: etiqueta git `respaldo-antes-de-auditoria-2026-11-26`
(además, cada cambio es un commit: cualquier versión anterior se puede recuperar).

## 1. Cómo está construido

| Parte | Qué es |
|---|---|
| Lenguaje | TypeScript sin frameworks (≈150 módulos en `src/`). Solo 3 dependencias de desarrollo: TypeScript, Vite y vite-plugin-singlefile (licencia MIT). |
| Compilación | `npm run build` genera dos versiones: `app/Editor.html` (un solo archivo, funciona sin servidor) y la web en partes (`index.html` + `assets/`), que es la que se publica y la que usaría la app de Android. |
| Núcleo (`src/core`) | Documento, capas (píxeles, texto, forma, ajuste, objeto inteligente, grupo), compositor con modos de fusión, historial por parches, selección, perfiles de color, polyfills de Safari. |
| Herramientas (`src/tools`) | ≈80 herramientas (pinceles, selección, retoque, pluma, texto, formas, recorte, deformación…). |
| Filtros (`src/filters`) | 144 filtros y ajustes; los pesados se calculan en un hilo aparte (Web Worker) y las capas de ajuste usan tablas de color y la tarjeta gráfica (WebGL2) cuando la hay. |
| Archivos (`src/io`) | PNG, JPG, WebP, GIF, TIFF, BMP, TGA, ICO, SVG, PDF, PSD (lectura y escritura con capas), RAW (DNG, CR2, NEF, ARW), proyecto propio `.edp`, biblioteca «Mis proyectos». |
| IA (`src/ai`) | Modelos que se ejecutan **en el propio dispositivo** (ONNX/transformers.js): quitar fondo, seleccionar sujeto, borrar objetos, profundidad, ampliar. Se descargan la primera vez; las fotos no salen del dispositivo. |
| Interfaz (`src/ui`) | Diseño de escritorio, tableta y móvil; 11 idiomas (es, en, fr, pt-BR, it, de, ru, zh, ja, ko, nl) con un diccionario por idioma (`src/i18n/data`). |

## 2. Estado por áreas (comprobado con pruebas, no solo visualmente)

Leyenda: ✅ hecho y con prueba automática · 🟡 hecho con limitaciones · ❌ falta.

### Edición fotográfica
- ✅ Revelado (tipo Camera Raw): temperatura, matiz, exposición, contraste, luces, sombras, blancos, negros, claridad, **textura**, neblina, intensidad, saturación, viñeta, **desvanecimiento**, **grano**, enfoque, reducción de ruido.
- ✅ Curvas (RGB y por canal, puntos editables, histograma), niveles, tono/saturación por gamas de color, equilibrio de color, gradación de color (sombras/medios/luces), mezclador de canales, corrección selectiva, mapa de degradado, LUT `.cube`.
- ✅ Cada control con valor por defecto tiene **↺ para restablecerlo** (también doble toque).
- ✅ **33 looks en 11 categorías** (Retrato, Paisaje, Cine, B/N, Vintage, Analógico, Nocturna, Moda, Arquitectura, Naturaleza, Comercial) con **intensidad**; se pueden combinar y guardar como «Mis looks». Son capas de ajuste reales.
- ✅ 144 filtros revisados uno a uno sobre una foto real (hoja de contactos). Corregidos este ciclo: Resplandor de neón, Semitono de color.

### Capas
- ✅ Crear, borrar, duplicar, ocultar, bloquear (transparencia, píxeles, posición, todo), renombrar, reordenar arrastrando, grupos, opacidad y relleno, transformar, alinear, distribuir, combinar, exportar capas.
- ✅ 27 modos de fusión, verificados numéricamente contra las fórmulas.
- ✅ Capas de ajuste, máscaras de capa y vectoriales, máscaras de recorte, máscaras de luminosidad y de degradado, capa de referencia.
- ✅ Objetos inteligentes reales (el contenido original se conserva; filtros inteligentes editables; reemplazar contenido).

### Retoque y selección
- ✅ Pincel corrector, puntual, tampón, parche, movimiento con detección de contenido, sobreexponer/subexponer/esponja, desenfocar/enfocar/dedo, pinceles personalizados, dureza, flujo, espaciado, estabilizador, presión e inclinación del lápiz.
- ✅ Separación de frecuencias (textura y color en capas separadas).
- ✅ Marcos, lazos, varita, selección rápida, gama de colores, luminosidad, cielo, sujeto; sumar/restar/intersecar, invertir, calar, expandir, contraer, borde, «Seleccionar y aplicar máscara».
- 🟡 Selección de cabello: «Seleccionar y aplicar máscara» con refinado de bordes y el modelo de quitar fondo; no es una segmentación profesional de cabello pelo a pelo.

### Dibujo y pixel art
- ✅ Botones fijos en la barra de opciones (como Photoshop): **presión = tamaño** (desactivado = grosor fijo), **presión = opacidad** y **simetría** (vertical, horizontal, doble, radial, mandala), también en el modo dibujo.
- ✅ **Animación de pixel art**: fotogramas (cada uno en su capa), duplicar, mover, papel cebolla, velocidad en fps, reproducir, exportar GIF animado y tira de sprites ampliados y nítidos; los fotogramas se deshacen con el historial y se guardan en el proyecto.
- ✅ **Pixel art**: Archivo › Nuevo pixel art (16–128 px, 7 paletas propias y «Mis colores»), **pincel de píxeles** (píxel perfecto sin escalones dobles, línea, rectángulo y elipse con o sin relleno, tramado, borrar, simetría, Alt = cuentagotas), barra de paleta sobre el lienzo, zoom entero y **exportación ampliada nítida** (×1 a ×32, sin suavizar).

### Creative Studio (espacios de trabajo)
- ✅ Pantalla «¿Qué quieres crear hoy?» con Fotografía, Ilustración, Animación 2D, Pixel art y Diseño de videojuegos; cada espacio filtra la barra de herramientas y da formas rápidas de empezar. Especificación completa por módulos, con requisitos y pruebas de aceptación, en `docs/ESTUDIO.md`.
- ✅ Animación: reproducir en bucle, ida y vuelta, al revés, una vez o solo una animación con nombre; probador a tamaño real sobre fondos.
- ✅ Juegos: pivote y cajas de colisión por fotograma (en el JSON de la hoja) e interfaz del juego (botones con 4 estados, barras de vida, paneles, corazones).
- ✅ Audio en la animación, cámara 2D, autotiles y esqueleto 2D (huesos, mallas, cinemática inversa).
- ⬜ Pendiente (ver `docs/ESTUDIO.md`): nube y colaboración.

### Videojuegos y animación
- ✅ **Generador de texturas** repetibles (12 tipos: ladrillo, piedra, baldosas, madera, hierba, tierra, hormigón, asfalto, metal, tejas, agua, mármol), realista o pixel art, comprobado que no hay costuras; «Hacer repetible» para cualquier foto; vista en mosaico; **mapas normal/relieve/rugosidad/oclusión** (OpenGL o DirectX) en ZIP.
- ✅ **Animación 2D** para cualquier documento: barra de animación, papel cebolla (anterior, 2 anteriores, anterior y siguiente, en color), duración por fotograma (×2, ×3…), fps, **interpolar movimiento** (mover, girar, escalar, desvanecer, con suavizado, rebote o impulso; ida y vuelta) y exportación GIF, vídeo, secuencia PNG y hoja de sprites + JSON.
- ✅ Herramientas de juego: cortar hoja de sprites en fotogramas, atlas de sprites + JSON, contorno de 1 píxel, cambiar colores del sprite (variantes), potencia de 2, cuadrícula de tiles, paletas .gpl/.pal/.hex, sombrear con la paleta, tramas 25/50/75 %, GIF animado como fotogramas editables.
- ✅ **Texturas propias**: nueva textura repetible en la que pincel y herramienta de píxeles envuelven por los bordes; **10 detalles** (musgo, grietas, suciedad, óxido, humedad, hollín, arañazos, pintura desconchada, nieve, polvo) que se adaptan a la imagen (musgo y suciedad en juntas, nieve en bordes de arriba), repetibles, en capa aparte, realistas o pixel art sin semitransparencias.
- ✅ **Animación**: 12 animaciones rápidas (rebotar con aplastamiento, flotar, latido, respirar, temblor, girar, moneda, balanceo, parpadeo, aparecer/desaparecer, aparecer con rebote); interpolar con estirar/aplastar y punto de giro; nombres de animación (etiquetas); invertir fotogramas; JSON de la hoja compatible con Aseprite (frameTags, sourceSize…).
- ✅ **Pixel art**: ajustar a la paleta (sin tramado, tramado regular, difusión), rampas de color con cambio de tono, ampliar nítido o Scale2x, degradado tramado.
- ✅ **Editor de mapas de tiles** (capas, pintar, borrar, rellenar, rectángulo, cuentagotas, bloques de varios tiles, deshacer; se guarda en el proyecto; exporta Tiled .tmj, CSV y PNG, o crea la imagen) e **iconos en todos los tamaños** (Android con capa de primer plano, Google Play, iOS, web, .ico, Steam, itch.io).
- ⚠️ Sin probar en un móvil real: el editor de mapas se ha comprobado con un Pixel 7 simulado (cabe y se pinta con el dedo).

### Funciones que otras apps cobran (aquí gratis)
- ✅ Efectos: glitch, destellos de luz, bokeh, toque de color, película antigua, doble exposición.
- ✅ Retrato: blanquear dientes, iluminar ojos, quitar ojeras (además de suavizar piel, ya existente).
- ✅ Copiar y pegar ajustes entre fotos (también en todas las abiertas a la vez).
- ✅ Crear pegatina (borde blanco, sombra, 512 × 512 en WebP para WhatsApp y Telegram).
- ✅ Tamaño para todas las redes de una vez (15 formatos; llenar con punto importante, encajar con fondo difuminado o de color; ZIP o documentos).
- ✅ Carrusel panorámico para Instagram (sin saltos entre fotos), antes y después (al lado, encima, partido o GIF con cortinilla).
- ✅ Foto en movimiento: lo seleccionado (agua, nubes, humo) fluye en bucle; se exporta como GIF o vídeo.
- ✅ Rotar pixel art sin píxeles sueltos ni colores nuevos (como RotSprite).
- 🔧 Arreglos encontrados con las pruebas al azar: el modo «Disolver» cambiaba de punteado al redibujar una zona; una mesa de trabajo muy lejana podía agrandar el lienzo hasta colgar el navegador (ahora hay límite); el pincel en texturas repetibles fallaba si el trazo empezaba muy fuera del lienzo.

### Texto y diseño
- ✅ Texto editable (fuentes del sistema y de la biblioteca, estilos mezclados en un mismo párrafo, interletraje, interlineado, alineación, texto en trazado, deformado), formas vectoriales, estilos de capa (sombra, sombra larga, resplandor, trazo, bisel, superposiciones), plantillas, marcas de agua, marcos, collage.

### RAW y color
- ✅ RAW: DNG (completo), Canon CR2, Nikon NEF, Sony ARW (con pruebas por fabricante). 🟡 No es soporte universal de RAW: otros modelos/variantes pueden abrir solo la vista previa (se avisa).
- ✅ Perfiles ICC: un PSD en Adobe RGB/Display P3 se convierte a sRGB (comparado con LittleCMS: diferencia máx. 1/255); al guardar, PSD/PNG/JPG declaran sRGB.
- ✅ EXIF: se lee al abrir y **se puede conservar al exportar en JPG** (orientación corregida; GPS fuera salvo que se pida). Comprobado con PIL.
- ✅ Histograma, avisos de luces quemadas y sombras empastadas, prueba de impresión CMYK.
- 🟡 **16 bits — etapa 1 hecha: revelado RAW de alta precisión.** Al abrir un RAW (DNG, CR2, NEF, ARW) se guarda la imagen lineal en 16 bits (codificación perceptiva, 2 pasos de margen sobre el blanco). «Filtro › Revelado RAW (16 bits)» la revela de nuevo en coma flotante (exposición, luces, sombras, contraste, temperatura, matiz, saturación) y solo al final pasa a 8 bits con tramado. Medido: aclarar +4 EV una foto muy oscura da 148 tonos distintos y saltos de 2 niveles, frente a 40 tonos y saltos de 4–5 (bandas) con el revelado de 8 bits; «Luces −100» recupera todo lo quemado tras +2 EV. Exporta TIFF de 16 bits por canal real (verificado con PIL).
  - Límites: la versión de 16 bits vive solo mientras el documento está abierto (no se guarda en el proyecto) y deja de valer si se recorta o cambia el tamaño; con poca memoria (móviles de 2–4 GB y fotos muy grandes) no se guarda. Las capas, filtros y la exportación normal siguen a 8 bits.
  - Siguientes etapas: guardar la versión de 16 bits en el proyecto; capas de ajuste calculadas en 16 bits sobre la capa RAW; exportar PNG de 16 bits.

### Proyectos y guardado
- ✅ Formato propio `.edp` (capas, máscaras, ajustes, textos, formas, estilos, objetos inteligentes).
- ✅ Mis proyectos: carpetas, buscar, duplicar, renombrar, versiones anteriores, copia de seguridad en ZIP, miniaturas, fechas.
- ✅ Autoguardado y recuperación tras cierre inesperado; detección de «se cerró de golpe».
- ✅ Pasar proyectos del móvil a la tableta (dentro de un PNG, por Quick Share/Drive/correo) y recibirlos con «Compartir».
- 🟡 PSD: lectura y escritura con capas, máscaras, textos, estilos, guías, trazados y canales; no se promete compatibilidad total con todas las funciones de Photoshop.

### Exportación
- ✅ JPG, PNG, WebP, TIFF, BMP, TGA, ICO, GIF animado, WebM, PDF, SVG, PSD; calidad, escala, peso máximo, varios tamaños, por mesa de trabajo, capas a archivos, lotes, redes sociales.
- ✅ No se reduce la resolución sin avisar (salvo el límite de Safari en iPhone/iPad, ≈16,7 MP, que avisa).

### Interfaz móvil y tableta
- ✅ Diseños propios para móvil (≤700 px), tableta vertical/pantalla dividida (≤900 px) y escritorio/tableta horizontal; plegables; reencuadre al girar o plegar.
- ✅ Gestos (pellizcar, girar, 2/3 dedos deshacer/rehacer y mantenerlos, 4 dedos interfaz), rechazo de palma, lápiz con presión e inclinación, botón rápido (tecla en pantalla y menú circular), atajos configurables, reglas, guías, cuadrícula, ajuste magnético.
- ✅ Corregido este ciclo: en iPhone el lienzo no respondía al dedo (umbral de palma).

### Ayuda al usuario
- ✅ **Tutorial «cómo se hace cada cosa»** (Ayuda › Tutorial, o F1): 46 guías paso a paso en 8 temas, con buscador y botón «Probar ahora» que lleva a la herramienta, el menú o el panel. Los nombres de menús y herramientas se rellenan con las etiquetas reales de cada idioma, así siempre coinciden con la pantalla. Traducido a los 11 idiomas (comprobado guía por guía en los 9 primeros).
- ✅ Guía de bienvenida, guía de gestos para móvil y tableta, guía rápida, buscador de funciones y nombre visible de cada botón al mantenerlo pulsado.

### Seguridad y privacidad
- ✅ Todo se procesa en el dispositivo; ninguna foto se sube. Sin claves ni credenciales en el código.
- ✅ Archivos dañados o maliciosos: se rechazan con un mensaje claro (pruebas con JPG corrupto, vacío, PSD cortado, proyecto dañado, PNG con proyecto roto).
- ✅ Informe de errores local (Ayuda › Informe de errores) sin datos de imágenes.

### Idiomas
- ✅ 11 idiomas: español, inglés, francés, portugués (Brasil), italiano, alemán, ruso, chino simplificado, japonés y, desde el 30-11-2026, **coreano** y **neerlandés** (los 4287 textos, con terminología de editores de imagen; comprobado automáticamente que no falta ninguno y que las partes variables {0} coinciden).
- 🟡 Coreano y neerlandés: traducción completa y rastreo visual en el móvil hecho (526 ventanas en cada idioma, sin textos cortados ni sin traducir); falta la revisión de un hablante nativo.
- 🔧 Corregido: 46 textos cortos (Color, Normal, Original, Radial…) salían en español en coreano y neerlandés; «Ui-schil» → «Uienschil» (neerlandés); en portugués «Sujeto» se había traducido como «tema» en vez de «assunto».
- 🔧 Corregido: el aviso de fuentes que faltan mostraba «T:» delante en todos los idiomas.
- ✅ Portugués adaptado a Brasil (pt-BR: «arquivo», «tela», «salvar», «câmera», trato de «você»).
- ❌ Árabe (requiere diseño de derecha a izquierda) e hindi: no incluidos en esta versión.

## 3. Pruebas ejecutadas

- **Resultado de la última pasada completa (26-11-2026):** de 221 pruebas, 15 fallaron en la primera vuelta. Revisadas una a una:
  - 10 eran pruebas antiguas que esperaban comportamientos que cambiamos a propósito (Ctrl+S ahora guarda en «Mis proyectos»; el rectángulo redondeado pasó a ser una opción de esquinas; el umbral de palma de 48 px que rompía el iPhone; 33 looks en lugar de 8). Se actualizaron las pruebas, no la app.
  - 1 era una prueba que no esperaba a que terminase un filtro en segundo plano.
  - 1 era un guion de depuración que no debía estar en la lista.
  - 1 prueba con un error de programación propio (corregido).
  - **1 fallo real de la app:** en el panel Ajustes el deslizador de intensidad de los looks (con el botón ↺ nuevo) se salía del panel y provocaba desplazamiento lateral. Corregido: los deslizadores se encogen si no caben.
  - Tras las correcciones, todas las pruebas afectadas pasan.
- **Pinceles y fluidez (30-11-2026)**, medido en un móvil modesto simulado (procesador ×4 más lento) con una imagen de 3000 × 2000:
  - Los pinceles con textura y «variación» (nubes, tiza con textura, esponja, hojas) creaban una punta nueva por cada pincelada (una por ángulo al azar): tirones y mucha memoria. Ahora la punta se prepara una vez y se gira al pintar: de 2 a 4 veces menos por movimiento y 2 puntas guardadas por trazo en vez de decenas (t269).
  - Cambiar de pincel rehacía la barra de opciones y el panel de pinceles enteros y guardaba los ajustes 12 veces: ahora se ponen los valores de una vez (de 60–140 ms a unos 30 ms en el móvil); la barra solo se rehace si cambia la punta.
  - La barra de opciones, cuando no cabe, pasaba los controles a «Más» de uno en uno midiendo todo cada vez; ahora se mide una vez.
  - Estudio de sonido: con 10 minutos de sonido, elegir un trozo arrastrando tardaba 64 ms por movimiento (258 en el móvil); ahora la onda se guarda como imagen: 0,1 ms (t268).
  - Entrar en «Marionetas» o «Transformar» con una imagen de 3000 × 2000 (móvil simulado, procesador ×4 más lento): de 917 ms a 111 ms y de unos 590 ms a 173 ms (30-11-2026). Antes, al entrar se recombinaba la imagen entera aunque todavía no se hubiera movido nada.
- **Mapas grandes (29-11-2026)**: el editor de mapas repintaba el mapa entero a cada movimiento del puntero: 58 ms con 100 × 100 casillas y 276 ms con 200 × 200 (en el móvil, unas 4 veces más). Ahora la vista previa va en una capa aparte y al pintar solo se repintan las casillas tocadas: 0,1 ms al mover y menos de 1 ms al pintar, con el mismo resultado píxel a píxel (t267).
- **Idiomas largos y una animación hecha con el dedo (29-11-2026)**: las 520 funciones en un Pixel 7 con la interfaz en alemán y en ruso: ninguna se sale. Una animación dibujada solo con el dedo (tarjeta, pincel, «+», reproducir, GIF) funcionó, pero se corrigió: el espacio Animación empezaba con «Mover» (el primer trazo movía la capa), el papel cebolla venía apagado, las miniaturas de los fotogramas salían vacías en imágenes de más de 1 megapíxel y el botón de reproducir no pasaba a «Detener» mientras sonaba (en las dos barras).
- **Revisión en el móvil y en otros idiomas (29-11-2026)**:
  - Móvil (Pixel 7 simulado): se abrieron las 520 funciones de los menús. Fallos corregidos: los botones de las ventanas medían 25 px de alto con el dedo (ahora 44 px, y los controles de dentro 36 px); las filas con dos deslizadores de las partículas se salían 8 px; el desplegable de los huesos se salía por la derecha; en el estudio de sonido «Aplicar» caía en otra línea; el editor de mapas abría con casillas de 16 px (ahora de al menos 30 px, y con dos dedos se mueve el mapa y se acerca sin pintar); en la cámara 2D, con los dos encuadres centrados, tocar el pequeño cogía el grande (que no se puede mover).
  - Inglés: se abrieron 452 funciones buscando textos en español. Corregidos: tres nombres de funciones en el editor de atajos (y su buscador ya busca también en el idioma de la interfaz; los nombres de las teclas solo salen en español con la interfaz en español), «Duración» del generador de efectos, «Automática» del rendimiento, el resumen del calco («1 colores» en español también estaba mal) y todos los textos nuevos.
  - Fechas y números en el idioma de la interfaz (antes, en el del navegador o siempre en español, como en «Recuperar trabajo»).
  - PSD (encontrado por las pruebas al azar y comprobado con los 23 tipos de capa de ajuste): los marcos perdían su forma al guardar (faltaba la máscara vectorial del grupo); 9 ajustes que Photoshop no tiene (gradación de color, mapa de degradado, filtro de fotografía, sombras/iluminaciones, consulta de colores, duotono, mapa de bits, tonificación HDR y variaciones) se perdían y ahora se guardan como píxeles con el efecto y su máscara, y sobre zonas transparentes, junto con lo de debajo (que queda oculto), para que se vea exactamente igual; «Desaturar» daba otro gris y ahora se guarda como mezclador de canales monocromo. Resultado: los 23 tipos se ven igual al volver a abrir el PSD.
  - Trabajo que no se pierde: en los editores de huesos, mapas y cámara, Esc o «Cancelar» con cambios preguntan antes de cerrar; con dos ventanas abiertas, Esc solo cierra la de arriba (antes podía cerrar las dos).
- **Prueba de uso completa por áreas (28-11-2026)**, haciendo lo que haría un usuario (tarjetas, ratón, menús) y mirando cada resultado. Fallos encontrados y corregidos (prueba t260 y t186):
  - Fotografía: el fondo difuminado de «Tamaño para todas las redes» se oscurecía en los bordes.
  - Ilustración: los puntos de fuga de la perspectiva salían fuera de la pantalla y no se podían arrastrar; el temblor del inicio del trazo a veces elegía la línea de fuga equivocada.
  - Animación: las partículas aplicadas sobre el dibujo solo cubrían un cuadrado de 256 px en el centro; la barra de animación tapaba la parte de abajo de la imagen.
  - Videojuegos: un trazo rápido en el editor de mapas saltaba casillas; el mapa se abría a ×1 en un tercio del espacio; «Mis ajustes» cortaba su texto.
  - Accesibilidad: los deslizadores de muchas ventanas no tenían nombre para lectores de pantalla (arreglado para todas las ventanas a la vez).
  - Pixel art y Audio: sin fallos.
- **Fallo del proceso de publicación corregido:** compilar dos veces seguidas borraba las partes de la versión publicada (lo que provocaba el «Algo ha fallado» en pestañas abiertas). Ahora siempre se conservan las de la versión del último commit.
- Batería automática: 228 pruebas (`t1`–`t228`) con navegador real (Chromium), incluidas emulaciones de iPhone, Pixel, iPad, Galaxy Tab y plegables.
- «Prueba del mono»: miles de acciones al azar (escritorio y táctil) comprobando que la vista coincide con la imagen, que no hay errores y que guardar/abrir (proyecto y PSD) conserva la imagen.
- Rastreo de traducciones de toda la interfaz.
- Fotos de 12, 24 y 48 megapíxeles (abrir, pintar, filtrar, ajustes, deshacer, guardar, exportar).
- Validación externa: PSD con un validador de la especificación, perfiles de color con LittleCMS, EXIF y PNG con PIL.

**No se ha podido probar aquí** (requiere dispositivo o cuentas reales): dispositivos Android/iPhone físicos (solo emulación), motor de Safari (solo se simulan sus carencias), recepción con «Compartir» de Android (requiere la app instalada en https), compras y anuncios.

## 4. Estado de la misión «Google Play» (30-11-2026)

Leyenda de la misión: **Terminado y probado** · **Terminado, pendiente de pruebas** (no se puede probar aquí) · **Parcial** · **No implementado** · **No viable**.

| Área | Estado | Notas |
|---|---|---|
| Editor de fotos, capas, ajustes, retoque, selección, texto, formatos (§2) | Terminado y probado | Con las limitaciones 🟡 de §2 (RAW no universal, PSD sin compatibilidad total, 16 bits etapa 1). |
| Ilustración, pixel art, animación 2D, huesos y mallas, videojuegos (§2) | Terminado y probado | Exportación a Godot validada con un lector propio, no con Godot real. |
| Proyecto Android (Capacitor 8, API 36) | Terminado y probado en emulador | Compila en GitHub Actions; instalado y abierto en un emulador de Android 14 sin cierres (pantalla de inicio, Atrás, anuncio de prueba). Falta un móvil físico. Ver `docs/ANDROID.md`. |
| Guardar archivos en Android (plugin propio) | Terminado, pendiente de pruebas | Compila; lógica probada con el plugin simulado (t271); falta guardar de verdad en un móvil. |
| Photocap Pro (Google Play Billing) | Terminado, pendiente de pruebas | Lógica probada con Play simulado y firmas RSA reales (t270); falta la compra real en una pista de prueba. |
| Anuncios AdMob + consentimiento | Terminado y probado con anuncios de prueba | Reglas probadas con AdMob simulado (t270) y el anuncio de prueba real visto en el emulador; faltan los identificadores reales. |
| Copia de recuperación de documentos grandes | Terminado y probado | Antes se saltaba sin avisar por encima de 120 M píxeles × capas (t272). |
| Política de privacidad (es/en) y seguridad de los datos | Terminado | Falta el correo de contacto del propietario. |
| Coreano y neerlandés | Parcial | Traducidos y validados automáticamente; falta revisión nativa. |
| IA en la nube | No implementado (a propósito) | Toda la IA es local: sin costes por uso que comprometan el pago único. |

## 5. Plan priorizado (siguientes fases)

1. **Instalar el APK de prueba** (GitHub › Actions › Artifacts) en un móvil y una tableta reales y probar: abrir/guardar, gestos, micrófono; compra en una pista de prueba interna.
- 🔧 Encontrado en el emulador y corregido: con el selector de idioma abierto, Atrás minimizaba la app; y si Google Play tardaba en responder (o no había Play Store), no salían ni el anuncio ni «Quitar anuncios».
2. Revisión nativa de coreano y neerlandés; capturas de la ficha en esos idiomas.
3. **16 bits por canal**: guardarlo en el proyecto, ajustes en 16 bits y PNG de 16 bits.

## 6. Estrategia para Google Play (decidida)

- **Capacitor** (licencia MIT): reutiliza todo el código web y añade AdMob, Google Play Billing y el guardado de archivos del sistema. TWA descartada (sin AdMob nativo ni Billing sencillo). Detalle y pasos en `docs/ANDROID.md`; modelo de negocio en `docs/MONETIZACION.md`.
- Coste de servicios: **0 €** (sin servidores; la IA es local). La cuota de Play Console la paga el propietario.

## 7. Revisión completa de funciones, atajos y botones (01-12-2026)

Todo automatizado (navegador sin pantalla), en ordenador (1366×768) y en móvil (Pixel 7 y 412×900 con el dedo):

| Qué | Cuánto | Resultado |
|---|---|---|
| Funciones de la app ejecutadas de verdad (aceptando su ventana) y deshechas | 572, también con texto, máscara y objeto inteligente activos | Sin errores; deshacer devuelve la imagen exacta |
| Atajos de teclado y letras de herramientas | 129 + 58 | Todos lanzan su función; escribiendo en un campo no salta ninguno |
| Herramientas con ratón y con el dedo | 72 + 72 | Sin errores; deshacer exacto |
| Botones visibles pulsados (barras, opciones de cada herramienta, todas las pestañas) | 784 ordenador, 645 móvil | Sin errores; todos con nombre |
| Ventanas que caben en la pantalla | 525 | Sin problemas |
| 40 acciones al azar, deshacer y rehacer todo | 4 semillas, una en un móvil de 2 GB | Imagen idéntica en cada paso |
| Contraste de los textos (WCAG 4,5:1) | 3 temas | Todo cumple |

**Fallos encontrados y corregidos en esta revisión**: el texto (o la forma) se quedaba convertido en píxeles sin poder deshacerlo si la operación se cancelaba (transformar con una selección fuera del texto, Ctrl+T y Esc, pincel y luego pellizcar, títere, Licuar, Mover sin desplazar); distorsionar/perspectiva/sesgar/deformar sin mover nada emborronaba la imagen y dejaba un paso; error al cerrar el último documento con algunas herramientas; error de la IA al tocar dos veces seguidas; atajos con signos (Mayús+Ctrl+; y «/» en teclado español); botones sin nombre; poco contraste en los temas claro y medio; controles demasiado pequeños para el dedo; la barra superior no cabía en móviles de 360-412 px.

**Fluidez** (móvil medio simulado: procesador 4 veces más lento, foto de 12 MP): arranque 1,2 s; abrir la foto 0,8 s; pincel 50 fotogramas/s; mover y ampliar con dos dedos 56 fotogramas/s; el primer trazo ya no se para (0,19 s, antes 0,43 s); abrir la ventana de un filtro (Niveles, Tono/saturación, Desenfoque…) 0,09-0,14 s (antes 0,6-0,7 s, y 2 s al principio): la imagen se manda al hilo de fondo como instantánea y los píxeles se leen allí, sin copiarlos; el histograma sale de una muestra de 1 MP. Aplicar el desenfoque a 12 MP: ≈1,9 s calculando en el hilo de fondo (la pantalla no se para). «Quitar fondo» en 12 MP: la app se paraba ≈4 s, ahora ≈1,7 s (el borde de la máscara se calcula a resolución intermedia y se endurece con un filtro de la tarjeta gráfica; mismo resultado: como mucho 27/255 de diferencia en algunos píxeles del borde); «Sujeto»: de ≈3,8 s a ≈2 s; bote de pintura y varita mágica: ≈15-35 % menos (solo se recorre la zona rellenada y se pinta en la capa sin copiarla), con resultado idéntico. «Mejorar la foto»: de 3,2 s (1,8 s con la app parada) a 1,4 s (0,4 s parada), con el mismo resultado: tono, color e intensidad en una sola pasada. Guardar en Mis proyectos: la miniatura usa la imagen que ya tiene la vista (de ≈0,7 s a ≈0,45 s). Queda: soltar un trazo largo tarda ≈0,5 s en esa simulación (es el trabajo de mezclar la zona pintada).

**Pendiente**: nada de esto se ha probado en un móvil físico.
