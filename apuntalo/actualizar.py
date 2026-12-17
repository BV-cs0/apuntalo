"""Comprueba en segundo plano si hay una versión de Apúntalo más nueva que la instalada."""
import re
import threading
import urllib.error
import urllib.request
from typing import Callable, Optional

from . import __version__

# GitHub redirige esta página a la de la última versión publicada (…/releases/tag/v2.0.0).
# Se mira esa redirección y no la API de GitHub: la API sin cuenta solo deja 60 consultas por hora
# desde una misma conexión, y en una red compartida (una universidad) se agotaría y no avisaría.
URL_ULTIMA = "https://github.com/BV-cs0/apuntalo/releases/latest"
TIEMPO_LIMITE = 4   # segundos: si no hay respuesta, no se espera más ni se bloquea nada
_RE_ETIQUETA = re.compile(r"/releases/tag/[vV]?(\d[^/?#]*)$")


def _version_a_tupla(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version)) or (0,)


def hay_version_nueva(actual: str, ultima: str) -> bool:
    return _version_a_tupla(ultima) > _version_a_tupla(actual)


def version_de_url(url: str) -> Optional[str]:
    """«…/releases/tag/v2.0.0» → «2.0.0». None si la dirección no es la de una versión."""
    m = _RE_ETIQUETA.search(url or "")
    return m.group(1) if m else None


class _SinSeguirRedireccion(urllib.request.HTTPRedirectHandler):
    """No sigue la redirección: solo interesa a dónde apunta (así no se descarga la página)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def leer_ultima_version() -> Optional[str]:
    """La última versión publicada en GitHub, o None si no se sabe. Lanza error si no hay red."""
    abridor = urllib.request.build_opener(_SinSeguirRedireccion)
    peticion = urllib.request.Request(URL_ULTIMA, method="HEAD", headers={"User-Agent": "Apuntalo"})
    try:
        abridor.open(peticion, timeout=TIEMPO_LIMITE).close()
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            return version_de_url(e.headers.get("Location", ""))
        raise
    return None     # sin redirección: todavía no hay ninguna versión publicada


def comprobar_en_segundo_plano(avisar: Callable[[str], None]) -> None:
    """Lanza la comprobación en un hilo aparte. Si GitHub tiene una versión más nueva que la
    instalada, llama a `avisar(version)`. Si falla (sin internet, GitHub caído...), no hace nada."""

    def tarea():
        try:
            ultima = leer_ultima_version()
        except Exception:
            return
        if ultima and hay_version_nueva(__version__, ultima):
            avisar(ultima)

    threading.Thread(target=tarea, daemon=True).start()
