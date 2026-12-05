# AS Video Studio — el acceso (Node). Pide la contrasena y responde a nginx si
# hay sesion. Su base de datos (cuentas y sesiones) vive en el volumen /data.
FROM node:22-bookworm-slim AS dependencias
# Por si better-sqlite3 no tiene binario precompilado y hay que compilarlo.
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends python3 make g++ \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY despliegue/login/package.json ./
RUN npm install --omit=dev --no-audit --no-fund && npm cache clean --force

FROM node:22-bookworm-slim
ENV NODE_ENV=production HOST=0.0.0.0 PORT=3000 DATA_DIR=/data TRUST_PROXY=1 SECURE_COOKIES=true
WORKDIR /app
COPY --from=dependencias /app/node_modules ./node_modules
COPY despliegue/login/ ./
RUN rm -rf datos .env && mkdir -p /data && chown -R node:node /data
USER node
EXPOSE 3000
CMD ["node", "server.js"]
