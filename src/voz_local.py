import pyttsx3

from logger import obtener_logger

log = obtener_logger("voz_local")

PALABRAS_ESPANOL = ("spanish", "español", "es-")


def _elegir_voz(voces):
    """Elige una voz en español; devuelve None si no hay ninguna."""
    for voz in voces:
        descripcion = f"{voz.name}{voz.id}".lower()
        if any(palabra in descripcion for palabra in PALABRAS_ESPANOL):
            return voz
    return None


def decir_local(texto: str) -> None:
    """Dice el texto con la voz instalada en Windows (funciona sin internet)."""
    try:
        motor = pyttsx3.init()
        voz = _elegir_voz(motor.getProperty("voices"))
        if voz:
            motor.setProperty("voice", voz.id)
        else:
            log.warning("No hay voz en español instalada; uso la predeterminada")
        motor.say(texto)
        motor.runAndWait()
    except Exception:
        log.exception("Tampoco funcionó la voz local")
