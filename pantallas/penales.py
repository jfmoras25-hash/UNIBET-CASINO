import math
import random
import tkinter as tk

import config as c
from componentes.boton_casino import BotonCasino
from componentes.resumen_ronda import ResumenRonda
from pantallas.base import Juego, etiqueta


def probabilidades_tiro(zona, anterior=None, precision=.5):
    centro = zona.endswith("centro")
    base = c.ATAJADA_CENTRO if centro else c.ATAJADA_ESQUINA
    imprecision = 1 - precision
    atajada = base + c.ATAJADA_IMPRECISA * imprecision + (c.ATAJADA_REPETICION if zona == anterior else 0)
    fuera = c.FALLO_ESQUINA_ALTA if zona.startswith("Arriba") and not centro else c.FALLO_OTRAS_ZONAS
    return atajada, fuera + c.FALLO_IMPRECISO * imprecision


def resolver_disparo(zona, anterior, azar, otra_zona, precision=.5):
    atajada, fuera = probabilidades_tiro(zona, anterior, precision)
    # Fijar primero hacia dónde se lanza el arquero, sin consultar el marcador.
    defensa = zona if azar < atajada else otra_zona
    if defensa == zona:
        return "Atajada", defensa
    return ("Fuera" if azar < atajada + fuera else "Gol"), defensa


class Penales(Juego):
    def __init__(self, padre, app):
        super().__init__(padre, app, "Penales",
                         "1. Elige la apuesta e inicia una ronda de cinco tiros. Pulsa una diana o uno "
                         "de los botones de dirección. Apuntar al centro de una diana mejora la precisión. "
                         "Los botones usan precisión intermedia.\n\n"
                         "2. El arquero lee el disparo antes de que vuele el balón. Le resulta más fácil "
                         "cubrir el centro o una dirección que ya usaste en el tiro anterior. El balón también "
                         "puede salir fuera, especialmente al buscar una esquina alta.\n\n"
                         "3. Con menos de tres goles pierdes la apuesta. "
                         f"Tres devuelven {c.PAGOS_PENALES[3]} veces la apuesta, cuatro {c.PAGOS_PENALES[4]} y cinco, "
                         f"{c.PAGOS_PENALES[5]} veces, contando el importe apostado.",
                         reglas_breves="Tienes cinco tiros. Apunta al centro de una diana y alterna direcciones. "
                         "Con tres goles cobras el doble de tu apuesta, con cuatro el triple y con cinco, cinco veces.")
        self.tiro_activo = False
        self.resultados = []
        self._zona_anterior = None
        self._tarea = None
        escenario = tk.Frame(self.mesa, bg=c.FONDO)
        escenario.pack(expand=True)
        self.marcador = etiqueta(escenario, "Cinco tiros por ronda", c.SUBTITULO, c.ORO_CLARO)
        self.marcador.pack(pady=c.PEQUENO)
        ancho, alto = c.CAMPO_TAMANO
        self.campo = tk.Canvas(escenario, width=ancho, height=alto, bg=c.TINTA,
                               highlightbackground=c.ORO, highlightthickness=c.GROSOR_FINO)
        self.campo.pack()
        self.campo.bind("<Button-1>", self._disparar_en_campo)
        self.marcadores = tk.Frame(escenario, bg=c.FONDO)
        self.marcadores.pack(pady=c.PEQUENO)
        self.marcas = []
        for i in range(c.TIROS):
            marca = tk.Label(self.marcadores, text=str(i+1), width=8, bg=c.PANEL, fg=c.SUAVE,
                             font=c.UI_FUERTE, pady=4)
            marca.pack(side="left", padx=3)
            self.marcas.append(marca)
        self.bitacora = etiqueta(escenario, "Inicia la ronda para elegir un disparo.", c.UI)
        self.bitacora.pack()
        premios = "     ".join(f"{goles} goles · ×{c.PAGOS_PENALES[goles]}" for goles in (3, 4, 5))
        etiqueta(escenario, premios, c.UI_FUERTE, c.ORO_CLARO).pack()
        self.resumen = ResumenRonda(escenario)
        self._dibujar_campo()
        controles = tk.Frame(self.controles, bg=c.FONDO)
        controles.pack(pady=c.PEQUENO)
        self.zonas = []
        for indice, zona in enumerate(c.ZONAS):
            boton = BotonCasino(controles, zona, lambda opcion=zona: self.patear(opcion), color=c.PANEL,
                                state="disabled")
            boton.grid(row=indice // 3, column=indice % 3, padx=3, pady=3, sticky="ew")
            self.zonas.append(boton)
        self.iniciar_boton = BotonCasino(self.controles, "Iniciar ronda", self.iniciar)
        self.iniciar_boton.pack(pady=c.PEQUENO)

    def _dibujar_campo(self):
        self.campo.delete("all")
        ancho, alto = c.CAMPO_TAMANO
        x1, y1, x2, y2 = c.PORTERIA
        self.campo.create_rectangle(0, y1+45, ancho, alto, fill=c.PANEL, outline="")
        for y in range(y2, alto, 22):
            self.campo.create_rectangle(0, y, ancho, y+11, fill=c.PANEL_HOVER, outline="")
        self.campo.create_rectangle(x1, y1, x2, y2, fill=c.TINTA, outline=c.BLANCO, width=3)
        for x in range(x1+c.RED_PASO, x2, c.RED_PASO):
            self.campo.create_line(x, y1, x, y2, fill=c.BORDE)
        for y in range(y1+c.RED_PASO, y2, c.RED_PASO):
            self.campo.create_line(x1, y, x2, y, fill=c.BORDE)
        self.campo.create_line(x1-24, y2, x2+24, y2, fill=c.BLANCO, width=2)
        self.campo.create_arc(183, 180, 367, 270, start=25, extent=130,
                              style="arc", width=2, outline=c.BORDE)
        for i, (zona, (x, y)) in enumerate(c.ZONAS.items(), 1):
            radio = c.DIANA_RADIO
            tag = f"zona{i}"
            self.campo.create_oval(x-radio, y-radio, x+radio, y+radio, outline=c.ORO,
                                   fill=c.TINTA, width=2, tags=tag)
            self.campo.create_oval(x-radio/2, y-radio/2, x+radio/2, y+radio/2,
                                   outline=c.BORDE, tags=tag)
            self.campo.create_text(x, y, text=str(i), fill=c.ORO_CLARO, font=c.UI_FUERTE, tags=tag)
            self.campo.tag_bind(tag, "<Enter>", lambda _, valor=i: self._iluminar(valor, True))
            self.campo.tag_bind(tag, "<Leave>", lambda _, valor=i: self._iluminar(valor, False))
        self._dibujar_jugada(c.BALON_INICIO, c.PORTERO_INICIO, 0, 0)

    def _disparar_en_campo(self, evento):
        for zona, (x, y) in c.ZONAS.items():
            distancia = math.hypot(x-evento.x, y-evento.y)
            if distancia <= c.DIANA_RADIO:
                self.patear(zona, precision=1-distancia/c.DIANA_RADIO, punto=(evento.x, evento.y))
                return

    def _iluminar(self, numero, activa):
        if self.app.en_juego and not self.tiro_activo:
            item = self.campo.find_withtag(f"zona{numero}")[0]
            self.campo.itemconfigure(item, outline=c.PRINCIPAL if activa else c.ORO)

    def _dibujar_jugada(self, balon, portero, impulso, direccion):
        self.campo.delete("movil")
        x, y = portero
        inclinacion = math.radians(direccion*impulso*58)

        def punto(dx, dy):
            return (x+dx*math.cos(inclinacion)-dy*math.sin(inclinacion),
                    y+dx*math.sin(inclinacion)+dy*math.cos(inclinacion))

        def segmento(a, b, color, ancho):
            self.campo.create_line(*punto(*a), *punto(*b), fill=color, width=ancho,
                                   capstyle="round", tags="movil")

        segmento((-9, 10), (-16, 34), c.TINTA, 8)
        segmento((9, 10), (16, 34), c.TINTA, 8)
        segmento((-8, -9), (-25, 2-impulso*13), c.PRINCIPAL, 8)
        segmento((8, -9), (25, 2-impulso*13), c.PRINCIPAL, 8)
        segmento((0, -13), (0, 13), c.PRINCIPAL, 21)
        hx, hy = punto(0, -24)
        self.campo.create_oval(hx-8, hy-8, hx+8, hy+8, fill=c.ORO_CLARO,
                               outline=c.TINTA, tags="movil")
        for dx in (-27, 27):
            gx, gy = punto(dx, 2-impulso*13)
            self.campo.create_oval(gx-4, gy-4, gx+4, gy+4, fill=c.BLANCO, outline="", tags="movil")
        bx, by = balon
        radio = c.BALON_RADIO - 3*impulso
        self.campo.create_oval(bx-radio, by-radio, bx+radio, by+radio, fill=c.BLANCO,
                               outline=c.NEGRO, width=2, tags="movil")
        self.campo.create_oval(bx-radio/3, by-radio/3, bx+radio/3, by+radio/3, fill=c.NEGRO, tags="movil")

    def iniciar(self):
        if not self.comenzar():
            return
        self.resultados.clear()
        self._zona_anterior = None
        self.resumen.pack_forget()
        self._dibujar_campo()
        self._actualizar_marcador()
        self.iniciar_boton.configure(state="disabled")
        self._habilitar_zonas(True)

    def _habilitar_zonas(self, valor):
        for boton in self.zonas:
            boton.configure(state="normal" if valor else "disabled")
        self.campo.configure(cursor="hand2" if valor else "")

    def patear(self, zona, *, precision=.5, punto=None):
        if zona not in c.ZONAS or not self.app.en_juego or self.tiro_activo or len(self.resultados) >= c.TIROS:
            return
        self.app.voz.detener()
        self.tiro_activo = True
        self._habilitar_zonas(False)
        otra_zona = random.choice([opcion for opcion in c.ZONAS if opcion != zona])
        resultado, defensa = resolver_disparo(zona, self._zona_anterior, random.random(), otra_zona, precision)
        self._zona_anterior = zona
        objetivo = punto if punto is not None and resultado == "Gol" else c.ZONAS[zona]
        if resultado == "Fuera":
            x1, y1, x2, _ = c.PORTERIA
            x, y = objetivo
            centro = c.PORTERO_INICIO[0]
            objetivo = (x1-23, y) if x < centro else (x2+23, y) if x > centro else (x, y1-15)
        self.app.sonidos.reproducir("tiro")
        self._animar(0, objetivo, c.ZONAS[defensa], resultado, defensa)

    def _animar(self, paso, objetivo, destino_portero, resultado, defensa):
        self._tarea = None
        if self.app._cerrando:
            return
        t = paso / c.PASOS_BALON
        origen_x, origen_y = c.BALON_INICIO
        balon = (origen_x + (objetivo[0]-origen_x)*t,
                 origen_y + (objetivo[1]-origen_y)*t - c.BALON_ARCO*math.sin(math.pi*t))
        impulso = 1-(1-max(0, (t-.07)/.93))**2
        portero = tuple(a+(b-a)*impulso for a, b in zip(c.PORTERO_INICIO, destino_portero))
        direccion = (destino_portero[0] > c.PORTERO_INICIO[0]) - (destino_portero[0] < c.PORTERO_INICIO[0])
        self._dibujar_jugada(balon, portero, impulso, direccion)
        if paso < c.PASOS_BALON:
            self._tarea = self.after(c.MS_BALON, self._animar, paso+1, objetivo, destino_portero, resultado, defensa)
        else:
            self._resolver_tiro(resultado, defensa)

    def _actualizar_marcador(self):
        tiros = len(self.resultados)
        self.marcador.configure(text=f"{self.resultados.count('Gol')} goles · {tiros}/{c.TIROS} tiros")
        for indice, marca in enumerate(self.marcas):
            if indice < tiros:
                resultado = self.resultados[indice]
                gol = resultado == "Gol"
                marca.configure(text=resultado, bg=c.PRINCIPAL if gol else c.ROJO,
                                 fg=c.TINTA if gol else c.BLANCO)
            else:
                marca.configure(text=str(indice+1), bg=c.PANEL, fg=c.SUAVE)
        self.bitacora.configure(text="Elige la dirección del próximo disparo.")

    def _resolver_tiro(self, resultado, defensa):
        if not self.tiro_activo or not self.app.en_juego:
            return
        self.tiro_activo = False
        self.resultados.append(resultado)
        self._actualizar_marcador()
        self.app.sonidos.reproducir({"Gol": "gol", "Atajada": "atajada", "Fuera": "perder"}[resultado])
        gol = resultado == "Gol"
        direccion = defensa.lower().replace("izq.", "a la izquierda").replace("der.", "a la derecha")
        direccion = direccion.replace("centro", "al centro")
        reaccion = (f"¡{resultado}! El portero fue {direccion}." if resultado != "Fuera"
                    else "El balón se fue fuera de la portería.")
        if len(self.resultados) < c.TIROS:
            self.luna.decir(reaccion, "feliz" if gol else "triste", variar=True)
            self._habilitar_zonas(True)
            return
        goles = self.resultados.count("Gol")
        multiplicador = c.PAGOS_PENALES[goles]
        pago = multiplicador*self.apuesta
        self.bitacora.configure(text="Ronda terminada. Puedes abrir otra cuando quieras.")
        if pago:
            self.terminar(pago, f"{reaccion} Cobras {pago} fichas.", "feliz", "ganar")
        else:
            self.terminar(0, f"{reaccion} Marcaste {goles}. Necesitabas al menos tres goles.", "triste", "perder")
        self.resumen.mostrar(f"{goles} de {c.TIROS} goles", self.apuesta, multiplicador, pago, self.app.jugador.fichas)
        self.iniciar_boton.configure(state="normal")

    def destroy(self):
        if self._tarea is not None:
            self.after_cancel(self._tarea)
        super().destroy()
