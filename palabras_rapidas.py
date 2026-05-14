"""
Palabras Rapidas - Portable clipboard manager
Solo requiere Python 3.x (sin dependencias externas)
Datos guardados en: palabras_data.json (misma carpeta que este script)
"""

import tkinter as tk
from tkinter import messagebox
import json
import os
import sys

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "palabras_data.json")

C = {
    "bg":      "#1e1e1e",
    "bg2":     "#252526",
    "bg3":     "#2d2d30",
    "fg":      "#cccccc",
    "fg2":     "#6a6a6a",
    "accent":  "#0078d4",
    "acc_h":   "#1084d8",
    "green":   "#4ec94e",
    "red":     "#f44747",
    "field":   "#2d2d30",
    "field_h": "#3a3a3d",
    "field_c": "#1a3a1a",
    "btn":     "#3c3c3c",
    "btn_h":   "#505050",
    "border":  "#3e3e42",
}


class PalabrasApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Palabras Rapidas")
        self.geometry("760x560")
        self.minsize(540, 360)
        self.configure(bg=C["bg"])
        self.resizable(True, True)

        self.fields = []
        self.editing = None         # (index, "a"|"b")
        self._on_top = False

        self._load()
        self._build_ui()
        self._render()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Control-n>", lambda e: self._add_row())
        self.bind("<Escape>",    lambda e: self._cancel_edit())

    # ── Data ──────────────────────────────────────────────────────────────────

    def _load(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.fields = data.get("fields", [])
            except Exception:
                self.fields = []
        if not self.fields:
            self.fields = [{"a": f"Campo {i+1}", "b": f"Valor {i+1}"} for i in range(6)]

    def _save(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump({"fields": self.fields}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _on_close(self):
        self._save()
        self.destroy()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Title bar
        tb = tk.Frame(self, bg="#007acc", height=38)
        tb.pack(fill="x")
        tb.pack_propagate(False)
        tk.Label(tb, text="  Palabras Rapidas", bg="#007acc", fg="white",
                 font=("Segoe UI", 11, "bold")).pack(side="left", padx=6, pady=8)

        # Toolbar
        bar = tk.Frame(self, bg=C["bg2"], height=46)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        self._lbl_btn(bar, "+ Agregar  (Ctrl+N)", self._add_row, accent=True).pack(
            side="left", padx=(10, 4), pady=9)
        self._lbl_btn(bar, "Borrar ultimo", self._delete_last).pack(
            side="left", padx=4, pady=9)

        self.aot_lbl = self._lbl_btn(bar, "Siempre visible: OFF", self._toggle_aot)
        self.aot_lbl.pack(side="right", padx=10, pady=9)

        # Column headers
        hdr = tk.Frame(self, bg=C["bg"])
        hdr.pack(fill="x", padx=14, pady=(8, 0))
        hdr.columnconfigure(0, weight=1)
        hdr.columnconfigure(3, weight=1)

        tk.Label(hdr, text="COLUMNA A", bg=C["bg"], fg=C["accent"],
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", padx=4)
        tk.Label(hdr, text="COLUMNA B", bg=C["bg"], fg=C["accent"],
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=3, sticky="w", padx=4)

        # Scrollable area
        wrap = tk.Frame(self, bg=C["bg"])
        wrap.pack(fill="both", expand=True, padx=10, pady=6)

        self.canvas = tk.Canvas(wrap, bg=C["bg"], highlightthickness=0, bd=0)
        vsb = tk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)

        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.rows_frame = tk.Frame(self.canvas, bg=C["bg"])
        self._cwin = self.canvas.create_window((0, 0), window=self.rows_frame, anchor="nw")

        self.rows_frame.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(
            self._cwin, width=e.width))
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            int(-1 * (e.delta / 120)), "units"))

        # Status bar
        sb = tk.Frame(self, bg="#007acc", height=22)
        sb.pack(fill="x", side="bottom")
        sb.pack_propagate(False)

        self.status_var = tk.StringVar(value="Listo")
        self.count_var  = tk.StringVar()

        tk.Label(sb, textvariable=self.status_var, bg="#007acc", fg="white",
                 font=("Segoe UI", 9)).pack(side="left", padx=8)
        tk.Label(sb, textvariable=self.count_var,  bg="#007acc", fg="white",
                 font=("Segoe UI", 9)).pack(side="right", padx=8)

    def _lbl_btn(self, parent, text, cmd, accent=False):
        bg    = C["accent"] if accent else C["btn"]
        hover = C["acc_h"]  if accent else C["btn_h"]
        lbl = tk.Label(parent, text=text, bg=bg, fg="white",
                       font=("Segoe UI", 9), padx=12, pady=5, cursor="hand2")
        lbl.bind("<Button-1>", lambda e: cmd())
        lbl.bind("<Enter>",    lambda e: lbl.configure(bg=hover))
        lbl.bind("<Leave>",    lambda e: lbl.configure(bg=bg))
        return lbl

    # ── Render ────────────────────────────────────────────────────────────────

    def _render(self):
        for w in self.rows_frame.winfo_children():
            w.destroy()
        for idx, field in enumerate(self.fields):
            self._make_row(idx, field)
        self.count_var.set(f"{len(self.fields)} filas")
        self.canvas.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _make_row(self, idx, field):
        # Column layout: [field_A][btn_A][gap][field_B][btn_B][del]
        rf = tk.Frame(self.rows_frame, bg=C["bg"])
        rf.pack(fill="x", pady=2, padx=2)
        rf.columnconfigure(0, weight=1)   # field A
        rf.columnconfigure(1, weight=0)   # btn A
        rf.columnconfigure(2, weight=0)   # gap
        rf.columnconfigure(3, weight=1)   # field B
        rf.columnconfigure(4, weight=0)   # btn B
        rf.columnconfigure(5, weight=0)   # delete

        # Gap
        tk.Frame(rf, bg=C["bg"], width=6).grid(row=0, column=2)

        for col_key, col_field, col_btn in [("a", 0, 1), ("b", 3, 4)]:
            val       = field[col_key]
            is_edit   = self.editing == (idx, col_key)
            pad_right = (0, 2) if col_key == "a" else (0, 2)

            if is_edit:
                evar = tk.StringVar(value=val)
                ent  = tk.Entry(
                    rf, textvariable=evar,
                    bg=C["bg3"], fg=C["fg"],
                    insertbackground=C["fg"],
                    font=("Segoe UI", 11),
                    relief="flat",
                    highlightthickness=1,
                    highlightbackground=C["accent"],
                    highlightcolor=C["accent"],
                )
                ent.grid(row=0, column=col_field, sticky="ew", ipady=6, padx=pad_right)
                ent.focus_set()
                ent.icursor(tk.END)

                def _save(e=None, i=idx, k=col_key, v=evar):
                    self.fields[i][k] = v.get()
                    self.editing = None
                    self._save()
                    self._render()
                    self._status("Guardado")

                ent.bind("<Return>", _save)
                ent.bind("<Tab>",    _save)
                ent.bind("<Escape>", lambda e: self._cancel_edit())

                ok = tk.Label(rf, text="OK", bg=C["green"], fg="#111",
                              font=("Segoe UI", 9, "bold"), padx=8, pady=5, cursor="hand2")
                ok.grid(row=0, column=col_btn, padx=(0, 4))
                ok.bind("<Button-1>", _save)

            else:
                disp = val if val else "(vacio)"
                fgc  = C["fg"] if val else C["fg2"]

                lbl = tk.Label(rf, text=disp, bg=C["field"], fg=fgc,
                               font=("Segoe UI", 11), anchor="w", padx=10, pady=6,
                               cursor="hand2")
                lbl.grid(row=0, column=col_field, sticky="ew", ipady=0, padx=pad_right)

                def _copy(e, v=val, w=lbl):
                    if not v:
                        return
                    self.clipboard_clear()
                    self.clipboard_append(v)
                    w.configure(bg=C["field_c"], fg=C["green"])
                    self._status(f'Copiado: "{v}"')
                    self.after(600, lambda: w.configure(bg=C["field"], fg=C["fg"]))

                lbl.bind("<Button-1>", _copy)
                lbl.bind("<Enter>",    lambda e, w=lbl: w.configure(bg=C["field_h"]))
                lbl.bind("<Leave>",    lambda e, w=lbl: w.configure(bg=C["field"]))

                pen = tk.Label(rf, text="✏", bg=C["btn"], fg=C["fg2"],
                               font=("Segoe UI", 11), padx=8, pady=4, cursor="hand2")
                pen.grid(row=0, column=col_btn, padx=(0, 4))

                def _edit(e=None, i=idx, k=col_key):
                    self.editing = (i, k)
                    self._render()

                pen.bind("<Button-1>", _edit)
                pen.bind("<Enter>",    lambda e, w=pen: w.configure(bg=C["btn_h"]))
                pen.bind("<Leave>",    lambda e, w=pen: w.configure(bg=C["btn"]))

        # Delete button
        xbtn = tk.Label(rf, text="✕", bg=C["bg"], fg=C["fg2"],
                        font=("Segoe UI", 10), padx=6, pady=4, cursor="hand2")
        xbtn.grid(row=0, column=5, padx=(2, 0))

        def _del(e=None, i=idx):
            self.fields.pop(i)
            if self.editing and self.editing[0] >= len(self.fields):
                self.editing = None
            self._save()
            self._render()

        xbtn.bind("<Button-1>", _del)
        xbtn.bind("<Enter>",    lambda e, w=xbtn: w.configure(fg=C["red"]))
        xbtn.bind("<Leave>",    lambda e, w=xbtn: w.configure(fg=C["fg2"]))

    # ── Actions ───────────────────────────────────────────────────────────────

    def _add_row(self):
        self.fields.append({"a": "", "b": ""})
        self.editing = (len(self.fields) - 1, "a")
        self._save()
        self._render()
        self.after(80, lambda: self.canvas.yview_moveto(1.0))

    def _delete_last(self):
        if not self.fields:
            return
        if messagebox.askyesno("Confirmar", "Borrar la ultima fila?", parent=self):
            self.fields.pop()
            self.editing = None
            self._save()
            self._render()

    def _cancel_edit(self):
        self.editing = None
        self._render()

    def _toggle_aot(self):
        self._on_top = not self._on_top
        self.wm_attributes("-topmost", self._on_top)
        if self._on_top:
            self.aot_lbl.configure(bg=C["accent"], fg="white", text="Siempre visible: ON ")
            # Re-bind hover to accent tones
            self.aot_lbl.bind("<Enter>", lambda e: self.aot_lbl.configure(bg=C["acc_h"]))
            self.aot_lbl.bind("<Leave>", lambda e: self.aot_lbl.configure(bg=C["accent"]))
        else:
            self.aot_lbl.configure(bg=C["btn"], fg=C["fg2"], text="Siempre visible: OFF")
            self.aot_lbl.bind("<Enter>", lambda e: self.aot_lbl.configure(bg=C["btn_h"]))
            self.aot_lbl.bind("<Leave>", lambda e: self.aot_lbl.configure(bg=C["btn"]))

    def _status(self, msg, timeout=3000):
        self.status_var.set(msg)
        self.after(timeout, lambda: self.status_var.set("Listo"))


if __name__ == "__main__":
    app = PalabrasApp()
    app.mainloop()
