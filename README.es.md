<img src="docs/bilder/logo.png" alt="Logotipo de Fotiqueta" width="96" align="right">

[English](README.md) · [Deutsch](README.de.md) · **Español**

# Fotiqueta – el etiquetador de fotos local

**Etiquetado local de fotos con IA, con caras, mascotas y editor de etiquetas en un solo programa.**

Un modelo de IA que entiende imágenes mira cada foto y propone palabras clave (etiquetas) y una breve descripción.
Fotiqueta limpia las propuestas, añade si lo desea el lugar de la toma a partir de los datos GPS y lo escribe todo con
ExifTool en los campos estándar **XMP e IPTC** del archivo de imagen, visibles en cualquier gestor de fotos (p. ej.
digiKam o Lightroom), en la búsqueda de Windows y en muchos programas de imágenes. Además del etiquetado:
reconocimiento facial, reconocimiento de sus propias mascotas, editor de etiquetas, fotos problemáticas, limpieza de
carpetas y deshacer para cada pasada.

> **Todo se ejecuta localmente.** Las fotos no salen del ordenador: sin nube, sin cuenta, sin tarifas.
> Única excepción: la búsqueda de lugar (desactivable) envía las coordenadas GPS a OpenStreetMap.

![Ventana principal](docs/bilder/seite_fotos_taggen_es.png)

## Inicio rápido (Windows)

1. En **Releases**, descargue el archivo `Fotiqueta_V27.01.01_Windows.zip` y descomprímalo. `Fotiqueta.exe` y las
   carpetas `exiftool` y `modelle` deben quedarse juntas.
2. Instale [LM Studio](https://lmstudio.ai), cargue un modelo de visión (icono del ojo), p. ej.
   *qwen3-vl-8b-nsfw-caption-v4.5*, e inicie el servidor local.
3. Inicie `Fotiqueta.exe` (el primer inicio pregunta por el idioma: elija **Español**), elija la carpeta de imágenes y
   el modelo, **Limpiar carpeta** y haga primero una **pasada de prueba en modo comparación**. Para probar hay **fotos
   de ejemplo** (42 fotos sin personas): **Técnica y sistema › Programa › Fotos de ejemplo: Descargar …**

Procedimiento recomendado (como la barra lateral): comprobar carpeta → limpiar carpeta → datos de carpeta para las carpetas cuya ocasión o
lugar conoce → pasada de comparación con una carpeta pequeña → pasada normal → asignar caras y animales → fotos
problemáticas y editar etiquetas → volver a leer los metadatos en su gestor de fotos (si usa uno).

Qué es y qué puede hacer Fotiqueta: **[Introducción](Anleitung/es/00_Einleitung.md)**
([PDF](Anleitung/es/00_Einleitung.pdf)) ·
Primeros pasos: **[Inicio rápido](Anleitung/es/02_Schnelleinstieg.md)**
([PDF](Anleitung/es/02_Schnelleinstieg.pdf)) ·
En detalle: **[Manual – índice de todas las partes](Anleitung/es/00_Uebersicht.md)**
([PDF](Anleitung/es/00_Uebersicht.pdf)) ·
**[Notas de la versión](Anleitung/es/Release_Notes.md)**

> El manual y las notas de la versión están disponibles en español, alemán e inglés; el original es el manual alemán.

> Windows avisa en el primer inicio («Windows protegió su PC») porque el programa no está firmado:
> *Más información → Ejecutar de todas formas*.

> **Pantalla:** desde 1366 × 768 con escala de Windows al 100 %; Full HD al 100 % o 125 %. Con Full HD al 150 %
> (muchos portátiles pequeños) ponga la escala al 125 %; detalles en la [puesta en marcha](Anleitung/es/01_Installation.md).

## La IA propone, usted decide

- **Propuestas, no imposiciones:** sus propias etiquetas, personas y descripciones se mantienen; las etiquetas fijas,
  la lista de protección y las bibliotecas guían a la IA.
- **Primero probar, luego escribir:** el modo comparación y la pasada de prueba muestran el resultado sin modificar
  ninguna foto.
- **Cada pasada se puede deshacer:** Fotiqueta hace una copia de seguridad antes de cada cambio, también en el editor
  de etiquetas, las caras y las mascotas.
- **Estándares abiertos:** todo se guarda como XMP/IPTC en el propio archivo de imagen, sin base de datos propia ni
  dependencia de un programa concreto.

## Funciones

- **Español, alemán e inglés:** interfaz, mensajes y manual en tres idiomas; el primer inicio pregunta por el idioma.
  Por separado se elige el **idioma de las etiquetas** (etiquetas, descripciones, nombres de lugar, corrección
  ortográfica y bibliotecas); si lo desea, sigue al idioma del programa (casilla «El idioma de las etiquetas sigue al del
  programa»).
- **Etiquetas y descripción de IA** con un modelo de visión local en [LM Studio](https://lmstudio.ai) u
  [Ollama](https://ollama.com) (recomendado: *qwen3-vl-8b-nsfw-caption-v4.5*, unos 4 segundos por foto con una tarjeta
  gráfica de 8 GB). Sin servidor de IA siguen funcionando caras, mascotas, editor de etiquetas y herramientas.
- **Sus propias etiquetas no se tocan:** en una pasada nueva solo se reemplazan las etiquetas de IA anteriores; las
  personas, sus etiquetas y sus descripciones se quedan. Si lo pide expresamente, se pueden reemplazar **todas** las
  etiquetas; una **lista de protección** conserva las etiquetas de ocasión que la IA no puede ver.
- **Editor de etiquetas:** editar etiquetas, descripción y lugar de muchas fotos a la vez: árbol de carpetas con número
  de fotos, miniaturas con selección múltiple, etiquetas como fichas, reemplazar en todas las fotos seleccionadas.
- **Datos de carpeta:** etiquetas fijas, álbumes y lugar de la toma por carpeta; valen para todas las subcarpetas, van
  a la IA como pista y se pueden escribir con un clic en las fotos existentes.
- **Álbumes que perduran:** un álbum es una etiqueta «Álbum/nombre» en el archivo; cualquier gestor de fotos la ve,
  también tras cambiar de programa. Fotos sueltas en el editor de etiquetas, carpetas enteras con los datos de carpeta,
  subálbumes, renombrar y exportar como copia (p. ej. para un álbum impreso).
- **Resumen de la pasada e índice de contenido:** tras cada pasada, etiquetas y descripción de cada foto antes/después
  (lo nuevo en verde, lo quitado en rojo) y un índice de lo que hay ahora en las fotos (álbumes, personas, mascotas,
  lugares, fotos sin etiquetas). Ambos en HTML para cualquier navegador.
- **Reconocimiento facial (local):** aprende de caras ya nombradas (p. ej. en digiKam), propone las mismas personas en
  fotos nuevas y escribe los nombres confirmados con el estándar habitual, viendo la foto entera y sin tarjeta gráfica.
- **Reconocer mascotas (local):** encuentra perros y gatos, aprende sus propios animales la primera vez que los nombra y
  los propone en las demás fotos; los nombres confirmados pasan a las fotos como etiqueta «Haustiere/Nombre». Los
  animales ajenos se ignoran con una tecla.
- **Buenas pistas en vez de adivinar:** etiquetas fijas y lugar de la toma por carpeta, nombre de carpeta y etiquetas
  existentes como pista para la IA («atún» en vez de «carpa»).
- **Vocabulario uniforme:** bibliotecas por idioma de las etiquetas para sinónimos, marcas (unas 600 por idioma),
  palabras no deseadas, palabras conocidas, etiquetas protegidas y reglas para la IA, como archivos de texto editables.
  Corrección ortográfica de las etiquetas nuevas con el diccionario de Windows; el singular/plural y la grafía se ajustan
  a sus propias etiquetas.
- **Siempre con copia de seguridad:** cualquier pasada (también del editor de etiquetas, caras y mascotas) se puede
  deshacer en el programa.
- **Pasada de prueba y modo comparación:** probar modelos y ajustes sin cambiar fotos; informe CSV de cada pasada.
- **Fotos problemáticas:** omitir sin IA las tomas casi negras, blancas o totalmente desenfocadas y avisar de las
  posiblemente desenfocadas, en la ventana «Fotos problemáticas» con vista previa, volver a etiquetar, marcar como
  revisada y papelera.
- **Comprobar carpeta:** dice qué hay que hacer antes de etiquetar: fotos duplicadas, nombres de archivo, lugar que falta, etiquetas.
  Solo lee.
- **Limpiar carpeta:** un asistente con lista de control: buscar duplicados, quitar «(1)» y espacios de los nombres de
  archivo, renombrar nombres de cámara por fecha de captura, crear la estructura de carpetas `AAAA`, `AAAA\MM` o
  `AAAA\MM\DD` (vídeos con las fotos o en una carpeta propia fuera), borrar carpetas vacías; todo con plan y deshacer y,
  al final, «Deshacer todo». Lo que queda (duplicados, copias en conflicto de sincronización, ráfagas …) se resuelve en
  la ventana «Revisión posterior», con vista previa, comparación copia ↔ original y recomendación; muchos duplicados van
  a la papelera de una vez.
- **Pausa:** la pasada de IA, «Comprobar carpeta» y la búsqueda de duplicados, caras y mascotas se pueden pausar y
  continuar, por ejemplo para ahorrar batería en el portátil.
- **Álbumes de Nextcloud:** el programa independiente [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums) compara las etiquetas de
  álbum con los álbumes de Nextcloud (no vinculado a Nextcloud GmbH).
- **Traslado a un ordenador nuevo** con un único archivo de exportación.
- **Ayuda en el programa:** «Ayuda sobre esta página» y F1 abren la parte correspondiente del manual en el idioma del
  programa; «Buscar actualizaciones» (solo al hacer clic).

## Importante antes de la primera pasada

- Haga una **pasada de prueba**: Fotiqueta escribe en los archivos de imagen (siempre con copia de seguridad).
- **No ejecute a la vez su gestor de fotos (p. ej. digiKam) y Fotiqueta** (ambos usan la tarjeta gráfica y los
  archivos).
- No borre los archivos de «memoria» (`_Fotiqueta_KI_Tags.json` en la carpeta de imágenes, informes CSV, copias de
  seguridad, `%APPDATA%\Fotiqueta`); detalles en el manual.

## Más capturas de pantalla

| | |
|---|---|
| ![Asignar caras](docs/bilder/fenster_gesichter_es.png) | ![Asignar animales](docs/bilder/fenster_tiere_es.png) |
| ![Caras](docs/bilder/seite_gesichter_es.png) | ![Mascotas](docs/bilder/seite_haustiere_es.png) |
| ![Editor de etiquetas](docs/bilder/fenster_tageditor_es.png) | ![Datos de carpeta](docs/bilder/fenster_ordnerangaben_es.png) |
| ![Fotos problemáticas](docs/bilder/fenster_problemfotos_es.png) | ![IA y contexto](docs/bilder/seite_ki_kontext_es.png) |
| ![Palabras clave](docs/bilder/seite_schlagwoerter_es.png) | ![Metadatos](docs/bilder/seite_metadaten_es.png) |
| ![Limpiar carpeta](docs/bilder/seite_ordner_bereinigen_es.png) | ![Copias de seguridad](docs/bilder/seite_sicherungen_es.png) |
| ![Comprobar carpeta](docs/bilder/seite_pruefen_es.png) | ![Ventana Álbumes](docs/bilder/fenster_alben_es.png) |
| ![Revisión posterior](docs/bilder/fenster_nacharbeiten_es.png) | ![Técnica y sistema](docs/bilder/seite_technik_es.png) |
| ![Resumen de la pasada](docs/bilder/fenster_uebersicht_es.png) | ![Álbumes](docs/bilder/seite_alben_es.png) |

## Comentarios

¿Ha encontrado un error, tiene una idea o una pregunta? Sus comentarios son bienvenidos; basta con una cuenta gratuita de
GitHub:

- **Error o sugerencia:** [abrir un issue](https://github.com/Weberbeis/fotiqueta/issues/new/choose); el formulario pregunta por la versión de Fotiqueta,
  el idioma del programa y el servidor de IA. También puede escribir en español.
- **Preguntas, consejos, ideas:** [Discussions](https://github.com/Weberbeis/fotiqueta/discussions).
- **Problema de seguridad:** comuníquelo de forma confidencial en [Security → Report a vulnerability](https://github.com/Weberbeis/fotiqueta/security).

Los issues y las discusiones son públicos: no adjunte fotos privadas, nombres ni rutas de carpetas personales.

## Para expertos: iniciar desde el código fuente, compilar, pruebas

No hace falta para trabajar con Fotiqueta: basta con el ZIP para Windows. Si quiere cambiar el código, compilar la EXE
o ejecutar las pruebas, encontrará todo en **[Para expertos](Anleitung/es/16_Fuer_Experten.md)**.

## Licencia y fuentes

- Fotiqueta: **licencia MIT**; ver [LICENSE](LICENSE). Sin garantía.
- Los componentes de terceros incluidos (Python, Tcl/Tk, openai, Pillow, geopy, numpy, onnxruntime, cargador de
  PyInstaller, ExifTool y otros) están bajo sus propias licencias; ver [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
- Modelos de caras del zoo de modelos de OpenCV: YuNet (MIT) y SFace (Apache 2.0); modelos de animales: NanoDet-Plus
  (Apache 2.0, zoo de modelos de OpenCV) y DINOv2 small (Meta, Apache 2.0); textos de licencia en la carpeta `modelle`.
- [ExifTool](https://exiftool.org), de Phil Harvey, lee y escribe los metadatos.
- Datos de lugar © [colaboradores de OpenStreetMap](https://www.openstreetmap.org/copyright) (Nominatim, como máximo una
  consulta por segundo).
- LM Studio, Ollama y los modelos de IA no están incluidos; cada uno los descarga por su cuenta y se aplican sus
  licencias.

## Origen

- Fotiqueta (llamado «Foto-Tagger» hasta su cambio de nombre) se desarrolló con ayuda de IA (programación, pruebas,
  búsqueda de errores y revisión del código por varios asistentes de IA). La planificación, las pruebas con fotos reales
  y todas las decisiones corresponden al editor.
- Fotiqueta es un proyecto independiente de código abierto y no tiene relación con otros programas de nombre parecido.
