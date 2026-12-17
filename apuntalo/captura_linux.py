"""Ayudante de captura automática para Linux: hace lo mismo que captura.ps1 en Windows.

Emite una línea JSON por evento en la salida estándar:
  {"tipo":"voz","texto":"..."}                  -> frase transcrita con Vosk (audio del sistema)
  {"tipo":"diapo","png":"ruta","texto":"..."}   -> la pantalla cambió: captura + texto (Tesseract)
  {"tipo":"aviso","texto":"..."}                -> mensajes para mostrar al usuario

Uso: python -m apuntalo.captura_linux --carpeta RUTA [--audio --modelo RUTA] [--pantalla [--zona x,y,ancho,alto]]

Necesita (solo lo que se use): `vosk` y `parec` para el audio; `Pillow` y `tesseract` para la pantalla.
Ninguno se importa al cargar el módulo, así que la app puede usar sus funciones en cualquier sistema.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Sequence

ANCHO_MINI, ALTO_MINI = 64, 36    # miniatura para comparar pantallas (igual que captura.ps1)
UMBRAL_PIXEL = 24                 # un píxel "cambió" si su gris varía más que esto
QUIETA = 0.06                     # por debajo de esta fracción de cambio, la pantalla está quieta
NUEVA = 0.2                       # por encima, es otra diapositiva distinta de la última guardada
INTERVALO = 2.0                   # segundos entre capturas
FRECUENCIA = 16000                # Hz del audio que se pasa a Vosk
BLOQUE = 8000                     # bytes de audio por lectura (0,25 s en 16 bits mono)
LIMITE_OCR = 60                   # segundos como mucho para leer una captura con Tesseract
MAX_TEXTO_OCR = 100_000           # caracteres como mucho del texto de una captura

Emitir = Callable[[dict], None]
_cerrojo = threading.Lock()


def emitir(evento: dict) -> None:
    """Escribe un evento como una línea JSON (los hilos de audio y pantalla no se pisan)."""
    with _cerrojo:
        sys.stdout.write(json.dumps(evento, ensure_ascii=False) + "\n")
        sys.stdout.flush()


# ---------- comprobaciones (las usa también la app antes de lanzar esto) ----------
def buscar_modelo(ruta: Optional[Path]) -> Optional[Path]:
    """La carpeta del modelo de Vosk: la indicada o, si se descomprimió dentro, su única subcarpeta."""
    if not ruta or not ruta.is_dir():
        return None
    if (ruta / "am").is_dir() and (ruta / "conf").is_dir():
        return ruta
    subcarpetas = [p for p in ruta.iterdir() if p.is_dir()]
    if len(subcarpetas) == 1 and (subcarpetas[0] / "am").is_dir() and (subcarpetas[0] / "conf").is_dir():
        return subcarpetas[0]
    return None


def lo_que_falta(audio: bool, pantalla: bool, modelo: Optional[Path]) -> list[str]:
    """Lo que falta para empezar, explicado para el usuario. Vacío si se puede empezar.
    Tesseract no está aquí: sin él se guardan las capturas sin texto, como en Windows sin OCR."""
    faltan = []
    if audio:
        if importlib.util.find_spec("vosk") is None:
            faltan.append(f"Vosk para transcribir: {sys.executable} -m pip install vosk")
        if shutil.which("parec") is None:
            faltan.append("parec para oír el audio del sistema: sudo apt install pulseaudio-utils")
        if buscar_modelo(modelo) is None:
            faltan.append(f"Un modelo de Vosk en español descomprimido en: {modelo}")
    if pantalla and importlib.util.find_spec("PIL") is None:
        faltan.append(f"Pillow para capturar la pantalla: {sys.executable} -m pip install Pillow")
    return faltan


def parsear_zona(zona: str) -> Optional[tuple[int, int, int, int]]:
    """"x,y,ancho,alto" -> (x0, y0, x1, y1) para recortar; None si está vacía. ValueError si no vale."""
    if not zona:
        return None
    partes = [int(n) for n in zona.split(",")]
    if len(partes) != 4 or partes[2] <= 0 or partes[3] <= 0:
        raise ValueError(f"zona no válida: {zona!r}")
    x, y, ancho, alto = partes
    return x, y, x + ancho, y + alto


# ---------- pantalla ----------
def diferencia(a: Optional[Sequence[int]], b: Optional[Sequence[int]]) -> float:
    """Fracción de píxeles de la miniatura que cambiaron (1.0 si falta alguna)."""
    if not a or not b or len(a) != len(b):
        return 1.0
    return sum(abs(x - y) > UMBRAL_PIXEL for x, y in zip(a, b)) / len(a)


class DetectorDiapositivas:
    """Decide cuándo la pantalla muestra algo nuevo que merece guardarse: tiene que estar quieta
    (igual que la captura anterior) y ser bastante distinta de la última que se guardó."""

    def __init__(self) -> None:
        self.anterior: Optional[Sequence[int]] = None
        self.guardada: Optional[Sequence[int]] = None
        self.estable = 0

    def es_nueva(self, mini: Sequence[int]) -> bool:
        self.estable = self.estable + 1 if diferencia(mini, self.anterior) < QUIETA else 0
        self.anterior = mini
        if self.estable >= 1 and diferencia(mini, self.guardada) > NUEVA:
            self.guardada = mini
            return True
        return False


def miniatura(imagen) -> list[int]:
    """Grises de la imagen reducida a 64×36 (imagen de Pillow)."""
    return list(imagen.convert("L").resize((ANCHO_MINI, ALTO_MINI)).tobytes())


def es_negra(imagen) -> bool:
    """Una captura toda negra: en Wayland, Pillow devuelve esto en vez de fallar."""
    return imagen.convert("L").getextrema() == (0, 0)


def en_wayland() -> bool:
    return os.environ.get("XDG_SESSION_TYPE") == "wayland" or bool(os.environ.get("WAYLAND_DISPLAY"))


def idiomas_ocr(lista: str) -> str:
    """De la salida de `tesseract --list-langs`, los idiomas útiles ("spa+eng", "spa"...) o ""."""
    instalados = {linea.strip() for linea in lista.splitlines()[1:]}
    return "+".join(i for i in ("spa", "eng") if i in instalados)


def preparar_ocr() -> str:
    """Idiomas de Tesseract que se usarán, o "" si no está instalado o no tiene español ni inglés."""
    if shutil.which("tesseract") is None:
        return ""
    try:
        r = subprocess.run(["tesseract", "--list-langs"], capture_output=True, encoding="utf-8",
                           errors="replace", timeout=10, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ""
    return idiomas_ocr(r.stdout)


def leer_texto(ruta: Path, idiomas: str) -> str:
    """Texto de una captura con Tesseract ("" si no hay OCR o falla)."""
    if not idiomas:
        return ""
    try:
        r = subprocess.run(["tesseract", str(ruta), "stdout", "-l", idiomas], capture_output=True,
                           encoding="utf-8", errors="replace", timeout=LIMITE_OCR, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout[:MAX_TEXTO_OCR].strip() if r.returncode == 0 else ""


def vigilar_pantalla(carpeta: Path, caja: Optional[tuple[int, int, int, int]], avisar: Emitir) -> None:
    """Bucle de capturas: cada vez que aparece una pantalla nueva la guarda y emite su texto."""
    from PIL import ImageGrab

    idiomas = preparar_ocr()
    if not idiomas:
        avisar({"tipo": "aviso", "texto": "Tesseract no está instalado (o le falta el español): "
                                          "solo se guardarán las capturas."})
    if en_wayland():
        avisar({"tipo": "aviso", "texto": "Sesión Wayland: según el escritorio, puede que no se deje "
                                          "capturar la pantalla. En X11 funciona siempre."})
    detector, texto_anterior, fallos = DetectorDiapositivas(), "", 0
    while True:
        try:
            imagen = ImageGrab.grab(bbox=caja)
            if es_negra(imagen):
                raise OSError("la captura sale negra (en Wayland no se deja capturar la pantalla)")
            fallos = 0
            if detector.es_nueva(miniatura(imagen)):
                ruta = carpeta / f"pantalla_{datetime.now():%Y%m%d_%H%M%S}.png"
                imagen.save(ruta, "PNG")
                texto = leer_texto(ruta, idiomas)
                if texto and texto == texto_anterior:
                    ruta.unlink(missing_ok=True)      # mismo texto: es la misma diapositiva
                else:
                    texto_anterior = texto
                    avisar({"tipo": "diapo", "png": str(ruta), "texto": texto})
        except Exception as e:  # noqa: BLE001 - un fallo suelto no debe parar las capturas
            fallos += 1
            if fallos == 3:   # se avisa una vez, no cada 2 segundos
                avisar({"tipo": "aviso", "texto": f"No puedo capturar la pantalla: {e}"})
        time.sleep(INTERVALO)


# ---------- audio ----------
def frase(texto: str) -> str:
    """Vosk devuelve minúsculas sin puntuación: mayúscula inicial y punto final."""
    texto = " ".join(texto.split())
    if not texto:
        return ""
    return texto[0].upper() + texto[1:] + ("" if texto[-1] in ".?!" else ".")


def orden_audio() -> list[str]:
    """Graba lo que suena en el equipo (el «monitor» de la salida de audio) en el formato de Vosk."""
    return ["parec", "--raw", "--format=s16le", f"--rate={FRECUENCIA}", "--channels=1",
            "--latency-msec=100", "--device=@DEFAULT_MONITOR@"]


def escuchar(modelo: Path, avisar: Emitir) -> None:
    """Transcribe el audio del sistema y emite cada frase en cuanto Vosk la da por terminada."""
    import vosk

    vosk.SetLogLevel(-1)
    reconocedor = vosk.KaldiRecognizer(vosk.Model(str(modelo)), FRECUENCIA)
    proc = subprocess.Popen(orden_audio(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL)
    avisar({"tipo": "aviso", "texto": "Escuchando el audio del equipo (Vosk)."})
    try:
        while bloque := proc.stdout.read(BLOQUE):
            if reconocedor.AcceptWaveform(bloque):
                texto = frase(json.loads(reconocedor.Result()).get("text", ""))
                if texto:
                    avisar({"tipo": "voz", "texto": texto})
        texto = frase(json.loads(reconocedor.FinalResult()).get("text", ""))   # lo último que quedó a medias
        if texto:
            avisar({"tipo": "voz", "texto": texto})
    finally:
        proc.kill()
        proc.wait()
    avisar({"tipo": "aviso", "texto": "Se cortó el audio: ya no se transcribe."})


def _hilo(destino: Callable[..., None], *args) -> threading.Thread:
    def correr():
        try:
            destino(*args)
        except Exception as e:  # noqa: BLE001 - cualquier fallo se le cuenta al usuario
            emitir({"tipo": "aviso", "texto": f"Error en la captura automática: {e}"})

    hilo = threading.Thread(target=correr, daemon=True)
    hilo.start()
    return hilo


def vigilar_app() -> None:
    """Con --con-app, la app deja abierta la entrada estándar: si se cierra (la app terminó, aunque sea de
    golpe), este proceso termina con todo su grupo (parec, tesseract) para no quedarse grabando."""
    def esperar():
        while sys.stdin.buffer.read(1024):
            pass
        os.killpg(os.getpgrp(), signal.SIGKILL)

    threading.Thread(target=esperar, daemon=True).start()


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Captura automática de Apúntalo para Linux")
    p.add_argument("--carpeta", required=True, type=Path)
    p.add_argument("--audio", action="store_true")
    p.add_argument("--pantalla", action="store_true")
    p.add_argument("--zona", default="")
    p.add_argument("--modelo", type=Path)
    p.add_argument("--con-app", action="store_true", help=argparse.SUPPRESS)
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):    # la app lee UTF-8, sea cual sea el idioma del sistema
        sys.stdout.reconfigure(encoding="utf-8")
    if not (a.audio or a.pantalla):
        p.error("indica --audio, --pantalla o los dos")
    try:
        caja = parsear_zona(a.zona)
    except ValueError as e:
        p.error(str(e))
    if a.con_app:
        vigilar_app()
    hilos = []
    if a.audio:
        modelo = buscar_modelo(a.modelo)
        if modelo is None:
            emitir({"tipo": "aviso", "texto": f"No encuentro el modelo de Vosk en {a.modelo or '(sin indicar)'}"})
        else:
            hilos.append(_hilo(escuchar, modelo, emitir))
    if a.pantalla:
        a.carpeta.mkdir(parents=True, exist_ok=True)
        hilos.append(_hilo(vigilar_pantalla, a.carpeta, caja, emitir))
    for hilo in hilos:
        hilo.join()
    return 0


if __name__ == "__main__":
    sys.exit(main())
