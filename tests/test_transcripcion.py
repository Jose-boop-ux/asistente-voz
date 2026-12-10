import pytest

from services.elevenlabs_service import limpiar_transcripcion


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("[ruido]", ""),
        ("(música suave)", ""),
        ("(ruido) [aplausos]", ""),
        ("*golpe*", ""),
        (" ", ""),
        ("...", ""),
        ("Abre Chrome", "Abre Chrome"),
        ("(ruido) Abre Chrome [pausa]", "Abre Chrome"),
    ],
)
def test_la_transcripcion_descarta_las_etiquetas_de_sonido(texto, esperado):
    assert limpiar_transcripcion(texto) == esperado
