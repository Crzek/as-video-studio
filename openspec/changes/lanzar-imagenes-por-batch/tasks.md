# Tasks

## 1. Confirmar la Batch API con una prueba real pequeña

- [ ] 1.1 Escribir `herramientas/probar_batch_imagen.py`, que envía dos peticiones (un batch por endpoint): un `images/edits` con dos adjuntos en base64 a calidad low, y un `images/generations`. Debe esperar al resultado y escribir los PNG y el `usage` de cada línea. Verificar que los dos batches terminan en `completed` y que los dos PNG se abren.
- [ ] 1.2 Comparar el `usage` y la factura de esas dos líneas con la misma petición en directo, y anotar en `design.md` (decisión 6) el descuento real sobre la imagen y sobre los tokens de entrada. Verificar que el número queda escrito. Si el ahorro sobre el total es menor del 30 %, parar el cambio y avisar.

## 2. El motor sabe hablar con la Batch API

- [x] 2.1 Añadir en `motores/imagen_openai/imagen.py` la función que convierte una lista de peticiones (prompt, referencias, calidad, tamaño, `custom_id`) en líneas JSONL con adjuntos en base64, y la parte en varios ficheros si pasa del límite. Verificar con una prueba sin red: el número de líneas, el endpoint de cada una y el corte por tamaño.
- [ ] 2.2 Añadir crear, consultar, cancelar y recoger un batch (subida del fichero, `POST /v1/batches` con metadata del proyecto y la oleada, `GET`, `cancel` y descarga de resultados y errores), usando la cuenta elegida por `_cuentas()`. Verificar con una prueba con la API doblada: cada estado (`in_progress`, `completed`, `expired`, `cancelled`) y una línea con error.
- [ ] 2.3 Añadir `DESCUENTO_BATCH` con el valor de la tarea 1.2 y el cálculo del importe de una línea a partir de su `usage`. Verificar con una prueba que compara con el importe en directo de la misma `usage`.

## 3. Las oleadas en `p6_assets`

- [ ] 3.1 En `_producir_imagen`, con envío batch y sin la imagen en la caché, apuntar la petición en la oleada y lanzar `PlanoEnBatch`. La firma se calcula exactamente igual que hoy. Verificar en `pasos/prueba_pasos_visuales.py` que un mismo plano da la misma firma en los dos modos.
- [x] 3.2 En `_generar_escenas`, que `PlanoEnBatch` pare solo la cadena de ese sitio y que, cuando todas se han parado, la ejecución devuelva la oleada en vez de un error. Verificar con un plan doblado de tres sitios (4, 2 y 3 planos) que salen cuatro oleadas con 3, 3, 2 y 1 planos.
- [x] 3.3 Al recoger una oleada, escribir cada PNG en `banco_imagenes/<firma>.png`. Comprobar que la pasada siguiente los toma de la caché sin coste y avanza un plano por sitio. Verificar con la misma prueba doblada que la segunda pasada no repide los planos de la primera.
- [x] 3.4 Reintentos: una línea con error vuelve a la oleada siguiente, con `prompt_seguro` si fue el filtro de seguridad, y un segundo fallo marca el plano como fallido y para su cadena. Verificar con la prueba doblada que la tanda acaba con un aviso que nombra el plano.

## 4. Persistencia, seguidor y cerrojo en `app.py`

- [ ] 4.1 Guardar el estado de la tanda en `pasos/assets/_batch.json` del proyecto (antes de crear el batch y después con su id), con un cerrojo de fichero. Verificar en `prueba_api.py` que el fichero refleja cada oleada y que `estado.json` no crece.
- [ ] 4.2 Escribir el seguidor por proyecto: consulta, recoge, apunta el gasto, lanza la pasada siguiente y termina cuando no queda nada. Al arrancar el servicio, retomar los `_batch.json` sin terminar y reconciliar con `GET /v1/batches` los que no tengan id. Verificar con una prueba que «reinicia» a mitad de oleada y comprueba que no se crea un segundo batch.
- [ ] 4.3 `POST /api/proyectos/{pid}/generar` acepta `envio` (`directo` o `batch`) solo en la tanda `video`: 400 en cualquier otra y 400 con un valor desconocido. No se guarda en params. Verificar en `prueba_api.py` los dos 400 y que las firmas de `assets` no cambian tras lanzar en los dos modos.
- [ ] 4.4 Mientras haya un `_batch.json` sin terminar, `_trabajo_de_cadena` y la ruta de regenerar un plano responden 409 con el motivo «esperando a OpenAI». Otro proyecto puede lanzar su tanda. Verificar en `prueba_api.py` los dos 409 y la tanda del otro proyecto.
- [x] 4.5 Hacer que «Parar» cancele el batch en OpenAI, marque el `_batch.json` como parado y no envíe más oleadas. Verificar con la API doblada que se llama a `cancel` y que relanzar solo pide los planos que faltan.
- [ ] 4.6 `_coste_previsto` devuelve el coste de la tanda `video` en los dos modos. Verificar en `prueba_api.py` que el de Batch es el directo por el factor de la tarea 1.2.
- [ ] 4.7 Apuntar en `coste_global.jsonl` cada imagen recogida con `detalle.envio = "batch"` y su importe real. Verificar en `prueba_coste_capturas.py` (o una prueba nueva) diez apuntes para una oleada de diez imágenes. Las suites redirigen `ESTUDIO_SECRETOS` y el registro de gasto.

## 5. La pantalla

- [ ] 5.1 En `web/app.js`, cambiar el botón «Generar imágenes / Poner al día las imágenes» por dos: «Generar ahora» y «Generar para mañana», cada uno con su coste previsto, y que el segundo mande `envio: "batch"`. Los estilos nuevos van en `web/estilo.css`, sin `style=""`. Verificar con `python herramientas/alcanzables_js.py` y `sin_llamar_js.py`: todo está vivo y no hay nombres duplicados.
- [ ] 5.2 Mientras haya un batch, la barra de la tanda dice «Oleada N de M — esperando a OpenAI» con las imágenes ya llegadas, y la cola de notas se niega con ese motivo. Verificar en el navegador con un batch doblado, también recargando la página.
- [ ] 5.3 Comprobar que regenerar con nota y crear un estilo no enseñan la elección de modo. Verificar en el navegador.
- [x] 5.4 Añadir al `CLAUDE.md` y al `README.md` lo que no se deduce del código: que las oleadas salen de la caché, dónde vive `_batch.json`, que el modo no entra en la firma y que un batch no bloquea a otros vídeos. Verificar que las rutas citadas existen.

## 6. Integración

- [ ] 6.1 Probar de punta a punta en el estudio un vídeo corto por Batch: lanzar, reiniciar el servicio a mitad, volver a abrirlo, ver las oleadas terminar y comprobar que el gasto apuntado cuadra con el previsto. Verificar que ningún paso queda obsoleto después.
- [ ] 6.2 Pasar `powershell -NoProfile -File pruebas.ps1` y verificar que todas salen en verde y que las herramientas de análisis no dan avisos nuevos.

## Workflow follow-up

- Archivar el cambio cuando esté probado en el estudio desplegado.
