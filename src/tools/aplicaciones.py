import difflib
import os
import unicodedata
from pathlib import Path
from subprocess import Popen

from config import APLICACIONES_PERMITIDAS
from tools.registro import herramienta

_RUTA_MENU = Path("Microsoft") / "Windows" / "Start Menu" / "Programs"
CARPETAS_INICIO = (
    Path(os.environ.get("ProgramData", "C:/ProgramData")) / _RUTA_MENU,
    Path(os.environ.get("APPDATA", "")) / _RUTA_MENU,
)
PALABRAS_EXCLUIDAS = (
    "desinstal",
    "uninstall",
    "readme",
    "leeme",
    "ayuda",
    "manual",
)
LARGO_MINIMO = 3
UMBRAL_PARECIDO = 0.75


def _normalizar(texto: str) -> str:
    """Pasa a minúsculas y quita tildes para comparar nombres."""
    descompuesto = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
    return sin_tildes.lower().strip()


def _descubrir_aplicaciones() -> dict[str, str]:
    """Lee los accesos directos del menú Inicio y devuelve nombre -> ruta."""
    encontradas = {}
    for carpeta in CARPETAS_INICIO:
        if not carpeta.is_dir():
            continue
        for acceso in carpeta.rglob("*.lnk"):
            nombre = _normalizar(acceso.stem)
            if any(palabra in nombre for palabra in PALABRAS_EXCLUIDAS):
                continue
            encontradas.setdefault(nombre, str(acceso))
    return encontradas


def _buscar_coincidencia(nombre: str, indice: dict[str, str]) -> str | None:
    """Encuentra la aplicación cuyo nombre más se parece al pedido."""
    pedido = _normalizar(nombre)
    if len(pedido) < LARGO_MINIMO:
        return None
    if pedido in indice:
        return pedido

    contienen = [clave for clave in indice if pedido in clave]
    if contienen:
        return min(contienen, key=len)

    parecidas = difflib.get_close_matches(pedido, indice, n=1, cutoff=UMBRAL_PARECIDO)
    return parecidas[0] if parecidas else None


def _iniciar(ruta: str) -> None:
    """Abre un acceso directo con el programa asociado de Windows."""
    os.startfile(ruta)


@herramienta
def abrir_aplicacion(nombre: str) -> dict:
    """Abre una aplicación instalada en el computador del usuario.

    Úsala cuando el usuario pida abrir un programa, como Chrome, Spotify,
    Word, Visual Studio Code o la calculadora. Si no la encuentra,
    devuelve sugerencias de nombres parecidos.

    Args:
        nombre: Nombre de la aplicación, por ejemplo "chrome".
    """
    pedido = _normalizar(nombre)

    manuales = {_normalizar(k): v for k, v in APLICACIONES_PERMITIDAS.items()}
    if pedido in manuales:
        Popen(manuales[pedido])
        return {"abierta": pedido}

    indice = _descubrir_aplicaciones()
    clave = _buscar_coincidencia(nombre, indice)
    if clave is None:
        return {
            "error": "No encontré esa aplicación",
            "sugerencias": difflib.get_close_matches(pedido, indice, n=3, cutoff=0.4),
        }

    _iniciar(indice[clave])
    return {"abierta": clave}
