import tkinter as tk

import config as c
from componentes.boton_casino import BotonCasino


class AjustesAudio(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.title("Audio y volumen")
        self.transient(app)
        self.resizable(False, False)
        self.configure(bg=c.PANEL, padx=c.MARGEN, pady=c.ESPACIO)
        self._interruptor("Música", app.musica_activa, app.actualizar_musica)
        tk.Label(self, textvariable=app.detalle_musica, wraplength=345, bg=c.PANEL,
                 fg=c.CLARO, justify="left", font=c.UI).pack(anchor="w")
        self._volumen("Volumen de música", app.volumen_musica, app.musica.volumen)
        self._aviso(app.aviso_musica)
        self._interruptor("Efectos de sonido", app.efectos_activos,
                          lambda: app.sonidos.silenciar(not app.efectos_activos.get()))
        self._aviso(app.aviso_efectos)
        self._interruptor("Voz de Luna", app.voz_activa,
                          lambda: app.voz.silenciar(not app.voz_activa.get()))
        self._volumen("Volumen de Luna", app.volumen_voz, app.voz.volumen)
        self._aviso(app.aviso_voz)
        BotonCasino(self, "Cerrar", self.destroy).pack(anchor="e", pady=(c.ESPACIO, 0))

    def _interruptor(self, texto, variable, accion):
        tk.Checkbutton(self, text=texto, variable=variable, command=accion, bg=c.PANEL,
                       fg=c.BLANCO, selectcolor=c.TINTA, activebackground=c.PANEL,
                       activeforeground=c.CLARO, font=c.UI_FUERTE).pack(anchor="w", pady=(c.PEQUENO, 0))

    def _volumen(self, texto, variable, accion):
        tk.Scale(self, label=texto, from_=0, to=100, variable=variable, command=accion,
                 orient="horizontal", length=310, bg=c.PANEL, fg=c.BLANCO,
                 activebackground=c.PRINCIPAL, troughcolor=c.TINTA, highlightthickness=0,
                 font=c.UI).pack(anchor="w", fill="x")

    def _aviso(self, variable):
        tk.Label(self, textvariable=variable, wraplength=345, bg=c.PANEL, fg=c.ORO_CLARO,
                 justify="left", font=c.UI).pack(anchor="w")
