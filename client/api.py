# client/api.py
from __future__ import annotations

import os
import requests
from typing import Any, Dict, Optional

# ------------------------------------------------------------
# Config
# ------------------------------------------------------------
# Pode manter fixo ou ler do .env. Se tiver .env, melhor:
# API_URL="https://xxxx.ngrok-free.dev"
API_URL = os.getenv("API_URL", "https://subcylindrical-dalton-noncovetously.ngrok-free.dev").strip()

# normaliza (remove barra final)
API_URL = API_URL.rstrip("/")

# Token em memória (enquanto o app estiver aberto)
SESSION_TOKEN: Optional[str] = None

# requests session para reaproveitar conexões
_HTTP = requests.Session()

# timeouts padrão
TIMEOUT = (5, 20)  # (connect, read)


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------
class ApiError(Exception):
    """Erro padronizado da API."""
    pass


def _auth_headers() -> Dict[str, str]:
    if not SESSION_TOKEN:
        return {}
    return {"Authorization": f"Bearer {SESSION_TOKEN}"}


def _extract_error_message(resp: requests.Response) -> str:
    # tenta ler erro do fastapi: {"detail": "..."}
    try:
        data = resp.json()
        if isinstance(data, dict):
            if "detail" in data:
                return str(data["detail"])
            if "message" in data:
                return str(data["message"])
        return str(data)
    except Exception:
        return resp.text or f"HTTP {resp.status_code}"


def _request(method: str, path: str, *, params: dict | None = None, json: dict | None = None) -> Any:
    """
    Faz request para API e retorna JSON.
    Levanta ApiError com mensagem amigável quando falhar.
    """
    url = f"{API_URL}{path}"  # path deve começar com "/"
    headers = {"Content-Type": "application/json"}
    headers.update(_auth_headers())

    try:
        resp = _HTTP.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            json=json,
            timeout=TIMEOUT,
        )
    except requests.exceptions.ConnectionError:
        raise ApiError("Não foi possível conectar ao servidor (API). Verifique internet e o link do Ngrok.")
    except requests.exceptions.Timeout:
        raise ApiError("Tempo esgotado ao conectar na API (timeout). Tente novamente.")
    except Exception as e:
        raise ApiError(f"Falha inesperada ao chamar API: {e}")

    if 200 <= resp.status_code < 300:
        # pode retornar vazio (204 etc.)
        if resp.status_code == 204 or not resp.content:
            return None
        try:
            return resp.json()
        except Exception:
            return resp.text

    # erros
    msg = _extract_error_message(resp)

    if resp.status_code == 401:
        raise ApiError("Não autenticado ou sessão expirou. Faça login novamente.")
    if resp.status_code == 403:
        raise ApiError("Acesso negado (sem permissão).")
    if resp.status_code == 404:
        raise ApiError(f"Rota não existe no servidor: {path} (404).")
    raise ApiError(f"Erro {resp.status_code}: {msg}")


# ------------------------------------------------------------
# Auth
# ------------------------------------------------------------
def login(username: str, password: str) -> tuple[bool, str]:
    """
    Faz login e salva token na memória.
    Espera retorno padrão: {"access_token": "...", "token_type": "bearer"}
    """
    global SESSION_TOKEN
    try:
        data = _request("POST", "/auth/login", json={"username": username, "password": password})
        token = data.get("access_token")
        if not token:
            return False, "Servidor não retornou access_token."
        SESSION_TOKEN = token
        return True, "Login realizado com sucesso!"
    except ApiError as e:
        return False, str(e)


def me() -> dict:
    """
    Retorna usuário logado.
    Espera rota: GET /users/me
    Retorno sugerido: {"id":1,"username":"...","is_admin":true,"is_active":true}
    """
    return _request("GET", "/users/me")


# Compat com seu código antigo
def get_current_user_data():
    try:
        return me()
    except Exception:
        return None


# ------------------------------------------------------------
# Categories
# ------------------------------------------------------------
def get_categories() -> list[dict]:
    return _request("GET", "/categories")


def create_category(name: str, kind: str) -> dict:
    return _request("POST", "/categories", json={"name": name, "kind": kind})


def update_category(cat_id: int, name: str, kind: str) -> dict:
    return _request("PUT", f"/categories/{cat_id}", json={"name": name, "kind": kind})


def delete_category(cat_id: int) -> None:
    _request("DELETE", f"/categories/{cat_id}")


# ------------------------------------------------------------
# Accounts
# ------------------------------------------------------------
def get_accounts() -> list[dict]:
    return _request("GET", "/accounts")


def create_account(name: str, type_: str) -> dict:
    return _request("POST", "/accounts", json={"name": name, "type": type_})


def update_account(acc_id: int, name: str, type_: str) -> dict:
    return _request("PUT", f"/accounts/{acc_id}", json={"name": name, "type": type_})


def delete_account(acc_id: int) -> None:
    _request("DELETE", f"/accounts/{acc_id}")


# ------------------------------------------------------------
# Transactions
# ------------------------------------------------------------
def get_transactions(filters: dict | None = None) -> list[dict]:
    """
    filters esperados (query params):
      date_from, date_to, t_type, min_cents, max_cents, cat_like, acc_like, note_like, q
    """
    return _request("GET", "/transactions", params=filters or {})


def get_transaction(tx_id: int) -> dict:
    return _request("GET", f"/transactions/{tx_id}")


def create_transaction(t_date: str, t_type: str, amount_cents: int,
                       category_id: int | None, account_id: int | None, note: str | None) -> dict:
    payload = {
        "t_date": t_date,
        "t_type": t_type,
        "amount_cents": int(amount_cents),
        "category_id": category_id,
        "account_id": account_id,
        "note": note,
    }
    return _request("POST", "/transactions", json=payload)


def update_transaction(tx_id: int, t_date: str, t_type: str, amount_cents: int,
                       category_id: int | None, account_id: int | None, note: str | None) -> dict:
    payload = {
        "t_date": t_date,
        "t_type": t_type,
        "amount_cents": int(amount_cents),
        "category_id": category_id,
        "account_id": account_id,
        "note": note,
    }
    return _request("PUT", f"/transactions/{tx_id}", json=payload)


def delete_transaction(tx_id: int) -> None:
    _request("DELETE", f"/transactions/{tx_id}")


# ------------------------------------------------------------
# Reports / Summary
# ------------------------------------------------------------
def get_month_summary(month_yyyy_mm: str) -> dict:
    # rota sugerida: GET /reports/summary?month=YYYY-MM
    return _request("GET", "/reports/summary", params={"month": month_yyyy_mm})


# ------------------------------------------------------------
# Admin - Users
# ------------------------------------------------------------
def admin_list_users() -> list[dict]:
    return _request("GET", "/admin/users")


def admin_create_user(username: str, password: str, is_admin: int) -> dict:
    return _request("POST", "/admin/users", json={"username": username, "password": password, "is_admin": int(is_admin)})


def admin_set_user_active(user_id: int, active: int) -> dict:
    return _request("PATCH", f"/admin/users/{user_id}", json={"is_active": int(active)})


def admin_delete_user(user_id: int) -> None:
    _request("DELETE", f"/admin/users/{user_id}")