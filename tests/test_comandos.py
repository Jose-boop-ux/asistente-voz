import pytest

import comandos
import main


@pytest.fixture
def llamadas(monkeypatch):
    """Reemplaza las herramientas por espías que anotan cómo las llamaron."""
    registro = []

    def espia(etiqueta):
        def funcion(*argumentos):
            registro.append((etiqueta, *argumentos))
            return {"hecho": True}

        return funcion

    herramientas = {
        "abrir_aplicacion": "app",
        "abrir_pagina_web": "web",
        "buscar_en_youtube": "youtube",
        "buscar_en_el_navegador": "navegador",
        "ajustar_volumen": "volumen",
    }
    for atributo, etiqueta in herramientas.items():
        monkeypatch.setattr(comandos, atributo, espia(etiqueta))
    return registro


@pytest.mark.parametrize(
    "frase, esperado",
    [
        ("Abre Chrome", [("app", "chrome")]),
        ("Por favor, abre la calculadora.", [("app", "calculadora")]),
        (
            "Abre el programa de Visual Studio Code",
            [("app", "visual studio code")],
        ),
        ("Abre YouTube", [("web", "youtube.com")]),
        ("Abre la página de Wikipedia", [("web", "es.wikipedia.org")]),
        ("Abre github.com", [("web", "github.com")]),
        (
            "Busca en YouTube recetas de arepas",
            [("youtube", "recetas de arepas")],
        ),
        ("Busca en YouTube Tom y Jerry", [("youtube", "tom y jerry")]),
        ("Reproduce un video de gatos en YouTube", [("youtube", "gatos")]),
        (
            "Busca en Google clima en Maracay",
            [("navegador", "clima en maracay")],
        ),
        ("Sube el volumen", [("volumen", "subir", 10)]),
        ("Baja un poco el volumen", [("volumen", "bajar", 6)]),
        ("Sube mucho el volumen", [("volumen", "subir", 30)]),
        ("Silencia el sonido", [("volumen", "silenciar", 0)]),
        (
            "Abre YouTube y la página de Wikipedia",
            [("web", "youtube.com"), ("web", "es.wikipedia.org")],
        ),
        (
            "Abre Chrome y la calculadora",
            [("app", "chrome"), ("app", "calculadora")],
        ),
    ],
)
def test_las_ordenes_se_resuelven_localmente(llamadas, frase, esperado):
    respuesta = comandos.resolver_comando(frase)

    assert respuesta is not None
    assert llamadas == esperado


@pytest.mark.parametrize(
    "frase",
    [
        "Hola, ¿cómo estás?",
        "¿Cuál es la capital de Francia?",
        "Busca las noticias de hoy",
        "Cuánto es trescientos por doce",
        "Abre Chrome y busca gatos",
        "¿A qué hora es la reunión?",
    ],
)
def test_lo_demas_se_deja_para_gemini(llamadas, frase):
    assert comandos.resolver_comando(frase) is None
    assert llamadas == []


def test_una_orden_compuesta_responde_por_cada_parte(llamadas):
    respuesta = comandos.resolver_comando("Abre YouTube y la página de Wikipedia")

    assert respuesta == "Abriendo youtube. Abriendo wikipedia."


@pytest.mark.parametrize(
    "hora, esperado",
    [
        ("07:05", "Son las 7 y 5 de la mañana."),
        ("13:00", "Es la una en punto de la tarde."),
        ("00:30", "Son las 12 y 30 de la madrugada."),
        ("23:12", "Son las 11 y 12 de la noche."),
    ],
)
def test_la_hora_se_dice_en_lenguaje_natural(hora, esperado):
    assert comandos._hora_hablada(hora) == esperado


def test_responde_la_hora_y_la_fecha(monkeypatch):
    datos = {
        "dia_semana": "domingo",
        "fecha": "22 de noviembre de 2026",
        "hora": "23:12",
    }
    monkeypatch.setattr(comandos, "obtener_fecha_hora", lambda: datos)

    assert comandos.resolver_comando("¿Qué hora es?") == "Son las 11 y 12 de la noche."
    assert (
        comandos.resolver_comando("¿Qué día es hoy?")
        == "Hoy es domingo 22 de noviembre de 2026."
    )


def test_calcula_con_cifras_y_miles_con_punto():
    respuesta = comandos.resolver_comando("¿Cuánto es 345 por 12 más 1.500?")

    assert respuesta == "El resultado es 5640."


def test_calcula_decimales_con_coma():
    assert comandos.resolver_comando("Cuánto es 10 entre 4") == "El resultado es 2,5."


def test_avisa_si_no_se_puede_calcular():
    respuesta = comandos.resolver_comando("Cuánto es 5 entre 0")

    assert respuesta == "No se puede calcular eso."


def test_main_usa_el_enrutador_antes_de_gemini(monkeypatch):
    class CerebroProhibido:
        def responder(self, texto):
            raise AssertionError("No debía consultar a Gemini")

    dichas = []
    guardados = []
    monkeypatch.setattr(main, "grabar", lambda: b"audio")
    monkeypatch.setattr(main, "transcribir", lambda audio: "Abre Chrome")
    monkeypatch.setattr(main, "resolver_comando", lambda texto: "Abriendo chrome.")
    monkeypatch.setattr(main, "hablar", dichas.append)
    monkeypatch.setattr(
        main,
        "guardar_mensaje",
        lambda sesion, rol, texto: guardados.append((rol, texto)),
    )

    continuar = main.procesar_turno(CerebroProhibido(), 1)

    assert continuar is True
    assert dichas == ["Abriendo chrome."]
    assert guardados == [("usuario", "Abre Chrome"), ("asistente", "Abriendo chrome.")]


def test_sin_cuota_solo_atiende_ordenes_locales(monkeypatch):
    class CerebroProhibido:
        def responder(self, texto):
            raise AssertionError("No debía consultar a Gemini")

    dichas = []
    monkeypatch.setattr(main, "grabar", lambda: b"audio")
    monkeypatch.setattr(main, "transcribir", lambda audio: "Cuéntame un chiste")
    monkeypatch.setattr(main, "resolver_comando", lambda texto: None)
    monkeypatch.setattr(main, "hablar", dichas.append)
    monkeypatch.setattr(main, "guardar_mensaje", lambda *argumentos: None)

    continuar = main.procesar_turno(
        CerebroProhibido(), 1, main.Estado(nube_agotada=True)
    )

    assert continuar is True
    assert dichas == [main.MENSAJE_SOLO_LOCAL]
