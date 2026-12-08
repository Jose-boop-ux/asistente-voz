import pytest

from tools import aplicaciones

PERMITIDAS = {"calculadora": ["calc.exe"], "bloc de notas": ["notepad.exe"]}


@pytest.fixture
def lanzamientos(monkeypatch):
    llamadas = []
    monkeypatch.setattr(aplicaciones, "APLICACIONES_PERMITIDAS", PERMITIDAS)
    monkeypatch.setattr(aplicaciones, "Popen", llamadas.append)
    return llamadas


def test_abre_una_aplicacion_permitida(lanzamientos):
    resultado = aplicaciones.abrir_aplicacion("BLOC DE NOTAS")

    assert resultado == {"abierta": "BLOC DE NOTAS"}
    assert lanzamientos == [["notepad.exe"]]


def test_normalizar_quita_tildes_y_mayusculas():
    assert aplicaciones._normalizar(" Cámara DE Fotos ") == "camara de fotos"


def test_rechaza_una_aplicacion_no_autorizada(lanzamientos):
    resultado = aplicaciones.abrir_aplicacion("powershell")

    assert "error" in resultado
    assert resultado["disponibles"] == ["bloc de notas", "calculadora"]
    assert lanzamientos == []
