# finance_server/main.py
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
import uvicorn
from typing import List

# Importando nossos modelos e banco
from database import engine, get_db, Base
import models 

# Cria as tabelas (caso ainda não existam)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Finance Server")

# --- SCHEMAS (Pydantic) ---
# Isso valida os dados que chegam do cliente
class LoginData(BaseModel):
    username: str
    password: str

class CategoryCreate(BaseModel):
    name: str
    kind: str = "EXPENSE"

class CategoryResponse(BaseModel):
    id: int
    name: str
    kind: str
    class Config:
        from_attributes = True # Permite ler direto do SQLAlchemy

# --- ROTAS ---

@app.get("/")
def read_root():
    return {"message": "Servidor Financeiro Online 🚀"}

# --- AUTENTICAÇÃO (Simplificada para Teste) ---
@app.post("/auth/login")
def login(data: LoginData, db: Session = Depends(get_db)):
    # Verifica se usuário existe, se não, CRIA um admin automaticamente para facilitar seu teste
    user = db.query(models.User).filter(models.User.username == data.username).first()
    
    if not user:
        if data.username == "admin" and data.password == "admin123":
            new_user = models.User(username="admin", password_hash="123", is_admin=True)
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            return {"access_token": str(new_user.id), "token_type": "bearer"} # Usando ID como token por enquanto
        else:
             raise HTTPException(status_code=400, detail="Usuário não encontrado.")
    
    # Validação de senha tosca (só para teste)
    if user.password_hash == "123" or data.password == "admin123":
        return {"access_token": str(user.id), "token_type": "bearer"}
    
    raise HTTPException(status_code=400, detail="Senha incorreta")

@app.get("/users/me")
def read_users_me(token: str = ""):
    # Num sistema real, decodificaríamos o JWT. Aqui o token é o próprio ID.
    return {"username": "admin", "id": int(token) if token.isdigit() else 1}


# --- ROTAS DE CATEGORIAS ---

@app.get("/categories/", response_model=List[CategoryResponse])
def get_categories(user_id: int = 1, db: Session = Depends(get_db)):
    # Traz as categorias daquele usuário
    return db.query(models.Category).filter(models.Category.user_id == user_id).all()

@app.post("/categories/")
def create_category(cat: CategoryCreate, user_id: int = 1, db: Session = Depends(get_db)):
    # Verifica duplicidade
    existing = db.query(models.Category).filter(
        models.Category.user_id == user_id, 
        models.Category.name == cat.name
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Categoria já existe")

    new_cat = models.Category(user_id=user_id, name=cat.name, kind=cat.kind)
    db.add(new_cat)
    db.commit()
    db.refresh(new_cat)
    return {"message": "Categoria criada!", "id": new_cat.id}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)