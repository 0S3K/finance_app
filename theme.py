# theme.py
from tkinter import ttk

def apply_theme(root, mode: str) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    if mode == "dark":
        bg = "#1e1e1e"
        fg = "#e6e6e6"
        panel = "#252526"
        entry = "#2d2d30"
        accent = "#3a3d41"
        select = "#3f51b5"
    else:
        bg = "#f5f5f5"
        fg = "#111111"
        panel = "#ffffff"
        entry = "#ffffff"
        accent = "#e9e9e9"
        select = "#1976d2"

    root.configure(bg=bg)

    style.configure("TFrame", background=bg)
    style.configure("Panel.TFrame", background=panel)

    style.configure("TLabel", background=bg, foreground=fg)
    style.configure("Title.TLabel", background=bg, foreground=fg, font=("Segoe UI", 14, "bold"))

    style.configure("TButton", padding=8)
    style.configure("Side.TButton", padding=10, anchor="w")

    # Entradas / Combobox com fundo visível
    style.configure("TEntry", fieldbackground=entry, foreground=fg)
    style.configure("TCombobox", fieldbackground=entry, foreground=fg)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", entry), ("!readonly", entry)],
        foreground=[("readonly", fg), ("!readonly", fg)],
    )

    style.configure(
        "Treeview",
        background=panel,
        fieldbackground=panel,
        foreground=fg,
        rowheight=26
    )
    style.map(
        "Treeview",
        background=[("selected", select)],
        foreground=[("selected", "#ffffff")]
    )

    style.configure("TNotebook", background=bg)
    style.configure("TNotebook.Tab", padding=[12, 6], background=accent)
    style.map(
        "TNotebook.Tab",
        background=[("selected", panel)],
        foreground=[("selected", fg)]
    )
