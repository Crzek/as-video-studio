#!/usr/bin/env bash
# Arranque del contenedor del estudio. Los volumenes llegan vacios la primera
# vez: aqui se crean las carpetas que espera el estudio y se copian las tarifas
# (son del producto, pero viven en los datos para poder ajustarlas sin que un
# redespliegue se las lleve). No escribe NADA que entre en una firma.
set -euo pipefail
RAIZ=/opt/as-video-studio

mkdir -p "$RAIZ/datos/proyectos" "$RAIZ/datos/secretos" "$RAIZ/datos/banco/presets" \
         "$RAIZ/app/cache" "$HOME"
chmod 700 "$RAIZ/datos/secretos"
[ -f "$RAIZ/datos/tarifas.json" ] || cp "$RAIZ/app/tarifas.json" "$RAIZ/datos/tarifas.json"

exec "$RAIZ/venv/bin/python" "$RAIZ/app/app.py" --host 0.0.0.0 --puerto "${PUERTO:-8110}"
