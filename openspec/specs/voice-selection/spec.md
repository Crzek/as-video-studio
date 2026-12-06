# voice-selection Specification

## Purpose

Define cómo se elige la voz de Cartesia que locuta un estilo: entre las voces clonadas de la cuenta, en el catálogo o pegando el ID de cualquier voz.

## Requirements

### Requirement: Poner una voz por su ID al crear un estilo
Al crear un estilo, el sistema SHALL ofrecer un campo para pegar el ID de una voz de Cartesia, además de la lista de voces clonadas. La voz puesta por su ID queda como la voz del estilo, igual que una clonada elegida en la lista.

#### Scenario: ID de una voz del catálogo
- **WHEN** al crear un estilo se pega el ID de una voz pública de Cartesia que existe
- **THEN** el sistema enseña su nombre, idioma y país
- **AND** al crear el estilo, esa voz queda guardada como la voz del estilo

#### Scenario: Sin ID ni voz clonada
- **WHEN** se crea un estilo sin pegar ningún ID ni elegir una voz clonada
- **THEN** la voz se elige por la descripción, como hasta ahora

### Requirement: Poner una voz por su ID en un estilo ya creado
En el bloque Voz de un estilo ya creado, el sistema SHALL permitir pegar el ID de una voz de Cartesia y ponerla como la voz del estilo, aunque no aparezca en la lista del catálogo.

#### Scenario: Voz que no sale en el catálogo filtrado
- **WHEN** en un estilo en español se pega el ID de una voz que no es nativa del español
- **THEN** esa voz queda como la voz del estilo
- **AND** el bloque Voz la enseña como la voz puesta y se puede escuchar

### Requirement: Comprobar el ID con Cartesia antes de guardarlo
Antes de guardar una voz puesta por su ID, el sistema MUST comprobar con Cartesia que existe y que la clave configurada la puede usar. La comprobación MUST NOT generar audio ni costar dinero.

#### Scenario: ID que no existe
- **WHEN** se pega un ID que Cartesia no reconoce
- **THEN** el sistema dice que ese ID no es de ninguna voz
- **AND** no cambia la voz del estilo

#### Scenario: ID con formato inválido
- **WHEN** se pega un texto que no tiene forma de ID de voz
- **THEN** el sistema lo rechaza sin preguntar a Cartesia

#### Scenario: Sin clave de Cartesia
- **WHEN** se pega un ID y no hay clave de Cartesia configurada
- **THEN** el sistema dice que falta la clave
- **AND** no cambia la voz del estilo

### Requirement: Avisar de una voz no nativa
Cuando la voz puesta por su ID no es nativa del idioma del estilo, el sistema SHALL avisar de que leerá con acento, sin impedir elegirla.

#### Scenario: Voz inglesa en un estilo en español
- **WHEN** se pega el ID de una voz nativa del inglés en un estilo en español
- **THEN** el sistema avisa de que la voz no es nativa del español
- **AND** permite guardarla igualmente

### Requirement: Las voces ya elegidas no cambian
Añadir el campo de ID MUST NOT cambiar la voz ni la firma de ningún estilo o proyecto existente.

#### Scenario: Abrir un estilo existente
- **WHEN** se abre un estilo creado antes de este cambio
- **THEN** su voz sigue siendo la misma
- **AND** ningún paso de los vídeos hechos con él pasa a obsoleto
