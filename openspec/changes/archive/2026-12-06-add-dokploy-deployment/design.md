# Design

## Context

Ver `proposal.md`. Lo que condiciona el diseño:

- Cadena de entrada: **navegador → Traefik de Dokploy (443, Let's Encrypt) → portero → estudio / acceso**. El subdominio está en Cloudflare como registro `A` **solo DNS** (proxy apagado), así que Cloudflare no interviene en el tráfico. Dokploy ya gestiona Traefik y los certificados; el repositorio solo aporta el compose.
- El estudio (`app.py`) no autentica; nginx pregunta al acceso (`/api/_auth`) en cada petición (`despliegue/nginx-sitio.conf`).
- El acceso marca la cookie como `secure` y confía en `X-Forwarded-Proto`; compara el `Origin` contra `APP_ORIGENES`.
- Los trabajos largos (render, tandas) son asíncronos: la pantalla los sigue por SSE con latido cada 15 s y, si falla, por sondeo cada segundo. El portero no debe retener el SSE en un buffer.
- El login solo pide contraseña (ella identifica la cuenta); `bin/user.js poner` sin contraseña genera una de 24 caracteres. El acceso bloquea a todos tras 8 fallos durante 15 min, además del límite por IP.
- Los datos se mueven con variables `ESTUDIO_*`; las rutas absolutas entran en las firmas.
- Se mide con PIL y se dibuja con Edge: mismo fichero de fuente. Edge necesita `--no-sandbox` y un `HOME` escribible.

Supuestos: servidor x86_64; una instalación con una sola persona usuaria; instalación nueva sin datos que migrar.

## Goals / Non-Goals

**Goals:** cumplir `specs/container-deployment`, sin tocar código de la aplicación.

**Non-Goals:** varias cuentas o procesos de estudio; migrar una instalación con `instalar.sh`; publicar imágenes en un registro; GPU; configurar Traefik por código (se hace en el panel de Dokploy); usar el proxy de Cloudflare; cambiar `instalar.sh` o `asvs`.

## Decisions

1. **Tres servicios (`asvs-studio`, `asvs-login`, `asvs-gateway`; el prefijo evita choques de nombres en la red compartida de Dokploy)**, con `docker-compose.yml` en la raíz para que Dokploy lo encuentre sin ajustes. Alternativa: un contenedor con supervisor; se descarta porque mezcla logs, salud y reinicios. Alternativa: autenticación en Traefik (forwardAuth); se descarta porque obliga a etiquetas por servicio y pierde el login existente y `/api/me`.
2. **Base `ubuntu:24.04` para el estudio**: es lo único probado por `instalar.sh` (Python 3.12, fuentes, Edge). Acceso: `node:22-slim`.
3. **Código en `/opt/as-video-studio/app`, datos en `/opt/as-video-studio/datos`** dentro de la imagen, las mismas rutas que el instalador, para que las firmas no dependan del despliegue. Volúmenes con nombre: datos, `home`, `app/cache` y datos del acceso. Dokploy los conserva entre despliegues.
4. **El estudio corre como usuario sin privilegios**, en `0.0.0.0` solo dentro de la red del compose, con `init: true` (recoge procesos de ffmpeg y Edge), `stop_grace_period: 120s` y salud en `/api/salud`.
5. **Sin `ports:`**. En *Domains* de Dokploy: host = el dominio, servicio `asvs-gateway`, puerto `80`, ruta `/`, HTTPS activado. Dokploy añade las etiquetas de Traefik y une `asvs-gateway` a su red.
6. **Portero nginx adaptado**, derivado de `nginx-sitio.conf`:
   - reenvía al acceso y al estudio el `X-Forwarded-Proto` que le pone Traefik, no su propio `$scheme` (que es `http`); sin esto la cookie segura nunca llega;
   - IP real: `real_ip_header X-Forwarded-For` con `real_ip_recursive on` y `set_real_ip_from` las redes privadas de Docker. Traefik no se fía del `X-Forwarded-For` que trae el cliente y pone el suyo, así que no se puede falsear desde fuera. Con eso `limit_req` y el acceso ven la IP del cliente;
   - resolución DNS de Docker en tiempo de petición, para no quedarse con la IP vieja de un contenedor recreado;
   - redirecciones relativas (`absolute_redirect off`), para no mandar al navegador a `http://` y al puerto interno;
   - `client_max_body_size` como el original, tiempos largos y `proxy_buffering off` para el SSE, y gzip.
7. **DNS y certificado**: en Cloudflare, registro `A` del subdominio a la IP del servidor con el **proxy apagado (nube gris)**. Así Traefik recibe el tráfico directo y Dokploy saca el certificado de Let's Encrypt sin trucos. El nombre del subdominio no es secreto: aparece en los registros públicos de certificados; la protección es la contraseña.
8. **Configuración en la pestaña *Environment* de Dokploy**: `SESSION_SECRET` y `APP_URL` obligatorias (`${VAR:?}`); `APP_ORIGENES` por defecto igual a `APP_URL`; `ESTUDIO_LOTES` opcional. Las claves de API se ponen en la pantalla del estudio, no en el compose.
9. **Fuentes**: un script en `despliegue/docker/` replica los enlaces y alias de `instalar.sh`; la construcción falla si `fc-match Verdana` no es el fichero enlazado. Se duplica en vez de refactorizar el instalador, que debe seguir siendo un único fichero descargable.
10. **CLI de Claude** con versión como argumento de construcción y autoactualización desactivada. El login se hace desde la pantalla; la sesión vive en `datos/secretos` y `home`.

## Risks / Trade-offs

- [El subdominio se publica en los registros de Certificate Transparency y lo encuentran escáneres] → la contraseña generada de 24 caracteres, el límite por IP y el bloqueo global tras 8 fallos.
- [Traefik corta a los 60 s la lectura de una petición (timeout de entrada por defecto): una subida muy grande por una conexión lenta] → documentar cómo subir `readTimeout` en Dokploy si hace falta.
- [El CLI de Claude puede comportarse distinto en contenedor] → probar el login desde la pantalla como tarea explícita.
- [Un redespliegue interrumpe un render en curso] → documentarlo y recomendar desactivar el autodeploy de Dokploy.
- [Falla la descarga de las fuentes de Microsoft en la construcción] → repuesto DejaVu con aviso, como el instalador.
- [Construir en el propio servidor consume CPU y disco] → aceptado; se documenta el mínimo.
- [Borrar los volúmenes borra los vídeos pagados] → la guía incluye copia de seguridad.
- [Configuración duplicada entre `despliegue/` y `despliegue/docker/`] → nota en `despliegue/LEEME.md`.

## Migration Plan

Instalación nueva: no hay datos que migrar. Actualizar = push al fork (o merge del upstream) y *Deploy* en Dokploy. Revertir = redesplegar el commit anterior; los volúmenes no se tocan.
