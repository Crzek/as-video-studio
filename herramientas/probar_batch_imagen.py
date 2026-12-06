"""Prueba real y pequeña de la Batch API de OpenAI con imágenes. CUESTA DINERO.

    python herramientas/probar_batch_imagen.py --simular   # sin red ni clave
    python herramientas/probar_batch_imagen.py             # batch (2 imágenes)
    python herramientas/probar_batch_imagen.py --directo   # lo mismo en directo

Manda un `images/edits` con dos adjuntos en base64 y un `images/generations`,
los dos en calidad low. Van en un batch POR ENDPOINT: un batch declara un solo
endpoint. Escribe los PNG y el `usage` de cada línea en --salida.

Los ids de los batches se apuntan en `batches.json` antes de esperar: si se
corta, volver a ejecutarlo los retoma en vez de pagarlos otra vez.

La clave sale de OPENAI_API_KEY o de `secretos/claves.json`. No se imprime.
"""
import argparse
import base64
import json
import os
import struct
import sys
import time
import zlib

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.openai.com/v1"
MODELO = "gpt-image-2"
FINALES = ("completed", "failed", "expired", "cancelled")


def clave():
    valor = os.environ.get("OPENAI_API_KEY", "").strip()
    if valor:
        return valor
    ruta = os.path.join(os.environ.get("ESTUDIO_SECRETOS")
                        or os.path.join(RAIZ, "secretos"), "claves.json")
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8-sig") as fh:
            for cuenta in json.load(fh).get("openai") or []:
                if cuenta.get("activa") is not False and cuenta.get("clave"):
                    return cuenta["clave"].strip()
    sys.exit("no hay clave de OpenAI: exporta OPENAI_API_KEY o guárdala en "
             "Configuración > Claves")


def png_liso(ruta, color, lado=1024):
    """Un PNG de un color, solo con la biblioteca estándar."""
    def trozo(tipo, datos):
        return (struct.pack(">I", len(datos)) + tipo + datos
                + struct.pack(">I", zlib.crc32(tipo + datos)))
    fila = b"\x00" + bytes(color) * lado
    with open(ruta, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n"
                 + trozo(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 2, 0, 0, 0))
                 + trozo(b"IDAT", zlib.compress(fila * lado))
                 + trozo(b"IEND", b""))


def data_url(ruta):
    with open(ruta, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def peticiones(referencias):
    comun = {"model": MODELO, "size": "1024x1024", "quality": "low", "n": 1}
    return {
        "/v1/images/edits": dict(
            comun, prompt="A simple flat illustration of a house, using the "
                          "colors of the attached images.",
            images=[{"image_url": data_url(r)} for r in referencias]),
        "/v1/images/generations": dict(
            comun, prompt="A simple flat illustration of a tree."),
    }


def nombre_de(endpoint):
    return endpoint.rsplit("/", 1)[-1]


def guardar_imagen(salida, nombre, cuerpo):
    ruta = os.path.join(salida, nombre + ".png")
    with open(ruta, "wb") as fh:
        fh.write(base64.b64decode(cuerpo["data"][0]["b64_json"]))
    with open(ruta, "rb") as fh:
        if fh.read(8) != b"\x89PNG\r\n\x1a\n":
            sys.exit(f"{ruta} no es un PNG")
    print(f"{nombre}: {ruta}\n  usage: {json.dumps(cuerpo.get('usage'))}")
    with open(os.path.join(salida, nombre + ".usage.json"), "w") as fh:
        json.dump(cuerpo.get("usage"), fh, indent=2)


def exigir(respuesta):
    if respuesta.status_code >= 300:
        sys.exit(f"HTTP {respuesta.status_code}: {respuesta.text[:800]}")
    return respuesta


def en_directo(salida, cuerpos, cabeceras):
    for endpoint, cuerpo in cuerpos.items():
        r = exigir(requests.post("https://api.openai.com" + endpoint,
                                 headers=cabeceras, json=cuerpo, timeout=600))
        guardar_imagen(salida, "directo_" + nombre_de(endpoint), r.json())


def por_batch(salida, cuerpos, cabeceras, cada):
    registro = os.path.join(salida, "batches.json")
    ids = {}
    if os.path.exists(registro):
        with open(registro) as fh:
            ids = json.load(fh)
    for endpoint in cuerpos:
        if endpoint in ids:
            print(f"retomando {endpoint}: {ids[endpoint]}")
            continue
        with open(os.path.join(salida, nombre_de(endpoint) + ".jsonl"), "rb") as fh:
            subido = exigir(requests.post(
                f"{API}/files", headers=cabeceras, data={"purpose": "batch"},
                files={"file": fh}, timeout=600)).json()
        ids[endpoint] = exigir(requests.post(
            f"{API}/batches", headers=cabeceras, timeout=120,
            json={"input_file_id": subido["id"], "endpoint": endpoint,
                  "completion_window": "24h"})).json()["id"]
        with open(registro, "w") as fh:
            json.dump(ids, fh)
        print(f"creado {endpoint}: {ids[endpoint]}")

    pendientes, bien = dict(ids), True
    while pendientes:
        for endpoint, bid in list(pendientes.items()):
            b = exigir(requests.get(f"{API}/batches/{bid}", headers=cabeceras,
                                    timeout=120)).json()
            print(time.strftime("%H:%M:%S"), nombre_de(endpoint), b["status"])
            if b["status"] not in FINALES:
                continue
            del pendientes[endpoint]
            bien = bien and b["status"] == "completed"
            if b.get("errors"):
                print("  errores:", json.dumps(b["errors"])[:800])
            for campo in ("output_file_id", "error_file_id"):
                if not b.get(campo):
                    continue
                texto = exigir(requests.get(f"{API}/files/{b[campo]}/content",
                                            headers=cabeceras, timeout=600)).text
                for linea in filter(None, texto.splitlines()):
                    dato = json.loads(linea)
                    respuesta = dato.get("response") or {}
                    if respuesta.get("status_code") == 200:
                        guardar_imagen(salida, "batch_" + dato["custom_id"],
                                       respuesta["body"])
                    else:
                        bien = False
                        print("  línea con error:", linea[:800])
        if pendientes:
            time.sleep(cada)
    if not bien:
        sys.exit("algún batch no terminó bien")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--salida", default="prueba_batch")
    ap.add_argument("--ref", action="append",
                    help="PNG de referencia (dos veces); si no, se crean lisos")
    ap.add_argument("--directo", action="store_true")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--cada", type=int, default=60, help="segundos entre consultas")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    referencias = a.ref
    if not referencias:
        referencias = [os.path.join(a.salida, f"ref{i}.png") for i in (1, 2)]
        png_liso(referencias[0], (200, 80, 60))
        png_liso(referencias[1], (40, 90, 160))
    cuerpos = peticiones(referencias)
    for endpoint, cuerpo in cuerpos.items():
        linea = {"custom_id": nombre_de(endpoint), "method": "POST",
                 "url": endpoint, "body": cuerpo}
        with open(os.path.join(a.salida, nombre_de(endpoint) + ".jsonl"), "w") as fh:
            fh.write(json.dumps(linea) + "\n")
    if a.simular:
        print(f"simulado: JSONL escritos en {a.salida}, no se ha llamado a nadie")
        return
    cabeceras = {"Authorization": f"Bearer {clave()}"}
    if a.directo:
        en_directo(a.salida, cuerpos, cabeceras)
    else:
        por_batch(a.salida, cuerpos, cabeceras, a.cada)


if __name__ == "__main__":
    main()
