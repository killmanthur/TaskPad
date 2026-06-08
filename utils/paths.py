import os
import sys


def _base_dirs() -> list[str]:
    """Pastas candidatas para recursos empacotados (bundle + projeto)."""
    dirs = []
    # PyInstaller extrai os dados de --add-data em sys._MEIPASS
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dirs.append(meipass)
    if getattr(sys, "frozen", False):
        dirs.append(os.path.dirname(sys.executable))
    dirs.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return dirs


def resource_path(*partes) -> str | None:
    """Procura um recurso em todas as pastas candidatas; None se ausente."""
    for base in _base_dirs():
        p = os.path.join(base, *partes)
        if os.path.exists(p):
            return p
    return None


def icon_path() -> str | None:
    """Caminho do ícone .ico da aplicação, ou None se ausente."""
    return resource_path("assets", "icons", "icon256x256.ico")


def aplicar_icone(window) -> None:
    """Aplica o ícone à janela (silencioso se indisponível).

    CTk redefine o ícone ~200ms após criar a janela, então reaplicamos
    com um pequeno atraso para que o nosso prevaleça.
    """
    p = icon_path()
    if not p:
        return

    def _set():
        try:
            window.iconbitmap(p)
        except Exception:
            pass

    _set()
    try:
        window.after(300, _set)
    except Exception:
        pass


def app_data_dir() -> str:
    base = os.environ.get("APPDATA")
    if base:
        pasta = os.path.join(base, "TaskPad")
    else:
        pasta = os.path.expanduser("~/.taskpad")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def db_path() -> str:
    return os.path.join(app_data_dir(), "agenda.db")
