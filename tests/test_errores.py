import main
from errores import clasificar_error


class ErrorFalso(Exception):
    def __init__(self, codigo):
        super().__init__(f"error {codigo}")
        self.code = codigo


def test_cuota_agotada_pide_cerrar():
    mensaje, cerrar = clasificar_error(ErrorFalso(429))

    assert "límite" in mensaje
    assert cerrar is True


def test_servidor_saturado_permite_reintentar():
    mensaje, cerrar = clasificar_error(ErrorFalso(503))

    assert "saturado" in mensaje
    assert cerrar is False


def test_error_desconocido_da_mensaje_generico():
    mensaje, cerrar = clasificar_error(ValueError("algo"))

    assert "problema" in mensaje
    assert cerrar is False


def test_avisar_usa_la_voz_local_si_elevenlabs_falla(monkeypatch, capsys):
    locales = []

    def voz_rota(texto):
        raise RuntimeError("sin voz")

    monkeypatch.setattr(main, "hablar", voz_rota)
    monkeypatch.setattr(main, "decir_local", locales.append)

    main.avisar("Hola")

    assert "Hola" in capsys.readouterr().out
    assert locales == ["Hola"]
