"""Reglas de saldo de un perfil local."""

from dataclasses import dataclass, field
from datetime import date

import config as c


@dataclass
class Jugador:
    nombre: str
    fichas: int = c.FICHAS_INICIALES
    maximo: int = c.FICHAS_INICIALES
    ultimo_bono: str = ""
    rescates: int = 0
    historial_ruleta: list[int] = field(default_factory=list)

    @property
    def puede_reclamar_diario(self):
        return self.ultimo_bono != date.today().isoformat()

    @property
    def necesita_rescate(self):
        return self.fichas < min(c.APUESTAS)

    def acreditar(self, cantidad):
        self.fichas += cantidad
        self.maximo = max(self.maximo, self.fichas)

    def debitar(self, cantidad):
        if type(cantidad) is not int or cantidad <= 0 or cantidad > self.fichas:
            return False
        self.fichas -= cantidad
        return True

    def reclamar_diario(self):
        if not self.puede_reclamar_diario:
            return False
        self.ultimo_bono = date.today().isoformat()
        self.acreditar(c.BONO_DIARIO)
        return True

    def reclamar_rescate(self):
        if not self.necesita_rescate or self.rescates >= c.LIMITE_RESCATES:
            return False
        self.rescates += 1
        self.acreditar(c.BONO_RESCATE)
        return True

    def registrar_ruleta(self, numero):
        self.historial_ruleta.insert(0, numero)
        del self.historial_ruleta[c.MAX_HISTORIAL:]
