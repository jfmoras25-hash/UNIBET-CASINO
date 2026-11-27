import random
import tkinter as tk

import config as c
from componentes.boton_casino import BotonCasino


class PanelLuna(tk.Frame):
    def __init__(self, padre, app, tamano=c.LUNA_TAMANO):
        super().__init__(padre, bg=c.PANEL, padx=c.ESPACIO, pady=c.PEQUENO,
                         highlightbackground=c.BORDE, highlightthickness=1)
        self.app = app
        self.tamano = tamano
        self.ultima_frase = {}
        self.frase_repetible = ""
        tk.Label(self, text="Luna · Crupier", bg=c.PANEL, fg=c.ORO_CLARO,
                 font=c.SUBTITULO).pack(anchor="w", pady=(0, c.PEQUENO))
        ancho, alto = tamano
        retrato = tk.Frame(self, bg=c.TINTA, width=ancho, height=alto)
        retrato.pack()
        retrato.pack_propagate(False)
        self.retrato = tk.Label(retrato, bg=c.TINTA, fg=c.CLARO, font=c.SUBTITULO)
        self.retrato.pack(expand=True, fill="both")
        self.dialogo = tk.Label(self, bg=c.PANEL, fg=c.BLANCO, font=c.UI, height=4,
                               justify="left", wraplength=ancho, anchor="w")
        self.dialogo.pack(fill="x", pady=c.PEQUENO)
        self.acciones = tk.Frame(self, bg=c.PANEL)
        self.acciones.pack(fill="x")
        BotonCasino(self.acciones, "Repetir", self.escuchar, color=c.TINTA).pack(side="left")
        BotonCasino(self.acciones, "Detener", app.voz.detener, color=c.TINTA).pack(side="left", padx=c.PEQUENO)
        tk.Label(self, textvariable=app.aviso_voz_panel, bg=c.PANEL, fg=c.ORO_CLARO,
                 wraplength=ancho, font=c.UI, justify="left").pack(anchor="w")

    def escuchar(self):
        if not self.app.en_juego and self.frase_repetible:
            self.app.voz.hablar(self.frase_repetible, reintentar=True)

    def decir(self, mensaje, emocion="neutral", hablar=False, variar=False, *, frase=None):
        if variar:
            alternativas = c.FRASES_LUNA[emocion]
            frase = random.choice([texto for texto in alternativas if texto != self.ultima_frase.get(emocion)])
            self.ultima_frase[emocion] = frase
            mensaje = f"{frase} {mensaje}"
        if hablar:
            self.frase_repetible = frase or mensaje
            self.app.voz.hablar(self.frase_repetible)
        imagen = self.app.imagenes.obtener(c.IMAGENES_LUNA / f"luna_{emocion}.png", self.tamano, retrato=True)
        self.retrato.configure(image=imagen or "", text="" if imagen else "Luna")
        self.dialogo.configure(text=mensaje)
