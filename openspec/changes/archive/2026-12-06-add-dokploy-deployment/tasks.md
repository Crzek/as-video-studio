# Tasks

## 1. Imagen del estudio

- [x] 1.1 Crear `.dockerignore` (fuera `.git`, `secretos/`, `.env`, `proyectos/`, `banco/`, `cache/`, `openspec/`) y verificar que la imagen construida no contiene ninguno
- [x] 1.2 Crear `despliegue/docker/fuentes.sh` con los enlaces y alias de `instalar.sh`; verificar que la construcción comprueba que `fc-match Verdana` y `verdana.ttf` son el mismo fichero
- [x] 1.3 Crear `despliegue/docker/Dockerfile.studio` (ubuntu 24.04, ffmpeg, Edge con envoltorio `estudio-edge`, Node, CLI de Claude, `requirements.txt`, usuario sin privilegios, variables `ESTUDIO_*`); verificar que `docker build` pasa y que `ffmpeg`, `estudio-edge --version` y `claude --version` responden como ese usuario
- [x] 1.4 Verificar que el contenedor arranca con volúmenes vacíos, `/api/salud` contesta y el navegador escribe un PNG desde ese usuario

## 2. Acceso y portero

- [x] 2.1 Crear `despliegue/docker/Dockerfile.login` y verificar que arranca y `/api/health` contesta
- [x] 2.2 Crear `despliegue/docker/nginx.conf` según la decisión 6 (proto de Traefik, IP real por `X-Forwarded-For`, DNS de Docker, tamaño de subida, SSE sin buffer) y verificar con `nginx -t` dentro de la imagen

## 3. Compose

- [x] 3.1 Crear `docker-compose.yml` (tres servicios, volúmenes con nombre, healthchecks, `init`, `stop_grace_period`, sin `ports`); verificar con `docker compose config` y que sin `SESSION_SECRET` o `APP_URL` falla nombrando la variable
- [x] 3.2 Prueba local con un override temporal de puerto, simulando Traefik con `X-Forwarded-Proto: https`: sin sesión redirige a `/login`; crear cuenta con `node bin/user.js poner estudio`; entrar deja sesión estable; con dos `X-Forwarded-For` distintos llegando desde la red privada el límite solo bloquea al que insiste; una subida de varios MB no da 413; el SSE de un trabajo manda latidos
- [x] 3.3 Recrear los contenedores y verificar que cuenta, claves, ajustes y un proyecto de prueba siguen ahí sin pasos obsoletos

## 4. Documentación

- [x] 4.1 Escribir `despliegue/docker/LEEME.md`: servicio Compose en Dokploy desde GitHub, variables de *Environment*, dominio en *Domains* (`asvs-gateway`, puerto 80, HTTPS), Cloudflare (registro `A` del subdominio solo DNS, nube gris), aviso de que el subdominio es público, contraseña generada desde la terminal del contenedor, actualizar, autodeploy, copia de seguridad de volúmenes y requisitos; verificar que sus comandos se ejecutan tal cual
- [x] 4.2 Enlazarlo desde `README.md` y añadir en `despliegue/LEEME.md` la nota sobre la configuración duplicada; verificar los enlaces

## 5. Verificación en el servidor

- [x] 5.1 Desplegar en Dokploy con el subdominio y verificar HTTPS sin avisos, redirección sin sesión, login estable al recargar y que no hay puertos internos publicados
- [x] 5.2 Hacer desde la pantalla el login de Claude, poner las claves y «Probar todas las claves»
- [x] 5.3 Generar un vídeo corto hasta el MP4 (gasta dinero: pedir confirmación antes), comprobar que la barra avanza durante el trabajo, revisar los rótulos y redesplegar para confirmar que sigue ahí
