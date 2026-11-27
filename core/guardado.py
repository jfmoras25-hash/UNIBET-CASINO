"""Los perfiles son la fuente de datos y el ranking se reconstruye a partir de ellos."""

import json
import logging
from dataclasses import asdict

import config as c
from core.estado import Jugador


class Guardado:
    def __init__(self, jugadores=c.JUGADORES, ranking=c.RANKING):
        self.archivo_jugadores = jugadores
        self.archivo_ranking = ranking
        self.jugadores = self._cargar()

    def _cargar(self):
        try:
            contenido = json.loads(self.archivo_jugadores.read_text(encoding="utf-8"))
            if not isinstance(contenido, dict):
                raise ValueError("Se esperaba un conjunto de perfiles.")
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeError, ValueError) as error:
            logging.warning("No se pudo leer %s: %s", self.archivo_jugadores, error)
            respaldo = self.archivo_jugadores.with_suffix(".json.danado")
            try:
                if not respaldo.exists():
                    self.archivo_jugadores.rename(respaldo)
            except OSError:
                logging.warning("No se pudo conservar una copia del archivo dañado.")
            return {}

        perfiles = {}
        for datos in contenido.values():
            try:
                jugador = Jugador(**datos)
                if not isinstance(jugador.nombre, str) or not jugador.nombre.strip():
                    raise ValueError("Nombre inválido.")
                for valor in (jugador.fichas, jugador.maximo, jugador.rescates):
                    if type(valor) is not int or valor < 0:
                        raise ValueError("Importe inválido.")
                historial = jugador.historial_ruleta
                jugador.historial_ruleta = [
                    numero for numero in historial if type(numero) is int and numero in c.NUMEROS_RULETA
                ][:c.MAX_HISTORIAL] if isinstance(historial, list) else []
                jugador.maximo = max(jugador.fichas, jugador.maximo)
                perfiles[jugador.nombre.casefold()] = jugador
            except (TypeError, ValueError) as error:
                logging.warning("Se omitió un perfil inválido: %s", error)
        return perfiles

    def buscar(self, nombre):
        clave = nombre.strip().casefold()
        if clave in self.jugadores:
            return self.jugadores[clave]
        # Algunos perfiles antiguos pueden conservar espacios en el nombre guardado.
        return next((perfil for registro, perfil in self.jugadores.items() if registro.strip() == clave), None)

    def acceder(self, nombre):
        nombre = nombre.strip()
        perfil = self.buscar(nombre)
        if perfil is None:
            perfil = self.jugadores[nombre.casefold()] = Jugador(nombre)
        return perfil

    def mejores(self):
        return sorted(
            self.jugadores.values(),
            key=lambda jugador: (-jugador.maximo, jugador.nombre.casefold()),
        )

    @staticmethod
    def _escribir(ruta, datos):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        # El archivo anterior sigue disponible hasta que termina la escritura.
        temporal.replace(ruta)

    def guardar(self):
        try:
            self._escribir(self.archivo_jugadores, {
                clave: asdict(jugador) for clave, jugador in self.jugadores.items()
            })
            self._escribir(self.archivo_ranking, [
                {"nombre": jugador.nombre, "maximo": jugador.maximo}
                for jugador in self.mejores()
            ])
            return True
        except OSError as error:
            logging.warning("No se pudo guardar el progreso: %s", error)
            return False
