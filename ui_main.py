# ui_main.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

# (opcional) gráfico
try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    _HAS_MPL = True
except Exception:
    _HAS_MPL = False

from db import get_conn, get_setting, set_setting
from theme import apply_theme
from auth import change_password, get_user_id, is_user_admin, create_user_as_admin


def money_to_cents(text: str) -> int:
    """
    Aceita:
    - "12,50"
    - "12.50"
    - "1.234,56"
    - "1234,56"
    """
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

def bind_enter_to_invoke(top: tk.Misc, button: ttk.Button):
    """Faz ENTER / KP_ENTER acionar o botão (igual espaço)."""
    top.bind("<Return>", lambda e: button.invoke())
    top.bind("<KP_Enter>", lambda e: button.invoke())

    
class FilterEntry(ttk.Frame):
    """
    Entry com dropdown (Listbox) filtrando enquanto digita.

    Teclas (combobox antigo):
    - ↓ abre / navega
    - ↑ navega
    - ENTER seleciona
    - TAB seleciona (se fizer sentido) e vai para o próximo campo
    - SHIFT+TAB vai para o campo anterior
    - ESC fecha
    """

    def __init__(self, master, values: list[str], textvariable=None,
                 width: int = 19, match_mode: str = "prefix"):
        super().__init__(master)

        self.all_values = list(values)
        self.match_mode = match_mode  # "prefix" ou "contains"
        self.var = textvariable or tk.StringVar()

        self.entry = ttk.Entry(self, textvariable=self.var, width=width)
        self.entry.pack(fill="x")

        self._popup = None
        self._listbox = None

        # filtrar enquanto digita
        self.entry.bind("<KeyRelease>", self._on_keyrelease)

        # navegação
        self.entry.bind("<Down>", self._on_down)
        self.entry.bind("<Up>", self._on_up)
        self.entry.bind("<Return>", self._on_return)
        self.entry.bind("<Escape>", self._on_escape)

        # TAB / SHIFT+TAB: agora funciona e troca foco corretamente
        self.entry.bind("<Tab>", self._on_tab)
        self.entry.bind("<Shift-Tab>", self._on_shift_tab)

        self.entry.bind("<FocusOut>", self._on_focus_out)

    # ---------- API ----------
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

    # ---------- helpers ----------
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

    def _current_index(self) -> int:
        if self._listbox is None:
            return 0
        sel = self._listbox.curselection()
        return int(sel[0]) if sel else 0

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

    def _focus_next(self):
        nxt = self.entry.tk_focusNext()
        if nxt:
            nxt.focus_set()

    def _focus_prev(self):
        prv = self.entry.tk_focusPrev()
        if prv:
            prv.focus_set()

    def _open_popup(self, items: list[str]):
        if self._popup is None:
            self._popup = tk.Toplevel(self)
            self._popup.wm_overrideredirect(True)
            self._popup.attributes("-topmost", True)

            self._listbox = tk.Listbox(self._popup, activestyle="dotbox", height=6)
            self._listbox.pack(fill="both", expand=True)

            # mouse
            self._listbox.bind("<ButtonRelease-1>", lambda e: self._choose_current())
            self._listbox.bind("<Double-Button-1>", lambda e: self._choose_current())

            # teclado na lista (se o foco cair nela)
            self._listbox.bind("<Up>", lambda e: self._on_up())
            self._listbox.bind("<Down>", lambda e: self._on_down())
            self._listbox.bind("<Return>", lambda e: self._on_return())
            self._listbox.bind("<Escape>", lambda e: self._on_escape())
            self._listbox.bind("<Tab>", lambda e: self._on_tab())
            self._listbox.bind("<Shift-Tab>", lambda e: self._on_shift_tab())

        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height()
        w = self.entry.winfo_width()
        self._popup.geometry(f"{w}x120+{x}+{y}")

        self._listbox.delete(0, "end")
        for it in items[:300]:
            self._listbox.insert("end", it)

        self._popup.deiconify()

    def _close_popup(self):
        if self._popup is not None:
            self._popup.withdraw()

    # ---------- handlers ----------
    def _on_keyrelease(self, event):
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab",
                            "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R"):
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

    def _on_tab(self, event=None):
        """
        TAB agora:
        - se popup aberto: escolhe o item atual e vai pro próximo campo
        - se 1 resultado: completa e vai pro próximo campo
        - caso contrário: só vai pro próximo campo
        """
        if self._popup_open():
            self._choose_current()
            self._focus_next()
            return "break"

        items = self._filtered()
        if len(items) == 1:
            self.var.set(items[0])
            self.entry.icursor(tk.END)

        self._close_popup()
        self._focus_next()
        return "break"

    def _on_shift_tab(self, event=None):
        # volta para o campo anterior (comportamento padrão)
        self._close_popup()
        self._focus_prev()
        return "break"

    def _on_escape(self, event=None):
        self._close_popup()
        return "break"

    def _on_focus_out(self, event=None):
        self.after(150, self._close_popup)


class MainWindow(tk.Tk):
    def __init__(self, username: str):
        super().__init__()
        self.username = username
        self.user_id = get_user_id(username)
        if not self.user_id:
            raise RuntimeError("Usuário inválido (não encontrado).")

        self.is_admin = is_user_admin(self.user_id)

        self.title("Controle Financeiro")
        self.geometry("1100x650")

        self.theme_mode = get_setting(self.user_id, "theme", "dark")
        apply_theme(self, self.theme_mode)

        self._build_layout()
        self._ensure_seed_data()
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
        ttk.Label(self.sidebar, text=("Admin" if self.is_admin else "Usuário")).pack(anchor="w")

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
        set_setting(self.user_id, "theme", self.theme_mode)
        apply_theme(self, self.theme_mode)

    # ---------- Seed ----------
    def _ensure_seed_data(self):
        with get_conn() as conn:
            acc = conn.execute("SELECT COUNT(*) AS n FROM accounts WHERE user_id=?", (self.user_id,)).fetchone()["n"]
            cat = conn.execute("SELECT COUNT(*) AS n FROM categories WHERE user_id=?", (self.user_id,)).fetchone()["n"]
            if acc == 0:
                conn.execute(
                    "INSERT INTO accounts(user_id, name, type) VALUES(?,?,?)",
                    (self.user_id, "Carteira", "CARTEIRA")
                )
            if cat == 0:
                conn.execute(
                    "INSERT INTO categories(user_id, name, kind) VALUES(?,?,?)",
                    (self.user_id, "Alimentação", "EXPENSE")
                )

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
        with get_conn() as conn:
            row_in = conn.execute("""
                SELECT COALESCE(SUM(amount_cents),0) AS s
                FROM transactions
                WHERE user_id=? AND t_type='IN'
                  AND strftime('%Y-%m', t_date)=strftime('%Y-%m','now','localtime')
            """, (self.user_id,)).fetchone()

            row_out = conn.execute("""
                SELECT COALESCE(SUM(amount_cents),0) AS s
                FROM transactions
                WHERE user_id=? AND t_type='OUT'
                  AND strftime('%Y-%m', t_date)=strftime('%Y-%m','now','localtime')
            """, (self.user_id,)).fetchone()

        inc = int(row_in["s"])
        out = int(row_out["s"])
        bal = inc - out

        self.lbl_in.config(text=f"Receitas (mês): R$ {cents_to_money(inc)}")
        self.lbl_out.config(text=f"Despesas (mês): R$ {cents_to_money(out)}")
        self.lbl_bal.config(text=f"Saldo (mês): R$ {cents_to_money(bal)}")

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

        # ---- Barra de filtros (transações) ----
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

        ttk.Label(flt, text="De (YYYY-MM-DD):").grid(row=0, column=0, sticky="w")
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

        # segunda linha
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

        # Enter nos filtros aplica
        def _bind_enter_apply(widget: ttk.Entry):
            widget.bind("<Return>", lambda e: self._tx_apply_filters())

        for child in flt.winfo_children():
            if isinstance(child, ttk.Entry):
                _bind_enter_apply(child)

        # ---- Tree ----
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
        with get_conn() as conn:
            cats = conn.execute("SELECT name FROM categories WHERE user_id=? ORDER BY name", (self.user_id,)).fetchall()
            accs = conn.execute("SELECT name FROM accounts WHERE user_id=? ORDER BY name", (self.user_id,)).fetchall()
        self.tx_f_cat_field.update_values([r["name"] for r in cats])
        self.tx_f_acc_field.update_values([r["name"] for r in accs])

    def _refresh_transactions(self):
        for i in self.tx_tree.get_children():
            self.tx_tree.delete(i)

        where = ["t.user_id=?"]
        params = [self.user_id]

        f_from = (self.tx_f_from.get() or "").strip()
        f_to = (self.tx_f_to.get() or "").strip()
        f_type = (self.tx_f_type.get() or "").strip()
        f_cat = (self.tx_f_cat.get() or "").strip()
        f_acc = (self.tx_f_acc.get() or "").strip()
        f_note = (self.tx_f_note.get() or "").strip()
        f_any = (self.tx_f_any.get() or "").strip()

        if f_from:
            where.append("t.t_date >= ?")
            params.append(f_from)
        if f_to:
            where.append("t.t_date <= ?")
            params.append(f_to)

        if f_type in ("IN", "OUT"):
            where.append("t.t_type = ?")
            params.append(f_type)

        def _parse_money_to_cents(s: str):
            s = (s or "").strip()
            if not s:
                return None
            return money_to_cents(s)

        mn = mx = None
        try:
            mn = _parse_money_to_cents(self.tx_f_min.get())
        except Exception:
            mn = None
        try:
            mx = _parse_money_to_cents(self.tx_f_max.get())
        except Exception:
            mx = None

        if mn is not None:
            where.append("t.amount_cents >= ?")
            params.append(mn)
        if mx is not None:
            where.append("t.amount_cents <= ?")
            params.append(mx)

        if f_cat:
            where.append("LOWER(COALESCE(c.name,'')) LIKE ?")
            params.append(f"%{f_cat.lower()}%")
        if f_acc:
            where.append("LOWER(COALESCE(a.name,'')) LIKE ?")
            params.append(f"%{f_acc.lower()}%")

        if f_note:
            where.append("LOWER(COALESCE(t.note,'')) LIKE ?")
            params.append(f"%{f_note.lower()}%")

        if f_any:
            fa = f_any.lower()
            where.append("""
                (
                  LOWER(COALESCE(t.t_date,'')) LIKE ?
                  OR LOWER(COALESCE(t.t_type,'')) LIKE ?
                  OR CAST(t.amount_cents AS TEXT) LIKE ?
                  OR LOWER(COALESCE(c.name,'')) LIKE ?
                  OR LOWER(COALESCE(a.name,'')) LIKE ?
                  OR LOWER(COALESCE(t.note,'')) LIKE ?
                )
            """)
            params.extend([f"%{fa}%"] * 6)

        sql = f"""
            SELECT
                t.id, t.t_date, t.t_type, t.amount_cents,
                c.name AS category,
                a.name AS account,
                t.note
            FROM transactions t
            LEFT JOIN categories c ON c.id = t.category_id
            LEFT JOIN accounts a ON a.id = t.account_id
            WHERE {" AND ".join(where)}
            ORDER BY t.t_date DESC, t.id DESC
        """

        with get_conn() as conn:
            rows = conn.execute(sql, params).fetchall()

        for r in rows:
            self.tx_tree.insert("", "end", values=(
                r["id"],
                r["t_date"],
                r["t_type"],
                f"R$ {cents_to_money(int(r['amount_cents']))}",
                r["category"] or "-",
                r["account"] or "-",
                (r["note"] or "")
            ))

    def _tx_add(self):
        self._tx_dialog("Nova transação")

    def _tx_edit(self):
        item = self.tx_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma transação.")
            return
        tid = int(self.tx_tree.item(item, "values")[0])

        with get_conn() as conn:
            row = conn.execute("""
                SELECT id, t_date, t_type, amount_cents, category_id, account_id, note
                FROM transactions
                WHERE id=? AND user_id=?
            """, (tid, self.user_id)).fetchone()

        if not row:
            messagebox.showerror("Erro", "Transação não encontrada.")
            return

        self._tx_dialog(
            "Editar transação",
            tid=tid,
            t_date=row["t_date"],
            t_type=row["t_type"],
            amount_cents=int(row["amount_cents"]),
            category_id=row["category_id"],
            account_id=row["account_id"],
            note=row["note"] or ""
        )

    def _tx_delete(self):
        item = self.tx_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione uma transação.")
            return
        tid = int(self.tx_tree.item(item, "values")[0])
        if not messagebox.askyesno("Confirmar", "Excluir esta transação?"):
            return
        with get_conn() as conn:
            conn.execute("DELETE FROM transactions WHERE id=? AND user_id=?", (tid, self.user_id))
        self._refresh_all()

    def _tx_dialog(self, title: str, tid=None, t_date="", t_type="OUT",
                   amount_cents=0, category_id=None, account_id=None, note=""):

        with get_conn() as conn:
            cats = conn.execute(
                "SELECT id, name FROM categories WHERE user_id=? ORDER BY name",
                (self.user_id,)
            ).fetchall()
            accs = conn.execute(
                "SELECT id, name FROM accounts WHERE user_id=? ORDER BY name",
                (self.user_id,)
            ).fetchall()

        cat_all = [r["name"] for r in cats]
        acc_all = [r["name"] for r in accs]

        cat_name_to_id = {r["name"]: int(r["id"]) for r in cats}
        acc_name_to_id = {r["name"]: int(r["id"]) for r in accs}
        cat_id_to_name = {int(r["id"]): r["name"] for r in cats}
        acc_id_to_name = {int(r["id"]): r["name"] for r in accs}

        win = tk.Toplevel(self)
        win.title(title)
        win.resizable(False, False)
        frm = ttk.Frame(win, padding=14)
        frm.pack()

        v_date = tk.StringVar(value=t_date or date.today().isoformat())
        v_type = tk.StringVar(value=t_type)
        v_amount = tk.StringVar(value=cents_to_money(amount_cents) if amount_cents else "")
        v_note = tk.StringVar(value=note)

        v_cat = tk.StringVar(value=cat_id_to_name.get(int(category_id), "") if category_id else "")
        v_acc = tk.StringVar(value=acc_id_to_name.get(int(account_id), "") if account_id else "")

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
        cat_field = FilterEntry(cat_row, values=cat_all, textvariable=v_cat, width=19, match_mode="prefix")
        cat_field.pack(side="left")
        ttk.Button(cat_row, text="▼", width=2, padding=1, command=cat_field.open_all).pack(side="left", padx=(4, 0))

        ttk.Label(frm, text="Conta:").grid(row=4, column=0, sticky="w")
        acc_row = ttk.Frame(frm)
        acc_row.grid(row=4, column=1, pady=6, sticky="w")
        acc_field = FilterEntry(acc_row, values=acc_all, textvariable=v_acc, width=19, match_mode="prefix")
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
                messagebox.showwarning("Atenção", "Categoria inválida. Digite e selecione uma existente.")
                return
            if acc_name and acc_id is None:
                messagebox.showwarning("Atenção", "Conta inválida. Digite e selecione uma existente.")
                return

            note_txt = v_note.get().strip() or None

            try:
                with get_conn() as conn:
                    if tid is None:
                        conn.execute("""
                            INSERT INTO transactions(user_id, t_date, t_type, amount_cents, category_id, account_id, note)
                            VALUES(?,?,?,?,?,?,?)
                        """, (self.user_id, d, typ, cents, cat_id, acc_id, note_txt))
                    else:
                        conn.execute("""
                            UPDATE transactions
                            SET t_date=?, t_type=?, amount_cents=?, category_id=?, account_id=?, note=?
                            WHERE id=? AND user_id=?
                        """, (d, typ, cents, cat_id, acc_id, note_txt, tid, self.user_id))
                win.destroy()
                self._refresh_all()
            except Exception as e:
                messagebox.showerror("Erro", f"Falha ao salvar.\n\n{e}")

        ttk.Button(frm, text="Salvar", command=save).grid(row=6, column=1, sticky="e", pady=(10, 0))
        win.grab_set()
        cat_field.focus_set()

        btn_save = ttk.Button(frm, text="Salvar", command=save)
        btn_save.grid(row=6, column=1, sticky="e", pady=(10, 0))

        bind_enter_to_invoke(win, btn_save)  # ✅ ENTER confirma
        btn_save.focus_set()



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
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT id, name, kind FROM categories WHERE user_id=? ORDER BY name",
                (self.user_id,)
            ).fetchall()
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
        with get_conn() as conn:
            conn.execute("DELETE FROM categories WHERE id=? AND user_id=?", (int(cid), self.user_id))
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
                with get_conn() as conn:
                    if cid is None:
                        conn.execute("INSERT INTO categories(user_id, name, kind) VALUES(?,?,?)", (self.user_id, n, k))
                    else:
                        conn.execute("UPDATE categories SET name=?, kind=? WHERE id=? AND user_id=?", (n, k, cid, self.user_id))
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
        with get_conn() as conn:
            rows = conn.execute("SELECT id, name, type FROM accounts WHERE user_id=? ORDER BY name", (self.user_id,)).fetchall()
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
        with get_conn() as conn:
            conn.execute("DELETE FROM accounts WHERE id=? AND user_id=?", (int(aid), self.user_id))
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
                with get_conn() as conn:
                    if aid is None:
                        conn.execute("INSERT INTO accounts(user_id, name, type) VALUES(?,?,?)", (self.user_id, n, t))
                    else:
                        conn.execute("UPDATE accounts SET name=?, type=? WHERE id=? AND user_id=?", (n, t, aid, self.user_id))
                win.destroy()
                self._refresh_all()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

        ttk.Button(frm, text="Salvar", command=save).grid(row=2, column=1, sticky="e", pady=(10, 0))
        win.grab_set()

    # ---------- REPORTS ----------
    def _build_reports(self):
        ttk.Label(self.tab_rep, text="Relatórios", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        if not _HAS_MPL:
            ttk.Label(
                self.tab_rep,
                text="Para usar gráficos, instale: pip install matplotlib",
            ).pack(anchor="w", pady=10)
            return

        ctrl = ttk.Frame(self.tab_rep)
        ctrl.pack(fill="x", pady=(0, 10))

        self.rep_from = tk.StringVar()
        self.rep_to = tk.StringVar()
        self.rep_type = tk.StringVar()
        self.rep_group = tk.StringVar(value="Mês")
        self.rep_metric = tk.StringVar(value="Soma (R$)")
        self.rep_cat = tk.StringVar()
        self.rep_acc = tk.StringVar()
        self.rep_note = tk.StringVar()

        ttk.Label(ctrl, text="De:").grid(row=0, column=0, sticky="w")
        ttk.Entry(ctrl, textvariable=self.rep_from, width=12).grid(row=0, column=1, padx=(6, 12))

        ttk.Label(ctrl, text="Até:").grid(row=0, column=2, sticky="w")
        ttk.Entry(ctrl, textvariable=self.rep_to, width=12).grid(row=0, column=3, padx=(6, 12))

        ttk.Label(ctrl, text="Tipo:").grid(row=0, column=4, sticky="w")
        ttk.Combobox(ctrl, textvariable=self.rep_type, values=["", "IN", "OUT"], state="readonly", width=6)\
            .grid(row=0, column=5, padx=(6, 12))

        ttk.Label(ctrl, text="Agrupar por:").grid(row=0, column=6, sticky="w")
        ttk.Combobox(ctrl, textvariable=self.rep_group, values=["Mês", "Categoria", "Conta", "Tipo"], state="readonly", width=12)\
            .grid(row=0, column=7, padx=(6, 12))

        ttk.Label(ctrl, text="Métrica:").grid(row=0, column=8, sticky="w")
        ttk.Combobox(ctrl, textvariable=self.rep_metric, values=["Soma (R$)", "Quantidade"], state="readonly", width=12)\
            .grid(row=0, column=9, padx=(6, 12))

        # filtros adicionais (AQUI era o seu problema: agora usa o FilterEntry com TAB/ENTER/SETAS)
        ttk.Label(ctrl, text="Categoria:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        rep_cat_row = ttk.Frame(ctrl)
        rep_cat_row.grid(row=1, column=1, sticky="w", pady=(6, 0), padx=(6, 12))
        self.rep_cat_field = FilterEntry(rep_cat_row, values=[], textvariable=self.rep_cat, width=19, match_mode="contains")
        self.rep_cat_field.pack(side="left")
        ttk.Button(rep_cat_row, text="▼", width=2, padding=1, command=self.rep_cat_field.open_all).pack(side="left", padx=(4, 0))

        ttk.Label(ctrl, text="Conta:").grid(row=1, column=2, sticky="w", pady=(6, 0))
        rep_acc_row = ttk.Frame(ctrl)
        rep_acc_row.grid(row=1, column=3, sticky="w", pady=(6, 0), padx=(6, 12))
        self.rep_acc_field = FilterEntry(rep_acc_row, values=[], textvariable=self.rep_acc, width=19, match_mode="contains")
        self.rep_acc_field.pack(side="left")
        ttk.Button(rep_acc_row, text="▼", width=2, padding=1, command=self.rep_acc_field.open_all).pack(side="left", padx=(4, 0))

        ttk.Label(ctrl, text="Obs:").grid(row=1, column=4, sticky="w", pady=(6, 0))
        ttk.Entry(ctrl, textvariable=self.rep_note, width=18).grid(row=1, column=5, pady=(6, 0), padx=(6, 12))

        ttk.Button(ctrl, text="Gerar gráfico", command=self._rep_draw).grid(row=1, column=7, pady=(6, 0))
        ttk.Button(ctrl, text="Limpar", command=self._rep_clear).grid(row=1, column=8, pady=(6, 0))

        # área do gráfico
        self.rep_fig = Figure(figsize=(8, 4), dpi=100)
        self.rep_ax = self.rep_fig.add_subplot(111)
        self.rep_canvas = FigureCanvasTkAgg(self.rep_fig, master=self.tab_rep)
        self.rep_canvas.get_tk_widget().pack(fill="both", expand=True)

        self._rep_load_filter_lists()
        self._rep_draw()
        self.tab_rep.bind_all("<Escape>", lambda e: self._rep_clear())
        self.tab_tx.bind_all("<Escape>", lambda e: self._tx_clear_filters())





    def _rep_load_filter_lists(self):
        if not _HAS_MPL:
            return
        with get_conn() as conn:
            cats = conn.execute("SELECT name FROM categories WHERE user_id=? ORDER BY name", (self.user_id,)).fetchall()
            accs = conn.execute("SELECT name FROM accounts WHERE user_id=? ORDER BY name", (self.user_id,)).fetchall()
        self.rep_cat_field.update_values([r["name"] for r in cats])
        self.rep_acc_field.update_values([r["name"] for r in accs])

    def _rep_clear(self):
        if not _HAS_MPL:
            return

        for v in (
            self.rep_from,
            self.rep_to,
            self.rep_type,
            self.rep_cat,
            self.rep_acc,
            self.rep_note,
        ):
            v.set("")

        self.rep_group.set("Mês")
        self.rep_metric.set("Soma (R$)")

        # força fechamento dos dropdowns
        if hasattr(self, "rep_cat_field"):
            self.rep_cat_field._close_popup()
        if hasattr(self, "rep_acc_field"):
            self.rep_acc_field._close_popup()

        self._rep_draw()


    def _rep_draw(self):
        if not _HAS_MPL:
            return

        self.rep_ax.clear()

        where = ["t.user_id=?"]
        params = [self.user_id]

        f_from = (self.rep_from.get() or "").strip()
        f_to = (self.rep_to.get() or "").strip()
        f_type = (self.rep_type.get() or "").strip()
        f_cat = (self.rep_cat.get() or "").strip()
        f_acc = (self.rep_acc.get() or "").strip()
        f_note = (self.rep_note.get() or "").strip()

        if f_from:
            where.append("t.t_date >= ?")
            params.append(f_from)
        if f_to:
            where.append("t.t_date <= ?")
            params.append(f_to)
        if f_type in ("IN", "OUT"):
            where.append("t.t_type = ?")
            params.append(f_type)
        if f_cat:
            where.append("LOWER(COALESCE(c.name,'')) LIKE ?")
            params.append(f"%{f_cat.lower()}%")
        if f_acc:
            where.append("LOWER(COALESCE(a.name,'')) LIKE ?")
            params.append(f"%{f_acc.lower()}%")
        if f_note:
            where.append("LOWER(COALESCE(t.note,'')) LIKE ?")
            params.append(f"%{f_note.lower()}%")

        group = self.rep_group.get()
        metric = self.rep_metric.get()

        if group == "Mês":
            group_expr = "strftime('%Y-%m', t.t_date)"
            x_label = "Mês"
        elif group == "Categoria":
            group_expr = "COALESCE(c.name,'(sem categoria)')"
            x_label = "Categoria"
        elif group == "Conta":
            group_expr = "COALESCE(a.name,'(sem conta)')"
            x_label = "Conta"
        else:
            group_expr = "t.t_type"
            x_label = "Tipo"

        if metric == "Quantidade":
            val_expr = "COUNT(*)"
            y_label = "Quantidade"
        else:
            val_expr = "COALESCE(SUM(t.amount_cents),0)"
            y_label = "Valor (R$)"

        sql = f"""
            SELECT {group_expr} AS g, {val_expr} AS v
            FROM transactions t
            LEFT JOIN categories c ON c.id = t.category_id
            LEFT JOIN accounts a ON a.id = t.account_id
            WHERE {" AND ".join(where)}
            GROUP BY g
            ORDER BY v DESC
        """

        with get_conn() as conn:
            rows = conn.execute(sql, params).fetchall()

        if not rows:
            self.rep_ax.set_title("Sem dados para o filtro selecionado")
            self.rep_canvas.draw()
            return

        labels = [r["g"] for r in rows]
        values = [int(r["v"]) for r in rows]

        if metric != "Quantidade":
            values = [v / 100.0 for v in values]

        self.rep_ax.bar(labels, values)
        self.rep_ax.set_xlabel(x_label)
        self.rep_ax.set_ylabel(y_label)
        self.rep_ax.set_title(f"{metric} por {x_label}")
        self.rep_ax.tick_params(axis="x", rotation=25)

        self.rep_fig.tight_layout()
        self.rep_canvas.draw()

    # ---------- SETTINGS + ADMIN USERS ----------
    def _build_settings(self):
        ttk.Label(self.tab_set, text="Configurações", style="Title.TLabel").pack(anchor="w", pady=(0, 10))

        box = ttk.Frame(self.tab_set, padding=12, style="Panel.TFrame")
        box.pack(anchor="nw")

        ttk.Label(box, text="Trocar senha", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self.v_cur = tk.StringVar()
        self.v_new = tk.StringVar()
        self.v_new2 = tk.StringVar()

        ttk.Label(box, text="Senha atual:").grid(row=1, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.v_cur, show="*", width=28).grid(row=1, column=1, pady=6)

        ttk.Label(box, text="Nova senha:").grid(row=2, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.v_new, show="*", width=28).grid(row=2, column=1, pady=6)

        ttk.Label(box, text="Confirmar nova:").grid(row=3, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.v_new2, show="*", width=28).grid(row=3, column=1, pady=6)

        ttk.Button(box, text="Alterar senha", command=self._do_change_password).grid(row=4, column=1, sticky="e", pady=(10, 0))

        if self.is_admin:
            ttk.Separator(self.tab_set).pack(fill="x", pady=16)

            admin_box = ttk.Frame(self.tab_set, padding=12, style="Panel.TFrame")
            admin_box.pack(fill="both", expand=True)

            hdr = ttk.Frame(admin_box)
            hdr.pack(fill="x")

            ttk.Label(hdr, text="Admin - Usuários", font=("Segoe UI", 11, "bold")).pack(side="left")
            ttk.Button(hdr, text="Criar usuário", command=self._admin_create_user).pack(side="right", padx=4)
            ttk.Button(hdr, text="Atualizar lista", command=self._admin_refresh_users).pack(side="right", padx=4)

            self.users_tree = ttk.Treeview(admin_box, columns=("id", "username", "role", "active", "created_at"), show="headings")
            self.users_tree.heading("id", text="ID")
            self.users_tree.heading("username", text="Usuário")
            self.users_tree.heading("role", text="Perfil")
            self.users_tree.heading("active", text="Ativo")
            self.users_tree.heading("created_at", text="Criado em")

            self.users_tree.column("id", width=60, anchor="center")
            self.users_tree.column("username", width=200)
            self.users_tree.column("role", width=120, anchor="center")
            self.users_tree.column("active", width=80, anchor="center")
            self.users_tree.column("created_at", width=160, anchor="center")

            self.users_tree.pack(fill="both", expand=True, pady=(10, 10))

            btn_row = ttk.Frame(admin_box)
            btn_row.pack(fill="x")

            ttk.Button(btn_row, text="Ativar", command=lambda: self._admin_set_user_active(1)).pack(side="left", padx=4)
            ttk.Button(btn_row, text="Desativar", command=lambda: self._admin_set_user_active(0)).pack(side="left", padx=4)

            self._admin_refresh_users()

    def _do_change_password(self):
        cur = self.v_cur.get()
        n1 = self.v_new.get()
        n2 = self.v_new2.get()

        if n1 != n2:
            messagebox.showwarning("Atenção", "A confirmação não confere.")
            return

        try:
            ok = change_password(self.username, cur, n1)
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            return

        if ok:
            messagebox.showinfo("OK", "Senha alterada com sucesso!")
            self.v_cur.set("")
            self.v_new.set("")
            self.v_new2.set("")
        else:
            messagebox.showerror("Erro", "Senha atual incorreta.")

    def _admin_refresh_users(self):
        for i in self.users_tree.get_children():
            self.users_tree.delete(i)

        with get_conn() as conn:
            rows = conn.execute("""
                SELECT id, username, is_admin, is_active, created_at
                FROM users
                ORDER BY id ASC
            """).fetchall()

        for r in rows:
            role = "ADMIN" if int(r["is_admin"]) == 1 else "USER"
            active = "SIM" if int(r["is_active"]) == 1 else "NÃO"
            self.users_tree.insert("", "end", values=(r["id"], r["username"], role, active, r["created_at"]))

    def _admin_set_user_active(self, active: int):
        item = self.users_tree.focus()
        if not item:
            messagebox.showwarning("Atenção", "Selecione um usuário.")
            return

        uid, uname, role, active_txt, _ = self.users_tree.item(item, "values")
        uid = int(uid)

        if uid == self.user_id:
            messagebox.showwarning("Atenção", "Você não pode desativar seu próprio usuário logado.")
            return

        if active == 0 and role == "ADMIN":
            with get_conn() as conn:
                row = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_admin=1 AND is_active=1").fetchone()
            if int(row["n"]) <= 1:
                messagebox.showwarning("Atenção", "Não é possível desativar o último admin ativo.")
                return

        with get_conn() as conn:
            conn.execute("UPDATE users SET is_active=? WHERE id=?", (int(active), uid))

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
            try:
                create_user_as_admin(self.user_id, u, p, is_admin=1 if v_admin.get() else 0)
                messagebox.showinfo("OK", "Usuário criado com sucesso!")
                win.destroy()
                self._admin_refresh_users()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

        btn_create = ttk.Button(frm, text="Criar", command=save)
        btn_create.grid(row=3, column=1, sticky="e", pady=(10, 0))

        # ✅ ENTER e KP_ENTER confirmam (igual espaço)
        bind_enter_to_invoke(win, btn_create)

        win.grab_set()
        win.focus_set()

    # ---------- Refresh ----------
    def _refresh_all(self):
        self._refresh_categories()
        self._refresh_accounts()

        if hasattr(self, "tx_f_cat_field"):
            self._tx_load_filter_lists()

        if _HAS_MPL and hasattr(self, "rep_cat_field"):
            self._rep_load_filter_lists()

        self._refresh_transactions()
        self._refresh_home()
