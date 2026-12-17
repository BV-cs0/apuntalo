# Apúntalo ✏️

[![Versión](https://img.shields.io/github/v/release/BV-cs0/apuntalo)](https://github.com/BV-cs0/apuntalo/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-green)](https://github.com/BV-cs0/apuntalo/blob/main/LICENSE)

**Toma nota de la clase.** Programa gratuito y de código abierto para sacar apuntes de clase en Windows y Linux, pensado para quien no tiene una herramienta para tomarlos. Escribes tus notas, o dejas que la app las tome sola de lo que se oye y se ve en la pantalla. Después las ordenas por asignatura y las exportas a PDF o a Word.

![Captura de la aplicación](https://raw.githubusercontent.com/BV-cs0/apuntalo/main/docs/captura.png)

### Apúntalo Pro (opcional)

Apúntalo es y seguirá siendo gratis. El `.exe` para Windows trae además **Apúntalo Pro**, que se activa desde el propio programa (menú **✨ Pro**) con una clave, sin descargar nada más: copias de seguridad automáticas, historial de versiones y papelera, recordatorios, Pomodoro, imprimir, gestor de adjuntos, temas y fuentes, plantillas propias y ocultar la ventana al compartir pantalla. El código de este repositorio es la versión gratis.

## Qué hace

- **Apuntes organizados**: una carpeta por asignatura, un apunte por clase, con etiquetas y buscador. Con **Ctrl+F** buscas palabras dentro del apunte abierto. Cada apunte es un archivo Markdown (`.md`) normal, así que tus apuntes son tuyos y se abren con cualquier editor.
- **Encima del vídeo de la clase**: la ventana se puede fijar siempre encima (📌), hacerse pequeña y semitransparente (🗗 Compacto; con el ratón encima se ve entera), y mostrarse u ocultarse desde cualquier programa con **Ctrl+Alt+A** (solo en Windows). Fijada sobre un vídeo a pantalla completa, puede esconder la barra de tareas de Windows mientras escribes (clic derecho en 📌).
- **Listas y esquemas como en Canva**: numeración automática con subniveles `a.` e `i.`, flechas (`->` da →), bloques de color (💡 idea, ⚠ ojo, ✅ resumen...) y **modo oscuro** (botón ☾). El título sale grande y centrado, y los comandos entre `comillas` en un recuadro.
- **✓ Corrector en español e inglés**: subraya en rojo las faltas mientras escribes y, con **F7**, te pregunta «¿Quieres corregir estas palabras?» con la sugerencia de cada una. No marca el código, los enlaces ni las siglas.
- **🤖 Apuntes automáticos**:
  - 🎧 Transcribe lo que se escucha, sin internet: en Windows 11 con los *Subtítulos en directo*; en Linux con [Vosk](https://alphacephei.com/vosk/).
  - 🖥 Guarda cada diapositiva nueva con su texto, leído con el OCR de Windows o, en Linux, con [Tesseract](https://github.com/tesseract-ocr/tesseract).
  - Puedes usar las dos cosas a la vez.
- **✨ Resumir con IA**: convierte la clase en apuntes ordenados (resumen, ideas clave, definiciones, tareas) con:
  - **ChatGPT**, gratis y sin claves: la app copia el texto y abre chatgpt.com; pegas, copias la respuesta y la app crea el apunte.
  - **Google Gemini**, con una clave gratuita de [Google AI Studio](https://aistudio.google.com/apikey). En el plan gratuito, Google puede usar los textos para mejorar sus productos.
  - **Claude** (Anthropic), con una clave de pago de [console.anthropic.com](https://console.anthropic.com). Cuesta unos céntimos por clase.
- **📤 Exportar**: un apunte, una asignatura entera o todo. Eliges el formato (*Guardar como*) y la carpeta (*Guardar en*):
  - **PDF**, para imprimir o enviar.
  - **Word (.docx)** y **OpenDocument (.odt)**, para seguir editando en Word, Google Docs o LibreOffice.
  - **Página web (.html)**, que se abre en cualquier navegador con las imágenes dentro.
  - **Markdown (.md)**, para Obsidian, Notion o GitHub.
  - **Texto sin formato (.txt)**.
- **📥 Importar**: trae tus apuntes de Word (.docx), LibreOffice (.odt), páginas web (.html), Markdown (.md) o texto (.txt) para seguir editándolos aquí. Conserva títulos, negritas, cursivas, listas, tablas e imágenes.
- **🖼 Imágenes con Ctrl+V**: haz un recorte con Win+Shift+S (o copia una imagen) y pégalo en el apunte. En el editor se ve solo la imagen, y sale también al exportar. Para quitarla, pulsa Retroceso justo detrás de ella.
- **▦ Tablas** (menú Insertar): tablas que se ven alineadas en el editor, se recorren con Tab y salen como tablas de verdad al exportar.
- **⏱ Marcas de tiempo, ▶ cronómetro y 📎 adjuntar capturas o PDF.**

## Instalar

Elige la forma que te resulte más cómoda. En Windows, la más fácil es la primera.

### Opción 1: descargar el programa (`.exe`), la más fácil

1. Descarga `Apuntalo.exe` desde [**Releases**](https://github.com/BV-cs0/apuntalo/releases/latest).
2. Guárdalo en una carpeta tuya (por ejemplo, `Documentos\Apuntalo`).
3. Ábrelo con doble clic. Windows te preguntará si quieres que haga cambios en el equipo: pulsa **Sí**. Apúntalo pide permisos de administrador solo, para que todas las funciones (atajos globales, captura de pantalla y subtítulos en directo) funcionen bien. Si pulsas *No*, se abre igual, sin esos permisos. Tus apuntes se guardan en `notas/`, al lado del `.exe`, así que puedes llevarlo en un pendrive.

La primera vez que lo abres, Apúntalo deja un acceso directo en el Escritorio y en el menú Inicio (apuntando a ese `.exe`, sin moverlo ni copiarlo), para que luego no tengas que volver a buscar la carpeta.

Cada vez que haya una versión nueva, te avisa con un pequeño aviso 🔔 arriba a la derecha de la ventana: haz clic para ir a la página de descargas. La versión que tienes aparece en el título de la ventana y lo que cambia en cada una está en [Releases](https://github.com/BV-cs0/apuntalo/releases).

Al abrirlo puede pasar esto:
- Windows avisa con «Windows protegió su PC» porque el programa no está firmado: pulsa *Más información* → *Ejecutar de todas formas*.
- Con el **Control inteligente de aplicaciones** de Windows 11 activado, Apúntalo no crea los accesos directos, porque Windows no dejaría abrirlos, y quita los que hubiera creado una versión anterior. Abre siempre `Apuntalo.exe` directamente. Si Windows bloquea también el `.exe`, usa la opción 2.

### Opción 2: instalar con Python (`pip`)

Necesitas [Python 3.10 o superior](https://www.python.org/downloads/). Al instalarlo, marca «Add python.exe to PATH». Después abre una terminal y escribe:

```
py -m pip install https://github.com/BV-cs0/apuntalo/archive/refs/heads/main.zip
```

Para abrirlo, escribe `py -m apuntalo` (o solo `apuntalo`) y pulsa **Sí** cuando Windows pida permisos de administrador. Tus apuntes se guardan en `Documentos\Apuntalo`.

- Para el resumen con Claude: `py -m pip install "apuntalo[claude] @ https://github.com/BV-cs0/apuntalo/archive/refs/heads/main.zip"`.
- Para actualizar a la última versión, repite el comando añadiendo `-U`.
- Esta forma instala la versión gratis; Apúntalo Pro solo está en el `.exe`.

### Opción 3: desde el código

Descarga el código, abre **`Abrir apuntes.bat`** y pulsa **Sí** cuando Windows pida permisos de administrador. Los apuntes se guardan en la propia carpeta del proyecto.

> En todas las opciones puedes elegir otra carpeta para los apuntes con la variable de entorno `APUNTALO_DATOS`.

### En Linux

Apúntalo funciona en Linux con Python 3.10 o superior y tkinter. En Debian y Ubuntu, tkinter va aparte. Como Ubuntu 23.04 y Debian 12 no dejan instalar con `pip` en el Python del sistema, lo más sencillo es [pipx](https://pipx.pypa.io/):

```
sudo apt install python3-tk pipx
pipx install "apuntalo[linux] @ https://github.com/BV-cs0/apuntalo/archive/refs/heads/main.zip"
```

Para abrirlo, escribe `apuntalo`. Tus apuntes se guardan en `Apuntalo`, dentro de tu carpeta Documentos (la de `xdg-user-dirs`, aunque se llame *Documentos*). Para actualizar: `pipx install --force "apuntalo[linux] @ https://github.com/BV-cs0/apuntalo/archive/refs/heads/main.zip"`. Si prefieres no instalar los extras de `[linux]`, usa `pipx install https://github.com/BV-cs0/apuntalo/archive/refs/heads/main.zip`: lo básico funciona sin ellos.

Para el resto, instala solo lo que vayas a usar:

| Para… | Instala |
|---|---|
| Apuntes automáticos y corrector | El extra `[linux]` de arriba (trae `vosk`, `Pillow` y `pyspellchecker`) |
| Transcribir el audio | `sudo apt install pulseaudio-utils` (el programa `parec`; funciona también con PipeWire) y un modelo de Vosk en español (ver abajo) |
| Texto de las diapositivas | `sudo apt install tesseract-ocr tesseract-ocr-spa` |
| Pegar imágenes y archivos con Ctrl+V | `sudo apt install xclip` (X11) o `sudo apt install wl-clipboard` (Wayland) |
| Exportar a PDF | Google Chrome o Chromium. El Chromium de Ubuntu (snap) solo puede guardar el PDF dentro de tu carpeta personal |

**Modelo de voz de Vosk**: descarga un modelo en español de [alphacephei.com/vosk/models](https://alphacephei.com/vosk/models) (los pequeños, *small*, van bien en un portátil) y descomprímelo en una carpeta `modelo-vosk`, al lado de la carpeta `notas` de tus apuntes. Para usar otra carpeta, pon su ruta en `config.json` con la clave `modelo_vosk`. Descárgalo siempre de esa página oficial (por HTTPS). Apúntalo no descarga nada por su cuenta.

Diferencias con Windows:
- No hay atajo Ctrl+Alt+A desde otros programas ni opción de esconder la barra de tareas.
- La ventana de Apúntalo **sí** puede salir en las capturas automáticas: usa **✂ Elegir zona del vídeo**.
- En Wayland, algunos escritorios no dejan capturar la pantalla; si pasa, Apúntalo lo avisa. En X11 funciona siempre.
- Vosk escribe sin puntuación: Apúntalo pone la mayúscula y el punto de cada frase.

## Atajos

| Tecla | Acción |
|---|---|
| Ctrl+N / Ctrl+S | Nuevo apunte / Guardar |
| Ctrl+F | Buscar palabras en el apunte abierto: las resalta todas y dice cuántas hay. No distingue mayúsculas ni tildes (`examen` encuentra `Exámen`). Enter o F3 va a la siguiente, Mayús+Enter o Mayús+F3 a la anterior, Esc cierra la barra. Si hay texto seleccionado, busca eso |
| Ctrl+Mayús+F | Buscar en todos los apuntes (título, texto y etiquetas) |
| Ctrl+V | Pegar texto o **imágenes**: un recorte (Win+Shift+S), una imagen copiada del navegador o archivos copiados en el Explorador o en el gestor de archivos. Se guardan en los adjuntos del apunte y se ven dentro del texto |
| Ctrl+T | Insertar la hora, o el minuto del vídeo si el cronómetro está en marcha |
| Ctrl+E | Exportar (PDF, Word, OpenDocument, web, Markdown o texto) |
| Ctrl+I | Importar apuntes de otros programas |
| F8 | Empezar o parar los apuntes automáticos |
| F9 / F10 | Fijar encima / Modo compacto |
| Ctrl+Alt+A | Mostrar u ocultar la ventana desde cualquier programa (solo Windows) |
| Ctrl + / Ctrl - / Ctrl 0 (o Ctrl + rueda) | Letra más grande / más pequeña / normal |
| Ctrl+Retroceso / Ctrl+Supr | Borrar la palabra entera a la izquierda / a la derecha |
| Mayús+Supr | Borrar la palabra a la derecha (o cortar la selección, según el ajuste del clic derecho) |
| Ctrl+B / Ctrl+K / Ctrl+Mayús+X | **Negrita** / *cursiva* / ~~tachado~~ (con texto seleccionado lo envuelve) |
| `(` `[` `{` `"` `¿` `¡` `«` | Se cierran solos con el cursor en medio. Al escribir el cierre se lo salta, y Retroceso en un par vacío borra los dos |
| Tab / Enter en una tabla | Celda siguiente / primera celda de la fila siguiente; al final añade una fila nueva y alinea las columnas (menú Insertar → Tabla) |
| Enter en una lista | Siguiente elemento (`1.` → `2.`, `a.` → `b.`). En un elemento vacío, termina la lista |
| Tab / Mayús+Tab | Bajar o subir un nivel de la lista (`1.` → `a.` → `i.`) |
| Retroceso tras la viñeta | En `2.` vacío pasa a `a.`; en `a.` vuelve al número; otra vez, quita la viñeta |
| `->` `=>` `<=` `!=` `...` + espacio | Se convierten en → ⇒ ≤ ≠ … (Ctrl+Z lo deshace) |
| Espacio tras una palabra sin tilde | Se corrige sola (`aqui` → `aquí`), también antes de punto o paréntesis. Ctrl+Z lo deshace |
| Letra al empezar línea o frase | Sale en mayúscula, también tras `¿`, `¡`, `(` o comillas. Se desactiva en el clic derecho |
| `/idea` `/ojo` `/resumen` `/nota` `/pregunta` `/definicion` + espacio | Bloque destacado de color (también en el botón ➕ Bloque) |
| F7 | Revisar la ortografía: «¿Quieres corregir estas palabras?» con la sugerencia de cada una (también en Herramientas → Revisar ortografía) |
| Clic derecho en una palabra subrayada | Sugerencias, o «Añadir a mi diccionario» para que no se marque más |
| Clic derecho en 📌 Fijar | Ocultar la barra de tareas mientras escribes sobre un vídeo a pantalla completa |

Mientras escribes, el editor colorea el formato: títulos, **negritas**, *cursivas*, `código`, citas, tareas hechas y marcas de tiempo. Además:
- Se guarda solo cada 15 segundos, al cambiar de apunte y al cerrar.
- Al abrir la app vuelve al último apunte en el que estabas.
- Corrector en **español e inglés a la vez**: subraya en rojo lo mal escrito, pero no el código entre `comillas`, los enlaces, las rutas ni las siglas. Usa el diccionario de Windows; si a Windows le falta el inglés, usa `pyspellchecker` (va incluido en el `.exe`; con pip: `pip install pyspellchecker`). En Linux usa siempre `pyspellchecker`.

## Apuntes automáticos: detalles

- **Audio en Windows**: la primera vez que se usan los Subtítulos en directo de Windows, hay que aceptar su aviso de privacidad y descargar el idioma. Captan el sonido del PC (el vídeo o la videollamada) y, si se activa en los subtítulos, también el micrófono.
- **Audio en Linux**: Vosk transcribe lo que suena por la salida de audio del equipo (el vídeo o la videollamada), no el micrófono. Si falta algo (Vosk, `parec` o el modelo), Apúntalo dice qué antes de empezar.
- **Pantalla**: con **✂ Elegir zona del vídeo** recortas solo el vídeo o las diapositivas, y el texto sale mucho más limpio. En Windows la ventana de Apúntalo no aparece en las capturas; en Linux sí puede aparecer. Sin Tesseract, en Linux se guardan las capturas sin su texto.
- **Ventana encima del vídeo**: funciona sobre vídeos en ventana y sobre la pantalla completa del navegador. No puede ponerse encima de un programa en pantalla completa *exclusiva*.
- **Respeta a los demás**: pide permiso antes de grabar o transcribir una clase o una reunión.

## Privacidad

Tus apuntes se quedan en tu PC. La transcripción y el OCR también se hacen en tu PC, sin internet. Solo salen de él si usas **Resumir con IA**: con ChatGPT los pegas tú; con Gemini o Claude, la app envía el texto del apunte a ese servicio. Las claves de API se guardan en `config.json`, en tu PC, y nunca se suben al repositorio.

## Estructura del código

| Archivo | Qué hace |
|---|---|
| `apuntalo/app.py` | La ventana principal (Python + tkinter, solo con la biblioteca estándar): la construye, gestiona los apuntes y las carpetas, y arranca la app. |
| `apuntalo/ventana.py` | Fijar encima, esconder la barra de tareas, opacidad, modo compacto y el atajo Ctrl+Alt+A. |
| `apuntalo/escritura.py` | El editor en la ventana: letra, tema, resaltado, corrector y teclas que dan formato al escribir. |
| `apuntalo/busqueda.py` | Buscar dentro del apunte abierto (Ctrl+F): resaltar las coincidencias e ir de una a otra. |
| `apuntalo/adjuntos.py` | Adjuntar archivos, pegar con Ctrl+V y mostrar las imágenes dentro del texto. |
| `apuntalo/automatico.py` | Apuntes automáticos: lanza el ayudante de captura de cada sistema y añade al apunte lo que manda. |
| `apuntalo/ia.py` | Resumir con IA (ChatGPT, Gemini y Claude). |
| `apuntalo/exportacion.py` | Las ventanas de exportar e importar. |
| `apuntalo/datos.py` | Dónde se guardan los apuntes y la configuración (Documentos de Windows o de `xdg-user-dirs`), y cómo se leen y escriben. |
| `apuntalo/estilo.py` | Letras y colores del tema claro y del oscuro. |
| `apuntalo/editor.py` | Lógica del editor sin ventanas: listas que se numeran solas, Tab y Retroceso en listas, borrar palabras, flechas y bloques. |
| `apuntalo/ortografia.py` | Corrector en español e inglés con el diccionario de Windows (por COM, con `ctypes`) y `pyspellchecker` de respaldo. |
| `apuntalo/exportar.py` | Exportar a PDF (imprimiendo HTML con Microsoft Edge, Chrome o Chromium), DOCX y ODT (generados a mano), HTML, Markdown y texto. |
| `apuntalo/importar.py` | Importar DOCX, ODT, HTML, Markdown y texto, convirtiéndolos a Markdown. |
| `apuntalo/portapapeles.py` | Leer imágenes y archivos copiados (Ctrl+V) sin librerías externas: API de Windows, o `wl-paste`/`xclip` en Linux. |
| `apuntalo/actualizar.py` | Comprueba en segundo plano si hay una versión nueva y la avisa con el 🔔. |
| `apuntalo/accesos.py` | Crea los accesos directos del `.exe` y quita los que Windows no dejaría abrir. |
| `apuntalo/control_apps.py` | Detecta el Control inteligente de aplicaciones de Windows 11 y la marca de «descargado de Internet». |
| `apuntalo/captura.ps1` | Ayudante de PowerShell para el modo automático en Windows: lee los Subtítulos en directo y hace capturas con OCR. |
| `apuntalo/captura_linux.py` | El mismo ayudante para Linux: transcribe con Vosk y hace capturas con Pillow y Tesseract. Manda los mismos mensajes que `captura.ps1`. |
| `apuntalo/crear_acceso.ps1` | Crea un acceso directo del `.exe` (lo usa `accesos.py`). |
| `apuntes.pyw` | Lanzador para abrir la app desde el código con doble clic. |
| `pyproject.toml` | Configuración del paquete, para instalarlo con `pip` desde este repositorio. |

## Contribuir

¡Las contribuciones son bienvenidas!

1. Abre un *issue* para contar el error o la idea.
2. Haz un *fork*, crea una rama y envía un *pull request* con una descripción breve.
3. Mantén la app sin dependencias obligatorias: debe funcionar solo con Python, en Windows y en Linux. Las dependencias opcionales, como `anthropic`, se importan solo cuando se usan.
4. Escribe la interfaz y los mensajes en español, claros para alguien que no sabe de informática.

Antes de enviar cambios, pasa las pruebas desde la carpeta del proyecto: `py -3 -m unittest -v` (en Linux, `python3 -m unittest -v`). GitHub Actions las pasa en Windows y en Ubuntu.

### Publicar una versión nueva (mantenedores)

1. Sube el número en `apuntalo/__init__.py` (`__version__`).
2. Crea una *Release* en GitHub con la etiqueta `vX.Y.Z` y escribe en ella qué cambia.
3. Adjunta a la *Release* el `Apuntalo.exe` de esa versión. Se compila aparte, porque incluye Apúntalo Pro. La app avisa a todo el mundo de la versión nueva mirando la última *Release*.

## Licencia

[MIT](https://github.com/BV-cs0/apuntalo/blob/main/LICENSE): puedes usarlo, copiarlo, modificarlo y compartirlo libremente.
