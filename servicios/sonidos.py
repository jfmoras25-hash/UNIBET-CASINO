"""Efectos WAV asíncronos para Windows."""

import logging

import config as c

try:
    import winsound
except ImportError:
    winsound = None


class Sonidos:
    def __init__(self):
        self.silencio = False
        self.estado = "" if winsound else "Los efectos WAV requieren Windows."
        self._ausentes = set()

    def reproducir(self, nombre):
        if self.silencio or winsound is None:
            return
        ruta = c.SONIDOS / f"{nombre}.wav"
        if not ruta.is_file():
            if nombre not in self._ausentes:
                logging.warning("Falta el efecto WAV: %s", ruta.name)
                self._ausentes.add(nombre)
            return
        try:
            winsound.PlaySound(str(ruta), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except RuntimeError as error:
            self.estado = f"Efectos WAV: {error}"
            logging.warning(self.estado)

    def silenciar(self, valor):
        self.silencio = valor
        if valor and winsound:
            try:
                winsound.PlaySound(None, 0)
            except RuntimeError as error:
                logging.warning("No se pudo detener el efecto: %s", error)

    def cerrar(self):
        self.silenciar(True)
