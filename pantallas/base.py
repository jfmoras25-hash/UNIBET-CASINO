"""Piezas comunes a las pantallas y al inicio de una apuesta."""

import tkinter as tk
from tkinter import ttk

import config as c
from componentes.boton_casino import BotonCasino
from componentes.panel_luna import PanelLuna


def etiqueta(padre, texto="", fuente=c.TEXTO, color=c.SUAVE, **opciones):
    return tk.Label(padre, text=texto, font=fuente, bg=padre.cget("bg"), fg=color, **opciones)


class Pantalla(tk.Frame):
    def __init__(self, padre, app):
        super().__init__(padre, bg=c.FONDO, padx=c.MARGEN, pady=c.ESPACIO)
        self.app = app
        self._vinculo_ancho = None
        self._ajuste_pendiente = None

    def al_mostrar(self):
        """Actualiza la pantalla al volver a abrirla."""

    def al_ocultar(self):
        """Cierra los elementos auxiliares de la pantalla."""

    def adaptar_al_ancho(self, ajustar, ancho_minimo):
        vista = self.app.vista
        self.ancho_minimo_vista = ancho_minimo + 2*c.MARGEN

        def actualizar():
            self._ajuste_pendiente = None
            if self.app.actual is self:
                ajustar(vista.winfo_width())
                # El tamaño solicitado por los hijos cambia tras el reempaque.
                self._ajuste_pendiente = self.after(70, desplazar, 3)

        def desplazar(repasos):
            self._ajuste_pendiente = None
            if self.app.actual is self:
                vista._ajustar()
                if repasos > 1:
                    self._ajuste_pendiente = self.after(100, desplazar, repasos-1)

        def programar(_=None):
            if self.app.actual is self:
                if self._ajuste_pendiente is not None:
                    self.after_cancel(self._ajuste_pendiente)
                self._ajuste_pendiente = self.after_idle(actualizar)

        self._vinculo_ancho = vista.bind("<Configure>", programar, add="+")
        self.bind("<Map>", programar, add="+")

    def destroy(self):
        if self._vinculo_ancho is not None:
            self.app.vista.unbind("<Configure>", self._vinculo_ancho)
        if self._ajuste_pendiente is not None:
            self.after_cancel(self._ajuste_pendiente)
        super().destroy()

    def encabezado(self, titulo, volver=True):
        encabezado = tk.Frame(self, bg=c.FONDO)
        encabezado.pack(fill="x", pady=(0, c.ESPACIO))
        etiqueta(encabezado, titulo, c.TITULO, c.CLARO).pack(side="left")
        if volver:
            BotonCasino(encabezado, "Volver al menú", lambda: self.app.mostrar("menu")).pack(side="right")


class Juego(Pantalla):
    voz_en_partida = False

    def __init__(self, padre, app, titulo, saludo, *, selector=True, reglas_breves=None):
        super().__init__(padre, app)
        self.saludo = saludo
        self.reglas_breves = reglas_breves or saludo
        self.titulo_mesa = titulo
        self.dialogo_reglas = None
        self.encabezado(titulo)
        cuerpo = tk.Frame(self, bg=c.FONDO)
        cuerpo.pack(fill="both", expand=True)
        self.luna = PanelLuna(cuerpo, app)
        self.luna.pack(side="right", anchor="n", padx=(c.ESPACIO, 0))
        BotonCasino(self.luna.acciones, "Reglas", self.explicar, color=c.TINTA).pack(side="left")
        self.mesa = tk.Frame(cuerpo, bg=c.FONDO)
        self.mesa.pack(side="left", fill="both", expand=True)
        self.controles = tk.Frame(self.mesa, bg=c.FONDO)
        self.controles.pack(side="bottom", fill="x")
        self.selector = None
        self.apuesta = 0
        if selector:
            self._selector()

    def _selector(self):
        fila = tk.Frame(self.controles, bg=c.FONDO)
        fila.pack(fill="x", pady=c.PEQUENO)
        etiqueta(fila, "Apuesta en fichas", c.BOTON, c.CLARO).pack(side="left", padx=(0, c.ESPACIO))
        self.selector = ttk.Combobox(fila, values=c.APUESTAS, state="readonly", width=c.PEQUENO,
                                    font=c.TEXTO)
        self.selector.current(0)
        self.selector.pack(side="left")
        self.selector.bind("<<ComboboxSelected>>", lambda _: self.app.voz.detener())

    def al_mostrar(self):
        self.luna.decir("Te cuento cómo se juega. Pulsa Reglas para leer todos los detalles.",
                        "saludo", hablar=True, frase=self.reglas_breves)

    def al_ocultar(self):
        if self.dialogo_reglas and self.dialogo_reglas.winfo_exists():
            self.dialogo_reglas.destroy()

    def explicar(self):
        if self.app.en_juego:
            return
        if self.dialogo_reglas and self.dialogo_reglas.winfo_exists():
            self.dialogo_reglas.lift()
            return
        ventana = self.dialogo_reglas = tk.Toplevel(self)
        ventana.title(f"Reglas · {self.titulo_mesa}")
        ventana.transient(self.app)
        ventana.configure(bg=c.PANEL, padx=c.ESPACIO, pady=c.ESPACIO)
        etiqueta(ventana, self.titulo_mesa, c.SUBTITULO, c.ORO_CLARO).pack(anchor="w", pady=c.PEQUENO)
        cuerpo = tk.Frame(ventana, bg=c.PANEL)
        cuerpo.pack(fill="both", expand=True)
        texto = tk.Text(cuerpo, width=55, height=12, wrap="word", font=c.UI, bg=c.TINTA,
                        fg=c.BLANCO, padx=c.ESPACIO, pady=c.ESPACIO)
        barra = ttk.Scrollbar(cuerpo, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        texto.pack(side="left", fill="both", expand=True)
        texto.insert("1.0", self.saludo)
        texto.configure(state="disabled")
        BotonCasino(ventana, "Cerrar", ventana.destroy).pack(anchor="e", pady=c.PEQUENO)

    def comenzar(self, monto=None):
        if monto is None:
            monto = int(self.selector.get())
        if self.app.en_juego:
            return False
        if not self.app.abrir_ronda(monto):
            self.luna.decir("Elige una apuesta que puedas cubrir con tus fichas.", "triste")
            return False
        self.apuesta = monto
        if self.selector:
            self.selector.configure(state="disabled")
        self.luna.decir(f"Listo, van {monto} fichas.")
        return True

    def terminar(self, pago, mensaje, emocion, sonido=None, *, acontecimiento=None, variar=True, frase=None):
        if self.selector:
            self.selector.configure(state="readonly")
        self.luna.decir(mensaje, emocion, hablar=self.voz_en_partida and frase is not None,
                        variar=variar, frase=frase)
        if sonido:
            self.app.sonidos.reproducir(sonido)
        self.app.liquidar_ronda(pago, acontecimiento)
