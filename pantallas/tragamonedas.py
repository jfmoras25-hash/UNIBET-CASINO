import random
import tkinter as tk
from time import perf_counter

import config as c
from componentes.boton_casino import BotonCasino
from componentes.resumen_ronda import ResumenRonda
from pantallas.base import Juego, etiqueta


def premio_rodillos(simbolos):
    distintos = len(set(simbolos))
    if distintos == 1:
        return 10 if simbolos[0] == "siete" else 5
    return 2 if distintos == 2 else 0


class Tragamonedas(Juego):
    def __init__(self, padre, app):
        super().__init__(padre, app, "Tragamonedas",
                         "1. Elige el importe y pulsa Girar rodillos. Se descuenta una apuesta por giro.\n\n"
                         "2. Dos símbolos iguales devuelven el doble. Tres iguales devuelven cinco veces la apuesta, "
                         "excepto tres sietes, que dan el jackpot de diez veces. Los multiplicadores incluyen "
                         "la devolución de lo apostado.\n\n"
                         "3. Si los tres símbolos son distintos, pierdes la apuesta.",
                         reglas_breves="Escoge el importe y gira los rodillos. Una pareja devuelve el doble y un trío "
                         "devuelve cinco veces la apuesta. Tres sietes son el jackpot, diez veces la apuesta. "
                         "Con tres símbolos distintos pierdes lo apostado.")
        self.festejo = None
        self._giro = None
        self._detenidos = 0
        self.imagenes = {
            nombre: app.imagenes.obtener(c.IMAGENES_SIMBOLOS / f"{archivo}.png",
                                        (c.SIMBOLO_LADO, c.SIMBOLO_LADO))
            for nombre, archivo in zip(c.SIMBOLOS, c.ARCHIVOS_SIMBOLOS)
        }
        cuerpo = tk.Frame(self.mesa, bg=c.FONDO)
        cuerpo.pack(expand=True)
        self.resultado = etiqueta(cuerpo, "Tres rodillos", c.SUBTITULO, c.ORO_CLARO)
        self.resultado.pack(pady=c.ESPACIO)
        ancho, alto = c.MAQUINA
        self.maquina = tk.Canvas(cuerpo, width=ancho, height=alto, bg=c.TINTA,
                                 highlightbackground=c.ORO, highlightthickness=c.GROSOR_FINO)
        self.maquina.pack()
        self._dibujar([(simbolo, None, 0) for simbolo in c.SIMBOLOS[:3]], 3)
        self.progreso = etiqueta(cuerpo, "La línea dorada marca el resultado.", c.UI, c.SUAVE)
        self.progreso.pack(pady=(c.PEQUENO, 0))
        tabla = tk.Frame(cuerpo, bg=c.PANEL, padx=c.ESPACIO, pady=c.ESPACIO)
        tabla.pack(fill="x", pady=c.ESPACIO)
        for texto in ("Dos iguales  ×2", "Tres iguales  ×5", "Tres sietes  ×10"):
            etiqueta(tabla, texto, c.BOTON, c.CLARO).pack(side="left", expand=True, padx=c.PEQUENO)
        self.resumen = ResumenRonda(cuerpo)
        self.boton = BotonCasino(self.controles, "Girar rodillos", self.girar)
        self.boton.pack(pady=c.PEQUENO)

    def girar(self):
        if not self.comenzar():
            return
        self._limpiar_confeti()
        self.resumen.pack_forget()
        self.boton.configure(state="disabled")
        self.resultado.configure(text="Girando…")
        self._detenidos = 0
        self.progreso.configure(text="Rodillos detenidos: 0 de 3")
        self.app.sonidos.reproducir("giro")
        finales = random.choices(c.SIMBOLOS, k=3)
        secuencias = []
        for duracion, final in zip(c.DURACIONES_RODILLO, finales):
            cantidad = round(duracion / c.MS_CAMBIO_SIMBOLO)
            secuencias.append(random.choices(c.SIMBOLOS, k=cantidad) + [final])
        self._animar(perf_counter(), secuencias, finales)

    def _animar(self, inicio, secuencias, finales):
        self._giro = None
        if self.app._cerrando:
            return
        ms = (perf_counter() - inicio) * 1000
        detenidos = sum(ms >= duracion for duracion in c.DURACIONES_RODILLO)
        rodillos = []
        for duracion, secuencia in zip(c.DURACIONES_RODILLO, secuencias):
            t = min(ms / duracion, 1)
            posicion = (1 - (1 - t) ** 1.8) * (len(secuencia) - 1)
            indice = int(posicion)
            actual = secuencia[indice]
            siguiente = secuencia[indice + 1] if indice + 1 < len(secuencia) else None
            rodillos.append((actual, siguiente, posicion - indice))
        self._dibujar(rodillos, detenidos)
        if detenidos != self._detenidos:
            self._detenidos = detenidos
            self.progreso.configure(text=f"Rodillos detenidos: {detenidos} de 3")
            self.app.sonidos.reproducir("rodillo")
        if ms < c.DURACIONES_RODILLO[-1]:
            self._giro = self.after(c.MS_RODILLO, self._animar, inicio, secuencias, finales)
        else:
            self._resolver(finales)

    def _simbolo(self, nombre, x, y):
        if self.imagenes[nombre]:
            self.maquina.create_image(x, y, image=self.imagenes[nombre], tags="rodillos")
        else:
            self.maquina.create_text(x, y, text=nombre.capitalize(), fill=c.ORO_CLARO,
                                     font=c.BOTON, tags="rodillos")

    def _dibujar(self, rodillos, detenidos):
        ancho, alto = c.MAQUINA
        self.maquina.delete("rodillos")
        for indice, (actual, siguiente, fraccion) in enumerate(rodillos, start=1):
            x = ancho * indice / 4 + (indice - 2) * c.ESPACIO * 2
            medio = c.RODILLO / 2
            self.maquina.create_rectangle(x-medio, 1, x+medio, alto-1, fill=c.PANEL,
                                          outline=c.ORO if indice <= detenidos else c.BORDE,
                                          tags="rodillos")
            self._simbolo(actual, x, alto / 2 + fraccion * c.RODILLO)
            if siguiente:
                self._simbolo(siguiente, x, alto / 2 + (fraccion - 1) * c.RODILLO)
        for limite in (0, alto-c.RANURA_MARGEN):
            self.maquina.create_rectangle(0, limite, ancho, limite+c.RANURA_MARGEN,
                                          fill=c.TINTA, outline=c.ORO, tags="rodillos")
        for x, d in ((0, 1), (ancho, -1)):
            y = alto/2
            self.maquina.create_polygon(x, y-7, x+12*d, y, x, y+7, fill=c.ORO_CLARO,
                                        outline="", tags="rodillos")

    def _resolver(self, finales):
        if not self.app.en_juego:
            return
        multiplicador = premio_rodillos(finales)
        pago = self.apuesta * multiplicador
        combinacion = {0: "Tres distintos", 2: "Pareja", 5: "Trío", 10: "Tres sietes"}[multiplicador]
        simbolos = " · ".join(simbolo.capitalize() for simbolo in finales)
        if multiplicador == 10:
            self._confeti(0, self._particulas())
            self.terminar(pago, f"¡Tres sietes! Cobras {pago} fichas.", "feliz", "jackpot",
                          acontecimiento="jackpot")
        elif pago:
            self.terminar(pago, f"La combinación paga {pago} fichas.", "feliz", "ganar")
        else:
            self.terminar(0, f"Perdiste {self.apuesta} fichas.", "triste", "perder")
        self.resultado.configure(text="Tres rodillos")
        self.resumen.mostrar(f"{combinacion} · {simbolos}", self.apuesta, multiplicador, pago,
                             self.app.jugador.fichas, jackpot=multiplicador == 10)
        self.boton.configure(state="normal")

    def _particulas(self):
        ancho, alto = c.MAQUINA
        return [(random.randrange(ancho), random.randrange(-alto, alto),
                 random.randint(*c.VELOCIDAD_CONFETI), random.choice(c.COLORES_CONFETI))
                for _ in range(c.CONFETI)]

    def _confeti(self, cuadro, particulas):
        self.maquina.delete("confeti")
        if cuadro == c.FOTOGRAMAS_CONFETI:
            self.festejo = None
            return
        for x, y, velocidad, color in particulas:
            y += cuadro * velocidad
            self.maquina.create_rectangle(x, y, x+c.PEQUENO, y+c.PEQUENO,
                                          fill=color, outline="", tags="confeti")
        self.festejo = self.after(c.MS_CONFETI, self._confeti, cuadro+1, particulas)

    def _limpiar_confeti(self):
        if self.festejo is not None:
            self.after_cancel(self.festejo)
            self.festejo = None
            self.maquina.delete("confeti")

    def destroy(self):
        if self._giro is not None:
            self.after_cancel(self._giro)
        self._limpiar_confeti()
        super().destroy()
