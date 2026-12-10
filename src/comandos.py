import re
import unicodedata
from collections.abc import Callable

from tools.aplicaciones import abrir_aplicacion
from tools.calculadora import calcular
from tools.tiempo import obtener_fecha_hora
from tools.volumen import ajustar_volumen
from tools.web import (
    abrir_pagina_web,
    buscar_en_el_navegador,
    buscar_en_youtube,
)

Orden = Callable[[], str]

MAX_PALABRAS = 14

SITIOS = {
    "youtube": "youtube.com",
    "google": "google.com",
    "gmail": "mail.google.com",
    "wikipedia": "es.wikipedia.org",
    "facebook": "facebook.com",
    "instagram": "instagram.com",
    "twitter": "x.com",
    "github": "github.com",
    "linkedin": "linkedin.com",
    "netflix": "netflix.com",
    "whatsapp web": "web.whatsapp.com",
    "google maps": "maps.google.com",
    "traductor": "translate.google.com",
}

VERBOS_ABRIR = ("abre", "abrir", "abreme", "ejecuta", "ejecutar", "lanza", "lanzar")
VERBOS_VIDEO = ("busca", "buscar", "pon", "poner", "reproduce", "reproducir")
VERBOS_SUBIR = ("sube", "subir", "aumenta", "aumentar")
VERBOS_BAJAR = ("baja", "bajar", "reduce", "reducir", "disminuye", "disminuir")
VERBOS_SILENCIO = ("silencia", "silenciar", "mutea", "mutear")
VERBOS_CONOCIDOS = (
    *VERBOS_ABRIR,
    *VERBOS_VIDEO,
    *VERBOS_SUBIR,
    *VERBOS_BAJAR,
    *VERBOS_SILENCIO,
)

PUNTOS_POCO = 6
PUNTOS_NORMAL = 10
PUNTOS_MUCHO = 30

FRASES_HORA = {
    "que hora es",
    "que hora es ahora",
    "que hora es en este momento",
    "cual es la hora",
    "dime la hora",
    "me dices la hora",
    "me puedes decir la hora",
    "la hora",
    "hora actual",
}
FRASES_FECHA = {
    "que dia es",
    "que dia es hoy",
    "que fecha es",
    "que fecha es hoy",
    "cual es la fecha",
    "cual es la fecha de hoy",
    "dime la fecha",
    "fecha de hoy",
    "a cuantos estamos",
}

REEMPLAZOS_MATEMATICOS = (
    (r"\bdividido\s+(?:entre|por)\b", "/"),
    (r"\bentre\b", "/"),
    (r"\bpor\b", "*"),
    (r"\bx\b", "*"),
    (r"\bveces\b", "*"),
    (r"\bmas\b", "+"),
    (r"\bmenos\b", "-"),
    (r"\belevado a\b", "**"),
)

_RE_CORTESIA_INICIO = re.compile(
    r"^(?:(?:oye|hey|ey|ok)\s+)?(?:asistente\s+)?(?:por favor\s+)?"
)
_RE_ADORNOS_VIDEO = re.compile(
    r"^(?:me\s+)?(?:(?:el|la|un|una|unos|unas)\s+)?(?:videos?\s+(?:de\s+)?)?"
)
_RE_ABRIR = re.compile(
    r"^(?:abre|abrir|abreme|ejecuta|ejecutar|lanza|lanzar)\s+(?:me\s+)?(.+)$"
)
_RE_DOMINIO = re.compile(r"^[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/\S*)?$")
_RE_CALCULO = re.compile(
    r"^(?:cuanto es|cuanto son|cuanto da|dime cuanto es|calcula|calcular|resuelve)"
    r"\s+(.+)$"
)
_RE_SOLO_MATEMATICA = re.compile(r"^[\d\s+\-*/().]+$")
_RE_NAVEGADOR = re.compile(
    r"^(?:busca|buscar)\s+en\s+(?:el\s+navegador|google)\s+(.+)$"
)
_RE_CONECTORES = re.compile(
    r"\s+(?:y luego|y despues|y tambien|y ademas|luego|despues|y)\s+"
)


def _normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni signos, listo para comparar con reglas."""
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    sin_tildes = "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
    solo_utiles = re.sub(r"[^\w\s+\-*/.,()]", " ", sin_tildes)
    sin_comas = re.sub(r",(?!\d)", " ", solo_utiles)
    return " ".join(sin_comas.split()).strip(" .")


def _preparar(texto: str) -> str:
    """Normaliza y quita cortesías como 'por favor' o 'oye asistente'."""
    t = _RE_CORTESIA_INICIO.sub("", _normalizar(texto))
    return re.sub(r"\s+por favor$", "", t).strip()


def _limpiar_objetivo(objetivo: str) -> str:
    """Quita artículos y palabras como 'página de' o 'programa de'."""
    objetivo = re.sub(r"^(?:el|la|los|las|un|una|mi)\s+", "", objetivo)
    objetivo = re.sub(
        r"^(?:pagina web|pagina|sitio web|sitio|web|aplicacion|programa|app)"
        r"\s+(?:de\s+|del\s+)?",
        "",
        objetivo,
    )
    return re.sub(r"^(?:el|la|los|las)\s+", "", objetivo).strip()


def _hora_hablada(hora: str) -> str:
    """Convierte '23:12' en 'Son las 11 y 12 de la noche.'"""
    horas, minutos = (int(parte) for parte in hora.split(":"))
    h12 = horas % 12 or 12
    if horas < 6:
        periodo = "madrugada"
    elif horas < 12:
        periodo = "mañana"
    elif horas < 19:
        periodo = "tarde"
    else:
        periodo = "noche"

    inicio = "Es la" if h12 == 1 else "Son las"
    numero = "una" if h12 == 1 else str(h12)
    detalle = f"{numero} en punto" if minutos == 0 else f"{numero} y {minutos}"
    return f"{inicio} {detalle} de la {periodo}."


def _formatear_numero(valor) -> str:
    """Quita decimales inútiles y usa coma decimal para que se oiga bien."""
    if isinstance(valor, float):
        valor = round(valor, 4)
        if valor.is_integer():
            valor = int(valor)
    return str(valor).replace(".", ",")


def _puntos_de_volumen(t: str) -> int:
    if "poco" in t:
        return PUNTOS_POCO
    if "mucho" in t or "bastante" in t:
        return PUNTOS_MUCHO
    return PUNTOS_NORMAL


def _decir_fecha() -> str:
    datos = obtener_fecha_hora()
    return f"Hoy es {datos['dia_semana']} {datos['fecha']}."


def _orden_youtube(t: str) -> Orden | None:
    palabras = t.split()
    if "youtube" not in palabras or palabras[0] not in VERBOS_VIDEO:
        return None

    sin_youtube = " ".join(re.sub(r"\b(?:en )?youtube\b", " ", t).split())
    _, _, consulta = sin_youtube.partition(" ")
    consulta = _RE_ADORNOS_VIDEO.sub("", consulta).strip()
    if not consulta:
        return None

    def ejecutar() -> str:
        resultado = buscar_en_youtube(consulta)
        if "error" in resultado:
            return "No pude abrir YouTube."
        return f"Buscando {consulta} en YouTube."

    return ejecutar


def _orden_abrir(t: str) -> Orden | None:
    coincidencia = _RE_ABRIR.match(t)
    if not coincidencia:
        return None

    objetivo = _limpiar_objetivo(coincidencia.group(1))
    if not objetivo or " y " in f" {objetivo} ":
        return None

    def ejecutar() -> str:
        sitio = SITIOS.get(objetivo)
        if sitio is None and _RE_DOMINIO.match(objetivo):
            sitio = objetivo
        if sitio:
            resultado = abrir_pagina_web(sitio)
            if "error" in resultado:
                return "No pude abrir esa página."
            return f"Abriendo {objetivo}."

        resultado = abrir_aplicacion(objetivo)
        if "error" in resultado:
            sugerencias = resultado.get("sugerencias") or []
            if sugerencias:
                opciones = " o ".join(sugerencias)
                return f"No encontré {objetivo}. ¿Quisiste decir {opciones}?"
            return f"No encontré {objetivo} en este equipo."
        return f"Abriendo {resultado.get('abierta', objetivo)}."

    return ejecutar


def _orden_volumen(t: str) -> Orden | None:
    primera = t.split()[0]

    if primera in VERBOS_SILENCIO or t.startswith("quita el sonido"):

        def silenciar() -> str:
            resultado = ajustar_volumen("silenciar", 0)
            if "error" in resultado:
                return "No pude cambiar el volumen."
            return "Listo, alterné el silencio."

        return silenciar

    sube = primera in VERBOS_SUBIR
    baja = primera in VERBOS_BAJAR
    if not (sube or baja) or not re.search(r"\b(?:volumen|sonido|audio)\b", t):
        return None

    puntos = _puntos_de_volumen(t)

    def ajustar() -> str:
        resultado = ajustar_volumen("subir" if sube else "bajar", puntos)
        if "error" in resultado:
            return "No pude cambiar el volumen."
        return "Subiendo el volumen." if sube else "Bajando el volumen."

    return ajustar


def _orden_hora_fecha(t: str) -> Orden | None:
    if t in FRASES_HORA:
        return lambda: _hora_hablada(obtener_fecha_hora()["hora"])
    if t in FRASES_FECHA:
        return _decir_fecha
    return None


def _orden_calculo(t: str) -> Orden | None:
    coincidencia = _RE_CALCULO.match(t)
    if not coincidencia:
        return None

    expresion = coincidencia.group(1)
    for patron, simbolo in REEMPLAZOS_MATEMATICOS:
        expresion = re.sub(patron, simbolo, expresion)
    expresion = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", expresion)
    expresion = expresion.replace(",", ".")

    es_cuenta = re.search(r"\d", expresion) and re.search(r"[+\-*/]", expresion)
    if not es_cuenta or not _RE_SOLO_MATEMATICA.match(expresion):
        return None

    def ejecutar() -> str:
        resultado = calcular(expresion)
        if "error" in resultado:
            return "No se puede calcular eso."
        return f"El resultado es {_formatear_numero(resultado['resultado'])}."

    return ejecutar


def _orden_navegador(t: str) -> Orden | None:
    coincidencia = _RE_NAVEGADOR.match(t)
    if not coincidencia:
        return None

    consulta = coincidencia.group(1)

    def ejecutar() -> str:
        resultado = buscar_en_el_navegador(consulta)
        if "error" in resultado:
            return "No pude abrir el navegador."
        return f"Buscando {consulta} en Google."

    return ejecutar


REGLAS = (
    _orden_youtube,
    _orden_abrir,
    _orden_volumen,
    _orden_hora_fecha,
    _orden_calculo,
    _orden_navegador,
)


def _interpretar(t: str) -> Orden | None:
    """Devuelve la orden que corresponde a la frase, sin ejecutarla."""
    for regla in REGLAS:
        orden = regla(t)
        if orden is not None:
            return orden
    return None


def _interpretar_compuesta(t: str) -> list[Orden] | None:
    """Entiende frases como 'abre YouTube y la página de Wikipedia'.

    Solo devuelve algo si TODAS las partes se entienden, para no dejar
    una orden a medias.
    """
    partes = [p.strip() for p in _RE_CONECTORES.split(t) if p.strip()]
    if len(partes) < 2:
        return None

    primera = partes[0].split()[0]
    verbo = primera if primera in VERBOS_ABRIR else None

    ordenes = []
    for parte in partes:
        orden = _interpretar(parte)
        if orden is None and verbo and parte.split()[0] not in VERBOS_CONOCIDOS:
            orden = _interpretar(f"{verbo} {parte}")
        if orden is None:
            return None
        ordenes.append(orden)
    return ordenes


def resolver_comando(texto: str) -> str | None:
    """Ejecuta la orden si es una conocida y devuelve lo que hay que decir.

    Devuelve None si no es una orden local, para que responda Gemini.
    """
    t = _preparar(texto)
    if not t or len(t.split()) > MAX_PALABRAS:
        return None

    orden = _interpretar(t)
    if orden is not None:
        return orden()

    ordenes = _interpretar_compuesta(t)
    if not ordenes:
        return None
    return " ".join(orden() for orden in ordenes)
