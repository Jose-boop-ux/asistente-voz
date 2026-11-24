from google import genai
from google.genai import types

from config import GEMINI_API_KEY, GEMINI_MODEL, MAX_BUSQUEDAS_SESION
from tools.registro import herramienta

INSTRUCION = (
    "Responde en español, de forma breve y clara (máximo tres frases), "
    "con datos verificados en la búsqueda. Si no encuentra información "
    "confiable, dilo."
)

_busquedas_realizadas = 0


def _extraer_fuentes(respuesta) -> list[str]:
    """Obtiene los nombres de la fuente que usó la busqueda (máximo 3)."""
    fuentes = set()
    for candidato in respuesta.candidates or []:
        metadatos = candidato.grounding_metadata
        if not metadatos:
            continue
        for fragmento in metadatos.grounding_chunks or []:
            if fragmento.web and fragmento.web.title:
                fuentes.add(fragmento.web.title)
    return sorted(fuentes)[:3]


def _consultar(consulta: str) -> dict:
    """Hace una consulta en Gemini con la busqueda de Google activada."""
    cliente = genai.Client(api_key=GEMINI_API_KEY)
    respuesta = cliente.models.generate_content(
        model=GEMINI_MODEL,
        contents=consulta,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCION,
            tools=[types.Tool(google_search=types.GoogleSearch())],
        ),
    )
    return {
        "respuesta": respuesta.text or "",
        "fuentes": _extraer_fuentes(respuesta),
    }


@herramienta
def buscar_en_internet(consulta: str) -> dict:
    """Busca información actual en internet y devuelve un resumen con fuentes.

    Úsala para noticias, resultados deportivos, precios, tasas de cambio,
    clima o cualquier dato reciente que pueda  haber cambios. No la uses
    para cálculos ni para la fecha y hora, que tienen sus propias
    herramientas.

    Args:
        consulta: Lo que se requiere buscar, escrito como una pregunta clara.
    """
    global _busquedas_realizadas
    if _busquedas_realizadas >= MAX_BUSQUEDAS_SESION:
        raise RuntimeError("Se alcanzó el límite de busquedas de esta sesión")
    _busquedas_realizadas += 1
    return _consultar(consulta)
