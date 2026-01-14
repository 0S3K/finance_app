# client/ui_login.py
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
import api  # Importamos o nosso novo arquivo de conexão

class LoginWindow(tk.Tk):
    def __init__(self, on_success):
        super().__init__()
        self.title("Login - Controle Financeiro")
        self.resizable(False, False)

        self.on_success = on_success

        frm = ttk.Frame(self, padding=16)
        frm.pack()

        ttk.Label(frm, text="Usuário:").grid(row=0, column=0, sticky="w")
        self.username_var = tk.StringVar()
        ttk.Entry(frm, textvariable=self.username_var, width=28).grid(row=0, column=1, pady=6)

        ttk.Label(frm, text="Senha:").grid(row=1, column=0, sticky="w")
        self.password_var = tk.StringVar()
        ttk.Entry(frm, textvariable=self.password_var, width=28, show="*").grid(row=1, column=1, pady=6)

        ttk.Button(frm, text="Entrar", width=12, command=self._login).grid(row=2, column=1, sticky="e", pady=(10, 0))
        self.bind("<Return>", lambda e: self._login())

        self._center()

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"+{x}+{y}")

    def _login(self):
        u = self.username_var.get().strip()
        p = self.password_var.get()

        if not u or not p:
            messagebox.showwarning("Atenção", "Informe usuário e senha.")
            return

        # --- AQUI ESTÁ A MUDANÇA MÁGICA ---
        # Em vez de chamar o banco local, chamamos a API
        success, message = api.login(u, p)

        if success:
            self.destroy() # Fecha a janela de login
            self.on_success(u) # Abre a janela principal
        else:
            messagebox.showerror("Erro de Login", message)