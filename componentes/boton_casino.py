import tkinter as tk

import config as c


class BotonCasino(tk.Button):
    def __init__(self, padre, texto, accion, *, color=c.ACENTO_HOVER, frente=None,
                 hover=None, **opciones):
        frente = frente or (c.TINTA if color == c.ACENTO_HOVER else c.BLANCO)
        hover = hover or (c.ACENTO if color == c.ACENTO_HOVER else c.PANEL_HOVER)
        super().__init__(
            padre, text=texto, command=lambda: self._ejecutar(accion), font=c.UI_FUERTE, background=color,
            foreground=frente, activebackground=hover, activeforeground=frente,
            disabledforeground=c.BRONCE if color == c.ACENTO_HOVER else c.SUAVE,
            relief="flat", borderwidth=0,
            highlightbackground=c.BORDE, highlightcolor=c.ORO, highlightthickness=1,
            padx=c.ESPACIO, pady=c.PEQUENO, **opciones,
        )
        self.animacion = None
        self.bind("<Enter>", lambda _: self._animar(hover))
        self.bind("<Leave>", lambda _: self._animar(color))

    def _ejecutar(self, accion):
        # También cubre botones cuyo comando no tiene una respuesta de Luna.
        voz = getattr(self._root(), "voz", None)
        if voz is not None:
            voz.detener()
        return accion()

    def _animar(self, destino, paso=0):
        if self.animacion is not None:
            self.after_cancel(self.animacion)
            self.animacion = None
        if paso == 4 or self.cget("state") == tk.DISABLED:
            self.configure(background=destino)
            return
        inicio = self.winfo_rgb(self.cget("background"))
        meta = self.winfo_rgb(destino)
        rgb = (round((a + (b-a) / (4-paso)) / 257) for a, b in zip(inicio, meta))
        self.configure(background="#%02x%02x%02x" % tuple(rgb))
        self.animacion = self.after(18, self._animar, destino, paso + 1)

    def destroy(self):
        if self.animacion is not None:
            self.after_cancel(self.animacion)
        super().destroy()
