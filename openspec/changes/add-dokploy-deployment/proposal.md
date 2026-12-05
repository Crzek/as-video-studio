# Proposal

## Why

La única forma de montar el estudio en un servidor es `instalar.sh`, que se adueña de la máquina (nginx en 80/443, certbot, cortafuegos, systemd) y por eso choca con un servidor gestionado por Dokploy. El repositorio no trae ningún `Dockerfile` ni compose, así que hoy el fork `Crzek/as-video-studio` no se puede desplegar en un servidor que ya tiene Dokploy, con su Traefik como proxy inverso, y con un subdominio propio cuyo DNS está en Cloudflare sin proxy (solo DNS).

## What Changes

- Un `docker-compose.yml` que Dokploy despliega directamente desde el repositorio de GitHub, con tres servicios: el estudio, el acceso y un portero (nginx).
- Imágenes para el estudio (con ffmpeg, navegador, fuentes y CLI de Claude) y para el acceso.
- El portero es el único servicio con dominio. La cadena de entrada es Traefik de Dokploy → portero; el estudio no publica puertos ni gestiona certificados (los saca Dokploy con Let's Encrypt).
- El portero toma la IP real del cliente de Traefik para el límite de intentos y respeta el esquema HTTPS que le pasa.
- Volúmenes persistentes para vídeos, estilos, claves, sesiones del CLI de Claude y cuentas de acceso.
- Una guía de despliegue: servicio Compose en Dokploy, variables de entorno, dominio en la pestaña *Domains*, registro DNS en Cloudflare (solo DNS), primera contraseña generada, actualización y copia de seguridad.
- No cambia el código de la aplicación ni `instalar.sh`.

## Capabilities

### New Capabilities
- `container-deployment`: ejecutar el estudio como contenedores detrás del Traefik de Dokploy, protegido por el acceso y sin perder datos al redesplegar.

### Modified Capabilities

Ninguna (no hay specs previas).

## Impact

- Ficheros nuevos: `docker-compose.yml`, `.dockerignore`, `despliegue/docker/`.
- Documentación: guía nueva y un enlace desde `README.md`.
- Configuración fuera del repositorio: proyecto y dominio en Dokploy; registro `A` del subdominio en Cloudflare con el proxy desactivado.
- Servidor: x86_64, 4 GB de RAM como mínimo (8 recomendado), unos 15 GB de disco libres para construir y guardar vídeos.
- Dependencias externas en la construcción: paquetes de Ubuntu, Microsoft Edge, fuentes de Microsoft, Node y el CLI de Claude.
