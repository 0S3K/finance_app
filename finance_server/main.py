# finance_server/main.py
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from config import settings
from models import User, Setting
from schemas import (
    LoginIn, LoginOut, MeOut,
    ChangePasswordIn,
    SettingIn, SettingOut,
    AdminUserCreate, AdminUserOut, AdminUserPatch
)
from security import hash_password, verify_password, create_access_token
from deps import get_current_user, require_admin

app = FastAPI(title="Finance API", version="0.1")

@app.on_event("startup")
def on_startup():
    # cria tabelas
    Base.metadata.create_all(bind=engine)

    # bootstrap admin
    from sqlalchemy.orm import Session as Sess
    db = Sess(bind=engine)
    try:
        admin = db.query(User).filter(User.username == settings.admin_bootstrap_user).first()
        if not admin:
            admin = User(
                username=settings.admin_bootstrap_user,
                password_hash=hash_password(settings.admin_bootstrap_pass),
                is_admin=1,
                is_active=1,
            )
            db.add(admin)
            db.commit()
    finally:
        db.close()

# -------- AUTH --------

@app.post("/auth/login", response_model=LoginOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or int(user.is_active) != 1:
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos")
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos")

    token = create_access_token(sub=user.username, extra={"adm": int(user.is_admin)})
    return LoginOut(access_token=token, username=user.username, is_admin=bool(user.is_admin))

@app.get("/auth/me", response_model=MeOut)
def me(u: User = Depends(get_current_user)):
    return MeOut(id=u.id, username=u.username, is_admin=bool(u.is_admin), is_active=bool(u.is_active))

@app.post("/auth/change-password")
def change_password(payload: ChangePasswordIn, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, u.password_hash):
        raise HTTPException(status_code=400, detail="Senha atual incorreta")

    u.password_hash = hash_password(payload.new_password)
    db.add(u)
    db.commit()
    return {"ok": True}

# -------- SETTINGS (por usuário) --------

@app.get("/settings/{key}", response_model=SettingOut)
def get_setting(key: str, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    row = db.query(Setting).filter(Setting.user_id == u.id, Setting.key == key).first()
    if not row:
        return SettingOut(key=key, value="")
    return SettingOut(key=key, value=row.value)

@app.put("/settings/{key}", response_model=SettingOut)
def set_setting(key: str, payload: SettingIn, db: Session = Depends(get_db), u: User = Depends(get_current_user)):
    row = db.query(Setting).filter(Setting.user_id == u.id, Setting.key == key).first()
    if not row:
        row = Setting(user_id=u.id, key=key, value=payload.value)
    else:
        row.value = payload.value
    db.add(row)
    db.commit()
    return SettingOut(key=key, value=row.value)

# -------- ADMIN USERS --------

@app.get("/admin/users", response_model=list[AdminUserOut])
def admin_users(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    rows = db.query(User).order_by(User.id.asc()).all()
    return [AdminUserOut(id=r.id, username=r.username, is_admin=int(r.is_admin), is_active=int(r.is_active)) for r in rows]

@app.post("/admin/users", status_code=status.HTTP_201_CREATED, response_model=AdminUserOut)
def admin_create_user(payload: AdminUserCreate, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Usuário já existe")

    u = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        is_admin=int(payload.is_admin),
        is_active=1,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return AdminUserOut(id=u.id, username=u.username, is_admin=int(u.is_admin), is_active=int(u.is_active))

@app.patch("/admin/users/{user_id}", response_model=AdminUserOut)
def admin_patch_user(user_id: int, payload: AdminUserPatch, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    if u.id == admin.id and payload.is_active == 0:
        raise HTTPException(status_code=400, detail="Você não pode desativar seu próprio usuário")

    if payload.is_active is not None:
        # não deixar desativar último admin ativo
        if int(u.is_admin) == 1 and int(payload.is_active) == 0:
            n = db.query(User).filter(User.is_admin == 1, User.is_active == 1).count()
            if n <= 1:
                raise HTTPException(status_code=400, detail="Não é possível desativar o último admin ativo")
        u.is_active = int(payload.is_active)

    db.add(u)
    db.commit()
    return AdminUserOut(id=u.id, username=u.username, is_admin=int(u.is_admin), is_active=int(u.is_active))

@app.delete("/admin/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    if u.id == admin.id:
        raise HTTPException(status_code=400, detail="Você não pode excluir seu próprio usuário")

    if int(u.is_admin) == 1:
        n = db.query(User).filter(User.is_admin == 1, User.is_active == 1).count()
        if n <= 1:
            raise HTTPException(status_code=400, detail="Não é possível excluir o último admin ativo")

    db.delete(u)
    db.commit()
    return None

@app.get("/")
def root():
    return {"ok": True, "docs": "/docs"}