import pytest

from tools import volumen


@pytest.fixture
def pulsaciones(monkeypatch):
    registro = []
    monkeypatch.setattr(
        volumen,
        "_pulsar",
        lambda tecla, veces=1: registro.append((tecla, veces)),
    )
    return registro


def test_subir_mueve_de_dos_en_dos(pulsaciones):
    resultado = volumen.ajustar_volumen("subir", 10)

    assert resultado == {"hecho": "subir", "puntos": 10}
    assert pulsaciones == [(volumen.VK_SUBIR, 5)]


def test_bajar_tiene_un_maximo(pulsaciones):
    resultado = volumen.ajustar_volumen("bajar", 500)

    assert resultado["puntos"] == 100
    assert pulsaciones == [(volumen.VK_BAJAR, 50)]


def test_silenciar_alterna_el_silencio(pulsaciones):
    volumen.ajustar_volumen("silenciar", 0)

    assert pulsaciones == [(volumen.VK_SILENCIAR, 1)]


def test_accion_invalida_devuelve_error(pulsaciones):
    resultado = volumen.ajustar_volumen("explotar", 10)

    assert "error" in resultado
    assert pulsaciones == []
