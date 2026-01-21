# client/api.py
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "").strip().rstrip("/")
if not API_URL:
    raise RuntimeError("API_URL não definido no .env do client")

SESSION_TOKEN = None

class ApiError(Exception):
    pass

def _headers():
    h = {"Content-Type": "application/json"}
    if SESSION_TOKEN:
        h["Authorization"] = f"Bearer {SESSION_TOKEN}"
    return h

def _handle(r: requests.Response):
    if 200 <= r.status_code < 300:
        if r.text:
            try:
                return r.json()
            except:
                return r.text
        return None
    try:
        detail = r.json().get("detail", r.text)
    except:
        detail = r.text
    raise ApiError(detail)

# ---------------- AUTH ----------------
def login(username: str, password: str):
    global SESSION_TOKEN
    r = requests.post(f"{API_URL}/auth/login", json={"username": username, "password": password}, timeout=20)
    data = _handle(r)
    SESSION_TOKEN = data["access_token"]
    return True, "OK"

def me():
    r = requests.get(f"{API_URL}/users/me", headers=_headers(), timeout=20)
    return _handle(r)

# ---------------- CATEGORIES ----------------
def get_categories():
    r = requests.get(f"{API_URL}/categories/", headers=_headers(), timeout=20)
    return _handle(r) or []

def create_category(name: str, kind: str):
    r = requests.post(f"{API_URL}/categories/", headers=_headers(), json={"name": name, "kind": kind}, timeout=20)
    _handle(r)
    return True, "OK"

def update_category(cat_id: int, name: str, kind: str):
    r = requests.put(f"{API_URL}/categories/{cat_id}", headers=_headers(), json={"name": name, "kind": kind}, timeout=20)
    _handle(r)
    return True, "OK"

def delete_category(cat_id: int):
    r = requests.delete(f"{API_URL}/categories/{cat_id}", headers=_headers(), timeout=20)
    _handle(r)
    return True, "OK"

# ---------------- ACCOUNTS ----------------
def get_accounts():
    r = requests.get(f"{API_URL}/accounts/", headers=_headers(), timeout=20)
    return _handle(r) or []

def create_account(name: str, type_: str):
    r = requests.post(f"{API_URL}/accounts/", headers=_headers(), json={"name": name, "type": type_}, timeout=20)
    _handle(r)
    return True, "OK"

def update_account(acc_id: int, name: str, type_: str):
    r = requests.put(f"{API_URL}/accounts/{acc_id}", headers=_headers(), json={"name": name, "type": type_}, timeout=20)
    _handle(r)
    return True, "OK"

def delete_account(acc_id: int):
    r = requests.delete(f"{API_URL}/accounts/{acc_id}", headers=_headers(), timeout=20)
    _handle(r)
    return True, "OK"

# ---------------- TRANSACTIONS ----------------
def _normalize_tx_filters(filters: dict | None):
    """
    Aceita o que seu ui_main manda hoje e converte para o padrão do server:
    - from -> date_from
    - to -> date_to
    - type -> t_type
    - mantém: min_cents/max_cents, note, q
    - category/account por nome: resolve para ID chamando categorias/contas
    """
    if not filters:
        return {}

    f = dict(filters)

    if "from" in f and "date_from" not in f:
        f["date_from"] = f.pop("from")
    if "to" in f and "date_to" not in f:
        f["date_to"] = f.pop("to")
    if "type" in f and "t_type" not in f:
        f["t_type"] = f.pop("type")

    # se veio id direto, ok
    if "id" in f:
        # o server que recomendo usa /transactions/{id}, mas se quiser filtrar por query,
        # a gente manda q e resolve do outro lado. Aqui vamos mandar como "tx_id"
        f["tx_id"] = f.pop("id")

    # category/account por nome -> id
    if "category" in f and "category_id" not in f:
        name = str(f.pop("category")).strip()
        if name:
            cats = get_categories()
            found = next((c for c in cats if c["name"] == name), None)
            if found:
                f["category_id"] = int(found["id"])
            else:
                # se não achar, manda um id inválido que retorna vazio
                f["category_id"] = -999999

    if "account" in f and "account_id" not in f:
        name = str(f.pop("account")).strip()
        if name:
            accs = get_accounts()
            found = next((a for a in accs if a["name"] == name), None)
            if found:
                f["account_id"] = int(found["id"])
            else:
                f["account_id"] = -999999

    return f

def get_transactions(filters: dict | None = None):
    params = _normalize_tx_filters(filters)
    r = requests.get(f"{API_URL}/transactions/", headers=_headers(), params=params, timeout=30)
    data = _handle(r) or []

    # compat: seu ui_main usa category_name/account_name,
    # mas o server pode devolver category/account
    for row in data:
        if "category_name" not in row and "category" in row:
            row["category_name"] = row.get("category")
        if "account_name" not in row and "account" in row:
            row["account_name"] = row.get("account")
    return data

def create_transaction(payload: dict):
    r = requests.post(f"{API_URL}/transactions/", headers=_headers(), json=payload, timeout=30)
    _handle(r)
    return True, "OK"

def update_transaction(tx_id: int, payload: dict):
    r = requests.put(f"{API_URL}/transactions/{tx_id}", headers=_headers(), json=payload, timeout=30)
    _handle(r)
    return True, "OK"

def delete_transaction(tx_id: int):
    r = requests.delete(f"{API_URL}/transactions/{tx_id}", headers=_headers(), timeout=30)
    _handle(r)
    return True, "OK"

# ---------------- ADMIN USERS ----------------
def admin_list_users():
    r = requests.get(f"{API_URL}/admin/users", headers=_headers(), timeout=30)
    return _handle(r) or []

def admin_create_user(username: str, password: str, is_admin: int | bool):
    payload = {"username": username, "password": password, "is_admin": bool(is_admin)}
    r = requests.post(f"{API_URL}/admin/users", headers=_headers(), json=payload, timeout=30)
    _handle(r)
    return True, "OK"

def admin_set_user_active(user_id: int, active: int | bool):
    r = requests.patch(
        f"{API_URL}/admin/users/{user_id}/active",
        headers=_headers(),
        params={"active": str(bool(active)).lower()},
        timeout=30
    )
    _handle(r)
    return True, "OK"

def admin_delete_user(user_id: int):
    r = requests.delete(f"{API_URL}/admin/users/{user_id}", headers=_headers(), timeout=30)
    _handle(r)
    return True, "OK"
