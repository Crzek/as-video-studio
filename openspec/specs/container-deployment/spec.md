# container-deployment Specification

## Purpose

Permite ejecutar el estudio como contenedores en un servidor propio gestionado por Dokploy, detrás de su Traefik, protegido por contraseña y conservando los datos entre despliegues.

## Requirements

### Requirement: Despliegue desde el repositorio
El sistema SHALL poder construirse y arrancar como servicio Compose de Dokploy a partir del repositorio y de las variables de entorno documentadas, sin pasos manuales en el servidor anfitrión.

#### Scenario: Primer despliegue
- **WHEN** se despliega el compose con las variables obligatorias definidas
- **THEN** todos los servicios quedan sanos y el dominio muestra la pantalla de acceso

#### Scenario: Falta una variable obligatoria
- **WHEN** se despliega sin el secreto de sesión o sin la dirección pública
- **THEN** el despliegue falla con un mensaje que nombra la variable que falta

### Requirement: Un solo punto de entrada
El sistema MUST exponer únicamente el portero, por el puerto interno que se asigna al dominio en Dokploy, y MUST NOT publicar puertos del estudio ni del acceso en el servidor.

#### Scenario: Acceso directo al servidor
- **WHEN** se intenta conectar desde fuera a los puertos internos del estudio o del acceso
- **THEN** la conexión no se establece

### Requirement: El estudio solo se alcanza con sesión
El sistema MUST exigir una sesión válida para toda petición al estudio.

#### Scenario: Sin sesión
- **WHEN** se pide la raíz o cualquier ruta del estudio sin sesión
- **THEN** se responde con una redirección a la pantalla de acceso

### Requirement: Sesión estable tras Traefik
El sistema SHALL mantener la sesión cuando el TLS lo termina Traefik delante del portero.

#### Scenario: Inicio de sesión
- **WHEN** se entra con la contraseña correcta por la dirección HTTPS pública
- **THEN** se llega al estudio y la sesión se mantiene al recargar

### Requirement: Límite de intentos por cliente real
El sistema MUST aplicar el límite de intentos de acceso por IP a la IP del cliente, no a la de Traefik.

#### Scenario: Un cliente insiste
- **WHEN** un cliente supera el límite de intentos de acceso
- **THEN** se le rechaza a él y otro cliente puede seguir intentándolo

#### Scenario: Fuerza bruta repartida
- **WHEN** se acumulan los fallos que fija el acceso desde cualquier origen
- **THEN** el acceso entero queda bloqueado durante el tiempo configurado

### Requirement: Progreso en vivo
El sistema SHALL entregar el progreso de los trabajos según ocurre, sin que el portero lo retenga hasta el final.

#### Scenario: Render largo
- **WHEN** se sigue desde la pantalla un trabajo de varios minutos
- **THEN** la barra de progreso avanza durante el trabajo y no solo al terminar

### Requirement: Los datos sobreviven al redespliegue
El sistema MUST conservar vídeos, estilos, claves, ajustes, sesiones del CLI de Claude y cuentas de acceso al reconstruir y recrear los contenedores.

#### Scenario: Redespliegue
- **WHEN** se redespliega una versión nueva con datos existentes
- **THEN** los vídeos, las claves, la sesión de Claude y la contraseña siguen disponibles
- **AND** ningún paso de un proyecto pasa a obsoleto por el redespliegue

### Requirement: Producción completa de un vídeo
La instalación en contenedores SHALL poder generar voz, imágenes y el MP4 final con las mismas herramientas que una instalación con `instalar.sh`.

#### Scenario: Montaje
- **WHEN** se monta un vídeo con sus planos y su voz
- **THEN** se obtiene un MP4 reproducible

#### Scenario: Fuentes
- **WHEN** el estudio mide un texto y el navegador lo dibuja
- **THEN** ambos usan el mismo fichero de fuente

### Requirement: Alta y cambio de la contraseña
El sistema SHALL permitir crear y cambiar la contraseña de acceso desde la terminal del contenedor en Dokploy, sin contraseña por defecto.

#### Scenario: Instalación nueva
- **WHEN** todavía no existe ninguna cuenta
- **THEN** ninguna contraseña permite entrar hasta que se crea una con el comando documentado

#### Scenario: Contraseña generada
- **WHEN** se crea la cuenta con el comando documentado sin indicar contraseña
- **THEN** se genera y se muestra una sola vez una contraseña aleatoria de 24 caracteres

### Requirement: Subida de referencias
El portero SHALL aceptar subidas de imágenes de referencia del mismo tamaño que admite la instalación con `instalar.sh`.

#### Scenario: Subida de varios megabytes
- **WHEN** se suben imágenes de referencia de varios megabytes
- **THEN** se aceptan sin error de tamaño
