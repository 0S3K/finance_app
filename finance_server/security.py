# finance_server/security.py
from datetime import datetime, timedelta, timezone
from jose import jwt
from passlib.hash import bcrypt
from config import settings

ALGO = "HS256"

def hash_password(password: str) -> str:
    # bcrypt tem limite prático — garanta senha razoável
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Senha muito longa (bcrypt limita 72 bytes).")
    return bcrypt.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.verify(password, password_hash)
    except Exception:
        return False

def create_access_token(sub: str, extra: dict | None = None) -> str:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=int(settings.jwt_expires_minutes))
    payload = {"sub": sub, "iat": int(now.timestamp()), "exp": int(exp.timestamp())}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGO)

def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[ALGO])