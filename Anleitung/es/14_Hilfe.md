# Fotiqueta – Revisar resultados y solución de problemas

*Parte 14 del manual · volver al [índice](00_Uebersicht.md)*

## Revisar resultados

Tras cada pasada hay en la carpeta de imágenes un `_Tagging_Auswertung_FECHA.csv` (o `_Tagging_Vergleich_FECHA.csv`). Los
nombres de columna y los valores de estado se quedan en alemán en todos los idiomas del programa, para que Fotiqueta
pueda volver a leer los informes.

| Columna | Significado |
|---|---|
| Status | Aktualisiert (actualizada), Vergleich (comparación), Unverändert (sin cambios), Übersprungen (omitida, con motivo) o Fehler (error). |
| Vorher_Tags_und_Personen | Lo que había en la foto antes de la pasada. |
| KI_Tags_neu / KI_Tags_entfernt | Lo que añadió la IA o qué etiquetas de IA anteriores se reemplazaron. |
| Gesamte_Bereinigte_Tags | Todas las etiquetas tras la pasada. |
| Neu_Beschreibung | Descripción nueva o «(unverändert)». |
| Ermittelter_Ort / Bundesland / Land | Resultado de la búsqueda de lugar o de los datos fijos por carpeta (lugar / región / país). |
| Ortsdaten_Status | Por qué hay (o no) lugar: «kein GPS im Foto» (sin GPS), «Ortsauflösung aus» (búsqueda desactivada), «Ort ermittelt» (lugar encontrado), «Ort aus Ordner-Angaben» (de los datos de carpeta), «kein Ort gefunden» (OpenStreetMap no conoce ningún lugar allí), «ohne Ergebnis» (sin respuesta), «abgeschaltet nach Fehlern» (desactivada tras errores), «nicht abgefragt» (comparación/análisis). |
| Hinweis | Avisos, p. ej. términos generales omitidos, ajuste a la colección, «Geantwortet hat … (gewählt: …)» (respondió otro modelo), «möglicherweise unscharf (Schärfe 150, Grenze 180)», correcciones ortográficas, ocasión del nombre de carpeta, etiquetas fijas de los datos de carpeta, sinónimo aplicado a etiquetas existentes, palabra desconocida, «GPS 0, 0 (Platzhalter) ignoriert», nueva pregunta a la IA; con «Übersprungen (zu dunkel)», los valores medidos. |
| Modell | El modelo que realmente respondió. |
| KI_Antwort_Tags | La respuesta de la IA antes de combinarla. |

> **Abrir archivos CSV:** separados por punto y coma, UTF-8; se leen con cualquier hoja de cálculo (p. ej. LibreOffice
> Calc, Hojas de cálculo de Google, Microsoft Excel) o con un editor de texto.

## La «memoria»: archivos que no se deben borrar

Fotiqueta crea algunos archivos que son su memoria. **No los borre**; si no, se pierden capacidades:

| Archivo / carpeta | Dónde | Qué ocurre si falta |
|---|---|---|
| `_Fotiqueta_KI_Tags.json` (registro de IA) | en la carpeta de imágenes | Fotiqueta ya no sabe qué etiquetas vienen de la IA: las etiquetas de IA anteriores cuentan como suyas y ya no se reemplazan (excepción: entradas bajo «KI-Tags/…» en la jerarquía TagsList). «Omitir imágenes ya etiquetadas con este modelo de IA» deja de funcionar y ya no se reconocen las descripciones de IA antiguas. Los archivos de versiones anteriores aún se llaman `Fotiqueta_KI_Tags.json`; siguen valiendo y se renombran en la siguiente pasada en la carpeta o con «Limpiar nombres de archivo». |
| `_Fotiqueta_KI_Tags.json.journal` | en la carpeta de imágenes, solo durante una pasada | Protección ante bloqueos. Tras una interrupción se incorpora en la siguiente pasada. Si falta tras un bloqueo, las etiquetas de IA de la pasada interrumpida pueden contar como suyas. |
| `_Tagging_Auswertung_*.csv`, `_Tagging_Vergleich_*.csv` (los antiguos sin `_`) | en la carpeta de imágenes | Informes. A partir de ellos se reconstruyen las etiquetas y descripciones de IA de pasadas muy antiguas. Sin ellos: sin trazabilidad ni reconstrucción. |
| `_Tagging_Auswertung_*.html`, `_Fotiqueta_Inhaltsverzeichnis.html` | en la carpeta de imágenes | Resumen de la pasada ([Etiquetar fotos](04_Fotos_taggen.md)) e índice de contenido ([Índice de contenido](18_Inhaltsverzeichnis.md), también en subcarpetas). Solo para ver: si faltan, no se pierde nada; se crean de nuevo en la ventana «Resumen de la pasada» (**Abrir en el navegador**) o en la página «Índice de contenido». |
| `_Modellvergleich_Uebersicht.csv` | en la carpeta de imágenes | Comparación de todas las pasadas de comparación (por foto y modelo, la pasada más reciente; un error como «Error de IA» no sobrescribe un resultado bueno anterior). Si falta, el resumen empieza de nuevo. |
| `_Fotiqueta_Problemfotos.json` | en la carpeta de imágenes | Las fotos problemáticas avisadas y marcadas. Si falta, la ventana «Fotos problemáticas» rehace la lista a partir de los informes y las fotos marcadas vuelven a aparecer. |
| `_Fotiqueta_Ordner.json` | en cada carpeta con datos de carpeta | Etiquetas fijas, álbumes y lugar de la carpeta (datos de carpeta) y los álbumes que aún hay que quitar de las fotos. Si falta, ya no valen datos de carpeta (las etiquetas y álbumes ya escritos se quedan en las fotos). |
| `Gesichter\` | `%APPDATA%\Fotiqueta` | Colección aprendida (huellas de sus personas), caras encontradas y sus decisiones por carpeta. Si falta la carpeta, hay que volver a aprender y buscar; las decisiones aún sin escribir se pierden. **Datos biométricos**: no los comparta. |
| `Tiere\` | `%APPDATA%\Fotiqueta` | Colección aprendida de sus mascotas, animales encontrados y sus decisiones por carpeta. Si falta la carpeta, Fotiqueta vuelve a buscar y solo vuelve a proponer tras el siguiente nombramiento (o tras «Aprender de la biblioteca de fotos» si los nombres ya están en fotos); las decisiones aún sin escribir se pierden. |
| Copias de las pasadas (`…\Laeufe\<fecha_hora>\`) | en la carpeta de copias | Los estados antes de cada pasada. Sin ellas ya no se puede deshacer. |
| `gui_einstellungen.json`, `Einstellungs_Sicherungen\` | `%APPDATA%\Fotiqueta` | Todos los ajustes, sinónimos propios, reglas y etiquetas no deseadas. Sin ellos, Fotiqueta arranca con los valores por defecto y sus entradas se pierden (salvo en un archivo de ajustes guardado). |
| `tag_editor.json` | `%APPDATA%\Fotiqueta` | Tamaño de las miniaturas y «con subcarpetas» del editor de etiquetas; si falta, valen los valores por defecto. |
| `Bibliotheken\de\`, `en\`, `es\` | `%APPDATA%\Fotiqueta` | Una carpeta por idioma de las etiquetas. Si falta, el siguiente inicio la vuelve a crear con las entradas integradas; sus cambios y archivos adicionales se pierden. `Sicherung_vor_Sprachordnern_….zip` es la copia del traslado a las carpetas de idioma y se puede borrar tras comprobarlo. |
| `Dateinamen_Protokolle\` | `%APPDATA%\Fotiqueta` | Planes y registros para deshacer de «Limpiar carpeta». Sin ellos ya no es posible «Deshacer el último cambio». |

> **Consejo:** incluya estos archivos en su copia de seguridad habitual. Renombre fotos solo con «Limpiar carpeta»; si
> no, el registro de IA pierde la asignación.

> **Ordenador nuevo:** los archivos de `%APPDATA%\Fotiqueta` (ajustes, bibliotecas, editor de etiquetas, mascotas y, si
> lo desea, caras) se los lleva en un archivo ZIP **Técnica y sistema › Exportar todo (para un ordenador nuevo) …**; en el
> ordenador nuevo, **Importar todo …**; detalles en [Puesta en marcha](01_Installation.md).

## Solución de problemas

| Problema | Causa | Solución |
|---|---|---|
| Indicador rojo «LM Studio no accesible» (u «Ollama …»); el campo del modelo está vacío | Servidor apagado o dirección errónea | Active el servidor (LM Studio: API para modelos locales; Ollama funciona en segundo plano tras instalarlo) y pulse **Elegir …** y **Aplicar** (vuelve a consultar). Revise la dirección en «Técnica y sistema». |
| Tras «Iniciar», el aviso «Modelo de IA no accesible» o «Modelo de IA no disponible» | Antes de cada pasada con IA, Fotiqueta comprueba brevemente el servidor (como máximo unos 12 segundos). Se indica el motivo: «sin conexión» (servidor apagado, dirección errónea), «tiempo de espera agotado», «error 404 …» (la dirección suele terminar en «/v1») o falta el modelo elegido | Active el servidor o cargue el modelo y pulse **Comprobar de nuevo**, o bien **Cancelar pasada**. Mientras dura la comprobación no empieza ninguna otra tarea. |
| Gris «Sin IA …», pasada normal en gris | Está elegido «Sin IA» | Elija LM Studio u Ollama con **Elegir …**. |
| «Error de IA: Error code 400» | Modelo sin comprensión de imágenes o contexto demasiado pequeño | Modelo con el icono del ojo, longitud de contexto de al menos 8192 (en Ollama, en su configuración). |
| La pasada no se inicia: «Los datos de carpeta de «…» no se pueden leer» | El pequeño archivo `_Fotiqueta_Ordner.json` de esa carpeta está dañado o lo tiene bloqueado otro programa. Sin él podrían desaparecer etiquetas fijas de las fotos | Bloqueado: espere un momento e inicie de nuevo. Dañado: elija la carpeta en la ventana «Datos de carpeta», introduzca los datos de nuevo y pulse **Guardar** (el archivo antiguo queda como `….json.defekt`), o bien **Quitar los datos seleccionados**. |
| La pasada se detiene: «… es un modelo de embedding» | Modelo equivocado | Elija un modelo de visión, p. ej. qwen3-vl-8b-nsfw-caption-v4.5. |
| Aviso «Geantwortet hat … (gewählt: …)» | LM Studio usó otro modelo | Cargue en LM Studio el modelo elegido o elija el que está realmente cargado. |
| Muy lento (más de 20 s por foto) | Memoria gráfica llena, un gestor de fotos en marcha, modelo que piensa o demasiado grande | «Max Concurrent Predictions» = 1, longitud de contexto 8192, cerrar el gestor de fotos (p. ej. digiKam), un solo servidor de IA con modelo cargado, un modelo de 8B sin fase de pensamiento ([IA y contexto, modelos, técnica](10_KI.md)). |
| «Respuesta cortada tras … tokens» | Modelo que piensa o bucle sin fin del modelo | Elija un modelo sin fase de pensamiento («-instruct»); aumentarla rara vez ayuda. Para probar un modelo desconocido, mejor baje la longitud máxima (p. ej. 1.500): así un bucle sin fin se corta en segundos. |
| La pasada se detiene tras varios «Error de IA» | El servidor o el modelo no responde bien | Revise el servidor. Las tomas negras accidentales no lo provocan: se omiten sin IA. |
| Demasiadas / muy pocas «posiblemente desenfocada» | El límite no encaja con la cámara y los motivos | Cambie el límite en «Etiquetar fotos › Pasada»; el valor de nitidez de cada foto avisada está en el informe. |
| «Not a valid JPG (looks more like a PNG)» | El archivo tiene la extensión equivocada | Corrija la extensión (p. ej. `.png`). |
| Indicador «ExifTool» rojo / «no arranca» | Falta la carpeta `exiftool_files` | Deje la carpeta `exiftool` completa junto a la EXE. |
| «Error al escribir: ExifTool no respondió tras 120 s» | Archivo bloqueado, unidad de red colgada o archivo dañado | La foto se omite, la pasada continúa y la copia de la foto se conserva. Vuelva a ejecutarlo más tarde. |
| «[Interrupción] no se pudo configurar la protección contra doble inicio» | Carpeta temporal llena, bloqueada o sin permiso de escritura | Sin protección contra una segunda pasada simultánea no se escribe nada. Revise la carpeta temporal o los permisos; analizar y el modo comparación siguen funcionando. |
| Un segundo inicio no abre una segunda ventana | Es lo previsto: solo una ventana de Fotiqueta por ordenador | La ventana abierta pasa al frente. Si se cuelga, cierre «Fotiqueta» en el Administrador de tareas y vuelva a iniciarlo. |
| «Las fotos se han restaurado, pero el registro de IA no» | Un programa de sincronización o un antivirus está bloqueando el registro en ese momento | Simplemente repita la restauración o el deshacer; es seguro. |
| Tras «Crear estructura de carpetas», algunas fotos vuelven a estar en su sitio anterior | Un programa de sincronización seguía trabajando durante el ir y venir rápido de archivos | Espere a que termine (o pause un momento la sincronización) y vuelva a crear el plan de estructura ([Limpiar carpeta](12_Ordner_bereinigen.md)). |
| «Buscar duplicados» vuelve a encontrar muchos después de ordenar | A menudo vídeos que están dos veces: en la carpeta del mes y en la subcarpeta `Videos` (p. ej. de una ordenación anterior) | En la ventana **Revisión posterior**, haga clic en el grupo o la carpeta y elija **Mover los … duplicados a la papelera …** (Ctrl+A selecciona todos); la lista `Papierkorb_<hora>.csv` registra lo que se ha movido. «Crear estructura de carpetas» ya no coloca un vídeo idéntico de la carpeta `Videos` a su lado como `…_1`, sino que lo muestra como duplicado ([Limpiar carpeta](12_Ordner_bereinigen.md)). |
| Necesita el ordenador durante una pasada larga, el portátil funciona con batería | La pasada de IA, la búsqueda de caras/mascotas o «Comprobar carpeta» cargan la tarjeta gráfica o el disco | Pulse **Pausa**: Fotiqueta se detiene antes del siguiente archivo; más tarde, **▶ Continuar**. La pausa no cuenta para el tiempo restante ([Interfaz](03_Oberflaeche.md), «Iniciar, pausa y detener»). |
| Entrada amarilla en la barra lateral, línea de estado «En pausa · …» | Un trabajo está en pausa | Junto a la línea de estado, **▶ Continuar** o **■ Detener**, o haga clic en la entrada amarilla. |
| La ventana no se puede estrechar más, sobresale de la pantalla o los textos se ven apretados | Pantalla demasiado estrecha para la escala de Windows elegida (p. ej. Full HD al 150 %) | Baje la escala un paso (**Configuración de Windows › Sistema › Pantalla › Escala**, p. ej. 125 %); vea [Puesta en marcha](01_Installation.md), «Pantalla y escala de Windows». |
| «Reemplazar TODAS las etiquetas existentes» en gris / la pasada no empieza | No hay carpeta de copias | Elija una carpeta de copias en «Técnica y sistema» o «Copias de seguridad» (**Por defecto**). |
| Faltan etiquetas o nombres nuevos en el gestor de fotos | No ha vuelto a leer los archivos | Vuelva a leer los metadatos de los archivos ([Su gestor de fotos](13_digiKam.md)). |
| Las etiquetas cambian en cada pasada | misma foto, mismo modelo etiquetado de nuevo | Active «Omitir imágenes ya etiquetadas con este modelo de IA», temperatura 0. |
| Dos grafías (p. ej. HOMAG/Homag) | etiquetas propias no uniformes | Añada un sinónimo propio `homag = HOMAG` y active «Aplicar los sinónimos propios también a las etiquetas existentes», o use «Reemplazar …» en el editor de etiquetas. |
| «roca» junto a «rocas» | singular/plural | Desde esta versión ya no se añade de nuevo; ordene las etiquetas antiguas en el editor de etiquetas con «Reemplazar …». |
| Especie animal / marca equivocada | Límites del modelo | Etiquetas fijas por carpeta (p. ej. «atún»): la IA también las recibe como pista; nombres de carpeta significativos; corregir fotos sueltas en el editor de etiquetas. |
| Avisos de palabras desconocidas («Palabra desconocida: …») | El diccionario de Windows no conoce la palabra | No es un error: correcta → `Palabras_conocidas.txt` (en la carpeta del idioma), sin sentido → etiqueta no deseada ([Palabras clave y bibliotecas](09_Schlagwoerter.md)). |
| «diccionario de Windows … no instalado» | El idioma de las etiquetas (p. ej. español) no está instalado en Windows | Configuración de Windows › Hora e idioma › Agregar un idioma. Funciona a partir de la siguiente pasada; hasta entonces se etiqueta sin corrección ortográfica. |
| Etiquetas en dos idiomas («Oberösterreich» y «Alta Austria») | Se cambió el idioma de las etiquetas; las existentes se quedan | Es lo previsto. Si hace falta, unifíquelas en el editor de etiquetas con «Reemplazar …» ([IA y contexto](10_KI.md), «Idioma de las etiquetas»). |
| Las etiquetas llegan en el idioma equivocado | Idioma de las etiquetas distinto del esperado, o sigue al del programa | Revise la selección a la derecha de la fila de pestañas de «Etiquetar fotos» o la casilla de «Técnica y sistema › Idioma»; la pregunta de confirmación indica el idioma. |
| Las etiquetas de ocasión desaparecen al reemplazar | La IA no puede ver la ocasión | Añádalas antes a la lista de protección. |
| No hay lugar aunque se conoce el lugar de la toma | Foto sin GPS («foto sin GPS» en el registro) | Indique el lugar como dato fijo de la carpeta o póngalo en el editor de etiquetas ([Editor de etiquetas](06_Tag_Editor.md)). |
| Lugar erróneo (GPS impreciso del móvil) | Desviación del GPS | «Aplicar lugar» en el editor de etiquetas; aun así, una pasada posterior con búsqueda de lugar puede volver a sobrescribirlo en fotos con GPS. |
| Caras o mascotas: «falta el modelo» / «no disponible» | Falta la carpeta `modelle` junto a la EXE | Coloque junto a la EXE la carpeta `modelle` completa del paquete. |
| «Indique primero la biblioteca de fotos» | El campo «Biblioteca de fotos» de la página «Caras» está vacío | Indique la carpeta superior de fotos con caras ya nombradas (no la carpeta de imágenes). |
| Caras: ninguna o casi ninguna sugerencia | Aún no se ha aprendido (por completo) | Deje que el paso 1 «Aprender nombres» se ejecute una vez completo; el estado aparece en el paso («✓ hecho · N caras»). |
| No se buscan caras al etiquetar | Casilla desactivada, modo comparación sin «también en modo comparación» o «Solo analizar» | Lo indica la casilla de «Pasada»; si no, paso 2 «Buscar caras». |
| Mascotas: no hay sugerencias | Aún no se ha nombrado ningún animal | En «Asignar animales», seleccione un grupo en «Desconocidos» y póngale nombre con **Nombre nuevo …**; después llegan sugerencias. |
| Mascotas: el mismo perro dos veces / miniatura «¿doble?» | El buscador de animales reconoció un animal dos veces (p. ej. cabeza y animal entero) | Ignore la miniatura «¿doble?» con **I**. |
| Mascotas: se propone un perro ajeno | Misma raza y color que su animal | Ignórelo con **I**; ponga el control «Sugerencias» un paso más prudente. |
| Mascotas: falta un perro al fondo o movido | Tamaño mínimo o nitidez mínima | Baje los valores en la página «Mascotas» (nitidez 0 = desactivada). |

---
