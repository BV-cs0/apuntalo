"""Buscar dentro del apunte abierto (Ctrl+F): barra encima del editor, todas las coincidencias
resaltadas e ir de una a otra con Enter, Mayús+Enter, F3 o las flechas de la barra."""
import tkinter as tk
from tkinter import ttk

# Vocales con y sin tilde se consideran iguales: buscar «examen» encuentra «exámen». La ñ no: «ano» ≠ «año».
VARIANTES = {
    "a": "aáàâä", "e": "eéèêë", "i": "iíìîï", "o": "oóòôö", "u": "uúùûü",
}
for _base, _letras in list(VARIANTES.items()):
    for _letra in _letras:
        VARIANTES[_letra] = _letras

COLOR_COINCIDENCIA = "#FFE58A"
COLOR_ACTUAL = "#FFA94D"
# Cada letra se convierte en un grupo [..] de la expresión regular: con miles, Tcl tarda segundos o
# se queda sin memoria. Nadie busca un párrafo entero en la barra.
MAX_BUSCADA = 200
# En Tk 8.6, `count` cuenta un emoji (fuera del BMP) como 2, pero «+Nc» como 1.
CUENTA_DOBLE_FUERA_BMP = tk.TkVersion < 9


def patron_busqueda(palabra: str) -> str:
    """Expresión regular de Tcl que encuentra `palabra` sin distinguir tildes en las vocales.
    Las mayúsculas se ignoran con la opción -nocase de la búsqueda de Tk."""
    partes = []
    for c in palabra:
        letras = VARIANTES.get(c.lower())
        if letras:
            partes.append(f"[{letras}{letras.upper()}]")
        elif c.isalnum():
            partes.append(c)
        elif c.isspace():
            partes.append(r"\s+")      # un salto de línea o varios espacios también valen
        else:
            partes.append("\\" + c)    # en Tcl, «\» delante de un signo lo vuelve literal
    return "".join(partes)


class BusquedaMixin:
    """Métodos de App: la barra «Buscar en el apunte» (Ctrl+F)."""

    def _construir_buscar_en_nota(self, contenedor, antes_de):
        barra = self.barra_buscar = ttk.Frame(contenedor)
        self._antes_de_buscar = antes_de
        ttk.Label(barra, text="🔍 Buscar en el apunte:").pack(side="left")
        self.palabra_buscada = tk.StringVar()
        self.caja_buscar_nota = ttk.Entry(barra, textvariable=self.palabra_buscada, width=28)
        self.caja_buscar_nota.pack(side="left", padx=4)
        self.lbl_coincidencias = ttk.Label(barra, text="", foreground="gray", width=14)
        self.lbl_coincidencias.pack(side="left")
        ttk.Button(barra, text="▲", width=3, command=lambda: self.ir_a_coincidencia(-1)).pack(side="left")
        ttk.Button(barra, text="▼", width=3, command=lambda: self.ir_a_coincidencia(1)).pack(side="left", padx=2)
        ttk.Button(barra, text="✕", width=3, command=self.cerrar_buscar_en_nota).pack(side="left", padx=(6, 0))
        self.palabra_buscada.trace_add("write", lambda *a: self._despues("buscar_nota", 150, self.buscar_en_nota))
        caja = self.caja_buscar_nota
        caja.bind("<Return>", lambda e: (self.ir_a_coincidencia(1), "break")[1])
        caja.bind("<KP_Enter>", lambda e: (self.ir_a_coincidencia(1), "break")[1])
        caja.bind("<Shift-Return>", lambda e: (self.ir_a_coincidencia(-1), "break")[1])
        caja.bind("<Shift-KP_Enter>", lambda e: (self.ir_a_coincidencia(-1), "break")[1])
        caja.bind("<Escape>", lambda e: (self.cerrar_buscar_en_nota(), "break")[1])
        for hijo in barra.winfo_children():     # Esc también con el foco en ▲ ▼ ✕
            hijo.bind("<Escape>", lambda e: self.cerrar_buscar_en_nota())
        self.texto.bind("<Escape>", lambda e: self.cerrar_buscar_en_nota() if self._buscando() else None, add="+")
        # Al escribir en el apunte con la barra abierta, el resaltado y el contador se ponen al día.
        self.texto.bind("<<Modified>>", lambda e: self._despues("refrescar_busqueda", 300, self._refrescar_busqueda)
                        if self._buscando() else None, add="+")
        self.texto.tag_configure("buscado", background=COLOR_COINCIDENCIA, foreground="#1F2430")
        self.texto.tag_configure("buscado_actual", background=COLOR_ACTUAL, foreground="#1F2430")
        self._coincidencias = []     # [(inicio, fin)] como índices de Tk
        self._actual_busqueda = -1

    def _buscando(self):
        return bool(self.barra_buscar.winfo_manager())

    def abrir_buscar_en_nota(self):
        """Ctrl+F: busca en el apunte abierto; sin apunte abierto, en la lista de apuntes."""
        if self.actual is None:
            self.caja_buscar.focus_set()
            return "break"
        if not self._buscando():
            self.barra_buscar.pack(fill="x", pady=(4, 0), before=self._antes_de_buscar)
        try:   # con texto seleccionado en el editor, se busca eso
            seleccion = self.texto.get("sel.first", "sel.last")
            origen = "sel.first"
        except tk.TclError:
            seleccion, origen = "", "insert"
        self.texto.mark_set("origen_busqueda", origen)   # al escribir se busca desde aquí
        self.texto.mark_gravity("origen_busqueda", "left")
        if seleccion and "\n" not in seleccion and len(seleccion) <= 100:
            self.palabra_buscada.set(seleccion)
        self.caja_buscar_nota.focus_set()
        self.caja_buscar_nota.select_range(0, "end")
        self.buscar_en_nota()
        return "break"

    def cerrar_buscar_en_nota(self):
        self._quitar_resaltado_busqueda()
        self.barra_buscar.pack_forget()
        self.texto.focus_set()
        return "break"

    def _quitar_resaltado_busqueda(self):
        self.texto.tag_remove("buscado", "1.0", "end")
        self.texto.tag_remove("buscado_actual", "1.0", "end")
        self._coincidencias, self._actual_busqueda = [], -1

    def _resaltar_coincidencias(self):
        """Busca de nuevo (el texto puede haber cambiado) y resalta todas las coincidencias."""
        self._quitar_resaltado_busqueda()
        palabra = self.palabra_buscada.get()[:MAX_BUSCADA]
        if not self._buscando() or not palabra.strip():
            self.lbl_coincidencias.configure(text="")
            return
        t, patron, n = self.texto, patron_busqueda(palabra), tk.IntVar()
        de_mas = sum(ord(c) > 0xFFFF for c in palabra) if CUENTA_DOBLE_FUERA_BMP else 0
        inicio = "1.0"
        try:
            while True:
                pos = t.search(patron, inicio, stopindex="end", regexp=True, nocase=True, count=n)
                if not pos or n.get() == 0:
                    break
                fin = t.index(f"{pos}+{max(n.get() - de_mas, 1)}c")
                self._coincidencias.append((pos, fin))
                t.tag_add("buscado", pos, fin)
                inicio = fin
        except tk.TclError:
            self._quitar_resaltado_busqueda()
            self.lbl_coincidencias.configure(text="Búsqueda no válida")
            return
        t.tag_raise("buscado")
        t.tag_raise("buscado_actual")
        t.tag_raise("sel")      # lo seleccionado se sigue viendo encima de una coincidencia
        if not self._coincidencias:
            self.lbl_coincidencias.configure(text="Sin resultados")

    def _refrescar_busqueda(self):
        """Tras editar el apunte: vuelve a resaltar y conserva la coincidencia actual si sigue ahí."""
        if not self._buscando():
            return
        if self.actual is None:          # el apunte se cerró o se borró
            self.cerrar_buscar_en_nota()
            return
        t = self.texto
        try:
            actual = t.index("busqueda_actual")
        except tk.TclError:
            actual = None
        self._resaltar_coincidencias()
        inicios = [ini for ini, _ in self._coincidencias]
        if actual in inicios:
            self._actual_busqueda = inicios.index(actual)
            fin = self._coincidencias[self._actual_busqueda][1]
            t.tag_add("buscado_actual", actual, fin)
            self.lbl_coincidencias.configure(text=f"{self._actual_busqueda + 1} de {len(inicios)}")
        elif inicios:
            self.lbl_coincidencias.configure(text=f"{len(inicios)} en total")

    def buscar_en_nota(self):
        """Al escribir en la barra: resalta todo y va a la primera desde donde estaba el cursor al abrirla."""
        self._resaltar_coincidencias()
        if self._coincidencias:
            t = self.texto
            self._actual_busqueda = next((i for i, (ini, _) in enumerate(self._coincidencias)
                                          if t.compare(ini, ">=", "origen_busqueda")), 0)
            self._marcar_coincidencia_actual()

    def ir_a_coincidencia(self, paso):
        """Siguiente (paso=1) o anterior (paso=-1) coincidencia; al llegar al final vuelve a empezar.
        Se cuenta desde el cursor, que queda al final de la coincidencia actual."""
        if not self._buscando():
            return self.abrir_buscar_en_nota()
        if self.actual is None:
            return self.cerrar_buscar_en_nota()
        # Si aún iba a buscar lo recién escrito, eso ya no hace falta: si no, volvería a la primera.
        pendiente = getattr(self, "_pendientes", {}).pop("buscar_nota", None)
        if pendiente:
            self.after_cancel(pendiente)
        self._resaltar_coincidencias()
        if not self._coincidencias:
            return "break"
        t, total = self.texto, len(self._coincidencias)
        if paso > 0:
            self._actual_busqueda = next((i for i, (ini, _) in enumerate(self._coincidencias)
                                          if t.compare(ini, ">=", "insert")), 0)
        else:
            self._actual_busqueda = next((i for i in range(total - 1, -1, -1)
                                          if t.compare(self._coincidencias[i][1], "<", "insert")), total - 1)
        self._marcar_coincidencia_actual()
        return "break"

    def _marcar_coincidencia_actual(self):
        t = self.texto
        t.tag_remove("buscado_actual", "1.0", "end")
        inicio, fin = self._coincidencias[self._actual_busqueda]
        t.tag_add("buscado_actual", inicio, fin)
        t.mark_set("insert", fin)
        # Al seguir escribiendo en la barra se busca desde aquí, no desde donde se abrió.
        t.mark_set("origen_busqueda", inicio)
        t.mark_set("busqueda_actual", inicio)
        t.mark_gravity("busqueda_actual", "left")
        t.see(inicio)
        self.lbl_coincidencias.configure(text=f"{self._actual_busqueda + 1} de {len(self._coincidencias)}")
