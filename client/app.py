from ui_login import LoginWindow
from ui_main import MainWindow

def open_main(username: str, token: str):
    app = MainWindow(username=username, token=token)
    app.mainloop()

def main():
    login = LoginWindow(on_success=open_main)
    login.mainloop()

if __name__ == "__main__":
    main()