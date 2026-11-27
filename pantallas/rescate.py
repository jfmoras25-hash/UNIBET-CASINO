import random
import tkinter as tk

import config as c
from componentes.boton_casino import BotonCasino
from pantallas.base import etiqueta


class Quiebra(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Banca en quiebra")
        self.configure(bg=c.FONDO, padx=c.MARGEN, pady=c.MARGEN)
        self.transient(app)
        self.resizable(False, False)
        self._ocultar_id = None
        self.objetivo = None
        etiqueta(self, "Banca en quiebra", c.SUBTITULO, c.CLARO).pack()
        mensaje = f"En ruleta puedes jugar desde {c.FICHA_MINIMA} fichas."
        etiqueta(self, mensaje).pack(pady=c.ESPACIO)
        disponible = app.jugador.rescates < c.LIMITE_RESCATES
        BotonCasino(self, f"Reclamar rescate +{c.BONO_RESCATE}" if disponible else "Bono de rescate agotado",
                    self._bono, state="normal" if disponible else "disabled").pack(fill="x")
        self.reto = BotonCasino(self, f"Jugar memoria +{c.PREMIO_RESCATE}", self._mostrar_memoria)
        self.reto.pack(fill="x", pady=c.ESPACIO)
        self.aviso = etiqueta(self)
        self.aviso.pack(pady=c.PEQUENO)
        fila = tk.Frame(self, bg=c.FONDO)
        fila.pack()
        self.cartas = []
        for indice in range(3):
            carta = BotonCasino(fila, str(indice + 1), lambda i=indice: self._elegir(i),
                                color=c.TINTA, state="disabled")
            carta.pack(side="left", padx=c.PEQUENO)
            self.cartas.append(carta)
        BotonCasino(self, "Cerrar", self.destroy, color=c.TINTA).pack(pady=(c.ESPACIO, 0))
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.grab_set()

    def _bono(self):
        if self.app.jugador.reclamar_rescate():
            self.app.actualizar()
            self.destroy()

    def _mostrar_memoria(self):
        self.objetivo = random.randrange(len(self.cartas))
        self.reto.configure(state="disabled")
        self.aviso.configure(text="Recuerda la posición de la carta de oro.")
        for indice, carta in enumerate(self.cartas):
            carta.configure(text="Oro" if indice == self.objetivo else "Jade")
        self._ocultar_id = self.after(c.MS_RESCATE, self._ocultar)

    def _ocultar(self):
        self._ocultar_id = None
        self.aviso.configure(text="¿Dónde estaba la carta de oro?")
        for indice, carta in enumerate(self.cartas, start=1):
            carta.configure(text=f"Carta {indice}", state="normal")

    def _elegir(self, indice):
        if indice == self.objetivo and self.app.jugador.necesita_rescate:
            self.app.jugador.acreditar(c.PREMIO_RESCATE)
            self.app.actualizar()
            self.app.sonidos.reproducir("ganar")
            self.destroy()
            return
        for carta in self.cartas:
            carta.configure(state="disabled")
        self.aviso.configure(text="Prueba de nuevo. Cada intento es gratis.")
        self.reto.configure(state="normal")

    def destroy(self):
        if self._ocultar_id is not None:
            self.after_cancel(self._ocultar_id)
            self._ocultar_id = None
        super().destroy()
