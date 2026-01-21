import hashlib
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError
from passlib.context import CryptContext
from passlib.exc import UnknownHashError

from config import settings

ALGORITHM = "HS256"
SECRET_KEY = settings.JWT_SECRET
ACCESS_EXPIRE_MIN = int(settings.JWT_EXPIRE_MINUTES)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _bcrypt_safe_secret(password: str) -> bytes:
    """
    bcrypt aceita no máximo 72 bytes.
    Se passar disso, usamos SHA-256 (32 bytes) para não quebrar.
    """
    raw = (password or "").encode("utf-8")
    if len(raw) <= 72:
        return raw
    return hashlib.sha256(raw).digest()


def hash_password(password: str) -> str:
    return pwd_context.hash(_bcrypt_safe_secret(password))


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return pwd_context.verify(_bcrypt_safe_secret(password), password_hash)
    except UnknownHashError:
        # caso tenha hash antigo inválido no banco
        return False


def create_access_token(sub: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ACCESS_EXPIRE_MIN)).timestamp()),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError as e:
        raise RuntimeError("invalid token") from e
