# finance_server/main.py
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
import uvicorn

# Importa seus modelos e conexão (mantendo o que você já tinha)
from database import engine, get_db, Base
import models 

# --- CRIA AS TABELAS NO BANCO AUTOMATICAMENTE ---
Base.metadata.create_all(bind=engine)
# ------------------------------------------------

app = FastAPI(title="Finance Server")

# --- NOVO: Modelo de dados para o Login ---
# Isso garante que o Python entenda o JSON que o cliente envia
class LoginData(BaseModel):
    username: str
    password: str

# --- ROTAS ---

@app.get("/")
def read_root():
    return {"message": "Servidor Financeiro Online 🚀"}

# --- ROTA QUE ESTAVA FALTANDO (LOGIN) ---
@app.post("/auth/login")
def login(data: LoginData):
    print(f"Tentativa de login recebida: {data.username}") 
    
    # Simulação de verificação (HARDCODED para teste)
    # Depois trocaremos isso por uma consulta no banco de dados real
    if data.username == "admin" and data.password == "admin123":
        return {
            "access_token": "token-falso-123", 
            "token_type": "bearer"
        }
    
    # Se a senha estiver errada:
    raise HTTPException(status_code=400, detail="Usuário ou senha incorretos")

# --- ROTA DE PERFIL (Para testar o token) ---
@app.get("/users/me")
def read_users_me(token: str = ""):
    # Aqui finjimos que validamos o token
    return {
        "id": 1,
        "username": "admin",
        "email": "admin@finance.com",
        "role": "SuperAdmin"
    }

# Rota antiga (pode manter se quiser)
@app.post("/criar_usuario/")
def criar_usuario(username: str):
    return {"status": "Rota antiga ainda existe", "user": username}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)