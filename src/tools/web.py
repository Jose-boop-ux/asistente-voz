import ipaddress
import webbrowser
from urllib.parse import quote_plus, urlparse

from tools.registro import herramienta

ESQUEMAS_PERMITIDOS = ("http", "https")


def _es_ip_local(host: str) -> bool:
    """Indica si el host es una dirección IP de la red local o del equipo."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local


def _normalizar_url(direccion: str) -> str:
    """Agrega https:// si falta y valida que sea una página web normal."""
    direccion = direccion.strip()
    if "://" not in direccion:
        direccion = f"https://{direccion}"

    partes = urlparse(direccion)
    if partes.scheme not in ESQUEMAS_PERMITIDOS:
        raise ValueError("Solo se pueden abrir páginas http o https")

    host = partes.hostname
    if not host or "." not in host:
        raise ValueError("La dirección no parece una página web válida")
    if _es_ip_local(host):
        raise ValueError("No se permiten direcciones de la red local")
    return direccion


@herramienta
def abrir_pagina_web(direccion: str) -> dict:
    """Abre una página web en el navegador del usuario.

    Úsala cuando el usuario pida abrir un sitio, como YouTube, Wikipedia
    o cualquier dirección. Si solo dice el nombre, usa el dominio
    conocido, por ejemplo "youtube.com" o "wikipedia.org".

    Args:
        direccion: Dirección de la página, por ejemplo "youtube.com".
    """
    url = _normalizar_url(direccion)
    webbrowser.open(url)
    return {"abierta": url}


@herramienta
def buscar_en_el_navegador(consulta: str) -> dict:
    """Abre en el navegador los resultados de Google para una búsqueda.

    Úsala cuando el usuario quiera VER los resultados él mismo. Si solo
    quiere saber un dato, usa buscar_en_internet.

    Args:
        consulta: Texto a buscar.
    """
    url = f"https://www.google.com/search?q={quote_plus(consulta)}"
    webbrowser.open(url)
    return {"abierta": url}


@herramienta
def buscar_en_youtube(consulta: str) -> dict:
    """Abre en el navegador los resultados de YouTube para una búsqueda.

    Úsala cuando el usuario pida buscar o poner un video, canción o
    canal en YouTube.

    Args:
        consulta: Lo que se quiere buscar en YouTube.
    """
    url = f"https://www.youtube.com/results?search_query={quote_plus(consulta)}"
    webbrowser.open(url)
    return {"abierta": url}
