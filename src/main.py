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


def procesar_turno(cerebro: Cerebro, sesion_id: int) -> bool:
    """Ejecuta un turno completo. Devuelve False si el usuario quiere salir."""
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
    avisar("Hola, soy tu asistente de voz. ¿En qué te puedo ayudar?")

    errores_seguidos = 0
    continuar = True

    while continuar:
        try:
            continuar = procesar_turno(cerebro, sesion_id)
            errores_seguidos = 0
        except Exception as error:
            errores_seguidos += 1
            log.exception("Error en el turno (%s seguidos)", errores_seguidos)
            mensaje, cerrar = clasificar_error(error)
            avisar(mensaje)
            if cerrar or errores_seguidos >= MAX_ERRORES_SEGUIDOS:
                print("Cerrando el asistente.")
                break

    log.info("Sesión %s terminada", sesion_id)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAsistente detenido.")
        log.info("Detenido por el usuario")
