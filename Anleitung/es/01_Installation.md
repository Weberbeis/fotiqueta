# Fotiqueta – Instalación

*Parte 01 del manual · Versión: V26.12.01 · volver al [índice](00_Uebersicht.md)*

## ¿Qué se necesita?

| Componente | Para qué | De dónde |
|---|---|---|
| **Paquete Fotiqueta** (`Fotiqueta.exe` + carpetas `exiftool` y `modelle`) | El programa con su interfaz. Incluye ExifTool para leer y escribir los datos de imagen y los modelos de reconocimiento de caras y de animales. | ZIP para Windows de GitHub (Releases) |
| **LM Studio** (u Ollama) | Ejecuta el modelo de IA localmente. Sin servidor de IA siguen funcionando caras, mascotas, editor de etiquetas y herramientas (ver más abajo). | lmstudio.ai u ollama.com (gratis) |
| **Un modelo de IA de visión** | El «cerebro» que mira las fotos. Recomendado: **qwen3-vl-8b-nsfw-caption-v4.5** (objetivo, no adivina especies animales) o **vision-deepresearch-8b** (lee mejor textos y etiquetas impresas); motivos en [IA y contexto, modelos, técnica](10_KI.md). | descargar en el servidor de IA (LM Studio: «Descubrir», Ollama: `ollama pull …`) |
| *Python 3.14* (opcional) | Solo para compilarlo usted mismo o arrancar sin la EXE. | python.org |
| *Gestor de fotos* (opcional) | Fotiqueta no lo necesita: las etiquetas están en las fotos. Si usa uno (p. ej. digiKam o Lightroom), lo verá todo allí ([digiKam y otros programas de fotos](13_digiKam.md)). | p. ej. digikam.org |

**Hardware**

| | Recomendado | Nota |
|---|---|---|
| Sistema operativo | Windows 10/11, 64 bits | |
| Tarjeta gráfica | al menos 8 GB de memoria gráfica – NVIDIA, AMD o Intel Arc (todo lo que admita LM Studio u Ollama) | Con 8 GB en NVIDIA, unos 3 a 5 segundos por foto. Sin tarjeta gráfica adecuada, mucho más lento. El reconocimiento facial no necesita tarjeta gráfica (unos 0,3 s por foto en el procesador). |
| Memoria | 16 GB | |
| Espacio en disco | unos 8 GB para servidor de IA y modelo | más espacio para las copias de seguridad (tan grandes como las fotos modificadas) |

## Instalación paso a paso (paquete listo para usar)

**No** se necesita Python.

**Paso 1 – Descomprimir el paquete.** Descomprima el ZIP para Windows en cualquier lugar, p. ej.
`C:\Programas_propios\Fotiqueta`. Contiene `Fotiqueta.exe`, las carpetas `exiftool` y `modelle`, la carpeta `Anleitung`
(el manual, una subcarpeta por idioma: en español `Anleitung\es`, alemán `de`, inglés `en`; inicio:
`00_Uebersicht.pdf`) y las notas de la versión. **La EXE y las
carpetas deben quedarse juntas.**

**Paso 2 – Instalar LM Studio.** Descargue e instale la versión para Windows desde lmstudio.ai. La interfaz se puede
poner en español en la configuración.

**Paso 3 – Descargar un modelo de IA de visión.** En LM Studio, en **Descubrir**, busque *qwen3-vl-8b-nsfw-caption*
(alternativa: *vision-deepresearch-8b*; ambos son modelos Qwen3-VL con 8.000 millones de parámetros). Elija una variante
que sea unos **2 GB más pequeña que su memoria gráfica** (con 8 GB, p. ej. «Q3_K_S» con unos 6 GB). Los modelos más
grandes no son mejores: en la prueba inventaban más y eran mucho más lentos.

> **Importante: el icono del ojo.** Solo los modelos con el icono del ojo (visión) pueden mirar imágenes. Fotiqueta
> oculta en la selección de modelos los **modelos de embedding** (el nombre contiene «embedding») y los modelos de solo
> texto.

**Paso 4 – Configurar el modelo** (biblioteca → rueda dentada junto al modelo):

| Ajuste | Recomendación | Por qué |
|---|---|---|
| Context Length | 8192 | Suficiente para la petición, la imagen y la respuesta. |
| GPU Offload | máximo | Todo el modelo se ejecuta en la tarjeta gráfica. |
| Max Concurrent Predictions | **1** | Fotiqueta siempre envía una sola imagen. Valores más altos lo hacen todo mucho más lento (en la prueba, 25 en vez de 4 s por foto). |
| Flash Attention | activado | Ahorra memoria gráfica. |
| Temperature | da igual | Fotiqueta fija la temperatura por sí mismo ([IA y contexto, modelos, técnica](10_KI.md)). |

**Paso 5 – Iniciar el servidor local.** En la API para modelos locales: servidor de API local **activado**, puerto
1234, cargar modelos bajo demanda activado. Fotiqueta se comunica con el servidor en `http://127.0.0.1:1234/v1` (más
rápido que `localhost`, que en Windows puede perder unos dos segundos por conexión).

**Paso 6 – Cargar el modelo.** En las instancias cargadas, el modelo debe aparecer como cargado.

**Paso 7 – Iniciar Fotiqueta.** Haga doble clic en `Fotiqueta.exe`. Si Windows avisa («Windows protegió su PC»): *Más
información → Ejecutar de todas formas*. Arriba a la derecha, junto a **Comprobar**, deben aparecer dos indicadores
verdes: **LM Studio · N modelos** y **ExifTool 13.xx**; si uno está en rojo, inicie el servidor y pulse **Comprobar**.
En el campo **Modelo de IA**, elija el modelo de visión. Listo.

**En el primer inicio** una pequeña ventana **«Sprache · Language · Idioma»** pregunta por el idioma del programa
(Deutsch, English, Español; se propone el idioma de Windows). En las instalaciones nuevas, el **idioma de las
etiquetas** sigue esta elección (casilla «El idioma de las etiquetas sigue al del programa» en **Técnica y sistema ›
Programa**); más adelante se pueden cambiar los dos por separado ([IA y contexto](10_KI.md), «Idioma de las
etiquetas»). Después vienen dos preguntas breves: un consejo para ordenar los nombres de archivo en «Limpiar carpeta»
antes del primer etiquetado ([Limpiar carpeta](12_Ordner_bereinigen.md)) y si se debe crear un **acceso directo en el
escritorio**. El acceso directo se puede crear en cualquier momento en **Técnica y sistema › Programa › Crear acceso
directo**; tras cambiar a una versión nueva, apunta a la nueva EXE en cuanto la inicie una vez y acepte. Solo puede
haber **una** ventana de Fotiqueta abierta: un segundo inicio trae al frente la ventana abierta.

## Servidor de IA: LM Studio, Ollama o sin IA

En **Técnica y sistema › Servidor de IA** elige con qué etiqueta Fotiqueta las fotos:

| Opción | Cuándo | Configuración |
|---|---|---|
| **LM Studio** (por defecto) | Con interfaz para buscar y cargar modelos; las recomendaciones de modelos de este manual se refieren a él. | Como se describe arriba; dirección `http://127.0.0.1:1234/v1`. |
| **Ollama** | Ligero, funciona en segundo plano, modelos mediante comando. | Instale Ollama (comando abajo), descargue un modelo de visión, p. ej. `ollama pull qwen3-vl:8b-instruct`, y ponga la longitud de contexto en unos 8192 en la configuración de Ollama. Al cambiar, Fotiqueta propone la dirección `http://127.0.0.1:11434/v1`. |
| **Sin IA** | Solo caras, mascotas, editor de etiquetas, etiquetas fijas y lugar, limpiar carpeta, copias de seguridad, sin etiquetado automático. | Nada. La selección de modelo aparece en gris, en la cabecera pone en gris «IA desactivada» y en «Etiquetar fotos» solo funciona «Solo analizar»; no hay mensajes de error por no tener modelo. |

**Instalar Ollama** (vía oficial, en PowerShell; después `ollama --version` comprueba la instalación):

```
irm https://ollama.com/install.ps1 | iex
```

Con **Ollama**, Fotiqueta solo muestra modelos que entienden imágenes. Los modelos que «piensan» (p. ej. `qwen3-vl:8b`
sin «-instruct») los pone Fotiqueta en «sin pensar»; aun así, mejor elija la variante «-instruct» (en la prueba, la
variante que piensa gastó más de 6.000 tokens en una foto sin llegar a responder). Los modelos de visión antiguos como
`llava:7b` funcionan, pero no son adecuados: en la prueba se perdieron en listas de palabras interminables en 4 de 14
fotos, respondieron en el idioma equivocado e inventaron objetos. No ejecute LM Studio y Ollama con modelos cargados al
mismo tiempo: ambos comparten la memoria gráfica.

## Cambiar a una versión nueva

Descomprima la versión nueva como arriba e inicie `Fotiqueta.exe`. Sus ajustes, bibliotecas y datos de caras y
mascotas están en `%APPDATA%\Fotiqueta` y siguen valiendo; lo que pertenece a las fotos (registro de IA, informes,
etiquetas fijas y lugar) está en las propias carpetas de fotos.

**Nuevos valores predeterminados:** a veces una versión nueva trae un **valor predeterminado** mejor para un ajuste;
por ejemplo, «Quitar prefijos» ahora incluye «Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde» en vez de solo
«Parroquia». En el primer inicio de la versión nueva, Fotiqueta lo compara y lo indica en la ventana **«NUEVOS VALORES
PREDETERMINADOS»**:

| Su ajuste | Qué ocurre |
|---|---|
| nunca cambiado por usted (sigue en el valor antiguo) | El valor nuevo se aplica de inmediato. El aviso muestra antiguo → nuevo. |
| cambiado por usted | Su valor se queda. El aviso pregunta una vez: **Aplicar los nuevos valores** o **Conservar mis valores**. |
| carpeta de imágenes, modelo de IA, carpeta de copias, biblioteca de fotos, carpeta de ExifTool | se quedan siempre como están. |

Antes, Fotiqueta guarda automáticamente sus ajustes anteriores; puede recuperarlos en **Técnica y sistema › Programa ›
Cargar ajustes …** (la copia está en «Abrir copias automáticas»). Cada valor solo se pregunta una vez. En las
bibliotecas (sinónimos, etiquetas no deseadas, reglas para la IA …) las entradas nuevas se añaden del mismo modo, sin
tocar sus cambios ([Palabras clave y bibliotecas](09_Schlagwoerter.md)).

**Bibliotecas por idioma (desde esta versión):** cada idioma de las etiquetas tiene su propia subcarpeta en la carpeta de
bibliotecas (`de`, `en`, `es`). En el primer inicio de la versión nueva, Fotiqueta mueve sus bibliotecas existentes
(también los archivos adicionales creados por usted) a la carpeta `de` (alemán); la terminación «_Deutsch» del nombre
desaparece (`Synonyme_Deutsch.txt` → `de\Synonyme.txt`). Antes crea una copia `Sicherung_vor_Sprachordnern_….zip` en la
carpeta de bibliotecas. El registro informa del traslado una vez.

**Idioma y ortografía:** la corrección ortográfica usa el diccionario de Windows del idioma de las etiquetas. Para
inglés o español, el idioma debe estar instalado en Windows (**Configuración de Windows › Hora e idioma › Idioma y
región › Agregar un idioma**); si falta, Fotiqueta lo avisa una vez por pasada y etiqueta igualmente, solo que sin
comprobación. Un diccionario recién instalado funciona a partir de la siguiente pasada, sin reiniciar.

## Trasladarse a un ordenador nuevo

Con dos botones en **Técnica y sistema › Programa** se lleva todo lo que Fotiqueta sabe de su trabajo:

1. **En el ordenador antiguo:** **Exportar todo (para un ordenador nuevo) …**: Fotiqueta pregunta si deben ir los datos
   de caras (ver abajo) y escribe **un archivo ZIP** (nombre propuesto `Fotiqueta_Export_AAAA-MM-DD.zip` en la carpeta
   «Descargas»). Lleve este archivo, p. ej. en una memoria USB.
2. **En el ordenador nuevo:** instale e inicie Fotiqueta como arriba, luego **Importar todo …** y elija el archivo ZIP.
   Fotiqueta comprueba primero todo el archivo: si está dañado (p. ej. tras copiarlo), no cambia nada. El estado anterior
   del ordenador nuevo se guarda antes automáticamente (`Vor_Import_…zip` en «Abrir copias automáticas»; se conservan las
   tres últimas; datos de caras solo si la importación los reemplaza).
3. Después Fotiqueta indica las carpetas de los ajustes que **no existen** en el ordenador nuevo (p. ej. la carpeta de
   imágenes en otra unidad). Ajústelas una vez: carpeta de imágenes arriba, biblioteca de fotos en «Caras», carpeta de
   copias en «Técnica y sistema» (allí ayuda también **Por defecto**).

> **Seguridad:** solo se importan ajustes, bibliotecas como archivos de texto y datos de caras y mascotas. No se aplican
> la **carpeta de ExifTool** ni una **dirección de IA que no esté en este ordenador**: ambas corresponden a este
> ordenador (un archivo manipulado podría, si no, arrancar un programa ajeno o enviar fotos a un servidor ajeno). Tras
> la importación, Fotiqueta indica lo que no aplicó por este motivo. Importe solo sus propios archivos de exportación.

| En el archivo de exportación | No está en el archivo de exportación |
|---|---|
| todos los ajustes (también sinónimos propios, etiquetas no deseadas y protegidas, reglas para la IA) | posición de la ventana y acceso directo (solo sirven para el ordenador antiguo) |
| todas las bibliotecas (archivos de texto de todos los idiomas, también los añadidos por usted) | registros para deshacer de «Limpiar carpeta» |
| ajustes del editor de etiquetas (p. ej. tamaño de las miniaturas) | copias automáticas de los ajustes |
| los datos de mascotas (mascotas aprendidas, hallazgos y decisiones por carpeta) | las copias de seguridad de las pasadas (normalmente muy grandes; si hace falta, copie usted mismo la carpeta de copias) |
| si lo desea: los datos de caras | |

**Lo que viaja con las fotos:** el registro de IA, los informes, las etiquetas fijas y el lugar por carpeta y las fotos
problemáticas están **en las propias carpetas de fotos**: si copia las fotos como siempre, todo eso va con ellas.

**Datos de caras:** la colección aprendida le ahorra volver a «Aprender nombres» en el ordenador nuevo, siempre que la
biblioteca de fotos esté allí en **la misma ruta** (Fotiqueta recuerda las fotos por su ruta; si está en otro sitio, el
siguiente «Aprender nombres» aprende de nuevo). Igualmente, las caras encontradas y sus decisiones valen por carpeta de
imágenes y solo encajan con la misma ruta; si no, Fotiqueta busca una vez más. Los datos de caras (huellas y recortes de
caras) son **datos biométricos**: por eso solo van si usted lo elige expresamente al exportar. Guarde entonces el archivo
de exportación con cuidado y no lo comparta. «Borrar colección aprendida y datos de caras …» elimina también las copias
automáticas previas a una importación que contengan datos de caras.

**Datos de mascotas:** no son datos biométricos de personas y por eso van siempre. Como con las caras, los hallazgos y
las decisiones solo encajan con la misma ruta de la carpeta de imágenes.

> **¿Solo los ajustes?** «Guardar ajustes …» y «Cargar ajustes …» guardan o cargan solo los ajustes como archivo JSON
> (sin bibliotecas ni caras), práctico para probar distintos ajustes.

## Alternativa: compilar el programa usted mismo (con Python)

Solo es necesario para cambiar el código del programa o volver a generar la EXE.

| Archivo / carpeta | Contenido |
|---|---|
| `Fotiqueta.py` | Archivo de inicio de la interfaz (pequeño; la interfaz está en los `gui_*.py`). |
| `gui_*.py` | La interfaz: estilo, cabecera y barra lateral, las páginas (Etiquetar fotos, Caras, Mascotas, Copias de seguridad, Limpiar carpeta, Técnica y sistema) y las ventanas Editor de etiquetas, Asignar caras, Asignar animales y Fotos problemáticas. |
| `Fotiqueta_kern.py` | El proceso propiamente dicho: procesamiento de las fotos y de una pasada. |
| `ft_*.py` | Los módulos del núcleo: ajustes, ExifTool, copias, registro de IA, bibliotecas, etiquetas, lugar, IA, comprobación de imagen, fotos problemáticas, ortografía, caras, mascotas, datos de carpeta, editor de etiquetas, acceso directo, números, idiomas. |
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

> Antes de compilar, cierre la `Fotiqueta.exe` en ejecución. El archivo por lotes compila fuera de OneDrive, porque si
> no OneDrive bloquea archivos, y sincroniza las carpetas `exiftool` y `modelle` de `dist` en vez de borrarlas y crearlas
> de nuevo (si no, OneDrive crea carpetas en conflicto). Si faltan los modelos en `dist\modelle`, la compilación se
> detiene con un aviso.

---
