"""Las oleadas por Batch, con OpenAI doblado: ni red ni una imagen pagada."""
import base64
import os
import shutil
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="estudio_prueba_lote_")
os.environ["ESTUDIO_SECRETOS"] = os.path.join(TMP, "secretos")
os.environ["ESTUDIO_COSTE_GLOBAL"] = os.path.join(TMP, "coste_global.jsonl")
os.environ["ESTUDIO_ESTADISTICAS"] = os.path.join(TMP, "estadisticas.json")

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.dirname(AQUI))

import lote_imagenes  # noqa: E402
import p6_assets  # noqa: E402

hechas = [0]


def ok(condicion, mensaje):
    if not condicion:
        raise SystemExit("FALLA: " + mensaje)
    hechas[0] += 1


class Doble:
    """El motor de imagen sin red. `romper` son los planos que siempre fallan."""

    TAMANOS = {"apaisado": "1536x1024"}
    ESTADOS_FINALES = ("completed", "failed", "expired", "cancelled")

    class ErrorPasajero(RuntimeError):
        pass

    def __init__(self, romper=()):
        self.romper = set(romper)
        self.batches = {}

    def cuenta_de_batch(self, huella=None):
        return "cuenta"

    def huella_de_cuenta(self, cuenta):
        return "h"

    def trozos_batch(self, peticiones):
        lista = list(peticiones)
        return [("/v1/images/edits", lista, [p["id"] for p in lista])]

    def crear_batch(self, endpoint, lista, cuenta, metadata):
        bid = f"b{len(self.batches) + 1}"
        self.batches[bid] = list(lista)
        return {"id": bid}

    def consultar_batch(self, bid, cuenta):
        return {"id": bid, "status": "completed"}

    def resultados_batch(self, ficha, cuenta):
        for p in self.batches[ficha["id"]]:
            if p["sid"] in self.romper:
                yield {"custom_id": p["id"], "response": {
                    "status_code": 400, "body": {"error": "roto"}}}
                continue
            yield {"custom_id": p["id"], "response": {"status_code": 200, "body": {
                "data": [{"b64_json": base64.b64encode(
                    p["sid"].encode()).decode()}],
                "usage": {"input_tokens": 1000, "output_tokens": 100}}}}


class Proyecto:
    def __init__(self, raiz):
        self.raiz = raiz
        self.id = os.path.basename(raiz)

    def ruta(self, *partes):
        return os.path.join(self.raiz, *partes)


def referencias_falsas(escena, plan, dirs, p, cache, hechas_, anteriores=None,
                       notas=None):
    por_id = {e["id"]: e for e in plan["escenas"]}
    salida = []
    for sid in p6_assets.continuidad_de(escena, anteriores or [], por_id):
        ruta = hechas_.get(sid) or os.path.join(dirs["escenas"], sid + ".png")
        ok(os.path.exists(ruta), f"{escena['id']} se pide sin tener {sid} delante")
        salida.append({"papel": "continuidad", "ruta": ruta})
    return salida


p6_assets._referencias_escena = referencias_falsas
p6_assets._prompt_completo = lambda escena, refs, *a, **k: "plano " + escena["id"]
p6_assets._prompt_sin_narracion = lambda prompt, escena: prompt

escenas, n = [], 0
for sitio, cuantos in (("a", 4), ("b", 2), ("c", 3)):
    for _ in range(cuantos):
        n += 1
        escenas.append({"id": f"S{n:03d}", "set": sitio, "narracion": f"frase {n}",
                        "t_in": n, "t_out": n + 1, "prompt": ""})
plan = {"escenas": escenas, "dependencias": {}}


def correr(nombre, romper=()):
    raiz = os.path.join(TMP, nombre)
    trabajo = os.path.join(raiz, "trabajo")
    dirs = {k: os.path.join(trabajo, k) for k in
            ("escenas", "componentes", "cache", "reparto")}
    for ruta in dirs.values():
        os.makedirs(ruta)
    p = {"calidad": "low", "banco_imagenes": os.path.join(raiz, "banco"),
         "motor_imagen": "openai", "estilo": {}, "cadenas": 0,
         "imagenes_previas": []}
    doble = Doble(romper)
    lote_imagenes.motor = lambda: doble
    proyecto = Proyecto(raiz)
    lote = lote_imagenes.Lote(raiz)
    resultados = {}
    for _ in range(20):
        if lote.batches:
            ok(lote.recoger(proyecto), "el batch doblado ya esta terminado")
        try:
            p6_assets._generar_escenas(
                plan, dirs, p, trabajo, lambda u: True, None, resultados,
                lambda *a, **k: None, lote=lote)
            return doble, lote, resultados, dirs
        except lote_imagenes.OlaPendiente:
            lote.enviar(lambda frase: None)
            # como tras un reinicio: se sigue desde lo que hay en disco
            lote = lote_imagenes.Lote(raiz)
            ok(lote.batches and lote.batches[0]["id"], "el id queda en disco")
            ok(lote_imagenes.en_marcha(raiz), "la tanda consta en marcha")
    raise SystemExit("FALLA: la tanda no termina")


doble, lote, resultados, dirs = correr("bien")
tamanos = [len(b) for b in doble.batches.values()]
ok(tamanos == [3, 3, 2, 1], f"oleadas {tamanos}")
ok(len(resultados) == 9, "los nueve planos estan")
for escena in escenas:
    with open(os.path.join(dirs["escenas"], escena["id"] + ".png")) as fh:
        ok(fh.read() == escena["id"], "cada plano lleva su imagen")
ok(len(lote.recibidas) == 9, "nueve recibidas")
with open(os.path.join(TMP, "bien", "coste.jsonl")) as fh:
    apuntes = [l for l in fh if '"batch"' in l]
ok(len(apuntes) == 9, f"nueve apuntes de gasto por Batch, hay {len(apuntes)}")

try:
    correr("roto", romper={"S001"})
    raise SystemExit("FALLA: un plano que falla dos veces tiene que avisar")
except RuntimeError as fallo:
    ok("S001" in str(fallo), "el aviso nombra el plano")

# ------------------------------------------------------------------ la API
import types  # noqa: E402

import app  # noqa: E402
from nucleo.trabajos import Cancelado  # noqa: E402

raiz = os.path.join(TMP, "api")
ctx = types.SimpleNamespace(id="api", proyecto=Proyecto(raiz))
app.contexto = lambda pid: ctx

for cuerpo in ({"tanda": "voz", "envio": "batch"},
               {"tanda": "video", "envio": "batch", "modo": "todo"},
               {"tanda": "video", "envio": "otro"}):
    try:
        app.generar_video("api", cuerpo)
        raise SystemExit(f"FALLA: {cuerpo} tenia que dar 400")
    except app.ErrorApi as fallo:
        ok(fallo.codigo == 400, f"{cuerpo}: 400")

cancelados = []
doble = Doble()
doble.consultar_batch = lambda bid, cuenta: {"id": bid, "status": "in_progress"}
doble.cancelar_batch = lambda bid, cuenta: cancelados.append(bid)
lote_imagenes.motor = lambda: doble


def una_pasada(avisar, ctx_, paso, unidades, opciones):
    opciones["lote"].pedir("S001", "firma", "p", "p", [], "low", "apaisado",
                           os.path.join(raiz, "banco", "firma.png"))
    opciones["lote"].cerrar_pasada()


def avisar_y_parar(valor, mensaje="", publico=None):
    ok("Oleada 1 de 1" in publico, "la barra dice la oleada")
    ok(app._lotes().en_marcha(raiz), "consta en marcha mientras espera")
    app._trabajo_activo = lambda *a: None
    ctx.estado = types.SimpleNamespace(estado_de=lambda paso: "listo")
    try:
        app.lanzar_paso(ctx, "assets", ["escena:S001"])
        raise SystemExit("FALLA: regenerar mientras espera tenia que dar 409")
    except app.ErrorApi as fallo:
        ok(fallo.codigo == 409 and "OpenAI" in fallo.mensaje, "409 con motivo")
    raise Cancelado("parar")


app._correr_paso = una_pasada
try:
    app._correr_planos_batch(avisar_y_parar, ctx, "assets", None, {})
    raise SystemExit("FALLA: «Parar» tiene que cortar la tanda")
except Cancelado:
    pass
ok(cancelados == ["b1"], "«Parar» cancela el batch en OpenAI")
ok(not app._lotes().en_marcha(raiz), "parada ya no bloquea")

app._planos_previstos = lambda c: {"con_imagen": 100}
app._imagenes_ya_generadas = lambda c, planos: 0
ctx.estado = types.SimpleNamespace(params=lambda paso: {"calidad": "low"})
coste_previsto = app._coste_previsto(ctx, ["video"])
ok(abs(coste_previsto["usd_por_generar_batch"] * 2
       - coste_previsto["usd_por_generar"]) < 0.01, "Batch cuesta la mitad")

# ------------------------------------------------- cortes de red y pago doble
lote_imagenes.CADA_S = 0


def preparar(nombre, doble_):
    lote_imagenes.motor = lambda: doble_
    raiz_ = os.path.join(TMP, nombre)
    lote = lote_imagenes.Lote(raiz_)
    lote.pedir("S001", "firma", "p", "p", [], "low", "apaisado",
               os.path.join(raiz_, "banco", "firma.png"))
    return raiz_, lote


def cortado(veces, real, doble_):
    quedan = [veces]

    def llamada(*args):
        if quedan[0]:
            quedan[0] -= 1
            raise doble_.ErrorPasajero("sin red")
        return real(*args)
    return llamada


doble = Doble()
doble.consultar_batch = cortado(3, doble.consultar_batch, doble)
raiz, lote = preparar("corte", doble)
lote.enviar(lambda frase: None)
lote.esperar(Proyecto(raiz), lambda frase: None)
ok(lote.llegadas == 1, "tres cortes al consultar no tumban la tanda")

doble = Doble()
doble.crear_batch = cortado(1, doble.crear_batch, doble)
doble.buscar_batch = lambda marca, cuenta: None
raiz, lote = preparar("envio", doble)
lote.enviar(lambda frase: None)
ok(lote.oleada == 0, "un envio fallido no cuenta como oleada")
lote.esperar(Proyecto(raiz), lambda frase: None)
ok(not lote.batches and not lote.fallos, "lo no enviado no cuenta como fallo")

orden = []
doble = Doble()
estados = ["cancelling", "cancelled"]
doble.consultar_batch = lambda bid, cuenta: (
    orden.append("consulta") or {"id": bid, "status": estados.pop(0)})
doble.cancelar_batch = lambda bid, cuenta: orden.append("cancela")
raiz, lote = preparar("parado", doble)
lote.enviar(lambda frase: None)
app._correr_paso = lambda *a: orden.append("genera")
app._correr_planos(lambda *a, **k: None,
                   types.SimpleNamespace(proyecto=Proyecto(raiz)),
                   "assets", None, {})
ok(orden == ["cancela", "consulta", "consulta", "genera"],
   f"en directo no se genera hasta que el batch se cierra: {orden}")
ok(os.path.exists(os.path.join(raiz, "banco", "firma.png")),
   "lo que llego del batch cancelado se recoge")

app.contexto = lambda pid: types.SimpleNamespace(proyecto=Proyecto(raiz))
lote.activo = True
lote.guardar()
try:
    app.generar_pestana("x", "video", {})
    raise SystemExit("FALLA: la ruta de pestana tenia que dar 409")
except app.ErrorApi as fallo:
    ok(fallo.codigo == 409, "la ruta de pestana tambien bloquea")

shutil.rmtree(TMP, ignore_errors=True)
print(f"OK: {hechas[0]} comprobaciones pasan")
