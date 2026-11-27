import math
import random
import tkinter as tk
from time import perf_counter

import config as c
from componentes.boton_casino import BotonCasino
from pantallas.base import Juego, etiqueta


DOCENAS = ("1–12", "13–24", "25–36")
SIMPLES = ("1–18", "Par", "Rojo", "Negro", "Impar", "19–36")


def color_numero(numero):
    if numero == 0:
        return "Verde"
    return "Rojo" if numero in c.NUMEROS_ROJOS else "Negro"


def clasificar_numero(numero):
    if numero == 0:
        return None, None, None
    paridad = "Impar" if numero % 2 else "Par"
    mitad = "1–18" if numero <= 18 else "19–36"
    return paridad, mitad, DOCENAS[(numero - 1) // 12]


def anuncio_ruleta(numero):
    color = color_numero(numero).lower()
    paridad, _, _ = clasificar_numero(numero)
    if paridad:
        return f"¡La bola cayó en el número {numero}, color {color}! ¡Es {paridad.lower()}!"
    return f"¡La bola cayó en el cero! Es de color {color}."


def multiplicador(numero, tipo, exacto=0):
    """Devuelve el cobro total, incluida la ficha original si la apuesta gana."""
    if type(tipo) is int:
        return 36 if numero == tipo else 0
    if tipo == "Número":
        return 36 if numero == exacto else 0
    if tipo == "Verde":
        return 36 if numero == 0 else 0
    if numero == 0:
        return 0
    paridad, mitad, docena = clasificar_numero(numero)
    if tipo == docena:
        return 3
    return 2 if tipo in (paridad, mitad, color_numero(numero)) else 0


class Ruleta(Juego):
    COLORES = {"Verde": c.VERDE, "Rojo": c.ROJO, "Negro": c.NEGRO}
    voz_en_partida = True

    def __init__(self, padre, app):
        super().__init__(padre, app, "Ruleta europea",
                         "1. Elige una denominación y pulsa una o más casillas. Usa clic derecho para retirar una "
                         "ficha. Confirma para descontar el total y girar.\n\n"
                         "2. Un pleno acierta un solo número y paga 35 a 1, más la devolución de esa apuesta (×36). "
                         "Rojo, negro, par, impar y las mitades 1–18 y 19–36 pagan 1 a 1 (×2 al cobrar). "
                         "Las docenas 1–12, 13–24 y 25–36 pagan 2 a 1 (×3 al cobrar).\n\n"
                         "3. Si sale cero, solo gana la ficha apostada al cero. Las apuestas que cubren el "
                         "número ganador se cobran y se suman. Las demás se pierden.",
                         selector=False,
                         reglas_breves="Elige una ficha, colócala y confirma. El número exacto paga treinta y cinco a uno. "
                         "Color, paridad y mitades pagan uno a uno. Las docenas pagan dos a uno. "
                         "Si sale cero, solo gana la apuesta al cero. Las demás fichas se pierden.")
        self.configure(pady=c.PEQUENO)
        self.angulo = 0
        self.ganador = None
        self.fichas_colocadas = []
        self.casillas = {}
        self.enfocada = None
        self.boton_fichas = {}
        self.ficha = tk.IntVar(self, c.FICHAS_RULETA[0])
        self._tarea = None
        self._tarea_resultado = None
        self._tarea_ajuste = None
        self._numero_en_giro = None
        self._luna_lateral = self._tablero_lateral = None
        self._lado = c.RUEDA_MINIMA
        self._casilla_ancho = 32
        self._bola = None
        self._escena()
        self._crear_controles()
        self.controles.pack_forget()
        self._distribuir_mesa(False)
        self.ancho_minimo_vista = c.RUEDA_MINIMA + c.RULETA_RESUMEN_ANCHO + c.ESPACIO + 2*c.MARGEN
        self._dibujar_rueda()
        self._ajuste_vista = app.vista.bind("<Configure>", self._ajustar, add="+")

    def _escena(self):
        self.rueda = tk.Canvas(self.mesa, width=self._lado, height=self._lado,
                               bg=c.FONDO, highlightthickness=0)
        self.resumen = tk.Frame(self.mesa, bg=c.PANEL, width=c.RULETA_RESUMEN_ANCHO,
                               padx=c.ESPACIO, pady=c.ESPACIO,
                               highlightbackground=c.BORDE, highlightthickness=1)
        ancho_texto = c.RULETA_RESUMEN_ANCHO - 2*c.ESPACIO
        self.resultado = etiqueta(self.resumen, "Mesa abierta", c.UI_FUERTE, c.ORO_CLARO,
                                  width=20, wraplength=ancho_texto)
        self.resultado.pack(fill="x")
        self.numero_resultado = etiqueta(self.resumen, "—", (c.FUENTE, 58, "bold"), c.ORO_CLARO)
        self.numero_resultado.pack(fill="x", pady=c.PEQUENO)
        self.clase_resultado = etiqueta(self.resumen, "", c.UI_FUERTE, c.CLARO,
                                       height=3, wraplength=ancho_texto, justify="center")
        self.clase_resultado.pack(fill="x")
        self.balance_resultado = etiqueta(self.resumen, "Coloca tus fichas", c.UI_FUERTE, c.ORO_CLARO,
                                          width=20, wraplength=ancho_texto)
        self.balance_resultado.pack(fill="x")
        self.aviso = etiqueta(self.resumen, "Clic derecho para retirar una ficha.", c.UI, c.SUAVE,
                              height=2, width=20, wraplength=ancho_texto)
        self.aviso.pack(fill="x", pady=(0, c.PEQUENO))
        etiqueta(self.resumen, "Últimos diez giros", c.UI_FUERTE, c.SUAVE).pack(anchor="w")
        self.ultimos = etiqueta(self.resumen, "Sin giros", c.UI, c.CLARO, width=20,
                                wraplength=ancho_texto, justify="left", anchor="w")
        self.ultimos.pack(fill="x")
        self.tablero = tk.Canvas(self.mesa, width=13*self._casilla_ancho, height=5*c.RULETA_FILA_ALTURA,
                                 bg=c.TINTA, highlightthickness=0, cursor="hand2", takefocus=True)
        self.tablero.bind("<Configure>", self._programar_ajuste)
        self._dibujar_tablero()
        self.tablero.bind("<Motion>", self._cursor)
        self.tablero.bind("<Leave>", lambda _: self._enfocar(None))
        self.tablero.bind("<Button-1>", lambda evento: self._pulsar(evento, self.colocar))
        self.tablero.bind("<Button-3>", lambda evento: self._pulsar(evento, self.retirar))
        for tecla, salto in (("Right", 1), ("Left", -1), ("Down", 12), ("Up", -12)):
            self.tablero.bind(f"<{tecla}>", lambda _, valor=salto: self._navegar(valor))
        self.tablero.bind("<space>", lambda _: self.colocar(self.enfocada))
        self.tablero.bind("<Return>", lambda _: self.colocar(self.enfocada))
        self.tablero.bind("<Delete>", lambda _: self.retirar(self.enfocada))
        self.tablero.bind("<FocusIn>", lambda _: self._enfocar(0 if self.enfocada is None else self.enfocada))

    def _distribuir_mesa(self, tablero_lateral):
        self._tablero_lateral = tablero_lateral
        columna = int(tablero_lateral)
        columnas = 1 if tablero_lateral else 2
        self.rueda.grid(row=0, column=0, rowspan=3 if tablero_lateral else 1,
                        sticky="n", padx=(0, c.ESPACIO))
        self.resumen.grid(row=0, column=1, sticky="ew", pady=(0, c.PEQUENO))
        self.tablero.grid(row=1, column=columna, columnspan=columnas, pady=c.PEQUENO)
        self.controles.grid(row=2, column=columna, columnspan=columnas, sticky="ew")
        self.mesa.columnconfigure(0, weight=1)
        self.mesa.columnconfigure(1, weight=1)

    def _ajustar(self, _=None):
        if self.app.actual is not self:
            return
        vista = self.app.vista
        ancho, alto = vista.winfo_width(), vista.winfo_height()
        if ancho <= 1:
            return
        luna_lateral = ancho >= c.RULETA_ANCHO_LUNA_LATERAL
        if luna_lateral != self._luna_lateral:
            self._luna_lateral = luna_lateral
            self.mesa.pack_forget()
            self.luna.pack_forget()
            if luna_lateral:
                self.luna.pack(side="right", anchor="n", padx=(c.ESPACIO, 0))
                self.mesa.pack(side="left", fill="both", expand=True)
            else:
                self.mesa.pack(side="top", fill="x")
                self.luna.pack(side="top", pady=c.ESPACIO)
        disponible = ancho - 2*c.MARGEN - vista.vertical.winfo_reqwidth()
        if luna_lateral:
            ancho_luna = max(self.luna.winfo_reqwidth(), c.LUNA_TAMANO[0] + 2*c.ESPACIO + 2)
            disponible -= ancho_luna + c.ESPACIO
        lateral = ancho >= c.RULETA_ANCHO_TABLERO_LATERAL
        if lateral != self._tablero_lateral:
            self._distribuir_mesa(lateral)
        controles = max(13*32, self.controles.winfo_reqwidth())
        reserva = max(controles, round(disponible*.42)) if lateral else c.RULETA_RESUMEN_ANCHO
        lado = max(c.RUEDA_MINIMA, min(c.RUEDA_MAXIMA, disponible-reserva-c.ESPACIO, max(480, alto-70)))
        if lado != self._lado:
            self._lado = lado
            self.rueda.configure(width=lado, height=lado)
            self._dibujar_rueda()
        ancho_tablero = disponible-lado-c.ESPACIO if lateral else disponible
        ancho_casilla = max(32, min(70, ancho_tablero//13))
        if ancho_casilla != self._casilla_ancho:
            self._casilla_ancho = ancho_casilla
            self.tablero.configure(width=13*ancho_casilla)
            self._dibujar_tablero()
            self._apuestas_actualizadas()
        self._programar_ajuste()

    def _programar_ajuste(self, _=None):
        # El lienzo y el marco reportan sus nuevas medidas en turnos distintos de Tk.
        if self._tarea_ajuste is not None:
            self.after_cancel(self._tarea_ajuste)
        self._tarea_ajuste = self.after(50, self._ajustar_desplazamiento, 4)

    def _ajustar_desplazamiento(self, repasos):
        self._tarea_ajuste = None
        if self.app.actual is self:
            self.app.vista._ajustar()
            if repasos > 1:
                self._tarea_ajuste = self.after(100, self._ajustar_desplazamiento, repasos-1)

    def _crear_controles(self):
        fila = tk.Frame(self.controles, bg=c.FONDO)
        fila.pack(pady=c.PEQUENO)
        etiqueta(fila, "Ficha", c.UI_FUERTE, c.SUAVE).pack(side="left", padx=c.PEQUENO)
        for ficha in c.FICHAS_RULETA:
            boton = tk.Radiobutton(fila, text=str(ficha), value=ficha, variable=self.ficha,
                                   command=self.app.voz.detener,
                                   indicatoron=False, width=4, font=c.NUMEROS_UI,
                                   bg=c.PANEL, fg=c.BLANCO, selectcolor=c.BRONCE,
                                   activebackground=c.PANEL_HOVER, activeforeground=c.BLANCO,
                                   highlightthickness=1, highlightbackground=c.BORDE, relief="flat")
            boton.pack(side="left", padx=3)
            self.boton_fichas[ficha] = boton
        self.total = etiqueta(fila, fuente=c.UI_FUERTE, color=c.ORO_CLARO)
        self.total.pack(side="left", padx=c.ESPACIO)
        acciones = tk.Frame(self.controles, bg=c.FONDO)
        acciones.pack()
        self.deshacer_boton = BotonCasino(acciones, "Deshacer ficha", self.deshacer, color=c.PANEL)
        self.cancelar_boton = BotonCasino(acciones, "Cancelar jugada", self.cancelar, color=c.PANEL)
        self.confirmar_boton = BotonCasino(acciones, "Confirmar y girar", self.girar)
        for boton in (self.deshacer_boton, self.cancelar_boton, self.confirmar_boton):
            boton.pack(side="left", padx=3)
        self._apuestas_actualizadas()

    def _dibujar_tablero(self):
        self.tablero.delete("all")
        self.casillas.clear()
        a, h = self._casilla_ancho, c.RULETA_FILA_ALTURA
        self._casilla(0, 0, 0, a, 3*h, c.VERDE)
        for fila in range(3):
            for columna in range(12):
                numero = 3 * (columna+1) - fila
                x, y = (columna+1)*a, fila*h
                self._casilla(numero, x, y, x+a, y+h, self.COLORES[color_numero(numero)])
        for indice, tipo in enumerate(DOCENAS):
            x = a + indice*4*a
            self._casilla(tipo, x, 3*h, x+4*a, 4*h, c.PANEL)
        for indice, tipo in enumerate(SIMPLES):
            x = a + indice*2*a
            self._casilla(tipo, x, 4*h, x+2*a, 5*h, self.COLORES.get(tipo, c.PANEL))
        self._borde(self.ganador)
        self._borde(self.enfocada)

    def _casilla(self, tipo, x, y, x2, y2, color):
        rect = self.tablero.create_rectangle(x+1, y+1, x2-1, y2-1, fill=color, outline=c.BORDE)
        # El número queda visible encima de las fichas.
        if type(tipo) is int and tipo:
            self.tablero.create_text(x+6, y+3, text=str(tipo), anchor="nw", font=c.NUMEROS_UI, fill=c.BLANCO)
        else:
            self.tablero.create_text((x+x2)/2, (y+y2)/2, text=str(tipo), font=c.UI_FUERTE, fill=c.BLANCO)
        self.casillas[tipo] = ((x, y, x2, y2), rect)

    def _tipo_bajo_cursor(self, evento):
        for tipo, ((x, y, x2, y2), _) in self.casillas.items():
            if x <= evento.x < x2 and y <= evento.y < y2:
                return tipo
        return None

    def _cursor(self, evento):
        self._enfocar(self._tipo_bajo_cursor(evento))

    def _pulsar(self, evento, accion):
        self.tablero.focus_set()
        tipo = self._tipo_bajo_cursor(evento)
        self._enfocar(tipo)
        accion(tipo)

    def _navegar(self, salto):
        opciones = list(self.casillas)
        indice = opciones.index(self.enfocada) if self.enfocada in self.casillas else 0
        self._enfocar(opciones[(indice + salto) % len(opciones)])
        return "break"

    def _enfocar(self, tipo):
        anterior, self.enfocada = self.enfocada, tipo
        for casilla in (anterior, tipo):
            self._borde(casilla)

    def _borde(self, tipo):
        if tipo in self.casillas:
            _, rect = self.casillas[tipo]
            marcado = tipo in (self.ganador, self.enfocada)
            color = c.ORO_CLARO if tipo == self.ganador else (c.PRINCIPAL if marcado else c.BORDE)
            self.tablero.itemconfigure(rect, outline=color, width=2 if marcado else 1)

    @property
    def total_apostado(self):
        return sum(valor for _, valor in self.fichas_colocadas)

    def colocar(self, tipo):
        if self.app.en_juego or tipo not in self.casillas:
            return
        self.app.voz.detener()
        valor = self.ficha.get()
        if self.total_apostado + valor > self.app.jugador.fichas:
            self.aviso.configure(text="Saldo insuficiente para colocar otra ficha.")
            return
        self.fichas_colocadas.append((tipo, valor))
        self.app.sonidos.reproducir("fichas")
        self.aviso.configure(text=f"{valor} fichas en {tipo}.")
        self._apuestas_actualizadas()

    def retirar(self, tipo):
        if self.app.en_juego:
            return
        for indice in range(len(self.fichas_colocadas)-1, -1, -1):
            if self.fichas_colocadas[indice][0] == tipo:
                self.app.voz.detener()
                _, valor = self.fichas_colocadas.pop(indice)
                self.aviso.configure(text=f"Retiraste {valor} fichas de {tipo}.")
                self._apuestas_actualizadas()
                return

    def deshacer(self):
        if self.fichas_colocadas and not self.app.en_juego:
            self.retirar(self.fichas_colocadas[-1][0])

    def cancelar(self):
        if not self.app.en_juego:
            self.fichas_colocadas.clear()
            self.aviso.configure(text="Jugadas retiradas. El saldo sigue disponible.")
            self._apuestas_actualizadas()

    def _apuestas_actualizadas(self):
        self.tablero.delete("ficha")
        agrupadas = {}
        for tipo, valor in self.fichas_colocadas:
            agrupadas[tipo] = agrupadas.get(tipo, 0) + valor
        for tipo, valor in agrupadas.items():
            (_, _, x2, y2), _ = self.casillas[tipo]
            texto = str(valor) if valor < 10000 else f"{valor/1000:.0f} mil"
            ancho = min(37, max(19, 9 + 6*len(texto)))
            self.tablero.create_oval(x2-ancho-3, y2-17, x2-3, y2-2, fill=c.ORO_CLARO,
                                    outline=c.BRONCE, tags="ficha")
            self.tablero.create_text(x2-ancho/2-3, y2-10, text=texto, fill=c.TINTA,
                                     font=("Segoe UI", 8, "bold"), tags="ficha")
        self.total.configure(text=f"Total · {self.total_apostado} fichas")
        for ficha in self.boton_fichas.values():
            ficha.configure(state="disabled" if self.app.en_juego else "normal")
        estado = "normal" if self.fichas_colocadas and not self.app.en_juego else "disabled"
        for boton in (self.deshacer_boton, self.cancelar_boton, self.confirmar_boton):
            boton.configure(state=estado)

    @staticmethod
    def _objetivo(numero):
        return (c.NUMEROS_RULETA.index(numero) + 0.5) * 360 / c.RULETA_SEGMENTOS

    def _dibujar_rueda(self):
        lienzo = self.rueda
        lienzo.delete("all")
        centro, radio = self._lado/2, self._lado*.433

        def circulo(anillo, relleno, borde=c.ORO, grosor=1):
            lienzo.create_oval(centro-anillo, centro-anillo, centro+anillo, centro+anillo,
                               fill=relleno, outline=borde, width=grosor)

        for escala, relleno, grosor in ((1.12, c.TINTA, 2), (1.095, c.BRONCE, 1), (1.058, c.NEGRO, 2)):
            circulo(radio*escala, relleno, c.ORO, grosor)
        arco = 360 / c.RULETA_SEGMENTOS
        fuente = ("Segoe UI", -max(11, round(self._lado*.036)), "bold")
        etiquetas = []
        for indice, numero in enumerate(c.NUMEROS_RULETA):
            inicio = 90 - (indice + 1) * arco + self.angulo
            destacado = numero == self.ganador
            lienzo.create_arc(centro-radio, centro-radio, centro+radio, centro+radio, start=inicio,
                              extent=arco, fill=self.COLORES[color_numero(numero)],
                              outline=c.ORO_CLARO if destacado else c.ORO, width=3 if destacado else 1)
            medio = math.radians(inicio + arco/2)
            etiquetas.append((numero, medio, destacado))
        for escala, relleno, borde in ((.72, c.BRONCE, c.ORO), (.69, c.TINTA, c.ORO_CLARO),
                                       (.31, c.PANEL, c.ORO), (.12, c.ORO_CENTRO, c.ORO_CLARO)):
            circulo(radio*escala, relleno, borde, 2)
        for numero, medio, destacado in etiquetas:
            d = radio*.86
            lienzo.create_text(centro+d*math.cos(medio), centro-d*math.sin(medio),
                               text=str(numero), fill=c.ORO_CLARO if destacado else c.BLANCO, font=fuente)
        lienzo.create_polygon(centro-8, 2, centro+8, 2, centro, centro-radio-1,
                              fill=c.ORO_CLARO, outline=c.BRONCE)
        if self._bola:
            angulo, pista, estela = self._bola
            tamano = max(5, self._lado*.018)
            for atraso, escala, relleno in ((18, .35, c.BRONCE), (10, .50, c.ORO), (0, 1, c.BLANCO)):
                if atraso and not estela:
                    continue
                radianes = math.radians(angulo+atraso)
                x = centro + radio*pista*math.cos(radianes)
                y = centro - radio*pista*math.sin(radianes)
                r = tamano*escala
                lienzo.create_oval(x-r+1, y-r+2, x+r+1, y+r+2, fill=c.TINTA, outline="")
                lienzo.create_oval(x-r, y-r, x+r, y+r, fill=relleno, outline=c.TINTA)
                if not atraso:
                    lienzo.create_oval(x-r*.65, y-r*.65, x-r*.12, y-r*.12,
                                       fill=c.RULETA_BRILLO_BOLA, outline="")

    def al_mostrar(self):
        super().al_mostrar()
        self._ajustar()
        self._mostrar_historial()
        historial = self.app.jugador.historial_ruleta
        if historial and self.ganador is None:
            self._mostrar_ganador(historial[0])

    def girar(self):
        monto = self.total_apostado
        if not monto or not self.comenzar(monto):
            return
        ganador = random.choice(c.NUMEROS_RULETA)
        self._numero_en_giro = ganador
        objetivo = self._objetivo(ganador)
        rotacion = (objetivo - self.angulo) % 360 + 360*c.VUELTAS_RULETA
        anterior, self.ganador = self.ganador, None
        self._borde(anterior)
        self._apuestas_actualizadas()
        self._cancelar_revelado()
        self.resultado.configure(text="Girando…")
        self.numero_resultado.configure(text="—", bg=c.PANEL, fg=c.ORO_CLARO, font=(c.FUENTE, 58, "bold"))
        self.clase_resultado.configure(text="")
        self.balance_resultado.configure(text="Apuestas cerradas", fg=c.ORO_CLARO)
        self.aviso.configure(text="Apuestas cerradas.")
        self.app.sonidos.reproducir("giro")
        self._animar(perf_counter(), self.angulo, rotacion, ganador)

    def _animar(self, comienzo, inicio, giro, numero):
        self._tarea = None
        if self.app._cerrando:
            return
        duracion = c.PASOS_RULETA * c.MS_RULETA / 1000
        t = min(1.0, (perf_counter() - comienzo) / duracion)
        avance = 1-(1-t)**3
        self.angulo = (inicio + giro*avance) % 360
        giro_bola = 90 - 1440*(1-(1-t)**2)
        caida = max(0, (t-.62)/.38)
        pista = 1.034 - .11*caida**2 + .024*math.sin(6*math.pi*caida)*caida*(1-caida)
        self._bola = (giro_bola, pista, t < .60)
        self._dibujar_rueda()
        if t < 1:
            self._tarea = self.after(c.MS_RULETA, self._animar, comienzo, inicio, giro, numero)
        else:
            self._resolver(numero)

    def _mostrar_ganador(self, numero):
        self.ganador = numero
        self.angulo = self._objetivo(numero)
        self._borde(numero)
        self._bola = (90, .924, False)
        self._dibujar_rueda()
        color = color_numero(numero)
        paridad, mitad, docena = clasificar_numero(numero)
        self.resultado.configure(text=f"¡Salió el {numero}!")
        self.numero_resultado.configure(text=str(numero), bg=self.COLORES[color], fg=c.BLANCO)
        if paridad:
            ordinal_mitad = "1.ª" if mitad == "1–18" else "2.ª"
            ordinal_docena = DOCENAS.index(docena) + 1
            clase = (f"{color.upper()} · {paridad.upper()}\n{ordinal_mitad} mitad · {mitad}"
                     f"\n{ordinal_docena}.ª docena · {docena}")
        else:
            clase = "VERDE\nNi par ni impar"
        self.clase_resultado.configure(text=clase)

    def _cancelar_revelado(self):
        if self._tarea_resultado is not None:
            self.after_cancel(self._tarea_resultado)
            self._tarea_resultado = None
        self.resumen.configure(highlightbackground=c.BORDE)

    def _revelar_resultado(self, paso=0):
        tamanos = (34, 43, 52, 59, 63, 60, 58)
        self.numero_resultado.configure(font=(c.FUENTE, tamanos[paso], "bold"))
        self.resumen.configure(highlightbackground=c.ORO_CLARO if paso < 5 else c.ORO)
        self._tarea_resultado = (self.after(35, self._revelar_resultado, paso+1)
                                 if paso+1 < len(tamanos) else None)

    def _mostrar_historial(self):
        historial = self.app.jugador.historial_ruleta
        self.ultimos.configure(text="  ·  ".join(map(str, historial)) or "Sin giros")

    def _resolver(self, numero):
        if numero != self._numero_en_giro or not self.app.en_juego:
            return
        self._numero_en_giro = None
        premio = sum(monto * multiplicador(numero, tipo) for tipo, monto in self.fichas_colocadas)
        self._mostrar_ganador(numero)
        self._revelar_resultado()
        self.app.jugador.registrar_ruleta(numero)
        self._mostrar_historial()
        paridad, _, _ = clasificar_numero(numero)
        clase = f"{numero} {color_numero(numero).lower()}"
        resultado = f"¡{clase}, {paridad.lower()}!" if paridad else "¡Cero verde!"
        neto = premio - self.apuesta
        if neto > 0:
            mensaje, emocion, sonido = f"{resultado} Ganaste {neto} fichas.", "feliz", "ganar"
            balance, tono = f"Ganaste +{neto} · Cobro {premio}", c.PRINCIPAL
        elif neto == 0:
            mensaje, emocion, sonido = f"{resultado} Recuperas {premio} fichas.", "neutral", "fichas"
            balance, tono = f"Recuperas {premio} fichas", c.ORO_CLARO
        else:
            mensaje = f"{resultado} Perdiste {-neto} fichas."
            emocion, sonido = "triste", "perder"
            balance, tono = f"Perdiste {-neto} · Cobro {premio}", c.BLANCO
        self.balance_resultado.configure(text=balance, fg=tono)
        self.terminar(premio, mensaje, emocion, sonido, variar=False, frase=anuncio_ruleta(numero))
        self.fichas_colocadas.clear()
        self.aviso.configure(text="La mesa está abierta. Coloca nuevas fichas.")
        self._apuestas_actualizadas()

    def destroy(self):
        self.app.vista.unbind("<Configure>", self._ajuste_vista)
        if self._tarea_ajuste is not None:
            self.after_cancel(self._tarea_ajuste)
        self._cancelar_revelado()
        if self._tarea is not None:
            self.after_cancel(self._tarea)
        super().destroy()
