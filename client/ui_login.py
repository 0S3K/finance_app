#ui_login
import tkinter as tk
from tkinter import ttk, messagebox
import api

class LoginWindow(tk.Tk):
    def __init__(self, on_success):
        super().__init__()
        self.title("Login - FinanceApp (Online)")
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

        ok, msg = api.login(u, p)
        if not ok:
            messagebox.showerror("Erro", msg)
            return

        # valida sessão + bloqueio por usuário desativado
        try:
            me = api.me()
            if int(me.get("is_active", 1)) != 1:
                messagebox.showerror("Bloqueado", "Seu usuário está desativado. Fale com o administrador.")
                return
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            return

        self.destroy()
        self.on_success(u)