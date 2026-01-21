from datetime import date
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from config import settings
from database import engine, Base, get_db, SessionLocal
import models
from security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_token,
)

app = FastAPI(title="Finance Server", version="1.0")
security = HTTPBearer()


# ---------------- STARTUP ----------------
@app.on_event("startup")
def _startup():
    Base.metadata.create_all(bind=engine)

    # cria admin padrão se não existir
    db = SessionLocal()
    try:
        admin = db.query(models.User).filter(models.User.username == settings.ADMIN_USER).first()
        if not admin:
            admin = models.User(
                username=settings.ADMIN_USER,
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                is_admin=True,
                is_active=True,
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            _ensure_seed(db, admin.id)
    finally:
        db.close()


def _ensure_seed(db: Session, user_id: int):
    has_acc = db.query(models.Account).filter(models.Account.user_id == user_id).count()
    has_cat = db.query(models.Category).filter(models.Category.user_id == user_id).count()

    if has_acc == 0:
        db.add(models.Account(user_id=user_id, name="Carteira", type="CARTEIRA"))
    if has_cat == 0:
        db.add(models.Category(user_id=user_id, name="Alimentação", kind="EXPENSE"))

    db.commit()


# ---------------- AUTH HELPERS ----------------
def _get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> models.User:
    token = creds.credentials
    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Sessão inválida ou expirada")

    uid = payload.get("sub")
    if not uid:
        raise HTTPException(status_code=401, detail="Sessão inválida ou expirada")

    user = db.query(models.User).filter(models.User.id == int(uid)).first()
    if not user:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Usuário desativado")
    return user


def _require_admin(user: models.User = Depends(_get_current_user)) -> models.User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Acesso restrito ao administrador")
    return user


# ---------------- SCHEMAS ----------------
class LoginData(BaseModel):
    username: str
    password: str


class MeResponse(BaseModel):
    id: int
    username: str
    is_admin: bool
    is_active: bool


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: str = Field(default="EXPENSE")


class CategoryUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: str = Field(default="EXPENSE")


class CategoryResponse(BaseModel):
    id: int
    name: str
    kind: str

    class Config:
        from_attributes = True


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    type: str = Field(default="CARTEIRA")


class AccountUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    type: str = Field(default="CARTEIRA")


class AccountResponse(BaseModel):
    id: int
    name: str
    type: str

    class Config:
        from_attributes = True


class TransactionCreate(BaseModel):
    t_date: date
    t_type: str  # IN/OUT
    amount_cents: int
    category_id: Optional[int] = None
    account_id: Optional[int] = None
    note: Optional[str] = None


class TransactionUpdate(BaseModel):
    t_date: date
    t_type: str
    amount_cents: int
    category_id: Optional[int] = None
    account_id: Optional[int] = None
    note: Optional[str] = None


class TransactionResponse(BaseModel):
    id: int
    t_date: date
    t_type: str
    amount_cents: int
    category_id: Optional[int]
    account_id: Optional[int]
    note: Optional[str]
    category_name: Optional[str] = None
    account_name: Optional[str] = None

    class Config:
        from_attributes = True


class AdminUserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=3, max_length=200)
    is_admin: bool = False


class AdminUserResponse(BaseModel):
    id: int
    username: str
    is_admin: bool
    is_active: bool
    created_at: str


# ---------------- BASIC ----------------
@app.get("/")
def root():
    return {"message": "Servidor Financeiro Online 🚀"}


# ---------------- AUTH ----------------
@app.post("/auth/login")
def login(data: LoginData, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username).first()

    if not user:
        raise HTTPException(status_code=400, detail="Usuário não encontrado.")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Usuário desativado.")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos.")

    token = create_access_token(str(user.id))
    return {"access_token": token, "token_type": "bearer"}


@app.get("/users/me", response_model=MeResponse)
def users_me(user: models.User = Depends(_get_current_user)):
    return {
        "id": user.id,
        "username": user.username,
        "is_admin": user.is_admin,
        "is_active": user.is_active,
    }


# ---------------- CATEGORIES ----------------
@app.get("/categories/", response_model=List[CategoryResponse])
def list_categories(
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    rows = (
        db.query(models.Category)
        .filter(models.Category.user_id == user.id)
        .order_by(models.Category.name.asc())
        .all()
    )
    return rows


@app.post("/categories/")
def create_category(
    cat: CategoryCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    existing = db.query(models.Category).filter(
        models.Category.user_id == user.id,
        models.Category.name == cat.name,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Categoria já existe")

    row = models.Category(user_id=user.id, name=cat.name, kind=cat.kind)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"message": "OK", "id": row.id}


@app.put("/categories/{cat_id}")
def update_category(
    cat_id: int,
    cat: CategoryUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    row = db.query(models.Category).filter(models.Category.id == cat_id, models.Category.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")

    dup = db.query(models.Category).filter(
        models.Category.user_id == user.id,
        models.Category.name == cat.name,
        models.Category.id != cat_id,
    ).first()
    if dup:
        raise HTTPException(status_code=400, detail="Já existe uma categoria com esse nome")

    row.name = cat.name
    row.kind = cat.kind
    db.commit()
    return {"message": "OK"}


@app.delete("/categories/{cat_id}")
def delete_category(
    cat_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    row = db.query(models.Category).filter(models.Category.id == cat_id, models.Category.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")

    db.delete(row)
    db.commit()
    return {"message": "OK"}


# ---------------- ACCOUNTS ----------------
@app.get("/accounts/", response_model=List[AccountResponse])
def list_accounts(
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    rows = (
        db.query(models.Account)
        .filter(models.Account.user_id == user.id)
        .order_by(models.Account.name.asc())
        .all()
    )
    return rows


@app.post("/accounts/")
def create_account(
    acc: AccountCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    existing = db.query(models.Account).filter(
        models.Account.user_id == user.id,
        models.Account.name == acc.name,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Conta já existe")

    row = models.Account(user_id=user.id, name=acc.name, type=acc.type)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"message": "OK", "id": row.id}


@app.put("/accounts/{acc_id}")
def update_account(
    acc_id: int,
    acc: AccountUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    row = db.query(models.Account).filter(models.Account.id == acc_id, models.Account.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Conta não encontrada")

    dup = db.query(models.Account).filter(
        models.Account.user_id == user.id,
        models.Account.name == acc.name,
        models.Account.id != acc_id,
    ).first()
    if dup:
        raise HTTPException(status_code=400, detail="Já existe uma conta com esse nome")

    row.name = acc.name
    row.type = acc.type
    db.commit()
    return {"message": "OK"}


@app.delete("/accounts/{acc_id}")
def delete_account(
    acc_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    row = db.query(models.Account).filter(models.Account.id == acc_id, models.Account.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Conta não encontrada")

    db.delete(row)
    db.commit()
    return {"message": "OK"}


# ---------------- TRANSACTIONS ----------------
@app.get("/transactions/", response_model=List[TransactionResponse])
def list_transactions(
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),

    tx_id: Optional[int] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    t_type: Optional[str] = Query(default=None),

    min_cents: Optional[int] = Query(default=None),
    max_cents: Optional[int] = Query(default=None),

    category_id: Optional[int] = Query(default=None),
    account_id: Optional[int] = Query(default=None),

    note: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
):
    query = db.query(models.Transaction).filter(models.Transaction.user_id == user.id)

    if tx_id is not None:
        query = query.filter(models.Transaction.id == tx_id)

    if date_from:
        query = query.filter(models.Transaction.t_date >= date.fromisoformat(date_from))
    if date_to:
        query = query.filter(models.Transaction.t_date <= date.fromisoformat(date_to))

    if t_type in ("IN", "OUT"):
        query = query.filter(models.Transaction.t_type == t_type)

    if min_cents is not None:
        query = query.filter(models.Transaction.amount_cents >= int(min_cents))
    if max_cents is not None:
        query = query.filter(models.Transaction.amount_cents <= int(max_cents))

    if category_id is not None:
        query = query.filter(models.Transaction.category_id == int(category_id))
    if account_id is not None:
        query = query.filter(models.Transaction.account_id == int(account_id))

    if note:
        query = query.filter(models.Transaction.note.ilike(f"%{note}%"))

    if q:
        qq = q.strip()
        conds = [
            models.Transaction.note.ilike(f"%{qq}%"),
            models.Transaction.t_type.ilike(f"%{qq}%"),
        ]
        if qq.isdigit():
            conds.append(models.Transaction.amount_cents == int(qq))
        query = query.filter(or_(*conds))

    rows = query.order_by(models.Transaction.t_date.desc(), models.Transaction.id.desc()).all()

    cats = {c.id: c.name for c in db.query(models.Category).filter(models.Category.user_id == user.id).all()}
    accs = {a.id: a.name for a in db.query(models.Account).filter(models.Account.user_id == user.id).all()}

    out: list[dict] = []
    for r in rows:
        out.append({
            "id": r.id,
            "t_date": r.t_date,
            "t_type": r.t_type,
            "amount_cents": r.amount_cents,
            "category_id": r.category_id,
            "account_id": r.account_id,
            "note": r.note,
            "category_name": cats.get(r.category_id) if r.category_id else None,
            "account_name": accs.get(r.account_id) if r.account_id else None,
        })
    return out


@app.post("/transactions/")
def create_transaction(
    tx: TransactionCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    if tx.category_id is not None:
        ok = db.query(models.Category).filter(models.Category.id == tx.category_id, models.Category.user_id == user.id).first()
        if not ok:
            raise HTTPException(status_code=400, detail="Categoria inválida")

    if tx.account_id is not None:
        ok = db.query(models.Account).filter(models.Account.id == tx.account_id, models.Account.user_id == user.id).first()
        if not ok:
            raise HTTPException(status_code=400, detail="Conta inválida")

    row = models.Transaction(
        user_id=user.id,
        t_date=tx.t_date,
        t_type=tx.t_type,
        amount_cents=int(tx.amount_cents),
        category_id=tx.category_id,
        account_id=tx.account_id,
        note=tx.note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"message": "OK", "id": row.id}


@app.put("/transactions/{tx_id}")
def update_transaction(
    tx_id: int,
    tx: TransactionUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    row = db.query(models.Transaction).filter(models.Transaction.id == tx_id, models.Transaction.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Transação não encontrada")

    if tx.category_id is not None:
        ok = db.query(models.Category).filter(models.Category.id == tx.category_id, models.Category.user_id == user.id).first()
        if not ok:
            raise HTTPException(status_code=400, detail="Categoria inválida")

    if tx.account_id is not None:
        ok = db.query(models.Account).filter(models.Account.id == tx.account_id, models.Account.user_id == user.id).first()
        if not ok:
            raise HTTPException(status_code=400, detail="Conta inválida")

    row.t_date = tx.t_date
    row.t_type = tx.t_type
    row.amount_cents = int(tx.amount_cents)
    row.category_id = tx.category_id
    row.account_id = tx.account_id
    row.note = tx.note

    db.commit()
    return {"message": "OK"}


@app.delete("/transactions/{tx_id}")
def delete_transaction(
    tx_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(_get_current_user),
):
    row = db.query(models.Transaction).filter(models.Transaction.id == tx_id, models.Transaction.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Transação não encontrada")

    db.delete(row)
    db.commit()
    return {"message": "OK"}


# ---------------- ADMIN USERS ----------------
@app.get("/admin/users", response_model=List[AdminUserResponse])
def admin_list_users(
    db: Session = Depends(get_db),
    admin: models.User = Depends(_require_admin),
):
    rows = db.query(models.User).order_by(models.User.id.asc()).all()
    return [
        {
            "id": r.id,
            "username": r.username,
            "is_admin": r.is_admin,
            "is_active": r.is_active,
            "created_at": r.created_at.isoformat(timespec="seconds"),
        }
        for r in rows
    ]


@app.post("/admin/users")
def admin_create_user(
    data: AdminUserCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(_require_admin),
):
    exists = db.query(models.User).filter(models.User.username == data.username).first()
    if exists:
        raise HTTPException(status_code=400, detail="Usuário já existe")

    row = models.User(
        username=data.username,
        password_hash=hash_password(data.password),
        is_admin=bool(data.is_admin),
        is_active=True,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    _ensure_seed(db, row.id)

    return {"message": "OK", "id": row.id}


@app.patch("/admin/users/{user_id}/active")
def admin_set_user_active(
    user_id: int,
    active: bool = Query(...),
    db: Session = Depends(get_db),
    admin: models.User = Depends(_require_admin),
):
    if user_id == admin.id and (not active):
        raise HTTPException(status_code=400, detail="Você não pode desativar seu próprio usuário")

    row = db.query(models.User).filter(models.User.id == user_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    if row.is_admin and (not active):
        n_admin = db.query(models.User).filter(models.User.is_admin == True, models.User.is_active == True).count()
        if n_admin <= 1:
            raise HTTPException(status_code=400, detail="Não é possível desativar o último admin ativo")

    row.is_active = bool(active)
    db.commit()
    return {"message": "OK"}


@app.delete("/admin/users/{user_id}")
def admin_delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(_require_admin),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Você não pode excluir seu próprio usuário")

    row = db.query(models.User).filter(models.User.id == user_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    if row.is_admin:
        n_admin = db.query(models.User).filter(models.User.is_admin == True, models.User.is_active == True).count()
        if n_admin <= 1:
            raise HTTPException(status_code=400, detail="Não é possível excluir o último admin ativo")

    db.delete(row)
    db.commit()
    return {"message": "OK"}
