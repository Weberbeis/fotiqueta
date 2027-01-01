# Fotiqueta – Limpiar carpeta

*Parte 12 del manual · volver al [índice](00_Uebersicht.md)*

## Página «Comprobar carpeta»

El primer paso con una carpeta nueva: **Iniciar comprobación** lee la carpeta de fotos con sus subcarpetas y le dice qué hay que
hacer antes de etiquetar. **Solo lee**; no necesita la IA y se puede **Detener** en cualquier momento.

| Punto | Qué se comprueba | Botón |
|---|---|---|
| Archivos duplicados | Fotos y vídeos idénticos, también en carpetas distintas | **Ver duplicados …** |
| Misma imagen, otros datos | La misma imagen JPEG en la que solo cambian los datos. Al lado se indica qué es diferente, p. ej. «diferente: etiquetas, lugar». Cuál se queda lo decide usted en la ventana «Revisión posterior» (grupo «Misma imagen», más abajo). | **Comparar …**, **Ver en el editor** (muestra solo esas fotos; **Esc** vuelve a mostrarlas todas) |
| Nombres de archivo | Nombres que «Limpiar carpeta» ordenaría | **Limpiar carpeta** |
| Lugar | Fotos sin GPS que tampoco tienen un lugar indicado, ni en la foto ni en los datos de carpeta. Si lo indica antes de la pasada, la IA ya lo conoce al describir. Solo vale para fotos sin GPS; los datos GPS existentes no cambian. | **Indicar lugar …** |
| Etiquetas | Fotos sin etiquetas y sin descripción | **Etiquetar fotos** |

**Ver duplicados …** toma los pares que ha encontrado la comprobación y abre directamente la ventana **Revisión
posterior** en «Duplicados», sin una segunda búsqueda. En el asistente «Limpiar carpeta», el paso 1 cuenta entonces como
hecho.

**El resultado queda guardado** para cada carpeta de imágenes, también después de reiniciar («Comprobado el …»). Si
borra algo o lo marca como revisado en «Revisión posterior», la página actualiza los números por sí sola. En la barra
lateral, «Comprobar carpeta» muestra un **!** mientras queden puntos pendientes; al pasar el ratón por el número de
«Limpiar carpeta» se ve de qué se compone. También se pueden comprobar carpetas que solo contienen vídeos.

**Cómo transcurre la comprobación:** la línea de estado muestra «parte 1 de 3» (leer archivos, leer fotos, comparar) y
el tiempo restante de esa parte. Al comparar, el tiempo restante se basa en la cantidad de datos (los vídeos grandes
tardan más) y ya no salta de «casi listo» a minutos. Fotiqueta lee rápido las fotos de móvil más recientes, porque solo
necesita los datos del principio del archivo. A la izquierda está **Iniciar comprobación** (después **Comprobar de
nuevo**), durante la comprobación **Pausa** y, en la pausa, **▶ Continuar**; a la derecha, **■ Detener**. La pausa se
detiene entre dos archivos y no cuenta para el tiempo restante ([Interfaz](03_Oberflaeche.md), «Iniciar, pausa y
detener»).

Arriba está la **recomendación**: qué primero y qué después. El botón del siguiente paso es azul. Si después se renombra, etiqueta u ordena algo, se indica
«compruebe de nuevo». Las fotos que están solo en la nube se cuentan, pero no se descargan ni se comprueban. Las listas
completas están en el registro.

## Página «Limpiar carpeta»

Mejor **antes** del primer etiquetado y antes de buscar caras y mascotas. La página es un **asistente** con cuatro pasos
y un final: **1 Buscar duplicados**, **2 Limpiar nombres de archivo**, **3 Crear estructura de carpetas**, **4 Ver lo que
queda**. En el primer inicio y antes de etiquetar una carpeta nueva con nombres poco limpios, Fotiqueta lo recuerda. Si
las fotos ya tienen datos de caras o mascotas, avisa antes de renombrar. La página tiene abajo su propio registro.

- A la **izquierda** está la tarjeta **Pasos** como lista de control: ▶ para el paso actual, ✓ para los terminados y
  ○ para los pendientes, con el resultado debajo (p. ej. «1.204 archivos renombrados»). Un clic salta a un paso terminado
  o al primero pendiente; los pasos posteriores aparecen en gris hasta que los anteriores estén terminados u omitidos.
  Debajo están las **opciones elegidas**.
- A la **derecha** aparece siempre solo el paso actual («Paso N de 4») con una frase, sus opciones y el **cuadro del
  plan**: arriba **Crear plan** (no cambia nada) y **Abrir plan**; debajo, el resultado como distintivo de color: verde ✓
  «nada que hacer», azul ● lo que haría el plan («Todavía no se ha cambiado nada»), amarillo ● algo que conviene revisar.
  El distintivo indica también el paso siguiente; para ello ya no hay mensajes sueltos.
- **Abajo** solo están **← Atrás**, **Aplicar y seguir →** (o **Siguiente →** si no hay nada que hacer) y, a la derecha,
  **Saltar paso**. El azul marca siempre la acción posible en ese momento: primero «Crear plan» y después «Aplicar y
  seguir →».
- Fotiqueta recuerda el **paso de cada carpeta de imágenes**. Las **opciones** (profundidad de las carpetas, vídeos,
  casillas), en cambio, valen para todas las carpetas de imágenes y se quedan como las eligió la última vez, también
  después de reiniciar y de «Empezar de nuevo».
- **Abajo del todo**, en todos los pasos, está la fila **Limpieza** con tres botones (véase «Limpieza» al final de esta parte).

**Primero el plan, después ejecutarlo:** «Abrir plan» y «Aplicar y seguir →» solo valen mientras el último plan creado
corresponda a este paso y a la selección. Si después cambia algo –una casilla, la profundidad de las carpetas, la opción
de los vídeos o la carpeta de imágenes–, el cuadro del plan indica «vuelva a crear el plan». Al ejecutar, Fotiqueta vuelve a calcular el plan por seguridad (solo vuelve a leer los archivos nuevos y los modificados) y pregunta antes; todo se puede deshacer.

> **Consejo:** la primera vez, pruébelo con una **copia** de la carpeta.

### Paso 1 – Buscar duplicados

Encontrar primero los archivos idénticos, antes de renombrar y ordenar. **Buscar duplicados** no cambia nada; lo
encontrado se decide en la ventana **Revisión posterior**.

**Buscar duplicados …** encuentra fotos y vídeos **idénticos**, también en carpetas ya ordenadas (p. ej.
`IMG_20170731_135258.jpg` e `IMG_20170731_135258_1.jpg` porque una foto se subió dos veces). Una pregunta permite
elegir:

| Opción | Qué se busca |
|---|---|
| **Solo en la misma carpeta** | archivos idénticos en la misma carpeta: el caso más frecuente |
| **También entre carpetas** | además, la misma foto en carpetas distintas de toda la carpeta de imágenes. Cuidado: un álbum o una carpeta para un pedido de fotolibro a veces contiene copias a propósito. |

**Idénticos** significa byte a byte. En las fotos JPEG solo no cuenta la marca de tiempo que los programas ponen al escribir
etiquetas; así, dos fotos iguales siguen siendo duplicados aunque ambas hayan recibido las mismas etiquetas una tras otra.

Fotiqueta compara primero el tamaño y solo lee por completo los archivos del mismo tamaño; la línea de progreso muestra
cuánto lleva. En cada grupo de archivos idénticos se queda uno (reglas más abajo). Los demás aparecen en el paso 4 y en la ventana «Revisión posterior» en el
grupo **Duplicados**. La búsqueda no cambia nada; una nueva búsqueda sustituye la lista anterior (`Duplikate.csv` en la
carpeta de registros). No se comparan archivos que no sean fotos o vídeos, archivos vacíos ni copias en conflicto de
sincronización (tienen su propio grupo). Los archivos que solo están en la nube (OneDrive/Nextcloud «solo en línea»)
no se comparan, porque si no Windows los descargaría primero; el mensaje indica cuántos son.

La pregunta nombra las subcarpetas que se revisan. Antes de comparar, el cuadro muestra p. ej. «15.962 archivos revisados;
de ellos se comparan 2.087 posibles duplicados.» y, durante la búsqueda, «Buscando …». Junto a **Revisar …** aparecen
entonces **Pausa** y **■ Detener**; Detener cancela y se conserva la lista de la última búsqueda terminada. Después, el
distintivo dice «No se han encontrado duplicados (N fotos/vídeos revisados)» (verde) o «N duplicados encontrados; decida en
«Revisar»» (amarillo). Mientras queden duplicados pendientes, **Revisar …** aparece en azul en lugar de «Siguiente →»;
una vez resueltos, **Siguiente →** lleva al paso 2. «Siguiente →» sin búsqueda omite el paso.

#### ¿Cuál de los archivos idénticos se queda?

Decide la primera regla en la que los archivos se diferencian:

| Regla | Ejemplo: se queda | Duplicado |
|---|---|---|
| 1. Nombre **sin sufijo** como `_1`, ` (2)` o ` - Copia` | `Foto.jpg` | `Foto (1).jpg` |
| 2. **Nombre más corto** | `IMG_2041.jpg` | `Viaje_IMG_2041.jpg` |
| 3. **Carpeta menos profunda** | `2020\01\clip.mp4` | `2020\01\Videos\clip.mp4` |
| 4. **Alfabeto** (toda la ruta) | `Excursión\Jardín.jpg` | `Viaje\Jardín.jpg` |

**La fecha no cuenta.** El archivo que se queda se llama «original» en el programa; eso no dice si es la primera toma.
Las reglas valen para «Comprobar carpeta», «Buscar duplicados» y «Revisión posterior»; en los hallazgos de «Crear
estructura de carpetas» se queda el archivo de la carpeta de destino. ¿Prefiere conservar el otro archivo? Use
**Conservar este …** en la ventana «Revisión posterior».

### Paso 2 – Limpiar nombres de archivo

Ordena los nombres de los **archivos de imagen y vídeo** en la carpeta de imágenes con sus subcarpetas (JPG, PNG, HEIC,
WebP, TIFF, formatos RAW como DNG/CR2/CR3/NEF/ARW, vídeos como MP4, MOV, AVI, MKV, MPG, VOB, TS, FLV, WebM y otros). **Los
nombres de carpeta, otros archivos (PDF, documentos …) y la extensión no cambian**: `.JPG` sigue siendo `.JPG`.

| Regla | Ejemplo |
|---|---|
| Se quitan los contadores «(número)», también varios. Solo paréntesis con cifras. | `IMG_1234 (1) (1).jpg` → `IMG_1234.jpg` |
| Los paréntesis con texto se quedan | `Foto (copia).jpg` → `Foto_(copia).jpg` |
| Los espacios (también varios) se convierten en un «_» | `Vacaciones   001.JPG` → `Vacaciones_001.JPG` |
| Desaparecen los espacios alrededor de un guion | `Foto - Copia.jpg` → `Foto-Copia.jpg` |
| Los «_» dobles se convierten en uno y desaparecen los del principio y el final | `IMG__0815.jpg` → `IMG_0815.jpg` |
| Cifras, fecha y hora se quedan | `IMG_20200218_170855 1.jpg` → `IMG_20200218_170855_1.jpg` |
| Si el nombre ya existe, se numera; **nunca se sobrescribe** | `Foto (1).jpg` → `Foto_1.jpg`, si está ocupado → `Foto_2.jpg` |
| Las copias en conflicto de sincronización no se renombran, solo se enumeran, para resolverlas en la ventana «Revisión posterior» (paso 4) | `Foto (# Name clash … #).jpg`, `Foto (conflicted copy 2026-01-13 …).jpg`, `Foto.sync-conflict-…jpg` |

**Caracteres especiales:** salvo los espacios y los contadores, todo se queda como está: diéresis, ß, acentos, ñ, `&`,
`,`, `'`, `+`, `-`, `.`, `!` y paréntesis con texto. Ejemplo: `Saludos de Pueblo Ejemplo.jpg` →
`Saludos_de_Pueblo_Ejemplo.jpg`. Para Windows, el almacenamiento en la nube y los gestores de fotos no es ningún problema.

Una casilla amplía este paso (aquí los vídeos solo se renombran, nunca se mueven; eso lo hace el paso 3):

| Casilla | Efecto |
|---|---|
| **Nombres de cámara simples según la fecha de captura** | `IMG_4201.jpg` → `IMG_20230319_075421.jpg` (como en las fotos de Android). Solo nombres que consisten **por completo** en un número de cámara (`IMG_1234`, `DSC_1234`, `DSCF1234`, `P1010001` …); los nombres propios como `Vacaciones_Creta_12` se quedan. Solo fotos sueltas (JPG, JPEG, HEIC); las **ráfagas** (varias fotos en el mismo segundo) y las **Live Photos** (vídeo con el mismo nombre al lado) se quedan, igual que las fotos sin fecha de captura. Una **copia** sigue a su original: `DSC08425 - Kopie.jpg` pasa a ser `IMG_…_Kopie.jpg`. |

**Los informes CSV nuevos** empiezan por «_» (`_Tagging_Auswertung_…`, `_Tagging_Vergleich_…`,
`_Modellvergleich_Uebersicht.csv`) y en el Explorador, ordenados por nombre, aparecen antes de las fotos. Este paso
renombra también los informes antiguos sin «_» mientras esté marcada **«Poner «_» delante de los informes
antiguos y del registro de IA»** (por defecto), y un registro de IA con el nombre anterior (`Fotiqueta_KI_Tags.json`).

Botones: **Crear plan** (no cambia nada, el distintivo indica el número), **Abrir plan** (CSV con nombre antiguo y nuevo, motivo y, si
un nombre ya estaba ocupado, si ambos archivos son **idénticos byte a byte**), **Aplicar y seguir →** (con pregunta). El
registro de IA y la lista de fotos problemáticas se ajustan automáticamente a los nuevos nombres (con copia previa),
también los de carpetas superiores, si antes etiquetó desde una carpeta más alta y ahora solo limpia una subcarpeta. Los
cambios de nombre cuyo destino justo queda libre (p. ej. `IMG_0001 (1).jpg` → `IMG_0001.jpg` mientras `IMG_0001.jpg` se
renombra por fecha) funcionan sea cual sea el orden.

### Paso 3 – Crear estructura de carpetas

Ordena las fotos y vídeos **sueltos** que están directamente en la carpeta de imágenes en carpetas de fecha según su
fecha de captura. La opción **Carpetas:** fija la profundidad:

| Carpetas | Ejemplo |
|---|---|
| **AAAA** | una carpeta por año: `2024` |
| **AAAA\MM** (por defecto) | año y dentro una carpeta por mes: `2024\07` |
| **AAAA\MM\DD** | año y mes, y dentro una carpeta por día: `2024\07\15` |

La opción queda guardada y vale para todas las carpetas de imágenes. Las carpetas con nombre propio (p. ej. «2016-06-18
Excursión») y su contenido no cambian. Sin fecha de captura, el archivo se queda donde está (a propósito no se usa la
fecha del archivo) y aparece en la lista del paso 4. Las fotos ya bien ordenadas no se tocan.

Los **vídeos** tienen su propia opción, solo aquí; vale para toda la pasada:

| Vídeos | Efecto |
|---|---|
| **con las fotos** (por defecto) | Los vídeos sueltos van a la subcarpeta «Videos» de su carpeta de fecha, junto a las fotos: `2024\07\Videos\clip.mp4`. |
| **en la carpeta de vídeos propia** | Los vídeos salen de la carpeta de imágenes y van a carpetas de fecha dentro de la carpeta de vídeos propia: `Videos\2024\07\clip.mp4`. Así los vídeos grandes ya no viajan con las fotos al copiarlas, hacer copias de seguridad o sincronizarlas. Se propone una carpeta «Videos» **junto a** la carpeta de imágenes; con **Elegir carpeta …** vale cualquier otra, también en otra unidad, salvo dentro de la propia carpeta de imágenes o una unidad entera. Entre unidades distintas primero se copia el archivo, se comprueba su tamaño y se graba la copia de forma segura; solo entonces se quita el original. Si no se consigue, el original se conserva. |
| **no tocar** | Los vídeos se quedan donde están. |

Los vídeos de carpetas con nombre propio se quedan donde están; la fecha del archivo se conserva.

**Los vídeos nunca se mueven sin que usted lo note:** el plan indica cuántos son y la pregunta los muestra en
amarillo, p. ej. «12 vídeos se moverán a subcarpetas «Videos» junto a las fotos.» Si antes eligió una carpeta de
vídeos propia que ahora no está seleccionada, también se indica.

El vídeo de una **Live Photo** se queda siempre con la foto (misma carpeta, mismo nombre).

**Cambiar la profundidad más tarde:** una estructura ya creada se puede reorganizar, p. ej. de `AAAA\MM` a `AAAA\MM\DD`
o al revés. Para ello el paso 3 reordena también las **carpetas de fecha** existentes (`AAAA` directamente en la carpeta
de imágenes, dentro `MM`, dentro `DD`, cada una con «Videos»), pero solo si su nombre coincide con las fotos que
contienen: al menos el 80 % de las fotos y vídeos con fecha de captura deben corresponder al nombre de la carpeta. Por
eso una carpeta «2020» llena de fotos escaneadas de 2015 se queda, igual que una «08» directamente en la carpeta de
imágenes; la salida indica esas carpetas. Las fotos sueltas con otra fecha dentro de una carpeta que sí coincide se
quedan donde están y aparecen en el paso 4. Una carpeta de fecha con **[datos de carpeta](06_Tag_Editor.md)**
se queda siempre: esos datos solo valen para ella.

La pregunta indica cuántos archivos de carpetas de fecha existentes se reordenan. Las carpetas de fecha que quedan
vacías se eliminan (aunque un programa de sincronización las haya marcado como de solo lectura); deshacer las vuelve a crear. El registro de
IA y la lista de fotos problemáticas se mueven con ellas: una entrada siempre acaba donde Fotiqueta la busca en la
próxima pasada, si hace falta en un registro de IA nuevo en la carpeta de imágenes. El resultado dice «Ordenados: 142»;
al deshacer, «Recuperados: 142».

**Borrar carpetas vacías** (casilla en el marco «Carpetas», junto a la profundidad, activada por defecto): después Fotiqueta borra todas las
carpetas vacías de la carpeta de imágenes, también las que ya estaban vacías, las que tienen nombre propio y las que
solo contienen `Thumbs.db` o un índice de contenido. Una carpeta con `desktop.ini` se conserva (guarda p. ej. el nombre visible y el icono de «Mis
imágenes»), igual que la propia carpeta de imágenes, las carpetas ocultas y los vínculos. El cuadro del plan y «Abrir
plan» indican antes las carpetas; la pregunta muestra las de nivel superior con el símbolo de carpeta («y N más; «Abrir
plan» las muestra todas»). Si no hay nada que ordenar pero sí carpetas vacías, Fotiqueta pregunta **«¿Borrar ahora las
carpetas vacías?»** con el botón **Borrar**. «Deshacer el último cambio» vuelve a crear las carpetas.

Si en la carpeta de destino ya está **el mismo archivo** (mismo nombre, mismo contenido; p. ej. porque el móvil
subió una foto por segunda vez), ya no se coloca al lado como segunda versión con `_1`: se queda donde está, la salida
indica el número y aparece en el paso 4 como **duplicado**. Con el mismo nombre y otro contenido se sigue añadiendo el
sufijo `_1`.

Lo mismo vale para los vídeos: si en la carpeta «Videos» ya está el mismo vídeo, Fotiqueta no coloca un `…_1` al lado;
se queda donde está y aparece como **duplicado** en el paso 4 y en la ventana «Revisión posterior».

En el **plan** de este paso, Fotiqueta lee primero las fechas de captura de todas las fotos y vídeos. En carpetas
grandes, la línea de progreso muestra cuánto lleva y el tiempo restante aproximado, p. ej. «Leyendo fechas de captura:
600 de 1.800 archivos · quedan aprox. 3 min». Si las fotos de una carpeta en la nube solo están en línea, Windows las
descarga primero, lo que tarda más.

**Si la propia carpeta de imágenes es una carpeta de fecha** (p. ej. `2026\12`), el paso 3 no crea otra dentro: las fotos
que corresponden se quedan donde están y con AAAA\MM\DD solo se crean las carpetas de los días (`2026\12\05`). El mensaje
del plan indica las subcarpetas reales.

Si no hay nada que ordenar, el cuadro del plan indica el motivo, p. ej. que las fotos solo están en subcarpetas con nombre propio
o que las fotos sueltas no tienen fecha de captura.

Botones: **Crear plan** (no cambia nada), **Abrir plan** (también con la lista de carpetas vacías), **Aplicar y seguir →** (con pregunta).

### Paso 4 – Ver lo que queda

Tras «Crear plan» en los pasos 2 y 3, este paso muestra lo que **no** se renombra ni se
ordena automáticamente: **copias en conflicto de sincronización**, **ráfagas**, **Live Photos**, **fotos sin fecha de
captura** (también una fecha imposible, como mes o día «00», de cámaras con el reloj mal puesto), copias cuyo original
se queda, **duplicados** (el mismo archivo ya está en la carpeta de destino) y fotos cuya fecha de captura **no coincide
con su carpeta de fecha**. El indicador amarillo dice cuántas hay de cada tipo; solo cuentan los archivos que aún existen y que usted no ha
marcado como revisados; cuando todo está hecho, se pone verde.

**Revisar …** (o un clic en el indicador) abre la ventana «Revisión posterior»: con ella lo resuelve todo con un clic, sin
lista ni Explorador. **Abrir lista** sigue mostrando como CSV las fotos que quedan.

### Final

El final resume la pasada: arriba, en negrita, el total («3 archivos cambiados, 0 errores» y, en su caso, «…, N carpetas
vacías borradas»; en verde, en amarillo si hay errores y, si no, en gris «No se ha cambiado nada») y, debajo, una línea por
paso con un signo: ✓ verde cambiado, ! amarillo errores, ● azul duplicados encontrados, ● amarillo archivos pendientes,
– gris omitido. Si fallan archivos (p. ej. bloqueados), el paso se queda con un «!» amarillo.

| Botón | Efecto |
|---|---|
| **Deshacer todo …** | Tras una pregunta, deshace todos los cambios de esta pasada, el último primero, también los cambios de nombre en «Revisión posterior». Las pasadas anteriores se conservan. |
| **Deshacer el último cambio** | Solo el último cambio (véase más abajo). |
| **Abrir carpeta de registros** | Plan, listas y registros para deshacer (véase más abajo). |
| **Empezar de nuevo** | Vuelve al paso 1; los cambios se conservan. |
| **Siguiente: etiquetar fotos →** | A la página «Etiquetar fotos». |

Si hay informes antiguos en la carpeta de imágenes, un cuadro azul ofrece **Limpiar informes antiguos …** (véase «Limpieza»).

### Ventana «Revisión posterior»

A la izquierda están los archivos agrupados por **tipo** y, debajo, las **carpetas en forma de árbol** (los niveles con
una sola subcarpeta se agrupan, p. ej. `2026\12`); arriba se pueden filtrar por tipo. Las copias en
conflicto aparecen abreviadas como «nombre original · conflicto de nombre el 13/01/2026». Un clic en un archivo muestra a
la derecha la **vista previa** (en las copias en conflicto, copia y original uno al lado de otro) y debajo el
**resultado**:

La ventana se abre con los **grupos plegados** y sin ningún archivo seleccionado. A la derecha se ve, para cada grupo,
qué significa, cuántos archivos y carpetas son, cuánto espacio se liberaría y qué hacer. Un clic en un grupo (o en ▷)
muestra sus archivos y los botones correspondientes; si vuelve a plegar el grupo, aparece de nuevo la explicación.

**Debajo de cada vista previa** está la carpeta del archivo como un pequeño árbol (en azul y negrita, lo que falta en
la otra ruta) y, debajo, **Mostrar en el Explorador**, también para el original. Con una carpeta entera aparecen a la
izquierda «Esta carpeta» y a la derecha «Originales», cada una con **Abrir la carpeta en el Explorador**.

**Un clic derecho** en un archivo o en una carpeta abre un menú con todo lo que se puede hacer allí. **Ayuda**, en el
menú, explica cada opción y, en los duplicados, las cuatro reglas.

**Después de cada decisión** ya está seleccionado el siguiente archivo del grupo. Un doble clic o la barra espaciadora
mantenida solo marcan un archivo.

Las **fotos** duplicadas y los **vídeos** duplicados aparecen en grupos propios; en los vídeos pone «Vídeo» en lugar de
«Foto», con la duración y una indicación para reproducirlo en lugar de una vista previa. **¿Por qué aparece aquí?**
indica también si el archivo viene de «Buscar duplicados» o de «Crear estructura de carpetas».

**Muchos duplicados a la vez:** un clic en un **grupo** o en una **carpeta** muestra, junto a «Abrir la carpeta en el
Explorador», el botón rojo **Mover los N duplicados a la papelera …** (todos los duplicados pendientes que contiene,
con sus subcarpetas). La pregunta indica el espacio que se libera y las carpetas afectadas; la contraparte de cada
duplicado se conserva y, antes de cada borrado, Fotiqueta vuelve a comparar los dos archivos byte a byte. Se borra en segundo plano con una barra de progreso, el tiempo restante y el botón **Detener**. Las carpetas que quedan vacías también se eliminan. **Ctrl+A** selecciona todos los archivos del grupo o de la carpeta
elegidos (nunca toda la lista). Cada traslado a la papelera, también los sueltos, queda registrado en la lista
`Papierkorb_<hora>.csv` de la carpeta de registros (carpeta, archivo, contraparte, hora).

**Eliminar una carpeta entera:** clic derecho en una carpeta → **Eliminar carpeta …** mueve a la papelera todos los
duplicados que contiene y después elimina la carpeta, pero solo si todo lo que contiene está duplicado. Si hay algo
más, la carpeta se queda; Fotiqueta indica los archivos y ofrece **Eliminar solo los duplicados …**.

- **¿Por qué aparece aquí?**, en lenguaje claro; p. ej., que al sincronizar llegó una foto con el mismo nombre y el
  programa de sincronización colocó al lado la segunda versión con el añadido. El añadido aparece debajo de la imagen.
- **Resultado de la comparación** como etiqueta con los colores de un semáforo – 🟢 igual, 🟡 solo en parte igual,
  🔴 distinto o falta el original – con una **recomendación** (fondo azul):

| Resultado | Significado | Recomendación |
|---|---|---|
| idéntica | igual byte a byte | borrar la copia |
| mismo contenido | imagen, etiquetas y todos los datos iguales; solo difieren identificadores internos que los programas de sincronización y las aplicaciones ponen de nuevo al guardar | borrar la copia |
| misma imagen, etiquetas o datos distintos | la misma foto, pero con otras etiquetas o descripción | conservar la versión con las etiquetas correctas |
| imagen distinta | otro tamaño de imagen u otros píxeles (¿editada?) | ver ambas en grande (doble clic) y, en caso de duda, conservar las dos |

- **Lista de comprobación:** contenido de imagen, tamaño de imagen, tamaño de archivo, fecha de captura, etiquetas,
  descripción, lugar, personas y valoración/marca, cada uno con ✓ igual, ✗ distinto o «no está en ninguno». Si hay diferencias,
  los valores aparecen debajo; en las etiquetas, cuáles están **solo en la copia** y cuáles **solo en el original**.

Botones en una copia en conflicto:

| Botón | Qué ocurre |
|---|---|
| **Borrar la copia** | la copia en conflicto va a la papelera de Windows y el original se queda |
| **Conservar la copia en vez del original** | el original va a la papelera y la copia recibe su nombre |
| **Conservar las dos** | la copia recibe un nombre propio (`IMG_…_1.jpg`) |

Se reconocen las copias en conflicto de los programas de sincronización habituales: añadido `(# Name clash … #)` y
`(# Edit conflict … #)`, **Nextcloud** `(conflicted copy …)`, **Dropbox** `(… conflicted copy …)` o `(Konfliktkopie …)` y
**Syncthing** `.sync-conflict-…`. Las copias que solo llevan añadido el nombre del ordenador (p. ej. `Foto-PC.jpg`) no se
pueden distinguir con seguridad de nombres normales y por eso no se reconocen.

### Ráfagas y otras fotos

En las **ráfagas**, las fotos del mismo segundo aparecen una al lado de otra. Fotiqueta las compara: si tienen el mismo
contenido, pone en rojo «Duplicada»; entonces envíe una a la papelera; si no, en amarillo «Ráfaga – tomas distintas». Si no, **Renombrar por fecha de todos modos** propone los
nombres nuevos (`IMG_20250614_152016.JPG`, `IMG_20250614_152016_1.JPG`; orden según la fracción de segundo o, si no, según
el nombre de archivo). Las fotos **sin fecha de captura** se pueden renombrar a mano con **Renombrar …**. Las **Live
Photos** se quedan a propósito como están; normalmente basta con marcarlas como revisadas.

Para todos los tipos hay **Abrir** (también doble clic en una imagen), **Mostrar en el Explorador**, **A la papelera**
(tecla Supr) y **Marcar como revisado** (barra espaciadora); los archivos marcados desaparecen de la lista y del número de
la página; «Volver a mostrar las revisadas» los muestra en gris. Un clic en una **carpeta** muestra un resumen con «Abrir
la carpeta en el Explorador». Si estrecha la ventana, la lista y las vistas previas se reducen a la
vez; no se puede estrechar más que la barra de botones.

Si una foto está en una **carpeta de fecha** pero su fecha de captura no coincide con ella (tipo «la fecha de captura no
coincide con la carpeta», paso 3), la ventana indica el **destino** debajo del resultado, p. ej. «Destino: 2020\02 (por
fecha de captura 2020-02-23)». **Mover a la carpeta de fecha** la pone allí: la carpeta se crea si hace falta, el vídeo
de una Live Photo va con ella y la estructura (año, mes, día, «Videos») sigue la de la carpeta en la que está la foto.
Si el **nombre del archivo lleva otra fecha** (p. ej. `IMG_20200413_…` con fecha de captura 23-02-2020), nunca se
mueve sin preguntar: usted elige «Por fecha de captura» o «Por nombre de archivo»; si el nombre coincide con la carpeta
actual, la segunda opción es «Dejarla aquí» y la foto cuenta entonces como revisada. Con **varias** fotos seleccionadas,
una pregunta muestra el resumen «archivo → destino»; las fotos con fechas contradictorias se quedan y se deciden una a
una. Si en el destino ya hay un archivo del mismo nombre y contenido, Fotiqueta ofrece mover la copia a la
papelera; con otro contenido, la foto recibe el sufijo `_1`.

#### Duplicados: conservar este, el otro o ambos

A la izquierda está el duplicado; a la derecha (en verde), el original, que se queda según las reglas del paso 1;
«¿Por qué se queda el original?» indica la regla.

| Usted quiere | Cómo se hace |
|---|---|
| borrar el duplicado | **A la papelera**; con varios archivos seleccionados se aplica a todos |
| conservar mejor la otra versión, p. ej. por su nombre | **Conservar este …** debajo de la versión que debe quedarse: mantiene su nombre y su carpeta; la otra va a la papelera después de una pregunta |
| conservar ambos | **Conservar ambos** en el centro: no se elimina nada, la pareja cuenta como revisada y no vuelve a aparecer tras una nueva búsqueda |
| hacerlo con varios archivos o con una carpeta entera | clic derecho → **Conservar … duplicados, eliminar los originales …** o, si deben quedarse todos, seleccionar los archivos y **Marcar como revisado** |

Antes de borrar, Fotiqueta vuelve a comprobar cada duplicado: si el archivo idéntico ya no está o ha cambiado
entretanto, se queda y se avisa; así nunca acaban las dos versiones en la papelera, aunque haya varias seleccionadas.

#### Grupo «Misma imagen»: la misma foto con otros datos

Aquí están las fotos cuya **imagen es igual** pero cuyas etiquetas o datos son distintos; las encuentra «Comprobar
carpeta». Las dos aparecen una al lado de otra, con las diferencias debajo. La propuesta «se queda» es la versión con
más datos. **Conservar este …** y **Conservar ambos** funcionan como con los duplicados.

- **Se comparan** las etiquetas con sus ramas, el título, la descripción y los comentarios (también los campos de
  Windows y el texto alternativo), el GPS con la altitud, el lugar, las personas, la fecha de captura, la valoración y
  la marca de color, la cámara y la exposición, el autor, el perfil de color y el giro.
- **Muchas a la vez:** el botón rojo **Eliminar … fotos con pareja completa …** solo toma las fotos cuya pareja
  contiene **todo** esto. La imagen y los datos se vuelven a leer justo antes; en caso de duda, la foto se queda. Las
  demás, revíselas una por una.
- **Etiquetar de nuevo:** la casilla **Borrar las etiquetas de la foto que se queda** en la pregunta (también con los
  duplicados) quita allí las etiquetas y la descripción para que la próxima pasada etiquete la foto de nuevo. Se
  conserva lo mismo que con «Borrar las etiquetas existentes …» (véase «Limpieza»), aquí también con copia de
  seguridad.

**Deshacer:** recupere lo borrado de la **papelera de Windows**. Los cambios de nombre los deshace **Deshacer el último
cambio** (abajo en la página), cada acción por separado y la más reciente primero; el registro de IA y las
fotos problemáticas se ajustan igual que al renombrar. Con «Conservar la copia en vez del original» son dos pasos:
deshacer el cambio de nombre y restaurar el original desde la papelera. Mientras hay una operación en curso, la ventana no
cambia nada.

### Deshacer

**Deshacer el último cambio** deshace la última ejecución del paso 2 o del paso 3, incluidos los vídeos movidos; las
carpetas que han quedado vacías se eliminan y las carpetas de fecha eliminadas al reordenar se vuelven a crear. Si
entretanto otro archivo ocupa un nombre antiguo, la foto se queda con el nombre nuevo, junto con su entrada en el
registro de IA, para que las etiquetas nunca se asignen a otro archivo. Tras liberar el nombre, simplemente vuelva a
pulsar; Fotiqueta recuerda en todos los intentos lo que ya se ha recuperado.

Si un archivo ya no existe en su sitio nuevo (borrado o movido a mano), Fotiqueta lo indica y lo quita del registro para
deshacer; los demás archivos y los pasos anteriores se pueden seguir deshaciendo. Si solo ocurre que la unidad no está
accesible en ese momento, la entrada se conserva para un intento posterior.

Si no se pudo adaptar el registro de IA (bloqueado en ese momento, corte de luz en mitad del cambio de nombres), Fotiqueta lo
hace más tarde: con el próximo plan, al aplicar o antes de la próxima pasada de IA sobre esa carpeta. Si indica el error
al deshacer, simplemente pulse otra vez «Deshacer el último cambio».

**Deshacer todo …** (en el final) deshace todas las ejecuciones de esta pasada, la más reciente primero. Si después
queda en la carpeta otro cambio posterior, Fotiqueta indica que primero hay que deshacerlo con «Deshacer el último
cambio».

Si en ese momento otro programa retiene un archivo (vista previa en el Explorador, un programa de sincronización), el cambio
de nombre, el traslado y el deshacer lo reintentan durante unos segundos.

> **Consejo para carpetas sincronizadas (nube, NAS con sincronización):** después de ordenar o deshacer, espere a que
> el programa de sincronización termine antes de iniciar la siguiente pasada. Con traslados muy seguidos, en una prueba
> un programa de sincronización devolvió algunos archivos a su sitio anterior. Otra opción es pausar un momento la sincronización.

**Abrir carpeta de registros** muestra en el Explorador la carpeta de esta carpeta de imágenes con el plan,
`Konfliktkopien.csv`, `Nicht_umbenannt.csv`, la lista de archivos marcados y todos los registros para deshacer, también de
cambios de nombre anteriores y de las acciones de la ventana «Revisión posterior»; está en
`%APPDATA%\Fotiqueta\Dateinamen_Protokolle\<nombre de carpeta>_<identificador>`.

### Limpieza

La fila **Limpieza** está abajo del todo en la página, en todos los pasos. Los tres botones buscan primero, después
muestran el número y preguntan; «Cancelar» está preseleccionado y el rojo significa que aquí se borra algo. Al borrar,
la barra muestra el progreso con el tiempo restante; debajo, a la izquierda, están **Pausa** y **■ Detener**. Mientras
«Revisión posterior» borra en segundo plano, aquí no se inicia nada.

| Botón | Qué se va | Qué se queda | Cómo recuperarlo |
|---|---|---|---|
| **Limpiar informes antiguos …** | informes y resúmenes de pasada anteriores | el informe más reciente, el registro de IA, los datos de carpeta | papelera de Windows |
| **Borrar las etiquetas existentes …** (rojo) | etiquetas, títulos y descripciones de todas las fotos de la carpeta de imágenes y sus subcarpetas, sean del programa que sean o suyas | GPS, lugar, fecha de captura, álbumes, personas, mascotas y pruebas de origen (Content Credentials) | página «Copias de seguridad»: antes se guarda una copia de cada foto |
| **Eliminar todo lo de Fotiqueta …** (rojo) | todo lo que Fotiqueta ha creado en la carpeta de imágenes: informes, resúmenes, índice, registro de IA, fotos problemáticas, datos de carpeta | fotos y vídeos con sus etiquetas, copias de seguridad, ajustes, listas para deshacer | papelera de Windows |

**Borrar las etiquetas existentes …** sirve para empezar de cero: la próxima pasada etiqueta estas fotos de nuevo. La
pregunta indica también cuánto espacio necesita la copia de seguridad. Las fotos que solo están en la nube se quedan
como están.

**Eliminar todo lo de Fotiqueta …** tiene dos consecuencias: sin el registro de IA, todas las etiquetas cuentan como
suyas; «Reemplazar etiquetas de IA anteriores» ya no funciona en estas fotos y la próxima pasada las etiqueta otra
vez. Además se pierden las etiquetas fijas, los álbumes y los lugares de los datos de carpeta que aún no estén en las
fotos. En una carpeta sincronizada (Nextcloud, OneDrive …) también se elimina allí.

**Limpiar informes antiguos …** en detalle: tras varias pasadas o comparaciones de modelos se acumulan muchos informes
CSV y resúmenes de pasada (`.html`) en la carpeta de imágenes. El botón muestra primero un plan con el motivo en el
registro; tras una pregunta con el número, los archivos van a la **papelera de Windows** (se pueden recuperar). Si hay
resúmenes de pasada, la pregunta ofrece **Limpiar los antiguos** (en cada carpeta se queda el más reciente) o **Borrar
todos los resúmenes**; el índice de contenido se queda siempre; se elimina en su propia página
([Índice de contenido](18_Inhaltsverzeichnis.md)).

| Archivo | Qué ocurre |
|---|---|
| Informe de evaluación más reciente por carpeta | se queda |
| Informes de evaluación anteriores, CSV de comparación (`_Tagging_Vergleich_…`), copias del resumen de comparación guardadas mientras estaba bloqueado | se proponen |
| Resúmenes de pasada anteriores (`_Tagging_Auswertung_…html`, `_Tagging_Vergleich_…html`) | se proponen (o todos, según la respuesta) |
| Resumen de comparación (`_Modellvergleich_Uebersicht.csv`), registro de IA, fotos problemáticas, datos de carpeta, índice de contenido, otros archivos CSV y HTML | se quedan siempre |

**Protección con «Limpiar informes antiguos …»:** las evaluaciones anteriores en carpetas sin registro de IA se quedan mientras contengan etiquetas de IA de
una foto que aún existe y que no están anotadas en ningún otro sitio: a partir de ellas Fotiqueta reconoce etiquetas de IA
anteriores. Con un diario abierto (pasada interrumpida) se quedan todas las evaluaciones anteriores. Los archivos de
`%APPDATA%\Fotiqueta` (ajustes, bibliotecas, registros para deshacer) nunca se tocan.

---
