"""Pruebas de actualizar.py: comparación de versiones y manejo de fallos de red (sin red real)."""
import email.message
import sys
import threading
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from apuntalo import actualizar  # noqa: E402


def _redireccion(codigo, destino):
    cabeceras = email.message.Message()
    if destino is not None:
        cabeceras["Location"] = destino
    return urllib.error.HTTPError(actualizar.URL_ULTIMA, codigo, "redirección", cabeceras, None)


class TestComparacionVersiones(unittest.TestCase):
    def test_version_a_tupla_ignora_sufijos_no_numericos(self):
        self.assertEqual(actualizar._version_a_tupla("1.4.1"), (1, 4, 1))
        self.assertEqual(actualizar._version_a_tupla("1.4.1rc1"), (1, 4, 1, 1))

    def test_hay_version_nueva_compara_numero_a_numero(self):
        self.assertTrue(actualizar.hay_version_nueva("1.4.0", "1.4.1"))
        self.assertTrue(actualizar.hay_version_nueva("1.4.0", "1.5.0"))
        self.assertTrue(actualizar.hay_version_nueva("1.9.0", "1.10.0"))   # no es comparación de texto
        self.assertFalse(actualizar.hay_version_nueva("1.4.0", "1.4.0"))
        self.assertFalse(actualizar.hay_version_nueva("1.4.1", "1.4.0"))


class TestVersionDeUrl(unittest.TestCase):
    def test_saca_la_version_de_la_direccion_de_la_release(self):
        base = "https://github.com/BV-cs0/apuntalo/releases/tag/"
        self.assertEqual(actualizar.version_de_url(base + "v2.0.0"), "2.0.0")
        self.assertEqual(actualizar.version_de_url(base + "2.1.0"), "2.1.0")

    def test_none_si_no_es_una_release(self):
        self.assertIsNone(actualizar.version_de_url("https://github.com/BV-cs0/apuntalo/releases"))
        self.assertIsNone(actualizar.version_de_url(""))
        self.assertIsNone(actualizar.version_de_url(None))


class TestLeerUltimaVersion(unittest.TestCase):
    def _con_respuesta(self, efecto):
        abridor = MagicMock()
        abridor.open.side_effect = efecto
        return patch("apuntalo.actualizar.urllib.request.build_opener", return_value=abridor)

    def test_lee_la_version_de_la_redireccion_sin_seguirla(self):
        destino = "https://github.com/BV-cs0/apuntalo/releases/tag/v2.0.0"
        with self._con_respuesta(_redireccion(302, destino)):
            self.assertEqual(actualizar.leer_ultima_version(), "2.0.0")

    def test_sin_redireccion_es_que_no_hay_versiones(self):
        with self._con_respuesta([MagicMock()]):
            self.assertIsNone(actualizar.leer_ultima_version())

    def test_redireccion_sin_destino_no_rompe(self):
        with self._con_respuesta(_redireccion(302, None)):
            self.assertIsNone(actualizar.leer_ultima_version())

    def test_un_error_de_github_se_propaga(self):
        with self._con_respuesta(_redireccion(503, None)):
            with self.assertRaises(urllib.error.HTTPError):
                actualizar.leer_ultima_version()


class TestComprobarEnSegundoPlano(unittest.TestCase):
    @patch("apuntalo.actualizar.leer_ultima_version", return_value="9.9.9")
    @patch("apuntalo.actualizar.__version__", "1.0.0")
    def test_avisa_cuando_github_tiene_una_version_mas_nueva(self, _leer):
        avisos, listo = [], threading.Event()

        def avisar(version):
            avisos.append(version)
            listo.set()

        actualizar.comprobar_en_segundo_plano(avisar)
        self.assertTrue(listo.wait(2), "no llamó a avisar() a tiempo")
        self.assertEqual(avisos, ["9.9.9"])

    @patch("apuntalo.actualizar.leer_ultima_version", return_value="9.9.9")
    @patch("apuntalo.actualizar.__version__", "9.9.9")
    def test_no_avisa_si_la_version_instalada_ya_es_la_ultima(self, _leer):
        avisos = []
        actualizar.comprobar_en_segundo_plano(avisos.append)
        threading.Event().wait(0.5)   # da tiempo al hilo a terminar; no debería avisar
        self.assertEqual(avisos, [])

    @patch("apuntalo.actualizar.leer_ultima_version", return_value=None)
    def test_no_avisa_si_no_se_sabe_la_ultima(self, _leer):
        avisos = []
        actualizar.comprobar_en_segundo_plano(avisos.append)
        threading.Event().wait(0.5)
        self.assertEqual(avisos, [])

    @patch("apuntalo.actualizar.leer_ultima_version", side_effect=OSError("sin red"))
    def test_no_avisa_ni_lanza_excepcion_si_falla_la_conexion(self, _leer):
        avisos = []
        actualizar.comprobar_en_segundo_plano(avisos.append)
        threading.Event().wait(0.5)   # da tiempo al hilo a terminar
        self.assertEqual(avisos, [])
