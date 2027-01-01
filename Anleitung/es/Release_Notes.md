# Fotiqueta – Notas de la versión

[Deutsch](../de/Release_Notes.md) · [English](../en/Release_Notes.md) · **Español**

**Las notas de la versión en español empiezan con la V26.12.18.** Las versiones anteriores (desde la primera versión
V26.11.20) se describen en las [notas de la versión en alemán](../de/Release_Notes.md).

## Sobre esta versión

La **V27.01.01** (publicada el 01.01.2027) ayuda sobre todo a **ordenar los archivos duplicados**: «Revisión posterior» explica
cada grupo, muestra las fotos una al lado de la otra y le deja elegir qué versión se queda. El **índice de contenido**
tiene su propia página y puede crear un archivo en cada subcarpeta. Al **asignar caras y mascotas**, Fotiqueta responde
mucho más rápido, y la vista grande se puede ampliar.

## Novedades de la V27.01.01 (respecto a la V26.12.27)

**Ordenar archivos duplicados («Revisión posterior»)**

- **Conservar mejor la otra versión:** debajo de cada vista previa está **Conservar este …** y, en el centro,
  **Conservar ambos**; para varios archivos o carpetas enteras, con un clic derecho.
- **La misma foto con otros datos:** el nuevo grupo «Misma imagen» muestra las dos fotos una al lado de otra con sus
  diferencias. Solo se eliminan juntas las fotos que están contenidas por completo en la otra. Si lo desea, se borran
  las etiquetas de la foto que se queda para que se etiquete de nuevo.
- **Carpetas y Explorador:** debajo de cada vista previa está la carpeta en forma de árbol, con «Mostrar en el
  Explorador», también para el original y para carpetas enteras. Es nuevo el menú del clic derecho, con ayuda y
  **Eliminar carpeta …**.
- **Más comprensible:** la ventana explica cada grupo y dice por qué se queda un original. Al borrar muchos archivos
  hay una barra de progreso con el tiempo restante; las carpetas que quedan vacías también se eliminan. Después de
  cada decisión ya está seleccionado el siguiente archivo.

**«Comprobar carpeta» y «Limpiar carpeta»**

- **El resultado de la comprobación queda guardado**, también después de reiniciar, y se actualiza al borrar o marcar
  archivos. También se pueden comprobar carpetas que solo contienen vídeos.
- **Limpieza en todos los pasos:** una fila abajo del todo ofrece «Limpiar informes antiguos …» y, como novedad,
  **Borrar las etiquetas existentes …** (con copia de seguridad; el GPS, el lugar, la fecha, los álbumes, las personas
  y las mascotas se quedan) y **Eliminar todo lo de Fotiqueta …** (a la papelera).
- **Las opciones valen para todas las carpetas de imágenes** y quedan guardadas. Los vídeos nunca se mueven sin que
  usted lo note: el plan y la pregunta indican cuántos son.
- **Más rápido:** «Aplicar» solo vuelve a leer los archivos nuevos y los modificados.

**Índice de contenido en una página propia**

- **Un archivo por subcarpeta**, además de una página de inicio con enlaces a todas las carpetas, con miniaturas también
  en archivos fotográficos grandes. O un solo archivo para todo, como hasta ahora.
- **Los índices existentes** aparecen en una lista: abrir, actualizar, eliminar (solo los archivos HTML).
- **Solo se vuelve a escribir lo que ha cambiado**: Nextcloud y similares no suben otra vez los archivos sin cambios.
- **La pasada ya no escribe ninguno.** Antes sustituía una versión con miniaturas por otra sin ellas; el resumen de la
  pasada se mantiene.

**Los archivos de Fotiqueta aparecen arriba en la carpeta**

- El índice de contenido y el registro de IA empiezan ahora también por «_» (`_Fotiqueta_KI_Tags.json`). Los archivos existentes
  siguen valiendo; se renombran en la siguiente pasada o con «Limpiar nombres de archivo». Las versiones anteriores de
  Fotiqueta no conocen el nombre nuevo: use la misma versión en todos los ordenadores.

**Asignar caras y mascotas**

- **«Ignorar», «Confirmar» y las demás decisiones responden mucho más rápido**, sobre todo con miles de caras pendientes. Fotiqueta
  muestra enseguida «Aplicando …» y después lo que se ha hecho, por ejemplo «✓ 1× ignorados». Los clics hechos durante una espera más
  larga ya no afectan a la cara siguiente.
- **Vista grande con zoom:** rueda del ratón o teclas −, +, 0; con el botón del ratón pulsado se mueve la vista. Ahora
  pasa siempre al frente.
- **Más fácil de reconocer:** imágenes más grandes, la similitud en un distintivo dentro de la imagen y marcos de
  color según el estado. Si una sugerencia ha cambiado, «1 nombre distinto … – mostrar» lleva directamente a ella.
- **Marcar seguros** selecciona solo las sugerencias seguras de un grupo.
- **Más estable:** los botones de la derecha se quedan en su sitio.
- **La escritura de nombres** se puede pausar y detener, y muestra el tiempo restante. Mientras hay algo en marcha,
  los botones de las páginas «Caras» y «Mascotas» están en gris.

**Otros cambios**

- **«Técnica y sistema»:** debajo de «El idioma de las etiquetas sigue al del programa» se indica ahora cómo elegir otro idioma para las
  etiquetas; un clic lleva directamente allí.

**Corregido**

- En el editor de etiquetas, el tamaño de imagen («Pequeño», «Mediano») y la línea de ayuda bajo las imágenes
  aparecían cortados con el tamaño normal de la ventana.
- «Otro nombre …» y «Nombre nuevo …» se abrían sin verse cuando la vista grande estaba minimizada.
- La ventana podía quedarse bloqueada al construir «Limpiar carpeta».
- «Limpiar carpeta» mostraba una barra de desplazamiento mientras había una tarea en marcha.
- En algunos sitios faltaban las indicaciones al pasar el ratón, p. ej. en «Confirmar».
- «Copias de seguridad» se quedaba vacía si se abría la página durante una tarea; el número de la izquierda ahora es
  gris y se explica al pasar el ratón.
- Si los archivos estaban bloqueados solo un momento (p. ej. por la sincronización), Fotiqueta desistía demasiado pronto
  en el resumen de comparación, las bibliotecas, el editor de etiquetas y al volver a descargar las fotos de ejemplo.
- **Tildes y eñes de otros programas:** algunos programas antiguos escriben la descripción, el título y el lugar en el
  campo IPTC sin indicar el juego de caracteres. Si después Fotiqueta escribía en una foto así, esas letras quedaban
  ilegibles («Espa?a»), o se añadía una palabra clave como «EspaÃ±a». Ahora se conservan todos los textos.

**Manual:** la parte 12 explica con un gráfico cuál de los archivos idénticos se queda. La parte 18 es nueva (índice de contenido).

## Sobre la V26.12.27

La **V26.12.27** (publicada el 27.12.2026) hace **más fiables las copias de seguridad y el deshacer**. Se basa en una
revisión de todo el programa en la que se perturbó o interrumpió Fotiqueta a propósito en cada punto, en muchos
cientos de pasadas. No se perdió ninguna foto; se han corregido los casos en los que el deshacer se quedaba atascado o
el registro de IA ya no correspondía a las fotos.

## Novedades de la V26.12.27 (respecto a la V26.12.22)

- **«Limpiar carpeta»: el deshacer ya no se queda atascado.** Si entretanto se había borrado un archivo renombrado u
  ordenado, ya no se podían deshacer los pasos anteriores. Ahora Fotiqueta indica esos archivos y sigue con los demás.
- **Registro de IA tras una interrupción:** si «Limpiar carpeta» terminó en mitad del cambio de nombres (corte de luz,
  cierre inesperado) o el registro de IA estaba bloqueado en ese momento, Fotiqueta actualiza las entradas con el
  próximo plan, al aplicar o antes de la próxima pasada de IA sobre esa carpeta. Así las etiquetas de IA siguen
  asignadas a las fotos correctas. Si no lo consigue al deshacer, basta con un segundo clic.
- **«Copias de seguridad»: copia suelta borrada.** La pasada se puede deshacer de todos modos. Las fotos sin copia de
  seguridad se quedan como están y se indican; las pasadas anteriores ya no quedan bloqueadas. Las copias borradas ya no
  aparecen en la lista con «0 bytes».
- **Mejor protección ante un corte de luz:** antes de que Fotiqueta cambie una foto, su copia de seguridad está grabada
  de forma segura en el disco. Los vídeos que pasan a otra unidad solo se borran de su sitio anterior cuando la copia
  está grabada allí de forma segura; si no, se conserva el original y Fotiqueta lo indica.
- **Mensaje claro al iniciar una pasada:** si el registro de IA está bloqueado en ese momento (p. ej. por un programa de
  sincronización), Fotiqueta lo dice en lugar de mostrar un texto de error. Las fotos no se tocan.
- **«Técnica y sistema»:** la tarjeta «Restablecer» es blanca como las demás; solo el botón es rojo.

## Sobre la V26.12.22

La **V26.12.22** (publicada el 22.12.2026) corrige sobre todo un **cierre inesperado del editor de etiquetas con
carpetas muy grandes** (decenas de miles de fotos «con subcarpetas»). Además, «Ver duplicados …» directamente desde
«Comprobar carpeta», un inicio más claro de «Revisión posterior» y el botón **«Sincronizar con la nube …»**, que abre
Fotiqueta Albums con la carpeta, junto con la nueva versión de Fotiqueta Albums publicada al mismo tiempo. El manual
muestra ahora cómo encontrar las fotos etiquetadas con el Explorador, Everything, XnView MP, Total Commander,
Directory Opus y digiKam.

## Novedades de la V26.12.22 (respecto a la V26.12.20)

- **El editor de etiquetas ya no se cierra con carpetas muy grandes:** con decenas de miles de fotos «con subcarpetas»,
  Fotiqueta se cerraba al cabo de unos minutos («Fotiqueta.exe ha dejado de funcionar»). El motivo era un límite de
  Windows para las imágenes mostradas a la vez. El editor de etiquetas y la ventana «Asignar caras» conservan ahora solo
  las miniaturas alrededor de la parte visible; al seguir desplazándose, aparecen poco después. Las fotos nunca
  estuvieron en peligro: al leer, solo se lee.
- **«Comprobar carpeta» → «Ver duplicados …»:** el botón toma los pares encontrados y abre directamente «Revisión
  posterior» en «Duplicados», sin una segunda búsqueda. En el asistente «Limpiar carpeta», el paso 1 queda hecho.
- **«Revisión posterior» empieza ordenada:** los grupos están plegados, no hay ningún archivo seleccionado y a la
  derecha aparece un resumen de los grupos con su número.
- **«Sincronizar con la nube …»:** en la ventana «Álbumes», el nuevo botón abre Fotiqueta Albums con la carpeta del
  editor de etiquetas; a la inversa, Fotiqueta Albums abre el editor de etiquetas. Fotiqueta entrega solo la carpeta y
  nunca recibe datos de acceso. Si ambos programas escriben a la vez en las fotos, uno espera al otro.
  **Para ello hace falta la nueva versión de Fotiqueta Albums publicada al mismo tiempo**: una versión anterior solo se
  abre, sin tomar la carpeta.
- **Carpetas enlazadas:** si en la carpeta de fotos hay un enlace (junction) a otra carpeta, la pasada de IA, «Limpiar
  carpeta» y el editor de etiquetas ya no recorren también esa otra carpeta.
- **Manual:** nueva sección «Buscar con otros programas» (parte 13), comprobada con el Explorador, Everything,
  XnView MP, Total Commander, Directory Opus y digiKam.
- Correcciones menores, p. ej. los títulos de los mensajes en inglés con «can't»/«don't».

## Sobre la V26.12.20

La **V26.12.20** (publicada el 20.12.2026) convierte **la limpieza antes de etiquetar** en un proceso guiado:
«Limpiar carpeta» es ahora un **asistente** con lista de control –buscar duplicados, limpiar nombres de archivo, crear
la estructura de carpetas, ver lo que queda–, borra si lo desea las carpetas vacías y deshace toda la pasada con
«Deshacer todo …». Muchos duplicados van a la papelera con un solo clic. Allí donde Fotiqueta trabaja durante más tiempo
hay ahora **pausa y continuar**, por ejemplo para ahorrar batería en el portátil. Además, una cabecera más ordenada,
«Técnica y sistema» con tarjetas y acceso a **Fotiqueta Albums**, y muchos errores corregidos tras revisar todo el
programa.

## Novedades de la V26.12.20 (respecto a la V26.12.18)

- **«Limpiar carpeta» como asistente:** La página guía ahora paso a paso: 1 Buscar duplicados, 2 Limpiar nombres
  de archivo, 3 Crear estructura de carpetas, 4 Ver lo que queda, Final. A la izquierda, una lista muestra lo que ya
  está hecho y lo que ha cambiado cada paso, con las opciones elegidas debajo; a la derecha aparece siempre solo el paso
  actual con su plan. Al final, «Deshacer todo …» deshace toda la pasada y «Limpiar informes antiguos …» ordena.
  Fotiqueta recuerda el avance de cada carpeta de imágenes. La opción para los vídeos existe ahora una sola vez, en
  «Crear estructura de carpetas»; al renombrar, los vídeos solo se renombran.
- **Borrar carpetas vacías:** «Crear estructura de carpetas» tiene la casilla «Borrar carpetas vacías» (activada
  por defecto). Después borra todas las carpetas vacías de la carpeta de imágenes, también las que ya estaban vacías,
  las que tienen nombre propio y las que solo contienen «Thumbs.db» (una carpeta con «desktop.ini» se conserva). El plan las indica antes y
  «Deshacer el último cambio» las vuelve a crear. También funciona cuando no hay nada que ordenar.
- **«Revisión posterior» separa fotos y vídeos:** las fotos duplicadas y los vídeos duplicados aparecen en grupos
  propios. En los vídeos pone «Vídeo» en lugar de «Foto», muestra cómo reproducirlo en lugar de «sin vista previa»
  y su duración. «¿Por qué aparece aquí?» explica ahora si el archivo viene de «Buscar duplicados» o de «Crear
  estructura de carpetas»; después de «Buscar duplicados» ya no aparece «Aún no hay listas».
- **«Novedades» en su idioma:** El enlace «Novedades» arriba a la derecha abre ahora las notas de la versión en el
  idioma del programa (alemán, inglés o español); si no existe una versión en ese idioma, se abre la alemana.
- **Pausa – igual en todas partes:** A la izquierda está ▶ Iniciar; mientras se trabaja se convierte en «Pausa» y
  después en ▶ Continuar; a la derecha siempre está ■ Detener. Vale para la pasada de IA, «Comprobar carpeta», «Buscar
  duplicados» y para buscar y aprender caras y mascotas. Fotiqueta se detiene antes del siguiente archivo y continúa
  allí; es práctico para ahorrar batería en el portátil o liberar un rato la tarjeta gráfica. La pausa no cuenta para el
  tiempo restante. Mientras está en pausa, toda la entrada de la barra lateral se ve amarilla y junto a la línea de estado
  aparecen «Continuar» y «Detener»; así se ve desde cualquier página dónde se ha hecho la pausa.
- **Pregunta al cerrar:** Si todavía hay una tarea en marcha, Fotiqueta la nombra y pregunta al cerrar la ventana
  («Cancelar y cerrar» o «Seguir en marcha»).
- **Cabecera reorganizada:** ExifTool y los enlaces Manual, Novedades y Actualizaciones están arriba junto a la carpeta
  de imágenes; el distintivo de IA, abajo junto al modelo de IA. En las páginas que no necesitan IA, la fila «Modelo de
  IA» aparece en gris.
- **«Etiquetar fotos»:** Los botones «Editor de etiquetas» y «Asignar caras» ya no están en la barra de botones; ambos
  se encuentran en la barra lateral de la izquierda.
- **«Comprobar carpeta», más rápido y más preciso:** La línea de estado muestra «parte 1 de 3» y un tiempo restante que
  se basa en la cantidad de datos (los vídeos grandes tardan más) y ya no se queda en «casi listo». Fotiqueta lee las
  fotos de móvil más recientes hasta seis veces más rápido.
- **«Buscar duplicados»:** La pregunta nombra las subcarpetas que se revisan y, durante la búsqueda, se indica cuántos
  posibles duplicados se comparan. Si un vídeo idéntico ya está en la carpeta «Videos», al ordenar ya no se coloca al lado
  como «…_1», sino que aparece como duplicado en «Revisión posterior».
- **Asistente «Limpiar carpeta» mejorado:** los pasos posteriores solo después de los anteriores; «Crear plan» arriba en
  el cuadro del plan y el resultado como distintivo de color con el paso siguiente, en lugar de mensajes sueltos; abajo
  solo Atrás, Siguiente y Saltar paso. Si quedan duplicados, «Revisar …» aparece resaltado en azul. El final indica el total,
  «¿Borrar ahora las carpetas vacías?» muestra las carpetas y «Abrir plan» también las enumera.
- **Revisión posterior: todos los duplicados a la vez:** Con un grupo o una carpeta seleccionados, «Mover los …
  duplicados a la papelera …» los mueve todos de una vez (en segundo plano, se puede pausar); Ctrl+A selecciona todos.
  Una lista `Papierkorb_<hora>.csv` registra lo que se ha movido.
- **«Técnica y sistema», más ordenada:** La parte inferior se compone ahora de tarjetas con una frase breve y sus botones
  (Idioma, Iniciar Fotiqueta, Mudarse a un ordenador nuevo, Guardar los ajustes, Fotos de ejemplo); «Restablecer»
  aparece en rojo a todo lo ancho. Nueva es la tarjeta **Fotiqueta Albums**: «Abrir» inicia el programa; si todavía no
  está instalado, «Instalar …» lleva a la página de descarga.
- **Errores corregidos** tras revisar todo el programa, entre ellos: aprender ya no olvida caras fuera de la biblioteca,
  los datos de marcos de caras escritos por otros programas se conservan y un archivo de ajustes bloqueado nunca se
  sobrescribe sin copia.

## Sobre la V26.12.18

La **V26.12.18** (publicada el 18.12.2026) ordena Fotiqueta **según el desarrollo del trabajo**: la barra lateral lleva
de ORGANIZACIÓN (Comprobar carpeta, Limpiar carpeta, Datos de carpeta) a RECONOCIMIENTO (Etiquetar fotos, Caras,
Mascotas) y a REVISIÓN (Editar etiquetas, Álbumes), con un número y una ✓ verde en cada paso. Los **álbumes** son
etiquetas en el archivo y así se conservan en cualquier gestor de fotos. «Comprobar carpeta» y «Buscar duplicados»
muestran antes de etiquetar qué hay que ordenar; el **resumen de la pasada** y el **índice de contenido** muestran
después qué hay en las fotos. Con **Nextcloud**, los cambios llegan ahora con seguridad al servidor, y el programa
independiente **Fotiqueta Albums** convierte las etiquetas de álbum en álbumes reales de Nextcloud. Además, **fotos de
ejemplo** para probar y un nuevo icono del programa.

## Novedades de la V26.12.18 (respecto a la V26.12.08)

### Lo más importante

- **Barra lateral en el orden del trabajo:** ORGANIZACIÓN (Comprobar carpeta, Limpiar carpeta, Datos de carpeta) →
  RECONOCIMIENTO (Etiquetar fotos, Caras, Mascotas) → REVISIÓN (Editar etiquetas, Álbumes), con un número y una ✓ verde
  en cada paso.
- **Datos de carpeta** como página y ventana propias, con árbol de carpetas.
- **Editor de etiquetas renovado:** etiquetas como fichas, progreso durante la lectura, número de fotos en el árbol de
  carpetas.
- **Elegir la IA en lugar de «Comprobar»:** LM Studio, Ollama o sin IA, directamente arriba.
- **Fotos de ejemplo** para probarlo todo sin riesgo, descargadas con un clic.
- **Resumen de la pasada:** tras cada pasada se ve de un vistazo qué etiquetas y descripciones tenían las fotos antes y
  después, con fotos problemáticas y resumen, como ventana y como archivo HTML.
- **Álbumes que perduran:** un álbum es una etiqueta en el archivo («Album/Italia 2024»); cualquier gestor de fotos lo
  ve, también después de cambiar de programa. Página propia «Álbumes» en REVISIÓN; asignar en el editor de etiquetas o
  para carpetas enteras, exportar como copia.
- **Comprobar carpeta y buscar duplicados:** ver antes de etiquetar qué hay que ordenar.
- **Nextcloud:** los cambios en las fotos llegan con seguridad al servidor; Fotiqueta Albums convierte las etiquetas de
  álbum en álbumes reales de Nextcloud.

### Nuevo y mejorado

- **Nuevo icono:** la etiqueta del icono del programa es ahora blanca y de trazo más marcado, con el mismo estilo que el
  icono de Fotiqueta Albums, para distinguir bien ambos programas en la barra de tareas y en el menú Inicio.
- **Avisos en amarillo:** indicaciones como «falta 1 foto», las líneas de aviso del registro, «pendiente» en «Limpiar
  carpeta» y «revisar» en las caras son ahora amarillas como todos los avisos; ya no hay naranja.
- **Cambios de nombre en Fotiqueta Albums:** Fotiqueta no deshace las pasadas en las que Fotiqueta Albums cambió el
  nombre de un álbum también en Nextcloud o en los datos de carpeta, y remite a Fotiqueta Albums; de lo contrario solo
  volverían las fotos y los nombres dejarían de coincidir.
- **Cambios pendientes de un vistazo:** un «!» amarillo en la barra lateral junto a «Álbumes» y «Datos de carpeta»
  indica que los datos guardados aún no están en todas las fotos, por ejemplo un álbum quitado. Desaparece en cuanto se
  escriben, con «Escribir en las fotos …» o en la siguiente pasada. Tras «Deshacer» vuelve a aparecer si por ello
  faltan los datos en las fotos.
- **Buscar también caras y mascotas:** las casillas están ahora también directamente en «Etiquetar fotos», en
  «Pasada»; son los mismos ajustes que en las páginas «Caras» y «Mascotas».
- **Nuevo: «Comprobar carpeta»**, arriba del todo en la barra lateral: Fotiqueta lee la carpeta antes de etiquetar y
  recomienda qué hacer primero: fotos duplicadas (también imágenes iguales con datos distintos), nombres de archivo,
  fotos sin GPS y sin lugar, etiquetas. En las imágenes iguales indica qué es distinto, y «Ver en el editor» muestra
  solo esas fotos.
- **Menú Inicio:** Fotiqueta se puede añadir al menú Inicio; se pregunta en el primer inicio y más tarde en «Técnica y
  sistema». Un botón para cada uno crea y quita la entrada del menú Inicio y el acceso directo en el escritorio.
- **Palabras clave solo en IPTC:** si una foto tenía palabras clave solo en el campo IPTC, se conservan al asignar
  álbumes, personas y animales, y se pueden borrar una a una en el editor de etiquetas.
- **Duplicados también tras etiquetar:** dos fotos JPEG iguales cuentan también como duplicado si ambas recibieron una
  tras otra las mismas etiquetas.
- **Espacio libre:** la página «Copias de seguridad» muestra, además del espacio ocupado, el espacio libre de la unidad.
- **Archivos bloqueados:** si un archivo está bloqueado un momento (antivirus, sincronización), Fotiqueta lo avisa y no
  sobrescribe nada; al deshacer varias pasadas se mantiene el orden correcto.
- **Barra lateral:** un «…» azul indica dónde se está trabajando.
- **Álbumes de Nextcloud:** el programa independiente Fotiqueta Albums (https://github.com/Weberbeis/fotiqueta-albums)
  sincroniza las etiquetas de álbum con los álbumes de Nextcloud. No forma parte de Fotiqueta.
- **Mensaje al final de la pasada:** después de ver las fotos problemáticas muestra solo las pendientes; cuando todas
  están marcadas, queda resuelto.
- **Pegar con protección:** si por error acaba una página web entera en un campo de entrada, Fotiqueta no la pega y
  explica por qué. Las preguntas ya nunca son más altas que la pantalla y sus botones siempre están al alcance.
- **Barra de progreso tranquila:** en la búsqueda de caras y animales al final de una pasada, la barra se llena una vez
  de forma uniforme en lugar de saltar de un lado a otro.
- **Guardar los datos de carpeta:** si escribía un álbum o una etiqueta y hacía clic enseguida en «Guardar», a veces se
  perdía el clic porque el botón se desplazaba bajo el ratón. Corregido.
- **Modelo de IA solo con conexión:** si no se puede acceder a LM Studio u Ollama, el campo del modelo queda vacío en
  lugar de mostrar un modelo que nadie puede servir en ese momento. Su elección se recuerda y vuelve con la conexión.
- **El plan siempre coincide con la selección:** si cambia la selección en «Limpiar carpeta» después de crear un plan,
  «Abrir plan» y su ejecución quedan bloqueados, y un aviso al lado indica que hay que crear el plan de nuevo.
- **Vídeos en una carpeta propia:** «Limpiar carpeta» puede ahora sacar los vídeos por completo de la carpeta de
  imágenes, a una carpeta propia fuera de ella (se propone «Videos» junto a la carpeta de imágenes, también en otra
  unidad), con las mismas subcarpetas que las fotos. Así, los vídeos grandes ya no viajan con las fotos al copiarlas,
  hacer copias de seguridad o sincronizarlas. Como siempre: primero el plan, luego la ejecución; la fecha del archivo
  se conserva y «Deshacer el último cambio» lo recupera todo. El vídeo de una foto en vivo se queda con la foto.
  También «Crear estructura de carpetas» puede poner los vídeos en esa carpeta, allí con la misma estructura que las
  fotos (p. ej. «Videos\2023\03»); la carpeta se puede elegir en ambos pasos y vale para los dos.
- **Crear estructura de carpetas dentro de una carpeta de fecha:** si la carpeta de imágenes ya es «2026\12», las fotos
  que encajan se quedan donde están; antes se creaba dentro otra «2026\12».
- **Crear estructura de carpetas reconoce duplicados:** si en la carpeta de destino ya está el mismo archivo (idéntico
  byte a byte), ya no se coloca al lado como segunda versión con «_1». Se queda donde está y aparece en «Revisión
  posterior» junto a su equivalente; desde allí puede ir a la papelera.
- **Revisión posterior – Mover a la carpeta de fecha:** si una foto está en una carpeta de fecha que no coincide con su
  fecha de captura, «Revisión posterior» muestra la carpeta correcta y la mueve allí con un clic (la carpeta se crea si
  hace falta y el vídeo de una foto en vivo va con ella). Si el nombre del archivo indica otra fecha, usted decide qué
  carpeta es la correcta. «Deshacer el último cambio» lo recupera todo.
- **Buscar duplicados:** nuevo botón en el paso 2 de «Limpiar carpeta». Encuentra fotos y vídeos idénticos byte a byte,
  solo en la misma carpeta (p. ej. «IMG_1234.jpg» e «IMG_1234_1.jpg») o también entre carpetas. Se queda en cada caso
  el archivo sin «_1», «(2)» o «- Copia» en el nombre; los demás aparecen en «Revisión posterior» en el nuevo grupo
  «Duplicados», con el archivo igual al lado. La búsqueda en sí no cambia nada.
- **Progreso del plan de estructura:** al crear el plan (también el plan de nombres de archivo), Fotiqueta muestra
  cuántas fechas de captura ha leído ya y el tiempo restante aproximado; en carpetas grandes se ve que avanza.
- **Nextcloud:** en las carpetas que sincroniza el cliente de Nextcloud, Fotiqueta mueve la fecha del archivo un
  segundo cuando un cambio deja el archivo del mismo tamaño (p. ej. una etiqueta cambiada por otra igual de larga),
  alternando hacia delante y hacia atrás, de modo que siempre se queda en la fecha de captura. De lo contrario,
  Nextcloud nunca subiría esos cambios. En todos los demás casos la fecha del archivo no cambia, como hasta ahora.
- **Índice de contenido:** junto al resumen de la pasada («¿Qué ha hecho esta pasada?») existe ahora el índice de
  contenido («¿Qué hay ahora en mis fotos?»): un archivo HTML por carpeta con todas las etiquetas, descripciones,
  personas, mascotas, álbumes y lugares, además de las fotos sin etiquetas y las fotos de cada álbum. Se crea al final
  de cada pasada, también con «Solo analizar», y en cualquier momento en el editor de etiquetas con «Índice de
  contenido …». Siempre muestra el estado actual, también tras cambios en el editor de etiquetas.
- **Pasada durante la noche:** si el ordenador se apagó tras una pasada, Fotiqueta muestra una vez en el siguiente
  inicio el resumen que normalmente aparece al final de la pasada, con «La última pasada terminó esta noche a las
  03:12», el resultado, la copia de seguridad, «Ver fotos problemáticas» y «Ver resumen». Así el resultado de una pasada
  larga no se pierde por la mañana.
- **Menos fotos omitidas:** si la IA da muy pocas etiquetas (a menudo en escenas con personas), Fotiqueta pregunta una
  vez más. Si sigue sin bastar, la descripción y las etiquetas se escriben de todos modos y la foto aparece en «Fotos
  problemáticas»; antes la foto se quedaba sin descripción. Las fotos con etiquetas de IA anteriores no se modifican,
  para que no se sustituyan por menos etiquetas nuevas.
- **Álbumes como etiquetas:** los álbumes ya no están solo en la base de datos de un programa, sino como etiqueta
  «Album/Nombre» en el archivo, legible para digiKam, Lightroom y cualquier gestor de fotos que lea palabras clave. Una
  foto puede estar en tantos álbumes como quiera y se queda en su sitio. En el editor de etiquetas, «Álbumes …» abre
  una pequeña ventana: añadir o quitar las fotos marcadas, mostrar las fotos de un álbum y «Exportar álbum …»; las
  fotos se copian en una carpeta propia (el destino se elige cada vez, se propone la carpeta de descargas), p. ej. para
  un libro de fotos. Los datos de carpeta tienen un campo «Álbumes»: cada foto de la carpeta y de todas sus subcarpetas
  entra en esos álbumes en la siguiente pasada (o con «En todas las fotos …» en el editor de etiquetas). Los álbumes
  están protegidos como las personas: ninguna pasada de IA ni «Reemplazar todas las etiquetas» los quita.
  **Subálbumes** para varios viajes al mismo destino: «Venezuela/2019» pasa a «Venezuela › Venezuela 2019» (tres niveles
  como máximo); cada palabra clave sigue siendo única aun sin el árbol, y «Venezuela» encuentra todos los viajes.
- **Resumen de la pasada:** al final de cada pasada, «Ver resumen» (en la página «Etiquetar fotos», el botón «Resumen
  de la pasada») muestra con claridad qué ha cambiado la pasada: arriba un resumen de todas las fotos y de las fotos
  problemáticas (las etiquetas nuevas más frecuentes, separadas por contenido y lugares) y debajo, para cada foto, las
  etiquetas y la descripción antes y después: las etiquetas nuevas en verde, las quitadas en rojo y tachadas. Para cada
  foto: abrirla, mostrarla en el Explorador o abrirla directamente en el editor de etiquetas. El mismo resumen se guarda
  como archivo HTML junto al informe CSV (para conservarlo, imprimirlo o guardarlo como PDF), si lo desea con
  miniaturas. Se activa y desactiva en «Etiquetar fotos › Pasada › Desarrollo»; los resúmenes antiguos se limpian con
  «Limpiar carpeta › Limpiar informes antiguos …», solo los más antiguos (el más reciente de cada carpeta se queda) o
  todos.
- **Barra lateral:** los grupos siguen el trabajo: ORGANIZACIÓN, RECONOCIMIENTO, REVISIÓN, HERRAMIENTAS, SISTEMA. Cada
  paso muestra dónde está usted: un número para lo pendiente (p. ej. fotos aún sin etiquetar, archivos por renombrar) y
  una ✓ verde cuando está hecho para la carpeta de imágenes. Sin IA, «Etiquetar fotos» aparece en gris.
- **Datos de carpeta** (antes «Etiquetas fijas y lugar por carpeta»): página propia en la barra lateral que abre
  enseguida una ventana propia; a la izquierda el árbol de carpetas (● = carpeta con datos), en el centro las etiquetas
  fijas como fichas y el lugar para fotos sin GPS, a la derecha todos los datos guardados. El nombre es ahora el mismo
  en todas partes.
- **Editar etiquetas:** la entrada de la barra lateral abre directamente el editor de etiquetas. Las etiquetas de la
  selección aparecen como fichas (oscuras = en todas las fotos, claras = solo en algunas, × quita), y las fichas
  marcadas se resaltan con claridad. La descripción está en un campo azul claro con «✎ cambiar aquí»; el lugar aparece
  en una línea y los campos se despliegan con «Cambiar lugar …».
- **Lectura de carpetas grandes:** el editor de etiquetas muestra el progreso, el número y «Detener la lectura»; las
  primeras fotos aparecen ya durante la lectura. A partir de 2.000 fotos con subcarpetas pregunta antes. El árbol de
  carpetas indica el número de fotos de cada carpeta.
- **Elegir la IA:** el botón junto al modelo de IA se llama «Elegir …» y abre una pequeña pregunta: LM Studio, Ollama o
  sin IA, debajo el modelo. Sin IA, arriba pone «Sin IA – no hace falta modelo».
- **Ventanas propias** (editor de etiquetas, datos de carpeta, asignar caras/animales, fotos problemáticas, revisión
  posterior) se abren exactamente sobre la ventana principal y con el mismo tamaño; al cerrarlas, la ventana principal
  vuelve a estar delante.
- **Los campos de entrada de contenido** (etiquetas, descripción, lugar) son de color azul claro y llevan ✎; las fichas
  de etiquetas están también en fotos problemáticas y en revisión posterior.
- **Los botones** dan una respuesta visible al hacer clic, sin que después quede un marco.
- **Fotos de ejemplo:** en «Técnica y sistema › Programa» se pueden descargar 42 fotos sin personas y sin etiquetas
  (unos 42 MB, con suma de comprobación) y elegirlas enseguida como carpeta de imágenes, y más tarde borrarlas.
- **Textos:** los avisos ya no nombran un almacenamiento en la nube concreto, sino que hablan en general de carpetas en
  la nube y de sincronización o de NAS. El pez de ejemplo en los textos y en el manual es ahora el atún.
- **Manual:** la parte 06 se llama «Editar etiquetas y datos de carpeta»; el manual describe siempre la versión actual y
  ya no indica número de versión.
- **Los mensajes se mantienen:** al final de una pasada se pueden ver uno tras otro el resumen, el índice de contenido o
  las fotos problemáticas; solo «Aceptar» cierra el mensaje.
- **Abreviaturas:** si la descripción dice «IPTV», la etiqueta también es «IPTV» (antes «Iptv»).
- **Registro:** tras una tarea vuelve a plegarse si de lo contrario la página no se vería entera.
- **¿Hay espacio suficiente para la copia de seguridad?** Antes de empezar, Fotiqueta calcula el espacio que necesita
  la copia de seguridad y avisa si no basta, con la posibilidad de elegir enseguida otra carpeta de copias. Si el
  espacio escasea durante la escritura, Fotiqueta se detiene y deja 2 GB libres. Ninguna foto se modifica sin copia de
  seguridad.
- **Datos de carpeta tras «Deshacer»:** el mensaje final indica qué datos siguen guardados y se volverán a escribir en
  la siguiente pasada.
- **Más fiable (revisión externa del programa):** las copias de seguridad de fotos en un NAS se pueden restaurar; los
  álbumes quitados de las fotos ya no reaparecen en otros campos; las etiquetas de personas se escriben como los nombres
  de mascotas y tienen en cuenta mayúsculas y minúsculas; la búsqueda de caras y animales omite las carpetas ocultas de
  papelera y de copias de seguridad; al cerrar se terminan de escribir las exportaciones en curso; la rueda del ratón
  sigue funcionando en todas partes después de la lista de datos de carpeta, también con panel táctil. Si se quita un
  álbum de los datos de carpeta, sus subálbumes se van con él (de lo contrario la foto seguiría bajo el álbum).
- **Limpiar carpeta:** si no se puede crear un plan (p. ej. porque el anterior sigue abierto en una hoja de cálculo),
  Fotiqueta lo indica y ya no ofrece ejecutar el plan antiguo.
- **Lugar para la IA:** si lo desea, la IA conoce el lugar a partir de los datos GPS ya antes del análisis y puede
  nombrar con más precisión lo que se ve (predeterminado; se cambia con «antes de la IA / después de la IA» en
  «Pasada › Datos de lugar»).
- **Valores de estado:** nuevo orden; lo que cambia durante la pasada se resalta en azul, y «Pendiente» se ilumina un
  momento en verde con cada foto.
- **Datos de carpeta:** también las fotos que la IA omite (p. ej. totalmente desenfocadas) reciben el álbum, las
  etiquetas fijas y el lugar de la carpeta.
- **Mensajes:** los avisos, errores y preguntas de sí o no aparecen con el estilo del programa en lugar de como
  ventanas de Windows.
- **Escribir los datos de carpeta, más fiable:** «Escribir en las fotos …» y la pasada hacen ahora lo mismo en todos los
  casos: tras escribir etiquetas fijas, las etiquetas de la IA siguen siendo sustituibles; un subálbum que pide una
  subcarpeta más abajo se queda en la foto, y lo que se quitó en las subcarpetas también sale. El «!» amarillo
  desaparece exactamente cuando todo está de verdad en las fotos. Si el archivo con los datos de carpeta está bloqueado
  o dañado en ese momento, la pasada ya no quita etiquetas fijas de las fotos.
- **Resumen de la pasada:** muestra también qué recibieron de los datos de carpeta las fotos sin etiquetas de IA, y los
  álbumes quitados.
- **Final de la pasada:** si no se puede guardar el informe CSV (unidad de red desconectada, disco lleno), aparece un
  aviso; el índice de contenido y el resumen de comparación se crean igualmente.
- **Componentes actualizados:** ExifTool 13.68 (antes 13.66), Python 3.14.11 (antes 3.14.10) y openai 3.73.0 (antes
  3.65.0); los demás paquetes (numpy, onnxruntime, Pillow, geopy, PyInstaller) ya estaban al día.

## Versiones anteriores

Las versiones V26.11.20 a V26.12.08 se describen en las [notas de la versión en alemán](../de/Release_Notes.md).
