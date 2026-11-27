"""Un solo hilo posee el motor de voz. Tkinter recibe avisos mediante una cola."""

import logging
from queue import SimpleQueue
import sys
from threading import Condition, Thread
from time import monotonic

import config as c


class Voz:
    def __init__(self):
        self.avisos = SimpleQueue()
        self._condicion = Condition()
        self._pendiente = None
        self._generacion = 0
        self._silencio = False
        self._cerrada = False
        self._hilo = None
        self._volumen = c.VOLUMEN_VOZ_INICIAL
        self._cambio = 0
        self._en_motor = False

    def preparar(self):
        with self._condicion:
            if self._hilo is None and not self._cerrada:
                self._arrancar()

    def _arrancar(self):
        self._hilo = Thread(target=self._trabajar, daemon=True, name="Voz de Luna")
        self._hilo.start()

    def hablar(self, frase, reintentar=False):
        with self._condicion:
            if self._cerrada or self._silencio or not frase.strip():
                return
            if self._hilo is not None and not self._hilo.is_alive() and not reintentar:
                return
            self._generacion += 1
            self._pendiente = (frase, monotonic() + c.SEGUNDOS_AGRUPAR_DIALOGOS)
            if not self.activa:
                self._arrancar()
            self._notificar()

    def detener(self):
        with self._condicion:
            self._detener()

    def _detener(self):
        self._pendiente = None
        self._generacion += 1
        self._notificar()

    def _notificar(self):
        self._cambio += 1
        self._condicion.notify()

    def silenciar(self, valor):
        with self._condicion:
            self._silencio = valor
            if valor:
                self._detener()

    def volumen(self, valor):
        with self._condicion:
            self._volumen = max(0, min(100, int(float(valor))))
            self._notificar()

    def cerrar(self):
        with self._condicion:
            self._cerrada = True
            self._detener()

    @property
    def activa(self):
        return self._hilo is not None and self._hilo.is_alive()

    @property
    def en_dialogo(self):
        with self._condicion:
            return not self._silencio and self.activa and (self._en_motor or self._pendiente is not None)

    def _avisar(self, error):
        aviso = f"Voz de Luna: {error}"
        logging.warning(aviso)
        self.avisos.put(aviso)

    def _trabajar(self):
        motor = None
        bucle = False
        liberar_com = None
        try:
            import pyttsx3

            if sys.platform == "win32":
                import pythoncom

                pythoncom.CoInitialize()
                liberar_com = pythoncom.CoUninitialize
                from servicios.sapi import iniciar

                motor = iniciar(pyttsx3)
            else:
                motor = pyttsx3.init()
                self._elegir_espanol(motor)
            motor.connect("error", lambda name, exception: self._avisar(exception))
            motor.setProperty("rate", c.VELOCIDAD_VOZ)
            motor.startLoop(False)
            bucle = True
            self.avisos.put("")
            self._procesar(motor)
        except Exception as error:
            self._avisar(error)
        finally:
            if motor is not None:
                try:
                    motor.stop()
                    if bucle:
                        motor.endLoop()
                except Exception as error:
                    self._avisar(error)
            if liberar_com:
                motor = None
                liberar_com()

    @staticmethod
    def _elegir_espanol(motor):
        voces = []
        for voz in motor.getProperty("voices"):
            idiomas = [x.decode(errors="ignore") if isinstance(x, bytes) else x for x in voz.languages]
            etiquetas = [voz.name.casefold(), *(x.casefold().lstrip("\x05") for x in idiomas)]
            if any(x == "es" or x.startswith(("es-", "es_", "spanish")) for x in etiquetas):
                voces.append(voz)
        if not voces:
            raise RuntimeError("El motor no encontró una voz en español.")
        voz = min(voces, key=lambda item: str(item.gender).lower() != "female")
        motor.setProperty("voice", voz.id)

    def _procesar(self, motor):
        aplicado = None
        generacion_activa = None
        cancelando = False
        while True:
            motor.iterate()
            ocupado = motor.isBusy()
            with self._condicion:
                self._en_motor = ocupado
                revision = self._cambio
                generacion = self._generacion
                pendiente = self._pendiente
                volumen = self._volumen
                cerrada = self._cerrada

            if ocupado:
                if generacion_activa != generacion and not cancelando:
                    motor.stop()
                    cancelando = True
                # Sigue bombeando mensajes mientras SAPI completa la purga.
                espera = c.SEGUNDOS_VOZ
            else:
                if cerrada:
                    return
                cancelando = False
                espera = None
                if aplicado != volumen:
                    aplicado = volumen
                    motor.setProperty("volume", aplicado / 100)
                if pendiente is not None:
                    frase, reproducir_desde = pendiente
                    espera = reproducir_desde - monotonic()
                    if espera <= 0:
                        with self._condicion:
                            if revision != self._cambio:
                                continue
                            self._pendiente = None
                            self._en_motor = True
                        generacion_activa = generacion
                        motor.say(frase, name=str(generacion))
                        continue

            with self._condicion:
                if self._cambio == revision:
                    self._condicion.wait(espera)
