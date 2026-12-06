# Tasks

## 1. Comprobar una voz en el motor

- [ ] 1.1 Llamar una vez de verdad a `GET https://api.cartesia.ai/voices/{id}` con una voz clonada y otra pública, y anotar en `pasos/p4_voz.py` qué campos llegan (`is_public`, `is_owner`, `access`). Verificar que `_ficha_voz` distingue bien propia y pública con esa respuesta.
- [x] 1.2 Añadir en `pasos/p4_voz.py` una función que pide una sola voz, devuelve su ficha (`_ficha_voz`) y su `nativa` respecto a un idioma, y distingue «no existe», «falta la clave» y «otro fallo». En modo simulado, sin red. Verificar con casos nuevos en `pasos/prueba_pasos_voz.py` para ID existente, ID desconocido y sin clave (con Cartesia doblado).
- [x] 1.3 Al crear un estilo con la voz fija, `pasos/voz_descrita.py` exigía que estuviera en el catálogo del idioma: una voz pegada de otro idioma hacía fallar la creación. Si no está, preguntar por ella sola con `consultar_voz`. Verificar con un caso nuevo en `pasos/prueba_pasos_voz.py` (voz inglesa en un estilo en español).

## 2. Ruta de la API

- [x] 2.1 Añadir `GET /api/voces/{voz_id}?idioma=` en `app.py`: 400 si el formato no cumple `^[A-Za-z0-9_-]{8,64}$` (sin llamar a Cartesia), 404, 503 sin clave y 502 para otros fallos, tragando `SystemExit`. Verificar con casos nuevos en `prueba_api.py` para los cuatro códigos y el 200.
- [x] 2.2 Comprobar que la ruta no choca con `/api/voces` ni con otras rutas bajo `/api/voces/…`. Verificar que los casos actuales de `GET /api/voces` en `prueba_api.py` siguen en verde.

## 3. Campo de ID en la interfaz

- [x] 3.1 Añadir en `web/app.js` `API.voz(id, idioma)` y un componente «o pega el ID de una voz de Cartesia» con «Comprobar», que enseña nombre, idioma, país y el aviso de no nativa, o el error de la ruta. Guardar la ficha comprobada en `APP.light` por ID. Los estilos van en `web/estilo.css`, sin `style=""`. Verificar con `python herramientas/alcanzables_js.py` y `sin_llamar_js.py`: el componente está vivo y no hay nombres duplicados.
- [x] 3.2 Al crear un estilo, poner el componente en `selectorVozPropiaLight` (también cuando no hay clonadas): una voz comprobada escribe `e.voz_id` y vacía la elección del desplegable de clonadas. Verificar en el navegador que el estilo creado guarda ese `voz_id`.
- [x] 3.3 En el bloque Voz, poner el componente junto al buscador de `selectorVozLight`: aplicar la voz llama a `guardar({ voz_id, voz_nombre })` y a `repintarBloqueVoz`, y la «forastera» enseña idioma y país si hay ficha comprobada. Verificar en el navegador que una voz inglesa en un estilo en español se pone, sale marcada arriba y se escucha.
- [x] 3.4 Verificar que abrir un estilo existente no escribe nada (regla de no guardar params por defecto): sin tocar el campo, el `presets.json` y las firmas no cambian.

## 4. Documentación y cierre

- [x] 4.1 Añadir en `README.md`, donde se explican los estilos, una línea sobre cómo copiar el ID de una voz en la web de Cartesia y pegarlo. Verificar que el enlace o la ruta que cite existe.
- [ ] 4.2 Pasar `powershell -NoProfile -File pruebas.ps1` y verificar las veinticinco en verde y las herramientas de análisis sin avisos nuevos.

## Workflow follow-up

- Archivar el cambio cuando esté probado en el estudio desplegado.
