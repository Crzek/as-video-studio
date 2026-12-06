# Proposal

## Why

Al crear un estilo, el apartado «Voz» solo ofrece las voces clonadas de la cuenta de Cartesia. Las voces del catálogo que alguien ha escuchado y guardado en la web de Cartesia no se pueden elegir ahí, y la API de Cartesia no expone esas voces guardadas (`GET /voices` solo filtra por `is_owner`), así que el estudio no puede leerlas. Después de crear el estilo, el bloque Voz busca en el catálogo, pero solo entre las voces nativas del idioma del estilo. Una voz de otro idioma no se puede poner de ninguna forma.

## What Changes

- Un campo para pegar el ID de una voz de Cartesia, en dos sitios: al crear el estilo (junto a «Tus voces (clonadas)») y en el bloque Voz de un estilo ya creado.
- Al pegarlo, el estudio pregunta a Cartesia por esa voz (`GET /voices/{id}`, sin coste) y enseña su nombre, idioma y país antes de guardarla. Un ID que no existe, o que no se puede leer con la clave configurada, se rechaza con un mensaje claro y no se guarda nada.
- Se aceptan voces de cualquier idioma. Si la voz no es nativa del idioma del estilo, se avisa de que leerá con acento, pero se deja elegir.
- Una ruta nueva de la API del estudio para comprobar un ID de voz.
- Lo que no cambia: el catálogo, el buscador, el desplegable de clonadas y el formato con el que el estilo guarda la voz (`voz_id` y `voz_nombre`).

## Capabilities

### New Capabilities
- `voice-selection`: cómo se elige la voz que locuta un estilo: voces clonadas, catálogo de Cartesia y voces puestas por su ID.

### Modified Capabilities

Ninguna.

## Impact

- `pasos/p4_voz.py`: consulta de una sola voz a Cartesia.
- `app.py`: ruta nueva `GET /api/voces/{voz_id}`.
- `web/app.js`: campo de ID en `selectorVozPropiaLight` (crear estilo) y en el bloque Voz (`selectorVozLight`). Los estilos nuevos van en `web/estilo.css`, porque la CSP no permite `style=""`.
- `pasos/presets_light.py` ya acepta cualquier `voz_id` con formato válido; no cambia.
- No afecta a las firmas de los proyectos existentes: solo cambia qué voz se puede elegir, no cómo se guarda.
