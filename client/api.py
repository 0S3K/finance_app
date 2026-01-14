# client/api.py
import requests

# --- COLOQUE AQUI O SEU LINK DO NGROK ATUAL ---
API_URL = "https://subcylindrical-dalton-noncovetously.ngrok-free.dev/"  # Sem a barra no final!

# Variável para guardar o token na memória enquanto o app está aberto
SESSION_TOKEN = None

def login(username, password):
    """Tenta fazer login na API e salva o token se der certo."""
    global SESSION_TOKEN
    
    try:
        url = f"{API_URL}/auth/login"
        payload = {"username": username, "password": password}
        
        print(f"Tentando conectar em: {url}") # Debug
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            SESSION_TOKEN = data["access_token"]
            return True, "Login realizado com sucesso!"
        else:
            # Tenta ler a mensagem de erro do servidor
            try:
                msg = response.json().get("detail", "Erro desconhecido")
            except:
                msg = f"Erro {response.status_code}"
            return False, msg
            
    except requests.exceptions.ConnectionError:
        return False, "Não foi possível conectar ao servidor. Verifique a internet ou o link do Ngrok."
    except Exception as e:
        return False, str(e)

def get_current_user_data():
    """Busca dados do usuário usando o token salvo."""
    if not SESSION_TOKEN:
        return None
        
    try:
        headers = {"Authorization": f"Bearer {SESSION_TOKEN}"}
        response = requests.get(f"{API_URL}/users/me", headers=headers, timeout=5)
        
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def get_categories():
    """Busca lista de categorias do servidor"""
    if not SESSION_TOKEN: return []
    
    # Passamos o user_id como query param só para facilitar o teste (no real seria via token)
    try:
        response = requests.get(f"{API_URL}/categories/?user_id={SESSION_TOKEN}", timeout=5)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Erro ao buscar categorias: {e}")
    return []

def create_category(name: str, kind: str):
    """Envia nova categoria para o servidor"""
    if not SESSION_TOKEN: return False, "Não autenticado"
    
    try:
        payload = {"name": name, "kind": kind}
        # Novamente, passando user_id na URL para simplificar este passo
        url = f"{API_URL}/categories/?user_id={SESSION_TOKEN}"
        
        response = requests.post(url, json=payload, timeout=5)
        
        if response.status_code == 200:
            return True, "Categoria criada!"
        else:
            return False, response.json().get("detail", "Erro ao salvar")
            
    except Exception as e:
        return False, str(e)

def delete_category(cat_id: int):
    # Deixaremos para depois
    pass