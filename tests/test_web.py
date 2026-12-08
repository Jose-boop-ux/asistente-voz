import pytest

from tools import web


@pytest.fixture
def abiertas(monkeypatch):
    registro = []
    monkeypatch.setattr(web.webbrowser, "open", registro.append)
    return registro


def test_agrega_https_si_falta(abiertas):
    resultado = web.abrir_pagina_web("youtube.com")

    assert resultado == {"abierta": "https://youtube.com"}
    assert abiertas == ["https://youtube.com"]


def test_respeta_la_direccion_completa(abiertas):
    web.abrir_pagina_web("https://es.wikipedia.org/wiki/Python")

    assert abiertas == ["https://es.wikipedia.org/wiki/Python"]


@pytest.mark.parametrize(
    "peligrosa",
    [
        "file:///C:/Windows/system.ini",
        "javascript:alert(1)",
        "ftp://sitio.com",
        "localhost",
        "http://127.0.0.1",
        "http://192.168.1.1/admin",
    ],
)
def test_rechaza_direcciones_peligrosas(abiertas, peligrosa):
    resultado = web.abrir_pagina_web(peligrosa)

    assert "error" in resultado
    assert abiertas == []


def test_busqueda_en_el_navegador_codifica_la_consulta(abiertas):
    web.buscar_en_el_navegador("receta de arepas")

    assert abiertas == ["https://www.google.com/search?q=receta+de+arepas"]


def test_busqueda_en_youtube_codifica_la_consulta(abiertas):
    web.buscar_en_youtube("música de Soda Stereo")

    assert abiertas == [
        "https://www.youtube.com/results?search_query=m%C3%BAsica+de+Soda+Stereo"
    ]
