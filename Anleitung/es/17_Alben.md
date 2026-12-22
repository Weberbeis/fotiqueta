# Fotiqueta – Álbumes

*Parte 17 del manual · volver al [índice](00_Uebersicht.md)*

## Álbumes que perduran

En la mayoría de los gestores de fotos, un álbum es una entrada en la base de datos del programa. Si se cambia de
programa, se pierde todo el trabajo de ordenar. En Fotiqueta, un **álbum es una etiqueta en el propio archivo**: cada
foto del álbum recibe la etiqueta **«Álbum/nombre»** (p. ej. «Álbum/Viajes por ciudades»). Se guarda en los campos de
etiquetas habituales (palabras clave, jerarquía de etiquetas de digiKam y Lightroom) y se conserva al copiar, mover y
cambiar de gestor de fotos.

- **Una foto puede estar en muchos álbumes** y se queda donde está: no se copia ni se mueve nada.
- **Subálbumes:** «Venezuela/2019» se convierte en **«Venezuela › Venezuela 2019»**; delante se añade el nombre del
  nivel superior para que la palabra clave «Venezuela 2019» sea inequívoca por sí sola. Como máximo tres niveles. Una
  foto de un subálbum pertenece también al álbum superior (al mostrar, contar y exportar).
- **Los álbumes están protegidos** como los nombres de personas y mascotas: ninguna pasada de IA, ningún «Reemplazar
  todas las etiquetas» y ninguna regla de palabras no deseadas o de sinónimos los quita. No van a la IA como contenido,
  y una foto que solo tiene un álbum sigue contando como «sin etiquetas».
- El nombre de la rama sigue el idioma de las etiquetas («Álbum», de «Album», en «Album»); Fotiqueta reconoce los tres.

## Página «Álbumes»

La página **Álbumes** de la barra lateral (grupo REVISIÓN) muestra el camino a las dos formas de asignar álbumes. El
indicador de la barra lateral da el número de álbumes distintos de los datos de carpeta, o muestra un **!** amarillo
mientras un cambio aún no esté en todas las fotos.

| Zona | Contenido |
|---|---|
| **Álbumes que perduran** | Explica brevemente qué es un álbum en Fotiqueta. **Ordenar fotos en álbumes …** abre el editor de etiquetas para la carpeta de imágenes; en cuanto seleccione fotos allí, la ventana «Álbumes» se abre sola. **Abrir índice ↗** muestra en el navegador qué fotos están en qué álbum. |
| **Álbumes para carpetas enteras** | Las carpetas cuyos datos de carpeta contienen un álbum, con sus álbumes como fichas; los álbumes quitados aparecen tachados en rojo hasta que hayan salido de las fotos. Mientras quede algo pendiente, encima aparece en amarillo «Aún no en todas las fotos …». **Fijar álbumes para carpetas enteras …** abre la ventana «Datos de carpeta». |

## Fotos sueltas: la ventana «Álbumes» del editor de etiquetas

En el editor de etiquetas, el botón **Álbumes …** (junto a «Fotos con esta etiqueta») abre la pequeña ventana
**Álbumes**. Sin fotos seleccionadas indica qué hacer primero: seleccionar fotos en el centro (Ctrl+A: todas).

| Elemento | Efecto |
|---|---|
| ✎ **Álbum:** | Elegir un álbum existente de la lista o escribir un nombre nuevo. La lista contiene los álbumes de las fotos leídas y los álbumes de los datos de carpeta que aún no están en ninguna foto mostrada (nota «dato de carpeta, aún en ninguna de las fotos mostradas»). Debajo: cuántas fotos hay en el álbum y cuántas están seleccionadas. |
| **Añadir las marcadas** | Las fotos seleccionadas entran en este álbum (pendiente de escribir). Solo se puede usar mientras alguna foto seleccionada aún no esté en el álbum. |
| **Quitar las marcadas** | Saca las fotos seleccionadas del álbum, también de sus subálbumes. Las fotos en sí se quedan. |
| **Mostrar fotos del álbum** | Muestra y selecciona solo las fotos de este álbum (Esc vuelve a mostrar todas). |
| **Exportar álbum …** | Copia las fotos del álbum en una carpeta propia, p. ej. para un álbum impreso o para pasarlas a otra persona. |
| **Renombrar …** | Da un nombre nuevo al álbum (con sus subálbumes); vea más abajo. |

En el editor de etiquetas, los álbumes de las fotos seleccionadas aparecen como fichas propias **«Álbum: nombre»** entre
las etiquetas de la selección; **×** saca las fotos seleccionadas y un doble clic muestra las fotos del álbum. Como todo
cambio en el editor de etiquetas, al principio solo queda pendiente: se escribe con **Escribir en las fotos
seleccionadas**, siempre con copia de seguridad. Poner un álbum no cuenta como cambio de etiquetas: las etiquetas de IA
anteriores siguen siendo etiquetas de IA.

**Exportar álbum:** Fotiqueta pregunta cada vez por el destino (se propone la carpeta de descargas) y copia las fotos en
`<destino>\<álbum>`, con fecha de archivo y archivos complementarios (XMP). No se sobrescribe nada: un archivo con el
mismo contenido cuenta como ya presente; si no, la copia recibe «_2». Si el destino está dentro de la carpeta de imágenes, la
pregunta avisa en rojo (las fotos estarían dos veces en el archivo). Se exporta lo que hay en los archivos; solo quedan
fuera los cambios aún sin escribir. Los originales se quedan donde están; la exportación se puede borrar y volver a
crear en cualquier momento.

**Renombrar álbum:** una pequeña ventana pide el nombre nuevo («Continuar» está en gris mientras el nombre esté vacío o
sin cambios). La pregunta indica cuántas fotos leídas reciben el nombre nuevo y qué datos de carpeta cambian también.
Después las fotos se escriben enseguida (con copia de seguridad; deshacer en «Copias de seguridad»). Los subálbumes
cambian con él («Venezuela › Venezuela 2019» pasa a «Sudamérica › Sudamérica 2019»). Las fotos que no se leyeron
conservan por ahora el nombre antiguo; la próxima pasada sobre la carpeta lo quita allí y pone el nuevo.

## Carpetas enteras: álbumes en los datos de carpeta

Para una carpeta y todas sus subcarpetas, los álbumes se fijan en la ventana **Datos de carpeta** (campo **✎ Álbumes**).
A diferencia de las etiquetas fijas y el lugar, **los álbumes se suman a través de los niveles**: si «2024» tiene el
álbum «Italia 2024» y «2024\Venecia» el álbum «Venecia», las fotos de Venecia están en los dos álbumes. Los álbumes
heredados aparecen en el campo de la subcarpeta en blanco con borde azul («vale también aquí, cambiar solo allí»).

- **Llegan a las fotos** con **Escribir en las fotos …** en la ventana «Datos de carpeta» (enseguida) o en la **próxima
  pasada**, también en las fotos que la pasada omite (entonces sin IA, solo los datos que faltan).
- **Quitar:** un álbum quitado de los datos de carpeta queda tachado en rojo hasta que haya salido de las fotos. Al
  guardar, la ventana pregunta: **Quitar de las fotos ahora …** o **En la próxima pasada**.
- **Renombrar:** doble clic en el álbum del campo.

Más sobre la ventana: [Editar etiquetas y datos de carpeta](06_Tag_Editor.md).

## Álbumes en otros programas

Ningún programa muestra los álbumes de Fotiqueta en su propia lista de «Álbumes»: allí solo están los álbumes de la base
de datos del programa o las carpetas. Pero todo programa que lee palabras clave encuentra la rama **«Álbum»**:

| Programa | Cómo aparecen los álbumes |
|---|---|
| **digiKam** | En el árbol de etiquetas, bajo «Álbum › Viajes por ciudades»; un clic muestra todas las fotos del álbum en todas las carpetas. |
| **Lightroom Classic** | Como jerarquía de palabras clave; una **colección inteligente** con la palabra clave como condición mantiene el álbum al día. |
| **Apple Fotos** | Con **Archivo › Nuevo álbum inteligente** y la condición «Palabra clave es …», el álbum se llena solo (el nombre del álbum está también como palabra clave simple en la foto). |
| **Immich**, **Synology Photos** y otros | Entre las etiquetas (Immich, con jerarquía a partir de la TagsList). |
| **Nextcloud** | Los álbumes de Nextcloud no leen las etiquetas. Para eso existe el programa independiente [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums); véase abajo. |
| **Explorador de Windows** | Los nombres de los álbumes aparecen entre las etiquetas y se pueden buscar. |

Un álbum inteligente o una colección inteligente se crea una vez por álbum. La asignación en sí queda siempre en las
fotos; tras cambiar de programa, como mucho hay que volver a crear esas colecciones.

### Nextcloud: Fotiqueta Albums

[Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums) es un **programa independiente** para Windows. No viene incluido con
Fotiqueta, y Fotiqueta no lo necesita. Compara las etiquetas de álbum con los álbumes de Nextcloud:

- **Fotos → Nextcloud:** las etiquetas de álbum se convierten en álbumes de Nextcloud. Allí las fotos solo se enlazan, no se copian.
- **Nextcloud → fotos:** los álbumes que haya creado en Nextcloud se escriben en las fotos como etiqueta de álbum, con una copia de
  seguridad previa.

**Sincronizar con la nube …** (en la ventana **Álbumes**) abre Fotiqueta Albums directamente con la carpeta del editor de
etiquetas. Allí elige «Fotos → Nube», «Nube → Fotos» o «Google → Fotos». Fotiqueta entrega solo la carpeta: el inicio
de sesión y los servicios los gestiona únicamente Fotiqueta Albums, y Fotiqueta nunca recibe datos de acceso. Si hay
cambios pendientes sin escribir, Fotiqueta pregunta primero («Escribir ahora …»), porque Fotiqueta Albums lee los álbumes
de las fotos. Si Fotiqueta Albums no está instalado, **Instalar …** lleva a la página del proyecto. A la inversa, «Abrir
en Fotiqueta» en Fotiqueta Albums abre el editor de etiquetas con la carpeta. Si ambos programas escriben a la vez, uno
espera al otro.

Para ello las fotos deben estar en la carpeta que sincroniza el cliente de Nextcloud. Cambiar el nombre de un álbum en Fotiqueta
no cambia Nextcloud. El programa no está vinculado a Nextcloud GmbH. Su estado y la descarga están en la página del proyecto.

## Índice de contenido: qué fotos están en qué álbum

El **índice de contenido** (`Fotiqueta_Inhaltsverzeichnis.html` en la carpeta de imágenes) enumera cada álbum con sus
fotos en **«Fotos por álbum»** (desplegable; los subálbumes cuentan con el álbum superior). Se crea al final de cada
pasada y en el editor de etiquetas con **Índice de contenido …**; se abre con un clic en **Índice** en la barra de
acciones de «Etiquetar fotos» o en la página «Álbumes» ([Etiquetar fotos](04_Fotos_taggen.md), «Resumen de la pasada e
índice de contenido»).
