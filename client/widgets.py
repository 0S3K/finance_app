import tkinter as tk
from tkinter import ttk

class FilterEntry(ttk.Frame):
    def __init__(self, master, values: list[str], textvariable=None, width: int = 19, match_mode: str = "prefix"):
        super().__init__(master)
        self.all_values = list(values)
        self.match_mode = match_mode
        self.var = textvariable or tk.StringVar()

        self.entry = ttk.Entry(self, textvariable=self.var, width=width)
        self.entry.pack(fill="x")

        self._popup = None
        self._listbox = None

        self.entry.bind("<KeyRelease>", self._on_keyrelease)
        self.entry.bind("<Down>", self._on_down)
        self.entry.bind("<Up>", self._on_up)
        self.entry.bind("<Return>", self._on_return)
        self.entry.bind("<Escape>", self._on_escape)
        self.entry.bind("<FocusOut>", self._on_focus_out)

    def get(self) -> str:
        return self.var.get()

    def set(self, value: str):
        self.var.set(value)

    def focus_set(self):
        self.entry.focus_set()

    def update_values(self, values: list[str]):
        self.all_values = list(values)

    def open_all(self):
        items = self.all_values[:]
        if items:
            self._open_popup(items)
            self._select_index(0)

    def _popup_open(self) -> bool:
        return self._popup is not None and str(self._popup.state()) != "withdrawn"

    def _match(self, typed: str, item: str) -> bool:
        t = (typed or "").strip().lower()
        s = item.lower()
        if not t:
            return True
        if self.match_mode == "contains":
            return t in s
        return s.startswith(t)

    def _filtered(self) -> list[str]:
        typed = self.var.get()
        return [x for x in self.all_values if self._match(typed, x)]

    def _select_index(self, idx: int):
        if self._listbox is None:
            return
        size = self._listbox.size()
        if size <= 0:
            return
        idx = max(0, min(idx, size - 1))
        self._listbox.selection_clear(0, "end")
        self._listbox.selection_set(idx)
        self._listbox.activate(idx)
        self._listbox.see(idx)

    def _current_index(self) -> int:
        if self._listbox is None:
            return 0
        sel = self._listbox.curselection()
        return int(sel[0]) if sel else 0

    def _open_popup(self, items: list[str]):
        if self._popup is None:
            self._popup = tk.Toplevel(self)
            self._popup.wm_overrideredirect(True)
            self._popup.attributes("-topmost", True)
            self._listbox = tk.Listbox(self._popup, activestyle="dotbox", height=7)
            self._listbox.pack(fill="both", expand=True)

            self._listbox.bind("<ButtonRelease-1>", lambda e: self._choose_current())
            self._listbox.bind("<Double-Button-1>", lambda e: self._choose_current())
            self._listbox.bind("<Return>", lambda e: self._choose_current())
            self._listbox.bind("<Escape>", lambda e: self._close_popup())
            self._listbox.bind("<Up>", lambda e: self._select_index(self._current_index() - 1))
            self._listbox.bind("<Down>", lambda e: self._select_index(self._current_index() + 1))

        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height()
        w = self.entry.winfo_width()
        self._popup.geometry(f"{w}x140+{x}+{y}")

        self._listbox.delete(0, "end")
        for it in items[:300]:
            self._listbox.insert("end", it)

        self._popup.deiconify()

    def _close_popup(self):
        if self._popup is not None:
            self._popup.withdraw()

    def _choose_current(self):
        if self._listbox is None:
            return
        sel = self._listbox.curselection()
        if not sel:
            return
        value = self._listbox.get(sel[0])
        self.var.set(value)
        self.entry.icursor(tk.END)
        self._close_popup()

    def _on_keyrelease(self, event):
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab"):
            return
        items = self._filtered()
        if items:
            self._open_popup(items)
            self._select_index(0)
        else:
            self._close_popup()

    def _on_down(self, event=None):
        items = self._filtered()
        if not items:
            self._close_popup()
            return "break"

        if not self._popup_open():
            self._open_popup(items)
            self._select_index(0)
            return "break"

        self._select_index(self._current_index() + 1)
        return "break"

    def _on_up(self, event=None):
        if self._popup_open():
            self._select_index(self._current_index() - 1)
        return "break"

    def _on_return(self, event=None):
        if self._popup_open():
            self._choose_current()
            return "break"
        items = self._filtered()
        if len(items) == 1:
            self.var.set(items[0])
            self.entry.icursor(tk.END)
            return "break"
        return None

    def _on_escape(self, event=None):
        self._close_popup()
        return "break"

    def _on_focus_out(self, event=None):
        self.after(150, self._close_popup)