#!/usr/bin/env bash
# Las fuentes del estudio dentro de la imagen. Es lo mismo que la funcion
# `fuentes` de instalar.sh, y por la misma razon: el estudio MIDE el texto con
# Python (PIL) y lo DIBUJA con el navegador. Si no son el mismo fichero, los
# rotulos se salen de su caja sin que salga ningun error.
#
# Se duplica en vez de llamar a instalar.sh porque el instalador tiene que
# seguir siendo un unico fichero descargable. Si cambias uno, cambia el otro.
set -euo pipefail

CARPETA_FUENTES="${CARPETA_FUENTES:-/usr/local/share/fonts/estudio}"
ALIAS=/etc/fonts/conf.d/61-as-video-studio.conf

# Las de Microsoft (Verdana, Georgia, Arial) son con las que se midio. Las baja
# el paquete oficial de Ubuntu con su licencia; si la descarga falla, se sigue
# con DejaVu: otra letra, pero cuadrada.
echo ttf-mscorefonts-installer msttcorefonts/accepted-mscorefonts-eula select true | debconf-set-selections
if ! apt-get install -y -qq ttf-mscorefonts-installer >/dev/null 2>&1; then
  echo "AVISO: no se han podido bajar las fuentes de Microsoft; se usa DejaVu." >&2
fi
apt-get install -y -qq fonts-dejavu-core >/dev/null

mkdir -p "$CARPETA_FUENTES"

enlaza() {             # destino candidato...  -> imprime el fichero usado
  local destino="$1"; shift
  local candidato encontrado=""
  for candidato in "$@"; do
    encontrado="$(find /usr/share/fonts /usr/local/share/fonts -iname "$candidato" -type f 2>/dev/null | head -1)"
    [ -n "$encontrado" ] && break
  done
  [ -n "$encontrado" ] || return 1
  ln -sf "$encontrado" "$CARPETA_FUENTES/$destino"
  printf '%s' "$encontrado"
}

sustituidas=0
pareja() {             # nombre_estudio  bueno  repuesto
  local usado
  usado="$(enlaza "$1" "$2" "$3" || true)"
  [ -n "$usado" ] || { echo "ERROR: no hay ninguna fuente para $1" >&2; exit 1; }
  case "$usado" in *"$(basename "$2" .ttf)"*) : ;; *) sustituidas=$((sustituidas + 1)) ;; esac
}

pareja verdana.ttf   Verdana.ttf       DejaVuSans.ttf
pareja verdanab.ttf  Verdana_Bold.ttf  DejaVuSans-Bold.ttf
pareja georgia.ttf   Georgia.ttf       DejaVuSerif.ttf
pareja georgiab.ttf  Georgia_Bold.ttf  DejaVuSerif-Bold.ttf
pareja arial.ttf     Arial.ttf         DejaVuSans.ttf
pareja arialbd.ttf   Arial_Bold.ttf    DejaVuSans-Bold.ttf
# Microsoft no publica estas para la web: van con repuesto libre siempre.
enlaza tahoma.ttf    Tahoma.ttf        Verdana.ttf DejaVuSans.ttf            >/dev/null || true
enlaza tahomabd.ttf  Tahoma_Bold.ttf   Verdana_Bold.ttf DejaVuSans-Bold.ttf  >/dev/null || true
enlaza consola.ttf   Consolas.ttf      DejaVuSansMono.ttf                    >/dev/null || true
enlaza consolab.ttf  Consolas_Bold.ttf DejaVuSansMono-Bold.ttf               >/dev/null || true
enlaza segoeui.ttf   Segoe_UI.ttf      DejaVuSans.ttf                        >/dev/null || true
enlaza segoeuib.ttf  Segoe_UI_Bold.ttf DejaVuSans-Bold.ttf                   >/dev/null || true

# Un alias por familia, CALCULADO de lo que ha quedado enlazado, para que el
# navegador resuelva el nombre al mismo fichero que abre PIL.
printf '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n' > "$ALIAS"
for f in "Verdana:verdana.ttf" "Georgia:georgia.ttf" "Arial:arial.ttf" \
         "Tahoma:tahoma.ttf" "Consolas:consola.ttf" "Segoe UI:segoeui.ttf"; do
  familia="${f%%:*}"; fichero="${f##*:}"
  real="$(readlink -f "$CARPETA_FUENTES/$fichero" 2>/dev/null || true)"
  [ -n "$real" ] || continue
  nombre="$(fc-query -f '%{family[0]}' "$real" 2>/dev/null || true)"
  [ -n "$nombre" ] && [ "$nombre" != "$familia" ] || continue
  cat >> "$ALIAS" <<XML
  <match target="pattern">
    <test qual="any" name="family"><string>$familia</string></test>
    <edit name="family" mode="assign" binding="same"><string>$nombre</string></edit>
  </match>
XML
done
printf '</fontconfig>\n' >> "$ALIAS"
fc-cache -f >/dev/null 2>&1

# La comprobacion de verdad: si no cuadran, la imagen no se construye.
mide="$(readlink -f "$CARPETA_FUENTES/verdana.ttf")"
dibuja="$(readlink -f "$(fc-match Verdana -f '%{file}')")"
if [ "$mide" != "$dibuja" ]; then
  echo "ERROR: «Verdana» se mide con $mide y se dibuja con $dibuja." >&2
  exit 1
fi
echo "fuentes: mide y dibuja $(basename "$mide") ($sustituidas con repuesto libre)"
