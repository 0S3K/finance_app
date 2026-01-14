import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "http://192.168.0.100:8000"

if not API_URL:
    raise RuntimeError("API_URL não definido")

def _headers(token=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h

def api_login(username: str, password: str) -> str:
    r = requests.post(
        f"{API_URL}/auth/login",
        json={"username": username, "password": password},
        timeout=10,
    )
    if r.status_code != 200:
        raise RuntimeError("Usuário ou senha inválidos")
    return r.json()["access_token"]

def api_me(token: str):
    r = requests.get(
        f"{API_URL}/users/me",
        headers=_headers(token),
        timeout=10,
    )
    if r.status_code != 200:
        raise RuntimeError("Sessão inválida ou expirada")
    return r.json()