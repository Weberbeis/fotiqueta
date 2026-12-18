# Fotiqueta – Su gestor de fotos

*Parte 13 del manual · volver al [índice](00_Uebersicht.md)*

## Fotiqueta no necesita otro programa

Las etiquetas, descripciones, lugares y nombres se guardan **en las propias fotos**, en los campos estándar XMP e
IPTC. Se conservan al copiar y mover, y se ven allí donde se leen estos campos: en la búsqueda de Windows, en muchos
visores de imágenes y en gestores de fotos como digiKam o Lightroom. Caras, mascotas, el editor de etiquetas, fotos
problemáticas, limpiar carpetas y copias de seguridad funcionan sin ningún gestor de fotos.

Si ya trabaja con un gestor de fotos, puede seguir usándolo. Las indicaciones siguientes valen para todos.

## Lo que vale para cualquier gestor de fotos

> **Nunca a la vez.** Los gestores de fotos suelen usar también la tarjeta gráfica (p. ej. para su propio
> reconocimiento de caras) y escriben ellos mismos en los archivos. Ciérrelo antes de una pasada y vuelva a abrirlo
> después.

- **Volver a leer después de cada escritura:** La mayoría de los gestores de fotos guardan las etiquetas en su propia
  base de datos. Después de una pasada, del editor de etiquetas, de «Asignar caras» o «Asignar animales» y de un
  deshacer, **vuelva a leer los metadatos de los archivos** de las carpetas afectadas. Si no, el programa muestra su
  estado anterior e incluso puede volver a escribirlo más tarde.
- **Caras:** Fotiqueta **aprende de las caras ya nombradas**, sin importar con qué programa se nombraron
  ([Caras y mascotas](05_Gesichter.md)), y escribe los nombres confirmados con el estándar habitual (zona de cara MWG
  y Microsoft, etiqueta de persona bajo «Personen/…»). Ventaja: al asignar se ve la **foto completa** con todas las
  caras, y los mismos modelos y filtros encuentran siempre las mismas caras: se sabe cuándo se ha terminado. Los
  nombres de personas nunca se convierten en palabras clave normales, y Fotiqueta no los toca sin su confirmación.
- **Mascotas:** Los nombres de mascotas confirmados se guardan como etiqueta bajo **«Haustiere»** (p. ej.
  «Haustiere/Cora»), separados de las personas y sin zona. A propósito no bajo «Tiere»: en muchas colecciones allí
  están las especies de animales («Tiere/Hund»).
- **Jerarquía de etiquetas:** Las etiquetas jerárquicas («Tiere/Hund») se guardan en dos campos: la **TagsList** y el
  campo **HierarchicalSubject**. Fotiqueta mantiene ambos coherentes; las etiquetas nuevas van a la jerarquía
  existente ([Editor de etiquetas](06_Tag_Editor.md), [Escribir metadatos](08_Metadaten_schreiben.md)). Las etiquetas
  de IA aparecen allí bajo la etiqueta padre «KI-Tags» (ajustable); con «Usar la jerarquía de etiquetas existente» van
  en cambio a sus propias ramas («Tiere/Hund»).
- **Quitar etiquetas de IA:** deshacer una pasada completa en «Copias de seguridad», o borrar la etiqueta padre
  «KI-Tags» en el gestor de fotos y dejar que escriba los metadatos en los archivos.
- **Escritura uniforme:** Unificar etiquetas propias distintas (p. ej. «HOMAG» y «Homag») en el editor de etiquetas
  con «Reemplazar …», o añadir un sinónimo propio y activar «Aplicar los sinónimos propios también a las etiquetas
  existentes» ([Palabras clave y bibliotecas](09_Schlagwoerter.md)). Si no, Fotiqueta nunca cambia sus etiquetas
  propias.
- **Cambiar nombres:** Los gestores de fotos suelen ver los archivos renombrados como imágenes nuevas; las etiquetas y
  descripciones vienen de los propios archivos.
- **Álbumes:** los álbumes de Fotiqueta son etiquetas bajo la rama «Álbum» en el archivo. Ningún gestor de fotos los
  muestra en su propia lista de álbumes, pero todos los que leen palabras clave los encuentran en el árbol de etiquetas;
  Apple Fotos y Lightroom los convierten, con una condición de palabra clave, en un álbum que se llena solo
  ([Álbumes](17_Alben.md)).

## Particularidades de algunos programas

- **digiKam:** Volver a leer con *Volver a leer los metadatos de los archivos* (en las carpetas afectadas). digiKam
  lee la jerarquía primero de la **TagsList**. Si una foto aún no tiene, al escribir nombres de personas o mascotas se
  crea con todas las palabras clave existentes; si no, digiKam solo vería el nombre nuevo. El reconocimiento de caras
  de digiKam usa la tarjeta gráfica: no lo use durante una pasada.
- **Lightroom:** Volver a leer con «Leer metadatos del archivo». Lightroom lee la jerarquía de **HierarchicalSubject**.
- **Nextcloud:** Convertir las etiquetas de álbum en álbumes de Nextcloud de verdad: de eso se encarga el programa independiente
  [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums); más información en [Álbumes](17_Alben.md).
- **Explorador de Windows y aplicación Fotos:** véase el apartado siguiente; no hay que volver a leer nada.

## Ver descripciones y etiquetas en Windows

No necesita ningún programa adicional:

| Dónde | Qué se ve |
|---|---|
| **Aplicación Fotos**: abrir una foto y hacer clic abajo en **ⓘ** (información) | La **descripción** justo debajo del nombre del archivo, además de la fecha de captura y los datos de la cámara |
| **Explorador**: clic derecho en la foto › **Propiedades** › **Detalles** | Las etiquetas en **Etiquetas**, la descripción en **Título** (si la foto no tiene un título propio) |
| **Explorador**: campo de búsqueda arriba a la derecha en la carpeta de fotos | Fotos con una etiqueta: escriba simplemente la palabra, p. ej. «puerto» |

- **Etiquetas y descripción en la lista de archivos:** en el Explorador elija **Ver › Detalles** y, con un clic derecho en el
  encabezado de una columna, muestre las columnas **Título** (descripción) y **Etiquetas**.
- **No haga clic** en «Quitar propiedades e información personal» en las propiedades de una foto. Puede borrar de la foto las
  etiquetas, la descripción y el lugar.
- Las fotos que están solo en la nube no se encuentran por sus etiquetas. Para ello tienen que estar en el ordenador.
- Use ambos solo para **ver**. Cambie descripciones y etiquetas en el [editor de etiquetas](06_Tag_Editor.md): escribe todos los
  campos de forma coherente y antes crea una copia de seguridad.

---
