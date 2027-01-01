# Fotiqueta – Editar etiquetas y datos de carpeta

*Parte 06 del manual · volver al [índice](00_Uebersicht.md)*

## Editar etiquetas: el editor de etiquetas

Con el editor de etiquetas edita a mano las etiquetas de **muchas fotos a la vez**: reemplazar una etiqueta errónea en
todas las fotos de una carpeta, añadir una que falta, corregir el lugar. Es el complemento rápido de la IA: lo que la IA
no puede saber (ocasión, especie animal, lugar sin GPS) lo indica usted aquí, o corrige después lo que reconoció mal.

**Caso típico:** 81 fotos «talar árbol»; la IA escribió en todas «talar árbol», pero era un tilo; en 5 fotos el GPS
impreciso del móvil dio un pueblo vecino. En el editor de etiquetas: seleccionar todas las fotos, reemplazar «talar
árbol» → «talar tilo», seleccionar las 5 fotos, elegir el lugar de la lista y escribir: un minuto en vez de 86 cambios
sueltos.

Un clic en **Editar etiquetas** de la barra lateral (grupo REVISIÓN) abre directamente la ventana **Editor de
etiquetas** para la **carpeta de imágenes** de arriba, justo encima de la ventana principal. Si no hay carpeta de
imágenes o hay una pasada en curso, aparece un aviso; la página explica entonces el procedimiento en tres pasos y tiene
el botón **Abrir el editor de etiquetas** para más tarde.

## Estructura de la ventana

| Zona | Contenido |
|---|---|
| Cabecera | La ruta completa de la carpeta («¿dónde estoy?»), **Índice de contenido …**, **Mostrar en el Explorador**, **Abrir otra carpeta …**, **Cerrar**. |
| Carpetas (izquierda) | El árbol de carpetas bajo la carpeta elegida y, a su lado, el **número de fotos** de cada carpeta (contado en segundo plano). Las carpetas con datos de carpeta propios tienen un **punto de color semáforo** en el icono (explicado debajo del árbol): verde = guardados en todas las fotos, amarillo = no guardados en todas las fotos, gris = aún sin comprobar. Debajo, los **datos de carpeta** de la carpeta elegida, solo para ver; vea más abajo. |
| Fotos (centro, la parte más grande) | Todas las fotos de la carpeta como miniaturas, si lo desea **con subcarpetas**. Tamaño **Pequeño / Mediano / Grande** (se recuerda). Las fotos con cambios aún sin escribir tienen un **marco verde**. |
| Editar (derecha) | Vista previa de la foto seleccionada (con personas y aviso de GPS), **Etiquetas de la selección**, **Descripción**, **Lugar de la selección** y abajo **Descartar** / **Escribir en las fotos seleccionadas (N)**. |

Los separadores entre las zonas se pueden mover; el espacio adicional (p. ej. maximizada) va a las fotos.

**Lectura:** las fotos se leen en segundo plano y la ventana sigue respondiendo. Encima de las miniaturas aparecen una
barra estrecha, **Detener la lectura** y el estado: primero «Contando fotos …», luego «Leyendo etiquetas: 120 de 580
fotos · quedan aprox. 19 s» y al final «580 fotos – lectura completada en 12 s». Las primeras fotos aparecen mientras se
lee el resto y ya se pueden seleccionar. Si **con subcarpetas** hay más de 2.000 fotos, la ventana pregunta
antes: **Leer todas** o **Solo esta carpeta**. En un NAS o en un almacenamiento en la nube que primero descarga las
fotos, la lectura tarda más. Si en la carpeta elegida no hay fotos, pero sí en sus subcarpetas, en el centro aparece «En
esta carpeta no hay fotos – pero sí 580 en las subcarpetas.» con el botón **Mostrar con subcarpetas**.

**Carpetas muy grandes:** incluso con decenas de miles de fotos la ventana sigue estable. Fotiqueta conserva solo las
miniaturas alrededor de la parte visible; si sigue desplazándose, las imágenes aparecen poco después: primero las
visibles y luego las de debajo.

**Seleccionar:** clic = una foto, Ctrl+clic = añadir/quitar, Mayús+clic = intervalo, **trazar un marco** = varias,
**Ctrl+A** = todas, **Esc** = quitar selección y filtro. Un **doble clic** en una miniatura o en la vista previa abre la
vista grande (←/→ para pasar, Esc cierra).

## Etiquetas de la selección

Las etiquetas de las fotos seleccionadas aparecen como **fichas** dentro de un marco: **oscura** = en todas las fotos
seleccionadas, **clara** = solo en algunas (con el número, p. ej. «atún 12/30»). Las etiquetas recién añadidas aparecen
en **verde**, las marcadas para quitar en **rojo tachado**, las personas en **gris** (esas se editan en
[Caras](05_Gesichter.md)) y las etiquetas protegidas en **negrita**. Un clic selecciona una ficha (azul con ✓;
Ctrl/Mayús: varias). Sin foto seleccionada o sin etiquetas, un aviso en el marco dice qué hacer. Los nombres de
mascotas («Haustiere/Cora») aparecen aquí como etiquetas normales y se pueden corregir, aunque es mejor hacerlo en
[Mascotas](05_Gesichter.md), porque allí Fotiqueta aprende. Si añade aquí un nombre de mascota ya existente a más
fotos, también va allí bajo «Haustiere/…». Los **álbumes** aparecen como fichas propias «Álbum: nombre»; el botón
**Álbumes …** abre la ventana «Álbumes» ([Álbumes](17_Alben.md)).

| Acción | Efecto |
|---|---|
| ✎ Etiqueta: … **Añadir** | Añade la etiqueta a todas las fotos seleccionadas. Varias etiquetas, con comas. Al escribir, la lista propone etiquetas de la carpeta y del vocabulario. |
| **×** en la ficha (o seleccionarla y pulsar **Supr**) | Quita la etiqueta de todas las fotos seleccionadas. |
| **Reemplazar …** | Reemplaza exactamente una etiqueta seleccionada en todas las fotos seleccionadas que la llevan, también solo la grafía («atún» → «Atún»). La etiqueta mantiene su lugar en la jerarquía de etiquetas. |
| **Fotos con esta etiqueta** (o doble clic en la ficha) | Muestra y selecciona solo las fotos con esa etiqueta. Esc vuelve a mostrar todas. |
| Clic derecho → **Proteger etiqueta** / **Quitar protección** | Añade la etiqueta a la biblioteca de etiquetas protegidas (`Etiquetas_protegidas.txt` en la carpeta del idioma de las etiquetas) o la quita. Las etiquetas protegidas nunca desaparecen al reemplazar (ver [Palabras clave y bibliotecas](09_Schlagwoerter.md)); funciona mientras **Lista de protección activa** esté marcada en «Etiquetar fotos › Palabras clave». |

## Descripción y lugar

**Descripción (solo con una foto):** si hay exactamente una foto seleccionada, su descripción aparece en un campo azul
claro y se puede cambiar directamente; **✎ editar aquí**, en el título, pone el cursor dentro. Si hay varias fotos o
ninguna seleccionada, un aviso indica que la descripción solo se puede editar con una foto. Los saltos de línea se
convierten en espacios al escribir: la descripción queda en la foto en una sola línea.

**Lugar de la selección:** una línea muestra el lugar de las fotos seleccionadas: «Ningún lugar indicado» o, si los
valores son distintos, «Lugares distintos» con cada lugar y su número. **Cambiar lugar …** despliega las listas de
lugar, región y país (con número, p. ej. «Pueblo Ejemplo (76)»); **Ocultar campos** las vuelve a recoger. La última
entrada **«✎ escribir …»** admite un nombre nuevo. **Aplicar lugar (cambiar también las etiquetas de lugar)** pone el
lugar en las fotos seleccionadas y cambia también las etiquetas de lugar (fuera el nombre antiguo, dentro el nuevo).
Mientras un lugar cambiado no se haya aplicado, el botón está azul; si no, **Escribir en las fotos seleccionadas** lo
aplica por sí mismo. «(distintos)» deja el valor de cada foto como está. Las **coordenadas GPS no cambian**: por eso,
una pasada posterior con búsqueda de lugar puede volver a determinar desde el GPS un lugar corregido aquí.

## Datos de carpeta: etiquetas fijas, álbumes y lugar por carpeta

Para una carpeta –y todas sus subcarpetas– usted fija lo que va a **cada** foto: **etiquetas fijas** (p. ej. «atún»,
«confirmación»), **álbumes** y el **lugar de la toma para fotos sin GPS**. Se trata siempre de la carpeta de imágenes de
arriba o de una de sus subcarpetas. Los datos de carpeta solo se editan en la ventana «Datos de carpeta»; el editor de
etiquetas los muestra a la izquierda, debajo del árbol de carpetas.

**Ventana «Datos de carpeta»:** la página **Datos de carpeta** de la barra lateral (grupo ORGANIZACIÓN) la abre
directamente; también el botón **Datos de carpeta …** en «Etiquetar fotos › Pasada» y **Editar datos de carpeta …** en
el editor de etiquetas (entonces con la carpeta elegida allí; al cerrar se vuelve al editor de etiquetas). Un editor de
etiquetas abierto se cierra antes, con una pregunta si hay cambios sin escribir. La ventana tiene tres zonas:

| Zona | Contenido |
|---|---|
| Carpetas (izquierda) | El árbol de carpetas de la carpeta de imágenes; las carpetas con datos propios tienen un punto de color semáforo (verde = guardados en todas las fotos, amarillo = no guardados en todas las fotos, gris = aún sin comprobar). Tras guardar está en amarillo hasta que los datos estén en todas las fotos. Se comprueba al leer las fotos en el editor de etiquetas, con «Escribir en las fotos …» y después de una pasada. Un clic elige la carpeta. |
| Datos para esta carpeta (centro) | Nombre y ruta de la carpeta; «Heredado: …» si una carpeta superior tiene etiquetas fijas o un lugar; **✎ Etiquetas fijas** y **✎ Álbumes** como fichas (escribir, Intro añade, × quita, doble clic renombra); **✎ Lugar: solo para fotos sin GPS** (lugar, región, país); **Guardar** y **Escribir en las fotos …**. |
| Datos guardados (derecha) | Un bloque por carpeta: icono con punto, nombre y, debajo, etiquetas fijas y álbumes como fichas y el lugar. Un clic carga la carpeta a la izquierda para editarla; **Quitar los datos seleccionados** borra sus datos. |

| Campo | Efecto |
|---|---|
| Etiquetas fijas | Van a **cada** foto de la carpeta, diga lo que diga la IA, como etiquetas suyas (no están en el registro de IA y «Reemplazar etiquetas de IA anteriores» no las quita). También a la lista de la jerarquía (TagsList) si la foto tiene una. Los sinónimos y las palabras no deseadas no se aplican a ellas. |
| Álbumes | Cada foto entra en estos álbumes ([Álbumes](17_Alben.md)). A diferencia de las etiquetas y el lugar, **los álbumes se suman a través de los niveles**: los álbumes heredados de una carpeta superior aparecen en el campo en blanco con borde azul («vale también aquí, cambiar solo allí»). |
| Lugar / región / país | Se escribe como un lugar obtenido con OpenStreetMap (campos de lugar y etiquetas de lugar), **solo en fotos sin GPS**; las coordenadas reales tienen prioridad. No va a internet y por eso vale también con la resolución de lugares desactivada. |

**Guardar y escribir en las fotos:**

- **Guardar** solo se puede usar y está en azul cuando algo ha cambiado. Se guarda el pequeño archivo
  `_Fotiqueta_Ordner.json` en la carpeta. Vale en **cada pasada posterior** y va a la IA como pista. Una subcarpeta puede
  tener sus propios datos; para etiquetas fijas y lugar gana el dato más cercano.
- Después de guardar, la ventana pregunta: **Vale a partir de la próxima pasada; ¿escribir ya en las fotos?** –
  **Escribir en las fotos …** o **Más tarde**. Con «Más tarde», un **!** amarillo en la barra lateral junto a «Datos de
  carpeta» (y junto a «Álbumes» si afecta a un álbum) lo recuerda hasta que todo esté en las fotos. Lo que
  cambie durante una pasada también queda pendiente hasta que lo escriba o lo haga la próxima pasada.
- **Escribir en las fotos …** lee las fotos de la carpeta con sus subcarpetas (con progreso y **Cancelar**), muestra en
  una pregunta lo que recibe cada foto (datos propios y heredados por separado; el lugar solo en fotos sin GPS) y luego
  escribe, **siempre con copia de seguridad** (deshacer en «Copias de seguridad», tipo «Datos de carpeta»). El
  resultado se indica con un ✓ verde («Datos de carpeta escritos en 43 fotos»), en rojo si hubo errores. Si ya está todo
  en las fotos (punto verde), el botón está gris. Las etiquetas de la IA siguen siendo etiquetas de IA: «Reemplazar
  etiquetas de IA anteriores» sigue funcionando en la próxima pasada.
- **Quitar:** lo que quite de los campos queda **tachado en rojo** hasta guardar (doble clic lo recupera). «Escribir en
  las fotos …» lo quita también de las fotos, solo si ningún otro dato de carpeta lo sigue pidiendo; la pregunta lo
  muestra en amarillo («Se quitará de 59 fotos: álbum «Diciembre» (con subálbumes)»).
  Un subálbum que una subcarpeta sigue pidiendo se queda; lo que se quitó en subcarpetas sale a la vez. Un **álbum** quitado se recuerda en la carpeta hasta que haya salido de todas las fotos: al
  guardar, la ventana pregunta **Quitar de las fotos ahora …** o **En la próxima pasada**; entonces lo quita la próxima
  pasada. El lugar nunca se quita.
- **Renombrar:** doble clic en una ficha propia abre «Renombrar álbum» o «Renombrar etiqueta fija». El nombre nuevo
  queda en el campo y el antiguo, tachado en rojo hasta guardar; «Escribir en las fotos …» cambia uno por otro en las
  fotos. Las entradas heredadas se renombran en la carpeta donde están.
- **Protección contra cambios dobles:** si los datos se cambiaron entretanto en otro sitio (p. ej. «Renombrar álbum» en
  la ventana «Álbumes») y usted no cambió nada aquí, la ventana carga el estado nuevo sin preguntar. Si usted también
  cambió algo aquí, **Guardar** pregunta en amarillo: **Usar lo guardado** o **Guardar mis entradas**.
- Al cambiar de carpeta, al cerrar o al salir de Fotiqueta con datos sin guardar, la ventana pregunta: **Guardar**, **No
  guardar** o **Cancelar**.

**En el editor de etiquetas** los datos de la carpeta elegida están a la izquierda, debajo del árbol de carpetas
–etiquetas fijas y álbumes como fichas (las heredadas con borde blanco), el lugar como línea– junto con una línea que
dice si ya están en las fotos mostradas: en verde **«✓ Guardados en todas las fotos mostradas.»** o en amarillo **«No
guardados en todas las fotos: 42 de 42 fotos mostradas»**. **Editar datos de carpeta …** abre la ventana con esa
carpeta.

- A las **personas** es mejor ponerles nombre con el reconocimiento facial ([Caras y mascotas](05_Gesichter.md)) que como
  etiqueta fija. El nombre de la carpeta sigue yendo a la IA como pista: una carpeta «Max Fischer» puede leerse como
  nombre de persona.

> **Por qué ayuda tanto:** la IA no puede ver muchas cosas, por ejemplo de qué especie de pez se trata. En la prueba, un
> modelo escribió una especie de pez equivocada en 27 fotos cuando el nombre de la carpeta no la mencionaba, y solo en
> 7 con un nombre de carpeta significativo. Como etiqueta fija, la especie correcta está con seguridad en cada foto.
> Unas pocas buenas pistas antes de la pasada de IA ahorran mucho trabajo posterior.

## Escribir

Todos los cambios quedan primero solo **marcados**. Solo **Escribir en las fotos seleccionadas (N)** (verde oscuro en
cuanto hay algo pendiente) los traslada a las fotos seleccionadas; una pregunta muestra qué cambia en cada foto.

- **Siempre con copia de seguridad**: la pasada aparece en «Copias de seguridad» con el tipo «Editor de etiquetas» y se
  puede deshacer allí ([Copias de seguridad y deshacer](11_Sicherungen.md)).
- Se escribe de forma coherente en todos los campos de etiquetas (Subject, palabras clave IPTC, campos de jerarquía
  TagsList y Lightroom); las etiquetas nuevas van a su lugar en la jerarquía existente. Las personas y el GPS no se
  tocan.
- En las fotos cuyas etiquetas haya cambiado aquí, **todas las etiquetas cuentan después como suyas**: una pasada de IA
  posterior con «Reemplazar etiquetas de IA anteriores» no las vuelve a quitar. Cambiar solo álbumes no cuenta.
- La escritura se hace en la ventana principal (progreso en el registro de «Etiquetar fotos»); la ventana principal
  pasa al frente, también al cerrar el editor de etiquetas.
- El resultado se indica con un ✓ verde «Escrito en las fotos» (en rojo si hubo errores).
- **Descartar** olvida todos los cambios sin escribir (en gris mientras no haya ninguno). Al cambiar de carpeta o cerrar con cambios pendientes, la
  ventana pregunta.
- **Después, vuelva a leer los metadatos en el gestor de fotos**; si no, seguirá mostrando el estado antiguo
  ([Su gestor de fotos](13_digiKam.md)).
- El editor de etiquetas se abre aunque en otras páginas haya ajustes de IA no válidos: no necesita IA.

**Índice de contenido …** (en la cabecera) escribe, a partir de las fotos leídas, el archivo
`_Fotiqueta_Inhaltsverzeichnis.html` en la carpeta y lo abre en el navegador: lo que hay ahora en las fotos, con
álbumes, personas, mascotas, lugares y las fotos sin etiquetas. La pregunta indica carpeta y número y avisa en amarillo
de cambios aún sin escribir; **Crear con miniaturas** incluye imágenes pequeñas; si hay subcarpetas, cada una
recibe entonces su propio archivo. Hay más opciones en la página [Índice de contenido](18_Inhaltsverzeichnis.md).

> **Consejo:** antes de la pasada de IA, indique unas pocas buenas etiquetas: para toda la carpeta con los datos de
> carpeta y para fotos sueltas en el editor de etiquetas. Con el «contexto» activado (por defecto), la IA las usa y describe con
> más precisión. Excepción: con «Reemplazar TODAS las etiquetas existentes» no va contexto a la IA y las etiquetas
> indicadas desaparecen, salvo las protegidas y las fijas.
