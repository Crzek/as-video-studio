# Proposal

## Why

La tanda de imágenes de un vídeo es lo que más cuesta del Estudio (unas 126 imágenes y unos 4,4 $ en un vídeo de cuatro minutos). Hoy se piden siempre de una en una a la API de OpenAI y se pagan a precio completo. OpenAI tiene una Batch API que acepta las mismas llamadas de imagen (`/v1/images/edits` y `/v1/images/generations`) con un 50 % de descuento, a cambio de devolver los resultados en un plazo de hasta 24 horas. Para un vídeo que no corre prisa, poder lanzarlo «para mañana» casi reduce el gasto a la mitad.

## What Changes

- El botón de la tanda de imágenes de un vídeo («Generar imágenes» / «Poner al día las imágenes») ofrece dos formas de lanzarla:
  - **Generar ahora**: directo, igual que hoy.
  - **Generar para mañana**: por la Batch API de OpenAI, más barato, con resultados en horas.
  Cada opción enseña su coste previsto antes de lanzarla.
- El modo por Batch respeta la continuidad entre planos. Como cada plano se apoya en el anterior de su mismo sitio, se envía **por oleadas**: primero el primer plano de cada sitio, luego el segundo, y así hasta el final.
- Un plano sale igual se pida directo o por Batch: mismo prompt, mismas referencias, misma firma. El modo no se guarda en los params del proyecto y cambiar de modo no deja nada obsoleto.
- Una tanda por Batch sobrevive a un reinicio del servicio: lo que ya se envió o se pagó no se pierde.
- Mientras un vídeo espera su Batch, sus imágenes quedan bloqueadas (ni otra tanda ni regenerar con nota), pero **los demás vídeos pueden generar** con normalidad.
- «Parar» cancela el Batch en OpenAI. Lo que ya ha vuelto se queda hecho.
- El gasto de cada imagen por Batch se apunta con su precio real, con el descuento.
- Lo que no cambia: regenerar un plano con nota, crear o rehacer un estilo y cualquier otra imagen suelta siguen siempre en directo. No hay ninguna opción nueva en esas pantallas.

## Capabilities

### New Capabilities
- `image-generation`: cómo se piden las imágenes de los planos de un vídeo a OpenAI: el modo directo y el modo por Batch, la continuidad entre planos, el seguimiento, la cancelación y el registro del gasto.

### Modified Capabilities

Ninguna.

## Impact

- `motores/imagen_openai/imagen.py`: preparar las peticiones de una oleada en JSONL (adjuntos en base64), crear, consultar, cancelar y recoger un batch, y el precio con descuento.
- `pasos/p6_assets.py`: en modo Batch, las cadenas por sitio se cortan en el primer plano que aún no existe y ese plano entra en la oleada. Los resultados se guardan en la misma caché por firma que ya usa `_producir_imagen`.
- `app.py`: `POST /api/proyectos/{pid}/generar` acepta el modo de envío para la tanda `video`. Hace falta un seguidor de batches que sobreviva a un reinicio, el bloqueo de las imágenes del vídeo mientras espera, y el coste previsto de los dos modos.
- `nucleo/coste.py`: anotar el gasto de las imágenes por Batch con su importe real.
- `web/app.js` y `web/estilo.css`: los dos botones con su coste y la barra «Oleada N de M — esperando a OpenAI».
- Dependencia externa: la Batch API de OpenAI. Antes de construir nada hay que confirmar con una prueba real pequeña el descuento sobre las imágenes y sobre sus tokens de entrada, y que un batch de `images/edits` con adjuntos en base64 se acepta.
- No afecta a las firmas de ningún proyecto existente.
