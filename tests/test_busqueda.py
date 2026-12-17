"""Pruebas de «Buscar en el apunte» (Ctrl+F)."""
import re
import unittest
from unittest import mock

from apuntalo import app as ap
from apuntalo.busqueda import patron_busqueda
from tests.test_apuntalo import TemporalMixin


class TestPatron(unittest.TestCase):
    """El patrón es para Tcl, pero estas construcciones se comportan igual en `re` de Python."""

    def _encuentra(self, palabra, texto):
        return re.findall(patron_busqueda(palabra), texto, re.IGNORECASE)

    def test_vocales_con_y_sin_tilde_son_iguales(self):
        self.assertEqual(self._encuentra("examen", "examen, exámen y EXÁMEN"), ["examen", "exámen", "EXÁMEN"])
        self.assertEqual(self._encuentra("acción", "accion o acción"), ["accion", "acción"])

    def test_la_enie_no_es_una_n(self):
        self.assertEqual(self._encuentra("ano", "el año"), [])
        self.assertEqual(self._encuentra("año", "el año"), ["año"])

    def test_los_signos_se_buscan_tal_cual(self):
        self.assertEqual(self._encuentra("a.b", "axb a.b"), ["a.b"])
        self.assertEqual(self._encuentra("C++ (2)", "C++ (2) y C (2)"), ["C++ (2)"])
        self.assertEqual(self._encuentra("[x]", "- [x] hecha"), ["[x]"])

    def test_espacios_y_saltos_de_linea(self):
        self.assertEqual(self._encuentra("hola mundo", "hola\nmundo"), ["hola\nmundo"])


class TestBuscarEnApunte(TemporalMixin, unittest.TestCase):
    TEXTO = "El examen es el lunes.\nRepasar el Exámen final.\nEXAMEN de prueba y el año que viene.\n"

    def setUp(self):
        super().setUp()
        try:
            self.app = ap.App()
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"Sin pantalla: {e}")
        self.app.withdraw()
        with mock.patch.object(ap.simpledialog, "askstring", return_value="Repaso"):
            self.app.nueva()
        self.app.texto.insert("1.0", self.TEXTO)
        self.app.texto.mark_set("insert", "1.0")

    def tearDown(self):
        self.app.cerrar()
        super().tearDown()

    def _buscar(self, palabra):
        self.app.abrir_buscar_en_nota()
        self.app.palabra_buscada.set(palabra)
        self.app.buscar_en_nota()       # sin esperar a la pausa de teclado
        return self.app.lbl_coincidencias.cget("text")

    def _actual(self):
        rango = self.app.texto.tag_ranges("buscado_actual")
        return self.app.texto.get(rango[0], rango[1]) if rango else None

    def test_resalta_todas_sin_mayusculas_ni_tildes(self):
        self.assertEqual(self._buscar("examen"), "1 de 3")
        self.assertEqual(len(self.app.texto.tag_ranges("buscado")), 6)   # 3 coincidencias (inicio, fin)
        self.assertEqual(self._actual(), "examen")

    def test_siguiente_y_anterior_dan_la_vuelta(self):
        self._buscar("examen")
        self.app.ir_a_coincidencia(1)
        self.assertEqual((self.app.lbl_coincidencias.cget("text"), self._actual()), ("2 de 3", "Exámen"))
        self.app.ir_a_coincidencia(1)
        self.assertEqual((self.app.lbl_coincidencias.cget("text"), self._actual()), ("3 de 3", "EXAMEN"))
        self.app.ir_a_coincidencia(1)
        self.assertEqual(self.app.lbl_coincidencias.cget("text"), "1 de 3")
        self.app.ir_a_coincidencia(-1)
        self.assertEqual(self.app.lbl_coincidencias.cget("text"), "3 de 3")
        self.app.ir_a_coincidencia(-1)
        self.assertEqual(self.app.lbl_coincidencias.cget("text"), "2 de 3")

    def test_al_escribir_no_se_salta_la_coincidencia_que_se_esta_escribiendo(self):
        self.assertEqual(self._buscar("ex"), "1 de 3")
        self.app.palabra_buscada.set("exa")
        self.app.buscar_en_nota()
        self.assertEqual(self.app.lbl_coincidencias.cget("text"), "1 de 3")

    def test_signos_en_la_busqueda_de_tk(self):
        self.app.texto.insert("end", "Aprende C++ (nivel 2) y usa a.b, no axb.\n")
        self.assertEqual(self._buscar("c++ (nivel 2)"), "1 de 1")
        self.assertEqual(self._buscar("a.b"), "1 de 1")
        self.assertEqual(self._actual(), "a.b")

    def test_enter_justo_despues_de_escribir_no_vuelve_a_la_primera(self):
        self.app.abrir_buscar_en_nota()
        self.app.palabra_buscada.set("examen")      # deja una búsqueda pendiente (pausa de teclado)
        self.app.ir_a_coincidencia(1)
        self.assertNotIn("buscar_nota", self.app._pendientes)
        self.assertEqual(self.app.lbl_coincidencias.cget("text"), "1 de 3")
        self.app.ir_a_coincidencia(1)
        self.assertEqual(self.app.lbl_coincidencias.cget("text"), "2 de 3")

    def test_texto_muy_largo_no_bloquea_ni_falla(self):
        self.assertEqual(self._buscar("x" * 20000), "Sin resultados")
        self.assertEqual(self._buscar("a b " * 5000), "Sin resultados")

    def test_emoji_resalta_lo_justo(self):
        self.app.texto.insert("1.0", "\U0001F600x y\n")
        self.assertEqual(self._buscar("\U0001F600x"), "1 de 1")
        self.assertEqual(self._actual(), "\U0001F600x")

    def test_escribir_mas_letras_sigue_desde_la_actual(self):
        self._buscar("e")
        self.app.ir_a_coincidencia(1)
        self.app.ir_a_coincidencia(1)
        antes = self.app.lbl_coincidencias.cget("text")
        self.app.palabra_buscada.set("ex")
        self.app.buscar_en_nota()
        self.assertEqual(self._actual().lower(), "ex")
        self.assertTrue(self.app.texto.compare("busqueda_actual", ">", "1.3"), antes)

    def test_editar_el_apunte_pone_al_dia_el_contador(self):
        self.assertEqual(self._buscar("examen"), "1 de 3")
        self.app.texto.insert("end", "Otro examen más.\n")
        self.app._refrescar_busqueda()
        self.assertEqual(self.app.lbl_coincidencias.cget("text"), "1 de 4")

    def test_atajo_con_bloq_mayus_busca_en_el_apunte(self):
        evento = mock.Mock(widget=self.app.texto, state=0x4 | 0x2)     # Ctrl + Bloq Mayús, sin Mayús
        self.assertEqual(self.app._atajo_buscar(evento), "break")
        self.assertTrue(self.app._buscando())

    def test_atajo_con_mayus_va_a_buscar_en_todos(self):
        evento = mock.Mock(widget=self.app.texto, state=0x4 | 0x1)
        self.assertEqual(self.app._atajo_buscar(evento), "break")
        self.assertFalse(self.app._buscando())

    def test_atajo_en_un_dialogo_no_hace_nada(self):
        dialogo = ap.tk.Toplevel(self.app)
        evento = mock.Mock(widget=dialogo, state=0x4)
        self.assertIsNone(self.app._atajo_buscar(evento))
        dialogo.destroy()

    def test_f3_sin_apunte_abierto_no_falla(self):
        self.app.actual = None
        self.app.ir_a_coincidencia(1)
        self.assertFalse(self.app._buscando())

    def test_sin_resultados(self):
        self.assertEqual(self._buscar("ano"), "Sin resultados")
        self.assertFalse(self.app.texto.tag_ranges("buscado"))

    def test_empieza_desde_el_cursor(self):
        self.app.texto.mark_set("insert", "2.0")
        self.assertEqual(self._buscar("examen"), "2 de 3")

    def test_usa_el_texto_seleccionado(self):
        self.app.texto.tag_add("sel", "1.16", "1.21")      # «lunes»
        self.app.abrir_buscar_en_nota()
        self.assertEqual(self.app.palabra_buscada.get(), "lunes")

    def test_sigue_funcionando_tras_editar(self):
        self._buscar("examen")
        self.app.texto.insert("1.0", "Nuevo examen.\n")
        self.app.ir_a_coincidencia(1)
        self.assertEqual(self.app.lbl_coincidencias.cget("text").split(" de ")[1], "4")

    def test_cerrar_quita_el_resaltado(self):
        self._buscar("examen")
        self.app.cerrar_buscar_en_nota()
        self.assertFalse(self.app.texto.tag_ranges("buscado"))
        self.assertFalse(self.app.texto.tag_ranges("buscado_actual"))
        self.assertFalse(self.app._buscando())

    def test_sin_apunte_abierto_busca_en_la_lista(self):
        self.app.actual = None
        self.app.abrir_buscar_en_nota()
        self.assertFalse(self.app._buscando())


if __name__ == "__main__":
    unittest.main()
