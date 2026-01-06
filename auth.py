# auth.py
import os
import binascii
import hashlib
from typing import Optional, Tuple
from db import get_conn

_ITERATIONS = 200_000

def _hash_password(password: str, salt_bytes: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, _ITERATIONS)
    return binascii.hexlify(dk).decode("ascii")

def _create_user_raw(conn, username: str, password: str, is_admin: int, is_active: int = 1) -> None:
    salt = os.urandom(16)
    pwd_hash = _hash_password(password, salt)
    conn.execute(
        "INSERT INTO users(username, password_hash, salt, is_admin, is_active) VALUES(?,?,?,?,?)",
        (username, pwd_hash, binascii.hexlify(salt).decode("ascii"), int(is_admin), int(is_active))
    )

def ensure_default_admin() -> Tuple[str, str]:
    default_user = "admin"
    default_pass = "admin123"

    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, is_admin, is_active FROM users WHERE username=?",
            (default_user,),
        ).fetchone()

        if row is None:
            _create_user_raw(conn, default_user, default_pass, is_admin=1, is_active=1)
        else:
            # garante que admin existente seja admin e ativo
            if int(row["is_admin"]) != 1 or int(row["is_active"]) != 1:
                conn.execute(
                    "UPDATE users SET is_admin=1, is_active=1 WHERE username=?",
                    (default_user,)
                )

    return default_user, default_pass

def validate_login(username: str, password: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT password_hash, salt, is_active FROM users WHERE username=?",
            (username,),
        ).fetchone()

    if not row:
        return False

    # bloqueia login se estiver inativo
    if int(row["is_active"]) != 1:
        return False

    salt = binascii.unhexlify(row["salt"].encode("ascii"))
    return _hash_password(password, salt) == row["password_hash"]

def get_user_id(username: str) -> Optional[int]:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        return int(row["id"]) if row else None

def is_user_admin(user_id: int) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT is_admin FROM users WHERE id=?", (user_id,)).fetchone()
        return bool(row and int(row["is_admin"]) == 1)

def create_user_as_admin(admin_user_id: int, username: str, password: str, is_admin: int = 0) -> None:
    if not is_user_admin(admin_user_id):
        raise PermissionError("Apenas o administrador pode criar usuários.")

    if not username or not password:
        raise ValueError("Usuário e senha são obrigatórios.")
    if len(password) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")

    with get_conn() as conn:
        _create_user_raw(conn, username.strip(), password, is_admin=int(is_admin), is_active=1)

def change_password(username: str, current_password: str, new_password: str) -> bool:
    if not new_password or len(new_password) < 6:
        raise ValueError("A nova senha deve ter pelo menos 6 caracteres.")

    with get_conn() as conn:
        row = conn.execute(
            "SELECT password_hash, salt FROM users WHERE username=?",
            (username,),
        ).fetchone()

        if not row:
            return False

        salt = binascii.unhexlify(row["salt"].encode("ascii"))
        if _hash_password(current_password, salt) != row["password_hash"]:
            return False

        new_salt = os.urandom(16)
        new_hash = _hash_password(new_password, new_salt)
        conn.execute(
            "UPDATE users SET password_hash=?, salt=? WHERE username=?",
            (new_hash, binascii.hexlify(new_salt).decode("ascii"), username)
        )
    return True
