import tkinter as tk
from tkinter import ttk

import config as c
from pantallas.base import Pantalla, etiqueta


class Ranking(Pantalla):
    def __init__(self, padre, app):
        super().__init__(padre, app)
        self.encabezado("RANKING")
        etiqueta(self, "Clasificación por el máximo de fichas alcanzado.", color=c.CLARO).pack(
            anchor="w", pady=(0, c.ESPACIO)
        )
        marco = tk.Frame(self, bg=c.FONDO)
        marco.pack(fill="both", expand=True)
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("Casino.Treeview", background=c.PANEL, fieldbackground=c.PANEL,
                         foreground=c.BLANCO, font=c.TEXTO, rowheight=c.ALTURA_FILA)
        estilo.configure("Casino.Treeview.Heading", background=c.PRINCIPAL, foreground=c.TINTA, font=c.BOTON)
        estilo.map("Casino.Treeview", background=[("selected", c.ACENTO_HOVER)])
        columnas = ("puesto", "nombre", "maximo")
        self.tabla = ttk.Treeview(marco, columns=columnas, show="headings", style="Casino.Treeview",
                                 height=c.RANKING_FILAS)
        for clave, titulo, ancho in zip(columnas, ("Puesto", "Jugador", "Fichas máximas"), c.RANKING_COLUMNAS):
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w" if clave == "nombre" else "center")
        scroll = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)
        self.tabla.tag_configure("propio", foreground=c.ORO_CLARO)

    def al_mostrar(self):
        self.tabla.delete(*self.tabla.get_children())
        for puesto, jugador in enumerate(self.app.guardado.mejores(), start=1):
            etiquetas = ("propio",) if jugador is self.app.jugador else ()
            self.tabla.insert("", "end", values=(puesto, jugador.nombre, f"{jugador.maximo:,}"), tags=etiquetas)
