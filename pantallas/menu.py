import tkinter as tk

import config as c
from componentes.boton_casino import BotonCasino
from componentes.panel_luna import PanelLuna
from pantallas.base import Pantalla, etiqueta


class Acceso(Pantalla):
    INSTRUCCION = "¿Ya jugaste? Recupera tu perfil para continuar con tus fichas."

    def __init__(self, padre, app):
        super().__init__(padre, app)
        centro = tk.Frame(self, bg=c.FONDO)
        centro.pack(fill="x", expand=True, pady=c.ESPACIO)
        self.luna = PanelLuna(centro, app, c.LUNA_MENU)
        self.acceso = acceso = tk.Frame(centro, bg=c.FONDO)
        self._compacta = None
        self._emblema(acceso)
        etiqueta(acceso, "UNIBET", (c.FUENTE, 60, "bold"), c.ORO_CLARO).pack(fill="x")
        etiqueta(acceso, "La suerte comienza contigo", (c.FUENTE, 17, "italic"), c.ORO).pack(fill="x")
        tk.Frame(acceso, height=1, width=150, bg=c.BRONCE).pack(pady=c.ESPACIO)
        ficha = tk.Frame(acceso, bg=c.PANEL, padx=c.MARGEN, pady=c.MARGEN,
                         highlightbackground=c.ORO, highlightthickness=2)
        ficha.pack(fill="x", pady=c.ESPACIO)
        etiqueta(ficha, "Registro del casino", c.SUBTITULO, c.ORO_CLARO).pack(anchor="w", pady=(0, c.ESPACIO))
        etiqueta(ficha, "Nombre del jugador", c.UI_FUERTE, c.CLARO).pack(anchor="w")
        self.nombre = tk.Entry(ficha, font=c.SUBTITULO, width=c.ENTRADA_ANCHO, bg=c.TINTA,
                               fg=c.BLANCO, insertbackground=c.BLANCO, relief="flat",
                               highlightthickness=2, highlightbackground=c.BRONCE, highlightcolor=c.ORO_CLARO)
        self.nombre.pack(fill="x", pady=c.ESPACIO, ipady=c.ESPACIO)
        self.nombre.bind("<Return>", lambda _: self.entrar())
        self.aviso = etiqueta(ficha, self.INSTRUCCION, c.UI, justify="left", wraplength=340)
        self.aviso.pack(fill="x", anchor="w", pady=(0, c.ESPACIO))
        crear = BotonCasino(ficha, "Crear perfil y entrar", self.entrar)
        crear.configure(font=c.SUBTITULO, highlightbackground=c.ORO)
        crear.pack(fill="x", ipady=c.PEQUENO)
        BotonCasino(ficha, "Recuperar perfil", lambda: self.entrar(recuperar=True), color=c.PANEL_HOVER).pack(
            fill="x", pady=(c.PEQUENO, 0))
        self._adaptar_registro(c.VENTANA[0])
        self.adaptar_al_ancho(self._adaptar_registro, 520)

    @staticmethod
    def _emblema(padre):
        emblema = tk.Canvas(padre, width=154, height=64, bg=c.FONDO, highlightthickness=0)
        emblema.pack()
        emblema.create_polygon(22, 18, 55, 9, 68, 51, 35, 60, fill=c.PANEL, outline=c.ORO, width=2)
        emblema.create_polygon(99, 9, 132, 18, 119, 60, 86, 51, fill=c.PANEL, outline=c.ORO, width=2)
        emblema.create_text(44, 34, text="♠", fill=c.ORO_CLARO, font=c.SIMBOLO)
        emblema.create_text(110, 34, text="♦", fill=c.ORO_CLARO, font=c.SIMBOLO)
        emblema.create_oval(51, 4, 103, 56, fill=c.TINTA, outline=c.ORO, width=3)
        emblema.create_oval(59, 12, 95, 48, outline=c.ORO_CLARO, width=2, dash=(4, 3))
        emblema.create_text(77, 30, text="U", fill=c.ORO_CLARO, font=c.SUBTITULO)

    def _adaptar_registro(self, ancho):
        compacta = ancho < c.SALON_ANCHO_COMPACTO
        if compacta == self._compacta:
            return
        self._compacta = compacta
        self.luna.pack_forget()
        self.acceso.pack_forget()
        if compacta:
            self.acceso.pack(side="top", fill="x", padx=c.ESPACIO)
            self.luna.pack(side="top", pady=c.ESPACIO)
        else:
            self.luna.pack(side="right", padx=(2*c.MARGEN, 0))
            self.acceso.pack(side="left", fill="x", expand=True)

    def al_mostrar(self):
        self.nombre.delete(0, tk.END)
        self.aviso.configure(text=self.INSTRUCCION, fg=c.SUAVE)
        self.nombre.focus_set()
        mensaje = "¡Bienvenido a UNIBET! Registra tu nombre o recupera tu perfil para entrar."
        self.luna.decir(mensaje, "saludo")
        self.luna.frase_repetible = mensaje

    def entrar(self, *, recuperar=False):
        nombre = self.nombre.get().strip()
        if not nombre or len(nombre) > c.NOMBRE_MAXIMO or not nombre.isprintable():
            self.aviso.configure(text=f"Escribe un nombre de 1 a {c.NOMBRE_MAXIMO} caracteres.", fg=c.ORO_CLARO)
            return
        perfil = self.app.guardado.buscar(nombre)
        if perfil is not None and not recuperar:
            self.aviso.configure(text="Ese nombre ya está registrado. Usa Recuperar perfil para continuar.",
                                 fg=c.ORO_CLARO)
            return
        if perfil is None and recuperar:
            self.aviso.configure(text="Ese perfil no existe. Revisa el nombre o crea un perfil.", fg=c.ORO_CLARO)
            return
        self.app.acceder(nombre)


class TarjetaJuego(tk.Canvas):
    def __init__(self, padre, titulo, detalle, juego, accion, imagenes):
        ancho, alto = c.TARJETA_MENU
        super().__init__(padre, width=ancho, height=alto, bg=c.FONDO, highlightthickness=0,
                         cursor="hand2", takefocus=True)
        self.titulo, self.detalle, self.juego = titulo, detalle, juego
        self.imagenes = imagenes
        self.activa = False
        self.bind("<Configure>", lambda evento: self._dibujar(evento.width, evento.height))
        self.bind("<Enter>", lambda _: self._enfocar(True))
        self.bind("<Leave>", lambda _: self._enfocar(self.focus_get() is self))
        self.bind("<FocusIn>", lambda _: self._enfocar(True))
        self.bind("<FocusOut>", lambda _: self._enfocar(False))
        for evento in ("<Button-1>", "<Return>", "<space>"):
            self.bind(evento, lambda _: accion())
        self._dibujar(ancho, alto)

    def _dibujar(self, ancho, alto):
        self.delete("all")
        x1, y1, x2, y2, r = 2, 2, ancho-2, alto-2, 19
        puntos = (x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2,
                  x2-r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1)
        self.fondo = self.create_polygon(*puntos, smooth=True, fill=c.PANEL, outline=c.BORDE, width=2)
        self.create_line(20, 13, ancho-20, 13, fill=c.ORO, width=2)
        self.create_text(21, 31, text=self.titulo, anchor="nw", font=c.TARJETA_TITULO, fill=c.BLANCO)
        self.create_text(22, 73, text=self.detalle, anchor="nw", width=max(130, ancho-144),
                         font=c.TARJETA_DETALLE, fill=c.SUAVE)
        self._icono(self.juego, ancho-68, 103)
        self.create_rectangle(21, alto-48, 137, alto-16, fill=c.ORO_CLARO, outline=c.ORO,
                              tags="entrada")
        self.create_text(79, alto-32, text="Entrar a jugar  ›", font=c.UI_FUERTE, fill=c.TINTA)
        self._enfocar(self.activa)

    def _enfocar(self, activa):
        self.activa = activa
        self.itemconfigure(self.fondo, fill=c.PANEL_HOVER if activa else c.PANEL,
                           outline=c.ORO if activa else c.BORDE)
        self.itemconfigure("entrada", fill=c.ORO if activa else c.ORO_CLARO)

    def _icono(self, juego, x, y):
        if juego == "ruleta":
            radio = 43
            for i in range(16):
                color = (c.VERDE if i == 0 else c.ROJO if i % 2 else c.NEGRO)
                self.create_arc(x-radio, y-radio, x+radio, y+radio, start=i*22.5,
                                extent=22.5, fill=color, outline=c.ORO)
            self.create_oval(x-46, y-46, x+46, y+46, outline=c.ORO, width=2)
            self.create_oval(x-22, y-22, x+22, y+22, fill=c.TINTA, outline=c.ORO, width=2)
            self.create_oval(x-6, y-6, x+6, y+6, fill=c.ORO, outline="")
            self.create_oval(x+13, y-37, x+22, y-28, fill=c.BLANCO, outline="")
        elif juego == "tragamonedas":
            self.create_rectangle(x-51, y-28, x+51, y+28, fill=c.TINTA, outline=c.ORO, width=2)
            for dx, simbolo in zip((-33, 0, 33), ("cereza", "siete", "estrella")):
                self.create_rectangle(x+dx-14, y-22, x+dx+14, y+22, fill=c.PANEL, outline=c.BORDE)
                imagen = self.imagenes.obtener(c.IMAGENES_SIMBOLOS / f"{simbolo}.png", (25, 29))
                if imagen:
                    self.create_image(x+dx, y, image=imagen)
                else:
                    self.create_text(x+dx, y, text="7", font=c.UI_FUERTE, fill=c.PRINCIPAL)
        elif juego == "blackjack":
            for dx, dy, archivo, texto in ((-20, -9, "dorso.png", "U"), (14, 5, "a_picas.png", "A")):
                imagen = self.imagenes.obtener(c.IMAGENES_CARTAS / archivo, (49, 66))
                if imagen:
                    self.create_image(x+dx, y+dy, image=imagen)
                else:
                    self.create_rectangle(x+dx-23, y+dy-33, x+dx+23, y+dy+33, fill=c.TINTA, outline=c.ORO)
                    self.create_text(x+dx, y+dy, text=texto, font=c.SUBTITULO, fill=c.ORO)
        else:
            self.create_rectangle(x-48, y-30, x+48, y+30, fill=c.TINTA, outline=c.ORO_CLARO, width=3)
            for dx in range(-36, 37, 12):
                self.create_line(x+dx, y-28, x+dx, y+28, fill=c.BORDE)
            for dy in (-15, 0, 15):
                self.create_line(x-46, y+dy, x+46, y+dy, fill=c.BORDE)
            self.create_oval(x+13, y+6, x+39, y+32, fill=c.BLANCO, outline=c.TINTA, width=2)
            self.create_oval(x+21, y+15, x+31, y+25, fill=c.TINTA)


class Menu(Pantalla):
    def __init__(self, padre, app):
        super().__init__(padre, app)
        self.bienvenida_pendiente = True
        centro = tk.Frame(self, bg=c.FONDO)
        centro.pack(fill="x", expand=True)
        self.luna = PanelLuna(centro, app, c.LUNA_MENU)
        self.luna.pack(side="right", anchor="n", padx=(c.MARGEN, 0))
        salon = tk.Frame(centro, bg=c.FONDO)
        salon.pack(side="left", anchor="n")
        self.salon = salon
        self._compacto = None
        self.tarjetas = []
        etiqueta(salon, "Salón de juegos", c.TITULO, c.ORO_CLARO).pack(anchor="w")
        self.saludo = etiqueta(salon, fuente=c.UI, color=c.CLARO)
        self.saludo.pack(anchor="w", pady=(0, c.ESPACIO))
        mesas = tk.Frame(salon, bg=c.FONDO)
        mesas.pack(anchor="w", pady=c.ESPACIO)
        opciones = (
            ("Ruleta europea", "37 números, del cero verde al 36.", "ruleta"),
            ("Tragamonedas", "Tres rodillos. Tres sietes dan el jackpot.", "tragamonedas"),
            ("Blackjack", "Acércate a 21 y juega contra la banca.", "blackjack"),
            ("Penales", "Cinco tiros para vencer al portero.", "penales"),
        )
        for indice, (titulo, detalle, ruta) in enumerate(opciones):
            tarjeta = TarjetaJuego(mesas, titulo, detalle, ruta, lambda destino=ruta: app.mostrar(destino), app.imagenes)
            tarjeta.grid(row=indice // 2, column=indice % 2, padx=(0, c.ESPACIO), pady=c.PEQUENO)
            self.tarjetas.append(tarjeta)
        acciones = tk.Frame(salon, bg=c.FONDO)
        acciones.pack(anchor="w", pady=c.ESPACIO)
        BotonCasino(acciones, "Ranking", lambda: app.mostrar("ranking"), color=c.TINTA).pack(side="left")
        self.bono = BotonCasino(acciones, "", self._bono, color=c.TINTA)
        self.bono.pack(side="left", padx=c.PEQUENO)
        BotonCasino(acciones, "Cambiar jugador", app.salir_perfil, color=c.TINTA).pack(side="left")
        self.rescate = BotonCasino(salon, "Recuperar fichas", app.mostrar_quiebra)
        self.aviso = etiqueta(salon, fuente=c.UI, color=c.CLARO)
        self.aviso.pack(anchor="w")
        self.adaptar_al_ancho(self._adaptar_salon, 2*(c.TARJETA_MENU[0]+c.ESPACIO))

    def _adaptar_salon(self, ancho):
        if ancho <= 1:
            return
        compacto = ancho < c.SALON_ANCHO_COMPACTO
        if compacto != self._compacto:
            self._compacto = compacto
            self.luna.pack_forget()
            self.salon.pack_forget()
            if compacto:
                self.salon.pack(side="top", anchor="n")
                self.luna.pack(side="top", pady=c.ESPACIO)
            else:
                self.luna.pack(side="right", anchor="n", padx=(c.MARGEN, 0))
                self.salon.pack(side="left", anchor="n")
        disponible = ancho - 2*c.MARGEN - self.app.vista.vertical.winfo_reqwidth()
        if not compacto:
            disponible -= c.LUNA_MENU[0] + 2*c.ESPACIO + 2 + c.MARGEN
        ancho_tarjeta = min(450, max(c.TARJETA_MENU[0], disponible//2-c.ESPACIO))
        for tarjeta in self.tarjetas:
            tarjeta.configure(width=ancho_tarjeta)

    def al_mostrar(self):
        self.aviso.configure(text="")
        jugador = self.app.jugador
        self.saludo.configure(text=f"Jugador · {jugador.nombre}")
        mensaje = (f"{jugador.nombre}, puedes reclamar tu bono diario o elegir una mesa."
                   if jugador.puede_reclamar_diario else f"{jugador.nombre}, ¿qué mesa quieres visitar?")
        self.luna.decir(mensaje, "saludo", hablar=self.bienvenida_pendiente,
                        frase=f"¡Qué bueno verte, {jugador.nombre}! Elige tu mesa.")
        self.bienvenida_pendiente = False
        self.actualizar()

    def actualizar(self):
        jugador = self.app.jugador
        estado = jugador.puede_reclamar_diario
        self.bono.configure(text=f"Bono diario +{c.BONO_DIARIO}" if estado else "Bono diario reclamado",
                            state="normal" if estado else "disabled")
        if jugador.necesita_rescate:
            self.rescate.pack(pady=c.PEQUENO, before=self.aviso, anchor="w")
        else:
            self.rescate.pack_forget()

    def _bono(self):
        if self.app.jugador.reclamar_diario():
            self.app.actualizar()
            self.aviso.configure(text=f"Recibiste {c.BONO_DIARIO} fichas.")
            self.luna.decir(f"El bono diario añade {c.BONO_DIARIO} fichas a tu saldo.", "feliz", hablar=True)
            self.app.sonidos.reproducir("fichas")
