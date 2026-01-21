#ui_main
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from theme import apply_theme
from widgets import FilterEntry
import api

def money_to_cents(text: str) -> int:
    t = (text or "").strip().replace(" ", "")
    if not t:
        raise ValueError("Valor inválido.")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        val = float(t)
        return int(round(val * 100))
    except Exception:
        raise ValueError("Valor inválido. Use ex: 12,50")

def cents_to_money(cents: int) -> str:
    return f"{cents/100:.2f}".replace(".", ",")

class MainWindow(tk.Tk):
    def __init__(self, username: str):
        super().__init__()
        self.username = username

        me = api.me()
        self.user_id = int(me["id"])
        self.is_admin = bool(me.get("is_admin", False))

        self.title(f"FinanceApp Online - {username}")
        self.geometry("1100x650")

        self.theme_mode = "dark"
        apply_theme(self, self.theme_mode)

        self._build_layout()
        self._refresh_all()

    # ---------- Layout ----------
    def _build_layout(self):
        root = ttk.Frame(self)
        root.pack(fill="both", expand=True)

        self.sidebar = ttk.Frame(root, style="Panel.TFrame", padding=12)
        self.sidebar.pack(side="left", fill="y")

        ttk.Label(self.sidebar, text="Menu", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        ttk.Button(self.sidebar, text="🏠 Home", style="Side.TButton", command=lambda: self._select_tab(0)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="💸 Transações", style="Side.TButton", command=lambda: self._select_tab(1)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="🏷️ Categorias", style="Side.TButton", command=lambda: self._select_tab(2)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="👛 Contas", style="Side.TButton", command=lambda: self._select_tab(3)).pack(fill="x", pady=4)
        ttk.Button(self.sidebar, text="⚙️ Configurações", style="Side.TButton", command=lambda: self._select_tab(4)).pack(fill="x", pady=4)

        ttk.Separator(self.sidebar).pack(fill="x", pady=12)

        self.theme_var = tk.BooleanVar(value=(self.theme_mode == "dark"))
        ttk.Checkbutton(self.sidebar, text="Tema Dark", variable=self.theme_var, command=self._toggle_theme).pack(anchor="w")

        ttk.Label(self.sidebar, text=f"Usuário: {self.username}").pack(anchor="w", pady=(10, 0))
        ttk.Label(self.sidebar, text=("Admin" if self.is_admin else "Usuário")).pack(anchor="w")

        self.content = ttk.Frame(root, padding=12)
        self.content.pack(side="left", fill="both", expand=True)

        self.nb = ttk.Notebook(self.content)
        self.nb.pack(fill="both", expand=True)

        self.tab_home = ttk.Frame(self.nb)
        self.tab_tx = ttk.Frame(self.nb)
        self.tab_cat = ttk.Frame(self.nb)
        self.tab_acc = ttk.Frame(self.nb)
        self.tab_set = ttk.Frame(self.nb)

        self.nb.add(self.tab_home, text="Home")
        self.nb.add(self.tab_tx, text="Transações")
        self.nb.add(self.tab_cat, text="Categorias")
        self.nb.add(self.tab_acc, text="Contas")
        self.nb.add(self.tab_set, text="Configurações")

        self._build_home()
        self._build_transactions()
        self._build_categories()
        self._build_accounts()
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
        today = date.today()
        first = today.replace(day=1).isoformat()
        # último dia do mês: vai para o mês seguinte e volta 1 dia
        if today.month == 12:
            next_month = date(today.year + 1, 1, 1)
        else:
            next_month = date(today.year, today.month + 1, 1)
        last = (next_month - __import__("datetime").timedelta(days=1)).isoformat()

        rows = api.get_transactions({"date_from": first, "date_to": last})
        inc = sum(int(r["amount_cents"]) for r in rows if r["t_type"] == "IN")
        out = sum(int(r["amount_cents"]) for r in rows if r["t_type"] == "OUT")
        bal = inc - out

        self.lbl_in.config(text=f"Receitas (mês): R$ {cents_to_money(inc)}")
        self.lbl_out.config(text=f"Despesas (mês): R$ {cents_to_money(out)}")
        self.lbl_bal.config(text=f"Saldo (mês): R$ {cents_to_money(bal)}")


    # ---------- TRANSACTIONS ----------
    def _build_transactions(self):
        top = ttk.Frame(self.tab_tx)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Transações", style="Title.TLabel").pack(side="left")

        btns = ttk.Frame(top)
        btns.pack(side="right")
        ttk.Button(btns, text="Adicionar", command=self._tx_add).pack(side="left", padx=4)
        ttk.Button(btns, text="Editar", command=self._tx_edit).pack(side="left", padx=4)
        ttk.Button(btns, text="Excluir", command=self._tx_delete).pack(side="left", padx=4)

        flt = ttk.Frame(self.tab_tx)
        flt.pack(fill="x", pady=(0, 8))

        self.tx_f_from = tk.StringVar()
        self.tx_f_to = tk.StringVar()
        self.tx_f_type = tk.StringVar()
        self.tx_f_min = tk.StringVar()
        self.tx_f_max = tk.StringVar()
        self.tx_f_cat = tk.StringVar()
        self.tx_f_acc = tk.StringVar()
        self.tx_f_note = tk.StringVar()
        self.tx_f_any = tk.StringVar()

        ttk.Label(flt, text="De:").grid(row=0, column=0, sticky="w")
        ttk.Entry(flt, textvariable=self.tx_f_from, width=12).grid(row=0, column=1, padx=(6, 12))

        ttk.Label(flt, text="Até:").grid(row=0, column=2, sticky="w")
        ttk.Entry(flt, textvariable=self.tx_f_to, width=12).grid(row=0, column=3, padx=(6, 12))

        ttk.Label(flt, text="Tipo:").grid(row=0, column=4, sticky="w")
        ttk.Combobox(flt, textvariable=self.tx_f_type, values=["", "IN", "OUT"], state="readonly", width=6)\
            .grid(row=0, column=5, padx=(6, 12))

        ttk.Label(flt, text="Min (R$):").grid(row=0, column=6, sticky="w")
        ttk.Entry(flt, textvariable=self.tx_f_min, width=10).grid(row=0, column=7, padx=(6, 12))

        ttk.Label(flt, text="Max (R$):").grid(row=0, column=8, sticky="w")
        ttk.Entry(flt, textvariable=self.tx_f_max, width=10).grid(row=0, column=9, padx=(6, 12))

        ttk.Label(flt, text="Categoria:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        cat_row = ttk.Frame(flt)
        cat_row.grid(row=1, column=1, sticky="w", pady=(6, 0), padx=(6, 12))
        self.tx_f_cat_field = FilterEntry(cat_row, values=[], textvariable=self.tx_f_cat, width=19, match_mode="contains")
        self.tx_f_cat_field.pack(side="left")
        ttk.Button(cat_row, text="▼", width=2, padding=1, command=self.tx_f_cat_field.open_all).pack(side="left", padx=(4, 0))

        ttk.Label(flt, text="Conta:").grid(row=1, column=2, sticky="w", pady=(6, 0))
        acc_row = ttk.Frame(flt)
        acc_row.grid(row=1, column=3, sticky="w", pady=(6, 0), padx=(6, 12))
        self.tx_f_acc_field = FilterEntry(acc_row, values=[], textvariable=self.tx_f_acc, width=19, match_mode="contains")
        self.tx_f_acc_field.pack(side="left")
        ttk.Button(acc_row, text="▼", width=2, padding=1, command=self.tx_f_acc_field.open_all).pack(side="left", padx=(4, 0))

        ttk.Label(flt, text="Obs:").grid(row=1, column=4, sticky="w", pady=(6, 0))
        ttk.Entry(flt, textvariable=self.tx_f_note, width=18).grid(row=1, column=5, pady=(6, 0), padx=(6, 12))

        ttk.Label(flt, text="Busca geral:").grid(row=1, column=6, sticky="w", pady=(6, 0))
        ttk.Entry(flt, textvariable=self.tx_f_any, width=18).grid(row=1, column=7, pady=(6, 0), padx=(6, 12))

        ttk.Button(flt, text="Aplicar", command=self._tx_apply_filters).grid(row=1, column=8, pady=(6, 0), padx=(6, 6))
        ttk.Button(flt, text="Limpar", command=self._tx_clear_filters).grid(row=1, column=9, pady=(6, 0))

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

    def _tx_apply_filters(self):
        self._refresh_transactions()

    def _tx_clear_filters(self):
        for v in (self.tx_f_from, self.tx_f_to, self.tx_f_type, self.tx_f_min, self.tx_f_max,
                  self.tx_f_cat, self.tx_f_acc, self.tx_f_note, self.tx_f_any):
            v.set("")
        self._refresh_transactions()

    def _tx_load_filter_lists(self):
        cats = api.get_categories()
        accs = api.get_accounts()
        self.tx_f_cat_field.update_values([c["name"] for c in cats])
        self.tx_f_acc_field.update_values([a["name"] for a in accs])

    def _refresh_transactions(self):
        for i in self.tx_tree.get_children():
            self.tx_tree.delete(i)

        # Monta filtros (passa para API como query params)
        filters = {}
        if self.tx_f_from.get().strip():
            filters["from"] = self.tx_f_from.get().strip()
        if self.tx_f_to.get().strip():
            filters["to"] = self.tx_f_to.get().strip()
        if self.tx_f_type.get().strip() in ("IN", "OUT"):
            filters["type"] = self.tx_f_type.get().strip()
        if self.tx_f_note.get().strip():
            filters["note"] = self.tx_f_note.get().strip()
        if self.tx_f_any.get().strip():
            filters["q"] = self.tx_f_any.get().strip()

        if self.tx_f_min.get().strip():
            try:
                filters["min_cents"] = money_to_cents(self.tx_f_min.get().strip())
            except Exception:
                pass

        if self.tx_f_max.get().strip():
            try:
                filters["max_cents"] = money_to_cents(self.tx_f_max.get().strip())
            except Exception:
                pass

        # categoria/conta por nome (o server pode receber e resolver)
        if self.tx_f_cat.get().strip():
            filters["category"] = self.tx_f_cat.get().strip()
        if self.tx_f_acc.get().strip():
            filters["account"] = self.tx_f_acc.get().strip()

        rows = api.get_transactions(filters)

        for r in rows:
            self.tx_tree.insert("", "end", values=(
                r["id"],
                r["t_date"],
                r["t_type"],
                f"R$ {cents_to_money(int(r['amount_cents']))}",
                r.get("category_name") or "-",
                r.get("account_name") or "-",
                r.get("note") or "",
            ))

    def _tx_add(self):
        self._tx_dialog("Nova transação")

    def _tx_edit(self):
        item = self.tx_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma transação.")
            return
        tx_id = int(self.tx_tree.item(item, "values")[0])
        self._tx_dialog("Editar transação", tx_id=tx_id)

    def _tx_delete(self):
        item = self.tx_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma transação.")
            return
        tx_id = int(self.tx_tree.item(item, "values")[0])
        if not messagebox.askyesno("Confirmar", "Excluir esta transação?"):
            return
        api.delete_transaction(tx_id)
        self._refresh_all()

    def _tx_dialog(self, title: str, tx_id: int | None = None):
        cats = api.get_categories()
        accs = api.get_accounts()

        cat_name_to_id = {c["name"]: int(c["id"]) for c in cats}
        acc_name_to_id = {a["name"]: int(a["id"]) for a in accs}

        # Se for edição, busca a transação atual (via list + filtro id)
        current = None
        if tx_id is not None:
            rows = api.get_transactions({"id": tx_id})
            if rows:
                current = rows[0]

        win = tk.Toplevel(self)
        win.title(title)
        win.resizable(False, False)
        frm = ttk.Frame(win, padding=14)
        frm.pack()

        v_date = tk.StringVar(value=(current["t_date"] if current else date.today().isoformat()))
        v_type = tk.StringVar(value=(current["t_type"] if current else "OUT"))
        v_amount = tk.StringVar(value=(cents_to_money(int(current["amount_cents"])) if current else ""))
        v_note = tk.StringVar(value=(current.get("note", "") if current else ""))

        v_cat = tk.StringVar(value=(current.get("category_name", "") if current else ""))
        v_acc = tk.StringVar(value=(current.get("account_name", "") if current else ""))

        ttk.Label(frm, text="Data (YYYY-MM-DD):").grid(row=0, column=0, sticky="w")
        ttk.Entry(frm, textvariable=v_date, width=22).grid(row=0, column=1, pady=6, sticky="w")

        ttk.Label(frm, text="Tipo:").grid(row=1, column=0, sticky="w")
        ttk.Combobox(frm, textvariable=v_type, values=["IN", "OUT"], state="readonly", width=19)\
            .grid(row=1, column=1, pady=6, sticky="w")

        ttk.Label(frm, text="Valor (ex: 12,50):").grid(row=2, column=0, sticky="w")
        ttk.Entry(frm, textvariable=v_amount, width=22).grid(row=2, column=1, pady=6, sticky="w")

        ttk.Label(frm, text="Categoria:").grid(row=3, column=0, sticky="w")
        cat_row = ttk.Frame(frm)
        cat_row.grid(row=3, column=1, pady=6, sticky="w")
        cat_field = FilterEntry(cat_row, values=[c["name"] for c in cats], textvariable=v_cat, width=19, match_mode="contains")
        cat_field.pack(side="left")
        ttk.Button(cat_row, text="▼", width=2, padding=1, command=cat_field.open_all).pack(side="left", padx=(4, 0))

        ttk.Label(frm, text="Conta:").grid(row=4, column=0, sticky="w")
        acc_row = ttk.Frame(frm)
        acc_row.grid(row=4, column=1, pady=6, sticky="w")
        acc_field = FilterEntry(acc_row, values=[a["name"] for a in accs], textvariable=v_acc, width=19, match_mode="contains")
        acc_field.pack(side="left")
        ttk.Button(acc_row, text="▼", width=2, padding=1, command=acc_field.open_all).pack(side="left", padx=(4, 0))

        ttk.Label(frm, text="Observação:").grid(row=5, column=0, sticky="w")
        ttk.Entry(frm, textvariable=v_note, width=42).grid(row=5, column=1, pady=6, sticky="w")

        def save():
            d = v_date.get().strip()
            typ = v_type.get().strip()
            amt_txt = v_amount.get().strip()

            if len(d) != 10 or d[4] != "-" or d[7] != "-":
                messagebox.showwarning("Atenção", "Data inválida. Use YYYY-MM-DD.")
                return

            try:
                cents = money_to_cents(amt_txt)
                if cents <= 0:
                    raise ValueError("Valor deve ser maior que zero.")
            except Exception as e:
                messagebox.showwarning("Atenção", str(e))
                return

            cat_name = v_cat.get().strip()
            acc_name = v_acc.get().strip()

            cat_id = cat_name_to_id.get(cat_name) if cat_name else None
            acc_id = acc_name_to_id.get(acc_name) if acc_name else None

            if cat_name and cat_id is None:
                messagebox.showwarning("Atenção", "Categoria inválida.")
                return
            if acc_name and acc_id is None:
                messagebox.showwarning("Atenção", "Conta inválida.")
                return

            payload = {
                "t_date": d,
                "t_type": typ,
                "amount_cents": cents,
                "category_id": cat_id,
                "account_id": acc_id,
                "note": (v_note.get().strip() or None),
            }

            try:
                if tx_id is None:
                    api.create_transaction(payload)
                else:
                    api.update_transaction(tx_id, payload)
                win.destroy()
                self._refresh_all()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

        ttk.Button(frm, text="Salvar", command=save).grid(row=6, column=1, sticky="e", pady=(10, 0))
        win.grab_set()
        cat_field.focus_set()

    # ---------- CATEGORIES ----------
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
        for i in self.cat_tree.get_children():
            self.cat_tree.delete(i)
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
        item = self.cat_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma categoria.")
            return
        cid, name, _ = self.cat_tree.item(item, "values")
        if not messagebox.askyesno("Confirmar", f"Excluir categoria '{name}'?"):
            return
        api.delete_category(int(cid))
        self._refresh_all()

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
            try:
                if cid is None:
                    api.create_category(n, k)
                else:
                    api.update_category(int(cid), n, k)
                win.destroy()
                self._refresh_all()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

        ttk.Button(frm, text="Salvar", command=save).grid(row=2, column=1, sticky="e", pady=(10, 0))
        win.grab_set()

    # ---------- ACCOUNTS ----------
    def _build_accounts(self):
        top = ttk.Frame(self.tab_acc)
        top.pack(fill="x", pady=(0, 8))

        ttk.Label(top, text="Contas", style="Title.TLabel").pack(side="left")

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
        rows = api.get_accounts()
        for r in rows:
            self.acc_tree.insert("", "end", values=(r["id"], r["name"], r["type"]))

    def _acc_add(self):
        self._acc_dialog("Nova conta")

    def _acc_edit(self):
        item = self.acc_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma conta.")
            return
        aid, name, typ = self.acc_tree.item(item, "values")
        self._acc_dialog("Editar conta", aid=int(aid), name=name, typ=typ)

    def _acc_delete(self):
        item = self.acc_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma conta.")
            return
        aid, name, _ = self.acc_tree.item(item, "values")
        if not messagebox.askyesno("Confirmar", f"Excluir conta '{name}'?"):
            return
        api.delete_account(int(aid))
        self._refresh_all()

    def _acc_dialog(self, title: str, aid=None, name="", typ="CARTEIRA"):
        win = tk.Toplevel(self)
        win.title(title)
        win.resizable(False, False)
        frm = ttk.Frame(win, padding=14)
        frm.pack()

        v_name = tk.StringVar(value=name)
        v_type = tk.StringVar(value=typ)

        ttk.Label(frm, text="Nome:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frm, textvariable=v_name, width=30).grid(row=0, column=1, pady=6)

        ttk.Label(frm, text="Tipo:").grid(row=1, column=0, sticky="w")
        ttk.Combobox(frm, textvariable=v_type, values=["CARTEIRA", "BANCO", "OUTRO"], state="readonly", width=27)\
            .grid(row=1, column=1, pady=6)

        def save():
            n = v_name.get().strip()
            t = v_type.get().strip()
            if not n:
                messagebox.showwarning("Atenção", "Informe o nome.")
                return
            try:
                if aid is None:
                    api.create_account(n, t)
                else:
                    api.update_account(int(aid), n, t)
                win.destroy()
                self._refresh_all()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

        ttk.Button(frm, text="Salvar", command=save).grid(row=2, column=1, sticky="e", pady=(10, 0))
        win.grab_set()

    # ---------- SETTINGS (ADMIN USERS) ----------
    def _build_settings(self):
        ttk.Label(self.tab_set, text="Configurações", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        box = ttk.Frame(self.tab_set, padding=12, style="Panel.TFrame")
        box.pack(anchor="nw")

        ttk.Label(box, text=f"Logado como: {self.username}").pack(anchor="w")
        ttk.Label(box, text=f"UserID: {self.user_id}").pack(anchor="w")
        ttk.Label(box, text=f"Perfil: {'ADMIN' if self.is_admin else 'USER'}").pack(anchor="w")

        if self.is_admin:
            ttk.Separator(self.tab_set).pack(fill="x", pady=16)

            admin_box = ttk.Frame(self.tab_set, padding=12, style="Panel.TFrame")
            admin_box.pack(fill="both", expand=True)

            hdr = ttk.Frame(admin_box)
            hdr.pack(fill="x")
            ttk.Label(hdr, text="Admin - Usuários", font=("Segoe UI", 11, "bold")).pack(side="left")

            ttk.Button(hdr, text="Criar usuário", command=self._admin_create_user).pack(side="right", padx=4)
            ttk.Button(hdr, text="Atualizar", command=self._admin_refresh_users).pack(side="right", padx=4)
            ttk.Button(hdr, text="Excluir", command=self._admin_delete_user).pack(side="right", padx=4)

            self.users_tree = ttk.Treeview(admin_box, columns=("id", "username", "role", "active", "created_at"), show="headings")
            for c, t, w in [
                ("id", "ID", 60),
                ("username", "Usuário", 200),
                ("role", "Perfil", 120),
                ("active", "Ativo", 80),
                ("created_at", "Criado em", 160),
            ]:
                self.users_tree.heading(c, text=t)
                self.users_tree.column(c, width=w, anchor="center" if c in ("id","role","active","created_at") else "w")

            self.users_tree.pack(fill="both", expand=True, pady=(10, 10))

            btn_row = ttk.Frame(admin_box)
            btn_row.pack(fill="x")
            ttk.Button(btn_row, text="Ativar", command=lambda: self._admin_set_user_active(1)).pack(side="left", padx=4)
            ttk.Button(btn_row, text="Desativar", command=lambda: self._admin_set_user_active(0)).pack(side="left", padx=4)

            self._admin_refresh_users()

    def _admin_refresh_users(self):
        for i in self.users_tree.get_children():
            self.users_tree.delete(i)

        rows = api.admin_list_users()
        for r in rows:
            role = "ADMIN" if int(r.get("is_admin", 0)) == 1 else "USER"
            active = "SIM" if int(r.get("is_active", 1)) == 1 else "NÃO"
            self.users_tree.insert("", "end", values=(r["id"], r["username"], role, active, r.get("created_at","")))

    def _admin_set_user_active(self, active: int):
        item = self.users_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione um usuário.")
            return
        uid = int(self.users_tree.item(item, "values")[0])

        if uid == self.user_id:
            messagebox.showwarning("Atenção", "Você não pode desativar seu próprio usuário.")
            return

        api.admin_set_user_active(uid, active)
        self._admin_refresh_users()

    def _admin_delete_user(self):
        item = self.users_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione um usuário.")
            return
        uid, uname = self.users_tree.item(item, "values")[0], self.users_tree.item(item, "values")[1]
        uid = int(uid)

        if uid == self.user_id:
            messagebox.showwarning("Atenção", "Você não pode excluir seu próprio usuário.")
            return

        if not messagebox.askyesno("Confirmar", f"Excluir o usuário '{uname}'?"):
            return

        api.admin_delete_user(uid)
        self._admin_refresh_users()

    def _admin_create_user(self):
        win = tk.Toplevel(self)
        win.title("Criar usuário")
        win.resizable(False, False)
        frm = ttk.Frame(win, padding=14)
        frm.pack()

        v_user = tk.StringVar()
        v_pass = tk.StringVar()
        v_admin = tk.BooleanVar(value=False)

        ttk.Label(frm, text="Usuário:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frm, textvariable=v_user, width=28).grid(row=0, column=1, pady=6)

        ttk.Label(frm, text="Senha:").grid(row=1, column=0, sticky="w")
        ttk.Entry(frm, textvariable=v_pass, show="*", width=28).grid(row=1, column=1, pady=6)

        ttk.Checkbutton(frm, text="Tornar admin", variable=v_admin).grid(row=2, column=1, sticky="w")

        def save():
            u = v_user.get().strip()
            p = v_pass.get()
            if not u or not p:
                messagebox.showwarning("Atenção", "Informe usuário e senha.")
                return
            api.admin_create_user(u, p, is_admin=1 if v_admin.get() else 0)
            win.destroy()
            self._admin_refresh_users()

        ttk.Button(frm, text="Criar", command=save).grid(row=3, column=1, sticky="e", pady=(10, 0))
        win.grab_set()

    # ---------- Refresh ----------
    def _refresh_all(self):
        self._refresh_categories()
        self._refresh_accounts()

        # atualiza listas dos filtros de transação
        if hasattr(self, "tx_f_cat_field"):
            self._tx_load_filter_lists()

        self._refresh_transactions()
        try:
            self._refresh_home()
        except Exception:
            # se o server não suportar filtro "month" ainda, não trava o app
            pass