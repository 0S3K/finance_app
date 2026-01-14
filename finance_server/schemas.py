# finance_server/schemas.py
from pydantic import BaseModel, Field

class LoginIn(BaseModel):
    username: str
    password: str

class LoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    is_admin: bool

class MeOut(BaseModel):
    id: int
    username: str
    is_admin: bool
    is_active: bool

class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=4)

class SettingOut(BaseModel):
    key: str
    value: str

class SettingIn(BaseModel):
    value: str

class AdminUserCreate(BaseModel):
    username: str
    password: str
    is_admin: int = 0

class AdminUserOut(BaseModel):
    id: int
    username: str
    is_admin: int
    is_active: int

class AdminUserPatch(BaseModel):
    is_active: int | None = None