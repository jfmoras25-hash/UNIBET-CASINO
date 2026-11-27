"""Regresiones de interrupción y orden del diálogo, independientes del dispositivo de audio."""

from queue import Empty, Queue
from threading import Event, get_ident
import unittest
from unittest.mock import patch

from servicios.voz import Voz


class MotorControlado:
    def __init__(self):
        self.eventos = Queue()
        self.confirmar_purga = Event()
        self.hilos = set()
        self.frase = None
        self.cancelando = False

    def iterate(self):
        self.hilos.add(get_ident())
        if self.cancelando and self.confirmar_purga.is_set():
            anterior, self.frase = self.frase, None
            self.cancelando = False
            self.eventos.put(("cancelada", anterior))

    def isBusy(self):
        self.hilos.add(get_ident())
        return self.frase is not None

    def setProperty(self, nombre, valor):
        self.hilos.add(get_ident())

    def say(self, frase, name):
        self.hilos.add(get_ident())
        if self.frase is not None:
            raise AssertionError("El motor recibió dos frases simultáneas.")
        self.frase = frase
        self.eventos.put(("hablar", frase))

    def stop(self):
        self.hilos.add(get_ident())
        if self.cancelando:
            raise AssertionError("El motor recibió una purga duplicada.")
        self.cancelando = True
        self.eventos.put(("detener", self.frase))


class VozReciente(unittest.TestCase):
    def setUp(self):
        self.voz = Voz()
        self.motor = MotorControlado()
        parche = patch.object(self.voz, "_trabajar", side_effect=lambda: self.voz._procesar(self.motor))
        parche.start()
        self.addCleanup(parche.stop)
        self.addCleanup(self.cerrar)

    def cerrar(self):
        self.motor.confirmar_purga.set()
        self.voz.cerrar()
        if self.voz._hilo:
            self.voz._hilo.join(1.5)
        self.assertFalse(self.voz.activa)

    def esperar(self, tipo, frase):
        self.assertEqual(self.motor.eventos.get(timeout=2), (tipo, frase))

    def test_reglas_interrumpidas_por_la_ultima_accion(self):
        self.voz.hablar("Reglas de la ruleta")
        self.esperar("hablar", "Reglas de la ruleta")
        hilo = self.voz._hilo
        self.voz.hablar("Jugada anterior")
        self.esperar("detener", "Reglas de la ruleta")
        self.voz.hablar("Cambiar de mesa")
        self.voz.hablar("Apuesta confirmada")
        with self.assertRaises(Empty):
            self.motor.eventos.get(timeout=.10)
        self.motor.confirmar_purga.set()
        self.esperar("cancelada", "Reglas de la ruleta")
        self.esperar("hablar", "Apuesta confirmada")
        self.assertIs(self.voz._hilo, hilo)
        self.assertEqual(self.motor.hilos, {hilo.ident})

    def test_detener_invalida_tambien_la_solicitud_pendiente(self):
        self.voz.hablar("Frase larga")
        self.esperar("hablar", "Frase larga")
        self.voz.hablar("Ya no corresponde")
        self.esperar("detener", "Frase larga")
        self.voz.detener()
        self.motor.confirmar_purga.set()
        self.esperar("cancelada", "Frase larga")
        with self.assertRaises(Empty):
            self.motor.eventos.get(timeout=.12)

    def test_rafaga_reproduce_solo_el_ultimo_mensaje(self):
        for numero in range(20):
            self.voz.hablar(str(numero))
        self.esperar("hablar", "19")
        with self.assertRaises(Empty):
            self.motor.eventos.get(timeout=.10)

    def test_cierre_purga_y_no_despacha_frases_nuevas(self):
        self.voz.hablar("Ronda anterior")
        self.esperar("hablar", "Ronda anterior")
        self.voz.cerrar()
        self.esperar("detener", "Ronda anterior")
        self.voz.hablar("Fuera de sesión")
        self.motor.confirmar_purga.set()
        self.esperar("cancelada", "Ronda anterior")
        self.voz._hilo.join(1.5)
        self.assertFalse(self.voz.activa)
        self.assertTrue(self.motor.eventos.empty())
