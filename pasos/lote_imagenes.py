"""Las imagenes de una tanda por la Batch API de OpenAI, en oleadas.

COMO SALEN LAS OLEADAS. No hay planificador: la pasada de `assets` es la de
siempre, pero lo que no esta en la cache se APUNTA en vez de pedirse, y la
cadena de ese sitio espera (`PlanoEnBatch`). Al acabar la pasada lo apuntado es
la oleada (`OlaPendiente`). Lo que vuelve se escribe en `banco_imagenes/` con su
firma, y la pasada siguiente lo coge de la cache y avanza un plano por sitio.

Lo enviado se guarda en `pasos/assets/_batch.json` del proyecto: es lo unico que
permite retomar despues de un reinicio sin volver a pagar.
"""
import base64
import json
import os
import time
import uuid

import medios
from nucleo import coste

#: Cada cuanto se pregunta a OpenAI como va el batch.
CADA_S = int(os.environ.get("ESTUDIO_BATCH_CADA_S") or 120)
#: Fallos de un mismo plano antes de darlo por perdido.
MAX_FALLOS = 2


class PlanoEnBatch(Exception):
    """Este plano se ha apuntado a la oleada: su imagen todavia no existe."""


class OlaPendiente(Exception):
    """La pasada no puede seguir hasta que vuelva la oleada."""


def ruta_de(raiz_proyecto):
    return os.path.join(raiz_proyecto, "pasos", "assets", "_batch.json")


def motor():
    return medios.motor("imagen_openai/imagen.py")


class Lote:
    """El estado de una tanda por Batch, en memoria y en disco."""

    def __init__(self, raiz_proyecto):
        self.ruta = ruta_de(raiz_proyecto)
        datos = medios.leer_json(self.ruta, {}) or {}
        self.activo = bool(datos.get("activo"))
        self.oleada = int(datos.get("oleada") or 0)
        self.previstas = int(datos.get("previstas") or 0)
        self.llegadas = int(datos.get("llegadas") or 0)
        self.batches = list(datos.get("batches") or [])
        self.peticiones = dict(datos.get("peticiones") or {})  # enviadas
        self.recibidas = dict(datos.get("recibidas") or {})    # firma -> USD
        self.fallos = dict(datos.get("fallos") or {})          # firma -> veces
        self.seguridad = list(datos.get("seguridad") or [])
        self.correcciones = dict(datos.get("correcciones") or {})
        self.pendientes = {}          # lo apuntado en esta pasada
        self.perdidos = []            # planos que han fallado MAX_FALLOS veces

    def guardar(self):
        os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
        temporal = self.ruta + ".tmp"
        medios.escribir_json(temporal, {
            k: getattr(self, k) for k in
            ("activo", "oleada", "previstas", "llegadas", "batches",
             "peticiones", "recibidas", "fallos", "seguridad", "correcciones")})
        os.replace(temporal, self.ruta)

    def borrar(self):
        if os.path.exists(self.ruta):
            os.remove(self.ruta)

    # ------------------------------------------------------------ la pasada

    def estimar(self, oleadas):
        self.previstas = max(self.previstas, self.oleada + int(oleadas))

    def pedir(self, sid, firma, prompt, prompt_seguro, referencias, calidad,
              tamano, destino):
        if int(self.fallos.get(firma) or 0) >= MAX_FALLOS:
            self.perdidos.append(sid)
            return
        if firma in self.seguridad and prompt_seguro:
            prompt = prompt_seguro
        self.pendientes[firma] = {
            "id": firma, "sid": sid, "prompt": prompt,
            "referencias": list(referencias), "calidad": calidad,
            "tamano": tamano, "destino": destino}

    def cerrar_pasada(self):
        if self.pendientes:
            raise OlaPendiente()
        if self.perdidos:
            raise RuntimeError(
                "OpenAI no ha devuelto estos planos despues de dos intentos: "
                + ", ".join(sorted(set(self.perdidos)))
                + ". «Poner al dia las imagenes» los vuelve a pedir; lo demas "
                  "no se repaga.")

    # ------------------------------------------------------------ el envio

    def enviar(self, avisar):
        """Manda lo apuntado. El estado se escribe ANTES de crear cada batch.

        Un corte a medias no tumba la tanda: se espera, y la recogida mira por
        la marca si el batch llego a crearse. Lo no enviado se vuelve a apuntar
        en la pasada siguiente.
        """
        imagen = motor()
        cuenta = imagen.cuenta_de_batch()
        self.activo = True
        self.oleada += 1
        self.previstas = max(self.previstas, self.oleada)
        try:
            self._crear(imagen, cuenta)
        except imagen.ErrorPasajero as fallo:
            print(f"[batch] no se pudo enviar, se reintenta: {fallo}", flush=True)
            if not any(f.get("id") for f in self.batches):
                self.oleada -= 1
            self._dormir(avisar, "Sin conexión con OpenAI — reintentando")
        self.pendientes = {}

    def _crear(self, imagen, cuenta):
        for endpoint, jsonl, ids in imagen.trozos_batch(self.pendientes.values()):
            ficha = {"id": None, "marca": uuid.uuid4().hex,
                     "cuenta": imagen.huella_de_cuenta(cuenta), "ids": ids}
            for firma in ids:
                p = self.pendientes[firma]
                self.peticiones[firma] = {
                    k: p[k] for k in ("sid", "calidad", "tamano", "destino")}
            self.batches.append(ficha)
            self.guardar()
            ficha["id"] = imagen.crear_batch(
                endpoint, jsonl, cuenta, {"marca": ficha["marca"]})["id"]
            self.guardar()

    def _dormir(self, avisar, frase):
        """Espera CADA_S avisando a menudo, que es lo que deja «Parar»."""
        fin = time.monotonic() + CADA_S
        while True:
            avisar(frase)
            if time.monotonic() >= fin:
                return
            time.sleep(min(2.0, CADA_S))

    # ---------------------------------------------------------- la recogida

    def recoger(self, proyecto):
        """Recoge los batches terminados. -> True si no queda ninguno en vuelo."""
        imagen = motor()
        for ficha in list(self.batches):
            cuenta = imagen.cuenta_de_batch(ficha.get("cuenta"))
            if not ficha.get("id"):
                # se cayo entre crear el batch y apuntar su id: se busca antes
                # de reenviar. Si no esta, es que no llego a crearse.
                ficha["id"] = imagen.buscar_batch(ficha["marca"], cuenta)
                if not ficha["id"]:
                    self._soltar(ficha)
                    continue
            estado = imagen.consultar_batch(ficha["id"], cuenta)
            if estado["status"] not in imagen.ESTADOS_FINALES:
                continue
            if estado["status"] == "failed":
                self._soltar(ficha)
                raise RuntimeError("OpenAI ha rechazado el batch: " + json.dumps(
                    estado.get("errors"))[:400])
            for linea in imagen.resultados_batch(estado, cuenta):
                # lo que se corto al cancelar no es un fallo del plano
                if (estado["status"] == "cancelled"
                        and (linea.get("response") or {}).get("status_code") != 200):
                    continue
                self._linea(proyecto, ficha, linea)
            if estado["status"] != "cancelled":
                # lo que no ha vuelto (expired) cuenta como un fallo
                for firma in ficha["ids"]:
                    if firma in self.peticiones:
                        self.fallos[firma] = int(self.fallos.get(firma) or 0) + 1
            self._soltar(ficha)
        return not self.batches

    def _soltar(self, ficha):
        for firma in ficha["ids"]:
            self.peticiones.pop(firma, None)
        self.batches.remove(ficha)
        self.guardar()

    def _linea(self, proyecto, ficha, linea):
        firma = linea.get("custom_id")
        peticion = self.peticiones.get(firma)
        if not peticion:
            return                     # ya recogida
        respuesta = linea.get("response") or {}
        cuerpo = respuesta.get("body") or {}
        if respuesta.get("status_code") != 200:
            texto = json.dumps(linea.get("error") or cuerpo).lower()
            if "safety" in texto or "moderation" in texto:
                self.seguridad.append(firma)
            self.fallos[firma] = int(self.fallos.get(firma) or 0) + 1
            print(f"[batch] {peticion['sid']}: {texto[:300]}", flush=True)
        else:
            destino = peticion["destino"]
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with open(destino + ".tmp", "wb") as fh:
                fh.write(base64.b64decode(cuerpo["data"][0]["b64_json"]))
            os.replace(destino + ".tmp", destino)
            with coste.contexto(proyecto, "assets"):
                registro = coste.reportar_openai(
                    cuerpo.get("usage"), peticion["calidad"],
                    imagen_tamano(peticion["tamano"]),
                    unidad=f"escena:{peticion['sid']}",
                    detalle={"envio": "batch", "batch_id": ficha["id"]},
                    factor=coste.DESCUENTO_BATCH)
            self.recibidas[firma] = float((registro or {}).get("usd") or 0.0)
            self.llegadas += 1
        self.peticiones.pop(firma)
        self.guardar()

    # ----------------------------------------------------------- la espera

    def esperar(self, proyecto, avisar, frase=None):
        """Hasta que vuelva la oleada. `avisar` es quien permite «Parar»."""
        while True:
            try:
                if self.recoger(proyecto):
                    return
            except motor().ErrorPasajero as fallo:
                print(f"[batch] se reintenta la consulta: {fallo}", flush=True)
            self._dormir(avisar, frase or self.frase())

    def frase(self):
        return (f"Oleada {self.oleada} de {self.previstas} — esperando a OpenAI "
                f"({self.llegadas} imágenes llegadas)")

    def parar(self):
        """Cancela lo que este en vuelo. Lo que vuelva se recoge la proxima vez."""
        self.activo = False
        self.cancelar()
        if self.batches:
            self.guardar()
        else:
            self.borrar()

    def cancelar(self):
        imagen = motor()
        for ficha in self.batches:
            if ficha.get("id"):
                try:
                    imagen.cancelar_batch(
                        ficha["id"], imagen.cuenta_de_batch(ficha.get("cuenta")))
                except Exception as fallo:                    # noqa: BLE001
                    print(f"[batch] no se pudo cancelar: {fallo}", flush=True)


def imagen_tamano(tamano):
    return motor().TAMANOS[tamano or "apaisado"]


def en_marcha(raiz_proyecto):
    """Si este proyecto tiene una tanda por Batch que no ha terminado."""
    ruta = ruta_de(raiz_proyecto)
    # `exists` primero: en la carpeta de proyectos tambien hay ficheros sueltos
    return (os.path.exists(ruta)
            and bool((medios.leer_json(ruta, {}) or {}).get("activo")))
