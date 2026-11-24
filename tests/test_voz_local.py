from types import SimpleNamespace

from voz_local import _elegir_voz

INGLES = SimpleNamespace(
    name="Microsoft David Desktop - English (United States)",
    id="TTS_MS_EN-US_DAVID_11.0",
)
ESPANOL = SimpleNamespace(
    name="Microsoft Sabina Desktop - Spanish (Mexico)",
    id="TTS_MS_ES-MX_SABINA_11.0",
)


def test_elige_la_voz_en_espanol():
    assert _elegir_voz([INGLES, ESPANOL]) is ESPANOL


def test_devuelve_none_si_no_hay_voz_en_espanol():
    assert _elegir_voz([INGLES]) is None
