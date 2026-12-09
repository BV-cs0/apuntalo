"""Pruebas de lo que hace falta para que Apúntalo funcione en Linux.

Casi todo se prueba en cualquier sistema (con el sistema operativo simulado); lo que necesita
Pillow se salta si no está instalado. En GitHub Actions corren en Windows y en Ubuntu.
"""
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from apuntalo import automatico, captura_linux as cl, datos, exportar, portapapeles

HAY_PILLOW = importlib.util.find_spec("PIL") is not None


def _crear_modelo(carpeta: Path) -> Path:
    (carpeta / "am").mkdir(parents=True)
    (carpeta / "conf").mkdir()
    return carpeta


class TestModeloVosk(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_encuentra_el_modelo_en_la_carpeta_indicada(self):
        modelo = _crear_modelo(self.tmp / "modelo-vosk")
        self.assertEqual(cl.buscar_modelo(modelo), modelo)

    def test_encuentra_el_modelo_descomprimido_dentro(self):
        dentro = _crear_modelo(self.tmp / "modelo-vosk" / "vosk-model-small-es")
        self.assertEqual(cl.buscar_modelo(self.tmp / "modelo-vosk"), dentro)

    def test_sin_modelo_o_con_varias_carpetas_devuelve_none(self):
        self.assertIsNone(cl.buscar_modelo(None))
        self.assertIsNone(cl.buscar_modelo(self.tmp / "no-existe"))
        _crear_modelo(self.tmp / "varios" / "a")
        _crear_modelo(self.tmp / "varios" / "b")
        self.assertIsNone(cl.buscar_modelo(self.tmp / "varios"))


class TestLoQueFalta(unittest.TestCase):
    def _falta(self, audio, pantalla, modelos=None, programas=(), modelo=None):
        modelos = set(modelos or ())
        with mock.patch.object(cl.importlib.util, "find_spec", lambda n: object() if n in modelos else None), \
                mock.patch.object(cl.shutil, "which", lambda n: f"/usr/bin/{n}" if n in programas else None):
            return cl.lo_que_falta(audio, pantalla, modelo)

    def test_con_todo_instalado_no_falta_nada(self):
        modelo = _crear_modelo(Path(tempfile.mkdtemp()) / "m")
        self.assertEqual(self._falta(True, True, {"vosk", "PIL"}, {"parec"}, modelo), [])

    def test_audio_sin_nada_explica_cada_cosa(self):
        faltan = self._falta(True, False, modelo=Path("/no/existe"))
        self.assertEqual(len(faltan), 3)
        self.assertTrue(any("pip install vosk" in f for f in faltan))
        self.assertTrue(any("pulseaudio-utils" in f for f in faltan))
        self.assertTrue(any(str(Path("/no/existe")) in f for f in faltan))

    def test_pantalla_sin_pillow(self):
        faltan = self._falta(False, True)
        self.assertEqual(len(faltan), 1)
        self.assertIn("-m pip install Pillow", faltan[0])

    def test_tesseract_no_impide_empezar(self):
        self.assertEqual(self._falta(False, True, {"PIL"}), [])


class TestPantalla(unittest.TestCase):
    def test_parsear_zona(self):
        self.assertIsNone(cl.parsear_zona(""))
        self.assertEqual(cl.parsear_zona("10,20,300,200"), (10, 20, 310, 220))
        for mala in ("1,2,3", "a,b,c,d", "0,0,0,100", "0,0,100,-5"):
            with self.assertRaises(ValueError):
                cl.parsear_zona(mala)

    def test_diferencia(self):
        a = [0] * 10
        self.assertEqual(cl.diferencia(a, a), 0.0)
        self.assertEqual(cl.diferencia(a, [100] * 5 + [0] * 5), 0.5)
        self.assertEqual(cl.diferencia(a, [cl.UMBRAL_PIXEL] * 10), 0.0)   # cambios pequeños no cuentan
        self.assertEqual(cl.diferencia(None, a), 1.0)
        self.assertEqual(cl.diferencia(a, [0] * 3), 1.0)

    def test_detector_guarda_solo_pantallas_quietas_y_distintas(self):
        d = cl.DetectorDiapositivas()
        negra, blanca = [0] * 100, [255] * 100
        self.assertFalse(d.es_nueva(negra))       # primera vez: aún no se sabe si está quieta
        self.assertTrue(d.es_nueva(negra))        # quieta y nunca guardada
        self.assertFalse(d.es_nueva(negra))       # la misma: no se repite
        self.assertFalse(d.es_nueva(blanca))      # acaba de cambiar: se espera a que se quede quieta
        self.assertTrue(d.es_nueva(blanca))
        self.assertFalse(d.es_nueva(negra))
        self.assertTrue(d.es_nueva(negra))        # vuelve a la anterior: distinta de la última guardada

    def test_idiomas_ocr(self):
        lista = 'List of available languages in "/usr/share/tesseract-ocr/5/tessdata/" (3):\neng\nosd\nspa\n'
        self.assertEqual(cl.idiomas_ocr(lista), "spa+eng")
        self.assertEqual(cl.idiomas_ocr("List of available languages (1):\nosd\n"), "")

    def test_leer_texto_con_tesseract(self):
        hecho = subprocess.CompletedProcess([], 0, stdout="Tema 1\nRedes\n")
        with mock.patch.object(cl.subprocess, "run", return_value=hecho) as run:
            self.assertEqual(cl.leer_texto(Path("x.png"), "spa+eng"), "Tema 1\nRedes")
        self.assertEqual(run.call_args.args[0], ["tesseract", "x.png", "stdout", "-l", "spa+eng"])

    def test_leer_texto_sin_ocr_o_con_error(self):
        self.assertEqual(cl.leer_texto(Path("x.png"), ""), "")
        with mock.patch.object(cl.subprocess, "run", side_effect=subprocess.TimeoutExpired("tesseract", 60)):
            self.assertEqual(cl.leer_texto(Path("x.png"), "spa"), "")
        with mock.patch.object(cl.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, stdout="x")):
            self.assertEqual(cl.leer_texto(Path("x.png"), "spa"), "")

    def test_preparar_ocr_sin_tesseract(self):
        with mock.patch.object(cl.shutil, "which", return_value=None):
            self.assertEqual(cl.preparar_ocr(), "")

    @unittest.skipUnless(HAY_PILLOW, "necesita Pillow")
    def test_miniatura(self):
        from PIL import Image
        mini = cl.miniatura(Image.new("RGB", (640, 360), (255, 255, 255)))
        self.assertEqual(len(mini), cl.ANCHO_MINI * cl.ALTO_MINI)
        self.assertTrue(all(v == 255 for v in mini))

    @unittest.skipUnless(HAY_PILLOW, "necesita Pillow")
    def test_vigilar_pantalla_guarda_cada_diapositiva_una_vez(self):
        from PIL import Image
        carpeta = Path(tempfile.mkdtemp())
        pantallas = [Image.new("RGB", (320, 180), c) for c in ("white", "white", "white", "navy", "navy")]
        eventos = []

        class Fin(BaseException):   # no Exception: el bucle atrapa esas y seguiría
            pass

        def grab(bbox=None):
            if not pantallas:
                raise Fin
            return pantallas.pop(0)

        fecha = iter([cl.datetime(2026, 12, 9, 10, 0, s) for s in range(10)])
        with mock.patch("PIL.ImageGrab.grab", grab), mock.patch.object(cl.time, "sleep"), \
                mock.patch.object(cl, "preparar_ocr", return_value="spa"), \
                mock.patch.object(cl, "en_wayland", return_value=False), \
                mock.patch.object(cl, "leer_texto", side_effect=["Diapositiva 1", "Diapositiva 2"]), \
                mock.patch.object(cl, "datetime", SimpleNamespace(now=lambda: next(fecha))):
            with self.assertRaises(Fin):
                cl.vigilar_pantalla(carpeta, None, eventos.append)
        diapos = [e for e in eventos if e["tipo"] == "diapo"]
        self.assertEqual([d["texto"] for d in diapos], ["Diapositiva 1", "Diapositiva 2"])
        self.assertTrue(all(Path(d["png"]).is_file() for d in diapos))

    @unittest.skipUnless(HAY_PILLOW, "necesita Pillow")
    def test_vigilar_pantalla_avisa_si_no_puede_capturar(self):
        eventos, llamadas = [], []

        def grab(bbox=None):
            llamadas.append(1)
            if len(llamadas) > 4:
                raise KeyboardInterrupt
            raise OSError("sin permiso")

        with mock.patch("PIL.ImageGrab.grab", grab), mock.patch.object(cl.time, "sleep"), \
                mock.patch.object(cl, "preparar_ocr", return_value=""):
            with self.assertRaises(KeyboardInterrupt):
                cl.vigilar_pantalla(Path(tempfile.mkdtemp()), None, eventos.append)
        textos = [e["texto"] for e in eventos]
        self.assertTrue(any("Tesseract" in t for t in textos))
        self.assertEqual(sum("No puedo capturar" in t for t in textos), 1)   # se avisa una vez


class TestAudio(unittest.TestCase):
    def test_frase(self):
        self.assertEqual(cl.frase("hola  a todos"), "Hola a todos.")
        self.assertEqual(cl.frase("qué tal?"), "Qué tal?")
        self.assertEqual(cl.frase("   "), "")

    def test_orden_audio_graba_el_monitor_en_formato_vosk(self):
        orden = cl.orden_audio()
        self.assertEqual(orden[0], "parec")
        self.assertIn("--device=@DEFAULT_MONITOR@", orden)
        self.assertIn(f"--rate={cl.FRECUENCIA}", orden)
        self.assertIn("--channels=1", orden)

    def test_escuchar_emite_las_frases_terminadas(self):
        resultados = iter([False, True, True])
        textos = iter(['{"text": "buenos días"}', '{"text": ""}'])
        reconocedor = mock.Mock()
        reconocedor.AcceptWaveform.side_effect = lambda b: next(resultados)
        reconocedor.Result.side_effect = lambda: next(textos)
        reconocedor.FinalResult.return_value = '{"text": "y hasta mañana"}'
        vosk = SimpleNamespace(SetLogLevel=mock.Mock(), Model=mock.Mock(),
                               KaldiRecognizer=mock.Mock(return_value=reconocedor))
        proc = mock.Mock(stdout=io.BytesIO(b"x" * (cl.BLOQUE * 3)))
        eventos = []
        with mock.patch.dict("sys.modules", {"vosk": vosk}), \
                mock.patch.object(cl.subprocess, "Popen", return_value=proc):
            cl.escuchar(Path("modelo"), eventos.append)
        voces = [e["texto"] for e in eventos if e["tipo"] == "voz"]
        self.assertEqual(voces, ["Buenos días.", "Y hasta mañana."])   # la última frase a medias no se pierde
        self.assertIn("Se cortó el audio", eventos[-1]["texto"])
        proc.kill.assert_called_once()


class TestMainCaptura(unittest.TestCase):
    def test_sin_audio_ni_pantalla_es_un_error(self):
        with mock.patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
            cl.main(["--carpeta", "x"])

    def test_zona_mala_es_un_error(self):
        with mock.patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
            cl.main(["--carpeta", "x", "--pantalla", "--zona", "1,2"])

    def test_sin_modelo_avisa_y_termina(self):
        salida = io.StringIO()
        with mock.patch("sys.stdout", salida):
            self.assertEqual(cl.main(["--carpeta", "x", "--audio", "--modelo", "/no/existe"]), 0)
        evento = json.loads(salida.getvalue())
        self.assertEqual(evento["tipo"], "aviso")
        self.assertIn("modelo de Vosk", evento["texto"])

    def test_emitir_escribe_json_con_tildes(self):
        salida = io.StringIO()
        with mock.patch("sys.stdout", salida):
            cl.emitir({"tipo": "voz", "texto": "Función"})
        self.assertEqual(salida.getvalue(), '{"tipo": "voz", "texto": "Función"}\n')


class TestOrdenCaptura(unittest.TestCase):
    """La app lanza captura.ps1 en Windows y captura_linux en Linux con las mismas opciones."""

    def _orden(self, en_windows, *args):
        tmp = Path(tempfile.mkdtemp())
        yo = SimpleNamespace(cfg={"modelo_vosk": str(tmp / "modelo")})
        yo._modelo_vosk = lambda: automatico.AutomaticoMixin._modelo_vosk(yo)
        with mock.patch.object(automatico, "EN_WINDOWS", en_windows), \
                mock.patch.dict("os.environ", {"TEMP": str(tmp)}):
            return automatico.AutomaticoMixin._orden_captura(yo, *args), tmp

    def test_linux(self):
        orden, tmp = self._orden(False, True, True, "1,2,300,200")
        self.assertEqual(orden[1:3], ["-m", "apuntalo.captura_linux"])
        self.assertIn("--audio", orden)
        self.assertEqual(orden[orden.index("--modelo") + 1], str(tmp / "modelo"))
        self.assertEqual(orden[orden.index("--zona") + 1], "1,2,300,200")

    def test_linux_sin_audio_no_pasa_modelo(self):
        orden, _ = self._orden(False, False, True, "")
        self.assertNotIn("--modelo", orden)
        self.assertNotIn("--zona", orden)
        self.assertIn("--pantalla", orden)

    def test_windows(self):
        orden, tmp = self._orden(True, True, False, "")
        self.assertEqual(orden[0], "powershell")
        self.assertIn("-Audio", orden)
        self.assertNotIn("-Pantalla", orden)
        self.assertTrue((tmp / "apuntes_captura.ps1").is_file())

    def test_modelo_por_defecto_junto_a_los_apuntes(self):
        yo = SimpleNamespace(cfg={})
        self.assertEqual(automatico.AutomaticoMixin._modelo_vosk(yo), datos.BASE / "modelo-vosk")


class TestPortapapelesLinux(unittest.TestCase):
    def setUp(self):
        # Cada prueba empieza sin los tipos que recordó la anterior.
        sin_tipos = mock.patch.object(portapapeles, "_tipos_recientes", (float("-inf"), frozenset()))
        sin_tipos.start()
        self.addCleanup(sin_tipos.stop)

    def test_hay_texto_en(self):
        self.assertTrue(portapapeles.hay_texto_en({"UTF8_STRING", "image/png"}))   # celdas de una hoja
        self.assertFalse(portapapeles.hay_texto_en({"image/png", "text/html"}))     # «Copiar imagen»
        self.assertFalse(portapapeles.hay_texto_en({"text/plain", "text/uri-list"}))  # archivos copiados
        self.assertFalse(portapapeles.hay_texto_en(set()))

    def test_rutas_de_uri_list(self):
        lista = "# comentario\r\nfile:///home/ana/Clase%201.pdf\r\nhttps://example.com/x\r\nfile://otro/x\n"
        self.assertEqual(portapapeles.rutas_de_uri_list(lista), ["/home/ana/Clase 1.pdf"])

    def _con_linux(self, entorno, programas):
        return (mock.patch.object(portapapeles.sys, "platform", "linux"),
                mock.patch.dict("os.environ", entorno, clear=True),
                mock.patch.object(portapapeles.shutil, "which", lambda n: n if n in programas else None))

    def test_orden_segun_wayland_o_x11(self):
        p, e, w = self._con_linux({"WAYLAND_DISPLAY": "wayland-0"}, {"wl-paste", "xclip"})
        with p, e, w:
            self.assertEqual(portapapeles._orden_linux(), ["wl-paste", "--list-types"])
            self.assertEqual(portapapeles._orden_linux("image/png")[-2:], ["--type", "image/png"])
        p, e, w = self._con_linux({}, {"wl-paste", "xclip"})
        with p, e, w:
            self.assertEqual(portapapeles._orden_linux("image/png"),
                             ["xclip", "-selection", "clipboard", "-o", "-t", "image/png"])
        p, e, w = self._con_linux({}, set())
        with p, e, w:
            self.assertIsNone(portapapeles._orden_linux())

    def _leer(self, contenido):
        def falso(orden, **_):
            tipo = orden[-1]
            return mock.Mock(stdout=io.BytesIO(contenido.get(tipo, b"")),
                             wait=mock.Mock(return_value=0 if tipo in contenido else 1))
        p, e, w = self._con_linux({}, {"xclip"})
        return p, e, w, mock.patch.object(portapapeles.subprocess, "Popen", falso)

    def test_imagen_y_archivos_en_linux(self):
        png = portapapeles.png(1, 1, b"\x00\xff\x00\x00")
        p, e, w, r = self._leer({"TARGETS": b"TARGETS\nimage/png\n", "image/png": png})
        with p, e, w, r:
            self.assertFalse(portapapeles.hay_texto())
            self.assertEqual(portapapeles.imagen_png(), png)
            self.assertEqual(portapapeles.archivos(), [])
        portapapeles._tipos_recientes = (float("-inf"), frozenset())   # otro Ctrl+V, más tarde
        p, e, w, r = self._leer({"TARGETS": b"text/uri-list\ntext/plain\n",
                                 "text/uri-list": b"file:///home/ana/a.txt\n"})
        with p, e, w, r:
            self.assertFalse(portapapeles.hay_texto())
            self.assertIsNone(portapapeles.imagen_png())
            self.assertEqual(portapapeles.archivos(), ["/home/ana/a.txt"])

    def test_imagen_que_no_es_png_se_ignora(self):
        p, e, w, r = self._leer({"TARGETS": b"image/png\n", "image/png": b"no es png"})
        with p, e, w, r:
            self.assertIsNone(portapapeles.imagen_png())

    def test_lo_copiado_demasiado_grande_se_descarta(self):
        p, e, w, r = self._leer({"TARGETS": b"image/png\n", "image/png": b"x" * 20})
        with p, e, w, r, mock.patch.object(portapapeles, "MAX_BYTES", 10):
            self.assertIsNone(portapapeles._leer_linux("image/png"))

    def test_si_la_herramienta_no_esta_no_falla(self):
        p, e, w = self._con_linux({}, {"xclip"})
        with p, e, w, mock.patch.object(portapapeles.subprocess, "Popen", side_effect=OSError("no existe")):
            self.assertFalse(portapapeles.hay_texto())
            self.assertIsNone(portapapeles.imagen_png())

    @unittest.skipIf(sys.platform == "win32", "necesita una orden de Linux que se quede colgada")
    def test_si_la_herramienta_no_responde_se_corta(self):
        with mock.patch.object(portapapeles, "_orden_linux", return_value=["sleep", "30"]), \
                mock.patch.object(portapapeles, "LIMITE_PORTAPAPELES", 0.2):
            inicio = time.monotonic()
            self.assertIsNone(portapapeles._leer_linux("image/png"))
            self.assertLess(time.monotonic() - inicio, 5)


class TestCarpetasXdg(unittest.TestCase):
    def test_leer_user_dirs(self):
        texto = '# comentario\nXDG_DESKTOP_DIR="$HOME/Escritorio"\nXDG_DOCUMENTS_DIR="$HOME/Documentos"\n'
        casa = Path("/home/ana")
        self.assertEqual(datos.leer_user_dirs(texto, "DOCUMENTS", casa), Path("/home/ana/Documentos"))
        self.assertEqual(datos.leer_user_dirs('XDG_DOCUMENTS_DIR="/datos/docs"', "DOCUMENTS", casa),
                         Path("/datos/docs"))
        self.assertIsNone(datos.leer_user_dirs(texto, "MUSIC", casa))
        self.assertIsNone(datos.leer_user_dirs('XDG_DOCUMENTS_DIR="relativa"', "DOCUMENTS", casa))

    def test_carpeta_xdg_lee_el_nombre_traducido(self):
        casa = Path(tempfile.mkdtemp())
        (casa / ".config").mkdir()
        (casa / "Documentos").mkdir()
        (casa / ".config" / "user-dirs.dirs").write_text('XDG_DOCUMENTS_DIR="$HOME/Documentos"\n',
                                                         encoding="utf-8")
        with mock.patch.object(datos.Path, "home", return_value=casa), \
                mock.patch.dict("os.environ", {"XDG_CONFIG_HOME": str(casa / ".config")}):
            self.assertEqual(datos.carpeta_xdg("DOCUMENTS", "Documents"), casa / "Documentos")

    def test_carpeta_xdg_sin_configuracion(self):
        casa = Path(tempfile.mkdtemp())
        with mock.patch.object(datos.Path, "home", return_value=casa), \
                mock.patch.dict("os.environ", {"XDG_CONFIG_HOME": str(casa / "no")}):
            self.assertEqual(datos.carpeta_xdg("DOCUMENTS", "Documents"), casa)
            (casa / "Documents").mkdir()
            self.assertEqual(datos.carpeta_xdg("DOCUMENTS", "Documents"), casa / "Documents")

    def test_carpeta_documentos_usa_xdg_en_linux(self):
        with mock.patch.object(datos.sys, "platform", "linux"), \
                mock.patch.object(datos, "carpeta_xdg", return_value=Path("/home/ana/Documentos")) as xdg:
            self.assertEqual(datos.carpeta_documentos(), Path("/home/ana/Documentos"))
        xdg.assert_called_once_with("DOCUMENTS", "Documents")


class TestNavegadorPdf(unittest.TestCase):
    def test_encuentra_chromium_en_linux(self):
        with mock.patch.object(exportar.Path, "exists", return_value=False), \
                mock.patch.object(exportar.shutil, "which",
                                  lambda n: "/snap/bin/chromium" if n == "chromium" else None):
            self.assertEqual(exportar.buscar_edge(), Path("/snap/bin/chromium"))

    def test_sin_navegador_explica_la_alternativa(self):
        with mock.patch.object(exportar, "buscar_edge", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Chromium"):
                exportar.a_pdf([], "x.pdf", "x")


class TestRevision(unittest.TestCase):
    """Fallos encontrados en la revisión: capturas negras, Wayland, procesos que quedaban vivos..."""

    @unittest.skipUnless(HAY_PILLOW, "necesita Pillow")
    def test_captura_negra_cuenta_como_fallo(self):
        from PIL import Image
        self.assertTrue(cl.es_negra(Image.new("RGB", (10, 10), "black")))
        self.assertFalse(cl.es_negra(Image.new("RGB", (10, 10), "white")))
        eventos, llamadas = [], []

        def grab(bbox=None):
            llamadas.append(1)
            if len(llamadas) > 4:
                raise KeyboardInterrupt
            return Image.new("RGB", (32, 18), "black")

        with mock.patch("PIL.ImageGrab.grab", grab), mock.patch.object(cl.time, "sleep"), \
                mock.patch.object(cl, "preparar_ocr", return_value="spa"), \
                mock.patch.object(cl, "en_wayland", return_value=False):
            with self.assertRaises(KeyboardInterrupt):
                cl.vigilar_pantalla(Path(tempfile.mkdtemp()), None, eventos.append)
        self.assertFalse([e for e in eventos if e["tipo"] == "diapo"])
        self.assertTrue(any("negra" in e["texto"] for e in eventos))

    def test_en_wayland(self):
        with mock.patch.dict("os.environ", {"XDG_SESSION_TYPE": "wayland"}, clear=True):
            self.assertTrue(cl.en_wayland())
        with mock.patch.dict("os.environ", {"XDG_SESSION_TYPE": "x11", "DISPLAY": ":0"}, clear=True):
            self.assertFalse(cl.en_wayland())

    def test_los_tipos_se_preguntan_una_vez_por_pegado(self):
        llamadas = []

        def leer(tipo=None):
            llamadas.append(tipo)
            return b"image/png\n"

        with mock.patch.object(portapapeles, "_leer_linux", leer), \
                mock.patch.object(portapapeles, "_tipos_recientes", (float("-inf"), frozenset())):
            self.assertEqual(portapapeles._tipos_linux(), {"image/png"})
            self.assertEqual(portapapeles._tipos_linux(), {"image/png"})
        self.assertEqual(llamadas, [None])

    def test_parar_en_linux_cierra_todo_el_grupo(self):
        proc = mock.Mock(pid=4321)
        with mock.patch.object(automatico, "EN_WINDOWS", False), \
                mock.patch.object(automatico.signal, "SIGKILL", 9, create=True), \
                mock.patch.object(automatico.os, "killpg", create=True) as killpg:
            automatico.AutomaticoMixin._terminar_proceso(proc)
        killpg.assert_called_once_with(4321, 9)
        proc.wait.assert_called_once()

    def test_parar_en_windows_y_proceso_ya_muerto(self):
        proc = mock.Mock()
        with mock.patch.object(automatico, "EN_WINDOWS", True):
            automatico.AutomaticoMixin._terminar_proceso(proc)
        proc.kill.assert_called_once()
        proc = mock.Mock(pid=1)
        with mock.patch.object(automatico, "EN_WINDOWS", False), \
                mock.patch.object(automatico.signal, "SIGKILL", 9, create=True), \
                mock.patch.object(automatico.os, "killpg", side_effect=ProcessLookupError, create=True):
            automatico.AutomaticoMixin._terminar_proceso(proc)   # no lanza nada

    def test_ultimo_error_del_ayudante(self):
        yo = SimpleNamespace(_errores_auto=tempfile.TemporaryFile())
        yo._errores_auto.write(b"Traceback...\nModuleNotFoundError: No module named 'vosk'\n")
        self.assertEqual(automatico.AutomaticoMixin._ultimo_error_auto(yo),
                         "ModuleNotFoundError: No module named 'vosk'")
        self.assertEqual(automatico.AutomaticoMixin._ultimo_error_auto(SimpleNamespace()), "")

    def test_mensajes_de_instalar_usan_el_python_de_la_app(self):
        with mock.patch.object(cl.importlib.util, "find_spec", return_value=None), \
                mock.patch.object(cl.shutil, "which", return_value="/usr/bin/parec"):
            faltan = cl.lo_que_falta(True, False, None)
        self.assertTrue(any(f.startswith(f"Vosk para transcribir: {cl.sys.executable} -m pip") for f in faltan))

    @unittest.skipIf(sys.platform == "win32", "crear enlaces simbólicos en Windows pide permisos")
    def test_mover_nota_con_la_carpeta_por_un_enlace_simbolico(self):
        """El enlace al adjunto se calcula igual aunque la carpeta de apuntes se abra por otro camino."""
        from apuntalo.adjuntos import AdjuntosMixin
        real = Path(tempfile.mkdtemp())
        (real / "_adjuntos").mkdir()
        (real / "_adjuntos" / "foto.png").write_bytes(b"x")
        (real / "Tema 1").mkdir()
        atajo = Path(tempfile.mkdtemp()) / "apuntes"
        atajo.symlink_to(real, target_is_directory=True)
        yo = SimpleNamespace(RE_ENLACE=AdjuntosMixin.RE_ENLACE)
        texto = AdjuntosMixin._reescribir_enlaces(yo, "![foto](<_adjuntos/foto.png>)", atajo, atajo / "Tema 1")
        self.assertEqual(texto, "![foto](<../_adjuntos/foto.png>)")


if __name__ == "__main__":
    unittest.main()
