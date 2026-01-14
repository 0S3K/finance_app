# client/main_client.py
from ui_login import LoginWindow
from ui_main import MainWindow

def start_app():
    def on_login_success(username):
        print(f"Login Ok! Abrindo dashboard para {username}...")
        app = MainWindow(username)
        app.mainloop()

    # Inicia pela tela de login
    login_win = LoginWindow(on_login_success)
    login_win.mainloop()

if __name__ == "__main__":
    start_app()