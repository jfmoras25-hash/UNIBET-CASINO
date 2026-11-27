"""Carga y conserva las referencias que utiliza Tkinter."""

import logging
import tkinter as tk

try:
    from PIL import Image, ImageFilter, ImageTk
except ImportError:
    Image = ImageTk = None


class Imagenes:
    def __init__(self, ventana):
        self.ventana = ventana
        self._cache = {}
        if Image is None:
            logging.warning("Pillow no disponible. Se usarán las imágenes compatibles con Tk.")

    def obtener(self, ruta, tamano, *, retrato=False):
        clave = (ruta, tamano, retrato)
        if clave not in self._cache:
            self._cache[clave] = self._cargar(ruta, tamano, retrato)
        return self._cache[clave]

    def _cargar(self, ruta, tamano, retrato):
        try:
            if Image:
                with Image.open(ruta) as original:
                    imagen = original.convert("RGBA")
                    if retrato:
                        silueta = imagen.getchannel("A").getbbox()
                        if silueta is None:
                            raise ValueError("El retrato es completamente transparente.")
                        imagen = imagen.crop(silueta)
                    imagen.thumbnail(tamano, Image.Resampling.LANCZOS)
                    if retrato:
                        alfa = imagen.getchannel("A")
                        imagen = imagen.convert("RGB").filter(ImageFilter.UnsharpMask(0.7, 90, 2))
                        imagen.putalpha(alfa)
                    return ImageTk.PhotoImage(imagen, master=self.ventana)
            imagen = tk.PhotoImage(master=self.ventana, file=str(ruta))
            ancho, alto = tamano
            factor = max(
                (imagen.width() + ancho - 1) // ancho,
                (imagen.height() + alto - 1) // alto,
            )
            return imagen.subsample(factor) if factor > 1 else imagen
        except (OSError, ValueError, tk.TclError) as error:
            logging.warning("No se pudo cargar %s: %s", ruta.name, error)
            return None
