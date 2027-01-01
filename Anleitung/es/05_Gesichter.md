# Fotiqueta – Caras y mascotas

*Parte 05 del manual · volver al [índice](00_Uebersicht.md)*

Esta parte describe dos herramientas que se manejan igual: el **reconocimiento facial** (personas, página «Caras») y el
**reconocimiento de sus mascotas** (perros y gatos, página «Mascotas», más abajo).

## Página «Caras»

El reconocimiento facial encuentra caras en sus fotos, propone nombres y escribe los nombres confirmados en las fotos
con el estándar habitual, el que leen p. ej. digiKam y Lightroom. **Todo se ejecuta localmente**, sin tarjeta gráfica
(unos 0,3 s por foto) y también sin servidor de IA. Se basa en dos modelos de licencia libre en la carpeta `modelle`
junto a la EXE: YuNet encuentra las caras y SFace crea una «huella» de cada cara.

### En tres pasos

Arriba está la **biblioteca de fotos**: la **carpeta superior de todas las fotos** en las que ya hay caras con nombre,
p. ej. en su gestor de fotos o con Fotiqueta (normalmente toda su carpeta de imágenes personal). No la confunda con la **carpeta de
imágenes** de la cabecera, que es la que se está procesando. Debajo, los tres pasos, cada uno con su estado:

| Paso | Botón | Efecto |
|---|---|---|
| **1** | **Aprender nombres** | Lee todas las caras ya nombradas de la biblioteca de fotos y recuerda cómo son sus personas. La primera vez tarda: lectura de los nombres existentes (unos 5 minutos para unas 15.000 fotos) y luego unos 0,3 s por foto con cara (en total, unos 20 minutos). Después, solo las fotos nuevas o cambiadas. |
| **2** | **Buscar caras** | Busca las caras en la carpeta de imágenes con sus subcarpetas, también sin etiquetar, p. ej. para carpetas antiguas ya etiquetadas. Las fotos ya revisadas y sin cambios se omiten. |
| **3** | **Asignar caras** | Abre la ventana para confirmar (abajo); «37 pendientes» indica las caras que esperan una decisión. |

El **siguiente paso pendiente** tiene un marco azul y el botón azul; los pasos terminados muestran «✓ hecho» y los
posteriores aparecen en gris («tras el paso 1»). Un indicador rojo dice lo que falta («pendiente · nunca aprendido»,
«aún no buscado»), uno naranja si lo aprendido está desactualizado («312 fotos nuevas desde el aprendizaje»). La línea de
debajo lo resume y con **«Seguir con el paso N →»** lleva directamente al siguiente. El indicador numérico junto a
«Caras» en la barra lateral muestra las caras pendientes en la carpeta de imágenes; cuando todo está buscado y asignado,
muestra una ✓ verde.

Mientras se aprende, se busca o se escribe, aparece debajo una fila con **Pausa** (a la izquierda, en amarillo) y el botón
rojo **Detener** (a la derecha). **Pausa** se detiene antes de la siguiente foto y **▶ Continuar** sigue
desde allí; la pausa no cuenta para el tiempo restante ([Interfaz](03_Oberflaeche.md), «Iniciar, pausa y detener»).
Detener funciona también durante
la lectura de los nombres existentes; lo aprendido o buscado hasta ese momento queda guardado y la próxima vez continúa
desde ahí. El progreso y el tiempo restante se muestran encima del registro, abajo, también durante la lectura de los
nombres, que en carpetas grandes tarda unos minutos.

Mientras haya una pasada o una tarea en marcha en cualquier sitio, los botones de las páginas «Caras» y «Mascotas»
están en gris («Hay una tarea en curso»); después vuelven los números.

**Orden recomendado:** deje que **Aprender nombres** se ejecute una vez completo; después etiquete o busque caras: así
las sugerencias llegan enseguida. Aprender más tarde también funciona hacia atrás: al abrir la ventana, las sugerencias
se recalculan a partir de las huellas guardadas y no hace falta volver a buscar.

### Al etiquetar

| Ajuste | Efecto |
|---|---|
| Buscar las caras al etiquetar | Tras la última foto de una pasada normal se buscan las caras de las fotos procesadas. Los nombres **no** se escriben en ese momento; eso solo ocurre en «Asignar caras». |
| también en modo comparación | Busca también tras una pasada de comparación (tampoco escribe nada). Solo se puede usar si «buscar al etiquetar» está activado. Con «Solo analizar» nunca se busca. |

La casilla «Buscar las caras al etiquetar» está también en «Etiquetar fotos › Pasada»: es el mismo ajuste. Lo mismo vale
para la casilla de las mascotas.

### Vista y sugerencias

*Ancho mínimo de una cara* (por defecto 80 píxeles) y *nitidez mínima* (100) ocultan caras pequeñas o desenfocadas.
*Sugerencias* (prudente … generoso) determina a partir de qué similitud se propone un nombre; *Agrupar desconocidos*
(estricto … flexible), cuánto deben parecerse las caras desconocidas para contar como la misma persona. **Valores por
defecto** lo restablece todo. Los cambios se aplican al momento en la ventana abierta. El botón **Ajustes …** de la
ventana lleva aquí.

### Privacidad y rama de personas

Las huellas y los recortes de caras son **datos biométricos**. Se quedan en este ordenador, en
`%APPDATA%\Fotiqueta\Gesichter`; **Borrar colección aprendida y datos de caras …** los elimina por completo (también de
las copias automáticas previas a una importación). Al trasladarse a un ordenador nuevo solo van si usted lo elige
expresamente ([Puesta en marcha](01_Installation.md)). *Rama para nombres de personas* (por defecto «Personen», habitual en
colecciones de fotos en alemán) es la rama bajo la que se guardan las etiquetas de personas.

## Ventana «Asignar caras»

Se abre con el paso 3 de la página **Caras** o desde la línea «Asignar
ahora →». Si hay fotos aún no buscadas, Fotiqueta pregunta antes: **Buscar ahora** (después se abre la ventana),
**Abrir ya** (esas fotos faltarán entonces en la ventana) o **Cancelar**.

| Zona | Contenido |
|---|---|
| Cabecera | Nombre de la carpeta de imágenes, «Pendientes: N caras en M fotos»; **Volver a leer**, **Ajustes …**, **Cerrar**. |
| Grupos (izquierda) | **Sugerencias**, por persona con su imagen; **Desconocidos**: «Desconocido 1, 2 …» (caras desconocidas parecidas de la misma persona) y «Sueltos»; **Ya nombradas en las fotos**: primero «Revisar» (nombres existentes que se parecen claramente más a otra persona; tecla B «Mantener el nombre existente»; solo aparece si hay algo que revisar) y debajo **un grupo por persona** con imagen y número, p. ej. «Anna (12)», para ver quién está ya nombrado en la carpeta (también los nombres mantenidos con B); **Hechos / aplazados**: Más tarde, Confirmados, Ignorados, No es una cara. |
| Caras (centro) | Miniaturas con la similitud en un distintivo arriba a la izquierda de la imagen y, debajo, el nombre y el estado en el color del tipo (véase más abajo). Tamaño de imagen Pequeño/Mediano/Grande arriba a la derecha; para «Grande», Fotiqueta recorta imágenes más nítidas de las fotos. «nuevo» marca sugerencias recién calculadas. Si solo se ha aprendido **una** persona, como mucho hay «revisar»: «seguro» necesita la comparación con una segunda. |
| Vista previa (derecha) | **La foto entera** con todas las caras y sus nombres o sugerencias; un clic abre la vista grande con zoom, en la que también funcionan las teclas. Debajo, sugerencia, similitud y la siguiente persona más parecida; los botones están fijos abajo. |

**Colores de las miniaturas:**

| Indicación | Significado |
|---|---|
| **seguro** – texto verde, sin marco | La sugerencia encaja muy bien. |
| **revisar** – marco amarillo | Parecida, pero no clara: mírela. |
| **desconocido** – marco gris | No se conoce ningún nombre que encaje. |
| **✓ confirmado** – marco verde oscuro | Ya decidido; puede que aún no esté escrito en las fotos. |
| **otro nombre** – marco rojo grueso | La sugerencia ha cambiado entretanto y ya no corresponde al grupo abierto. |

| Acción | Tecla | Efecto |
|---|---|---|
| Confirmar: *nombre* | Enter | Aceptar la sugerencia (para todas las caras seleccionadas). |
| Otro nombre … | N | Elegir de la lista; arriba, las 3 personas más parecidas con su imagen. |
| Nombre nuevo … | Ctrl+N | Escribir un nombre nuevo; pasa enseguida a ser base para más sugerencias. |
| Más tarde | S | Nombre importante, pero ahora desconocido; vuelve a aparecer. |
| Ignorar (no asignar) | I | Caras reales pero sin importancia (fiesta, calle, playa); no vuelven a aparecer. |
| No es una cara (detección errónea) | K | Se detectó una cara donde no la hay. |
| De nuevo pendiente | O | Restablecer la decisión. |
| Deshacer | Ctrl+Z | Deshacer la última decisión (sobrevive incluso a un reinicio). |
| Seleccionar | Ctrl+A, trazar un marco, Ctrl/Mayús+clic, barra espaciadora | Varias caras a la vez; los botones muestran el número («Confirmar (3)»). |
| **Marcar seguros** | – | Selecciona solo las caras verdes del grupo; después confírmelas juntas con Enter. Útil en grupos grandes que también contienen sugerencias dudosas. |

Las teclas son letras fijas (de las palabras alemanas) en todos los idiomas; los botones las muestran.

**Otro nombre en el grupo:** encima de las imágenes pone entonces, p. ej., «1 nombre distinto: Ben – mostrar». Un clic
lleva a la cara; con la barra espaciadora la quita de la selección. Si pasa el ratón por **Confirmar**, ve todos los
nombres con su número.

**Vista grande con zoom:** la rueda del ratón amplía en el punto donde está el puntero (hasta ocho veces); con el
botón del ratón pulsado se mueve la vista. Abajo a la derecha están además **−**, **+** e **Imagen completa** (teclas
−, +, 0). Un clic en otra cara la selecciona.

Tras cada decisión se recalculan las sugerencias: **ponga una vez un nombre nuevo y la misma persona se propone enseguida
en las demás fotos.** (Probado: una persona nueva nombrada una vez, 62 caras más propuestas al momento, 67 fotos
escritas, todas correctas.) «Ignorar todos los desconocidos restantes …» ordena al terminar la revisión; «Como imagen de
la persona» elige la imagen de una persona en la lista.

**Escribir en las fotos** (abajo a la derecha, en verde en cuanto hay algo pendiente) escribe todos los nombres
confirmados como región de cara (MWG y Microsoft) y como etiquetas de persona (TagsList «Personen/…», jerarquía de
Lightroom, Subject, IPTC), con el estándar habitual que leen gestores de fotos como digiKam y Lightroom. Así también se
pueden corregir nombres existentes. Si una foto aún no tiene lista de etiquetas, Fotiqueta la crea con las palabras clave
existentes.

- **Siempre con copia de seguridad**, sea cual sea el modo de «Etiquetar fotos»; se deshace en «Copias de seguridad»
  (tipo «Asignar caras»; sin carpeta de copias, como archivo `…_original` junto a la foto).
- La ventana desaparece mientras tanto y la escritura sigue en la ventana principal (progreso con barra y tiempo restante, «Foto 3 de
  64», en el registro de la página «Caras»). La ventana principal pasa al frente; al terminar vuelve la ventana de asignación.
- **Pausa** y **Detener** actúan antes de la siguiente foto; los demás nombres siguen confirmados y se pueden escribir más tarde.
- Al cerrar con nombres confirmados aún sin escribir: pregunta **Escribir ahora / Más tarde (queda guardado) /
  Cancelar**. **Esc** también cierra (con la misma pregunta).
- **Después, vuelva a leer los metadatos en el gestor de fotos** (digiKam: «Volver a leer los metadatos de los
  archivos», ver [Su gestor de fotos](13_digiKam.md)); si no, conservará los nombres antiguos. Antes de
  escribir por primera vez, mejor pruébelo con una copia de algunas fotos.

> **Límites:** los bebés y los niños pequeños se confunden con facilidad; las caras muy pequeñas, desenfocadas o muy
> giradas se ocultan. Las sugerencias «seguro» fueron prácticamente siempre correctas en las pruebas; conviene revisar
> las de «revisar».

## Página «Mascotas»

Fotiqueta encuentra **perros y gatos** en sus fotos y reconoce **a sus propias mascotas**. Los nombres confirmados pasan
a las fotos como etiqueta **«Haustiere/Nombre»** (p. ej. «Haustiere/Cora»; «Haustiere» es «mascotas» en alemán): los
gestores de fotos como digiKam los muestran bajo «Haustiere», separados de las personas. Todo se ejecuta localmente y
sin tarjeta gráfica (unos 0,12 s por foto). Se basa en dos modelos de licencia libre de la carpeta `modelle`: NanoDet
encuentra los animales y DINOv2 crea una «huella» de cada animal.

A diferencia de las caras, **no hace falta trabajo previo**: Fotiqueta aprende al asignar. La primera vez usted nombra un
grupo de animales parecidos; después, los mismos animales se proponen en las demás fotos.

### En dos pasos

| Paso | Botón | Efecto |
|---|---|---|
| **1** | **Buscar animales** | Busca perros y gatos en la carpeta de imágenes con sus subcarpetas. Las fotos ya revisadas y sin cambios se omiten. |
| **2** | **Asignar animales** | Abre la ventana para nombrar y confirmar (abajo); «5 pendientes» indica los animales que esperan una decisión. |

El estado, los colores y la línea «Seguir con el paso N →» o «Asignar ahora →» funcionan como con las caras; el
indicador numérico junto a «Mascotas» en la barra lateral muestra los animales pendientes (✓ cuando todo está hecho). Mientras se busca, aprende o
escribe, aparece el botón rojo **Detener**; lo hecho hasta ese momento queda guardado. A su izquierda está **Pausa**.

### Al etiquetar

| Ajuste | Efecto |
|---|---|
| Buscar las mascotas al etiquetar | Por defecto: activado. Tras la última foto de una pasada normal se buscan los animales de las fotos procesadas. Los nombres **no** se escriben en ese momento. |
| también en modo comparación | Busca también tras una pasada de comparación (tampoco escribe nada). Solo se puede usar si «buscar al etiquetar» está activado. Con «Solo analizar» nunca se busca. |

### Vista y sugerencias

| Ajuste | Efecto |
|---|---|
| Tamaño mínimo de una mascota | 64 píxeles por defecto (lado más corto, referido a una foto de 1.600 px de lado largo). Los animales más pequeños (lejos, al fondo) no se muestran. |
| Nitidez mínima de una mascota | 40 por defecto, 0 = desactivado. Los animales movidos no se muestran. Escala propia, no comparable con la nitidez de las caras; los animales oscuros tienen por naturaleza valores más bajos. |
| Sugerencias / Agrupar desconocidos | Controles deslizantes como en las caras; el centro es el ajuste probado en el test. **Valores por defecto** lo restablece todo. |

### Aprendizaje, privacidad y rama

Los datos de mascotas (huellas, recortes, sus decisiones por carpeta) se quedan en este ordenador, en
`%APPDATA%\Fotiqueta\Tiere`; **Borrar datos de animales …** los elimina (los nombres en las fotos se quedan). No son datos
biométricos de personas, por eso van siempre al trasladarse a un ordenador nuevo ([Puesta en marcha](01_Installation.md)).

**Aprender de la biblioteca de fotos** solo es necesario si ya hay nombres de mascotas como etiqueta «Haustiere/Nombre»
en fotos de la biblioteca de fotos (página «Caras»), por ejemplo en un segundo ordenador o tras «Borrar datos de
animales». Aprende de fotos con exactamente un animal y un nombre. *Rama para nombres de mascotas* (por defecto
«Haustiere») no se llama «Tiere» («animales») a propósito: muchas colecciones guardan allí las especies («Tiere/Hund»).
**Todo lo que está bajo esta rama cuenta como nombre de mascota**, así que no guarde especies allí (no
«Haustiere/Hund»). Una rama anidada como «Tiere/Haustiere» también funciona; dejarla vacía, no.

Los nombres de mascotas están **protegidos** como los de personas: ninguna pasada de IA, ningún «Reemplazar TODAS las
etiquetas existentes» y ninguna lista de palabras no deseadas los quita. En el editor de etiquetas aparecen como
etiquetas normales y también se pueden corregir allí, aunque es mejor hacerlo aquí, porque Fotiqueta aprende de ello.

## Ventana «Asignar animales»

La estructura, las teclas, la vista grande, la selección y deshacer son los mismos que en la ventana «Asignar caras»
(arriba). Las diferencias:

| Zona / acción | Con las mascotas |
|---|---|
| Grupos | **Sugerencias** por animal con su imagen; **Desconocidos**: grupos de animales parecidos y «Sueltos»; **Ya nombrados (etiqueta «Haustiere/…»)**: «Revisar» (solo si hay algo que revisar) y un grupo por animal con número, p. ej. «Cora (64)». |
| Primer inicio | Aún no hay sugerencias. Seleccione un grupo en «Desconocidos» (Ctrl+A) y póngale nombre con **Nombre nuevo …** (Ctrl+N); las fotos parecidas de la misma situación suelen acabar juntas en un grupo. Después llegan sugerencias en otras fotos. |
| Ignorar | **I**: un animal real, pero no suyo (perro ajeno, animal del zoo); no vuelve a aparecer. «Ignorar todos los desconocidos restantes …» quita de una vez los animales ajenos. |
| No es un animal | **K**: el buscador de animales se equivocó (piedra, sombra, cojín …). |
| «¿doble?» | Miniatura con marco amarillo, «¿doble?» y «como Cora»: el animal se parece mucho a un nombre que **ya está asignado en esta foto**; normalmente es el mismo animal encontrado dos veces. Ignórelo con **I** (o K); si de verdad es otro animal, asígnele un nombre. |
| Escribir en las fotos | Solo escribe la etiqueta «Haustiere/Nombre» (TagsList, jerarquía de Lightroom «Haustiere\|Nombre», Subject, IPTC), **sin marco**. Siempre con copia de seguridad; se deshace en «Copias de seguridad» (tipo «Asignar animales»). Una corrección quita el nombre antiguo, salvo que otro animal de la foto se siga llamando así; una persona con el mismo nombre conserva su palabra clave. |

Después, vuelva a leer los **metadatos** en el gestor de fotos (digiKam: «Volver a leer los metadatos de los archivos»).

> **Experiencia de la prueba** (fotos propias de dos años): el perro propio se reconoció a lo largo de meses y
> situaciones (dentro de casa, nieve, prado, coche), un perro ajeno quedó bien separado y ningún animal ajeno recibió un
> nombre «seguro». Las detecciones erróneas del buscador de animales (piedras, sombras) no reciben sugerencia por sí
> solas.
> **Límites:** la indicación perro/gato del buscador de animales no es fiable (los perros tumbados suelen contar como
> gatos) y por eso nunca se escribe como etiqueta. El mayor riesgo son animales ajenos **de la misma raza y color**:
> revise brevemente las sugerencias, como con las caras. Si solo se ha aprendido **un** animal, como mucho hay
> «revisar». Un segundo animal pequeño que está casi por completo encima o delante de uno grande (cachorro sobre el
> perro) no se encuentra, a propósito, para que el mismo perro no cuente dos veces (cabeza y perro entero).
