"""Regresiones de la política de voz y de la elegibilidad de doblar."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from componentes.panel_luna import PanelLuna
from pantallas.base import Juego
from pantallas.blackjack import Blackjack


class VozMesa(unittest.TestCase):
    def test_una_mesa_silenciosa_muestra_el_resultado_y_liquida(self):
        mesa = SimpleNamespace(selector=None, luna=Mock(), voz_en_partida=False,
                               app=SimpleNamespace(sonidos=Mock(), liquidar_ronda=Mock()))
        Juego.terminar(mesa, 100, "Ganaste", "feliz", "ganar", frase="Una frase")
        self.assertFalse(mesa.luna.decir.call_args.kwargs["hablar"])
        mesa.app.sonidos.reproducir.assert_called_once_with("ganar")
        mesa.app.liquidar_ronda.assert_called_once_with(100, None)

    def test_repetir_no_habla_durante_una_ronda(self):
        voz = Mock()
        panel = SimpleNamespace(app=SimpleNamespace(en_juego=True, voz=voz), frase_repetible="Reglas")
        PanelLuna.escuchar(panel)
        voz.hablar.assert_not_called()
        panel.app.en_juego = False
        PanelLuna.escuchar(panel)
        voz.hablar.assert_called_once_with("Reglas", reintentar=True)

    def test_doblar_exige_turno_dos_cartas_y_saldo_suficiente(self):
        jugador = SimpleNamespace(fichas=50)
        juego = SimpleNamespace(fase="jugador", mano=[1, 2], apuesta=50,
                                app=SimpleNamespace(jugador=jugador))
        self.assertTrue(Blackjack._puede_doblar(juego))
        jugador.fichas = 49
        self.assertFalse(Blackjack._puede_doblar(juego))
        jugador.fichas = 100
        juego.mano.append(3)
        self.assertFalse(Blackjack._puede_doblar(juego))
        juego.mano.pop()
        juego.fase = "banca"
        self.assertFalse(Blackjack._puede_doblar(juego))
