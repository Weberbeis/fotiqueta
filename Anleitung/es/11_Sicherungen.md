# Fotiqueta – Copias de seguridad y deshacer

*Parte 11 del manual · volver al [índice](00_Uebersicht.md)*

## Página «Copias de seguridad»

**Fotiqueta siempre hace copia de seguridad.** Antes de cambiar una foto, su estado anterior va a la carpeta de copias,
**por pasada** a una carpeta propia, junto con el registro de IA. Vale para todas las vías por las que Fotiqueta escribe:
etiquetar fotos, volver a etiquetar fotos problemáticas, asignar caras, asignar animales, datos de carpeta y el editor
de etiquetas. No se puede desactivar.

**Ajustes de copia de seguridad:** la *carpeta de copias* viene predefinida como `Fotiqueta_Sicherung` en su carpeta de
usuario (el mismo valor que en «Técnica y sistema»). Lo mejor es ponerla en **otra unidad** con mucho espacio libre: las copias
ocupan lo mismo que las fotos modificadas. Tiene que estar fuera de la carpeta de imágenes y no debe estar en una carpeta
sincronizada (Nextcloud, OneDrive …); de lo contrario, las copias también se suben.

**¿Hay espacio suficiente?** Antes de una pasada que escribe, Fotiqueta compara el tamaño de las fotos con el espacio
libre en la carpeta de copias. Si no basta, aparece el mensaje «No hay espacio suficiente para la copia»: **Elegir otra
carpeta de copias …**, **Continuar de todos modos** o **Cancelar**. Si el espacio se agota durante la pasada (menos de 2 GB
libres), Fotiqueta se detiene sola: las fotos ya escritas siguen siendo válidas y las demás no cambian. Vale también para
el editor de etiquetas, los datos de carpeta, las caras y los animales.

**¿Cuánto espacio se ocupa?** La línea debajo de la lista indica el espacio de las copias mostradas y el espacio libre en la
unidad, p. ej. «4 pasadas: 2,7 GB ocupados, 310,0 GB libres en la unidad».

**Otra carpeta de copias:** las copias ya existentes no se trasladan. Se quedan en la carpeta antigua y vuelven a aparecer en
cuanto la elija de nuevo.

**Gestionar pasadas guardadas y fotos sueltas:**

| Vista | Botones | Efecto |
|---|---|---|
| **Pasadas** | **Deshacer pasadas seleccionadas** | Devuelve las fotos al estado **anterior** a la pasada, **incluido el registro de IA**. Varias pasadas se deshacen automáticamente en el orden correcto (la más reciente primero) y se saltan las ya deshechas. Queda bloqueado si una pasada posterior no seleccionada cambió las mismas fotos. La pregunta indica el número de fotos afectadas, p. ej. «6 fotos (9 copias)», si varias pasadas cambiaron las mismas fotos, y la hora y el tipo de cada pasada. |
| | Borrar pasadas seleccionadas | Copias a la papelera (con número de fotos y tamaño). |
| **Fotos sueltas** | **Restaurar seleccionadas** | Copia la copia de seguridad sobre la foto; la copia se conserva. Si para una foto hay varias copias seleccionadas, Fotiqueta pregunta: **Copia más antigua** (estado antes de la primera pasada, normalmente el original), **Copia más reciente** (estado antes de la última pasada) o **Cancelar**. Las fotos bloqueadas brevemente (p. ej. por OneDrive) se reintentan hasta seis veces. |
| | Borrar seleccionadas | Copias sueltas a la papelera. Después la pasada se puede deshacer de todos modos: las fotos sin copia de seguridad se quedan como están y se indican. |
| ambas | Seleccionar todo | Selecciona todas las entradas. Si ya están todas seleccionadas, el botón se llama **Quitar selección**. |
| | Actualizar lista, Abrir carpeta de copias | |

La lista de pasadas muestra **Pasada del**, **Tipo**, **Carpeta de imágenes**, **Fotos**, **Tamaño** y **Estado** («se
puede deshacer», «deshecha el …», en gris; «incompleta» en una pasada interrumpida; «faltan N fotos» si entretanto se han
borrado o movido fotos). El **tipo** indica de dónde viene la pasada:

| Tipo | Creada por |
|---|---|
| Etiquetar fotos | una pasada normal |
| Volver a etiquetar fotos problemáticas | «Volver a etiquetar» en la ventana «Fotos problemáticas» |
| Asignar caras | «Escribir en las fotos» en la ventana «Asignar caras» |
| Asignar animales | «Escribir en las fotos» en la ventana «Asignar animales» |
| Editor de etiquetas | «Escribir en las fotos seleccionadas» en el editor de etiquetas |
| Datos de carpeta | «Escribir en las fotos …» en la ventana «Datos de carpeta» |
| Fotiqueta Albums | el programa independiente [Fotiqueta Albums](17_Alben.md), si usa la misma carpeta de copias. Si allí se cambió el nombre de un álbum –también en Nextcloud o en los datos de carpeta–, solo Fotiqueta Albums deshace la pasada por completo. Fotiqueta la rechaza entonces con un aviso; las fotos sueltas se pueden seguir restaurando, pero Nextcloud y los datos de carpeta conservan el nombre nuevo. |

El número gris junto a «Copias de seguridad» en la barra lateral muestra las pasadas que aún se pueden deshacer; no es
una tarea pendiente. Si abre la página mientras hay algo en marcha, en la lista vacía pone «La lista se cargará cuando
termine la tarea en curso.»; después se llena por sí sola.

**Seleccionar:** un clic selecciona una entrada o vuelve a quitar la selección; así, tras *Seleccionar todo* se pueden
deseleccionar entradas sueltas. Mayús+clic selecciona un intervalo, Ctrl+A todo.

**A salvo de éxitos parciales:** si al deshacer no se puede escribir el registro de IA (p. ej. porque un programa de
sincronización está sincronizando el archivo), Fotiqueta lo intenta tres veces. Si no lo consigue, avisa de un error y la pasada **no** cuenta
como deshecha: simplemente deshágala otra vez. Lo mismo vale si los datos de una pasada están bloqueados en ese momento: Fotiqueta lo
indica y no cambia nada, tampoco en pasadas anteriores.

Filtros: **Solo fotos de la carpeta de imágenes elegida** (por defecto: desactivado, se muestran todas las copias) y
**Mostrar: Todas / Solo con foto / Solo sin foto (huérfanas)**; huérfana significa que la foto se borró, movió o
renombró. El «?» de al lado explica las vistas.

## Deshacer

- **Pasada entera:** página «Copias de seguridad» → vista **Pasadas** → seleccionar la pasada → **Deshacer pasadas
  seleccionadas**. Las fotos y el registro de IA vuelven al estado anterior a la pasada, también tras el editor de
  etiquetas o tras «Asignar caras» o «Asignar animales». Los datos de carpeta guardados se mantienen: el mensaje los
  menciona, porque la próxima pasada los vuelve a escribir en las fotos. Si ahora faltan en las fotos, un **!** amarillo
  en la barra lateral se lo recuerda.
- **Fotos sueltas:** vista **Fotos sueltas** → **Restaurar seleccionadas**. Si una foto tiene varias copias (de varias
  pasadas), elija **Copia más antigua** (normalmente el original) o **Copia más reciente**. Consejo: *Seleccionar todo* y
  luego hacer clic en las fotos que deben quedarse como están.
- **Solo las etiquetas de IA en el gestor de fotos:** en digiKam, p. ej., borrar la etiqueta padre «KI-Tags» y dejar que
  escriba los metadatos.
- **Después, en el gestor de fotos:** volver a leer los metadatos ([Su gestor de fotos](13_digiKam.md)).
- Tras «deshacer pasada», las fotos restablecidas se vuelven a revisar en «Caras» y «Mascotas» en la siguiente búsqueda,
  así los nombres guardados vuelven a coincidir con el archivo.
- **Liberar espacio:** cuando todo encaje, mueva las pasadas antiguas a la papelera con **Borrar pasadas seleccionadas**.

---
