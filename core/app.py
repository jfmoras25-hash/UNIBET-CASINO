"""Ventana única y coordinación de navegación, rondas y servicios."""

from queue import Empty
import tkinter as tk
from tkinter import messagebox, ttk

import config as c
from componentes.ajustes_audio import AjustesAudio
from componentes.barra_fichas import BarraFichas
from componentes.vista import Vista
from core.guardado import Guardado
from pantallas.blackjack import Blackjack
from pantallas.menu import Acceso, Menu
from pantallas.penales import Penales
from pantallas.ranking import Ranking
from pantallas.rescate import Quiebra
from pantallas.ruleta import Ruleta
from pantallas.tragamonedas import Tragamonedas
from servicios.imagenes import Imagenes
from servicios.musica import Musica
from servicios.sonidos import Sonidos
from servicios.voz import Voz


class Aplicacion(tk.Tk):
    def __init__(self, guardado=None):
        super().__init__()
        self.title("UNIBET · Casino universitario")
        ancho = min(c.VENTANA[0], self.winfo_screenwidth()-60)
        alto = min(c.VENTANA[1], self.winfo_screenheight()-80)
        self.geometry(f"{ancho}x{alto}")
        self.minsize(*c.MINIMO)
        self.configure(bg=c.FONDO)
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self._estilos()
        self.guardado = guardado if guardado is not None else Guardado()
        self.jugador = None
        self.en_juego = False
        self._apuesta_ronda = 0
        self._saldo_bajo = False
        self._cerrando = False
        self.dialogo_quiebra = self.dialogo_audio = None
        self._sondeo_audio = None
        self._inicio_musica = None
        self.voz = Voz()
        self.voz.preparar()
        self.sonidos = Sonidos()
        self.musica = Musica()
        self.musica_activa = tk.BooleanVar(self, True)
        self.efectos_activos = tk.BooleanVar(self, True)
        self.voz_activa = tk.BooleanVar(self, True)
        self.volumen_musica = tk.IntVar(self, self.musica.volumen_actual)
        self.volumen_voz = tk.IntVar(self, c.VOLUMEN_VOZ_INICIAL)
        self.aviso_musica = tk.StringVar(self)
        self.detalle_musica = tk.StringVar(self)
        self.aviso_efectos = tk.StringVar(self)
        self.aviso_voz = tk.StringVar(self)
        self.aviso_voz_panel = tk.StringVar(self)
        self.imagenes = Imagenes(self)
        self.barra = BarraFichas(self, self)
        self.barra.pack(fill="x")
        self.aviso_guardado = tk.Label(self, bg=c.FONDO, fg=c.ORO_CLARO, font=c.MENOR,
                                      text="El progreso tiene cambios sin guardar.")
        self.vista = Vista(self)
        self.vista.pack(fill="both", expand=True)
        self.clases = {
            "acceso": Acceso, "menu": Menu, "ruleta": Ruleta, "tragamonedas": Tragamonedas,
            "blackjack": Blackjack, "penales": Penales, "ranking": Ranking,
        }
        self.pantallas = {}
        self.actual = None
        self.barra.actualizar(self.jugador)
        self.mostrar("acceso")
        self._actualizar_avisos()

    def _estilos(self):
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("TCombobox", foreground=c.TINTA, fieldbackground=c.CLARO,
                         background=c.ORO, arrowcolor=c.TINTA)
        estilo.map("TCombobox", fieldbackground=[("readonly", c.CLARO), ("disabled", c.SUAVE)])
        estilo.configure("Vertical.TScrollbar", background=c.PANEL_HOVER, troughcolor=c.TINTA)
        estilo.configure("Horizontal.TScrollbar", background=c.PANEL_HOVER, troughcolor=c.TINTA)

    def mostrar(self, destino):
        if self.en_juego:
            self.voz.detener()
            messagebox.showinfo("Ronda en curso", "Termina la ronda para cambiar de pantalla.", parent=self)
            return
        if self.jugador is None:
            destino = "acceso"
        if self.actual is not None and self.pantallas.get(destino) is self.actual:
            return
        if self._inicio_musica is not None:
            self.after_cancel(self._inicio_musica)
            self._inicio_musica = None
        self.voz.detener()
        if destino not in self.pantallas:
            self.pantallas[destino] = self.clases[destino](self.vista.contenido, self)
        if self.actual:
            self.actual.al_ocultar()
            self.actual.pack_forget()
        self.actual = self.pantallas[destino]
        self.actual.pack(fill="both", expand=True)
        self.actual.al_mostrar()
        self.vista.entrar()
        if destino == "acceso":
            self._inicio_musica = self.after_idle(self._iniciar_registro)

    def _iniciar_registro(self):
        self._inicio_musica = None
        if isinstance(self.actual, Acceso):
            self.musica.atenuar(self.voz.en_dialogo)
            self.musica.mostrar_registro()
            self._refrescar_musica()

    def acceder(self, nombre):
        self.voz.detener()
        self.jugador = self.guardado.acceder(nombre)
        if menu := self.pantallas.get("menu"):
            menu.bienvenida_pendiente = True
        self._saldo_bajo = False
        self.musica.entrar_casino()
        self.actualizar()
        self.mostrar("menu")
        self.mostrar_quiebra()

    def salir_perfil(self):
        if self.en_juego:
            return
        if not self._guardar():
            messagebox.showwarning("Progreso sin guardar", "Intenta guardar de nuevo antes de cambiar de jugador.",
                                   parent=self)
            return
        self.jugador = None
        self._saldo_bajo = False
        self.mostrar("acceso")
        for nombre in ("ruleta", "tragamonedas", "blackjack", "penales"):
            if nombre in self.pantallas:
                self.pantallas.pop(nombre).destroy()
        self.barra.actualizar(self.jugador)

    def ajustar_audio(self):
        if self.dialogo_audio and self.dialogo_audio.winfo_exists():
            self.dialogo_audio.lift()
        else:
            self.dialogo_audio = AjustesAudio(self)

    def alternar_musica(self):
        self.musica_activa.set(not self.musica_activa.get())
        self.actualizar_musica()

    def actualizar_musica(self):
        self.musica.activar(self.musica_activa.get())
        self._refrescar_musica()

    def _refrescar_musica(self):
        self.musica.atenuar(self.voz.en_dialogo)
        estado = self.musica.comprobar()
        if estado != self.aviso_musica.get():
            self.aviso_musica.set(estado)
        detalle = self.musica.detalle
        if detalle != self.detalle_musica.get():
            self.detalle_musica.set(detalle)
        self.barra.actualizar_musica(self.musica_activa.get(), not estado)

    def _actualizar_avisos(self):
        try:
            while True:
                aviso = self.voz.avisos.get_nowait()
                self.aviso_voz.set(aviso)
                self.aviso_voz_panel.set("Voz no disponible · Audio y volumen" if aviso else "")
        except Empty:
            pass
        if self.aviso_efectos.get() != self.sonidos.estado:
            self.aviso_efectos.set(self.sonidos.estado)
        self._refrescar_musica()
        self._sondeo_audio = self.after(c.MS_SONDEO_AUDIO, self._actualizar_avisos)

    def _guardar(self):
        correcto = self.guardado.guardar()
        if correcto:
            self.aviso_guardado.pack_forget()
        else:
            self.aviso_guardado.pack(fill="x", before=self.vista)
        return correcto

    def actualizar(self):
        self.barra.actualizar(self.jugador)
        if self.jugador:
            bajo = self.jugador.fichas < c.UMBRAL_MUSICA_SALDO_BAJO
            if bajo and not self._saldo_bajo:
                self.musica.evento("saldo_bajo")
            elif self._saldo_bajo and not bajo:
                self.musica.descartar_pendiente("saldo_bajo")
            self._saldo_bajo = bajo
        self._guardar()
        if isinstance(self.actual, Menu):
            self.actual.actualizar()

    def abrir_ronda(self, apuesta):
        self.voz.detener()
        if self._cerrando or self.en_juego or not self.jugador.debitar(apuesta):
            if not self.en_juego and not self._cerrando:
                self.mostrar_quiebra()
            return False
        self.en_juego = True
        self._apuesta_ronda = apuesta
        self.actualizar()
        return True

    def ampliar_apuesta(self, cantidad):
        if not self.en_juego or self._cerrando or not self.jugador.debitar(cantidad):
            return False
        self._apuesta_ronda += cantidad
        self.actualizar()
        return True

    def liquidar_ronda(self, pago, acontecimiento=None):
        if not self.en_juego or self._cerrando:
            return
        ganancia = pago - self._apuesta_ronda
        self.jugador.acreditar(pago)
        self._apuesta_ronda = 0
        self.en_juego = False
        self.actualizar()
        if acontecimiento == "jackpot":
            self.musica.evento("sorpresas", "victorias")
        elif ganancia >= c.PREMIO_NETO_MUSICA_VICTORIA:
            alternativas = ("victorias", "especiales") if acontecimiento == "natural" else ("victorias",)
            self.musica.evento(*alternativas)
        elif acontecimiento == "natural":
            self.musica.evento("especiales")
        self.mostrar_quiebra()

    def mostrar_quiebra(self):
        if not self.jugador or not self.jugador.necesita_rescate or self.en_juego:
            return
        if self.dialogo_quiebra and self.dialogo_quiebra.winfo_exists():
            self.dialogo_quiebra.lift()
            return
        self.dialogo_quiebra = Quiebra(self)

    def cerrar(self):
        if self._cerrando:
            return
        self.voz.detener()
        if self.en_juego and not messagebox.askyesno(
            "Ronda en curso", "Si sales ahora, se perderá la apuesta en curso. ¿Salir?", parent=self
        ):
            return
        if not self._guardar() and not messagebox.askyesno(
            "Progreso sin guardar", "No se pudo guardar el progreso. ¿Salir de todos modos?", parent=self
        ):
            return
        self._cerrando = True
        for tarea in (self._inicio_musica, self._sondeo_audio):
            if tarea is not None:
                self.after_cancel(tarea)
        self.voz.cerrar()
        self.sonidos.cerrar()
        self.musica.cerrar()
        for dialogo in (self.dialogo_audio, self.dialogo_quiebra):
            if dialogo and dialogo.winfo_exists():
                dialogo.destroy()
        self.withdraw()
        self._esperar_voz(c.ESPERAS_CIERRE_VOZ)

    def _esperar_voz(self, intentos):
        if self.voz.activa and intentos:
            self.after(c.MS_CIERRE_VOZ, self._esperar_voz, intentos - 1)
        else:
            self.destroy()
