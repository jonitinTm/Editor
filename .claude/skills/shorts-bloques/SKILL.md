---
name: shorts-bloques
description: Crea shorts verticales (9:16, 1080x1920) de historietas animadas en 3D con personajes de bloques originales estilo juego (Roblox-like) — historias "En mi ciudad…", parodias de hechos históricos, cuentos, comedia y vídeos de motivación — con narración por voz (TTS en español), subtítulos palabra a palabra, música, efectos de sonido, partículas y sombras. Úsala cuando pidan un short/reel/TikTok de este estilo, o editar uno hecho con ella.
---

# Shorts de bloques

Motor propio (OpenGL por software, sin GPU) que convierte un **guion JSON** en un MP4 vertical listo para subir.
Todo es original: personajes, escenarios, música y efectos se generan por código. **No uses material de Roblox**
(logos, nombres, capturas, assets del catálogo): el estilo "de bloques" es libre, sus assets no.

## Flujo de trabajo

1. **Instalar** (una vez por máquina): `bash .claude/skills/shorts-bloques/scripts/setup.sh`
2. **Escribir el guion** en `guiones/<nombre>.json` siguiendo el formato de abajo. Antes de escribir, piensa la historia:
   - Gancho en la primera línea (≤ 2 s): plano `cara` + `fx: "zoom"` + `sfx: "boom"`.
   - Frases cortas (5–12 palabras por línea). Cada línea es un plano: cambia de cámara a menudo (cada 2–3 s).
   - Giro o chiste cada 3–4 líneas. Cierre con remate o "Sígueme para la parte 2".
   - Duración ideal: 30–60 s (≈ 12–25 líneas).
3. **Borrador rápido** (540x960) y revisar fotogramas:
   `python3 .claude/skills/shorts-bloques/scripts/render_short.py guion.json borrador.mp4 --rapido --fotos fotos/`
   Mira las imágenes de `fotos/` (una por línea): encuadres, que nadie atraviese paredes, expresiones.
4. **Versión final** (1080x1920, ~0,3 s por fotograma → 1 min de vídeo ≈ 10 min):
   `python3 .claude/skills/shorts-bloques/scripts/render_short.py guion.json final.mp4 --miniatura mini.png`
   Lánzalo en segundo plano si es largo.

## Formato del guion

```json
{
  "titulo": "En mi ciudad LEER es ilegal",        // para la miniatura
  "musica": "misterio",          // misterio | alegre | tension | triste | comedia | epica | ninguna | ruta a un mp3 propio
  "volumen_musica": 0.28,
  "estilo_subtitulos": "normal", // normal (1 palabra, grande) | mayusculas (estilo "Food Names")
  "palabras_por_subtitulo": 1,   // 1–3
  "etiquetas": false,            // nombre encima de cada personaje
  "cabecera": null,              // texto fijo arriba (opcional)
  "narrador": {"voz": "em_alex", "velocidad": 1.3, "tono": 0.94},   // por defecto: rápida, algo grave
  "pausa": 0.04,                 // silencio entre líneas (ritmo rápido)
  "procesado_voz": "locutor",    // EQ + compresión tipo locutor ("ninguno" para desactivar)
  "cortes_auto": true,           // las frases largas cambian de ángulo a mitad (más ritmo)
  "oclusion": 1.0,               // sombras de contacto (SSAO) en esquinas y bajo objetos; 0 = desactivar
  "desenfoque": 1.0,             // desenfoque de fondo en planos cerrados (cara/hombro/medio); 0 = nada
  "personajes": { "<id>": { ...ver Personajes... } },
  "escenas": [ { ...ver Escenas... } ]
}
```

### Personajes
| campo | valores |
|---|---|
| `nombre` | texto de la etiqueta |
| `piel` | `clara`, `media`, `morena`, `oscura`, `amarilla` o `#hex` |
| `pelo` | `despeinado`, `corto`, `largo`, `moño`, `coletas`, `afro`, `punta`, `rapado`, `calvo` |
| `color_pelo`, `color_camisa`, `color2`, `pantalon`, `zapatos` | `#hex` (`color2` = rayas, corbata, detalles) |
| `camisa` | `camiseta`, `rayas`, `deporte`, `sudadera`, `camisa`, `traje`, `policia`, `vestido`, `delantal`, `doctor` |
| `mangas` | `cortas` / `largas` |
| `sombrero` | `gorra`, `policia`, `chef`, `corona`, `casco`, `capucha` (+ `color_sombrero`) |
| `accesorios` | lista: `lentes`, `bigote`, `mascara`, `pecas`, `mochila` |
| `escala` | 0.7 = niño, 1.15 = grandullón |
| `voz` | `{"voz": "...", "velocidad": 1.0, "tono": 1.0, "hablante": 0}` |

Voces **Kokoro** (naturales, recomendadas): `em_alex` (narrador), `em_santa` (hombre), `ef_dora` (mujer); se pueden
mezclar para crear voces únicas: `"em_alex:0.6+em_santa:0.4"`. Voces Piper (respaldo): `es_MX-ald-medium`,
`es_MX-claude-high`, `es_AR-daniela-high`, `es_ES-sharvard-medium` (`hablante` 0/1).
`tono` > 1 = más agudo (niños, p. ej. 1.12), < 1 = más grave (villanos, 0.88). `velocidad` 1.15–1.25 da el ritmo de los shorts.
Los silencios internos de cada frase se acortan solos para mantener el ritmo.
**Voces de OpenAI** (skill "speech" de openai/skills, `gpt-4o-mini-tts`): `"voz": "openai:cedar"` (también `marin`, `ash`,
`onyx`, `verse`, `coral`, `nova`, `sage`, `alloy`, `ballad`, `echo`, `fable`, `shimmer`). Requiere `OPENAI_API_KEY`
(o la clave guardada como secreto del entorno para `api.openai.com`). Admiten `"instrucciones"` en la voz
(tono, ritmo, idioma) y `"emocion"` por línea (p. ej. `"emocion": "susurrando, inquietante"`). Si la clave falla se usa
`"respaldo"` (por defecto `em_alex`). Las frases se guardan en caché (`~/.cache/shorts-bloques/openai`). Avisa al público
de que la voz es generada por IA.
**Voz premium opcional**: `"voz": "elevenlabs:<voice_id>"` con la variable `ELEVENLABS_API_KEY` (cuenta del usuario;
la red debe permitir `api.elevenlabs.io`). **Voz propia**: en cualquier línea `"audio": "grabaciones/linea3.mp3"`.
No clones voces de otras personas o canales.

### Escenas
```json
{
  "lugar": "barrio",      // barrio | calle | parque | bosque | templo | casa | habitacion | escuela | tienda | oficina | cocina | gimnasio | hospital | playa
  "hora": "dia",          // dia | tarde | noche
  "clima": null,          // lluvia | nieve
  "extras": 6,            // figurantes paseando al fondo ("zona_extras": [zmin, zmax])
  "pizarra": "2+2=?",     // texto de la pizarra (escuela)    "letrero": "SUPER" (tienda)
  "actores": {"leo": {"pos": [0, 0], "mira": 0, "accion": "quieto", "cara": "feliz", "objeto": "libro"}},
  "props": [{"tipo": "cartel", "pos": [3, -1], "mira": -20, "texto": "PROHIBIDO LEER"}],
  "lineas": [ ... ]
}
```
Coordenadas en metros. `pos: [x, z]`; el escenario está pensado para actuar en x∈[-6,6], z∈[-2,3]
(en interiores: x∈[-5,5], z∈[-4,4]). `mira` en grados: 0 = mirando a +z (hacia la cámara por defecto), 90 = hacia +x;
o el id de otro personaje para mirarlo.

**Props**: `fruta` (mágica, flotando: `color`, `espiral`, `forma`: redonda|estrella|ancestral, `tam`, `altura`, `brillo`),
`roca`, `columna`, `auto`, `patrulla`, `arbol`, `pino`, `banca`, `cartel` (texto con postes), `letrero` (texto de pared),
`dinero`, `regalo`, `pelota`, `cono`, `basurero`, `caja`, `mesa`, `silla`, `cama`, `puerta`, `muro`, `libro`,
`computadora` (monitor con terminal: `texto` con `\n` entre líneas, `!` al inicio = línea roja, `fondo`, `letra`,
`"escribir": 1.2` = la última línea se teclea sola en esos segundos con sonido; encima de una `mesa` con `"altura": 0.82`),
`servidor` (rack con luces; `"roto": true` = luces rojas), `planta`, `sofa`, `tele` (pantalla encendida, `color`),
`nevera`, `camilla`, `pesa`, `sombrilla`, `trofeo`.
Campos: `pos`, `mira`, `color`, `escala`, `texto`, `ancho`, `alto`, `y`, `fondo`, `letra`.
Para moverlos: `"a": [x, z], "velocidad": 8, "desde": <índice de línea>` (p. ej. una patrulla que llega).
`"hasta": <índice>` lo hace desaparecer desde esa línea (p. ej. la fruta que alguien se come); `"aparece": <índice>`.

### Líneas (cada una = un plano)
```json
{"quien": "narrador",                 // narrador | <id> | nadie (sin voz)
 "texto": "En mi ciudad leer es **ilegal.**",   // **amarillo**  ##rojo##  ++verde++
 "camara": {"plano": "cara", "de": "leo", "angulo": -30, "mov": "acercar"},
 "hacer": {"leo": {"accion": "correr", "a": [-20, 0], "despues": "quieto", "mira": "poli", "objeto": "libro"}},
 "cara": {"leo": "shock"},
 "fx": ["zoom", "flash"], "sfx": "boom",
 "particulas": {"tipo": "confeti", "en": "leo"},
 "rayo": {"de": "kai", "a": "vex", "color": "#ffc21a"},
 "rotulo": "AL DÍA SIGUIENTE...", "duracion": 1.5, "pausa": 0.12,
 "burbuja": false, "musica": "parar", "fundido_salida": false}
```
- **Planos**: `cara` (primer plano, el más usado), `medio`, `cuerpo`, `amplio`, `picado`, `contrapicado`, `lado`,
  `espalda`, `hombro` (de `de` hacia `a`), `dos` (dos personajes), `aereo`, `pov`,
  `fija` (`pos` y `mira` explícitos). Ajustes: `angulo` (grados alrededor del personaje), `dist` (multiplicador),
  `altura`, `fov`. Si una línea no trae cámara, se mantiene la anterior.
- **Movimiento de cámara** `mov`: `suave` (por defecto), `acercar`, `alejar`, `orbita`, `subir`, `fijo`.
- **Acciones**: `quieto`, `caminar`, `correr`, `correr_asustado`, `saludar`, `saltar`, `bailar`, `sorpresa`, `asustado`,
  `llorar`, `sentado`, `tumbado`, `dormir`, `caer`, `señalar`, `enojado`, `reir`, `pensar`, `celebrar`, `leer`, `temblar`,
  `encogerse` (¿y yo qué?), `panico` (brazos arriba), `agitarse` (en el aire), `teclear`, `brazos_cruzados`.
  Los cambios de acción se funden suavemente y quien escucha gira la cabeza hacia quien habla.
  `"salir_volando": [x, z]` (en `hacer`) lanza al personaje hacia atrás agitándose y lo deja `tumbado`.
  Con `"a": [x,z]` el personaje camina/corre hasta ahí y luego hace `despues`.
- **Caras**: `normal`, `feliz`, `risa`, `shock`, `miedo`, `triste`, `llorar`, `enojado`, `sospecha`, `presumido`,
  `amor`, `muerto`, `dormido`, `pensativo`, `nervioso`, `de_lado` (mirada de reojo), `incomodo` (sonrisa forzada),
  `mareado` (ojos en X y lengua), `mueca`, `dorado` (ojos dorados brillantes) (+ alias como `cansado`, `sorprendido`, `furioso`…).
  Caras extra muy expresivas: `emocionado` (ojos de estrella), `carcajada` (llorando de risa), `guiño`, `furia` (dientes
  apretados y vena), `asco` (lengua verde), `hambre` (babeando), `aburrido` (párpados a media asta), `confundido` (cejas
  desiguales), `terror` (pupilas diminutas), `beso`, `dinero` (ojos de $), `llanto` (ríos de lágrimas), `travieso`,
  `orgulloso`, `verguenza` (sonrojo con rayas), `decidido`. Alias: `wow`, `rabia`, `hambriento`, `aterrado`, `rico`…
  La boca se sincroniza sola con la voz del personaje que habla.
- **Poderes** (en `hacer` o en `actores`): `aura` (color o null), `brillo` (pelo brillante 0–1), `color_pelo`
  (transformación), cara `poder` (ojos que brillan), cara `malvado`; acciones `poder`, `flotar`, `lanzar`,
  `lanzar_flotando`, `comer`; `rayo` en la línea dispara un haz de energía entre dos personajes.
- **Objetos en la mano**: `fruta` (+ `color_objeto`), `celular`, `libro`, `dinero`, `helado`, `pizza`, `taza`, `linterna`, `bolsa`, `pesa`, `sarten`, `microfono`, `trofeo`, `mando`,
  `hamburguesa`, `cartel` (pancarta en un palo).
- **Caras dentro de la frase**: escribe `[cara]` (de quien habla) o `[quien:cara]` justo antes de la palabra:
  `"Pero entonces [terror] vi a [poli:furia] la policía"`. Las marcas no se leen ni salen en los subtítulos.
  Cambia la cara 2–3 veces por frase: es lo que da vida (ver `referencias/listón_calidad.md`).
- **Partículas por emoción** (automáticas, `"particulas_auto": false` para quitarlas): vapor con `furia`,
  lágrimas con `llanto`, destellos con `emocionado`/`orgulloso`, corazones con `amor`/`beso`, billetes con `dinero`.
- **Gorros-disfraz icónicos** (`sombrero`): `rana`, `dino`, `gato`, `tiburon`, `oso` (+ `color_sombrero`). Capucha que
  enmarca la cara y oculta el pelo; dale uno al protagonista para que se reconozca en la miniatura.
- **Cara `monstruo`**: ojos enormes que brillan y dientes afilados, para villanos (con `escala` 1.7–1.9).
- **Luz de cine**: lámparas, farolas, antorchas y pantallas iluminan de verdad de noche; desenfoque de fondo fuerte
  en primeros planos (`"desenfoque"` en la historia o la cámara lo ajusta), contraluz (`"contraluz": [r,g,b]`) y
  corrección de color con sombras frías y luces cálidas. Subtítulos: `**amarillo**`, `##rojo##`, `++azul++`.
- **Escenarios nuevos**: `cocina` (muebles, placa, nevera, mesa redonda), `gimnasio` (mancuernas, cintas, press,
  saco, espejo; `letrero` cambia el cartel), `hospital` (cama, suero, monitor con latido, cortina; `letrero`) y `playa`
  (mar animado, palmeras, sombrillas, chiringuito con `letrero`, socorrista). Los interiores tienen techo con luces:
  la cámara no lo atraviesa. Las piezas con `sombra=False` (techos, guirnaldas) no proyectan sombra.
- **Romperse en bloques** (el que pierde): `"romper": {"quien": "jonathan", "t": 0.25, "texto": "oof"}` en la línea.
  El personaje salta en 6 piezas (cabeza, torso, brazos, piernas) que caen, rebotan y se quedan meciéndose,
  con la cabeza mareada y la palabra flotando encima. Gira al personaje hacia la cámara (`mira`) para ver su cara.
- **Transiciones**: `"transicion": "barrido"` en una línea hace un barrido horizontal con desenfoque al pasar a la
  siguiente; a nivel de guion se aplica en cada cambio de escena. `"grano": true` añade grano de película suave.
- **Iconos de reacción** sobre la cabeza durante la línea: `"icono": {"leo": "!"}` — `!`, `!!`, `?`, `!?`, `...`, `zzz`,
  `enfado`, `sudor`, `idea`, `corazon`.
- **fx**: `lineas` (líneas de acción tipo manga), `zoom` (golpe de zoom), `temblor`, `flash`, `rojo`, `bn` (blanco y negro, para recuerdos), `fundido`.
- **sfx**: `boom`, `whoosh`, `pop`, `ding`, `golpe`, `sirena`, `error`, `dinero`, `grillos`, `latido`, `suspenso`,
  `campana`, `toc`, `risa`, `fallo`, `exito` (lista o `{"nombre": "boom", "t": 0.5, "vol": 0.7}`).
- **Partículas**: `confeti`, `polvo`, `chispas`, `explosion`, `dinero`, `corazones`, `humo`, `lagrimas`, `estrellas`,
  `agua`, `fuego` (`en`: id o `[x,z]`/`[x,y,z]`, `duracion`, `cantidad`, `color`). Al correr sale polvo automáticamente.

- **Cámara segura**: cada escenario limita dónde puede ir la cámara (no atraviesa casas ni paredes). En `calle`
  usa `"dist": 0.7` en planos amplios (es estrecha). El plano `dos` es diagonal (`giro`, por defecto 40°) para que
  quepan dos personajes en vertical.
- **Actores**: `altura` sube al personaje (p. ej. `"accion": "sentado", "altura": 0.42` para sentarse en el sofá de `casa`,
  que está en x≈0.85, z≈-3.75). En primeros planos usa `angulo` entre -30 y 30 (más allá solo se ve pelo).

## Formato "paneles" (motivación / comparación)
Varios personajes afrontan el mismo reto a la vez, cada uno en su franja con etiqueta de color
(como "¿QUIÉN PUEDE LEVANTAR LA PUERTA?"). Escenario: pasillo con pinchos a la izquierda y puerta de metal a la derecha.
`python3 .claude/skills/shorts-bloques/scripts/panels.py guion.json salida.mp4 [--rapido] [--fotos carpeta]`
```json
{"formato": "paneles", "titulo": ["¿QUIÉN PUEDE", "LEVANTAR LA PUERTA?"], "duracion": 34, "musica": "epica",
 "final": "¿QUIÉN LO HIZO MEJOR?",
 "narracion": [{"t": 0.5, "texto": "Cuatro mentes. Una puerta."}],
 "paneles": [{"etiqueta": "Disciplina", "color": "#3d8bff", "personaje": {"pelo": "rapado"},
              "guion": [{"t": 0, "accion": "levantar", "x": 2.75, "puerta": 0.15, "en": 2},
                        {"t": 24, "puerta": 1.5, "en": 3, "dice": "¡Lo logré!", "particulas": "estrellas"}]}]}
```
Claves del `guion` de cada panel (se aplican en el segundo `t`; los números se interpolan durante `en` segundos):
`accion`, `cara`, `x` (posición; la puerta está en x=3.3), `puerta` (altura 0–2.5), `grieta` (0–3), `romper`,
`dice` (texto en el panel), `sfx`, `particulas`, `fx` (`temblor`, `rojo`, `flash`), `zoom` + `foco_x`/`foco_y`.
Acciones de esfuerzo: `levantar`, `levantar_fuerte`, `empujar`, `golpear`, `jadear`, `arrodillado` (+ todas las demás).
Idea de arquetipos: Motivación (empieza fuerte y abandona), Disciplina (lenta pero constante, gana),
Obsesión (se rompe a sí misma), Locura/Talento (atajo caótico), Pereza, Excusas, Miedo...

## Formato "reel al ritmo" (motivación con música del usuario)
Reel tipo «el que actúa vs. el perfeccionista», cortado al pulso de una canción. El que actúa da un mazazo a un
bloque de piedra en cada pulso; cada 4 golpes sale una estatua, cada una más pulida que la anterior (la última,
de oro). El perfeccionista dibuja planos, da un golpecito, no le convence y arranca el papel. Cortes, destellos,
temblor de cámara, contador y textos palabra a palabra caen en los pulsos; la caída (drop) coincide con el primer golpe.
1. Analiza la canción: `python3 .claude/skills/shorts-bloques/scripts/reel_ritmo.py --analizar cancion.m4a`
   → `periodo` (segundos por pulso), `primer_pulso`, `caida` (n.º de pulso del drop). Revísalo a oído o mirando la energía.
2. Guion (ver `ejemplos/reel_empieza_otra_vez.json`): `musica` (ruta del archivo que te pase el usuario),
   `musica_desde`, `periodo`, `primer_pulso`, `caida`, `compas` (pulsos por segmento, 8),
   `segmentos` (`"A"` = el que actúa, `"P"` = perfeccionista), `duracion`, `etiquetas`, `contador`, `personajes`
   (`accion`, `perfeccionista`), `textos` (`b0`/`b1` en pulsos; `palabra_a_palabra` añade una palabra por pulso;
   `resaltar`; `estilo: "pensamiento"` para frases en voz baja, con `\n` para partir líneas).
3. `python3 .claude/skills/shorts-bloques/scripts/reel_ritmo.py guion.json salida.mp4 [--rapido] [--fotos carpeta] [--desde s --hasta s]`
**Estilo palito (stickman):** `"estilo": "palito"` en el guion (o en un personaje) cambia los personajes de bloques por
palitos 3D: cabeza blanca grande con la cara de la skill stick-figure (ojos blancos con contorno, cejas y bocas
expresivas), extremidades blancas finas y torso "judía" del color de `color_camisa`. Accesorios: `bandana`
(`color_bandana`), `lentes`; `color_palito` cambia el blanco. Usan las mismas poses y objetos que los de bloques.
`"estilo": "palito2d"` (solo en `reel_ritmo.py`) dibuja los personajes como palitos **planos en 2D** encima del
escenario 3D, como los reels de stickman de referencia: una sola silueta blanca con un único contorno de tinta
(sin juntas), cabeza redonda sin cara, sombra suave y estela blanca al golpear. Mismo esqueleto y animación,
proyectados con la cámara.
**Escenario `estudio`** (`scripts/estudio.py`, el que usa `reel_ritmo.py`): taller de escultor de noche con modelos
procedurales detallados: bustos que se tallan de bloque a estatua en cada golpe (cara con nariz, cuencas, cejas,
orejas y rizos según la calidad), rocas facetadas, columnas estriadas, ventanales con arco, cipreses y ciudad
iluminada, cortinas, estanterías con jarrones torneados, mesa de herramientas, vigas y escalera. Texturas de piedra
procedurales (`piedra`, `losa`, `sillar`). En 2D: haces de luna, resplandor de llamas, motas de polvo, polvo,
chispas y destellos.
**Frases** (`"frases"`): 1-3 palabras en minúscula con Poppins Bold y contorno (estilo stick-figure), cada una entra
en un pulso (`b`) y dura hasta la siguiente (o `hasta`); `resaltar` pone palabras en amarillo; `tam`, `y`.
Escribe una historia que se entienda leída de corrido y que siga la energía de la canción: frases lentas en la intro,
cortas en la caída, el remate cuando la música baja.
Ejemplo: `ejemplos/reel_palitos.json`.
La música solo si la aporta el usuario (no uses canciones de los vídeos de referencia). La mezcla la hace ffmpeg en estéreo,
con fundido final. Los personajes pueden llevar `"hold"`: `martillo`, `cincel`, `lapiz` (además de los objetos de siempre).

### Reel visual sin texto: «los dos mineros» (`scripts/reel_minero.py`)
Cuenta la historia solo con imágenes, en corte transversal de la tierra (encaja con el formato vertical).
Dos palitos cavan al pulso de la canción: uno empieza a tope (dos golpes por pulso), se cansa y lo deja a 40 cm de
una cueva de diamantes que el espectador ve desde el primer plano; el otro da un golpe por pulso sin parar y en el
último rompe el techo de la cueva (destello, derrumbe, diamantes). La cámara sube desde la cueva al empezar y se
aleja al final para enseñar a los dos. Solo una frase al final (`frase_final`).
```
python3 scripts/reel_minero.py ejemplos/reel_mineros.json salida.mp4 [--rapido] [--fotos carpeta]
```
Usa el mismo pulso que `reel_ritmo.py` (`periodo`, `primer_pulso`, `caida` de `--analizar`). Para reels de este
tipo: menos texto, más imagen; la ironía tiene que verse (el espectador sabe algo que el personaje no).

**Formato «adictivo» (lo que funciona en estos reels):**
- Un corte cada 1-2 compases en la parte fuerte, cada plano con un movimiento propio (acercarse, deslizarse):
  primer plano, contrapicado, plano detalle del golpe, pantalla partida (los dos a la vez), plano holandés
  (inclinado), inserto de lo que el personaje no ve, plano general. Lista de planos en `SHOTS` (pulso, tipo,
  personaje, inclinación).
- Cada corte con una transición distinta que rota: barrido, zoom, glitch RGB, destello.
- Latido en cada pulso (zoom) y glitch en el primer pulso de cada compás; destello y líneas de acción en los
  momentos top (la caída, el sprint final, el clímax).
- Zona segura: rótulos al 10 % de alto, frases al 70 % (nada en el 20 % de abajo ni pegado a la derecha).
- Sin efectos de sonido por defecto: la gracia es la canción (`"efectos_sonido": true` para activarlos).

### ESTILO RECOMENDADO: reel cinemático en interior, «la forja» (`scripts/reel_forja.py`)
```bash
python3 scripts/reel_forja.py ejemplos/reel_forja.json salida.mp4 [--rapido] [--fotos carpeta] [--desde s --hasta s]
```
Es el estilo que pidió el usuario (sus vídeos de referencia): **escenario interior de noche visto de lado, como un
teatro**, luz de luna por la ventana, antorchas y fuego que iluminan de verdad, objetos escaneados reales, palitos 2D de
colores con contorno oscuro, **rótulo arriba a la izquierda con contador** y, a ratos, **pantalla partida** (arriba uno,
abajo otro) para comparar actitudes. Historia original: dos herreros; «MAÑANA EMPIEZO» hace planes y tira papeles,
«HOY» golpea el yunque al pulso; pasan las noches (la luna cruza la ventana, contador NOCHE n), la repisa se llena de
espadas; al final el que esperaba se levanta y su rótulo cambia a «HOY EMPIEZO».
- No copiar los vídeos de referencia plano a plano: mismo estilo y calidad, historia propia.
- Al usuario **no le gustan los moáis ni las islas**: no los uses salvo que los pida.

### Personajes limpios con IK (`scripts/palito.py`) — usar SIEMPRE en reels nuevos
El usuario quiere personajes **limpios, sin bultos** y animación **fluida, realista y con sentido**:
- Nada de aura, fantasmas de velocidad ni herramientas como cápsulas. Trazo de grosor constante, cabeza pequeña,
  contorno fino; capas de atrás a delante (brazo lejano, tronco, brazo cercano) y objetos dibujados como objetos
  (`martillo()`: mango de madera y cabeza rectangular; `tenazas()`, `lapiz()`).
- Se anima con OBJETIVOS en el mundo y IK de dos huesos (`esqueleto(P)`): pies plantados (no patinan), manos en
  sitios reales (sobre la barra del yunque, el papel, el borde de la mesa), rodillas y codos hacia su lado natural
  (`codo_r/l` = dirección del codo).
- Cada acción tiene anticipación, arco, aceleración y rebote; entre acciones, fundidos (`mezclar`, `ventana`, `kf`).
- **Perspectiva real** (`dibujar`): cada hueso es una cápsula cónica con el grosor de su profundidad (escorzo),
  muslo/brazo más gruesos que pierna/antebrazo, cabeza según su distancia, lado lejano más oscuro, brillo de
  volumen arriba a la izquierda y capas ordenadas por profundidad. Úsalo con planos en 3/4 (de frente y desde atrás),
  no solo de perfil, para que se note el volumen.
- **Movimientos RÁPIDOS y explosivos** (lo pide el usuario): arranque rápido y llegada suave (`explosivo`), acciones
  cortas (volteo ≈1,1–1,6 s, pasos de 0,5 s, reacciones de 0,6 s), sin tiempos muertos.
- **Movimientos SIEMPRE exagerados** (lo pide el usuario): anticipación grande (se arquea hacia atrás antes del
  golpe), aplastamiento y rebote del cuerpo en cada impacto, arcos amplios, suspiros profundos, lanzamientos con el
  cuerpo entero y celebraciones con salto (agacharse → saltar → aterrizar aplastándose). Exagerado pero con lógica.
  Nada aparece de la nada: si alguien coge un objeto, el objeto estaba antes en la escena.
- Objetos que se mueven con el personaje (neumático, caja…): una sola función da a la vez la matriz del objeto y los
  puntos de agarre, así las manos nunca se despegan. Si algo vuelca, gira sobre la arista que toca el suelo
  (dos pivotes) para no atravesar el suelo. El cuerpo sigue a las manos (se mete debajo, da pasos), no al revés.
- Reels de ejemplo: «La forja» (`reel_forja.py` + `anim_forja.py`) y «El neumático» (`reel_neumatico.py` +
  `anim_neumatico.py`: voltear un neumático gigante, caminar entre volteos, intento fallido, sentarse con el móvil,
  levantarse y celebrar). Cámara que sigue al personaje interpolando su avance (`cx(t)`).
- Ejemplo completo: `scripts/anim_forja.py` (herrero que golpea al pulso; pensador que escribe, arruga, lanza,
  se levanta apoyándose en la mesa y coge el martillo). Revisa poses en tiras de fotogramas antes de renderizar.

### Modo cine y escenarios (`scripts/cielo.py`, `scripts/escenarios.py`)
- `Renderer(W, H, samples=4, shadow_size=2048, tex_size=1024, max_layers=96)` y `R.set_hdri(cielo)` activan el modo
  cine: luz lineal, ambiente SH9 del cielo, sol con sombras, especular Fresnel, niebla, tonemap ACES.
  `env["luces"] = [((x, y, z), (r, g, b), radio), ...]` añade hasta 16 luces puntuales (velas, antorchas, fuego, destellos).
- `cielo.cargar_cielo(id_polyhaven)` para exteriores con HDRI; `cielo.cielo_sintetico(...)` para interiores y noche.
- `escenarios.Escenario`: `fijo` (mallas), `llamas` (luces que parpadean), `fuegos` (llamas 2D animadas), `haces`
  (rayos de luz), `polvo`; `esc.env(t)` da el entorno con las luces y `esc.post(img, vp, t, fov)` añade halos, rayos,
  llamas, motas, bloom y viñeta.
- Escenarios listos (todos de noche, vista lateral, cámara mirando a -z con el palito en z≈0):
  | función | qué es | zonas útiles (x) |
  |---|---|---|
  | `taller_noche(R)` | taller de escultor: piedra, columnas, ventana con luna, estanterías con jarrones, antorchas | 0 |
  | `forja_noche(R)` | herrería: A ventana + mesa con vela; B hogar con fuego, yunque, repisa de espadas | A −3,2 · B 3,2 |
  | `nave_noche(R)` | nave industrial: ladrillo, ventanales de acero, lámparas colgantes con cono de luz, neumáticos, estanterías | −4 · 0 · 4 |
  | `estudio_noche(R)` | habitación: escritorio con flexo y libros (A), sillón y planta (B), ventana con ciudad | A −2,3 · B 2,4 |
  | `azotea_noche(R)` | azotea con la ciudad detrás: murete, barandilla, guirnalda de bombillas, foco, depósito de agua | −3 · 3 |
  Cámara de referencia: `eye=(x, 2.0–2.3, 7–8.2)`, `tgt=(x, 1.8–2.25, 0)`, `fov=40`. Extras dinámicos de la forja:
  `luna(R, dyn, esc, u)`, `espada_colgada(R, dyn, k)`. Pruébalos con un fotograma suelto antes de animar.
- Materiales: `mat(R, textura_polyhaven, metros_por_tesela, tinte)` (triplanar); evita texturas muy oscuras
  (`stone_block_wall` se ve negra). `ph(R, out, id, x, y, z, yaw, escala)` coloca un modelo de Poly Haven apoyado.
- Pantalla partida: renderiza con `fov` doble (tan) y recorta la franja central de cada vista.

### Reel con humor y objeto protagonista: «el moái» (antiguo; al usuario no le gustó) (`scripts/reel_moai.py`)

```
python3 scripts/reel_moai.py ejemplos/reel_moai.json salida.mp4 [--rapido] [--fotos carpeta] [--desde s --hasta s]
```
- Un palito talla su propio moái en una isla; cuando se distrae o quiere rendirse, un moái viejo le echa
  «la mirada de moái» (zoom de golpe, viñeta, giro lento de la cabeza hacia cámara). Es el recurso cómico.
- El bloque cambia de forma por etapas al pulso (`moai_t0`…`moai_t5` en `esculturas.py`, mezcla SDF bloque→moái),
  con lascas que vuelan en cada golpe y que se acumulan al pie, polvo, chispas y onda en cada cambio de etapa.
- Pasan los días: la luz cambia (atardecer, día, noche con farol) y un contador «DÍA N» llega a 365 en la revelación.
- Final: revelación con destello, él se planta al lado con pose de moái y los moáis viejos giran la cabeza hacia él.
- Patrón reutilizable para otros objetos: «algo/alguien que juzga en silencio» + progreso visible por etapas.

### Calidad: reglas para que no haya errores de animación
- **Oclusión de los palitos 2D**: después de `draw_stick2d(capa, ...)` llama siempre a
  `capa = ocluir(capa, R, vp, fov, J, hold)` (reel_ritmo). Usa la profundidad del render 3D (`R.profundidad()`, necesita
  `ao>0`) para tapar el palito donde hay rocas, escaleras o bloques delante. Personajes pegados a una pared (escalada):
  `margen=0.55`.
- **Sin tirones**: envuelve la función de estado con `mezclar_poses(estado, cortes, 0.2)`; en cada corte de la historia
  la postura y la posición se funden en vez de saltar. Solo se permite un salto de posición si coincide con un corte de cámara.
- **Golpes con contacto real**: `pose_mazo` es para golpear cosas en el suelo; para una pared o una escultura usa
  `pose_tallar(t, hits, wl, imp=1.42)` (golpe horizontal a la altura del pecho). Coloca al personaje a la distancia
  `superficie - alcance` (mide la superficie en la malla) y saca chispas y lascas de la cabeza real del martillo
  (`hold[3]`, `hold[4]` de `stick_points` en el instante del golpe), nunca de un punto fijo.
- **Brazos visibles**: en poses vistas de espaldas o de frente con los brazos arriba, ábrelos en V (`shz_l/shz_r` ≈ 0,4–0,6);
  si no, quedan detrás de la cabeza y el palito parece manco.
- **Plano vertical estrecho**: a 3 m de distancia solo caben ±0,6 m de ancho. Encuadra el punto medio entre el personaje y
  lo que golpea, a 3,7–4,5 m.
- Nada de subir o bajar flotando: escaleras con `pose_trepar`, andamios y saltos con parábola y aterrizaje.

### Entornos realistas (`scripts/terreno.py`)
- `suelo(R, out, "leafy_grass", centro, tam, rep=2.6, tinte=(0.62, 0.76, 0.45), ondula=1.2, llano=12, calma=(x, z))`:
  textura fotográfica CC0 de Poly Haven repetida, con variación a gran escala en el shader (texemis=-2) para que no se
  note la repetición y colinas suaves lejos de la zona de acción. Texturas útiles en la cabecera del módulo
  (hierba, arena, tierra, roca, nieve, pared de mina). Se descargan una vez a `~/.cache/shorts-bloques/polyhaven_tex`.
- Zonas de trabajo con tierra pisada encima (`forest_ground_04`, `n=8`), playa con `coast_sand_01`.
- `hierba()` (modelos.py) ya dibuja matas realistas (`terreno.mata`): 42 hojas finas y curvadas; pon cientos.

### Tripo (generador de modelos por texto)
- Conectado por el plugin Tripo3d_MCP. Con el plan actual de la cuenta se pueden **generar** modelos (familia `hd`), pero
  **no exportarlos** (`model_export` no incluido), así que no se pueden descargar para la skill. Si se mejora el plan:
  `tripo_text_to_model` (hd, v3.1, face_limit ≈ 30000, texture) → `tripo_export_model` (glb) →
  `tripo_get_model_export` → descargar a `modelos/tripo/` → `modelos_ext.poner(R, out, ruta, M)`. Hará falta permitir
  el host de descarga de Tripo en la red del entorno.

### Modelos 3D (`scripts/modelos.py` y `scripts/modelos_ext.py`)

- **Quaternius «Ultimate Nature Pack» (CC0)**, incluido en `modelos/quaternius/` (OBJ + MTL, colores planos low-poly):
  pinos, árboles, abedules, arbustos, hierba, flores, rocas (con y sin musgo), tocones y troncos.
  Helpers: `pino`, `arbol`, `arbusto`, `hierba`, `piedra(..., tinte=)`, `tocon`, `tronco_caido`.
  `tinte` recolorea solo las partes grises (la roca) y deja el musgo.
- **Poly Haven (CC0)**, escaneos con textura real: `prop(R, out, "wooden_lantern_01", M)`. Se descargan la primera
  vez a `~/.cache/shorts-bloques/polyhaven` (necesita `api.polyhaven.com` y `dl.polyhaven.org` en la red).
  Útiles: `picke_dirty_01`, `wooden_lantern_01`, `wooden_bucket_01`, `wooden_crate_01`, `barrel_03`, `wooden_ladder`,
  `rock_07`, `tree_stump_01`, `fern_02`. Lista completa: `https://api.polyhaven.com/assets?t=models`.
- Procedurales (sin dependencias): `acantilado` (pared con relieve), `montana`+`nieve`, `nube`, `mastil`+`banderin`,
  `farol`, `carretilla`, `roca_cincelada`. Si faltan los modelos externos, los helpers vuelven a estos.
- Requiere `pip install trimesh scipy`. Evita modelos de estilo cúbico/vóxel.

**Biblioteca de modelos para próximos vídeos** (vistas previas en `modelos/catalogo/`):
- `props.py`: 66 objetos procedurales propios, por categorías (`CATALOGO`): tesoro (cofre, monedas, gemas, llave,
  corona, regalo), logros (trofeo, medalla, podio, estrella, meta, diana, corazón, globo), esfuerzo (pesas, escaleras,
  bici), estudio/trabajo (libros, pizarra, portátil, móvil, bombilla, reloj de arena, despertador, mesa, silla, cama),
  herramientas (pala, martillo, yunque, vagoneta, vías, mina) y pueblo (cabaña, tienda, valla, carteles, banco, farola,
  barril, pozo, molino, puesto, coche, hoguera), más seta, flor, nube de lluvia, sol y cohete.
  `poner_obj(R, out, "trofeo", M, colores={"oro": "#c9ced8"})` — cada pieza tiene nombre para recolorearla.
- `modelos/quaternius/`: los 150 modelos del pack de naturaleza (árboles en 4 estaciones, palmeras, cactus, sauces,
  rocas con musgo/nieve, plantas, trigo, maíz, nenúfar...). `modelos_ext.poner(R, out, "Willow_Autumn_2", M)`.
- Poly Haven: `catalogo.py polyhaven` muestra los ids probados (rocas escaneadas, faroles, cubos, cajas, barriles,
  escalera, herramientas, mesas, farola, boca de incendios...); se descargan solos al usarlos.
- `esculturas.py`: 58 objetos esculpidos con SDF + marching cubes (formas suaves y detalladas, con materiales con
  nombre). Reales y con gracia: moái (de cuerpo, con sombrero y solo la cabeza), pato y pollo de goma, gnomo, flamenco,
  retrete, bañera, caca con ojos, gafas de sol, sombrero de copa, bomba, calavera; comida (plátano, piña, sandía, donut,
  hamburguesa, huevo frito, helado, tarta, calabaza); casa (tostadora, tele antigua, sofá, nevera, piano, reloj de pared,
  extintor, semáforo, cono de tráfico); metáforas para historias de superación (tortuga, conejo, caracol, brote, roca de
  Sísifo, muro de ladrillos, espada en la piedra, escudo, ancla, antorcha, rey de ajedrez, dado, cerebro, pesa de una
  tonelada, pesa rusa, yunque, zapatilla, micrófono, megáfono) y dinero (fajo, lingotes, bolsa).
  Se usan igual: `poner_obj(R, out, "moai", T(x, 0, z) @ S(2, 2, 2))`. La primera vez cada uno tarda unos segundos en
  generarse y se guarda en `~/.cache/shorts-bloques/sdf`. Requiere `pip install scikit-image`.
  Para crear uno nuevo: función con `Escultura(lo, hi)`, `.mat(nombre, color)`, y `U` (unir), `D` (restar), `I`
  (intersecar), `P` (pintar), `X` (relieve) sobre primitivas `esf, eli, caja, cap, cono_r, cil, toro, cadena`.
- `python3 scripts/catalogo.py props|quaternius|polyhaven salida.jpg [ids...]` regenera las hojas de contacto.

### Reel con varios personajes: «la escalada» (`scripts/reel_escalada.py`)
Cinco palitos de colores escalan una pared de montaña al pulso. Cada uno abandona por un motivo que se ve
(el distraído con el móvil, el miedoso que mira abajo y baja, el que se compara y se sienta, el impaciente que se
cae y queda mareado); el constante sube un paso por pulso y llega a la cima en el clímax (bandera, amanecer, aura
dorada). El aura es la motivación: se apaga al rendirse. Mismo formato que los mineros, más un mosaico 2x2 con los
cuatro que se rindieron y un altímetro con un punto por personaje.
```
python3 scripts/reel_escalada.py ejemplos/reel_escalada.json salida.mp4 [--rapido] [--fotos carpeta]
```
Para más personajes: cada uno con su color, su carril, su nombre y un motivo visual distinto; que el rótulo
aparezca en cada primer plano y que el espectador vea a todos juntos al final.

## Gráficos

- Iluminación: sol con halo, sombras suaves (PCF), oclusión ambiental (SSAO), luz de relleno de cámara, rim light, niebla y bloom.
- Profundidad de campo automática: en `cara` el fondo se desenfoca fuerte, en `hombro`/`medio`/`picado` algo menos; en planos abiertos nada. Se ajusta por guion (`desenfoque`) o por plano (`"camara": {"plano": "cara", "desenfoque": 0.5}`).
- Los exteriores (barrio, parque, bosque, templo) tienen montañas low-poly nevadas en el horizonte, hierba en matas, flores, arbustos (algunos con bayas), helechos en el bosque. Las casas llevan canalones, jardineras con flores, luz de porche y buzón.
- Los personajes tienen manos con pulgar, cinturón con hebilla, cuello y puños de la ropa, suela y cordones. Color del cinturón: `"cinturon": "#hex"` en el personaje.

## Consejos de estilo (lo que funciona en este formato)
- Narrador en primera persona ("En mi ciudad…", "Ayer me pasó…") y frases que cortan con suspense.
- Primeros planos de caras con expresiones exageradas (`shock`, `miedo`, `risa`) en los momentos clave.
- Resalta 1–2 palabras por línea con color; usa `boom` + `zoom` solo en los golpes fuertes (no en todas).
- Historia/parodias: personajes con `corona`, `casco`, `traje`; lugares `calle`/`parque`; narra con humor y datos reales.
- Revisa siempre los fotogramas del borrador antes del render final.

## Créditos
El efecto de romperse en bloques, las caras `de_lado`/`incomodo`/`mareado`/`mueca`, las poses `encogerse`/`panico`/`agitarse`
la transición en barrido y la cara/proporciones del estilo palito (skill stick-figure) están adaptados de [claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills)
(Artem Novitckii, licencia MIT), reescritos para este motor. `scripts/vendor/openai_speech/` es la CLI de la skill
"speech" de [openai/skills](https://github.com/openai/skills), sin cambios (Apache 2.0).

## Archivos
- `scripts/render_short.py` — guion → vídeo (cámara, línea de tiempo, subtítulos, mezcla de audio)
- `scripts/engine.py` — motor 3D (mallas, sombras, cielo, iluminación)
- `scripts/world.py` — personajes, caras, ropa, escenarios y props
- `scripts/particles.py` — partículas y clima
- `scripts/audio.py` — voces Piper, música sintetizada y efectos
- `scripts/panels.py` — formato paneles (motivación)
- `scripts/reel_ritmo.py` — reel al ritmo de la música (análisis de pulso + render)
- `ejemplos/` — guiones de ejemplo: `leer_es_ilegal.json` (historia), `fruta_ancestral.json` (poderes/anime),
  `motivacion_puerta.json` (paneles), `no_hagas_push.json` y `por_que_no_push.json` (explicador con razones,
  transiciones en barrido y personaje que se rompe en bloques), `jonathan_push_saga.json` (oficina, servidores en llamas,
  voces de OpenAI con emoción por línea), `el_elegido.json` (aventura de poderes con villano, 68 s),
  `reel_empieza_otra_vez.json` (reel al ritmo: el que actúa vs. el perfeccionista, 34 s),
  `reel_palitos.json` (el mismo reel con palitos 2D)
- `scripts/terreno.py` — suelos con texturas reales y hierba realista
- `scripts/reel_forja.py` — reel cinemático «la forja» (estilo recomendado)
- `scripts/escenarios.py`, `scripts/cielo.py` — escenarios interiores y modo cine
- `scripts/reel_moai.py` — reel del moái (antiguo)
- `scripts/reel_escalada.py` — reel de cinco escaladores (varios personajes, mosaico, altímetro)
- `scripts/reel_minero.py` — reel visual de los dos mineros (corte de la tierra, textura `tierra`)
- `scripts/modelos.py`, `scripts/modelos_ext.py` — modelos 3D (procedurales, Quaternius y Poly Haven)
- `modelos/quaternius/` — pack de naturaleza CC0 de Quaternius (150 modelos)
- `scripts/esculturas.py` — 58 objetos esculpidos (SDF): moái, pato de goma, comida, metáforas...
- `scripts/props.py` — 66 objetos procedurales propios; `scripts/catalogo.py` — hojas de contacto
- `scripts/estudio.py` — estudio de escultor: mallas procedurales (bustos, rocas, torneados) y escenario
- `fuentes/` — Lilita One y Poppins Bold (licencia OFL; Poppins viene de la skill stick-figure)
