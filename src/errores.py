MENSAJE_CUOTA = "Llegué al límite de consultas. Intenta de nuevo más tarde."
MENSAJE_SATURADO = "Los servidores están saturados. Intenta en un momento."
MENSAJE_GENERICO = "Tuve un problema. Revisa tu conexión e intenta otra vez."
ERRORES_SERVIDOR = (500, 502, 503, 504)


def clasificar_error(error: Exception) -> tuple[str, bool]:
    """Devuelve el mensaje para decirle al usuario y si hay que cerrar.

    Cierra cuando reintentar no sirve, como al agotar la cuota.
    """
    codigo = getattr(error, "code", None) or getattr(error, "status_code", None)

    if codigo == 429:
        return MENSAJE_CUOTA, True
    if codigo in ERRORES_SERVIDOR:
        return MENSAJE_SATURADO, False
    return MENSAJE_GENERICO, False
