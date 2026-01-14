# finance_server/deps.py
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database import get_db
from models import User
from security import decode_token

bearer = HTTPBearer(auto_error=False)

def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not creds:
        raise HTTPException(status_code=401, detail="Token ausente")
    try:
        data = decode_token(creds.credentials)
        username = data.get("sub")
        if not username:
            raise ValueError("sub ausente")
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")

    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=401, detail="Usuário inválido")
    if int(user.is_active) != 1:
        raise HTTPException(status_code=403, detail="Usuário desativado")
    return user

def require_admin(user: User = Depends(get_current_user)) -> User:
    if int(user.is_admin) != 1:
        raise HTTPException(status_code=403, detail="Apenas admin")
    return user