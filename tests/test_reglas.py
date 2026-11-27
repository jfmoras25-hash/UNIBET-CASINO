"""Regresiones del saldo, los pagos y la compatibilidad con perfiles existentes."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import config as c
from core.estado import Jugador
from core.guardado import Guardado
from pantallas.blackjack import valor_mano
from pantallas.penales import probabilidades_tiro, resolver_disparo
from pantallas.ruleta import DOCENAS, SIMPLES, anuncio_ruleta, clasificar_numero, color_numero, multiplicador
from pantallas.tragamonedas import premio_rodillos


class Reglas(unittest.TestCase):
    def test_ruleta_europea(self):
        for numero in range(37):
            self.assertEqual(sum(multiplicador(numero, pleno) for pleno in range(37)), 36)
            self.assertEqual(sum(multiplicador(numero, apuesta) for apuesta in DOCENAS), 3 if numero else 0)
            self.assertEqual(sum(multiplicador(numero, apuesta) for apuesta in SIMPLES), 6 if numero else 0)
        self.assertEqual(multiplicador(18, "1–18"), 2)
        self.assertEqual(multiplicador(19, "19–36"), 2)
        self.assertEqual(multiplicador(0, "Par"), 0)
        self.assertEqual(multiplicador(0, 0), 36)

    def test_clasificacion_del_resultado_visible(self):
        self.assertEqual((color_numero(0), clasificar_numero(0)), ("Verde", (None, None, None)))
        self.assertEqual((color_numero(17), clasificar_numero(17)), ("Negro", ("Impar", "1–18", "13–24")))
        self.assertEqual((color_numero(32), clasificar_numero(32)), ("Rojo", ("Par", "19–36", "25–36")))
        for numero, mitad, docena in ((12, "1–18", "1–12"), (13, "1–18", "13–24"),
                                     (18, "1–18", "13–24"), (19, "19–36", "13–24"),
                                     (24, "19–36", "13–24"), (25, "19–36", "25–36")):
            self.assertEqual(clasificar_numero(numero)[1:], (mitad, docena))

    def test_anuncio_de_ruleta_coincide_con_el_resultado(self):
        self.assertEqual(anuncio_ruleta(0), "¡La bola cayó en el cero! Es de color verde.")
        for numero in range(1, 37):
            anuncio = anuncio_ruleta(numero)
            self.assertIn(f"número {numero}, color {color_numero(numero).lower()}", anuncio)
            self.assertIn(f"Es {clasificar_numero(numero)[0].lower()}!", anuncio)

    def test_pagos_y_valor_de_las_cartas(self):
        self.assertEqual(valor_mano([("A", "♠"), ("A", "♥"), ("9", "♦")]), 21)
        self.assertEqual(valor_mano([("A", "♠"), ("A", "♥"), ("K", "♦")]), 12)
        self.assertEqual(premio_rodillos(["siete"]*3), 10)
        self.assertEqual(premio_rodillos(["limón"]*3), 5)
        self.assertEqual(premio_rodillos(["limón", "siete", "limón"]), 2)
        self.assertEqual(premio_rodillos(["limón", "siete", "estrella"]), 0)

    def test_penales_tiene_las_tres_salidas_en_cada_zona(self):
        for zona in c.ZONAS:
            otra = next(opcion for opcion in c.ZONAS if opcion != zona)
            with self.subTest(zona=zona):
                atajada, fuera = probabilidades_tiro(zona)
                repetida, fuera_repetido = probabilidades_tiro(zona, zona)
                self.assertAlmostEqual(repetida - atajada, 0.05)
                self.assertEqual(fuera, fuera_repetido)
                self.assertEqual(resolver_disparo(zona, otra, 0, otra), ("Atajada", zona))
                self.assertEqual(resolver_disparo(zona, otra, atajada + fuera / 2, otra), ("Fuera", otra))
                self.assertEqual(resolver_disparo(zona, zona, 0.99, otra), ("Gol", otra))

    def test_penales_precision_direccion_y_tabla(self):
        self.assertEqual(c.PAGOS_PENALES, (0, 0, 0, 2, 3, 5))
        for zona in c.ZONAS:
            precisa = probabilidades_tiro(zona, precision=1)
            imprecisa = probabilidades_tiro(zona, precision=0)
            self.assertGreater(imprecisa[0], precisa[0])
            self.assertGreater(imprecisa[1], precisa[1])
            self.assertLessEqual(imprecisa[1], .045)
        self.assertGreater(probabilidades_tiro("Abajo centro")[0], probabilidades_tiro("Abajo izq.")[0])
        self.assertGreater(probabilidades_tiro("Arriba izq.")[1], probabilidades_tiro("Abajo izq.")[1])

    def test_saldo_y_bonos(self):
        jugador = Jugador("Feria")
        self.assertFalse(jugador.debitar(1001))
        self.assertFalse(jugador.debitar(-10))
        self.assertTrue(jugador.reclamar_diario())
        self.assertFalse(jugador.reclamar_diario())
        self.assertEqual(jugador.fichas, 1250)
        self.assertTrue(jugador.debitar(1225))
        self.assertTrue(jugador.reclamar_rescate())
        self.assertEqual(jugador.fichas, 325)
        self.assertTrue(jugador.debitar(325))
        self.assertFalse(jugador.reclamar_rescate())
        self.assertEqual(jugador.maximo, 1250)

    def test_perfil_anterior_y_recuperacion_del_historial(self):
        with TemporaryDirectory() as carpeta:
            jugadores = Path(carpeta) / "jugador.json"
            ranking = Path(carpeta) / "ranking.json"
            jugadores.write_text(json.dumps({"perfil": {"nombre": " Feria ", "fichas": 55,
                                                        "maximo": 1200, "rescates": 1}}), encoding="utf-8")
            datos = Guardado(jugadores, ranking)
            perfil = datos.acceder("  FERIA ")
            self.assertIs(datos.buscar("feria"), perfil)
            self.assertIsNone(datos.buscar("otro"))
            self.assertEqual(len(datos.jugadores), 1)
            self.assertEqual(perfil.historial_ruleta, [])
            for numero in range(12):
                perfil.registrar_ruleta(numero)
            self.assertTrue(datos.guardar())
            recuperado = Guardado(jugadores, ranking).acceder("feria")
            self.assertEqual(recuperado.fichas, 55)
            self.assertEqual(recuperado.rescates, 1)
            self.assertEqual(recuperado.historial_ruleta, list(range(11, 1, -1)))
            self.assertEqual(json.loads(ranking.read_text(encoding="utf-8"))[0]["maximo"], 1200)


if __name__ == "__main__":
    unittest.main()
