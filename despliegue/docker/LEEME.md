# AS Video Studio con Docker y Dokploy

Para un servidor que ya tiene **Dokploy** (y con él su Traefik). Si el servidor
está vacío y es solo para esto, lo más corto sigue siendo
[INSTALAR.md](../../INSTALAR.md). **No mezcles las dos cosas**: `instalar.sh`
pone su propio nginx en los puertos 80 y 443 y choca con Traefik.

## Cómo queda montado

```
navegador ──HTTPS──▶ Traefik (Dokploy, certificado Let's Encrypt)
                        │
                        ▼
                  asvs-gateway  (nginx, puerto 80 interno)
                   ├── /login, /api/{csrf,login,logout,me,health}, /css /js /assets ─▶ asvs-login  (Node)
                   └── todo lo demás ─ ¿hay sesión? (pregunta a asvs-login) ─▶ asvs-studio (Python)
```

- **Solo `asvs-gateway` lleva dominio.** El estudio no autentica nada: si lo
  expusieras directamente, cualquiera generaría imágenes con tus claves.
- **Ningún servicio publica puertos** en el servidor; Traefik entra por la red
  de Dokploy.
- Los nombres llevan el prefijo `asvs-` para no chocar con otros proyectos en
  la red que comparten todos los servicios de Dokploy.

## Lo que hace falta

- Servidor **x86_64** (en ARM no hay Edge), **4 GB** de RAM como mínimo y 8 para
  ir cómodo, y unos **15 GB** libres (la imagen del estudio ronda los 3 GB y
  luego están los vídeos).
- Un subdominio apuntando al servidor.

## Paso a paso

### 1. DNS (Cloudflare)

Registro **`A`** del subdominio a la IP del servidor, con el **proxy apagado
(nube gris, «DNS only»)**. Así Cloudflare solo resuelve el nombre, el tráfico
llega directo a Traefik y Dokploy saca el certificado sin más.

> **El subdominio no es secreto.** Al emitir el certificado, su nombre se
> publica en los registros de Certificate Transparency y hay escáneres que los
> leen. Lo que protege el estudio es la contraseña (paso 5).

### 2. El servicio en Dokploy

1. Crea un proyecto → **Create Service → Compose**.
2. **Provider: GitHub**, tu fork, rama `main`. **Compose Path:**
   `./docker-compose.yml`.
3. Recomendado: **desactiva el autodeploy**. Cada despliegue reinicia el
   estudio, y un render a medias se pierde.

### 3. Variables (pestaña *Environment*)

```
SESSION_SECRET=<pega aquí el resultado de: openssl rand -hex 48>
APP_URL=https://tu-subdominio.tudominio.com
```

| Variable | Obligatoria | Qué es |
|---|---|---|
| `SESSION_SECRET` | sí | firma las cookies de sesión. 32 caracteres como mínimo. Si la cambias, se cierran todas las sesiones |
| `APP_URL` | sí | la dirección pública, con `https://` y sin barra al final |
| `APP_ORIGENES` | no | todos los nombres por los que se entra, separados por comas. Por defecto, `APP_URL`. **Si añades otro dominio, ponlo aquí** o el login dirá «Origen no permitido» |
| `ESTUDIO_LOTES` | no | cuántos planos se dibujan a la vez. Vacío: la regla automática. En una máquina de 8 hilos, `8` es lo que más rinde |

Si falta una obligatoria, el despliegue se para diciendo cuál.

Las claves de OpenAI, Cartesia, etc. **no** van aquí: se ponen dentro del
estudio, en Configuración.

### 4. El dominio (pestaña *Domains*)

| Campo | Valor |
|---|---|
| Host | tu subdominio |
| Path | `/` |
| Service | **`asvs-gateway`** |
| Container Port | **`80`** |
| HTTPS | activado, certificado **Let's Encrypt** |

Y **Deploy**. La primera vez tarda (construye la imagen del estudio: unos
minutos). En la pestaña de logs se ve cómo va.

### 5. La contraseña

Una instalación nueva **no tiene ninguna contraseña**: no se puede entrar hasta
crearla. En Dokploy, abre la terminal (*Docker Terminal*) del contenedor
**`asvs-login`** y ejecuta:

```bash
node bin/user.js poner estudio
```

Sale **una contraseña aleatoria de 24 caracteres, una sola vez**. Guárdala en
tu gestor de contraseñas. El login no pide usuario: la contraseña dice de qué
cuenta es.

Para cambiarla, el mismo comando (genera otra). Para poner una tuya, lee la
contraseña de la entrada estándar y no de un argumento, que se vería en la
lista de procesos:

```bash
node bin/user.js poner estudio --password-stdin
```

Si el acceso se queda bloqueado por intentos fallidos:

```bash
node bin/user.js unlock
```

Defensas que ya trae: límite de intentos por IP en el portero, otro en el
acceso, y **bloqueo del acceso entero durante 15 minutos tras 8 fallos**.

### 6. Dentro del estudio

Entra en `https://tu-subdominio...`. La guía de inicio pide la cuenta de Claude
(es un login, se hace desde la pantalla), la clave de OpenAI y la de Cartesia.
Después, en Configuración, **«Probar todas las claves»**.

## Actualizar

Haz push a tu fork (o trae los cambios del original) y pulsa **Deploy**. Los
vídeos, las claves, la sesión de Claude y la contraseña viven en volúmenes y no
se tocan. Antes, espera a que no haya ningún render en marcha.

Para volver atrás, despliega el commit anterior.

## Dónde están tus datos

| Volumen | Qué guarda |
|---|---|
| `asvs-datos` | **vídeos, estilos, claves, ajustes, gasto**. Lo que más importa |
| `asvs-home` | el HOME del estudio: sesión del CLI de Claude y perfil del navegador |
| `asvs-login` | la cuenta de acceso y las sesiones |
| `asvs-cache` | miniaturas. Se puede borrar |

**Borrar `asvs-datos` es perder vídeos ya pagados.** Haz copias: Dokploy tiene
*Volume Backups*, o desde el servidor (Dokploy antepone el nombre del proyecto
al del volumen; `docker volume ls | grep asvs` lo muestra):

```bash
docker run --rm -v <proyecto>_asvs-datos:/datos -v "$PWD":/copia ubuntu tar czf /copia/asvs-datos.tgz -C /datos .
```

## Si algo falla

| Síntoma | Causa |
|---|---|
| Entras y vuelves a la pantalla de acceso, sin error | la cookie segura no llega: el dominio no está con HTTPS en *Domains*, o `APP_URL` no empieza por `https://` |
| «Origen no permitido» al entrar | el dominio por el que entras no está en `APP_ORIGENES` (o `APP_URL`) |
| 502 / 504 | el estudio todavía arranca (hasta un minuto) o se ha caído: mira los logs de `asvs-studio` |
| Una subida muy grande se corta | Traefik corta a los 60 s la lectura de una petición. Súbelo en la configuración de Traefik de Dokploy (`entryPoints.websecure.transport.respondingTimeouts.readTimeout`) |
| Los rótulos se salen de su caja | las fuentes no cuadran; la imagen comprueba al construirse que se mide y se dibuja con el mismo fichero, mira ese paso en los logs del build |

## Los ficheros

| Fichero | Qué es |
|---|---|
| `docker-compose.yml` (raíz) | los tres servicios y sus volúmenes |
| `Dockerfile.studio` | el estudio: Ubuntu 24.04, ffmpeg, Edge, fuentes, CLI de Claude |
| `Dockerfile.login` | el acceso (Node 22) |
| `Dockerfile.gateway` + `nginx.conf` | el portero |
| `fuentes.sh` | las fuentes; **copia** de la función `fuentes` de `instalar.sh` |
| `arranque-studio.sh` | crea las carpetas de los volúmenes y arranca el estudio |

`nginx.conf` y `fuentes.sh` repiten cosas de `../nginx-sitio.conf` y de
`../../instalar.sh`. Si cambias una, cambia la otra.
