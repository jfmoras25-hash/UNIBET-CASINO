"""Adaptador de pyttsx3 2.99 para seleccionar tokens de voz de Windows por ID."""

import logging
import sys
from weakref import proxy

from comtypes import COMError
from comtypes.client import CreateObject, GetEvents
from pyttsx3.drivers.sapi5 import SAPI5Driver, SAPI5DriverEventSink
import winreg

import config as c


def _voz_espanola():
    raiz = r"SOFTWARE\Microsoft\Speech\Voices\Tokens"
    voces = []
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, raiz) as tokens:
        for indice in range(winreg.QueryInfoKey(tokens)[0]):
            nombre = winreg.EnumKey(tokens, indice)
            try:
                with winreg.OpenKey(tokens, nombre + r"\Attributes") as atributos:
                    idiomas = [int(valor, 16) for valor in winreg.QueryValueEx(atributos, "Language")[0].split(";")]
                    genero = winreg.QueryValueEx(atributos, "Gender")[0].casefold()
                # Los diez bits bajos del LANGID identifican el idioma principal.
                if any(idioma & 0x3FF == 0x0A for idioma in idiomas):
                    voces.append((genero != "female", 0x240A not in idiomas, nombre))
            except (OSError, ValueError):
                continue
    if not voces:
        raise RuntimeError("Windows no tiene una voz de escritorio en español.")
    return "HKEY_LOCAL_MACHINE\\" + raiz + "\\" + min(voces)[2]


class _EventosSapi(SAPI5DriverEventSink):
    def _ISpeechVoiceEvents_EndStream(self, stream_number, stream_position):
        # La frase cancelada y la petición de purga pueden emitir finales distintos.
        # Ninguno por sí solo confirma que toda la salida de voz esté libre.
        if not self._driver._bucle_externo:
            super()._ISpeechVoiceEvents_EndStream(stream_number, stream_position)


class SapiConToken(SAPI5Driver):
    def __init__(self, proxy_motor):
        self._preferida = _voz_espanola()
        self._bucle_externo = False
        super().__init__(proxy_motor)
        self._ajustar_buffer()
        self._advise.disconnect()
        self._event_sink = _EventosSapi()
        self._event_sink.setDriver(proxy(self))
        self._advise = GetEvents(self._tts, self._event_sink)

    def _ajustar_buffer(self):
        # El ajuste afecta únicamente a la salida de esta instancia de SAPI.
        try:
            from comtypes.gen import SpeechLib

            salida = self._tts.QueryInterface(SpeechLib.ISpVoice).GetOutputStream()
            audio = salida.QueryInterface(SpeechLib.ISpAudio)
            info = audio.GetBufferInfo()
            if info.ulMsBufferSize > c.MS_BUFFER_SAPI:
                info.ulMsBufferSize = c.MS_BUFFER_SAPI
                info.ulMsMinNotification = min(info.ulMsMinNotification, c.MS_BUFFER_SAPI // 10)
                audio.SetBufferInfo(info)
        except (COMError, OSError, AttributeError, ImportError) as error:
            logging.debug("SAPI conserva el búfer del dispositivo: %s", error)

    def say(self, text):
        try:
            super().say(text)
        except Exception:
            self._speaking = False
            self._proxy.setBusy(False)
            raise

    def stop(self):
        if not self._stopping:
            super().stop()

    def iterate(self):
        self._bucle_externo = True
        for _ in super().iterate():
            # Timeout de cero. No da por libre el motor al recibir un EndStream antiguo.
            if self._speaking and self._tts.WaitUntilDone(0):
                completada = not self._stopping
                self._speaking = self._stopping = False
                self._proxy.notify("finished-utterance", completed=completada)
                self._proxy.setBusy(False)
            yield

    def getProperty(self, nombre):
        if nombre == "voice" and self._preferida:
            return self._preferida
        return super().getProperty(nombre)

    def _tokenFromId(self, identificador):
        # SetId evita la enumeración de SAPI, que puede fallar aun con la voz instalada.
        token = CreateObject("SAPI.SpObjectToken")
        token.SetId(identificador)
        self._preferida = None
        return token


def buildDriver(proxy):
    return SapiConToken(proxy)


def iniciar(pyttsx3):
    nombre = "unibet_sapi"
    # pyttsx3 localiza sus drivers por nombre de módulo.
    sys.modules[f"pyttsx3.drivers.{nombre}"] = sys.modules[__name__]
    return pyttsx3.init(nombre)
