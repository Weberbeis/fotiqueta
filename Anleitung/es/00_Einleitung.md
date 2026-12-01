# Fotiqueta – Introducción

*Parte 00 del manual · Versión: V26.12.01 · volver al [índice](00_Uebersicht.md) · seguir con el [Inicio rápido](02_Schnelleinstieg.md)*

## Para qué sirve Fotiqueta

Una gran colección de fotos vale lo que vale su búsqueda. Quien tiene miles de imágenes solo encuentra rápido «el perro
en la playa» si las fotos están **etiquetadas**, es decir, si llevan palabras clave adecuadas (etiquetas) y una breve
descripción. Hacerlo a mano con muchas imágenes es casi imposible.

Fotiqueta lo hace automáticamente: un **modelo de IA capaz de entender imágenes** mira cada foto y propone palabras
clave y una breve descripción. Fotiqueta revisa y limpia estas propuestas y las escribe **directamente en el archivo de
imagen** (campos estándar XMP e IPTC). Así las etiquetas se ven en cualquier gestor de fotos (p. ej. digiKam o
Lightroom), en la búsqueda de Windows y en muchos visores de imágenes, y se conservan al copiar.

Además del etiquetado, Fotiqueta cubre el resto del trabajo con una colección de fotos: el **reconocimiento facial**
aprende de caras ya nombradas y propone las mismas personas en fotos nuevas; del mismo modo, Fotiqueta reconoce **a sus
perros y gatos**. El **editor de etiquetas** cambia a mano las etiquetas y el lugar de muchas fotos a la vez; con
**etiquetas fijas y lugar por carpeta** usted indica a una carpeta la ocasión, la especie animal o el lugar de la toma.
La ventana **«Fotos problemáticas»** reúne las tomas movidas, negras o llamativas por otro motivo, **«Limpiar carpeta»**
ordena nombres como `IMG_1234 (1).jpg` y clasifica por año/mes, y en **«Copias de seguridad»** se puede deshacer
cualquier pasada.

**Tres idiomas:** Fotiqueta habla **alemán, inglés y español**. En el primer inicio pregunta por el idioma del programa
(interfaz y mensajes). Por separado se elige el **idioma de las etiquetas**: en él escribe la IA las etiquetas y
descripciones, y de él dependen los nombres de lugar, la corrección ortográfica y las bibliotecas. Así se puede, por
ejemplo, usar la interfaz en español y etiquetar en alemán ([IA y contexto](10_KI.md), «Idioma de las etiquetas»).

> **También se puede usar sin IA local, con limitaciones.** Si (todavía) no tiene un modelo de IA en el ordenador,
> ponga el servidor de IA en **«Sin IA»** en «Técnica y sistema». Entonces solo falta el etiquetado automático. Siguen
> funcionando: reconocer y nombrar caras, reconocer mascotas, el editor de etiquetas, las etiquetas fijas y el lugar por
> carpeta, limpiar carpeta, las copias de seguridad y el inventario («Solo analizar»). El reconocimiento de caras y de
> animales trae sus propios modelos pequeños y no necesita servidor de IA ([IA y contexto](10_KI.md)).

### Qué hace exactamente

| Paso | Qué ocurre |
|---|---|
| 1 Inventario | Se leen todas las fotos (JPG, PNG, WebP) de la carpeta elegida y de todas sus subcarpetas, con las etiquetas, la descripción, las personas, la hora de la toma y la posición GPS existentes. |
| 2 Análisis de IA | Una copia reducida de cada foto va al modelo de IA de su ordenador. Se envían también la hora de la toma (para el momento del día), sus etiquetas existentes y el nombre de la carpeta (para que la IA complete en vez de adivinar). |
| 3 Limpieza | Se eliminan las palabras de relleno, se unifican los términos («perros» → «perro»), las marcas reciben su grafía oficial, se omiten los términos generales junto a otros más precisos («vehículo» junto a «camión»), el singular/plural y la grafía se ajustan a sus propias etiquetas y se avisa de las palabras desconocidas. |
| 4 Lugar | Si la foto tiene datos GPS, se determinan el lugar, la región y el país y se añaden como etiquetas (opcional, OpenStreetMap). Las fotos sin GPS pueden recibir el lugar de los datos fijos de la carpeta. |
| 5 Copiar y escribir | Antes de escribir se guarda el estado anterior de la foto, siempre y por pasada. Después se escriben las etiquetas, la descripción y los campos de lugar. La fecha de modificación del archivo se conserva. |
| 6 Recordar e informar | Un registro recuerda qué etiquetas vienen de la IA y de qué modelo, para poder reemplazarlas de forma precisa más adelante. Al final se crea un informe como archivo CSV. |
| 7 Caras y mascotas (opcional) | Después de etiquetar se buscan las caras y las mascotas de las fotos procesadas. Los nombres solo pasan a las fotos cuando usted los confirma y escribe en «Asignar caras» o «Asignar animales» ([Caras y mascotas](05_Gesichter.md)). |

### Qué queda protegido

| Se conserva | Se añade o reemplaza |
|---|---|
| sus propias etiquetas, también de otros programas de fotos (excepciones a la derecha) | nuevas etiquetas de IA y nombres de lugar |
| los nombres de personas y mascotas: solo cambian si usted lo confirma en «Asignar caras» o «Asignar animales» | una descripción donde todavía no la hay |
| sus propias descripciones | si lo desea: una descripción escrita antes por Fotiqueta |
| las etiquetas protegidas (lista de protección), también al reemplazar | en una pasada repetida: solo las etiquetas puestas antes por la IA |
| el contenido y la calidad de la imagen | solo a petición expresa suya también sus etiquetas: «Reemplazar TODAS las etiquetas existentes», «Quitar las palabras no deseadas también de las etiquetas existentes», cambios en el editor de etiquetas |
| la fecha de modificación del archivo | etiquetas fijas por carpeta escritas por una pasada: la siguiente pasada las quita en cuanto ya no figuran en los datos |

---
