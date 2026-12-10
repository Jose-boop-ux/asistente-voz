from dataclasses import dataclass

from audio.microfono import grabar
from comandos import resolver_comando
from config import MENSAJES_CONTEXTO
from database.db import (
    crear_sesion,
    guardar_mensaje,
    iniciar_bd,
    obtener_historial,
)
from errores import clasificar_error
from logger import obtener_logger
from services.elevenlabs_service import hablar, transcribir
from services.gemini_service import Cerebro
from voz_local import decir_local

log = obtener_logger("asistente")

PALABRAS_SALIDA = {"salir", "adiós", "adios", "chao", "hasta luego"}
MAX_ERRORES_SEGUIDOS = 3
MENSAJE_MODO_LOCAL = (
    "Llegué al límite de consultas. Sigo atendiendo órdenes locales, "
    "como abrir programas."
)
MENSAJE_SOLO_LOCAL = (
    "Mi cerebro en la nube llegó a su límite, pero puedo ejecutar órdenes "
    "como abrir programas."
)


@dataclass
class Estado:
    """Datos que cambian durante la sesión."""

    nube_agotada: bool = False


def es_salida(texto: str) -> bool:
    """Indica si el texto es una despedida."""
    return texto.lower().strip(" .,!¡¿?") in PALABRAS_SALIDA


def decir(texto: str) -> None:
    """Dice el texto con ElevenLabs; si falla, usa la voz local de Windows."""
    try:
        hablar(texto)
    except Exception:
        log.exception("Falló la voz de ElevenLabs; uso la voz local")
        decir_local(texto)


def avisar(mensaje: str) -> None:
    """Muestra un mensaje y lo dice en voz alta."""
    print(f"Asistente: {mensaje}")
    decir(mensaje)


def cargar_contexto() -> list[dict]:
    """Recupera mensajes de sesiones anteriores, sin las despedidas."""
    historial = obtener_historial(MENSAJES_CONTEXTO)
    return [
        m
        for m in historial
        if not (m["rol"] == "usuario" and es_salida(m["contenido"]))
    ]


def procesar_turno(
    cerebro: Cerebro, sesion_id: int, estado: Estado | None = None
) -> bool:
    """Ejecuta un turno completo. Devuelve False si el usuario quiere salir."""
    estado = estado or Estado()
    audio = grabar()
    texto = transcribir(audio) if audio else ""

    if not texto:
        print("No te escuché, intenta de nuevo.")
        return True

    print(f"Tú: {texto}")
    guardar_mensaje(sesion_id, "usuario", texto)

    if es_salida(texto):
        decir("Hasta luego.")
        return False

    respuesta = resolver_comando(texto)
    if respuesta is not None:
        log.info("Orden resuelta localmente, sin consultar a Gemini")
    elif estado.nube_agotada:
        avisar(MENSAJE_SOLO_LOCAL)
        return True
    else:
        respuesta = cerebro.responder(texto)

    print(f"Asistente: {respuesta}")
    guardar_mensaje(sesion_id, "asistente", respuesta)
    decir(respuesta)
    return True


def main() -> None:
    iniciar_bd()
    contexto = cargar_contexto()
    sesion_id = crear_sesion()
    log.info(
        "Sesión %s iniciada con %s mensajes de contexto",
        sesion_id,
        len(contexto),
    )

    cerebro = Cerebro(contexto)
    estado = Estado()
    avisar("Hola, soy tu asistente de voz. ¿En qué te puedo ayudar?")

    errores_seguidos = 0
    continuar = True

    while continuar:
        try:
            continuar = procesar_turno(cerebro, sesion_id, estado)
            errores_seguidos = 0
        except Exception as error:
            log.exception("Error en el turno")
            mensaje, cuota_agotada = clasificar_error(error)
            if cuota_agotada:
                estado.nube_agotada = True
                errores_seguidos = 0
                avisar(MENSAJE_MODO_LOCAL)
                continue

            errores_seguidos += 1
            avisar(mensaje)
            if errores_seguidos >= MAX_ERRORES_SEGUIDOS:
                print("Cerrando el asistente.")
                break

    log.info("Sesión %s terminada", sesion_id)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAsistente detenido.")
        log.info("Detenido por el usuario")
