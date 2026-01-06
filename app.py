# app.py
from db import init_db
from auth import ensure_default_admin
from ui_login import LoginWindow
from ui_main import MainWindow

def open_main(username: str):
    app = MainWindow(username)
    app.mainloop()

def main():
    init_db()
    user, pwd = ensure_default_admin()
    print(f"[INFO] Admin padrão (troque depois): {user} / {pwd}")

    login = LoginWindow(on_success=open_main)
    login.mainloop()

if __name__ == "__main__":
    main()
