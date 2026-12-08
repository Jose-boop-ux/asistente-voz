import ctypes

from tools.registro import herramienta

VK_SILENCIAR = 0xAD
VK_BAJAR = 0xAE
VK_SUBIR = 0xAF
KEYEVENTF_KEYUP = 0x0002
PUNTOS_POR_PULSACION = 2
MAX_PULSACIONES = 50


def _pulsar(tecla: int, veces: int = 1) -> None:
    """Simula pulsar una tecla multimedia de Windows."""
    for _ in range(veces):
        ctypes.windll.user32.keybd_event(tecla, 0, 0, 0)
        ctypes.windll.user32.keybd_event(tecla, 0, KEYEVENTF_KEYUP, 0)


@herramienta
def ajustar_volumen(accion: str, cantidad: int) -> dict:
    """Sube, baja o silencia el volumen del computador.

    Úsala cuando el usuario pida cambiar el volumen. Si no dice cuánto,
    usa 10 como cantidad.

    Args:
        accion: "subir", "bajar" o "silenciar" (silenciar alterna el silencio).
        cantidad: Puntos de volumen a mover al subir o bajar, de 0 a 100.
    """
    accion = accion.lower().strip()

    if accion == "silenciar":
        _pulsar(VK_SILENCIAR)
        return {"hecho": "silencio alternado"}

    if accion not in ("subir", "bajar"):
        raise ValueError("La acción debe ser subir, bajar o silenciar")

    pulsaciones = max(1, min(cantidad // PUNTOS_POR_PULSACION, MAX_PULSACIONES))
    tecla = VK_SUBIR if accion == "subir" else VK_BAJAR
    _pulsar(tecla, pulsaciones)
    return {"hecho": accion, "puntos": pulsaciones * PUNTOS_POR_PULSACION}
