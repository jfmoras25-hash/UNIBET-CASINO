import tkinter as tk

import config as c
from componentes.boton_casino import BotonCasino


class BarraFichas(tk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre, bg=c.TINTA, padx=c.MARGEN, pady=c.PEQUENO,
                         highlightbackground=c.BORDE, highlightthickness=1)
        tk.Label(self, text="UNIBET", font=c.SUBTITULO, bg=c.TINTA, fg=c.ORO_CLARO).pack(side="left")
        self.perfil = tk.Label(self, font=c.UI, bg=c.TINTA, fg=c.SUAVE, anchor="w")
        BotonCasino(self, "Salir", app.cerrar, color=c.PANEL).pack(side="right")
        BotonCasino(self, "Audio y volumen", app.ajustar_audio, color=c.PANEL).pack(side="right", padx=c.PEQUENO)
        self.musica = BotonCasino(self, "Música", app.alternar_musica, color=c.PANEL)
        self.musica.pack(side="right")
        self.saldo = tk.Label(self, font=c.BOTON, bg=c.TINTA, fg=c.PRINCIPAL)
        self.saldo.pack(side="right", padx=c.ESPACIO)
        # En ventanas estrechas el saldo tiene sitio antes de ajustar el nombre.
        self.perfil.pack(side="left", fill="x", expand=True, padx=c.ESPACIO)

    def actualizar(self, jugador):
        self.perfil.configure(text=jugador.nombre if jugador else "Feria universitaria")
        fichas = f"{jugador.fichas:,}".replace(",", ".") if jugador else None
        self.saldo.configure(text=f"{fichas} fichas" if jugador else "Fichas virtuales")

    def actualizar_musica(self, activa, disponible):
        texto = "Música · activada" if activa else "Música · apagada"
        self.musica.configure(text="Música · aviso" if activa and not disponible else texto)
