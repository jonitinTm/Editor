# Photocap

Photocap: editor de imágenes por capas que funciona en el navegador, con la interfaz en español.
**Todo ocurre en tu equipo**: las imágenes no se suben a ningún servidor y funciona sin conexión a internet.
(Las herramientas de IA descargan su modelo la primera vez que se usan; después también funcionan sin conexión.)

## Abrirlo en la web

**https://jonitintm.github.io/Editor/** — se abre directamente en el navegador, sin descargar nada.
Aunque esté en la web, todo sigue ocurriendo en tu equipo: las imágenes no se envían a ningún sitio.
Tras la primera visita funciona también sin conexión, y en Chrome o Edge se puede instalar como aplicación
(icono «Instalar» en la barra de direcciones).

> La página la publica GitHub Pages desde la raíz de la rama principal (`index.html`). Si no apareciera, revisa en
> GitHub *Settings › Pages* que la fuente sea «Deploy from a branch», rama `claude/nice-galileo-6pmws2`, carpeta `/ (root)`.

## Abrirlo desde un archivo en Windows

1. En GitHub, entra en el repositorio, elige la rama `claude/nice-galileo-6pmws2` y pulsa **Code › Download ZIP**.
2. Descomprime el ZIP (clic derecho › *Extraer todo…*).
3. Entra en la carpeta `app` y haz **doble clic en `Editor.html`**. Se abre en tu navegador.
   - Funciona mejor en **Google Chrome** o **Microsoft Edge** recientes.

Ese único archivo `Editor.html` contiene el programa entero: puedes copiarlo a donde quieras.

## Qué puede hacer (primera fase)

| Área | Funciones |
|---|---|
| Documento | Nuevo (tamaños predefinidos), abrir PNG/JPG/WebP/GIF/PSD desde archivo, arrastrando o pegando (Ctrl+V); varias pestañas; zoom, desplazamiento, reglas y guías |
| Capas | Crear, duplicar, borrar, renombrar (doble clic), reordenar arrastrando, grupos, opacidad, visibilidad, bloqueo, 17 modos de fusión, máscaras de capa, combinar, acoplar |
| Herramientas | Mover, marco rectangular/elíptico, lazo, varita mágica, recortar, pincel, lápiz, borrador, bote de pintura, degradado, cuentagotas, texto (editable), formas, tampón de clonar, mano, zoom y transformación libre (escalar, girar, voltear) |
| Ajustes y filtros | Brillo/contraste, niveles, curvas, tono/saturación, blanco y negro, desaturar, invertir, desenfoque gaussiano, máscara de enfoque, enfocar, añadir ruido (con vista previa) |
| Historial | Deshacer/rehacer y panel con todos los pasos |
| Guardar | Exportar a PNG, JPG, WebP y PSD; proyecto `.edp` que conserva todo (capas, máscaras, textos, formas, ajustes, estilos y guías) |

## Fase 2 (en marcha)

Ya disponible:

- **Capas de ajuste** (no destructivas): brillo/contraste, niveles, curvas, tono/saturación, blanco y negro, desaturar e
  invertir. Se crean desde *Capa › Nueva capa de ajuste* o con el botón ◐ del panel de capas, se editan en *Propiedades*
  y llevan máscara propia.
- **Estilos de capa**: sombra paralela, trazo exterior y resplandor exterior (botón *fx* del panel de capas).
- **PSD y PSB**: abrir y guardar archivos de Photoshop. Comprobado contra 126 archivos reales de Photoshop.
  - *Al abrir*: capas, grupos (también en modo «Pasar»), máscaras de píxeles y vectoriales, máscaras de recorte,
    opacidad y modos de fusión; documentos RGB, grises y CMYK (convertido a RGB) de 8, 16 y 32 bits; formas;
    **texto editable** (se ve como en Photoshop hasta que lo cambias); **objetos inteligentes** con su contenido;
    efectos (sombra paralela e interior, resplandor exterior e interior, trazo, superposición de color y de degradado)
    y ajustes (brillo/contraste, niveles, curvas, tono/saturación, exposición, intensidad, equilibrio de color,
    blanco y negro, mezclador de canales, posterizar, umbral, invertir).
  - *Al guardar*: todo lo anterior salvo que se guardan como píxeles el texto creado o editado en Photocap, los objetos
    inteligentes y las formas con trazo. El texto de Photoshop que no hayas editado se devuelve intacto.
  - Sin soporte todavía: biselado, satinado y motivos; filtro de fotografía, mapa de degradado, corrección selectiva
    y consulta de colores; modos Lab e indexado.
- **Ajustes y estilos nuevos** en el propio editor: exposición, intensidad, equilibrio de color, mezclador de canales,
  posterizar, umbral y blanco y negro por familias de color; sombra y resplandor interiores y superposición de color
  y de degradado.
- **Pluma y trazados**: la pluma (`P`) dibuja curvas Bézier y crea una capa de forma vectorial; la selección directa
  (`A`) mueve sus puntos y tiradores; *Seleccionar › Trazado a selección* (`Ctrl+Intro`) la convierte en selección.
  Los trazados cerrados se guardan en PSD como formas vectoriales.
- **Filtros avanzados** (menú *Filtro*): desenfoque de movimiento y radial; molinete, encoger, esferizar y onda;
  hallar bordes y relieve; mosaico; mediana; paso alto, desplazamiento, máximo y mínimo.
- **Herramientas de retoque**: lazo poligonal, desenfocar, enfocar, dedo, sobreexponer y subexponer.
- **Animación**: *Ventana › Línea de tiempo*. Cada cuadro recuerda qué capas se ven; se reproduce en el editor y se
  exporta como **GIF animado**. Los GIF animados se abren con una capa y un cuadro por fotograma.
- **RAW de cámara**: DNG, Canon CR2, Sony ARW y Nikon NEF se revelan desde los datos del sensor (ver más abajo); de
  los demás (CR3, ORF, RW2, RAF…) se abre la vista previa JPEG que la cámara guarda dentro del archivo.
- **Interfaz**: selector de color propio, paneles *Color* y *Muestras*, paneles agrupados en pestañas, menú *Ventana*,
  menú contextual en las capas, teclas numéricas para la opacidad, `Tab` para ocultar paneles y `F` para pantalla completa.
- **Retoque profesional**: pincel corrector puntual (`J`: pinta sobre la imperfección y desaparece), pincel corrector
  (`Mayús+J`, con origen elegido con Alt+clic) y *Edición › Rellenar según contenido* (`Mayús+Retroceso`).
- **Máscara rápida** (`Q`): la selección se ve como una capa roja y se edita con cualquier herramienta de pintura.
- **Motor de pincel**: suavizado del trazo, espaciado y Alt para tomar color mientras se pinta.
- **Bloquear transparencia** (panel Capas): solo se pinta donde ya hay píxeles; se conserva en proyecto y en PSD.
- **Transformación avanzada**: *Edición › Transformar › Distorsionar / Perspectiva*, o Ctrl+arrastrar una esquina en la
  transformación libre.
- **Filtro › Licuar** (`Mayús+Ctrl+X`): deformar, reconstruir, suavizar, molinete, inflar y desinflar.
- **Paneles Navegador, Histograma e Información** (pestañas junto a Propiedades e Historial).
- **Texto avanzado**: texto de párrafo (arrastra una caja con la herramienta Texto y las líneas se ajustan solas),
  interletraje, interlineado, subrayado, tachado y mayúsculas.
- **Archivo**: *Imagen › Duplicar*, *Archivo › Exportar capas a archivos* (ZIP con un PNG por capa) y cambio de tamaño
  al exportar.
- **Punta del pincel**: ángulo, redondez y dispersión (para pinceles caligráficos o de textura).
- **Degradados**: editor con varias paradas de color y opacidad, predefinidos, y tipos lineal, radial, angular,
  reflejado y diamante.
- **Canales alfa**: *Selección › Guardar / Cargar selección* y panel *Canales* (junto a Capas).
- **Filtros inteligentes**: los filtros y ajustes aplicados a un objeto inteligente quedan como filtros inteligentes,
  que se pueden ocultar, editar o eliminar después desde *Propiedades* (también después de escalar o girar el objeto).
- **Motivos**: *Edición › Definir motivo* (de la selección o la imagen), *Rellenar…* con motivo (con escala) y el bote de
  pintura con motivo; incluye varios motivos de serie.
- **Panel Capas**: búsqueda por nombre y etiquetas de color (clic derecho; también se leen y guardan en PSD).
- **Historial**: instantáneas para volver a un estado guardado.
- **Selección rápida** (`W`): pinta sobre lo que quieres seleccionar y la selección se ajusta sola a los bordes
  (Alt para restar). **Seleccionar y aplicar máscara** (`Alt+Ctrl+R`): suavizar, calar, contraste y desplazar borde con
  vista previa sobre rojo, negro, blanco o transparente; salida a selección, máscara o capa nueva.
- **Ajuste magnético y guías inteligentes**: al mover capas, selecciones o el recorte se enganchan a los bordes y el
  centro del lienzo, a las guías y a otras capas (Ctrl mientras arrastras lo desactiva; *Vista › Ajustar*).
- **Fluidez**: deshacer, empezar a pintar y mover capas son mucho más rápidos en documentos grandes; los diálogos con
  vista previa se colocan a un lado sin oscurecer la imagen.
- **Girar vista** (`R`): gira el lienzo en pantalla para dibujar cómodo, sin cambiar la imagen (Esc la endereza).
- **Formas**: además de rectángulo, redondeado, elipse y línea: polígono, estrella, flecha y corazón.
- **Acciones** (panel junto a Capas): graba filtros, ajustes, tamaños, giros y operaciones de capa y repítelos con un
  clic. Incluye tres acciones de serie. *Archivo › Automatizar › Lote* aplica una acción a muchas imágenes y las
  descarga en un ZIP.
- **Filtro › Revelado (tipo Camera Raw)** (`Mayús+Ctrl+A`): temperatura, matiz, exposición, contraste, iluminaciones,
  sombras, blancos, negros, claridad, neblina, intensidad, saturación, viñeta, enfoque y reducción de ruido.
  También *Imagen › Ajustes › Sombras/Iluminaciones* y *Filtro › Ruido › Reducir ruido*.
- **Uso más ágil**: los filtros pesados calculan la vista previa en segundo plano (la ventana no se congela);
  clic derecho en el lienzo abre un menú con lo útil en ese momento; Alt + clic derecho y arrastrar cambia tamaño y
  dureza del pincel; mantener la letra de una herramienta la activa solo mientras la mantienes; Ctrl + arrastrar
  mueve la capa desde casi cualquier herramienta.
- **Recuperación automática**: el trabajo se copia cada pocos segundos en el propio navegador; si cierras la pestaña
  por accidente, al volver aparece «Recuperar» en la pantalla de inicio.
- **Más ajustes y edición**: tono, contraste y color automáticos; mapa de degradado y filtro de fotografía;
  *Edición › Contornear*; *Selección › Gama de colores*; botones de alinear en la herramienta Mover; cuadrícula (`Ctrl+'`).
- **Capas de relleno** (*Capa › Nueva capa de relleno*): color sólido, degradado o motivo, no destructivas y editables
  en *Propiedades*. Si hay una selección, se usa como máscara. Se guardan en PSD como rellenos editables (color y degradado).
- **Modos de fusión en capas de ajuste y de relleno** (Multiplicar, Trama, Color…), igual que en Photoshop.
- **Pegar en el mismo sitio** (`Mayús+Ctrl+V`) y **Pegar dentro de la selección** (`Alt+Mayús+Ctrl+V`, crea la capa con
  máscara). `Ctrl+V` normal pega en el centro de lo que estás viendo.
- **Preferencias** (`Ctrl+K`, en *Edición*): tema oscuro, gris medio o claro; tamaño de la interfaz; pasos de historial;
  distancia de ajuste de las guías; copia de recuperación automática.
- **Deformar** (*Edición › Transformar › Deformar*, o el modo «Deformar» con `Ctrl+T`): malla de 4×4 puntos como en
  Photoshop; arrastra los puntos, sus tiradores o directamente la imagen. Estilos predefinidos: arco, abultamiento,
  bandera, onda, pez, ascender, inflar, comprimir y giro, con su curvatura.
- **Lazo magnético** (grupo del lazo, `L`): haz clic en el borde y mueve el ratón; el contorno se pega solo a los
  bordes. Clic fija un punto, Alt+clic hace un tramo recto, Retroceso quita el último punto, Intro o doble clic cierra.
  Opciones de anchura, contraste y frecuencia, como en Photoshop.
- **Seleccionar sujeto** (*Selección › Sujeto*, o el botón en Selección rápida y Varita): selecciona automáticamente el
  objeto principal. Funciona muy bien cuando el fondo se distingue del sujeto (productos, retratos sobre fondo liso);
  en fotos muy complejas conviene retocar después con Selección rápida o *Seleccionar y aplicar máscara*.
- **Panel Pinceles** (junto a Color y Muestras): ajustes de pincel listos (duro, suave, aerógrafo, entintado,
  caligráfico, marcador, tiza, salpicado…) con vista previa del trazo; «+ Nuevo ajuste de pincel» guarda el tuyo.
- **Más ajustes**: *Corrección selectiva* (también como capa de ajuste, y se guarda en PSD), *Reemplazar color* y
  *Ecualizar*.
- **Más filtros**: desenfoque de superficie (suaviza la piel sin perder bordes), inclinación-desplazamiento (efecto
  miniatura), enfoque suavizado, polvo y rascaduras, coordenadas polares, rizo, cristalizar, pintura al óleo y nubes.
- **Mesas de trabajo** (*Capa › Nueva mesa de trabajo…*): varios lienzos en un mismo documento (por ejemplo, el mismo
  diseño para Instagram, historia y web). Cada una recorta su contenido y tiene su fondo; se mueven con Mover y se
  seleccionan haciendo clic en su nombre. Al exportar, cada mesa sale en su propio archivo. Se leen de los PSD.
- **Deformar texto** (*Capa › Texto › Deformar texto…*, botón en la barra del texto o en *Propiedades*): arco,
  bandera, onda… y el texto sigue siendo editable.
- **Exportar en varios tamaños a la vez**: en *Exportar como*, marca @0,5x, @2x o @3x y se descarga un ZIP.
- **Estilos de capa**: *Bisel y relieve* (interior, exterior, relieve y acolchado; profundidad, tamaño, ángulo, altitud,
  luces y sombras; se guarda en PSD) y *Superposición de motivo*, además de los que ya había.
- **Panel Trazados** (junto a Capas y Canales): la Pluma en modo «Trazado» guarda trazados sin crear capas; se pueden
  rellenar, contornear, convertir en selección y crear desde una selección (*Selección › Selección a trazado*).
- **Transformar › Sesgar** (o `Ctrl` + arrastrar un tirador lateral en la transformación libre).
- **Imagen › Rotación de imagen › Rotar lienzo un ángulo…** y herramienta **Regla** (con el cuentagotas, `I`): mide
  distancias y ángulos, y «Enderezar» pone recta una foto torcida.
- **Selección**: *Modificar › Borde* y *Suavizar*, *Extender* y *Similar*.
- **Herramientas nuevas**: borrador de fondos y borrador mágico (con el borrador, `E`), pincel de ojos rojos (con los
  correctores, `J`) y esponja (con sobreexponer/subexponer, `O`). El lazo magnético ya aparece en la barra.
- **Exportar a PDF y SVG**, e **Imprimir** (`Ctrl+P`).
- **Más fluido en imágenes grandes**: la vista usa una copia reducida que solo se actualiza donde cambia.
- **Fuentes**: más de 100 fuentes de Google Fonts (Montserrat, Poppins, Bebas Neue, Playfair…) con buscador,
  categorías y vista previa; se descargan solas al usarlas (solo la fuente: tus imágenes no salen del equipo).
  En Chrome y Edge también se pueden usar las fuentes instaladas en el equipo (categoría «Equipo»).
  Con la herramienta Texto y una capa de texto seleccionada, los cambios de la barra se aplican a toda la capa.
- **Puntas de pincel con imagen**: tiza, esponja, salpicadura, pincel seco, hierba, estrella, hoja y nube (botón de la
  punta en la barra del pincel), con «ángulo aleatorio»; y las tuyas con *Edición › Definir pincel* (a partir de una
  selección: lo oscuro pinta).
- **Consulta de colores** (ajuste o capa de ajuste): looks de cine (cian y naranja, película, vintage…) y archivos
  LUT `.cube`.
- **Transición** (`Mayús+Ctrl+F`): atenúa el último filtro, ajuste o trazo, con modo de fusión.
- **Pincel de historia** (`Y`): pinta con cómo estaba la imagen al abrirla (o en la última instantánea).
- **Sustitución de color** (con el pincel, `B`), **Fusionar si** (en *Estilo de capa*; se guarda en PSD),
  **Selección › Transformar selección**, **Imagen › Modo › Escala de grises**.
- **Resolución**: *Tamaño de imagen* trabaja en píxeles, cm, mm, pulgadas o %, con resolución (ppp) y la opción de
  remuestrear o no; *Nuevo documento* también tiene resolución. Se guarda y se lee en PSD, y el PDF sale a su tamaño real.
- **Degradados de varios colores** (con transparencia) en el *Mapa de degradado*, la capa de relleno de degradado y la
  superposición de degradado: se editan con el editor de degradados y se guardan en PSD.
- **Biblioteca de formas**: bocadillos, flechas, rayo, nube, gota, luna, ubicación, escudo, etiqueta, cinta, casa,
  visto bueno, cruz… (herramienta Forma, `U`). Siguen siendo vectoriales y editables.
- **Menú Ventana** con todos los paneles (Capas, Canales, Trazados, Historial, Pinceles, Info…).
- **Texto con varios estilos**: mientras editas un texto, selecciona una parte y cambia su color, fuente, tamaño,
  negrita, cursiva o subrayado; solo cambia esa parte. Los PSD con textos de varios colores o fuentes se importan así.
- **Más opciones de estilo de capa**: trazo exterior, interior o centrado con opacidad; extensión en la sombra y el
  resplandor; *Satinado*. Todo se guarda en PSD.
- **Objetos inteligentes**: *Nuevo objeto inteligente mediante copia* (contenido independiente) y *Exportar contenido*.
- **18 filtros más**: corrección de lente (barril/cojín, aberración cromática, viñeta), destello de lente, desenfoque de
  lente (bokeh), de caja y promediar, solarizar, viento, difusión, azulejos, trazar contorno, recortes, semitono de
  color, puntillista, fragmentar, nubes de diferencia, fibras, zigzag y vidrio.
- **Alinear y distribuir varias capas** (*Capa › Alinear* y *Capa › Distribuir*, o los botones de la herramienta Mover)
- **Atajos de teclado personalizables** (*Edición › Atajos de teclado…*, se guardan en el navegador)
- **Composiciones de capas** (*Ventana › Composiciones*): guarda variantes del diseño —visibilidad, posición y aspecto de cada capa— y cambia entre ellas con un clic
- **TIFF, TGA, BMP e ICO**: se abren TIFF (sin comprimir, LZW, ZIP o PackBits; 8, 16 y 32 bits; RGB, grises, paleta y
  CMYK; con transparencia; por bandas o mosaicos; los de varias páginas, una capa por página) y TGA; se exportan TIFF
  (sin pérdida, con transparencia y resolución), BMP, TGA e ICO con varios tamaños (16 a 256 px, para favicons).
- **Parche** y **Movimiento con detección de contenido** (con los correctores, `J`): rodea una imperfección y arrástrala
  a una zona limpia para taparla; o selecciona un objeto y arrástralo: se funde en el sitio nuevo y el hueco se rellena solo
  (modo «Extender» para duplicarlo).
- **Recorte con perspectiva** (con Recortar, `C`): coloca las cuatro esquinas sobre un documento, cartel o cuadro
  fotografiado de lado y sale enderezado; tamaño automático o el que indiques.
- **Panel Estilos** (junto a Color, Muestras y Pinceles): 20 estilos de capa listos con un clic (sombra suave, contorno,
  pegatina, neón, oro, plata, relieve, cristal, fuego, hielo, retro 3D…) y los tuyos con «＋». *Capa › Copiar / Pegar
  estilo de capa* lo pasa a otras capas (también a varias seleccionadas).
- **Color indexado** (*Imagen › Modo › Color indexado…*): reduce la capa a 2–256 colores (paleta adaptable, web, grises,
  blanco y negro o retro) con tramado por difusión o por motivo; útil para pixel art, GIF y efectos de impresión.
- **Quitar fondo** (*Capa › Quitar fondo* o el botón en *Propiedades*): detecta el sujeto y oculta el fondo con una
  máscara, sin borrar nada (pinta en la máscara para retocar el borde).
- **Desenfoque de iris** (*Filtro › Desenfocar*): elipse nítida con el resto desenfocado (posición, tamaño, alargamiento,
  ángulo, transición y brillo de las luces tipo bokeh).
- **Igualar color** (*Imagen › Ajustes*): da a la capa los colores y la luz de otro documento abierto o de otra capa
  (para que fotos de distintas cámaras o momentos combinen), con luminancia, intensidad, transición y neutralizar.
- **Vista › Nueva disposición de guías…**: columnas, filas, medianiles y márgenes con vista previa.
- **Edición › Buscar y reemplazar texto…**: en todas las capas de texto a la vez (conserva los estilos de cada trozo).
- **Selección › Cielo** y **Edición › Sustituir cielo…**: detecta el cielo (también con nubes) y lo cambia por uno de
  serie (despejado, con nubes, atardecer, hora dorada, tormenta, noche…) o por una foto tuya, con vista previa, borde
  ajustable y la luz del primer plano adaptada. Queda en un grupo con máscaras editables. Funciona mejor cuando el cielo
  ocupa la parte de arriba y se distingue del resto.
- **Archivos recientes** (*Archivo › Abrir reciente…* y en la pantalla de inicio): los últimos 12 archivos abiertos, con
  miniatura, se reabren con un clic. Se guardan solo en este navegador.
- **Tampón de motivo** (con el tampón, `S`): pinta con cualquier motivo, a la escala que quieras.
- **Muestra de color** (con el cuentagotas, `I`): fija hasta 4 puntos y ve su color en el panel *Info* mientras editas.
- **Sectores** (herramienta *Sector*, con Recortar `C`, y *Archivo › Exportar sectores…*): divide un diseño en zonas (a mano
  o desde las guías) y exporta cada una en su archivo PNG, JPG o WebP dentro de un ZIP, con una página HTML opcional
  que las recompone. Se guardan en el proyecto.
- **Filtro › Otro › Personalizado…**: tu propio filtro con una matriz de 5 × 5 (con ejemplos de enfocar, desenfocar,
  bordes y relieve), escala automática y desplazamiento.
- **Bloquear posición y bloquear píxeles** (panel Capas, junto a bloquear transparencia y bloquear todo): la capa no se
  mueve/transforma o no se pinta, respectivamente. Se guardan en el proyecto y en PSD.
- **Pluma de forma libre** (con la Pluma, `P`): dibuja a mano alzada y se convierte en una forma o trazado de curvas
  suaves con pocos puntos, editable con la Selección directa.
- **Pincel mezclador** (con el pincel, `B`): la pintura se mezcla con los colores de la imagen y los arrastra, como
  pintura húmeda (humedad, carga, mezcla, limpiar tras cada trazo y «solo mezclar»).
- **Marco** (`K`): dibuja huecos rectangulares o elípticos; con el marco seleccionado, arrastra una foto o usa *Colocar* y
  se mete dentro, cubriéndolo (como objeto inteligente, se puede mover y escalar dentro del marco). Ideal para plantillas.
- **Capa › Texto › Convertir en forma** y **Crear trazado de trabajo**: el texto (o lo opaco de una capa) pasa a forma
  vectorial (relleno de color con máscara vectorial, editable con la Selección directa) o a un trazado del panel Trazados.
- **Imagen › Aplicar imagen…**: combina con la capa activa otra capa, el documento combinado u otro documento abierto (o
  uno de sus canales: rojo, verde, azul, gris o transparencia, invertido si quieres) con un modo de fusión y opacidad.
- **Filtro › Interpretar › Efectos de iluminación…**: foco, luz omnidireccional o direccional, con color, alcance, luz
  ambiente y relieve a partir de la propia imagen.
- **Cuadrícula y guías a tu gusto** (*Edición › Preferencias*): tamaño de la cuadrícula y color de cuadrícula y guías; con la
  cuadrícula visible, las selecciones, el recorte y lo que mueves se ajustan a sus líneas.
- **Paneles Carácter y Párrafo** (*Ventana*, o el botón «Carácter y párrafo» de la herramienta Texto): fuente, estilo,
  tamaño, interlineado e interletraje en píxeles, escala horizontal y vertical, desplazamiento de la línea base, color,
  negrita, cursiva, mayúsculas, versalitas, subrayado, tachado y suavizado; alineación (también justificado), sangrías
  izquierda, derecha y de primera línea, y espacio antes y después de cada párrafo. Los números se cambian también
  arrastrando sobre su icono.
- **Relleno de capa** (panel Capas, junto a la opacidad): baja la opacidad del contenido sin tocar sus efectos exteriores
  (contorno, sombra, resplandor); por ejemplo, un texto con solo el contorno. Se lee y se guarda en PSD.
- **Propiedades del documento**: ancho y alto del lienzo editables (crece o se recorta desde el centro), resolución, modo de
  color y casillas para reglas, cuadrícula y guías.
- **Combinar capas seleccionadas** (`Ctrl+E` con varias capas seleccionadas): las une en una sola tal como se ven.
- **Móvil**: en pantallas estrechas los paneles se abren como un cajón con el botón «Paneles» (arriba a la derecha), los
  menús y submenús se abren tocándolos y la pantalla de inicio se adapta. Se pinta y se mueve con el dedo, y se hace
  zoom con dos dedos.
- **Vista › Extras** (`Ctrl+H`): oculta por un momento la selección, las guías, la cuadrícula y las muestras para ver la
  imagen limpia (la selección sigue activa).
- **Dinámica de color del pincel** (en «Más» de la barra del pincel): variar entre color frontal y de fondo, variar el tono
  y variar el brillo en cada pincelada (follaje, confeti, texturas).
- **Capa › Rasterizar estilo de capa**: la sombra, el contorno y demás efectos pasan a ser píxeles para retocarlos a mano.
- **Modo de fusión del pincel y del degradado** (en su barra): Normal, Detrás, Multiplicar, Trama, Superponer, Luz suave, Color,
  Luminosidad… para sombrear, iluminar o colorear sin tapar lo que hay.
- **Importar pinceles y motivos de Photoshop** (*Edición › Importar pinceles o motivos…*, o abriéndolos/arrastrándolos):
  pinceles `.abr` (versiones 1, 2 y 6 a 10, las puntas con imagen) y motivos `.pat`. Comprobado con archivos de prueba
  creados según el formato; falta probarlo con paquetes reales descargados.
- **Muestras propias** (panel Muestras): «＋» guarda el color frontal, clic derecho la quita, e «Importar…» lee paletas de
  Adobe `.aco` y `.ase` (RGB, CMYK, gris, HSB y Lab). Se guardan en este navegador.
- **Archivo › Abrir como capas…**: varias imágenes a la vez en un mismo documento, una capa por imagen con su nombre
  (si no hay documento abierto, se crea uno del tamaño de la mayor).
- **Capa › Combinar en pila** (con varias capas seleccionadas): *Mediana* quita lo que se mueve entre fotos del mismo sitio
  (gente, coches), *Media* reduce el ruido, *Máximo* junta estelas de luz o estrellas y *Mínimo* lo contrario. Usa
  *Archivo › Abrir como capas* para cargar las fotos y, si se hicieron a mano alzada, *Edición › Alinear capas
  automáticamente* (corrige desplazamientos; no giros ni cambios de perspectiva).
- **Archivo › Recortar y enderezar fotos escaneadas**: si escaneas varias fotos a la vez, cada una sale enderezada en su
  propia pestaña (el fondo del escáner tiene que ser liso y las fotos no deben tocarse).
- **Fusión de exposiciones (HDR)** (*Capa › Combinar en pila*): con varias fotos del mismo sitio a distinta exposición (una
  oscura, una normal y una clara), junta el detalle de las sombras y de las luces en una sola, sin halos.
- **Colocar un PSD dentro de otro documento** (*Archivo › Colocar…* o arrastrándolo sobre la imagen): entra como objeto
  inteligente que conserva sus capas (doble clic en su miniatura para editarlas). Soltado sobre las pestañas, se abre aparte.
- **Selección › Luminosidad** (luces `Alt+Ctrl+2`, sombras y medios tonos): selección suave según lo claro u oscuro de la
  imagen, para ajustar solo el cielo, las luces o las sombras sin bordes visibles.
- **Quitar** (con los correctores, `J`): pinta por encima de lo que sobra (una persona, un cable, un objeto grande) y se
  reconstruye con trocitos del resto de la imagen, continuando texturas y bordes. *Rellenar según contenido* y
  *Movimiento con detección de contenido* usan ahora el mismo método.
- **Selección de objetos** (con la selección rápida, `W`): arrastra un recuadro alrededor de algo y se selecciona solo
  ese objeto (Mayús añade, Alt resta).
- **Recortar con «Rellenar según contenido»** (casilla en la barra de Recortar): si el marco sale fuera de la foto, los
  bordes nuevos se inventan a partir de ella (cielo, suelo, texturas…). Lo mismo al girar el lienzo un ángulo o enderezar
  con la Regla (opción «Esquinas: según el contenido»).
- **Ajustes predefinidos** en los diálogos de filtros y ajustes («Predefinido», abajo): guarda tus valores con un nombre y
  recupéralos con un clic. Curvas, Niveles y Tono/Saturación traen algunos de serie (más contraste, aclarar, película,
  tono cálido o frío, proceso cruzado, sepia…).
- **Todos los modos de fusión de Photoshop**: además de los de antes, Disolver, Subexposición lineal, Color más oscuro y más
  claro, Luz intensa, Luz lineal, Luz focal, Mezcla definida, Restar y Dividir (en capas, grupos y capas de ajuste; se
  leen y guardan en PSD).
- **Imagen › Separación de frecuencias…** (retoque de piel): divide la capa en color/luz y textura; juntas se ven igual, y
  se suavizan manchas en una sin perder los poros de la otra.
- **Archivo › Panorámica…**: une varias fotos hechas de izquierda a derecha (en el orden de sus nombres), igualando la
  exposición y suavizando las uniones. No corrige perspectiva ni giros grandes: va bien con fotos de paisaje lejano o
  hechas girando con cuidado.
- **Exportar la animación como vídeo WebM** (*Exportar como*, además del GIF): mejor calidad y archivos más pequeños para
  redes; se graba en tiempo real.
- **Papel cebolla** (botón de la Línea de tiempo): mientras dibujas un cuadro se ve el anterior en transparencia, para
  animar a mano.
- **Imagen › Recortar bordes…**: quita los bordes transparentes o del color de una esquina, por los lados que elijas.
- **Capa › Duplicar capa en…**: copia la capa (con máscara y estilos) a otro documento abierto o a uno nuevo.
- **Capa › Combinar formas** (con varias formas o textos seleccionados): unir, restar la de encima, intersecar (lo común)
  o excluir (lo que no se solapa). El resultado es una forma vectorial editable. En PSD se guarda como capa de forma
  (vectorial en Photoshop); al reabrir ese PSD aquí se ve igual pero queda como píxeles.
- **Selección › Gama de colores** ampliada: además del color frontal, tonos de piel, rojos, amarillos, verdes, cianes,
  azules, magentas, luces, medios tonos y sombras, con tolerancia e «Invertir».
- **Curvas: ajustar haciendo clic en la imagen**: con Curvas abierto, haz clic en un tono de la foto y arrastra hacia
  arriba para aclararlo o hacia abajo para oscurecerlo; se añade el punto justo en ese tono.
- **Más herramientas de trazados** (grupo de la Pluma, `P`): *Pluma de curvatura* (cada clic añade un punto y la curva
  pasa suave por todos; doble clic = esquina), *Añadir punto de ancla* (clic en el trazado, sin cambiar su forma),
  *Eliminar punto de ancla* y *Convertir punto* (clic = esquina, arrastrar = curva). *Selección de trazado* (`A`) mueve un
  trazado entero; Alt+arrastrar lo duplica y Supr lo borra.
- **Marcos de fila única y columna única** (con el Marco, `M`): seleccionan una línea de 1 píxel de toda la imagen.
  El Marco rectangular y el elíptico tienen *Estilo*: normal, proporción fija o tamaño fijo.
- **Recortar con proporción y guías**: proporciones 1:1, 4:3, 3:2, 16:9, 4:5, original…; guías de tercios, cuadrícula,
  proporción áurea, diagonal o triángulo.
- **Máscara de texto** (con el Texto, `T`): escribes y, al terminar (Ctrl+Intro o Esc), las letras se convierten en una
  selección (nueva, añadir, restar o intersecar).
- **Recuento** (con el cuentagotas, `I`): cada clic pone un número para contar objetos; Alt+clic quita; «Pasar a capa»
  los dibuja en una capa para exportarlos.
- **Texto vertical** y **Máscara de texto vertical** (con el Texto, `T`): las letras van de arriba abajo y cada línea es
  una columna.
- **Notas** (con el cuentagotas, `I`): pega notas amarillas sobre la imagen con autor y fecha; clic para leerlas o
  editarlas, arrastrar para moverlas. Se guardan en el proyecto (.edp), igual que los recuentos y los puntos de muestra.
- **Pintar con simetría** (Pincel, Lápiz y Borrador): espejo vertical, horizontal o doble, radial de 3 a 12 partes y
  mandala. El centro es el de la selección si hay una, si no el del documento; los ejes se ven mientras pintas.
- **Borrador en modo Pincel, Lápiz o Bloque** (cuadrado fijo de 16 píxeles de pantalla).
- **Pincel histórico artístico** (con el pincel de historia, `Y`): pinta trazos estilizados (corto, medio, largo, toque,
  rizado…) con los colores de un estado anterior; los trazos siguen los bordes de la foto. Da efecto de cuadro pintado.
- **Mesa de trabajo** (con Mover, `V`): arrastra en un hueco para crear una mesa (o elige un tamaño: Instagram, historia,
  Full HD, móvil, web, A4…) y tira de sus tiradores para cambiar su tamaño.
- **Mover › Mostrar controles de transformación**: se ve la caja de la capa con tiradores; al tirar de uno pasas a
  Transformación libre (Intro aplica y vuelves a Mover).
- **Degradados predefinidos**: negro → blanco, espectro, cromado, cobre, oro, puesta de sol, mar, pastel, bandas
  transparentes…, y *Tramado* para que no salgan bandas.
- **Formas con línea discontinua, punteada o de raya y punto** (opción *Línea* de la herramienta Forma y del panel
  Propiedades).
- **Ajustes predefinidos de herramienta**: el icono de la herramienta, a la izquierda de la barra de opciones, abre una lista
  de ajustes (aerógrafo suave, tinta dura, rotulador, acuarela, mandala…, borradores, recortes para redes, títulos) y
  permite guardar las opciones actuales con un nombre o volver a las de serie.
- **Cuentagotas**: anillo de muestra (arriba el color nuevo, abajo el anterior) y muestreo «Actual y por debajo».
- **Tampón de clonar**: superposición (ves bajo el pincel lo que vas a copiar) y origen con escala, ángulo y volteo,
  para clonar más grande, girado o en espejo.
- **Pluma**: «Añadir/eliminar automáticamente» (clic en el trazado de la capa añade un punto; en un punto lo quita) y
  banda elástica opcional.
- **Varita mágica**: muestra de un punto o media de 3×3, 5×5 u 11×11, y bordes suavizados.
- **Sobreexponer y Subexponer** con *Rango* (sombras, medios tonos o iluminaciones) y *Proteger tonos* (cambia la luz sin
  desteñir el color); **Esponja** con *Intensidad natural* (respeta lo ya saturado y la piel); **Dedo** con *Pintura con
  los dedos* (empieza con el color frontal); **Enfocar** con *Proteger detalles* (sin halos ni ruido). Todas con *Dureza*.
- **Mano y Zoom**: botones 100 %, 200 %, Ajustar a pantalla y Rellenar pantalla.
- **Pincel corrector puntual** con *Tipo*: «Según el contenido» (rellena con textura parecida de alrededor, por defecto)
  o «Coincidencia de proximidad» (el método anterior). **Selección rápida** con *Mejora automática* (bordes más limpios).
- **Forma › Operación**: con una forma seleccionada, la nueva puede ir en capa nueva o combinarse con ella (unir, restar,
  intersecar o excluir); el resultado es una sola forma vectorial y se deshace en un paso.
- **17 filtros nuevos**: *Artístico* (Acuarela, Grano de película, Resplandor de neón, Bordes posterizados), *Bosquejar*
  (Boceto a lápiz, Tiza y carboncillo, Pluma de tinta, Sello), *Estilizar* (Bordes resplandecientes, Extrusión),
  *Textura* (Cuarteado, Texturizador —lienzo, arpillera, ladrillo, arenisca—, Vidriera), *Pixelizar › Grabado*,
  *Desenfocar › Desenfoque inteligente*, *Distorsionar › Cizalla* y *Ruido › Destramar*. Todos con vista previa, como
  capa de ajuste/filtro inteligente y deshacer.
- **Filtro › Galería de filtros…**: miniaturas de tu imagen con cada efecto artístico, de trazos de pincel, de boceto,
  de textura, de distorsión y de estilizar; clic en uno para ajustarlo y aplicarlo.
- **La galería de filtros clásica, completa (35 filtros más)**, con los mismos controles y valores iniciales que la de
  Photoshop:
  - *Artístico*: Lápiz de color, Pincel seco, Fresco, Manchas de pintura, Espátula, Envoltura plástica, Pastel grueso,
    Barra difuminada, Esponja y Pintura base.
  - *Trazos de pincel* (submenú nuevo): Bordes acentuados, Trazos en ángulo, Sombreado cruzado, Trazos oscuros,
    Salpicadura, Trazos pulverizados y Sumi-e.
  - *Bosquejar*: Bajorrelieve, Cromo, Carboncillo, Creta, Pluma gráfica, Trama de semitonos, Papel de notas, Fotocopia,
    Yeso, Reticulación, Bordes rasgados y Papel húmedo.
  - *Distorsionar*: Resplandor difuso y Ondas oceánicas. *Textura*: Granulado (10 tipos), Teselas de mosaico y Retazos.
    *Vídeo*: Colores NTSC.

- **Pincel: textura y pincel doble** (como en el panel de pinceles de Photoshop). *Textura*: el trazo entero toma el
  grano de un motivo (Papel, Grano grueso, Lienzo…), anclado a la imagen, con escala, profundidad e invertir. *Pincel
  doble*: cada pincelada recortada por una segunda punta dispersa, para bordes rotos como de tiza o esponja.
- **Archivo › Revertir** (`F12`), **exportar con peso máximo** («No pasar de … KB») y vista previa de la compresión,
  **Filtro › Retrato › Suavizar piel** y **Filtro › Ruido › Quitar artefactos JPEG**.

- **Filtro › Gran angular adaptable** (`Alt+Mayús+Ctrl+A`): endereza lo que curvan las lentes de ojo de pez o gran
  angular. Toca 3 puntos a lo largo de algo que debería ser recto (una pared, el horizonte) y la corrección se calcula
  sola; con varias líneas, la que mejor las endereza todas. También se ajusta a mano, con escala para ver más o recortar.
- **Panel Ajustes** (junto a Color): todos los ajustes con una miniatura de tu propia imagen; un toque crea la capa de
  ajuste. Debajo, *looks* de un toque (Cálido, Frío, Más contraste, Viveza, Blanco y negro, Vintage, Cine, Luminoso)
  que se crean como un grupo de capas de ajuste editables: se puede bajar su opacidad, ocultar o retocar cada una.
  *Guardar como look* guarda el grupo seleccionado para usarlo en otras fotos (aparece en «Mis looks»).
- **Propiedades de las capas de ajuste**, como en Photoshop: ajustes predefinidos (de serie y los tuyos, compartidos
  con la ventana del ajuste), recortar a la capa de debajo, ver sin el ajuste manteniendo pulsado el ojo, restablecer
  y eliminar. Al elegir una capa de ajuste, el panel va directo a sus controles.

- **Imagen › Calco de imagen**: convierte fotos, logotipos o dibujos en formas vectoriales (una capa por color, con
  huecos), con ajustes para logotipo, blanco y negro, boceto, grises, póster y foto; y «Guardar SVG».
- **Abrir SVG como vectores**: cada forma del SVG (trazados, rectángulos, círculos, polígonos…, con sus transformaciones
  y huecos) es una capa vectorial editable; los trazos, formas con trazo. Se ve igual que en el navegador.
- **Capa › Combinar formas › Efectos de trazado**: fruncir y engordar, hacer rugoso, zigzag, retorcer, redondear
  esquinas y desplazar trazado, sobre formas y máscaras vectoriales; el resultado sigue siendo vectorial.
- **IA**: *Quitar fondo* y *Seleccionar sujeto* con bordes ajustados a la foto (filtro guiado) y sin halo del color del
  fondo (descontaminar colores); *Iluminación con IA* (pon una luz con un toque: relieve a partir de la profundidad);
  *Niebla por profundidad*; *Seleccionar cielo (IA)*. Sin descargas nuevas: usan los modelos de profundidad y de fondo.

  Sus algoritmos están adaptados de [VectorCraft](https://github.com/storytold/vectorcraft) (licencia MIT; el aviso
  está en `LICENSES/vectorcraft-MIT.txt` y en *Ayuda › Acerca de › Licencias de terceros*).
- **Ajustes nuevos**: *Duotono* (monotono, duotono o tritono con las tintas y el papel que elijas), *Mapa de bits* (solo
  blanco y negro: umbral, tramado de motivo, difusión o trama de semitonos) y *Tonos HDR* (realce local de detalle, con
  radio, intensidad, gamma, exposición, sombras, iluminaciones y saturación).
- **Imagen › Ajustes › Variaciones…**: miniaturas con «más rojo», «más verde», «más azul», «más claro», «más
  saturación»…, por sombras, medios tonos o iluminaciones y con paso fino o grueso; cada clic suma el cambio.
- **Unidades de las reglas**: clic derecho en una regla (o *Preferencias › Unidades*) para elegir píxeles, centímetros,
  milímetros, pulgadas, puntos o porcentaje; la barra de estado muestra la posición y el tamaño en esa unidad (según la
  resolución del documento).
- **Vincular capas** (*Capa › Vincular / desvincular capas* o el botón de la cadena abajo en el panel Capas): las capas
  vinculadas se mueven juntas aunque solo selecciones una. Clic en el icono de la cadena para seleccionarlas todas. Se
  guarda en el proyecto.
- **Capa › Copiar CSS / Copiar SVG**: copia al portapapeles el código de las capas seleccionadas para una web — formas y
  textos con su posición, color, bordes, radio y sombras; en SVG las formas y los textos van como vectores y el resto
  como imagen.
- **Filtro › Galería de desenfoque**: *Desenfoque de campo* (dos chinchetas con distinto desenfoque y transición suave
  entre ellas), *Desenfoque de giro* (efecto de rueda en movimiento), *Inclinación-desplazamiento* y *Desenfoque de iris*.
- **Selección › Área de enfoque…**: selecciona lo que está nítido y deja fuera el fondo desenfocado (útil para recortar
  a una persona en un retrato); con rango y suavizado del borde, y vista previa mientras ajustas.
- **Dinámica del pincel**: *Variar tamaño*, *Variar ángulo* y *Variar opacidad* en cada pincelada, y modo *Aerógrafo*
  (si mantienes pulsado sin moverte, la pintura se sigue acumulando).
- **Funciona en móvil, tableta y ordenador**: revisado en 11 pantallas (iPhone SE y 14 Pro Max, Pixel 7, Galaxy en
  horizontal, iPad Mini vertical y horizontal, iPad Pro, portátiles de 1280 y 1366 px, 1920×1080 y 2560×1440): nada se
  sale de la pantalla, los menús largos se desplazan, los diálogos siempre muestran sus botones y en pantallas táctiles
  los botones son más grandes. En Safari (iPhone, iPad y Mac), si el navegador no sabe desenfocar al dibujar, Photocap lo
  hace por su cuenta; las fotos más grandes de lo que admite un iPhone/iPad (unos 16,7 megapíxeles) se abren reducidas
  con un aviso en vez de fallar, y el vídeo se graba en MP4 si el navegador no admite WebM.
- **Funciones propias de Photocap** (no las traen los editores habituales):
  - *Vista › Comparar antes / después* (`Mayús+Ctrl+Y`): una línea que arrastras separa el estado inicial (o el paso
    anterior) del actual, sobre la misma imagen.
  - *Vista › Simular visión*: ver el diseño como una persona con protanopía, deuteranopía, tritanopía o sin color.
  - *Vista › Comprobar contraste de textos…*: dice si cada texto se lee bien sobre su fondo (pautas WCAG AA/AAA) y lo
    arregla con un clic cambiando lo mínimo su color.
  - *Imagen › Paleta de la imagen…*: los colores principales de la foto, para pintar con ellos, añadirlos a Muestras,
    copiarlos como CSS o crear una capa con la paleta.
  - *Archivo › Exportar para redes sociales…*: de una imagen, todos los tamaños a la vez (Instagram, historias, TikTok,
    Facebook, YouTube, X, LinkedIn, Pinterest, WhatsApp) en un ZIP, con **recorte inteligente** que busca el sujeto
    principal y no lo corta, o la imagen entera con fondo desenfocado o de color.
  - *Archivo › Timelapse de la edición…*: GIF o vídeo con todos los pasos del historial, para enseñar cómo se hizo.
  - *Imagen › Enderezar automáticamente*: detecta lo torcida que está la foto (horizonte, edificios) y la endereza y
    recorta en un paso.
- **Sombras y 3D** (*Capa › 3D y sombras*):
  - *Sombra proyectada…*: el objeto recortado proyecta su sombra en el suelo (en perspectiva) o en la pared; nítida y
    oscura junto al objeto, más difusa y clara al alejarse, con sombra de contacto en la base. Va en su propia capa.
  - *Extrusión 3D…*: da volumen a textos, logotipos y formas, con profundidad, dirección, perspectiva y sombreado.
  - *Filtro › Artístico › Relieve de pintura (impasto)*: una pintura plana pasa a tener pinceladas con relieve y brillo.
  - *Filtro › 3D*: generar mapa de relieve y mapa de normales (para juegos y programas 3D).
- **Más funciones de los editores profesionales**: *Selección › Volver a seleccionar* (`Mayús+Ctrl+D`) y *Todas las
  capas* (`Alt+Ctrl+A`); *Capa › Halos* (quitar halo, quitar mate negro o blanco); *Vista › Prueba de impresión (CMYK)*
  (`Alt+Ctrl+Y`), *Avisar de colores no imprimibles* y *Cuadrícula de píxeles* (al acercar mucho); *Archivo ›
  Fotogramas de vídeo a capas* y *Hoja de contactos*; *Imagen › Encajar imagen*; *Filtro › Desplazar (con otra capa)*;
  *Capa › Combinar en pila › Fusión de enfoque* (varias fotos enfocadas en distintos puntos → una nítida en todas partes).
- **En el móvil**, las ventanas con vista previa (sombra, 3D, desplazar…) ocupan la mitad de abajo para que la imagen se
  siga viendo, y los avisos salen arriba.
- **Fácil para cualquiera**:
  - **Buscador «¿Qué quieres hacer?»** (botón de la lupa arriba a la derecha o `Ctrl+F`): escribe con tus palabras
    («quitar fondo», «girar», «más brillo», «blanco y negro»…) y aparece la función, con dónde está en los menús.
  - **Tareas rápidas** (botón de la varita): botones grandes para lo más habitual — abrir una foto, mejorarla en un
    clic, quitar el fondo, borrar algo, recortar, para redes, añadir texto, desenfocar el fondo (efecto retrato), blanco y
    negro, enderezar, cambiar el cielo, efectos artísticos, cambiar el tamaño y guardar.
  - Cada herramienta explica para qué sirve (al pasar el ratón o en la lista que sale al mantenerla pulsada).
  - **Guía de bienvenida** la primera vez que abres una imagen (y en *Ayuda › Ver la guía de bienvenida*).
  - *Imagen › Mejorar la foto* y *Desenfocar el fondo* en un solo paso.
- **Paneles en el móvil**: una fila de botones grandes arriba del cajón (Capas, Color, Propiedades, Historial,
  Muestras, Pinceles…); el panel elegido ocupa todo el cajón. Se abre deslizando el dedo desde el borde derecho y se
  cierra deslizándolo hacia la derecha o tocando fuera.
- **Más de los editores profesionales**:
  - *Archivo › Información de archivo…* (`Alt+Mayús+Ctrl+I`): datos de la cámara de las fotos JPEG (modelo, objetivo,
    exposición, diafragma, ISO, fecha, ubicación GPS con enlace al mapa) y título, autor, copyright, palabras clave y
    descripción (se guardan en el proyecto; al exportar no se añaden datos de cámara ni de ubicación).
  - *Archivo › Exportación rápida como PNG*.
  - *Edición › Definir forma personalizada…*: una forma, texto, trazado o dibujo pasa a la lista de la herramienta Forma.
  - *Capa › Texto › Glifos*: símbolos y caracteres especiales (letras con tilde, monedas, flechas, matemáticas,
    emojis…) que se escriben donde está el cursor.
  - *Filtro › Interpretar › Árbol*, *Llama* y *Marco de imagen* (madera, dorado, negro, blanco, paspartú, Polaroid,
    antiguo); *Filtro › Enfocar › Reducción de movimiento* (fotos movidas); *Filtro › Vídeo › Desentrelazar*.
  - Pincel con *Bordes húmedos* (efecto acuarela) y *Ruido* (textura granulada).
- **Perspectiva, texto y más**:
  - *Edición › Deformación de perspectiva*: 1) coloca 4 puntos sobre un plano de la foto (una fachada, el suelo…);
    2) muévelos y toda la imagen sigue la nueva perspectiva. «Verticales rectas» corrige al momento los edificios que
    «se caen» al fotografiarlos desde abajo; también «Horizontales rectas».
  - *Filtro › Punto de fuga (pegar en perspectiva)*: coloca un plano sobre una pared, una pantalla o el suelo y la imagen
    elegida se pega encima en perspectiva (llenando el plano o encajada sin deformar), en una capa nueva.
  - *Filtro › Desenfoque de trazado*: desenfoca siguiendo la dirección de un trazado dibujado con la Pluma (movimiento
    en curva).
  - *Capa › Texto › Texto dentro de la forma*: el texto se escribe dentro de una forma (círculo, estrella, bocadillo…)
    y cada línea se adapta a su contorno; sigue siendo texto editable.
  - *Capa › Texto › Estilos de texto…*: estilos predefinidos (título, subtítulo, texto normal, pie de foto, cartel) y
    los tuyos, para aplicar fuente, tamaño, color, interletraje… a varios textos de una vez.
  - *Vista › Comparar con otro documento…*: dos imágenes abiertas, una a cada lado de una línea que se arrastra.
  - *Imagen › Cálculos…*: mezcla dos canales (rojo, verde, azul, gris o transparencia de capas o canales) y crea un
    canal, una selección o una capa (para máscaras precisas de pelo o cielos).
- En el móvil, los botones ✓ (aplicar) y ✕ (cancelar) de recortar, transformar o deformar se quedan siempre a la vista.
- **Crear sin saber diseño** (funciones propias de Photocap):
  - *Archivo › Plantillas…*: 8 diseños listos para editar (oferta para Instagram, historia, miniatura de YouTube,
    invitación, tarjeta de visita, frase, cartel de evento y meme). Todo son capas normales: textos editables, formas y
    marcos para fotos (doble clic en un marco gris para poner tu foto).
  - *Archivo › Collage…*: elige de 1 a 9 fotos, una distribución, la separación, las esquinas redondeadas y el fondo;
    cada foto queda en su marco y se puede mover o cambiar.
  - *Capa › Texto › Efectos de texto…*: neón, 3D, contorno, retro, dorado, pegatina, cromado, fuego y sombra suave en un
    clic (luego se ajustan en Estilo de capa).
  - *Capa › Crear › Fondos generativos…*: degradado de malla, burbujas, ondas o puntos con 6 paletas y variaciones.
  - *Capa › Crear › Código QR…*: de una web, un teléfono o un texto, con los colores que quieras (comprobado con un lector
    independiente).
  - *Capa › Crear › Armonías de color…*: complementario, análogos, tríada, complementario dividido, tétrada y
    monocromático a partir del color frontal, para usarlos o añadirlos a Muestras.
  - Las plantillas usan fuentes de Google (Anton, Playfair Display, Montserrat) para verse igual en todos los dispositivos.
- **Guía rápida** (`F1` o *Ayuda › Guía rápida*, también desde la pantalla de inicio) y lista de atajos
  (`Alt+Mayús+Ctrl+K`).
- **Pantallas pequeñas**: si las opciones de una herramienta no caben en la barra, las últimas pasan a «Más ▾».
- Si algo falla durante una operación, aparece un aviso (y se puede deshacer) en lugar de no pasar nada.
- **Tableta gráfica**: la presión puede controlar el tamaño y/o la opacidad del pincel («Presión = opacidad»).
- **Deformación de posición libre** (*Edición*): chinchetas sobre la capa; al mover una, la imagen se dobla alrededor
  de las demás (Alt+clic quita una chincheta, Intro aplica).
- **Escala según el contenido** (*Edición*): estrecha o ensancha una foto sin deformar a las personas ni los objetos
  importantes (protege tonos de piel o lo seleccionado).
- **Texto sobre trazado y texto vertical** (*Capa › Texto*): dibuja un trazado con la Pluma (modo «Trazado»), elige
  el texto y «Texto sobre trazado»; en *Propiedades* se ajusta dónde empieza y de qué lado va. Sigue siendo editable.
- **Máscaras vectoriales editables** (*Capa › Máscara vectorial › Trazado actual*): la capa solo se ve dentro de un
  trazado, que se edita con la Selección directa (`A`) y se mueve con la capa. Se pueden desactivar, invertir,
  rasterizar o eliminar. Las de los PSD se importan como trazados editables y se guardan como tales.
- **Motivos en PSD**: las capas de relleno de motivo (también las formas rellenas de motivo) y la superposición de motivo
  se leen y se guardan con sus motivos dentro del archivo; los motivos importados quedan disponibles en el editor.
- **Revelado de RAW en DNG**: los archivos DNG (móviles como iPhone ProRAW o Android, muchas cámaras y cualquier RAW
  convertido con el conversor gratuito de Adobe) se revelan desde los datos del sensor: negros y blancos, balance de
  blancos de la cámara, color del mosaico de Bayer, matriz de color, orientación y curva de tono. Después se puede
  ajustar todo con *Filtro › Revelado*.
- **Revelado de Sony ARW** (formato comprimido de las Alpha): desde los datos del sensor, con la curva de tono de Sony y
  balance de blancos automático.
- **Revelado de Nikon NEF** (compresión de Nikon con y sin pérdida, 12 y 14 bits): con la curva de linealización y el
  nivel de negro de la cámara. Si un NEF no se puede interpretar, se abre su vista previa.
- **Revelado de Canon CR2**: desde los datos del sensor, recortando los márgenes tapados, con el nivel de negro medido
  y el balance de blancos de la toma guardado por la cámara. De los RAW aún no admitidos se abre la vista previa.
- **Reemplazar contenido** de un objeto inteligente (*Capa › Objeto inteligente*): pone otra imagen en la misma caja.
- **Objetos inteligentes**: *Capa › Objeto inteligente › Convertir*, o al colocar/soltar una imagen sobre un documento.
  Se escalan y giran sin perder calidad, y con doble clic en su miniatura se edita su contenido en otra pestaña
  (el documento principal se actualiza solo). Las copias comparten contenido.
- **Máscaras de recorte** (`Alt+Ctrl+G`): la capa solo se ve donde la de debajo tiene píxeles.
- **Formas vectoriales** editables (color, trazo, tamaño) y **transformación de grupos** y de varias capas a la vez.
- Al mover una capa se conserva lo que queda fuera del lienzo (*Imagen › Revelar todo* lo muestra).

Pendiente: revelado de CR3, ORF, RW2 y RAF, y en PSD los efectos y ajustes que aún no existen en el editor (biselado, motivos, mapa de degradado…).

### Inteligencia artificial (menú *IA*)

Funciona **en el propio dispositivo**: la imagen nunca se envía a ningún sitio. La app no pesa más: cada modelo se
descarga solo la primera vez que se usa (se pide permiso antes, indicando el tamaño) y queda guardado en el navegador.
Usa la tarjeta gráfica (WebGPU) si está disponible y, si no, el procesador; el cálculo va en un hilo aparte para que la
ventana no se congele. Todos los modelos tienen licencia que permite el uso comercial (Apache 2.0 / MIT). Si no se puede usar la IA (sin conexión la primera vez, o si no se acepta la descarga), las herramientas que tienen método clásico lo usan.

| Función | Qué hace | Modelo | Descarga |
|---|---|---|---|
| Quitar fondo (IA) | Deja solo el objeto o la persona, con una máscara editable | ORMBG | 44 MB |
| Seleccionar sujeto (IA) | Selecciona el objeto principal | ORMBG | (el mismo) |
| Selección con IA (herramienta, `W`) | Toca un objeto y se selecciona entero; más toques añaden partes, `Alt` las quita | SlimSAM | 14 MB |
| Desenfoque por profundidad | Efecto retrato: toca lo que quieres nítido y el resto se desenfoca según la distancia | Depth Anything v2 | 27 MB |
| Foto 3D animada | La foto cobra volumen con un movimiento de cámara (GIF o vídeo) | Depth Anything v2 | (el mismo) |
| Mapa de profundidad | Capa en grises: blanco = cerca, negro = lejos | Depth Anything v2 | (el mismo) |
| Borrar objetos con IA | Pinta encima de algo (o selecciónalo) y desaparece: la IA inventa lo que había detrás. Herramienta *Quitar* (`J`) y *IA › Borrar la selección con IA* (`Alt+Mayús+Retroceso`) | MI-GAN (Picsart) | 28 MB |
| Ampliar con IA ×2 / ×4 | Hace la imagen más grande sin que se vea borrosa (se abre como documento nuevo) | Swin2SR | 6 / 21 MB |

Tiempos medidos con un procesador normal, sin tarjeta gráfica, en una foto de 640 × 480: quitar fondo ≈ 18 s la
primera vez (incluida la descarga), seleccionar con un toque ≈ 14 s el primero y menos de 1 s los siguientes,
profundidad ≈ 10 s. Con tarjeta gráfica es bastante más rápido.

### Atajos principales

`V` mover · `M` marcos (Mayús+M alterna) · `L` lazo · `W` varita · `C` recortar · `I` cuentagotas · `S` tampón ·
`B` pincel/lápiz · `J` correctores · `Q` máscara rápida · `E` borrador · `G` degradado/bote · `T` texto · `P` pluma · `A` selección directa · `U` formas · `H` mano · `R` girar vista · `Z` zoom ·
`D` colores por defecto · `X` intercambiar colores · `[` `]` tamaño del pincel · Espacio (mantener) para desplazar.

`Ctrl+Z` deshacer · `Mayús+Ctrl+Z` rehacer · `Ctrl+S` guardar proyecto · `Mayús+Ctrl+S` exportar ·
`Ctrl+O` abrir · `Ctrl+A/D` seleccionar todo / deseleccionar · `Ctrl+J` capa vía copiar · `Ctrl+G` agrupar ·
`Ctrl+E` combinar hacia abajo · `Ctrl+L` niveles · `Ctrl+M` curvas · `Ctrl+U` tono/saturación · `Ctrl+I` invertir ·
`Ctrl+0` ajustar a pantalla · `Ctrl+1` 100 % · `Ctrl+R` reglas · `F1` lista completa.

> El navegador se reserva algunas combinaciones (`Ctrl+N`, `Ctrl+T`, `Ctrl+W`). Por eso **Nuevo** es `Alt+Ctrl+N`
> y **Transformación libre** es `Alt+Ctrl+T`.

## Publicar

Los pasos para publicar la web y la app de Google Play están en [`docs/PUBLICAR.md`](docs/PUBLICAR.md). Los textos y las imágenes de la ficha de la tienda están en `docs/play-store/`. La política de privacidad es `privacidad.html`, también enlazada desde *Ayuda › Privacidad*.

## Para programadores

Tecnología: **TypeScript + Vite**. El editor no usa librerías en tiempo de ejecución (dibujo con Canvas 2D y WebGL2).
La app de Android añade, solo dentro de Android: Capacitor 8 (`@capacitor/core`, `@capacitor/android`, `@capacitor/app`),
`capacitor-plugin-cdv-purchase` (Google Play Billing 9) y `@capacitor-community/admob` (anuncios y consentimiento UMP),
todas con licencia MIT. Ver [`docs/ANDROID.md`](docs/ANDROID.md).

```bash
npm install        # una vez
npm run dev        # servidor de desarrollo con recarga automática
npm run build      # genera app/Editor.html (un solo archivo), la web en partes (index.html + assets/) y web-build/
npm run android:apk   # app de Android de prueba (necesita el Android SDK; ver docs/ANDROID.md)
npm run android:aab   # paquete de publicación para Google Play
```

Documentación: [`docs/ANDROID.md`](docs/ANDROID.md) (compilar y publicar en Google Play) ·
[`docs/MONETIZACION.md`](docs/MONETIZACION.md) (Photocap Pro y anuncios) · [`docs/AUDITORIA.md`](docs/AUDITORIA.md)
(estado de cada área, limitaciones y pruebas) · [`docs/RECUPERACION.md`](docs/RECUPERACION.md) (no perder trabajo) ·
[`CHANGELOG.md`](CHANGELOG.md).

Hace falta [Node.js](https://nodejs.org) 18 o superior.

### Estructura

```
src/
  core/      modelo: documento, capas, selección, historial, compositor
  tools/     una clase por herramienta (interfaz común en tool.ts)
  filters/   ajustes y filtros (funciones puras sobre ImageData) y su catálogo
  io/        abrir, exportar y formato de proyecto .edp
  ai/        IA en el dispositivo: aicore.ts (modelos, sin interfaz), aiworker.ts (hilo), ai.ts y aitools.ts (interfaz)
  ui/        interfaz: menús, paneles, diálogos, visor, acciones y atajos
  platform/  solo app de Android: guardar con el sistema, botón Atrás, Photocap Pro (Play Billing) y anuncios (AdMob)
android/     proyecto Android (Capacitor) con el plugin propio para guardar archivos
```

Pensado para crecer:

- **Nuevos tipos de capa** (ajuste, objeto inteligente, vectorial): subclase de `Layer` en `core/layers.ts` y su caso en
  `core/compositor.ts`. El historial y el formato `.edp` ya guardan el tipo de cada capa.
- **Estilos de capa** (sombra, trazo, resplandor): se aplican en `drawLayer` del compositor, tras pintar la capa.
- **Filtros nuevos**: una entrada en `filters/registry.ts`; el menú y el diálogo con vista previa se generan solos.
  Las funciones de `filters/adjustments.ts` sirven también para futuras capas de ajuste no destructivas.
- **Herramientas nuevas** (pluma, trazados): una clase que implemente `Tool` y registrarla en `main.ts`.
- **Formatos** (PSD, RAW): nuevos lectores/escritores en `io/` que produzcan un `EditorDocument`.
- **Acciones de menú y atajos**: `ui/actions.ts`.
