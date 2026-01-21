import tkinter as tk
from tkinter import ttk

def apply_theme(root: tk.Misc, mode: str = "dark"):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    dark = (mode == "dark")

    bg = "#1e1e1e" if dark else "#f2f2f2"
    fg = "#ffffff" if dark else "#111111"
    panel = "#2a2a2a" if dark else "#ffffff"

    root.configure(bg=bg)

    style.configure(".", background=bg, foreground=fg, fieldbackground=panel)
    style.configure("TFrame", background=bg)
    style.configure("Panel.TFrame", background=panel)
    style.configure("TLabel", background=bg, foreground=fg)
    style.configure("Title.TLabel", font=("Segoe UI", 12, "bold"))
    style.configure("TButton", padding=6)

    style.configure("Side.TButton", anchor="w")

    style.configure("Treeview", background=panel, fieldbackground=panel, foreground=fg)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))