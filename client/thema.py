from tkinter import ttk

def apply_theme(root, mode="light"):
    style = ttk.Style(root)
    style.theme_use("clam")

    if mode == "dark":
        style.configure(".", background="#1e1e1e", foreground="#ffffff")
        style.configure("TFrame", background="#1e1e1e")
        style.configure("TLabel", background="#1e1e1e", foreground="#ffffff")