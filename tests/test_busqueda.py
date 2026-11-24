from types import SimpleNamespace

import pytest

from tools import HERRAMIENTAS, busqueda

RESPUESTA_FALSA = {"respuesta": "Llueve en Maracay", "fuentes": ["ejemplo.com"]}


@pytest.fixture(autouse=True)
def reiniciar_contador(monkeypatch):
    monkeypatch.setattr(busqueda, "_busquedas_realizadas", 0)


def _fragmento(titulo):
    return SimpleNamespace(web=SimpleNamespace(title=titulo))


def test_devuelve_la_respuesta_de_la_consulta(monkeypatch):
    monkeypatch.setattr(busqueda, "_consultar", lambda consulta: RESPUESTA_FALSA)

    resultado = busqueda.buscar_en_internet("¿Llueve en Maracay?")

    assert resultado == RESPUESTA_FALSA


def test_respeta_el_limite_de_busqueda(monkeypatch):
    monkeypatch.setattr(busqueda, "_consultar", lambda consulta: RESPUESTA_FALSA)
    monkeypatch.setattr(busqueda, "MAX_BUSQUEDAS_SESION", 2)

    busqueda.buscar_en_internet("uno")
    busqueda.buscar_en_internet("dos")
    resultado = busqueda.buscar_en_internet("tres")

    assert "error" in resultado


def test_un_fallo_de_red_devuelve_error(monkeypatch):
    def fallar(consulta):
        raise ConnectionError("sin internet")

    monkeypatch.setattr(busqueda, "_consultar", fallar)

    resultado = busqueda.buscar_en_internet("noticias")

    assert resultado == {"error": "sin internet"}


def test_extrae_las_fuentes_sin_repetir():
    metadatos = SimpleNamespace(
        grounding_chunks=[
            _fragmento("a.com"),
            _fragmento("b.com"),
            _fragmento("a.com"),
        ]
    )
    respuesta = SimpleNamespace(
        candidates=[SimpleNamespace(grounding_metadata=metadatos)]
    )

    assert busqueda._extraer_fuentes(respuesta) == ["a.com", "b.com"]


def test_la_herramienta_esta_registrada():
    nombres = {h.__name__ for h in HERRAMIENTAS}
    assert "buscar_en_internet" in nombres
