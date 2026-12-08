# Fotiqueta – Limpiar carpeta

*Parte 12 del manual · Versión: V26.12.08 · volver al [índice](00_Uebersicht.md)*

## Página «Limpiar carpeta»

Mejor **antes** del primer etiquetado y antes de buscar caras y mascotas: primero ordenar los nombres, luego ver lo que
queda y por último crear la estructura de carpetas. Cada paso crea primero un **plan** (no cambia nada) y luego lo ejecuta
tras una pregunta; todo se puede deshacer. En el primer inicio y antes de etiquetar una carpeta nueva con nombres poco
limpios, Fotiqueta lo recuerda. Si las fotos ya tienen datos de caras o mascotas, avisa antes de renombrar. La página
tiene abajo su propio registro; los «?» de los pasos los explican brevemente.

> **Consejo:** la primera vez, pruébelo con una **copia** de la carpeta.

### Paso 1 – Limpiar nombres de archivo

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
| Las copias en conflicto de sincronización no se renombran, solo se enumeran, para resolverlas en la ventana «Revisión posterior» (paso 2) | `Foto (# Name clash … #).jpg`, `Foto (conflicted copy 2026-01-13 …).jpg`, `Foto.sync-conflict-…jpg` |

**Caracteres especiales:** salvo los espacios y los contadores, todo se queda como está: diéresis, ß, acentos, ñ, `&`,
`,`, `'`, `+`, `-`, `.`, `!` y paréntesis con texto. Ejemplo: `Saludos de Pueblo Ejemplo.jpg` →
`Saludos_de_Pueblo_Ejemplo.jpg`. Para Windows, OneDrive y los gestores de fotos no es ningún problema.

Dos casillas amplían el paso 1:

| Casilla | Efecto |
|---|---|
| **Nombres de cámara simples según la fecha de captura** | `IMG_4201.jpg` → `IMG_20230319_075421.jpg` (como en las fotos de Android). Solo nombres que consisten **por completo** en un número de cámara (`IMG_1234`, `DSC_1234`, `DSCF1234`, `P1010001` …); los nombres propios como `Vacaciones_Creta_12` se quedan. Solo fotos sueltas (JPG, JPEG, HEIC); las **ráfagas** (varias fotos en el mismo segundo) y las **Live Photos** (vídeo con el mismo nombre al lado) se quedan, igual que las fotos sin fecha de captura. Una **copia** sigue a su original: `DSC08425 - Kopie.jpg` pasa a ser `IMG_…_Kopie.jpg`. |
| **Mover los vídeos a una subcarpeta «Videos» junto a sus fotos** | `Vacaciones\clip.mp4` → `Vacaciones\Videos\clip.mp4`. Los vídeos que ya están en una carpeta «Videos» y los vídeos de Live Photos se quedan donde están. El plan, la pregunta y el resultado mencionan el traslado expresamente. |

**Los informes CSV nuevos** empiezan por «_» (`_Tagging_Auswertung_…`, `_Tagging_Vergleich_…`,
`_Modellvergleich_Uebersicht.csv`) y en el Explorador, ordenados por nombre, aparecen antes de las fotos. El paso 1
renombra también los informes antiguos sin «_» mientras abajo esté marcada **«Poner «_» delante de los informes CSV
antiguos»** (por defecto).

Botones: **Crear plan** (no cambia nada, indica el número), **Abrir plan** (CSV con nombre antiguo y nuevo, motivo y, si
un nombre ya estaba ocupado, si ambos archivos son **idénticos byte a byte**), **Ejecutar plan** (con pregunta). El
registro de IA y la lista de fotos problemáticas se ajustan automáticamente a los nuevos nombres (con copia previa),
también los de carpetas superiores, si antes etiquetó desde una carpeta más alta y ahora solo limpia una subcarpeta. Los
cambios de nombre cuyo destino justo queda libre (p. ej. `IMG_0001 (1).jpg` → `IMG_0001.jpg` mientras `IMG_0001.jpg` se
renombra por fecha) funcionan sea cual sea el orden.

### Paso 2 – Ver lo que queda

Tras «Crear plan» (paso 1) o «Crear plan de estructura» (paso 3), el paso 2 muestra lo que **no** se renombra ni se
ordena automáticamente: **copias en conflicto de sincronización**, **ráfagas**, **Live Photos**, **fotos sin fecha de
captura** (también una fecha imposible, como mes o día «00», de cámaras con el reloj mal puesto) y copias cuyo original
se queda. El indicador naranja dice cuántas hay de cada tipo; solo cuentan los archivos que aún existen y que usted no ha
marcado como revisados; cuando todo está hecho, se pone verde.

**Revisar …** (o un clic en el indicador) abre la ventana «Revisión posterior»: con ella lo resuelve todo con un clic, sin
lista ni Explorador. **Abrir lista** sigue mostrando como CSV las fotos que quedan.

### Ventana «Revisión posterior»

A la izquierda están los archivos agrupados por **tipo** y, debajo, las **carpetas en forma de árbol** (los niveles con
una sola subcarpeta se agrupan, p. ej. `2026\12`); arriba se pueden filtrar por tipo. Las copias en
conflicto aparecen abreviadas como «nombre original · conflicto de nombre el 13/01/2026». Un clic en un archivo muestra a
la derecha la **vista previa** (en las copias en conflicto, copia y original uno al lado de otro) y debajo el
**resultado**:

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
  descripción, lugar, personas y valoración, cada uno con ✓ igual, ✗ distinto o «no está en ninguno». Si hay diferencias,
  los valores aparecen debajo; en las etiquetas, cuáles están **solo en la copia** y cuáles **solo en el original**.

Botones en una copia en conflicto:

| Botón | Qué ocurre |
|---|---|
| **Borrar la copia** | la copia en conflicto va a la papelera de Windows y el original se queda |
| **Conservar la copia en vez del original** | el original va a la papelera y la copia recibe su nombre |
| **Conservar las dos** | la copia recibe un nombre propio (`IMG_…_1.jpg`) |

Se reconocen las copias en conflicto de los programas de sincronización habituales: añadido `(# Name clash … #)` y
`(# Edit conflict … #)`, **Nextcloud** `(conflicted copy …)`, **Dropbox** `(… conflicted copy …)` o `(Konfliktkopie …)` y
**Syncthing** `.sync-conflict-…`. Las copias de OneDrive (con el nombre del ordenador añadido, p. ej. `Foto-PC.jpg`) no se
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
coincide con la carpeta», paso 3), la ventana indica la fecha: ponga la foto a mano en la carpeta adecuada o márquela
como revisada si así está bien.

**Deshacer:** recupere lo borrado de la **papelera de Windows**. Los cambios de nombre los deshace **Deshacer el último
cambio** (abajo en la página), cada acción por separado y la más reciente primero; el registro de IA y las
fotos problemáticas se ajustan igual que al renombrar. Con «Conservar la copia en vez del original» son dos pasos:
deshacer el cambio de nombre y restaurar el original desde la papelera. Mientras hay una operación en curso, la ventana no
cambia nada.

### Paso 3 – Crear estructura de carpetas

Ordena las fotos y vídeos **sueltos** que están directamente en la carpeta de imágenes en carpetas de fecha según su
fecha de captura. La opción **Carpetas:** fija la profundidad:

| Carpetas | Ejemplo |
|---|---|
| **AAAA** | una carpeta por año: `2024` |
| **AAAA\MM** (por defecto) | año y dentro una carpeta por mes: `2024\07` |
| **AAAA\MM\DD** | año y mes, y dentro una carpeta por día: `2024\07\15` |

La opción no se guarda: tras reiniciar vuelve a estar en AAAA\MM. Las carpetas con nombre propio (p. ej. «2016-06-18
Excursión») y su contenido no cambian. Sin fecha de captura, el archivo se queda donde está (a propósito no se usa la
fecha del archivo) y aparece en la lista del paso 2. Las fotos ya bien ordenadas no se tocan.

| Vídeos | Efecto |
|---|---|
| **con las fotos (…\Videos)** (por defecto) | El vídeo va a la subcarpeta «Videos» de su carpeta de fecha, junto a las fotos. |
| **no tocar** | Los vídeos se quedan donde están. |

El vídeo de una **Live Photo** se queda siempre con la foto en ambos casos (misma carpeta, mismo nombre).

**Cambiar la profundidad más tarde:** una estructura ya creada se puede reorganizar, p. ej. de `AAAA\MM` a `AAAA\MM\DD`
o al revés. Para ello el paso 3 reordena también las **carpetas de fecha** existentes (`AAAA` directamente en la carpeta
de imágenes, dentro `MM`, dentro `DD`, cada una con «Videos»), pero solo si su nombre coincide con las fotos que
contienen: al menos el 80 % de las fotos y vídeos con fecha de captura deben corresponder al nombre de la carpeta. Por
eso una carpeta «2020» llena de fotos escaneadas de 2015 se queda, igual que una «08» directamente en la carpeta de
imágenes; la salida indica esas carpetas. Las fotos sueltas con otra fecha dentro de una carpeta que sí coincide se
quedan donde están y aparecen en el paso 2. Una carpeta de fecha con **[etiquetas fijas y lugar](04_Fotos_taggen.md)**
se queda siempre: esos datos solo valen para ella.

La pregunta indica cuántos archivos de carpetas de fecha existentes se reordenan. Las carpetas de fecha que quedan
vacías se eliminan (aunque OneDrive las haya marcado como de solo lectura); deshacer las vuelve a crear. El registro de
IA y la lista de fotos problemáticas se mueven con ellas: una entrada siempre acaba donde Fotiqueta la busca en la
próxima pasada, si hace falta en un registro de IA nuevo en la carpeta de imágenes. El resultado dice «Ordenados: 142»;
al deshacer, «Recuperados: 142».

Si no hay nada que ordenar, el mensaje indica el motivo, p. ej. que las fotos solo están en subcarpetas con nombre propio
o que las fotos sueltas no tienen fecha de captura.

Botones: **Crear plan de estructura** (no cambia nada), **Abrir plan**, **Crear estructura de carpetas** (con pregunta).

### Deshacer y limpiar

**Deshacer el último cambio** deshace la última ejecución del paso 1 o del paso 3, incluidos los vídeos movidos; las
carpetas que han quedado vacías se eliminan y las carpetas de fecha eliminadas al reordenar se vuelven a crear. Si
entretanto otro archivo ocupa un nombre antiguo, la foto se queda con el nombre nuevo, junto con su entrada en el
registro de IA, para que las etiquetas nunca se asignen a otro archivo. Tras liberar el nombre, simplemente vuelva a
pulsar; Fotiqueta recuerda en todos los intentos lo que ya se ha recuperado.

Si en ese momento otro programa retiene un archivo (vista previa en el Explorador, OneDrive al sincronizar), el cambio
de nombre, el traslado y el deshacer lo reintentan durante unos segundos.

> **Consejo para carpetas de OneDrive:** después de ordenar o deshacer, espere a que OneDrive termine de sincronizar
> antes de iniciar la siguiente pasada. Con traslados muy seguidos, en una prueba OneDrive devolvió algunos archivos a su
> sitio anterior. Otra opción es pausar un momento la sincronización.

**Abrir carpeta de registros** muestra en el Explorador la carpeta de esta carpeta de imágenes con el plan,
`Konfliktkopien.csv`, `Nicht_umbenannt.csv`, la lista de archivos marcados y todos los registros para deshacer, también de
cambios de nombre anteriores y de las acciones de la ventana «Revisión posterior»; está en
`%APPDATA%\Fotiqueta\Dateinamen_Protokolle\<nombre de carpeta>_<identificador>`.

**Limpiar informes antiguos …:** tras varias pasadas o comparaciones de modelos se acumulan muchos informes CSV en la
carpeta de imágenes. El botón busca en la carpeta de imágenes y en todas sus subcarpetas y muestra primero un plan con el
motivo en el registro; tras una pregunta con el número, los archivos van a la **papelera de Windows** (se pueden
recuperar).

| Archivo | Qué ocurre |
|---|---|
| Informe de evaluación más reciente por carpeta | se queda |
| Informes de evaluación anteriores, CSV de comparación (`_Tagging_Vergleich_…`), copias del resumen de comparación guardadas mientras estaba bloqueado | se proponen |
| Resumen de comparación (`_Modellvergleich_Uebersicht.csv`), registro de IA, fotos problemáticas, etiquetas fijas y lugar por carpeta, otros archivos CSV | se quedan siempre |

**Protección:** las evaluaciones anteriores en carpetas sin registro de IA se quedan mientras contengan etiquetas de IA de
una foto que aún existe y que no están anotadas en ningún otro sitio: a partir de ellas Fotiqueta reconoce etiquetas de IA
anteriores. Con un diario abierto (pasada interrumpida) se quedan todas las evaluaciones anteriores. Los archivos de
`%APPDATA%\Fotiqueta` (ajustes, bibliotecas, registros para deshacer) nunca se tocan.

---
