import random
import tkinter as tk
from fractions import Fraction

import config as c
from componentes.boton_casino import BotonCasino
from pantallas.base import Juego, etiqueta


FRASES = {
    "natural": ("¡Blackjack! ¡Qué manera de empezar!", "¡Blackjack natural! Esa mano salió redondita."),
    "exceso": ("Uy, te pasaste de 21. Vamos con la siguiente.", "Pasaste de 21. Esta mano se nos fue."),
    "victoria": ("¡Excelente! Te llevas la mano.", "¡Bien jugado! Esta mano es tuya."),
    "derrota": ("Esta vez gana la banca.", "La banca se lleva esta mano."),
    "empate": ("Empatamos. Recuperas tus fichas.", "La mano queda en empate. Te devuelvo la apuesta."),
    "doblar": ("Si quieres, puedes doblar tu apuesta.", "Puedes doblar y recibir una última carta."),
}


def valor_mano(cartas):
    ases = sum(rango == "A" for rango, _ in cartas)
    total = sum(c.VALORES_CARTAS[rango] for rango, _ in cartas)
    while total > 21 and ases:
        ases -= 1
        total -= 10
    return total


class Blackjack(Juego):
    voz_en_partida = True

    def __init__(self, padre, app):
        super().__init__(padre, app, "Blackjack",
                         "1. Reparte para jugar contra Luna. Las cartas del 2 al 10 valen su número, las figuras "
                         "valen 10 y el as vale 1 u 11. Trata de acercarte a 21 sin pasarte.\n\n"
                         "2. Pide otra carta o plántate para conservar tu mano. Con las dos cartas iniciales y "
                         "saldo suficiente puedes doblar la apuesta y recibir una sola carta adicional. "
                         "La banca pide hasta 16 y se planta en 17 o más.\n\n"
                         "3. Pasarte de 21 es perder. Ganas si la banca se pasa o acabas con más puntos que ella. "
                         "Si ambas manos quedan iguales, recuperas la apuesta. Un natural es un as y una carta "
                         "que vale 10 al repartir. Gana a una mano sin natural. Dos naturales empatan. "
                         "La victoria normal paga 1 a 1 y el natural 3 a 2, más la devolución de la apuesta.",
                         reglas_breves="Acércate a veintiuno sin pasarte. Las figuras valen diez y el as, uno u once. "
                         "Puedes pedir o plantarte. Doblar añade una apuesta y una sola carta. "
                         "La banca se planta desde diecisiete. El empate devuelve tu apuesta. "
                         "Una victoria paga uno a uno. Un as y una carta de valor diez al repartir forman "
                         "un natural, que paga tres a dos.")
        self.fase = "espera"
        self.mazo = []
        self.mano = []
        self.banca = []
        self.oculta = True
        self._tarea = None
        self._tarea_resultado = None
        self._ultima_frase = {}
        self._compacta = None
        self._ancho, self._alto = c.MESA_TAMANO
        cuerpo = tk.Frame(self.mesa, bg=c.FONDO)
        cuerpo.pack(fill="x", expand=True)
        ancho, alto = self._ancho, self._alto
        self.lienzo = tk.Canvas(cuerpo, width=ancho, height=alto, bg=c.PANEL,
                               highlightbackground=c.ORO, highlightthickness=c.GROSOR_FINO)
        self.lienzo.pack()
        self.mensaje = etiqueta(cuerpo, "Blackjack natural · 3:2   |   Victoria normal · 1:1",
                                c.TEXTO, c.ORO_CLARO, wraplength=ancho)
        self.mensaje.pack(pady=c.PEQUENO)
        self.tarjeta_resultado = tk.Frame(cuerpo, bg=c.PANEL, highlightbackground=c.BORDE, highlightthickness=2)
        self.tarjeta_resultado.pack(fill="x", pady=c.PEQUENO)
        self.titulo_resultado = etiqueta(self.tarjeta_resultado, "Mesa abierta", c.SUBTITULO, c.ORO_CLARO)
        self.titulo_resultado.pack(pady=(c.PEQUENO, 0))
        self.importe_resultado = etiqueta(self.tarjeta_resultado, "Elige una apuesta y reparte.", c.UI_FUERTE, c.SUAVE,
                                         wraplength=540)
        self.importe_resultado.pack(pady=(0, c.PEQUENO))
        fila = tk.Frame(self.controles, bg=c.FONDO)
        fila.pack(pady=c.PEQUENO)
        self.repartir_boton = BotonCasino(fila, "Repartir", self.repartir)
        self.pedir_boton = BotonCasino(fila, "Pedir carta", self.pedir)
        self.plantar_boton = BotonCasino(fila, "Plantarse", self.plantarse)
        self.doblar_boton = BotonCasino(fila, "Doblar", self.doblar)
        for boton in (self.repartir_boton, self.pedir_boton, self.plantar_boton, self.doblar_boton):
            boton.pack(side="left", padx=c.PEQUENO)
        self._controles()
        self._dibujar_mesa()
        self.adaptar_al_ancho(self._adaptar_mesa, c.MESA_TAMANO[0])

    def _adaptar_mesa(self, ancho):
        if ancho <= 1:
            return
        compacta = ancho < c.RULETA_ANCHO_COMPACTO
        if compacta != self._compacta:
            self._compacta = compacta
            self.luna.pack_forget()
            self.mesa.pack_forget()
            if compacta:
                self.mesa.pack(side="top", fill="both", expand=True)
                self.luna.pack(side="top", pady=c.ESPACIO)
            else:
                self.luna.pack(side="right", anchor="n", padx=(c.ESPACIO, 0))
                self.mesa.pack(side="left", fill="both", expand=True)
        disponible = ancho - 2*c.MARGEN - self.app.vista.vertical.winfo_reqwidth()
        if not compacta:
            disponible -= c.LUNA_TAMANO[0] + 3*c.ESPACIO + 2
        self._ancho = min(1050, max(c.MESA_TAMANO[0], disponible))
        self.lienzo.configure(width=self._ancho)
        self._dibujar_mesa()

    @property
    def origen(self):
        return self._ancho-c.CARTA[0]-22, self._alto/2-c.CARTA[1]/2

    def _puede_doblar(self):
        return (self.fase == "jugador" and len(self.mano) == 2
                and self.app.jugador.fichas >= self.apuesta)

    def _frase(self, tipo):
        frase = random.choice([opcion for opcion in FRASES[tipo] if opcion != self._ultima_frase.get(tipo)])
        self._ultima_frase[tipo] = frase
        return frase

    def _controles(self):
        turno = self.fase == "jugador"
        self.repartir_boton.configure(state="normal" if self.fase == "espera" else "disabled")
        for boton in (self.pedir_boton, self.plantar_boton):
            boton.configure(state="normal" if turno else "disabled")
        self.doblar_boton.configure(state="normal" if self._puede_doblar() else "disabled")

    def _programar(self, ms, accion, *args):
        def ejecutar():
            self._tarea = None
            if not self.app._cerrando:
                accion(*args)
        self._tarea = self.after(ms, ejecutar)

    def repartir(self):
        if not self.comenzar():
            return
        self._cancelar_revelado()
        self.titulo_resultado.configure(text="Mano en juego", font=c.SUBTITULO)
        self.importe_resultado.configure(text=f"Apuesta inicial · {self.apuesta} fichas")
        self.mazo = [(rango, palo) for palo in c.PALOS for rango in c.VALORES_CARTAS]
        random.shuffle(self.mazo)
        self.mano.clear()
        self.banca.clear()
        self.oculta = True
        self.fase = "reparto"
        self.mensaje.configure(text="Luna está repartiendo…")
        self._controles()
        self._dibujar_mesa()
        self._repartir_inicial(0)

    def _repartir_inicial(self, indice):
        if indice == 4:
            self._revisar_naturales()
            return
        mano = self.mano if indice % 2 == 0 else self.banca
        self._entregar(mano, lambda: self._repartir_inicial(indice+1))

    def _entregar(self, mano, al_llegar):
        carta = self.mazo.pop()
        oculta = mano is self.banca and self.oculta and len(mano) == 1

        def animar(paso):
            destino = self._posicion(mano, len(mano))
            self.lienzo.delete("vuelo")
            if paso == c.PASOS_CARTA:
                mano.append(carta)
                self._dibujar_mesa()
                self.app.sonidos.reproducir("carta")
                self._programar(c.PAUSA_CARTA, al_llegar)
                return
            t = 1 - (1-paso/c.PASOS_CARTA)**3
            x, y = (a+(b-a)*t for a, b in zip(self.origen, destino))
            self._dibujar_carta(carta, x, y, oculta, "vuelo")
            self._programar(c.MS_CARTA, animar, paso+1)

        animar(0)

    def _revisar_naturales(self):
        natural = valor_mano(self.mano) == 21
        banca_natural = valor_mano(self.banca) == 21
        if natural and banca_natural:
            self._revelar(lambda: self._resolver(self.apuesta, "Dos blackjack naturales. Recuperas tu apuesta.", "neutral"))
        elif natural:
            cobro = self.apuesta * 5 // 2
            self._revelar(lambda: self._resolver(cobro, f"¡Blackjack natural! Cobras {cobro} fichas.",
                                               "feliz", acontecimiento="natural"))
        elif banca_natural:
            self._revelar(lambda: self._resolver(0, "La banca tiene blackjack natural.", "triste"))
        else:
            self._turno_jugador()

    def _turno_jugador(self):
        self.fase = "jugador"
        self._controles()
        total = valor_mano(self.mano)
        self.mensaje.configure(text=f"Tu turno · {total} puntos")
        puede = self._puede_doblar()
        opciones = "Pide una carta, plántate o dobla." if puede else "Pide una carta o plántate."
        self.luna.decir(f"Tienes {total}. {opciones}", hablar=puede, frase=self._frase("doblar") if puede else None)

    def pedir(self):
        if self.fase == "jugador":
            self._siguiente_carta()

    def _siguiente_carta(self, doblada=False):
        self.fase = "carta"
        self._controles()
        self._entregar(self.mano, lambda: self._revisar_jugador(doblada))

    def _revisar_jugador(self, doblada):
        total = valor_mano(self.mano)
        if total > 21:
            self._revelar(lambda: self._resolver(0, f"Te pasaste con {total}. Luna gana.", "triste", tipo="exceso"))
        elif total == 21 or doblada:
            self._ceder_turno()
        else:
            self._turno_jugador()

    def doblar(self):
        if not self._puede_doblar():
            return
        if self.app.ampliar_apuesta(self.apuesta):
            self.apuesta *= 2
            self._dibujar_mesa()
            self.importe_resultado.configure(text=f"Apuesta doblada · {self.apuesta} fichas")
            self.luna.decir(f"Doblas a {self.apuesta} fichas. Recibes una última carta.")
            self.app.sonidos.reproducir("fichas")
            self._siguiente_carta(doblada=True)

    def plantarse(self):
        if self.fase == "jugador":
            self._ceder_turno()

    def _ceder_turno(self):
        self.mensaje.configure(text="Turno de Luna…")
        self.luna.decir("Me toca. Revelo mi carta oculta.")
        self._revelar(lambda: self._programar(c.MS_BANCA, self._turno_banca))

    def _revelar(self, al_revelar):
        self.fase = "banca"
        self._controles()
        ancho, alto = c.CARTA
        self.lienzo.delete("oculta")

        def girar(paso):
            self.lienzo.delete("volteo")
            self.lienzo.delete("oculta")
            x, y = self._posicion(self.banca, 1)
            mitad = abs(4-paso)*ancho/8
            if paso == 8:
                self.oculta = False
                self._dibujar_mesa()
                self.app.sonidos.reproducir("carta")
                self._programar(c.PAUSA_CARTA, al_revelar)
                return
            centro = x + ancho/2
            self.lienzo.create_rectangle(centro-mitad, y, centro+mitad, y+alto,
                                         fill=c.TINTA if paso < 4 else c.BLANCO, outline=c.ORO,
                                         width=2, tags="volteo")
            self._programar(c.MS_CARTA, girar, paso+1)

        girar(0)

    def _turno_banca(self):
        total = valor_mano(self.banca)
        if total < c.REGLA_BANCA:
            self._entregar(self.banca, lambda: self._programar(c.MS_BANCA, self._turno_banca))
            return
        jugador = valor_mano(self.mano)
        if total > 21 or jugador > total:
            pago = self.apuesta * 2
            mensaje = (f"La banca se pasó con {total}. Cobras {pago} fichas." if total > 21
                       else f"Ganas {jugador} a {total}. Cobras {pago} fichas.")
            self._resolver(pago, mensaje, "feliz")
        elif jugador == total:
            self._resolver(self.apuesta, f"Empate a {total}. Recuperas {self.apuesta} fichas.", "neutral")
        else:
            self._resolver(0, f"La banca gana {total} a {jugador}.", "triste")

    def _resolver(self, pago, mensaje, emocion, *, acontecimiento=None, tipo=None):
        if self.fase == "espera" or not self.app.en_juego:
            return
        if tipo is None:
            tipo = ("natural" if acontecimiento == "natural" else "victoria" if pago > self.apuesta
                    else "empate" if pago == self.apuesta else "derrota")
        titulos = {"natural": "¡Blackjack natural!", "victoria": "¡Ganaste la mano!",
                   "empate": "Empate", "exceso": "Te pasaste", "derrota": "Gana la banca"}
        neto = pago - self.apuesta
        if neto > 0:
            proporcion = Fraction(neto, self.apuesta)
            importe = f"+{neto} fichas netas · Cobro {pago} · Pago {proporcion.numerator}:{proporcion.denominator}"
        elif neto == 0:
            importe = f"Te devolvemos las {pago} fichas apostadas."
        else:
            importe = f"Perdiste {-neto} fichas · {valor_mano(self.mano)} puntos en tu mano."
        self.titulo_resultado.configure(text=titulos[tipo])
        self.importe_resultado.configure(text=importe)
        self._animar_resultado()
        self.fase = "espera"
        self.oculta = False
        self.mensaje.configure(text=mensaje)
        sonido = {"feliz": "ganar", "triste": "perder"}.get(emocion)
        self.terminar(pago, mensaje, emocion, sonido, acontecimiento=acontecimiento,
                      variar=False, frase=self._frase(tipo))
        self._dibujar_mesa()
        self._controles()

    def _cancelar_revelado(self):
        if self._tarea_resultado is not None:
            self.after_cancel(self._tarea_resultado)
            self._tarea_resultado = None
        self.tarjeta_resultado.configure(highlightbackground=c.BORDE)

    def _animar_resultado(self, paso=0):
        colores = (c.BORDE, c.BRONCE, c.ORO, c.ORO_CLARO, c.ORO)
        tamanos = (20, 22, 25, 27, 26)
        self.tarjeta_resultado.configure(highlightbackground=colores[paso])
        self.titulo_resultado.configure(font=(c.FUENTE, tamanos[paso], "bold"), fg=colores[min(paso + 2, 3)])
        self._tarea_resultado = (self.after(45, self._animar_resultado, paso + 1)
                                 if paso + 1 < len(colores) else None)

    def _posicion(self, mano, indice):
        y = c.MESA_FILAS[0 if mano is self.banca else 1]
        paso = min(c.CARTA_PASO, (self.origen[0]-c.CARTA[0]-40)//max(1, len(mano)-1, indice))
        return 23 + indice*paso, y+c.MESA_MARGEN_CARTA

    def _dibujar_mesa(self):
        self.lienzo.delete("all")
        ancho, alto = self._ancho, self._alto
        self.lienzo.create_rectangle(7, 7, ancho-7, alto-7, outline=c.BORDE, width=2)
        self.lienzo.create_line(19, alto/2, self.origen[0]-12, alto/2, fill=c.BORDE, dash=(4, 5))
        self._dibujar_carta(("A", c.PALOS[0]), *self.origen, True, "mazo")
        for nombre, cartas, y in zip(("Luna · Banca", "Tu mano"), (self.banca, self.mano), c.MESA_FILAS):
            tapada = self.oculta and cartas is self.banca
            visibles = cartas[:1] if tapada else cartas
            total = f" · {valor_mano(visibles)}" if visibles else ""
            self.lienzo.create_text(c.ESPACIO, y, text=f"{nombre}{total}", anchor="nw",
                                    fill=c.CLARO, font=c.BOTON)
            for indice, carta in enumerate(cartas):
                oculta = tapada and indice == 1
                self._dibujar_carta(carta, *self._posicion(cartas, indice), oculta,
                                    "oculta" if oculta else "repartida")
        x, y = self.origen[0]+c.CARTA[0]/2, alto-57
        self.lienzo.create_text(x, 42, text=f"Saldo\n{self.app.jugador.fichas:,}", justify="center",
                                font=c.UI_FUERTE, fill=c.CLARO)
        if self.apuesta:
            for i in (3, 0):
                self.lienzo.create_oval(x-25, y-13+i, x+25, y+13+i, fill=c.BRONCE if i else c.ORO_CLARO,
                                        outline=c.ORO)
            self.lienzo.create_text(x, y, text=str(self.apuesta), font=c.UI_FUERTE, fill=c.TINTA)
            self.lienzo.create_text(x, y+29, text="Apuesta", font=c.UI_FUERTE, fill=c.ORO_CLARO)

    def _dibujar_carta(self, carta, x, y, oculta, etiqueta_carta):
        rango, palo = carta
        ancho, alto = c.CARTA
        color = c.ROJO if palo in ("♥", "♦") else c.NEGRO
        self.lienzo.create_rectangle(x, y, x+ancho, y+alto, fill=c.TINTA if oculta else c.BLANCO,
                                     outline=c.ORO, width=2, tags=etiqueta_carta)
        if oculta:
            imagen = self.app.imagenes.obtener(c.IMAGENES_CARTAS / "dorso.png", c.CARTA)
            if imagen:
                self.lienzo.create_image(x+ancho/2, y+alto/2, image=imagen, tags=etiqueta_carta)
                return
        else:
            for a, b, ancla in ((x+9, y+4, "nw"), (x+ancho-9, y+alto-4, "se")):
                self.lienzo.create_text(a, b, text=rango, fill=color, anchor=ancla,
                                        font=c.CARTA_TEXTO, tags=etiqueta_carta)
        self.lienzo.create_text(x+ancho/2, y+alto/2, text="U" if oculta else palo,
                                fill=c.ORO if oculta else color, font=c.SUBTITULO, tags=etiqueta_carta)

    def destroy(self):
        self._cancelar_revelado()
        if self._tarea is not None:
            self.after_cancel(self._tarea)
        super().destroy()
