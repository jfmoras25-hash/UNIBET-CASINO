"""Área desplazable para que todos los controles sigan disponibles en ventanas pequeñas."""

import tkinter as tk
from tkinter import ttk

import config as c


class Vista(tk.Frame):
    def __init__(self, padre):
        super().__init__(padre, bg=c.FONDO)
        self.lienzo = tk.Canvas(self, bg=c.FONDO, highlightthickness=0)
        self.lienzo.grid(row=0, column=0, sticky="nsew")
        self.vertical = ttk.Scrollbar(self, orient="vertical", command=self.lienzo.yview)
        self.horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.lienzo.xview)
        self.lienzo.configure(yscrollcommand=self.vertical.set, xscrollcommand=self.horizontal.set)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.contenido = tk.Frame(self.lienzo, bg=c.FONDO)
        self.ventana = self.lienzo.create_window(0, 0, window=self.contenido, anchor="nw")
        self.lienzo.bind("<Configure>", self._ajustar)
        self.contenido.bind("<Configure>", self._ajustar)
        self._ajuste_contenido = None
        padre.bind("<Configure>", self._contenido_cambio, add="+")
        padre.bind("<MouseWheel>", self._rueda, add="+")
        padre.bind("<Shift-MouseWheel>", self._rueda, add="+")
        self.transicion = None

    def _contenido_cambio(self, evento):
        # Un hijo puede encogerse aunque el marco que lo aloja siga con su ancho anterior.
        if self._ajuste_contenido is None and str(evento.widget).startswith(f"{self.contenido}."):
            self._ajuste_contenido = self.after_idle(self._medir_contenido)

    def _medir_contenido(self):
        self._ajuste_contenido = None
        self._ajustar()

    def _ajustar(self, _=None):
        ancho, alto = self.winfo_width(), self.winfo_height()
        necesario_x, necesario_y = self.contenido.winfo_reqwidth(), self.contenido.winfo_reqheight()
        # Las pantallas adaptables se reordenan al cambiar el ancho; su solicitud anterior es transitoria.
        necesario_x = getattr(getattr(self.master, "actual", None), "ancho_minimo_vista", necesario_x)
        barra_x, barra_y = self.vertical.winfo_reqwidth(), self.horizontal.winfo_reqheight()
        desplazamiento_y = necesario_y > alto
        desplazamiento_x = necesario_x > ancho - barra_x * desplazamiento_y
        desplazamiento_y = necesario_y > alto - barra_y * desplazamiento_x
        desplazamiento_x = necesario_x > ancho - barra_x * desplazamiento_y
        if desplazamiento_y:
            self.vertical.grid(row=0, column=1, sticky="ns")
        else:
            self.vertical.grid_remove()
        if desplazamiento_x:
            self.horizontal.grid(row=1, column=0, sticky="ew")
        else:
            self.horizontal.grid_remove()
        ancho = max(necesario_x, ancho - barra_x * desplazamiento_y)
        alto = max(necesario_y, alto - barra_y * desplazamiento_x)
        self.lienzo.itemconfigure(self.ventana, width=ancho, height=alto)
        self.lienzo.configure(scrollregion=(0, 0, ancho, alto))

    def _rueda(self, evento):
        if not str(evento.widget).startswith(str(self.contenido)):
            return
        if isinstance(evento.widget, (ttk.Combobox, ttk.Treeview, tk.Scale)):
            return
        unidades = -1 if evento.delta > 0 else 1
        if evento.state & 1:
            self.lienzo.xview_scroll(unidades, "units")
        else:
            self.lienzo.yview_scroll(unidades, "units")

    def entrar(self):
        if self.transicion is not None:
            self.after_cancel(self.transicion)
        self.lienzo.xview_moveto(0)
        self.lienzo.yview_moveto(0)
        self._deslizar(0)

    def _deslizar(self, paso):
        pasos = 9
        x = round(24 * (1 - paso / pasos) ** 3)
        self.lienzo.coords(self.ventana, x, 0)
        self.transicion = self.after(15, self._deslizar, paso + 1) if paso < pasos else None

    def destroy(self):
        if self._ajuste_contenido is not None:
            self.after_cancel(self._ajuste_contenido)
        if self.transicion is not None:
            self.after_cancel(self.transicion)
        super().destroy()
