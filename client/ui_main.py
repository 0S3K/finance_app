import tkinter as tk
from tkinter import ttk, messagebox
from app_client import api_me

class MainWindow(tk.Tk):
    def __init__(self, username: str, token: str):
        super().__init__()
        self.username = username
        self.token = token

        self.title("Controle Financeiro")
        self.geometry("900x600")

        self._build()

    def _build(self):
        top = ttk.Frame(self, padding=12)
        top.pack(fill="x")

        ttk.Label(
            top,
            text=f"Bem-vindo, {self.username}",
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left")

        ttk.Button(
            top,
            text="Testar conexão",
            command=self._test_api
        ).pack(side="right")

    def _test_api(self):
        try:
            data = api_me(self.token)
            messagebox.showinfo("API OK", f"Usuário ativo: {data['username']}")
        except Exception as e:
            messagebox.showerror("Erro", str(e))