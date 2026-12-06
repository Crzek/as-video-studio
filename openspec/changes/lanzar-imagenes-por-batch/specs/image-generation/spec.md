# Spec Delta

## Purpose

Define cómo el Estudio pide a OpenAI las imágenes de los planos de un vídeo: directo y al momento, o por la Batch API a mitad de precio con resultados en horas, sin que el camino elegido cambie la imagen ni su firma.

## ADDED Requirements

### Requirement: Elegir el modo al lanzar la tanda de imágenes
Al lanzar la tanda de imágenes de un vídeo, el sistema SHALL ofrecer dos acciones: generar ahora (directo) y generar para mañana (por Batch). Cada una SHALL enseñar su coste previsto antes de lanzarla.

#### Scenario: Dos botones con su coste
- **WHEN** un vídeo tiene audio y le faltan imágenes
- **THEN** la pantalla ofrece «Generar ahora» y «Generar para mañana»
- **AND** cada botón enseña su coste previsto, y el de mañana es menor

#### Scenario: Generar ahora
- **WHEN** se pulsa «Generar ahora»
- **THEN** las imágenes se piden directamente a OpenAI, igual que antes de este cambio

### Requirement: Las imágenes sueltas van siempre en directo
Regenerar un plano con nota, crear o rehacer un estilo y cualquier otra imagen que no sea la tanda de imágenes de un vídeo MUST pedirse en directo, sin ofrecer el modo por Batch.

#### Scenario: Regenerar un plano con nota
- **WHEN** se regenera un plano con una nota
- **THEN** la imagen se pide en directo
- **AND** la pantalla no ofrece elegir el modo

### Requirement: Por Batch, la continuidad se respeta en oleadas
En modo Batch, el sistema MUST enviar cada plano después de que exista el plano en el que se apoya su continuidad. Los planos sin esa dependencia pendiente SHALL ir juntos en la misma oleada.

#### Scenario: Tres sitios con distinto número de planos
- **WHEN** se lanza por Batch un vídeo con un sitio de cuatro planos, otro de dos y otro de tres
- **THEN** la primera oleada lleva el primer plano de cada sitio
- **AND** cada oleada siguiente lleva el plano siguiente de cada sitio al que le quedan planos
- **AND** el vídeo termina en cuatro oleadas

#### Scenario: Planos ya hechos
- **WHEN** se lanza por Batch un vídeo al que solo le faltan algunos planos
- **THEN** los planos que ya existen y están al día no se vuelven a pedir ni a pagar

### Requirement: El modo no cambia la imagen ni su firma
Un plano MUST tener el mismo prompt, las mismas referencias y la misma firma se pida directo o por Batch. El modo MUST NOT guardarse en los params del proyecto.

#### Scenario: Cambiar de modo entre tandas
- **WHEN** un vídeo se generó por Batch y después se pone al día en directo
- **THEN** ningún plano ya hecho pasa a obsoleto por el cambio de modo

#### Scenario: Abrir un proyecto existente
- **WHEN** se abre un proyecto creado antes de este cambio
- **THEN** ninguna firma cambia y no se ofrece regenerar nada

### Requirement: Seguir una tanda por Batch
Mientras una tanda por Batch está en marcha, la pantalla SHALL indicar en qué oleada va, cuántas hay previstas y que se está esperando a OpenAI.

#### Scenario: Volver al día siguiente
- **WHEN** se abre un vídeo cuya tanda por Batch sigue en marcha
- **THEN** la pantalla enseña la oleada en curso y las imágenes que ya han llegado

### Requirement: Una tanda por Batch sobrevive a un reinicio
Si el servicio se reinicia con una tanda por Batch en marcha, el sistema MUST retomarla al arrancar sin volver a enviar ni pagar lo ya enviado.

#### Scenario: Reinicio a mitad de una oleada
- **WHEN** el servicio se reinicia mientras OpenAI procesa una oleada
- **THEN** al arrancar, el sistema vuelve a seguir esa misma oleada
- **AND** al terminar recoge sus imágenes y continúa con la siguiente

### Requirement: Bloqueo del vídeo mientras espera
Mientras un vídeo tiene una tanda por Batch en marcha, el sistema MUST rechazar otra tanda de imágenes y la regeneración de planos de ese vídeo. Los demás vídeos SHALL poder generar.

#### Scenario: Regenerar en el mismo vídeo
- **WHEN** se intenta regenerar un plano de un vídeo que espera su Batch
- **THEN** el sistema lo rechaza y explica que el vídeo está esperando a OpenAI

#### Scenario: Generar otro vídeo
- **WHEN** un vídeo espera su Batch y se lanzan las imágenes de otro vídeo
- **THEN** el otro vídeo genera con normalidad

### Requirement: Parar una tanda por Batch
Al pulsar «Parar», el sistema MUST cancelar el batch en curso en OpenAI y no enviar más oleadas. Las imágenes que ya hayan llegado SHALL quedarse hechas.

#### Scenario: Parar en la tercera oleada
- **WHEN** se para una tanda por Batch durante su tercera oleada
- **THEN** las imágenes de las dos primeras oleadas se quedan hechas
- **AND** relanzar la tanda solo pide los planos que faltan

### Requirement: Un plano que falla en el Batch
Un plano que OpenAI devuelve con error dentro de un batch SHALL reintentarse en la oleada siguiente. Si vuelve a fallar, la tanda MUST terminar con un aviso que diga qué plano falló, y los planos que dependían de él no se envían.

#### Scenario: Rechazo por el filtro de seguridad
- **WHEN** OpenAI rechaza un plano por su filtro de seguridad dentro de un batch
- **THEN** la oleada siguiente lo reintenta sin la cita de la narración, como hace el modo directo

#### Scenario: Falla dos veces
- **WHEN** un plano falla en dos oleadas seguidas
- **THEN** la tanda termina con un aviso que nombra ese plano
- **AND** «Poner al día las imágenes» lo vuelve a intentar

### Requirement: Gasto real de las imágenes por Batch
El sistema MUST apuntar el gasto de cada imagen recibida por Batch con su importe real, con el descuento aplicado, en el mismo registro de gasto que las imágenes en directo.

#### Scenario: Registro de una oleada
- **WHEN** termina una oleada de diez imágenes
- **THEN** el registro de gasto tiene diez apuntes de imagen marcados como Batch, con el importe con descuento
