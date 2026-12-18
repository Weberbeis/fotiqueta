# Fotiqueta – Para expertos

*Parte 16 del manual · volver al [índice](00_Uebersicht.md)*

Para trabajar con Fotiqueta **no** necesita esta parte: basta con el programa listo del ZIP para Windows
([Puesta en marcha](01_Installation.md)). Aquí está lo que interesa a desarrolladores y curiosos: iniciar el programa desde
el código fuente o compilarlo usted mismo, las pruebas automáticas y cómo participar en el proyecto.

## Compilar el programa usted mismo (con Python)

Solo es necesario para cambiar el código del programa o volver a generar la EXE.

| Archivo / carpeta | Contenido |
|---|---|
| `Fotiqueta.py` | Archivo de inicio de la interfaz (pequeño; la interfaz está en los `gui_*.py`). |
| `gui_*.py` | La interfaz: estilo, cabecera y barra lateral, las páginas (Etiquetar fotos, Caras, Mascotas, Copias de seguridad, Limpiar carpeta, Técnica y sistema) y las ventanas Editor de etiquetas, Asignar caras, Asignar animales y Fotos problemáticas. |
| `Fotiqueta_kern.py` | El proceso propiamente dicho: procesamiento de las fotos y de una pasada. |
| `ft_*.py` | Los módulos del núcleo: ajustes, ExifTool, copias, registro de IA, bibliotecas, etiquetas, lugar, IA, comprobación de imagen, fotos problemáticas, ortografía, caras, mascotas, datos de carpeta, editor de etiquetas, acceso directo, números, idioma del programa y del contenido, líneas de salida, revisión posterior, álbumes, resumen de la pasada, índice de contenido, fotos de ejemplo. |
| `sprachen\de\`, `en\`, `es\` | Todos los textos del programa por idioma del programa (un archivo por página o ventana); indicaciones para traductores en `sprachen\LIESMICH.txt`. |
| `inhalt\de\`, `en\`, `es\` | Todo por idioma de las etiquetas: petición a la IA, reglas de IA, categorías principales, listas integradas (sinónimos, marcas, palabras no deseadas, singular/plural) y los nombres de las bibliotecas. |
| `modelle\` | Los modelos del reconocimiento facial (YuNet, SFace) y de animales (NanoDet, DINOv2) con sus textos de licencia; la compilación los coloca junto a la EXE. |
| `Fotiqueta.ico` | El icono del programa (se incrusta en la EXE). |
| `foto_backups.py` | Lógica de la página «Copias de seguridad». |
| `dateinamen_bereinigen.py` | Lógica de la página «Limpiar carpeta». |
| `EXE_erstellen.bat` | Compila con doble clic el programa terminado en la carpeta `dist`. |
| `requirements-build.txt` | Las versiones probadas de los paquetes de Python para la compilación (openai, Pillow, geopy, numpy, onnxruntime, PyInstaller). |
| `tests\`, `Fotiqueta_Tests_komplett.py` | Pruebas automáticas (una a una o todas en un archivo). |

1. Instale **Python 3.14** desde python.org y marque «Add python.exe to PATH» (no la versión de Microsoft Store: allí
   falta tkinter).
2. Opcionalmente, instale ExifTool para que se incluya al compilar: `winget install OliverBetz.ExifTool`
3. Haga doble clic en **EXE_erstellen.bat**. Resultado: carpeta `dist`. El mensaje *Hidden import "tzdata" not found*
   al compilar es inofensivo. La compilación tarda **unos 3–5 minutos**; en el paso «[2/3]» la ventana no muestra nada
   nuevo durante mucho tiempo, es normal. La `Fotiqueta.exe` antigua se borra al principio y la nueva aparece en `dist`
   solo al final. Al terminar, la ventana pregunta: **S** = iniciar Fotiqueta enseguida, **O** = abrir la carpeta
   `dist`, **N** = salir. **Sin pulsar ninguna tecla se cierra sola a los 60 segundos**: si después hay una nueva
   `Fotiqueta.exe` en `dist`, la compilación ha tenido éxito. Si hay un error, la ventana queda abierta. (Los mensajes
   del script de compilación están en alemán.)
4. Sin EXE: `pip install -r requirements-build.txt` y luego `python Fotiqueta.py`.

> **Versiones fijas de los paquetes:** `EXE_erstellen.bat` instala exactamente las versiones de
> `requirements-build.txt`, así la compilación sigue siendo igual meses después. Para versiones más nuevas, cambie allí
> los números, ejecute las pruebas y haga una pasada de prueba con la nueva EXE.

> Antes de compilar, cierre la `Fotiqueta.exe` en ejecución. El archivo por lotes compila fuera de carpetas
> sincronizadas, porque si no un programa de sincronización bloquea archivos, y sincroniza las carpetas `exiftool` y
> `modelle` de `dist` en vez de borrarlas y crearlas de nuevo (si no, aparecen carpetas en conflicto en las carpetas
> sincronizadas). Si faltan los modelos en `dist\modelle`, la compilación se
> detiene con un aviso.

## Modelos al iniciar desde el código fuente

Por su tamaño, los modelos del reconocimiento de caras y de mascotas no están en el código fuente de GitHub. Coloque la
carpeta `modelle` del ZIP para Windows (Releases) junto a los archivos fuente, o ponga usted mismo los archivos en una
carpeta `modelle`: `face_detection_yunet_2023mar.onnx` (MIT), `face_recognition_sface_2021dec.onnx` (Apache 2.0) y
`object_detection_nanodet_2022nov.onnx` (Apache 2.0) del OpenCV Model Zoo, además de una versión ONNX int8 de DINOv2
small (Apache 2.0) como `dinov2_small_int8.onnx`. Sin ellos funciona todo salvo el reconocimiento de caras y mascotas.

## Pruebas automáticas

Las pruebas no necesitan servidor de IA ni modifican fotos reales: trabajan en carpetas temporales propias y con su
propia configuración:

```
py -3.14 tests\alle_tests.py
```

Al final aparece el total («Gesamt: … bestanden, 0 fehlgeschlagen»: superadas/fallidas), en caso de fallo las
comprobaciones afectadas y, en «Zur Info:», valores medidos, p. ej. el ancho mínimo de la ventana por idioma con el
valor de la ejecución anterior. Cada archivo de prueba también puede iniciarse por separado, pero entonces lee su
configuración real (p. ej. el idioma del programa); para un resultado fiable use siempre `alle_tests.py`.

**En GitHub** las mismas pruebas se ejecutan automáticamente en un Windows recién instalado después de cada cambio; el
resultado está en la pestaña **«Actions»** del proyecto. Allí la ejecución descarga los modelos de sus fuentes
originales y los comprueba con la suma SHA256.

## Comentarios y colaboración

- **Informar de un error o proponer algo:** en GitHub, en **Issues** (con plantillas para errores e ideas).
- **Preguntas y experiencias:** en **Discussions**.
- **Fallos de seguridad:** no de forma pública, sino mediante **Security › Report a vulnerability**.

Por favor, no adjunte fotos con personas reconocibles ni otros datos privados.

---
