# Fotiqueta – digiKam y otros programas de fotos

*Parte 13 del manual · Versión: V26.12.01 · volver al [índice](00_Uebersicht.md)*

## Fotiqueta y su gestor de fotos

Fotiqueta no necesita ningún otro programa de fotos: las etiquetas, descripciones, lugares y nombres están **en las
propias fotos**, en los campos estándar XMP e IPTC. Cualquier gestor de fotos que lea estos campos (p. ej. **digiKam**,
**Lightroom**, la búsqueda de Windows y muchos visores de imágenes) los muestra, y se conservan al copiar. Si ya trabaja
con un gestor de fotos, puede seguir usándolo; las indicaciones siguientes valen para todos, con digiKam como ejemplo.

> **Nunca al mismo tiempo.** Los gestores de fotos a menudo también usan la tarjeta gráfica (digiKam, p. ej., para su
> reconocimiento facial) y escriben ellos mismos en los archivos. Ciérrelo antes de una pasada y vuelva a abrirlo
> después.

- **Volver a leer tras cada escritura:** la mayoría de los gestores de fotos guardan las etiquetas en su propia base de
  datos. En digiKam, para las carpetas procesadas, *Volver a leer los metadatos de los archivos* (en Lightroom «Leer
  metadatos del archivo»): tras una pasada, tras el editor de etiquetas, tras «Asignar caras» o «Asignar animales» y tras
  deshacer. Si no, el programa muestra su estado antiguo e incluso puede volver a escribirlo más tarde.
- **Caras:** Fotiqueta **aprende de caras ya nombradas**, da igual si se nombraron en digiKam o con Fotiqueta
  ([Caras y mascotas](05_Gesichter.md)), y escribe los nombres confirmados con el estándar habitual (región de cara MWG y
  Microsoft, etiqueta de persona bajo «Personen/…»), que leen digiKam, Lightroom y compañía. Ventaja: al asignar se ve la
  **foto entera** con todas las caras, y los mismos modelos y filtros encuentran siempre las mismas caras: usted sabe
  cuándo ha terminado. Los nombres de personas nunca se convierten en palabras clave corrientes, y Fotiqueta no los toca
  sin su confirmación.
- **Mascotas:** los nombres de mascotas confirmados se guardan como etiqueta bajo **«Haustiere»** (p. ej.
  «Haustiere/Bello»), separados de las personas y sin marco. A propósito no bajo «Tiere» (animales): en muchas
  colecciones allí están las especies («Tiere/Hund»).
- **Jerarquía de etiquetas:** las etiquetas jerárquicas («Animales/perro») se guardan en dos campos: la **TagsList**, que
  digiKam lee primero, y el campo de Lightroom **HierarchicalSubject**. Fotiqueta mantiene ambos coherentes; las etiquetas
  nuevas van a la jerarquía existente ([Editor de etiquetas](06_Tag_Editor.md), [Escribir metadatos](08_Metadaten_schreiben.md)).
  Si una foto aún no tiene TagsList, al escribir nombres de personas o mascotas se crea con todas las palabras clave
  existentes; si no, digiKam solo vería el nombre nuevo.
- **Encontrar las etiquetas de IA:** están bajo la etiqueta padre «KI-Tags» (configurable), solo en fotos que ya tienen
  TagsList. Con «Usar la jerarquía existente de digiKam» van en cambio a sus ramas («Animales/perro»).
- **Quitar las etiquetas de IA:** en digiKam, borre la etiqueta padre «KI-Tags» y deje que escriba los metadatos, o
  deshaga una pasada entera en «Copias de seguridad».
- **Grafía uniforme:** una las etiquetas propias no uniformes (p. ej. «HOMAG» y «Homag») en el editor de etiquetas con
  «Reemplazar …», o añada un sinónimo propio y active «Aplicar los sinónimos propios también a las etiquetas existentes»
  ([Palabras clave y bibliotecas](09_Schlagwoerter.md)). Si no, Fotiqueta nunca reescribe sus propias etiquetas.
- **Renombrar:** los gestores de fotos suelen ver los archivos renombrados como imágenes nuevas; las etiquetas y
  descripciones vienen de los propios archivos.

---
