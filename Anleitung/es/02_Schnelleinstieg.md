# Fotiqueta – Inicio rápido

*Parte 02 del manual · Versión: V26.12.08 · volver al [índice](00_Uebersicht.md)*

**El primer inicio en diez pasos, sin todos los detalles. Encontrará más en las partes enlazadas.**

> **Todo se ejecuta localmente en su ordenador.** Ninguna foto sale del PC. Única excepción: si la búsqueda de lugar está
> activada, las coordenadas GPS (no las fotos) van a OpenStreetMap.

## 1. Preparar el servidor de IA

Instale **LM Studio** (lmstudio.ai) u **Ollama** (ollama.com) y cargue un **modelo de visión** (recomendación:
*qwen3-vl-8b-nsfw-caption-v4.5*; para fotos con mucho texto, *vision-deepresearch-8b*). En LM Studio, **active el
servidor** en la API para modelos locales; Ollama funciona solo tras instalarlo (selecciónelo en Fotiqueta en «Técnica
y sistema»). Basta con un modelo de 8B: los más grandes son mucho más lentos y no mejores.
*Más: [Puesta en marcha](01_Installation.md), [IA y contexto, modelos, técnica](10_KI.md).*

## 2. Iniciar Fotiqueta

Inicie `Fotiqueta.exe`. El primer inicio pregunta por el **idioma** (Deutsch, English, Español); las etiquetas y
descripciones también vendrán en ese idioma. Puede cambiarlo en «Etiquetar fotos», a la derecha en la fila de pestañas
(«Idioma de las etiquetas»). Si lo desea, el primer inicio crea un acceso directo en el escritorio. Arriba elija la
**carpeta de imágenes** y el **modelo de IA** y pulse **Comprobar**: el indicador del servidor de IA a su lado («LM
Studio» u «Ollama») debe estar en verde.
*Más: [Puesta en marcha](01_Installation.md), [Interfaz](03_Oberflaeche.md).*

## 3. Comprobar la copia de seguridad

Fotiqueta hace **siempre** una copia antes de cambiar una foto: cualquier pasada se puede deshacer. La carpeta de copias
predeterminada es `Fotiqueta_Sicherung` en su carpeta de usuario (fuera de OneDrive); se cambia en **Técnica y sistema
› Rutas**.
*Más: [Copias de seguridad y deshacer](11_Sicherungen.md).*

## 4. Limpiar la carpeta

Página **«Limpiar carpeta»**, paso 1: **Crear plan**, revisarlo brevemente, **Ejecutar plan**. Así se ordenan nombres
como `IMG_1234 (1).jpg`, mejor **antes** del primer etiquetado. El paso 3 ordena, si lo desea, las fotos sueltas en
`AAAA\MM`.
*Más: [Limpiar carpeta](12_Ordner_bereinigen.md).*

## 5. Dar buenas pistas

Lo que la IA no puede ver, lo indica usted: con **Etiquetas fijas y lugar …** por carpeta, la ocasión, la especie animal
o el lugar para fotos sin GPS; en el **editor de etiquetas**, fotos sueltas. Estas etiquetas quedan seguras en la foto y
van a la IA como pista; también ayuda un nombre de carpeta significativo como «Siluro Danubio» (en la prueba, la especie
de pez equivocada «carpa» bajó así de 27 a 7 fotos).
*Más: [Editor de etiquetas](06_Tag_Editor.md).*

## 6. Probar primero

Elija una carpeta pequeña (o una copia) y use el **Modo comparación** en la página **«Etiquetar fotos»**: no cambia
nada, el resultado está en el informe (**Abrir informe** o **Abrir comparación**). En el primer inicio también está activada la **pasada de
prueba**: Fotiqueta se detiene tras 3 fotos procesadas (en modo comparación: 3 analizadas).
*Más: [Etiquetar fotos](04_Fotos_taggen.md).*

## 7. Etiquetar de verdad

Elija **Pasada normal**, desactive la pasada de prueba y pulse **▶ Iniciar**. La pregunta de confirmación vuelve a
indicar todo lo que se va a escribir.
*Más: [Etiquetar fotos](04_Fotos_taggen.md).*

## 8. Ver el resultado

Al final aparece un resumen. En **Fotos problemáticas** verá las fotos movidas o llamativas por otro motivo; en el
**editor de etiquetas** corrige etiquetas sueltas. Si usa un gestor de fotos, vuelva a leer allí los metadatos después.
*Más: [Fotos problemáticas](07_Problemfotos.md), [Su gestor de fotos](13_digiKam.md),
[Revisar resultados y solución de problemas](14_Hilfe.md).*

## 9. Caras y mascotas (opcional)

Página **«Caras»**: indique la **biblioteca de fotos** (carpeta superior con caras ya nombradas) y luego los tres pasos
**Aprender nombres** (la primera vez, unos 20 minutos), **Buscar caras** y **Asignar caras**. Página **«Mascotas»**:
**Buscar animales** y después, en **Asignar animales**, nombre una vez un grupo de animales parecidos; a partir de ahí
llegan sugerencias. **Escribir en las fotos** escribe los nombres confirmados, siempre con copia de seguridad.
*Más: [Caras y mascotas](05_Gesichter.md).*

## 10. Si algo no encaja

Página **«Copias de seguridad»**: seleccione la pasada y pulse **Deshacer pasadas seleccionadas**; las fotos y el
registro de IA vuelven a estar como antes.
*Más: [Copias de seguridad y deshacer](11_Sicherungen.md), [Revisar resultados y solución de problemas](14_Hilfe.md).*
