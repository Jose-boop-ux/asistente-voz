import pytest

from tools import aplicaciones

INDICE = {
    "google chrome": r"C:\Menu\Google Chrome.lnk",
    "visual studio code": r"C:\Menu\Visual Studio Code.lnk",
    "spotify": r"C:\Menu\Spotify.lnk",
}
MANUALES = {"calculadora": ["calc.exe"]}


@pytest.fixture
def lanzamientos(monkeypatch):
    registro = []
    monkeypatch.setattr(aplicaciones, "APLICACIONES_PERMITIDAS", MANUALES)
    monkeypatch.setattr(aplicaciones, "_descubrir_aplicaciones", lambda: INDICE)
    monkeypatch.setattr(aplicaciones, "_iniciar", registro.append)
    monkeypatch.setattr(aplicaciones, "Popen", registro.append)
    return registro


def test_abre_una_aplicacion_de_la_lista_manual(lanzamientos):
    resultado = aplicaciones.abrir_aplicacion("Calculadora")

    assert resultado == {"abierta": "calculadora"}
    assert lanzamientos == [["calc.exe"]]


def test_abre_una_aplicacion_con_nombre_parcial(lanzamientos):
    resultado = aplicaciones.abrir_aplicacion("chrome")

    assert resultado == {"abierta": "google chrome"}
    assert lanzamientos == [INDICE["google chrome"]]


def test_tolera_un_nombre_mal_escuchado(lanzamientos):
    resultado = aplicaciones.abrir_aplicacion("spotifi")

    assert resultado == {"abierta": "spotify"}
    assert lanzamientos == [INDICE["spotify"]]


def test_no_abre_nada_si_no_la_encuentra(lanzamientos):
    resultado = aplicaciones.abrir_aplicacion("photoshop")

    assert "error" in resultado
    assert "sugerencias" in resultado
    assert lanzamientos == []


def test_normalizar_quita_tildes_y_mayusculas():
    assert aplicaciones._normalizar(" Cámara DE Fotos ") == "camara de fotos"


def test_descubre_accesos_directos_y_excluye_desinstaladores(tmp_path, monkeypatch):
    (tmp_path / "Chrome.lnk").touch()
    (tmp_path / "Desinstalar Chrome.lnk").touch()
    (tmp_path / "Juegos").mkdir()
    (tmp_path / "Juegos" / "Ajedrez.lnk").touch()
    monkeypatch.setattr(aplicaciones, "CARPETAS_INICIO", (tmp_path,))

    indice = aplicaciones._descubrir_aplicaciones()

    assert sorted(indice) == ["ajedrez", "chrome"]
