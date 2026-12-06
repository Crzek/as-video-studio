# Design

## Context

Cómo funciona hoy:

- `motores/imagen_openai/imagen.py:generar()` hace una petición síncrona por imagen (`/v1/images/edits` con multipart, o `/v1/images/generations` si no hay adjuntos). Lleva un freno compartido por cuenta para los 429 de *input-images per minute*.
- `pasos/p6_assets.py:_generar_escenas` agrupa los planos por sitio. Cada sitio es una cadena en fila, porque `continuidad_de` adjunta al plano N el anterior de su mismo sitio, y las cadenas corren en paralelo.
- `_producir_imagen` calcula la firma de la imagen (prompt, calidad, tamaño y huellas de las referencias) y busca primero en la caché `banco_imagenes/<firma>.png`. Solo si no la encuentra llama al motor.
- Los trabajos viven en memoria (`app._INDICE_TRABAJOS`) y se pierden al reiniciar el servicio.
- `POST /api/proyectos/{pid}/generar` lanza la tanda `video` dentro de `_cerrojo_de_cadena`, con el modo `pendientes` o `todo`.

Motivación: ver `proposal.md`. Requisitos: ver `specs/image-generation/spec.md`.

## Goals / Non-Goals

**Goals:**
- Que el modo por Batch reutilice todo lo que ya decide qué plano se pide y con qué: el plan, los prompts, las referencias, la firma y la caché. Solo cambia el transporte.
- Que una tanda por Batch se pueda dejar sola durante horas, con reinicios incluidos, sin perder dinero.

**Non-Goals:**
- Batch para cualquier imagen que no sea la tanda `video` (estilos, láminas, notas).
- Elegir el modo desde Configuración o guardarlo por proyecto.
- Programar una hora de lanzamiento. «Para mañana» solo significa que se lanza ya y llega cuando OpenAI la devuelva.
- Cambiar la regla de continuidad para que quepa en menos oleadas.

## Decisions

### 1. Las oleadas salen de la caché, no de un planificador nuevo

En modo Batch, `_producir_imagen` no llama a la API. Cuando un plano no está en la caché, lo **apunta como petición pendiente** de la oleada y lanza una señal propia (`PlanoEnBatch`). La cadena de ese sitio se para ahí, porque el plano siguiente necesitaría esa imagen como referencia de continuidad. Cuando todas las cadenas se han parado, las peticiones apuntadas forman la oleada.

Al volver la oleada, cada imagen se escribe en `banco_imagenes/<firma>.png`. La pasada siguiente de `_generar_escenas` es idéntica a la de hoy: los planos ya recibidos salen de la caché (`origen: "cache"`, sin coste), cada cadena avanza un plano y se para en el siguiente que falta. Esa es la oleada N+1.

- **Por qué**: el orden de las oleadas lo da el mismo código que hoy decide la continuidad, y la firma no puede divergir entre modos porque se calcula en el mismo sitio. Lo pide el requisito «El modo no cambia la imagen ni su firma».
- **Alternativa descartada**: calcular de antemano el grafo de dependencias y todas las oleadas. Duplicaría la lógica de `continuidad_de`, y las referencias de la oleada N+1 no se pueden calcular hasta que existan las imágenes de la N.

### 2. El modo viaja en la petición, no en los params

`POST /generar` acepta `envio: "directo" | "batch"`, solo para la tanda `video`, y lo pasa al paso como parámetro de ejecución, fuera de `params`. No entra en ninguna firma ni se guarda en `estado.json` como param (regla 1 del CLAUDE.md).

### 3. El batch se persiste en el proyecto

El estado de una tanda por Batch se guarda en `pasos/assets/_batch.json` dentro del proyecto: id del batch en OpenAI, cuenta usada, oleada actual y número previsto, peticiones enviadas (`custom_id` → plano, firma, destino), reintentos por plano, y si se ha pedido parar. Se escribe **antes** de crear el batch en OpenAI y se actualiza en cuanto OpenAI devuelve el id.

El seguidor es el propio trabajo de la tanda, que espera entre oleadas: así el 409, la barra y «Parar» valen sin nada más. Al arrancar el servicio, los `_batch.json` en marcha relanzan su tanda.

- **Por qué en el proyecto y no en el almacén global**: el batch pertenece a un vídeo, y así copiar un proyecto lo lleva consigo.
- **Por qué no dentro de `estado.json`**: es estado de transporte, no de la firma, y `_guardar` no debe crecer.
- **Hueco de crear el batch y caerse antes de guardar el id**: al arrancar, un `_batch.json` sin id con fecha reciente se compara con `GET /v1/batches` (metadata con el id del proyecto y la oleada) antes de reenviar.

### 4. El JSONL lleva los adjuntos en base64

Cada línea es un `POST /v1/images/edits` con el array `images` de data URLs en base64. No se usan file IDs, porque en agosto de 2026 se informó de 401 al usarlos con `gpt-image-2`. Si el fichero pasa del límite de tamaño de la Batch API, la oleada se parte en varios batches y se siguen como uno. Las peticiones sin adjuntos van a `/v1/images/generations`, en su propio batch: un batch declara un solo endpoint.

### 5. Cerrojo: el vídeo sí, el estudio no

Mientras exista un `_batch.json` sin terminar, `_trabajo_de_cadena` cuenta el vídeo como «generándose» (409 en otra tanda de imágenes) y la cola de notas (`soltarCola`) se niega con ese motivo. Las tandas de otros vídeos no esperan: la regla de «una tanda de imágenes a la vez» existe por los límites por minuto y el registro del gasto, y el batch tiene su propia cola en OpenAI y apunta su gasto al recoger.

### 6. Precio y registro

`imagen.py` tiene un `DESCUENTO_BATCH` (la página de precios de OpenAI, consultada el 2026-12-06, da para `gpt-image-2` exactamente la mitad en entrada de imagen, entrada de texto y salida; falta confirmarlo con la factura en la tarea 1), y el coste previsto de la tanda `video` (`app._coste_previsto`) se calcula para los dos modos. Cada imagen recogida se apunta con `coste.anotar(..., detalle={"envio": "batch", "batch_id": ...})` y el importe calculado con los tokens reales que trae la respuesta.

### 7. Reintentos

Una línea con error vuelve a la oleada siguiente. Si el error es el filtro de seguridad, la reintenta con `prompt_seguro`, igual que el modo directo. Un segundo fallo del mismo plano lo marca como fallido: su cadena no sigue y la tanda acaba con un aviso que nombra el plano.

## Risks / Trade-offs

- [Un vídeo con un sitio muy largo necesita muchas oleadas y puede tardar días] → La pantalla enseña «Oleada N de M» desde el principio. Si molesta en la práctica, la palanca es la regla de continuidad, que queda fuera de este cambio.
- [El descuento no se aplica a los tokens de entrada de las referencias, que son el 87 % del gasto] → La tarea 1 lo mide antes de construir nada. Si el ahorro real es pequeño, se para el cambio.
- [OpenAI deja el batch en `expired` a las 24 h] → Las líneas sin resultado vuelven a la oleada siguiente como un reintento.
- [Dos procesos sobre el mismo proyecto] → No se cubre: el Estudio corre en un solo proceso, y dentro de él el cerrojo de cadena ya impide dos tandas.
- [Cambiar el guion o el estilo mientras espera el batch] → Las imágenes que lleguen se guardan por la firma con la que se pidieron. Si el plan ya no las pide, no se usan y la pasada siguiente envía las nuevas.

- [OpenAI marca `gpt-image-2` como *Deprecated*] → No lo causa este cambio y la Batch API lo admite. Cambiar de modelo movería las firmas de todos los proyectos y va aparte.

## Migration Plan

No hay migración de datos: ningún proyecto tiene `_batch.json` y ninguna firma cambia. Para quitarlo basta con no ofrecer el botón de Batch. Una tanda en curso se puede parar, y lo que ya llegó está en la caché como cualquier imagen.

## Open Questions

- Cada cuánto consultar el batch (¿2 o 5 minutos?). No cambia nada del diseño. Se fija al implementar el seguidor.
