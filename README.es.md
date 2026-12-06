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
- **Editor de etiquetas:** editar etiquetas, descripción y lugar de muchas fotos a la vez: árbol de carpetas, miniaturas
  con selección múltiple, reemplazar en todas las fotos seleccionadas, etiquetas fijas y lugar por carpeta.
- **Reconocimiento facial (local):** aprende de caras ya nombradas (p. ej. en digiKam), propone las mismas personas en
  fotos nuevas y escribe los nombres confirmados con el estándar habitual, viendo la foto entera y sin tarjeta gráfica.
- **Reconocer mascotas (local):** encuentra perros y gatos, aprende sus propios animales la primera vez que los nombra y
  los propone en las demás fotos; los nombres confirmados pasan a las fotos como etiqueta «Haustiere/Nombre». Los
  animales ajenos se ignoran con una tecla.
- **Buenas pistas en vez de adivinar:** etiquetas fijas y lugar de la toma por carpeta, nombre de carpeta y etiquetas
  existentes como pista para la IA («siluro» en vez de «carpa»).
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
- **Limpiar carpeta:** quitar «(1)» y espacios de los nombres de archivo, renombrar nombres de cámara por fecha de
  captura, crear la estructura de carpetas `AAAA`, `AAAA\MM` o `AAAA\MM\DD` (y reorganizarla más tarde), todo con plan y deshacer. Lo que queda (copias en conflicto de
  sincronización, ráfagas …) se resuelve en la ventana «Revisión posterior», con vista previa, comparación copia ↔
  original y recomendación.
- **Traslado a un ordenador nuevo** con un único archivo de exportación.
- **Ayuda en el programa:** «Ayuda sobre esta página» y F1 abren la parte correspondiente del manual en el idioma del
  programa; «Buscar actualizaciones» (solo al hacer clic).

## Inicio rápido (Windows)

1. En **Releases**, descargue el archivo `Fotiqueta_V26.12.06_Windows.zip` y descomprímalo. `Fotiqueta.exe` y las
   carpetas `exiftool` y `modelle` deben quedarse juntas.
2. Instale [LM Studio](https://lmstudio.ai), cargue un modelo de visión (icono del ojo), p. ej.
   *qwen3-vl-8b-nsfw-caption-v4.5*, e inicie el servidor local.
3. Inicie `Fotiqueta.exe` (el primer inicio pregunta por el idioma: elija **Español**), elija la carpeta de imágenes y
   el modelo, **Limpiar carpeta** y haga primero una **pasada de prueba en modo comparación**.

Procedimiento recomendado: limpiar carpeta → etiquetas fijas y lugar para las carpetas cuya ocasión o lugar conoce →
pasada de comparación con una carpeta pequeña → pasada normal → fotos problemáticas y editor de etiquetas → asignar caras
y animales → volver a leer los metadatos en su gestor de fotos (si usa uno).

Qué es y qué puede hacer Fotiqueta: **[Introducción](Anleitung/es/00_Einleitung.md)**
([PDF](Anleitung/es/00_Einleitung.pdf)) ·
Primeros pasos: **[Inicio rápido](Anleitung/es/02_Schnelleinstieg.md)**
([PDF](Anleitung/es/02_Schnelleinstieg.pdf)) ·
En detalle: **[Manual – índice de todas las partes](Anleitung/es/00_Uebersicht.md)**
([PDF](Anleitung/es/00_Uebersicht.pdf)) ·
**[Notas de la versión (texto, en alemán)](Release_Notes_Fotiqueta_V26.12.06.txt)**

> El manual está disponible en español, alemán e inglés; el original es el manual alemán y las notas de la versión, por
> ahora, solo están en alemán.

> Windows avisa en el primer inicio («Windows protegió su PC») porque el programa no está firmado:
> *Más información → Ejecutar de todas formas*.

## Iniciar desde el código fuente o compilarlo usted mismo

Requisito: Python 3.14 (de python.org, con tkinter).

```
pip install -r requirements-build.txt
python Fotiqueta.py
```

La EXE la compila `EXE_erstellen.bat` (con PyInstaller) en la carpeta `dist`; si ExifTool está instalado
(`winget install OliverBetz.ExifTool`), se coloca a su lado automáticamente. Al final: **S** = iniciar, **O** = abrir
carpeta, **N** = salir. (Los mensajes del script de compilación y los comentarios del código están en alemán.)

Los modelos del reconocimiento de caras y de animales no están en el código fuente por su tamaño. Coloque junto a los
archivos fuente la carpeta `modelle` del ZIP para Windows (Releases), o ponga usted mismo los archivos en una carpeta
`modelle`: `face_detection_yunet_2023mar.onnx` (MIT), `face_recognition_sface_2021dec.onnx` (Apache 2.0) y
`object_detection_nanodet_2022nov.onnx` (Apache 2.0) del [zoo de modelos de OpenCV](https://github.com/opencv/opencv_zoo),
además de una versión ONNX int8 de DINOv2 small (Apache 2.0) como `dinov2_small_int8.onnx`. Sin ellos funciona todo salvo
el reconocimiento de caras y de animales.

Pruebas (sin servidor de IA, no cambian fotos reales):

```
python tests\alle_tests.py
```

## Importante antes de la primera pasada

- Haga una **pasada de prueba**: Fotiqueta escribe en los archivos de imagen (siempre con copia de seguridad).
- **No ejecute a la vez su gestor de fotos (p. ej. digiKam) y Fotiqueta** (ambos usan la tarjeta gráfica y los
  archivos).
- No borre los archivos de «memoria» (`Fotiqueta_KI_Tags.json` en la carpeta de imágenes, informes CSV, copias de
  seguridad, `%APPDATA%\Fotiqueta`); detalles en el manual.

## Más capturas de pantalla

| | |
|---|---|
| ![Asignar caras](docs/bilder/fenster_gesichter_es.png) | ![Asignar animales](docs/bilder/fenster_tiere_es.png) |
| ![Caras](docs/bilder/seite_gesichter_es.png) | ![Mascotas](docs/bilder/seite_haustiere_es.png) |
| ![Editor de etiquetas](docs/bilder/fenster_tageditor_es.png) | ![Página del editor de etiquetas](docs/bilder/seite_tageditor_es.png) |
| ![Fotos problemáticas](docs/bilder/fenster_problemfotos_es.png) | ![IA y contexto](docs/bilder/seite_ki_kontext_es.png) |
| ![Palabras clave](docs/bilder/seite_schlagwoerter_es.png) | ![Metadatos](docs/bilder/seite_metadaten_es.png) |
| ![Limpiar carpeta](docs/bilder/seite_ordner_bereinigen_es.png) | ![Copias de seguridad](docs/bilder/seite_sicherungen_es.png) |
| ![Revisión posterior](docs/bilder/fenster_nacharbeiten_es.png) | ![Técnica y sistema](docs/bilder/seite_technik_es.png) |

## Comentarios

¿Ha encontrado un error, tiene una idea o una pregunta? Sus comentarios son bienvenidos; basta con una cuenta gratuita de
GitHub:

- **Error o sugerencia:** [abrir un issue](https://github.com/Weberbeis/fotiqueta/issues/new/choose); el formulario pregunta por la versión de Fotiqueta,
  el idioma del programa y el servidor de IA. También puede escribir en español.
- **Preguntas, consejos, ideas:** [Discussions](https://github.com/Weberbeis/fotiqueta/discussions).
- **Problema de seguridad:** comuníquelo de forma confidencial en [Security → Report a vulnerability](https://github.com/Weberbeis/fotiqueta/security).

Los issues y las discusiones son públicos: no adjunte fotos privadas, nombres ni rutas de carpetas personales.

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
