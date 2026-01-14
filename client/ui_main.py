# client/ui_main.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from theme import apply_theme
import api  # Nosso arquivo de conexão com o Ngrok

# --- FUNÇÕES UTILITÁRIAS ---
def money_to_cents(text: str) -> int:
    t = (text or "").strip().replace(" ", "")
    if not t: raise ValueError("Valor inválido.")
    if "," in t: t = t.replace(".", "").replace(",", ".")
    try:
        val = float(t)
        return int(round(val * 100))
    except Exception:
        raise ValueError("Valor inválido. Use ex: 12,50")

def cents_to_money(cents: int) -> str:
    return f"{cents/100:.2f}".replace(".", ",")

# --- COMPONENTE FILTER ENTRY (Mantido original) ---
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

    def get(self) -> str: return self.var.get()
    def set(self, value: str): self.var.set(value)
    def focus_set(self): self.entry.focus_set()
    def update_values(self, values: list[str]): self.all_values = list(values)
    def open_all(self):
        items = self.all_values[:]
        if items: self._open_popup(items)

    def _popup_open(self) -> bool: return self._popup is not None and str(self._popup.state()) != "withdrawn"
    def _match(self, typed: str, item: str) -> bool:
        t = (typed or "").strip().lower()
        s = item.lower()
        if not t: return True
        if self.match_mode == "contains": return t in s
        return s.startswith(t)

    def _filtered(self) -> list[str]:
        typed = self.var.get()
        return [x for x in self.all_values if self._match(typed, x)]

    def _select_index(self, idx: int):
        if self._listbox is None: return
        size = self._listbox.size()
        if size <= 0: return
        idx = max(0, min(idx, size - 1))
        self._listbox.selection_clear(0, "end")
        self._listbox.selection_set(idx)
        self._listbox.activate(idx)
        self._listbox.see(idx)

    def _current_index(self) -> int:
        if self._listbox is None: return 0
        sel = self._listbox.curselection()
        return int(sel[0]) if sel else 0

    def _open_popup(self, items: list[str]):
        if self._popup is None:
            self._popup = tk.Toplevel(self)
            self._popup.wm_overrideredirect(True)
            self._popup.attributes("-topmost", True)
            self._listbox = tk.Listbox(self._popup, activestyle="dotbox", height=6)
            self._listbox.pack(fill="both", expand=True)
            self._listbox.bind("<ButtonRelease-1>", lambda e: self._choose_current())
            self._listbox.bind("<Return>", lambda e: self._choose_current())
            self._listbox.bind("<Escape>", lambda e: self._close_popup())
            self._listbox.bind("<Up>", self._listbox_move_up)
            self._listbox.bind("<Down>", self._listbox_move_down)
        
        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height()
        w = self.entry.winfo_width()
        self._popup.geometry(f"{w}x120+{x}+{y}")
        self._listbox.delete(0, "end")
        for it in items[:300]: self._listbox.insert("end", it)
        if items: self._select_index(0)
        self._popup.deiconify()

    def _close_popup(self):
        if self._popup is not None: self._popup.withdraw()

    def _choose_current(self):
        if self._listbox is None: return
        sel = self._listbox.curselection()
        if not sel: return
        value = self._listbox.get(sel[0])
        self.var.set(value)
        self.entry.icursor(tk.END)
        self._close_popup()

    def _listbox_move_up(self, event=None):
        self._select_index(self._current_index() - 1); return "break"
    def _listbox_move_down(self, event=None):
        self._select_index(self._current_index() + 1); return "break"
    def _on_keyrelease(self, event):
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab"): return
        items = self._filtered()
        if items: self._open_popup(items)
        else: self._close_popup()
    def _on_down(self, event=None):
        if self._popup_open(): self._select_index(self._current_index() + 1); return "break"
        items = self._filtered()
        if items: self._open_popup(items)
        return "break"
    def _on_up(self, event=None):
        if self._popup_open(): self._select_index(self._current_index() - 1); return "break"
        return "break"
    def _on_return(self, event=None):
        if self._popup_open(): self._choose_current(); return "break"
        return None
    def _on_escape(self, event=None): self._close_popup(); return "break"
    def _on_focus_out(self, event=None): self.after(150, self._close_popup)


# --- JANELA PRINCIPAL ---
class MainWindow(tk.Tk):
    def __init__(self, username: str):
        super().__init__()
        self.username = username
        
        # ID fictício por enquanto, pois o servidor gerencia isso
        self.user_id = 999 
        self.is_admin = False # Será atualizado via API futuramente

        self.title(f"Controle Financeiro - {username} (Online)")
        self.geometry("1100x650")

        self.theme_mode = "dark"
        apply_theme(self, self.theme_mode)

        self._build_layout()
        
        # Carrega os dados iniciais
        self._refresh_all()

    # ---------- Layout ----------
    def _build_layout(self):
        root = ttk.Frame(self)
        root.pack(fill="both", expand=True)

        self.sidebar = ttk.Frame(root, style="Panel.TFrame", padding=12)
        self.sidebar.pack(side="left", fill="y")

        ttk.Label(self.sidebar, text="Menu", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        ttk.Button(self.sidebar, text="🏠 Home", style="Side.TButton", command=lambda: self._select_tab(0)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="💸 Receitas/Despesas", style="Side.TButton", command=lambda: self._select_tab(1)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="🏷️ Categorias", style="Side.TButton", command=lambda: self._select_tab(2)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="👛 Contas/Carteiras", style="Side.TButton", command=lambda: self._select_tab(3)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="📊 Relatórios", style="Side.TButton", command=lambda: self._select_tab(4)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="⚙️ Configurações", style="Side.TButton", command=lambda: self._select_tab(5)).pack(fill="x", pady=4)

        ttk.Separator(self.sidebar).pack(fill="x", pady=12)

        self.theme_var = tk.BooleanVar(value=(self.theme_mode == "dark"))
        ttk.Checkbutton(self.sidebar, text="Tema Dark", variable=self.theme_var, command=self._toggle_theme).pack(anchor="w")

        ttk.Label(self.sidebar, text=f"Usuário: {self.username}").pack(anchor="w", pady=(10, 0))
        ttk.Label(self.sidebar, text="Conexão: Ngrok/API").pack(anchor="w")

        self.content = ttk.Frame(root, padding=12)
        self.content.pack(side="left", fill="both", expand=True)

        self.nb = ttk.Notebook(self.content)
        self.nb.pack(fill="both", expand=True)

        self.tab_home = ttk.Frame(self.nb)
        self.tab_tx = ttk.Frame(self.nb)
        self.tab_cat = ttk.Frame(self.nb)
        self.tab_acc = ttk.Frame(self.nb)
        self.tab_rep = ttk.Frame(self.nb)
        self.tab_set = ttk.Frame(self.nb)

        self.nb.add(self.tab_home, text="Home")
        self.nb.add(self.tab_tx, text="Transações")
        self.nb.add(self.tab_cat, text="Categorias")
        self.nb.add(self.tab_acc, text="Contas")
        self.nb.add(self.tab_rep, text="Relatórios")
        self.nb.add(self.tab_set, text="Configurações")

        self._build_home()
        self._build_transactions()
        self._build_categories()
        self._build_accounts()
        self._build_reports()
        self._build_settings()

    def _select_tab(self, idx: int):
        self.nb.select(idx)

    def _toggle_theme(self):
        self.theme_mode = "dark" if self.theme_var.get() else "light"
        apply_theme(self, self.theme_mode)

    # ---------- HOME ----------
    def _build_home(self):
        ttk.Label(self.tab_home, text="Visão Geral", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        cards = ttk.Frame(self.tab_home)
        cards.pack(fill="x", pady=10)

        self.lbl_in = ttk.Label(cards, text="Receitas (mês): R$ 0,00")
        self.lbl_out = ttk.Label(cards, text="Despesas (mês): R$ 0,00")
        self.lbl_bal = ttk.Label(cards, text="Saldo (mês): R$ 0,00")

        for w in (self.lbl_in, self.lbl_out, self.lbl_bal):
            w.pack(anchor="w", pady=4)

        ttk.Separator(self.tab_home).pack(fill="x", pady=12)

        quick = ttk.Frame(self.tab_home)
        quick.pack(fill="x")
        ttk.Label(quick, text="Ações rápidas:").grid(row=0, column=0, sticky="w", pady=(0, 8))
        ttk.Button(quick, text="➕ Nova transação", command=self._tx_add).grid(row=1, column=0, padx=(0, 8))
        ttk.Button(quick, text="➕ Nova categoria", command=self._cat_add).grid(row=1, column=1, padx=(0, 8))
        ttk.Button(quick, text="➕ Nova conta", command=self._acc_add).grid(row=1, column=2)

    def _refresh_home(self):
        # TODO: Implementar rota no servidor para buscar totais
        pass

    # ---------- TRANSACTIONS ----------
    def _build_transactions(self):
        top = ttk.Frame(self.tab_tx)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Receitas e Despesas (Transações)", style="Title.TLabel").pack(side="left")

        btns = ttk.Frame(top)
        btns.pack(side="right")
        ttk.Button(btns, text="Adicionar", command=self._tx_add).pack(side="left", padx=4)
        ttk.Button(btns, text="Editar", command=self._tx_edit).pack(side="left", padx=4)
        ttk.Button(btns, text="Excluir", command=self._tx_delete).pack(side="left", padx=4)

        self.tx_tree = ttk.Treeview(
            self.tab_tx,
            columns=("id", "date", "type", "amount", "category", "account", "note"),
            show="headings"
        )
        for c, t, w in [
            ("id", "ID", 60),
            ("date", "Data", 110),
            ("type", "Tipo", 80),
            ("amount", "Valor", 120),
            ("category", "Categoria", 200),
            ("account", "Conta", 160),
            ("note", "Obs.", 300),
        ]:
            self.tx_tree.heading(c, text=t)
            self.tx_tree.column(c, width=w, anchor="center" if c in ("id", "type") else "w")
        self.tx_tree.column("amount", anchor="e")
        self.tx_tree.pack(fill="both", expand=True)

    def _refresh_transactions(self):
        # Limpa visual
        for i in self.tx_tree.get_children():
            self.tx_tree.delete(i)
        
        # TODO: Criar rota api.get_transactions()
        # Por enquanto, fica vazio para não dar erro
        pass

    def _tx_add(self):
        self._tx_dialog("Nova transação")

    def _tx_edit(self):
        messagebox.showinfo("Em breve", "Edição de transação será implementada após criarmos a rota na API.")

    def _tx_delete(self):
        messagebox.showinfo("Em breve", "Exclusão será implementada após criarmos a rota na API.")

    def _tx_dialog(self, title: str, tid=None):
        messagebox.showinfo("Em breve", "Criação de transação será implementada no próximo passo.")
        # O código original do dialog foi omitido para não confundir, 
        # pois ele precisa de Contas e Categorias carregadas da API.

    # ---------- CATEGORIES (FUNCIONANDO COM API) ----------
    def _build_categories(self):
        top = ttk.Frame(self.tab_cat)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Categorias", style="Title.TLabel").pack(side="left")

        btns = ttk.Frame(top)
        btns.pack(side="right")
        ttk.Button(btns, text="Adicionar", command=self._cat_add).pack(side="left", padx=4)
        ttk.Button(btns, text="Editar", command=self._cat_edit).pack(side="left", padx=4)
        ttk.Button(btns, text="Excluir", command=self._cat_delete).pack(side="left", padx=4)

        self.cat_tree = ttk.Treeview(self.tab_cat, columns=("id", "name", "kind"), show="headings")
        self.cat_tree.heading("id", text="ID")
        self.cat_tree.heading("name", text="Nome")
        self.cat_tree.heading("kind", text="Tipo")
        self.cat_tree.column("id", width=60, anchor="center")
        self.cat_tree.column("name", width=380)
        self.cat_tree.column("kind", width=140, anchor="center")
        self.cat_tree.pack(fill="both", expand=True)

    def _refresh_categories(self):
        # Limpa árvore atual
        for i in self.cat_tree.get_children():
            self.cat_tree.delete(i)
        
        # BUSCA DA API
        rows = api.get_categories()
        for r in rows:
            self.cat_tree.insert("", "end", values=(r["id"], r["name"], r["kind"]))

    def _cat_add(self):
        self._cat_dialog("Nova categoria")

    def _cat_edit(self):
        item = self.cat_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma categoria.")
            return
        cid, name, kind = self.cat_tree.item(item, "values")
        self._cat_dialog("Editar categoria", cid=int(cid), name=name, kind=kind)

    def _cat_delete(self):
        messagebox.showinfo("Aviso", "Exclusão ainda não implementada na API.")

    def _cat_dialog(self, title: str, cid=None, name="", kind="EXPENSE"):
        win = tk.Toplevel(self)
        win.title(title)
        win.resizable(False, False)
        frm = ttk.Frame(win, padding=14)
        frm.pack()

        v_name = tk.StringVar(value=name)
        v_kind = tk.StringVar(value=kind)

        ttk.Label(frm, text="Nome:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frm, textvariable=v_name, width=30).grid(row=0, column=1, pady=6)

        ttk.Label(frm, text="Tipo:").grid(row=1, column=0, sticky="w")
        ttk.Combobox(frm, textvariable=v_kind, values=["EXPENSE", "INCOME", "BOTH"], state="readonly", width=27)\
            .grid(row=1, column=1, pady=6)

        def save():
            n = v_name.get().strip()
            k = v_kind.get().strip()
            if not n:
                messagebox.showwarning("Atenção", "Informe o nome.")
                return
            
            # --- SALVANDO VIA API ---
            try:
                if cid is None:
                    # Criar nova
                    success, msg = api.create_category(n, k)
                    if not success:
                        messagebox.showerror("Erro API", msg)
                        return
                else:
                    # Editar
                    messagebox.showinfo("Aviso", "Edição ainda não implementada na API.")
                    return

                win.destroy()
                self._refresh_categories() # Recarrega lista
            except Exception as e:
                messagebox.showerror("Erro Crítico", str(e))

        ttk.Button(frm, text="Salvar", command=save).grid(row=2, column=1, sticky="e", pady=(10, 0))
        win.grab_set()

    # ---------- ACCOUNTS ----------
    def _build_accounts(self):
        top = ttk.Frame(self.tab_acc)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Contas / Carteiras", style="Title.TLabel").pack(side="left")

        btns = ttk.Frame(top)
        btns.pack(side="right")
        ttk.Button(btns, text="Adicionar", command=self._acc_add).pack(side="left", padx=4)
        ttk.Button(btns, text="Editar", command=self._acc_edit).pack(side="left", padx=4)
        ttk.Button(btns, text="Excluir", command=self._acc_delete).pack(side="left", padx=4)

        self.acc_tree = ttk.Treeview(self.tab_acc, columns=("id", "name", "type"), show="headings")
        self.acc_tree.heading("id", text="ID")
        self.acc_tree.heading("name", text="Nome")
        self.acc_tree.heading("type", text="Tipo")
        self.acc_tree.column("id", width=60, anchor="center")
        self.acc_tree.column("name", width=380)
        self.acc_tree.column("type", width=140, anchor="center")
        self.acc_tree.pack(fill="both", expand=True)

    def _refresh_accounts(self):
        for i in self.acc_tree.get_children():
            self.acc_tree.delete(i)
        # TODO: Implementar api.get_accounts()

    def _acc_add(self):
        messagebox.showinfo("Em breve", "Implementaremos Contas no próximo passo.")
    
    def _acc_edit(self):
        pass
    
    def _acc_delete(self):
        pass

    # ---------- REPORTS ----------
    def _build_reports(self):
        ttk.Label(self.tab_rep, text="Relatórios", style="Title.TLabel").pack(anchor="w", pady=(0, 10))
        ttk.Label(self.tab_rep, text="(Em breve: dados virão da API)").pack(anchor="w")

    # ---------- SETTINGS ----------
    def _build_settings(self):
        ttk.Label(self.tab_set, text="Configurações", style="Title.TLabel").pack(anchor="w", pady=(0, 10))
        
        box = ttk.Frame(self.tab_set, padding=12, style="Panel.TFrame")
        box.pack(anchor="nw")
        ttk.Label(box, text="Versão do Cliente: 2.0 (Online)").pack()

    # ---------- REFRESH GERAL ----------
    def _refresh_all(self):
        # Chama os refreshs individuais.
        # Categorias já funciona via API. Os outros estão vazios por enquanto.
        self._refresh_categories()
        self._refresh_accounts()
        self._refresh_transactions()
        self._refresh_home()