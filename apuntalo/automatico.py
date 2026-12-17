"""Apuntes automáticos: subtítulos en directo y capturas con OCR."""
import ctypes
import json
import os
import queue
import signal
import tempfile
import threading
import subprocess
import sys
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

from . import captura_linux, datos
from .estilo import LETRA

EN_WINDOWS = sys.platform == "win32"


def texto_util(ocr):
    """Quita las líneas basura del OCR (iconos, letras sueltas)."""
    buenas = []
    for linea in ocr.splitlines():
        l = linea.strip()
        letras = sum(c.isalnum() for c in l)
        if len(l) >= 4 and letras / len(l) >= 0.6 and sum(c.isalpha() for c in l) >= 3:
            buenas.append(l)
    return "\n".join(buenas)


class AutomaticoMixin:
    """Métodos de App: apuntes automáticos con los subtítulos en directo y capturas con OCR."""

    # ---------- apuntes automáticos (audio + pantalla) ----------
    def alternar_auto(self):
        if self.proc_auto:
            self.parar_auto()
            return
        v = tk.Toplevel(self)
        v.title("Apuntes automáticos")
        v.attributes("-topmost", True)
        v.resizable(False, False)
        v.transient(self)
        audio = tk.BooleanVar(value=self.cfg.get("auto_audio", True))
        pantalla = tk.BooleanVar(value=self.cfg.get("auto_pantalla", True))
        marco = ttk.Frame(v, padding=12)
        marco.pack()
        ttk.Label(marco, text="¿Qué quieres que apunte solo?", font=(LETRA, 10, "bold")).pack(anchor="w")
        ttk.Checkbutton(marco, text="🎧 Lo que se escucha (" + ("Subtítulos en directo de Windows)" if EN_WINDOWS
                                                              else "transcripción con Vosk, sin internet)"),
                        variable=audio).pack(anchor="w", pady=(6, 0))
        ttk.Checkbutton(marco, text="🖥 Lo que se ve (captura y texto de cada pantalla nueva)",
                        variable=pantalla).pack(anchor="w")
        zona = tk.StringVar(value=self.cfg.get("auto_zona", ""))
        fz = ttk.Frame(marco)
        fz.pack(fill="x", padx=(20, 0))
        lz = ttk.Label(fz, foreground="gray")
        lz.pack(side="left")

        def pintar_zona():
            z = zona.get()
            lz.configure(text=("Zona: " + "×".join(z.split(",")[2:]) + " px") if z else "Zona: toda la pantalla")

        def elegir():
            v.withdraw()

            def hecho(z):
                if z:
                    zona.set(z)
                pintar_zona()
                v.deiconify()
            self.elegir_zona(hecho)

        ttk.Button(fz, text="✂ Elegir zona del vídeo", command=elegir).pack(side="left", padx=6)
        ttk.Button(fz, text="Toda", width=5, command=lambda: (zona.set(""), pintar_zona())).pack(side="left")
        pintar_zona()
        ttk.Label(marco, foreground="gray", wraplength=380, justify="left",
                  text="Se añade al apunte abierto (o a uno nuevo). "
                       + ("La ventana de Apúntalo no sale en las capturas. " if EN_WINDOWS else
                          "En Linux la ventana de Apúntalo puede salir en las capturas: elige la zona del vídeo. ")
                       + "Pide permiso antes de grabar una clase.").pack(anchor="w", pady=6)

        def empezar():
            if not (audio.get() or pantalla.get()):
                return
            self.cfg["auto_audio"], self.cfg["auto_pantalla"] = audio.get(), pantalla.get()
            self.cfg["auto_zona"] = zona.get()
            v.destroy()
            self.empezar_auto(audio.get(), pantalla.get(), zona.get())

        fila = ttk.Frame(marco)
        fila.pack(fill="x")
        ttk.Button(fila, text="▶ Empezar", command=empezar).pack(side="right")
        ttk.Button(fila, text="Cancelar", command=v.destroy).pack(side="right", padx=4)
        v.bind("<Return>", lambda e: empezar())

    def _modelo_vosk(self):
        """Carpeta del modelo de Vosk: la de config.json («modelo_vosk») o «modelo-vosk» junto a los apuntes."""
        return Path(self.cfg.get("modelo_vosk") or datos.BASE / "modelo-vosk")

    def _orden_captura(self, audio, pantalla, zona):
        """La orden que lanza el ayudante de captura de este sistema."""
        if EN_WINDOWS:
            origen = datos.PAQUETE / "captura.ps1"
            script = Path(os.environ.get("TEMP", datos.BASE)) / "apuntes_captura.ps1"
            # PowerShell 5.1 necesita BOM para leer bien las tildes.
            script.write_text(origen.read_text(encoding="utf-8"), encoding="utf-8-sig")
            args = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                    "-Carpeta", str(datos.ADJUNTOS)]
            opciones = {"audio": "-Audio", "pantalla": "-Pantalla", "zona": "-Zona"}
        else:
            args = [sys.executable, "-m", "apuntalo.captura_linux", "--con-app",
                    "--carpeta", str(datos.ADJUNTOS)]
            if audio:
                args += ["--modelo", str(self._modelo_vosk())]
            opciones = {"audio": "--audio", "pantalla": "--pantalla", "zona": "--zona"}
        if audio:
            args.append(opciones["audio"])
        if pantalla:
            args.append(opciones["pantalla"])
            if zona:
                args += [opciones["zona"], zona]
        return args

    def empezar_auto(self, audio, pantalla, zona=""):
        if not EN_WINDOWS:
            faltan = captura_linux.lo_que_falta(audio, pantalla, self._modelo_vosk())
            if faltan:
                messagebox.showerror("Apuntes automáticos", "Para empezar falta:\n\n• " + "\n• ".join(faltan)
                                     + "\n\nEl README de Apúntalo explica cómo instalarlo en Linux.", parent=self)
                return
        if self.actual is None:
            carpeta = ""
            sel = self.arbol.selection()
            if sel and sel[0].startswith("dir:"):
                carpeta = sel[0][4:]
            titulo = f"Clase {datetime.now():%d-%m-%Y %H.%M}"
            ruta = self._ruta_libre(datos.NOTAS / carpeta, titulo)
            datos.escribir_nota(ruta, titulo, ["automático"], datetime.now().strftime("%Y-%m-%d %H:%M"), "")
            self.cargar(ruta)
            self.refrescar()
        self.guardar(silencioso=True)
        datos.ADJUNTOS.mkdir(parents=True, exist_ok=True)
        if getattr(self, "_errores_auto", None):
            self._errores_auto.close()
        self._errores_auto = tempfile.TemporaryFile()   # lo que diga el ayudante si falla, para enseñarlo
        extra = {"stdin": subprocess.DEVNULL} if EN_WINDOWS else {
            # Su propio grupo de procesos: al parar se cierran también parec y tesseract.
            "start_new_session": True,
            # Entrada abierta: si la app se cierra de golpe, el ayudante lo nota y termina.
            "stdin": subprocess.PIPE,
        }
        try:
            # cwd: con «-m», Python busca el paquete primero en la carpeta de trabajo; esta es la suya.
            self.proc_auto = subprocess.Popen(
                self._orden_captura(audio, pantalla, zona), cwd=str(datos.PAQUETE.parent),
                stdout=subprocess.PIPE, stderr=self._errores_auto, encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **extra)
        except OSError as e:
            messagebox.showerror("Apuntes automáticos", f"No se pudo empezar:\n{e}")
            return
        proc, cola = self.proc_auto, self.cola_auto

        def leer():
            for linea in proc.stdout:
                try:
                    cola.put((proc, json.loads(linea)))
                except ValueError:
                    pass
            cola.put((proc, {"tipo": "fin"}))

        threading.Thread(target=leer, daemon=True).start()
        self.nota_auto = self.actual
        self.inicio_auto = time.time()
        self.ultima_voz = 0
        self._excluir_de_capturas(True)
        fuentes = " + ".join(x for x, s in (("audio", audio), ("pantalla", pantalla)) if s)
        self._anadir_auto(f"\n\n## 🤖 Apuntes automáticos ({datetime.now():%H:%M}, {fuentes})\n")
        for b in (self.btn_auto, self.btn_auto2):
            b.configure(text="⏹ Parar automáticos" if b is self.btn_auto else "⏹")
        self.estado.configure(text="🤖 Tomando apuntes automáticos… (F8 para parar)"
                              + (("  ·  Abriendo Subtítulos en directo…" if EN_WINDOWS
                                  else "  ·  Cargando el modelo de voz…") if audio else ""))

    def elegir_zona(self, al_terminar):
        """Pantalla semitransparente: arrastra un recuadro sobre el vídeo."""
        self.withdraw()
        capa = tk.Toplevel(self)
        capa.overrideredirect(True)
        capa.attributes("-topmost", True)
        capa.attributes("-alpha", 0.35)
        ancho, alto = self.winfo_screenwidth(), self.winfo_screenheight()
        capa.geometry(f"{ancho}x{alto}+0+0")
        lienzo = tk.Canvas(capa, bg="black", cursor="crosshair", highlightthickness=0)
        lienzo.pack(fill="both", expand=True)
        lienzo.create_text(ancho // 2, 60, fill="white", font=(LETRA, 20, "bold"),
                           text="Arrastra un recuadro sobre el vídeo o las diapositivas  ·  Esc para cancelar")
        ini = {}

        def bajar(e):
            ini["x"], ini["y"] = e.x_root, e.y_root
            ini["r"] = lienzo.create_rectangle(e.x, e.y, e.x, e.y, outline="#4da3ff", width=3, fill="white")

        def mover(e):
            if "r" in ini:
                lienzo.coords(ini["r"], ini["x"] - capa.winfo_rootx(), ini["y"] - capa.winfo_rooty(), e.x, e.y)

        def terminar(z):
            capa.destroy()
            self.deiconify()
            al_terminar(z)

        def soltar(e):
            if "x" not in ini:
                return
            x0, y0 = min(ini["x"], e.x_root), min(ini["y"], e.y_root)
            w, h = abs(e.x_root - ini["x"]), abs(e.y_root - ini["y"])
            terminar(f"{x0},{y0},{w},{h}" if w > 40 and h > 40 else None)

        lienzo.bind("<ButtonPress-1>", bajar)
        lienzo.bind("<B1-Motion>", mover)
        lienzo.bind("<ButtonRelease-1>", soltar)
        capa.bind("<Escape>", lambda e: terminar(None))
        lienzo.bind("<ButtonPress-3>", lambda e: terminar(None))    # clic derecho también cancela
        capa.focus_force()
        capa.after(50, capa.focus_force)   # en X11 una ventana sin marco tarda en poder recibir el teclado

    @staticmethod
    def _terminar_proceso(proc):
        """Cierra el ayudante de captura y, en Linux, todo su grupo (parec, tesseract)."""
        try:
            if EN_WINDOWS:
                proc.kill()
            else:
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass

    def _ultimo_error_auto(self):
        """La última línea que el ayudante escribió como error ("" si ninguna)."""
        try:
            self._errores_auto.seek(0)
            lineas = self._errores_auto.read().decode("utf-8", "replace").strip().splitlines()
            return lineas[-1][:200] if lineas else ""
        except (AttributeError, OSError, ValueError):
            return ""

    def parar_auto(self):
        if not self.proc_auto:
            return
        self._terminar_proceso(self.proc_auto)
        self.proc_auto = None
        self._excluir_de_capturas(False)
        self.btn_auto.configure(text="🤖 Apuntes automáticos")
        self.btn_auto2.configure(text="🤖")
        self.estado.configure(text="Apuntes automáticos parados")
        self.guardar(silencioso=True)

    def _excluir_de_capturas(self, si):
        if sys.platform != "win32":
            return
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, 0x11 if si else 0)  # WDA_EXCLUDEFROMCAPTURE
        except Exception:
            pass

    def _tiempo_auto(self):
        s = int(time.time() - self.inicio_auto)
        return f"[{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}]"

    def _anadir_auto(self, texto):
        """Añade texto al final de la nota automática (esté abierta o no)."""
        if self.actual == self.nota_auto:
            abajo = self.texto.yview()[1] > 0.95
            self.texto.insert("end-1c", texto)
            if abajo:
                self.texto.see("end")
        elif self.nota_auto and self.nota_auto.exists():
            with open(self.nota_auto, "a", encoding="utf-8") as f:
                f.write(texto)

    def _procesar_auto(self):
        try:
            while True:
                proc, ev = self.cola_auto.get_nowait()
                if proc is not self.proc_auto:
                    continue
                tipo = ev.get("tipo")
                if tipo == "voz":
                    ahora = time.time()
                    if ahora - self.ultima_voz > 20:
                        self._anadir_auto(f"\n\n{self._tiempo_auto()} {ev['texto']}")
                    else:
                        self._anadir_auto(" " + ev["texto"])
                    self.ultima_voz = ahora
                elif tipo == "diapo":
                    png = Path(ev["png"])
                    base = self.nota_auto.parent if self.nota_auto else datos.NOTAS
                    rel = os.path.relpath(png, base).replace("\\", "/")
                    texto = "\n".join("> " + l for l in texto_util(ev.get("texto", "")).splitlines())
                    self._anadir_auto(f"\n\n### 🖥 Pantalla {self._tiempo_auto()}\n![pantalla](<{rel}>)\n"
                                      + (texto + "\n" if texto else ""))
                    self.ultima_voz = 0
                elif tipo == "aviso":
                    self.estado.configure(text="🤖 " + ev["texto"])
                elif tipo == "fin":
                    self.proc_auto = None
                    self._excluir_de_capturas(False)
                    self.btn_auto.configure(text="🤖 Apuntes automáticos")
                    self.btn_auto2.configure(text="🤖")
                    self._terminar_proceso(proc)
                    error = self._ultimo_error_auto()
                    self.estado.configure(text="⚠ La captura automática se detuvo sola"
                                          + (f": {error}" if error else ""))
        except queue.Empty:
            pass
