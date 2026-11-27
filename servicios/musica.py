"""Música local con un solo reproductor de VLC y eventos de una sola pasada."""

import logging
import os
import sys
from pathlib import Path

import config as c


class Musica:
    AMBIENTE = "ambiente_jazz"
    REGISTRO = "registro"
    PRIORIDADES = {
        "especiales": 1,
        "saldo_bajo": 2,
        "entrada": 3,
        "victorias": 4,
        "sorpresas": 5,
    }
    FORMATOS = {".mp3", ".wav", ".flac", ".ogg", ".m4a"}

    def __init__(self):
        self.habilitada = True
        self.estado = ""
        self.volumen_actual = c.VOLUMEN_MUSICA_INICIAL
        self._atenuada = False
        self.pista_actual = None
        self.categoria_actual = None
        self._sonando = False
        self._pendiente = None
        self._ultimas = {}
        self._fallidas = set()
        self._cargado = False
        self._instancia = None
        self._reproductor = None
        self._dll = None
        self._en_registro = False

    @property
    def detalle(self):
        if not self.habilitada:
            return "Música silenciada"
        if not self._sonando:
            return "Sin pista en reproducción"
        tipo = {self.AMBIENTE: "Ambiente", self.REGISTRO: "Registro"}.get(self.categoria_actual, "Evento especial")
        nombre = self.pista_actual.stem.replace("_", " ")
        return f"{tipo} · {nombre}"

    def _buscar_vlc(self):
        rutas = [Path(r"C:\Program Files\VideoLAN\VLC"), Path(r"C:\Program Files (x86)\VideoLAN\VLC")]
        if personalizada := os.environ.get("UNIBET_VLC_DIR"):
            rutas.insert(0, Path(personalizada))
        return next((ruta.expanduser().resolve() for ruta in rutas
                     if (ruta.expanduser() / "libvlc.dll").is_file()), None)

    def _iniciar(self):
        self._cargado = True
        try:
            argumentos = ["--no-video", "--quiet"]
            if sys.platform == "win32":
                ruta = self._buscar_vlc()
                if ruta is None:
                    raise FileNotFoundError("No se encontró libvlc.dll. Comprueba que VLC esté instalado.")
                plugins = ruta / "plugins"
                if not plugins.is_dir():
                    raise FileNotFoundError(f"No se encontró la carpeta de plugins: {plugins}")
                self._dll = os.add_dll_directory(str(ruta))
                os.environ["PYTHON_VLC_LIB_PATH"] = str(ruta / "libvlc.dll")
                os.environ["PYTHON_VLC_MODULE_PATH"] = str(plugins)
                os.environ["VLC_PLUGIN_PATH"] = str(plugins)

            import vlc

            self._instancia = vlc.Instance(*argumentos)
            if not self._instancia:
                raise RuntimeError("LibVLC no pudo iniciar.")
            self._reproductor = self._instancia.media_player_new()
            if not self._reproductor:
                raise RuntimeError("LibVLC no pudo crear el reproductor.")
            if sys.platform == "win32" and self._reproductor.audio_output_set("directsound") != 0:
                logging.info("VLC usará la salida de audio predeterminada.")
        except Exception as error:
            self.cerrar()
            self._avisar(f"Música no disponible. Comprueba VLC y python-vlc. ({error})")

    def _avisar(self, mensaje):
        if self.estado != mensaje:
            logging.warning(mensaje)
        self.estado = mensaje

    def _listar(self, carpeta):
        try:
            return sorted((ruta for ruta in carpeta.iterdir()
                           if ruta.suffix.lower() in self.FORMATOS and ruta.is_file()
                           and ruta not in self._fallidas), key=lambda ruta: ruta.name.casefold())
        except FileNotFoundError:
            return []
        except OSError as error:
            self._avisar(f"No se pudo leer la carpeta de música {carpeta.name}: {error}")
            return []

    def _pistas(self, categoria):
        pistas = self._listar(c.AUDIO / categoria)
        if categoria == self.AMBIENTE and not pistas:
            pistas = self._listar(c.MUSICA)
        return pistas

    def iniciar_ambiente(self):
        if self.habilitada and not self.pista_actual:
            self._continuar()

    def mostrar_registro(self):
        if not self._en_registro:
            self._en_registro = True
            self._pendiente = None
            self._detener()
        self.iniciar_ambiente()

    def entrar_casino(self):
        if self._en_registro:
            self._en_registro = False
            self._detener()
        self.evento("entrada")

    def evento(self, *categorias):
        """Acepta el primer evento con pistas, con alternativas para el mismo hecho."""
        if not self.habilitada or self._en_registro:
            return
        for categoria in categorias:
            pistas = self._pistas(categoria)
            if not pistas:
                continue
            activa = self.categoria_actual
            if categoria == activa or categoria == self._pendiente:
                return
            prioridad = self.PRIORIDADES[categoria]
            if prioridad > self.PRIORIDADES.get(activa, 0):
                if self._reproducir(categoria, pistas):
                    return
                if not self._reproductor:
                    return
            else:
                if prioridad > self.PRIORIDADES.get(self._pendiente, 0):
                    self._pendiente = categoria
                return
        self.iniciar_ambiente()

    def descartar_pendiente(self, categoria):
        if self._pendiente == categoria:
            self._pendiente = None

    def activar(self, valor):
        if self.habilitada == valor:
            return
        self.habilitada = valor
        if valor:
            self.iniciar_ambiente()
        else:
            self._pendiente = None
            self._detener()

    def volumen(self, valor):
        self.volumen_actual = max(0, min(100, int(float(valor))))
        if self._reproductor:
            self._reproductor.audio_set_volume(self._volumen_efectivo)

    def atenuar(self, valor):
        if self._atenuada != valor:
            self._atenuada = valor
            if self._reproductor and self.pista_actual:
                self._reproductor.audio_set_volume(self._volumen_efectivo)

    @property
    def _volumen_efectivo(self):
        return round(self.volumen_actual * c.FACTOR_MUSICA_CON_VOZ) if self._atenuada else self.volumen_actual

    def _continuar(self):
        if self._en_registro:
            pistas = self._pistas(self.REGISTRO)
            if pistas:
                self._reproducir(self.REGISTRO, pistas)
            else:
                self._avisar("No hay pistas de registro disponibles.")
            return
        pendiente, self._pendiente = self._pendiente, None
        if pendiente and self._reproducir(pendiente, self._pistas(pendiente)):
            return
        pistas = self._pistas(self.AMBIENTE)
        if not pistas:
            self._avisar("No hay pistas de ambiente disponibles.")
            return
        self._reproducir(self.AMBIENTE, pistas)

    def _reproducir(self, categoria, pistas):
        if not self._cargado:
            self._iniciar()
        if not self._reproductor:
            return False
        ultima = self._ultimas.get(categoria)
        siguiente = (pistas.index(ultima) + 1) % len(pistas) if ultima in pistas else 0
        # Cada pista se entrega a VLC una vez. El fin real decide qué sigue.
        for pista in pistas[siguiente:] + pistas[:siguiente]:
            self._detener()
            self._ultimas[categoria] = pista
            try:
                medio = self._instancia.media_new_path(str(pista))
                if not medio:
                    raise RuntimeError("No se pudo abrir el archivo.")
                try:
                    self._reproductor.set_media(medio)
                finally:
                    medio.release()
                if self._reproductor.play() == -1:
                    raise RuntimeError("VLC rechazó la pista.")
            except Exception as error:
                self._fallidas.add(pista)
                self._avisar(f"No se pudo reproducir {pista.name}: {error}")
                continue

            self.pista_actual = pista
            self.categoria_actual = categoria
            self.estado = ""
            self._reproductor.audio_set_volume(self._volumen_efectivo)
            return True
        return False

    def comprobar(self):
        if not self.habilitada or not self.pista_actual:
            return self.estado
        estado = str(self._reproductor.get_state())
        self._sonando = estado == "State.Playing"
        if self._sonando and self._reproductor.audio_get_volume() != self._volumen_efectivo:
            self._reproductor.audio_set_volume(self._volumen_efectivo)
        if estado in ("State.Ended", "State.Error"):
            if estado == "State.Error":
                self._fallidas.add(self.pista_actual)
                self._avisar(f"No se pudo reproducir {self.pista_actual.name} con VLC.")
            self._detener()
            self._continuar()
        return self.estado

    def _detener(self):
        if self._reproductor and self.pista_actual:
            self._reproductor.stop()
        self.pista_actual = self.categoria_actual = None
        self._sonando = False

    def cerrar(self):
        self._pendiente = None
        self._detener()
        if self._reproductor:
            self._reproductor.release()
            self._reproductor = None
        if self._instancia:
            self._instancia.release()
            self._instancia = None
        if self._dll is not None:
            self._dll.close()
            self._dll = None
