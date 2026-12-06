# Design

## Context

- El estilo ya guarda la voz como `voz_id` + `voz_nombre`. `presets_light` acepta cualquier `voz_id` que cumpla `^[A-Za-z0-9_-]{8,64}$`; no exige que esté en el catálogo.
- La escucha ya acepta un `voz_id` suelto (la escucha de cada celda de la rejilla), así que una voz puesta por su ID se puede escuchar sin tocar nada.
- El bloque Voz (`selectorVozLight`) ya sabe enseñar una voz puesta que no está en la lista (la «forastera»). Le falta un nombre, idioma y país fiables: hoy solo tiene `voz_nombre`.
- El catálogo (`listar_voces`) se cachea 7 días en `cache/voces_cartesia.json` y se pide con `nativas=1`, así que las voces de otro idioma nunca llegan al navegador.
- Al crear un estilo, `selectorVozPropiaLight` solo pinta las clonadas (`publica === false`) y escribe `e.voz_id` en el encargo.

## Goals / Non-Goals

**Goals:**
- Poner cualquier voz de Cartesia por su ID, con nombre y procedencia comprobados.
- Reutilizar el guardado, la escucha y la «forastera» que ya existen.

**Non-Goals:**
- Leer las voces guardadas en la web de Cartesia: la API no las expone.
- Una lista de favoritas propia del estudio.
- Enseñar en la rejilla las voces no nativas.

## Decisions

**1. Comprobar con `GET /voices/{id}` y no buscar en el catálogo cacheado.**
El catálogo cacheado solo trae voces nativas filtradas y puede tener hasta 7 días. Preguntar por una sola voz es una llamada barata, no cuesta dinero y responde con la verdad de ese momento. Alternativa descartada: `GET /voices?q=<id>`, que pagina y depende de cómo busque Cartesia.

**2. Una ruta propia: `GET /api/voces/{voz_id}?idioma=<idioma>`.**
Devuelve la ficha (`_ficha_voz`, la misma forma que el catálogo) más `nativa` respecto al idioma pedido. Errores: 400 si el formato no vale (sin llamar a Cartesia), 404 si Cartesia no la conoce, 503 si falta la clave, 502 para cualquier otro fallo de Cartesia. Se traga `SystemExit` igual que `/api/voces`, porque el motor aborta así cuando no hay clave.

**3. Un mismo componente para los dos sitios.**
Un campo «o pega el ID de una voz de Cartesia» con su botón «Comprobar», que llama a la ruta y enseña el resultado (nombre, idioma, país, aviso de no nativa) antes de aplicarlo:
- Al crear: escribe `e.voz_id` (y un `voz_nombre` para enseñarlo) y vacía el desplegable de clonadas, para que no haya dos voces elegidas.
- En el bloque Voz: llama a `guardar({ voz_id, voz_nombre })` y a `repintarBloqueVoz`, igual que elegir una celda.

**4. Recordar la ficha comprobada.**
La ficha se guarda en memoria del navegador (`APP.light`) por ID, para que la «forastera» enseñe idioma y país y no solo el nombre. No se escribe en el estilo ni en el disco: `voz_nombre` ya basta para lo que se guarda, y añadir campos al estilo los metería en su firma.

**5. No nativa = aviso, no bloqueo.**
Sonic es multilingüe y el acento a veces es lo que se busca; el catálogo ya ordena detrás las no nativas en lugar de esconderlas por el mismo motivo.

## Risks / Trade-offs

- [La API de Cartesia cambia el campo de propiedad: los docs actuales hablan de `is_owner` y `access`, y el código lee `is_public`] → la ficha de una sola voz usa el mismo `_ficha_voz`, así que si eso falla, falla igual en los dos sitios. Se anota en las tareas comprobarlo con una respuesta real.
- [Una voz pegada que Cartesia archiva o retira más tarde] → la locución fallará al generar, como ya pasaría hoy con una clonada borrada. Fuera de alcance.
- [Un estilo con voz no nativa suena con acento] → el aviso lo dice antes de guardar.

## Migration Plan

Nada que migrar: los estilos existentes no cambian y el formato guardado es el mismo. Volver atrás es quitar el campo y la ruta; las voces ya puestas por ID siguen funcionando, porque son un `voz_id` normal.
