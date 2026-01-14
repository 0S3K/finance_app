import os
import requests
from dotenv import load_dotenv

# Carrega variáveis de ambiente (se houver)
load_dotenv()

# --- CORREÇÃO 1: Removi o espaço em branco no final da aspas ---
API_URL = "https://subcylindrical-dalton-noncovetously.ngrok-free.dev/"

print("--- PASSO 2: Configurações lidas ---")

if not API_URL:
    raise RuntimeError("API_URL não definido")

def _headers(token=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h

def api_login(username: str, password: str) -> str:
    print(f"Tentando conectar em: {API_URL}/auth/login") # Debug
    r = requests.post(
        f"{API_URL}/auth/login",
        json={"username": username, "password": password},
        timeout=10,
    )
    if r.status_code != 200:
        # Mostra o erro exato que o servidor devolveu
        raise RuntimeError(f"Erro {r.status_code}: {r.text}")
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

# --- AQUI ESTAVA FALTANDO: O BLOCO QUE EXECUTA O TESTE ---
if __name__ == "__main__":
    print("\n--- INICIANDO TESTE DE CONEXÃO ---")
    
    # 1. Pede dados para você digitar no terminal
    user = input("Digite o Usuário: ")
    pwd = input("Digite a Senha: ")
    
    try:
        print("\n1. Tentando fazer Login...")
        token_recebido = api_login(user, pwd)
        print(f"✅ SUCESSO! Token recebido: {token_recebido[:15]}...")
        
        print("\n2. Tentando buscar dados do usuário...")
        dados_user = api_me(token_recebido)
        print(f"✅ SUCESSO! Dados: {dados_user}")
        
        print("\n🚀 O SISTEMA ESTÁ ONLINE E FUNCIONANDO!")
        
    except Exception as e:
        print(f"\n❌ ERRO: {e}")
    
    input("\nPressione Enter para sair...")