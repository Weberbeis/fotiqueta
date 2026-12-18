# Fotiqueta – Palabras clave y bibliotecas

*Parte 09 del manual · volver al [índice](00_Uebersicht.md)*

## Subpestaña «Palabras clave»

En «Etiquetar fotos › Palabras clave» está todo lo que Fotiqueta hace **después** con las propuestas de la IA: cuántas
etiquetas, qué grafía, qué desaparece y qué queda protegido. Lo que la IA recibe antes (contexto, nombre de carpeta,
plantilla, categorías principales) está en [IA y contexto](10_KI.md).

| Marco | Ajuste | Efecto / recomendación |
|---|---|---|
| Número de etiquetas y ajuste | Mínimo / Deseadas / Máximo | Con menos etiquetas útiles que el número mínimo, Fotiqueta pregunta una vez más. Si sigue sin bastar, se escriben de todos modos; una foto que ya tiene etiquetas de IA no cambia. Ambos casos aparecen en las fotos problemáticas. Deseadas p. ej. «4-6»: menos = menos suposiciones. Lo que pasa del máximo se recorta. |
| | Ajustar singular/plural a las etiquetas existentes | «estanterías» pasa a ser su «estantería», solo para términos que ya usa y solo hacia la forma básica. Si una foto ya tiene «rocas», no se añade además «roca» (gana la grafía existente; aviso en el informe). Las reglas valen por idioma de las etiquetas (español «árboles» → «árbol», inglés «boxes» → «box», alemán «Lagerregale» → «Lagerregal»). También dentro de una misma pasada: si la IA escribe primero «puestos» y en una foto posterior «puesto», la foto posterior recibe también «puestos»; gana la forma usada primero. |
| | Omitir términos generales si hay uno más preciso | Nada de «vehículo» junto a «camión» ni «tubo» junto a «tubo de alcantarillado». Las etiquetas propias y de lugar nunca se quitan. |
| | Ocasión del nombre de carpeta como etiqueta para cada foto | Por defecto: activado. Si el nombre de la carpeta contiene una ocasión («boda», «cumpleaños», «confirmación» …), **cada** foto de la carpeta recibe esa etiqueta; si no, la IA solo la nombra en parte de las fotos y recurre a «excursión» o «fiesta». No cuenta para el número mínimo. |
| Comprobación | Comprobar la ortografía de las etiquetas nuevas (diccionario de Windows) | Por defecto: activado. Ver «Ortografía» más abajo. |
| | Omitir palabras que el diccionario no conoce | Por defecto: desactivado. Estricto: las palabras desconocidas desaparecen, también marcas y palabras raras pero correctas. Si no queda ninguna etiqueta de IA, la foto no cambia; si quedan menos que el número mínimo, eso solo vale para las fotos que ya tienen etiquetas de IA: las anteriores no se quitan sin sustituto. |
| | Permitir parentesco (madre, hermano, abuela …) como etiqueta | Por defecto: desactivado. La IA no puede ver el parentesco, solo lo adivina («madre y hermano» junto a un adolescente). Los nombres reales los da el reconocimiento facial. |
| | Quitar las palabras no deseadas también de las etiquetas existentes | Por defecto: desactivado. Si no, las palabras no deseadas solo valen para etiquetas de IA nuevas; activado = también desaparecen etiquetas existentes como «madre» (nunca nombres de personas o mascotas, nunca etiquetas protegidas). Con copia de seguridad. |
| | Aplicar los sinónimos propios también a las etiquetas existentes | Por defecto: desactivado. Activado = sus sinónimos **propios** (campo y `Sinonimos_propios.txt`, no la biblioteca integrada) cambian también etiquetas que ya están en la foto; p. ej. `atún = Atún` convierte un antiguo «atún» en «Atún», también en la jerarquía de etiquetas. Nunca en nombres de personas o mascotas. El registro muestra «(ajustadas: atún → Atún)». Con copia de seguridad. |
| Listas propias y bibliotecas | Etiquetas no deseadas (separadas por comas) | Además de la biblioteca: estas palabras nunca se escriben, tampoco como parte de una etiqueta de IA de varias palabras («niños confirmación» desaparece si «niños» no es deseada; «habitación infantil» se queda). Los nombres de pila de los nombres de carpeta conviene ponerlos aquí. **Pasar a la biblioteca** las escribe en `Etiquetas_no_deseadas.txt` y vacía el campo. |
| | Sinónimos propios (una línea por entrada: antiguo = nuevo) | Tienen prioridad sobre las bibliotecas y valen exactamente como están escritos, p. ej. `homag = HOMAG`. **Pasar a la biblioteca** los escribe en `Sinonimos_propios.txt` y vacía el campo; allí funcionan igual. |
| | Etiquetas protegidas (lista de protección activa) | Ver «Lista de protección» más abajo. **Pasar a la biblioteca** escribe las entradas en `Etiquetas_protegidas.txt`. |
| (línea de título de la tarjeta) | Bibliotecas: N archivos / Abrir bibliotecas | A la derecha del título «Listas propias y bibliotecas»: número de archivos (la «i» muestra las entradas por tipo) y la carpeta de las bibliotecas. |

> **Abrir archivo y Pasar a la biblioteca:** debajo de los tres campos «Etiquetas no deseadas», «Sinónimos propios» y
> «Etiquetas protegidas» hay dos botones. **Abrir archivo** abre en el editor de texto justo el archivo de biblioteca
> correspondiente del idioma de las etiquetas elegido (una línea por entrada; un «#» delante desactiva la línea).
> **Pasar a la biblioteca** escribe las entradas del campo en ese archivo y vacía el campo; antes se guardan
> automáticamente los ajustes y la biblioteca. Las entradas que la biblioteca leería de otra forma (p. ej. con «#» al
> principio o con una coma) se quedan en el campo; el mensaje las indica. Ambas cosas surten efecto a partir de la
> próxima pasada.

> **Por idioma de las etiquetas:** los campos **Etiquetas no deseadas**, **Sinónimos propios** y **Etiquetas
> protegidas** (aquí), así como **Reglas propias** y **Categorías principales** (en «IA y contexto»), existen una vez
> para cada idioma de las etiquetas. Si cambia el idioma de las etiquetas, los campos muestran las entradas de ese idioma;
> sus entradas del otro idioma se conservan y vuelven al cambiar de nuevo.

Integrado y no desactivable: las palabras de la propia petición (en cada idioma de las etiquetas, las correspondientes) y
«persona»/«personas» nunca se convierten en etiqueta. Un guion bajo en una etiqueta de IA siempre se convierte en espacio
(«Mando_a_distancia» → «Mando a distancia»).

> **Consejo: un término general en vez de una palabra inventada.** Si la IA escribe p. ej. «pezacuático» en vez de
> «pez», ayuda un sinónimo propio `pezacuático = pez`. Las palabras pegadas como «BásculaDigital» se pueden tratar igual,
> como sinónimo (`BásculaDigital = báscula`) o como etiqueta no deseada.

### Lista de protección

Hay etiquetas que la IA nunca puede ver: la ocasión («fiesta de empresa», «viaje de trabajo»), la asociación, un
proyecto. Para que no desaparezcan, añádalas a la **lista de protección**. Mientras **«Lista de protección activa»** esté
marcada, estas etiquetas se quedan siempre que las etiquetas existentes pudieran desaparecer: con «Reemplazar TODAS las
etiquetas existentes», con «Reemplazar etiquetas de IA anteriores» y con «Quitar las palabras no deseadas también de las
etiquetas existentes».

- Una etiqueta por línea, en el campo o en `Etiquetas_protegidas.txt`. **`Asociaciones/*`** protege una rama entera de la
  jerarquía de etiquetas (p. ej. «Asociaciones/Bomberos»). También las etiquetas fijas por carpeta que se han sacado de
  los datos se quedan si están en la lista de protección.
- En el **editor de etiquetas**, un clic derecho sobre una etiqueta la protege al momento («Proteger etiqueta» / «Quitar
  protección», [Editor de etiquetas](06_Tag_Editor.md)).
- La línea de inicio de una pasada indica el número de etiquetas protegidas; el registro muestra «protegida: …».
- Casilla desactivada = comportamiento sin lista de protección; las entradas se conservan.

### Ortografía

Las etiquetas de IA nuevas se comprueban con el diccionario de Windows **en el idioma de las etiquetas** (alemán, inglés
o español). Para inglés y español, el idioma debe estar instalado en Windows; si no, Fotiqueta lo avisa una vez por pasada
y sigue etiquetando sin comprobación ([Puesta en marcha](01_Installation.md)). Los términos que Fotiqueta ya conoce (sus
etiquetas, sinónimos, marcas, categorías principales, `Palabras_conocidas.txt`) no se comprueban.

1. **Los errores inequívocos se corrigen sin avisar**, p. ej. en alemán «Getränkbecher» → «Getränkebecher», si la
   descripción de la IA contiene la palabra bien escrita (como palabra completa, no solo como parte de otra más larga), o
   un error de una palabra del nombre de la carpeta. Si la palabra errónea está también en la descripción, se corrige
   allí igualmente.
2. **Las palabras desconocidas solo se avisan** y se escriben igualmente (mientras «Omitir palabras …» esté desactivado).
   Desconocida no significa incorrecta: ningún diccionario conoce marcas, nombres y compuestos nuevos. El aviso es una
   invitación a revisar, no un error: el informe dice «Palabra desconocida: …» y al final de la pasada hay una línea
   «Ortografía: …».
3. **Usted decide palabra por palabra:** si es correcta (una marca, un término técnico), añádala a
   `Palabras_conocidas.txt` y no volverá a avisarse. Si no tiene sentido, añádala como etiqueta no deseada (si hace
   falta, con «Quitar las palabras no deseadas también de las etiquetas existentes»). Si lo quiere estricto, active
   «Omitir palabras que el diccionario no conoce», aunque entonces también desaparecen las marcas.

**Las abreviaturas** de dos a cuatro mayúsculas se escriben en la etiqueta tal como aparecen en la descripción de la IA
(«IPTV» en lugar de «Iptv»), solo si el diccionario no conoce la palabra. Los rótulos entre comillas no cuentan y las
etiquetas ya escritas se quedan como están.

**Solo en inglés y español:** Fotiqueta separa en palabras sueltas los términos escritos juntos si el diccionario propone
la separación y conoce cada parte («Cardboardboxes» → «Cardboard boxes»). Las marcas como «iPhone» se quedan como están.
En estos idiomas, la IA recibe además la regla de escribir los términos de varias palabras con espacios. En alemán, los
compuestos («Kaffeetisch») se quedan juntos, como es natural.

## Bibliotecas

Carpeta: `%APPDATA%\Fotiqueta\Bibliotheken`, con **una subcarpeta por idioma de las etiquetas** (`de`, `en`, `es`); solo
vale la carpeta del idioma elegido. Lo más fácil es abrirla con **Abrir bibliotecas** (en «Palabras clave», «IA y
contexto» o «Técnica y sistema»). Los nombres de archivo están en el idioma correspondiente:

| Contenido | Alemán (`de`) | Inglés (`en`) | Español (`es`) | Formato |
|---|---|---|---|---|
| Sinónimos: plural, palabras de otros idiomas, mismo significado → un término | `Synonyme.txt` | `Synonyms.txt` | `Sinonimos.txt` | `antiguo = nuevo` |
| Marcas con su grafía oficial | `Marken.txt` | `Brands.txt` | `Marcas.txt` | `antiguo = nuevo` |
| Palabras de relleno sin valor de búsqueda | `Unerwuenschte_Tags.txt` | `Unwanted_Tags.txt` | `Etiquetas_no_deseadas.txt` | una palabra por línea |
| Reglas para la IA; orden = numeración en la petición | `KI_Regeln.txt` | `AI_Rules.txt` | `Reglas_IA.txt` | una regla por línea |
| Sus sinónimos propios: valen **exactamente como están escritos** (también mayúsculas/minúsculas) y tienen prioridad sobre todas las demás bibliotecas; empieza vacía, Fotiqueta nunca añade nada aquí | `Eigene_Synonyme.txt` | `Custom_Synonyms.txt` | `Sinonimos_propios.txt` | `antiguo = nuevo` |
| Palabras que la corrección ortográfica siempre considera correctas (nombres, términos técnicos, regionalismos, marcas); empieza vacía | `Bekannte_Woerter.txt` | `Known_Words.txt` | `Palabras_conocidas.txt` | una palabra por línea |
| La lista de protección; empieza vacía | `Geschuetzte_Tags.txt` | `Protected_Tags.txt` | `Etiquetas_protegidas.txt` | una etiqueta por línea, ramas como `Rama/*` |

Las bibliotecas integradas contienen por idioma unas 600 marcas con su grafía oficial («Stihl», «Škoda», «De'Longhi») y
sinónimos (unos 400 en alemán, unos 150–190 en inglés y español), además de unas 50 palabras de relleno sin valor de
búsqueda cada una («primer plano», «idílico»). Los sinónimos de biblioteca tienen prioridad sobre las grafías de su
colección: si quiere p. ej. «palmeras» en vez de «palmera», desactive la entrada o añada un sinónimo propio.

- **Editables con cualquier editor de texto, incluso durante una pasada.** Los cambios se aplican a partir de la siguiente
  pasada.
- **Desactivar:** ponga un `#` delante de la línea (no la borre); así las actualizaciones no vuelven a añadir la entrada.
- **Las actualizaciones** de versiones nuevas solo añaden las entradas que faltan; sus cambios se quedan.
- **Más archivos:** basta con añadirlos a la carpeta del idioma, p. ej. una lista de sinónimos de otra persona. Fotiqueta
  reconoce el tipo por el principio del nombre en el idioma correspondiente; en la carpeta `es`:
  `Etiquetas_no_deseadas…` = palabras no deseadas, `Reglas_IA…` = reglas, `Palabras_conocidas…` = palabras conocidas,
  `Etiquetas_protegidas…` = etiquetas protegidas, `Sinonimos_propios…` = sinónimos propios, todos los demás = sinónimos
  (p. ej. `Etiquetas_no_deseadas_Pesca.txt`). En `de`, igualmente `Unerwuenscht…`, `KI_Regeln…`, `Bekannt…`,
  `Geschuetzt…`, `Eigene…`; en `en`, `Unwanted…`, `AI_Rules…`, `Known…`, `Protected…`, `Custom…`.
- **Prioridad:** sus propias entradas en la interfaz y en `Sinonimos_propios.txt` tienen prioridad sobre las bibliotecas.
- **Solo etiquetas de IA nuevas:** los sinónimos y las palabras no deseadas actúan sobre etiquetas de IA nuevas. Para las
  etiquetas existentes hay casillas propias en «Comprobación».
- **Traslado:** «Exportar todo» en «Técnica y sistema» se lleva todas las bibliotecas de todos los idiomas
  ([Puesta en marcha](01_Installation.md)).

---
