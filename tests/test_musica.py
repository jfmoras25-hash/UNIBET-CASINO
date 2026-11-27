"""Regresiones de prioridad, rotación y fin de pista sin archivos de prueba."""

from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from servicios.musica import Musica


class MusicaEventos(unittest.TestCase):
    def setUp(self):
        self.musica = Musica()
        self.musica._cargado = True
        self.musica._instancia = Mock()
        self.reproductor = self.musica._reproductor = Mock()
        self.reproductor.play.return_value = 0
        self.reproductor.get_state.return_value = "State.Playing"
        self.catalogo = {
            "ambiente_jazz": [Path("uno.mp3"), Path("dos.mp3")],
            "registro": [Path("registro.mp3")],
            **{categoria: [Path(f"{categoria}.mp3")] for categoria in Musica.PRIORIDADES},
        }
        parche = patch.object(self.musica, "_pistas", side_effect=lambda nombre: self.catalogo.get(nombre, []))
        parche.start()
        self.addCleanup(parche.stop)

    def terminar_pista(self):
        self.reproductor.get_state.return_value = "State.Ended"
        self.musica.comprobar()
        self.reproductor.get_state.return_value = "State.Playing"

    def test_entrada_una_vez_y_rotacion_de_ambiente(self):
        self.musica.iniciar_ambiente()
        self.musica.evento("entrada")
        self.assertEqual(self.musica.detalle, "Sin pista en reproducción")
        self.musica.comprobar()
        self.assertEqual(self.musica.detalle, "Evento especial · entrada")
        self.terminar_pista()
        self.assertEqual(self.musica.pista_actual, Path("dos.mp3"))
        self.terminar_pista()
        self.assertEqual(self.musica.pista_actual, Path("uno.mp3"))

    def test_registro_continuo_y_transicion_al_casino(self):
        self.musica.mostrar_registro()
        self.musica.mostrar_registro()
        self.musica.evento("victorias")
        self.reproductor.play.assert_called_once()
        self.reproductor.stop.assert_not_called()
        self.assertEqual(self.musica.categoria_actual, Musica.REGISTRO)
        self.terminar_pista()
        self.assertEqual(self.musica.categoria_actual, Musica.REGISTRO)

        self.reproductor.reset_mock()
        self.musica.entrar_casino()
        self.assertEqual(self.musica.categoria_actual, "entrada")
        self.assertEqual([llamada[0] for llamada in self.reproductor.method_calls],
                         ["stop", "set_media", "play", "audio_set_volume"])
        self.terminar_pista()
        self.assertEqual(self.musica.categoria_actual, Musica.AMBIENTE)
        self.musica.evento("sorpresas")
        self.assertEqual(self.musica.categoria_actual, "sorpresas")

    def test_volver_al_registro_y_respetar_silencio(self):
        self.musica.evento("entrada")
        self.musica.evento("saldo_bajo")
        self.musica.activar(False)
        self.musica.mostrar_registro()
        self.assertIsNone(self.musica.pista_actual)
        self.musica.activar(True)
        self.assertEqual(self.musica.categoria_actual, Musica.REGISTRO)
        self.terminar_pista()
        self.assertEqual(self.musica.categoria_actual, Musica.REGISTRO)

    def test_prioridad_y_deduplicacion(self):
        self.musica.iniciar_ambiente()
        self.musica.evento("saldo_bajo")
        self.assertEqual(self.musica.categoria_actual, "saldo_bajo")
        self.musica.evento("saldo_bajo")
        self.assertEqual(self.reproductor.play.call_count, 2)
        self.musica.evento("especiales")
        self.musica.evento("sorpresas", "victorias")
        self.assertEqual(self.musica.categoria_actual, "sorpresas")
        self.musica.evento("victorias")
        self.terminar_pista()
        self.assertEqual(self.musica.categoria_actual, "victorias")
        self.terminar_pista()
        self.assertEqual(self.musica.categoria_actual, Musica.AMBIENTE)

    def test_pista_ausente_y_saldo_pendiente_recuperado(self):
        self.catalogo.pop("sorpresas")
        self.musica.evento("entrada")
        self.musica.evento("saldo_bajo")
        self.musica.descartar_pendiente("saldo_bajo")
        self.terminar_pista()
        self.assertEqual(self.musica.categoria_actual, Musica.AMBIENTE)
        self.musica.evento("sorpresas", "victorias")
        self.assertEqual(self.musica.categoria_actual, "victorias")

    def test_evento_sin_archivos_no_reinicia_el_ambiente(self):
        self.musica.iniciar_ambiente()
        self.catalogo.pop("entrada")
        self.musica.evento("entrada")
        self.reproductor.play.assert_called_once()
        self.reproductor.stop.assert_not_called()

    def test_voz_atenua_y_restaura_sin_reiniciar(self):
        self.musica.iniciar_ambiente()
        self.musica.volumen(50)
        self.musica.atenuar(True)
        self.reproductor.audio_set_volume.assert_called_with(15)
        self.musica.volumen(60)
        self.reproductor.audio_set_volume.assert_called_with(18)
        self.musica.atenuar(False)
        self.reproductor.audio_set_volume.assert_called_with(60)
        self.reproductor.play.assert_called_once()
        self.reproductor.stop.assert_not_called()

    def test_mute_no_reproduce_eventos_acumulados(self):
        self.musica.evento("entrada")
        self.musica.evento("saldo_bajo")
        self.musica.activar(False)
        self.musica.evento("victorias")
        self.assertEqual(self.musica.detalle, "Música silenciada")
        self.musica.activar(True)
        self.assertEqual(self.musica.categoria_actual, Musica.AMBIENTE)

    def test_archivo_rechazado_se_descarta_y_vuelve_al_ambiente(self):
        self.musica.evento("especiales")
        self.reproductor.get_state.return_value = "State.Error"
        with self.assertLogs(level="WARNING"):
            self.musica.comprobar()
        self.assertIn(Path("especiales.mp3"), self.musica._fallidas)
        self.assertEqual(self.musica.categoria_actual, Musica.AMBIENTE)


if __name__ == "__main__":
    unittest.main()
