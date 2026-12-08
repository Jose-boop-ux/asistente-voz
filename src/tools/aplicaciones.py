import unicodedata
from subprocess import Popen

from config import APLICACIONES_PERMITIDAS
from tools.registro import herramienta


def _normalizar(texto: str) -> str:
    """Pasa a minúsculas y quita tildes para comparar nombres."""
    descompuesto = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
    return sin_tildes.lower().strip()


@herramienta
def abrir_aplicacion(nombre: str) -> dict:
    """Abre una aplicación del computador que esté en la lista autorizada.

    Úsala cuando el usuario pida abrir un programa. Solo funciona con las
    aplicaciones autorizadas; si el nombre no está, devuelve cuáles hay.

    Args:
        nombre: Nombre de la aplicación, por ejemplo "calculadora".
    """
    permitidas = {
        _normalizar(clave): comando
        for clave, comando in APLICACIONES_PERMITIDAS.items()
    }
    comando = permitidas.get(_normalizar(nombre))

    if comando is None:
        return {
            "error": "Esa aplicación no está autorizada",
            "disponibles": sorted(APLICACIONES_PERMITIDAS),
        }

    Popen(comando)
    return {"abierta": nombre}
