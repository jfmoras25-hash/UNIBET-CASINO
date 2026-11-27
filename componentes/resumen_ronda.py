import tkinter as tk

import config as c


class ResumenRonda(tk.Frame):
    def __init__(self, padre):
        super().__init__(padre, bg=c.PANEL, padx=c.ESPACIO, pady=c.PEQUENO,
                         highlightbackground=c.ORO, highlightthickness=1)
        self.titulo = tk.Label(self, bg=c.PANEL, font=c.SUBTITULO)
        self.detalle = tk.Label(self, bg=c.PANEL, fg=c.CLARO, font=c.UI_FUERTE)
        self.fichas = tk.Label(self, bg=c.PANEL, fg=c.SUAVE, font=c.UI)
        for fila in (self.titulo, self.detalle, self.fichas):
            fila.pack(fill="x")

    def mostrar(self, detalle, apuesta, multiplicador, pago, saldo, *, jackpot=False):
        if pago:
            titulo = "¡JACKPOT!" if jackpot else "¡GANASTE!"
            self.titulo.configure(text=f"{titulo} +{pago-apuesta} fichas", fg=c.PRINCIPAL)
        else:
            self.titulo.configure(text="SIN PREMIO · 0 fichas ganadas", fg=c.ORO_CLARO)
        self.detalle.configure(text=detalle)
        self.fichas.configure(text=f"Apuesta {apuesta} · ×{multiplicador} · Cobro {pago} · Saldo {saldo}")
        self.pack(fill="x", pady=(c.PEQUENO, 0))
