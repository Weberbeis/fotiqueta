# Fotiqueta – Índice de contenido

*Parte 18 del manual · volver al [índice](00_Uebersicht.md)*

## ¿Qué hay en mis fotos?

El índice de contenido es un archivo HTML para cualquier navegador. Muestra lo que hay en las fotos: etiquetas, descripción,
lugar, personas, mascotas y álbumes, además de las fotos sin etiquetas. Un clic en una foto la abre. Con **Ctrl+F** encuentra
cualquier palabra, por ejemplo una frase equivocada en una descripción, y ve enseguida a qué foto pertenece.

Para ello las fotos solo se leen, nunca se modifican. El archivo muestra el estado en el momento de crearlo; después de cambiar
las fotos, créelo de nuevo. Lo que cambió una sola pasada lo muestra, en cambio, el **resumen de la pasada**
([Etiquetar fotos](04_Fotos_taggen.md)).

## Página «Índice de contenido»

La página está en la barra lateral, en el mismo grupo que «Álbumes».

### Crear

1. **Carpeta:** está predefinida la carpeta de imágenes. Con **Elegir otra carpeta …** puede tomar solo una subcarpeta; la
   carpeta de imágenes de arriba no cambia.
2. **Elija un tipo** (vea la tabla) y si se incluyen miniaturas.
3. **Crear.** Junto al botón ve antes cuántas fotos son y qué tamaño tendrán aproximadamente los archivos. Después el resultado
   se abre en el navegador. **Pausa** y **Detener** son posibles en cualquier momento.

| Tipo | Resultado | Útil para |
|---|---|---|
| **Un archivo propio en cada subcarpeta** | Un archivo por carpeta con fotos y, en la carpeta elegida, una página de inicio con enlaces a todas las carpetas | Archivos fotográficos grandes con miniaturas |
| **Un solo archivo para todo** | Un único archivo en la carpeta elegida; miniaturas solo hasta 1.000 fotos, si no sería demasiado grande | Buscar en todas las fotos a la vez |

Los archivos se llaman siempre `_Fotiqueta_Inhaltsverzeichnis.html`; si ya existe uno, se sustituye,
también uno con el nombre anterior sin guion bajo. **Solo se vuelve a escribir lo que ha cambiado.** Las carpetas sin cambios
conservan su archivo con la fecha anterior; así, los programas de la nube no lo suben otra vez.

Las fotos que están solo en
la nube no se descargan y faltan en el índice; el registro indica cuántas son.

### Índices de contenido existentes

La lista muestra todos los índices de la carpeta elegida y de sus subcarpetas, con el número de fotos y la fecha.

| Botón | Efecto |
|---|---|
| **Abrir en el navegador** | Abre el archivo seleccionado, también con doble clic. |
| **Actualizar los seleccionados** | Vuelve a escribir los archivos seleccionados, tal como se crearon. Una página de inicio incluye todas sus subcarpetas. |
| **Eliminar archivos HTML …** (rojo) | Tras una pregunta, elimina solo los archivos HTML seleccionados; sin selección, todos los de la lista. Las carpetas, las fotos y las etiquetas se conservan. Los archivos van a la papelera. |

Seleccione varios con Ctrl o Mayús + clic, todos con Ctrl+A. Si pone «versión anterior», el archivo procede de una versión
anterior de Fotiqueta, que lo escribía al final de cada pasada.

## Otras vías

- **En el editor de etiquetas**, **Índice de contenido …** (en la cabecera) crea el archivo de la carpeta abierta a partir de las
  fotos ya leídas ([Editar etiquetas](06_Tag_Editor.md)).
- **En «Etiquetar fotos»**, **Índice** en la barra de acciones abre el archivo existente de la carpeta de imágenes.
