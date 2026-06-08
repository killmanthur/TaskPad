"""Tipografia TaskPad — Inter via registro privado (sem instalar no SO).

Estratégia:
1. Na 1ª execução, baixa 4 .otf da Inter v4.0 (rsms/inter no GitHub)
   para `assets/fonts/`.
2. Em Windows, registra com `AddFontResourceExW(..., FR_PRIVATE)` —
   fica disponível apenas para o processo do TaskPad.
3. Se download/registro falhar, cai para `Segoe UI Variable` →
   `Segoe UI` → `SF Pro Display` → `Helvetica Neue`.
"""
import os
import sys
import threading
import urllib.request
from typing import Optional

import customtkinter as ctk


# Estado global após bootstrap
_FAMILY: str = "Segoe UI"
_INTER_OK: bool = False

# rsms/inter v4.0 — InterDisplay para títulos, Inter para corpo
_BASE_URL = "https://github.com/rsms/inter/raw/v4.0/docs/font-files/"
_FONTES = {
    "Inter-Regular.otf":    "Inter-Regular.otf",
    "Inter-Medium.otf":     "Inter-Medium.otf",
    "Inter-SemiBold.otf":   "Inter-SemiBold.otf",
    "Inter-Bold.otf":       "Inter-Bold.otf",
}

# Win32: AddFontResourceExW flags
_FR_PRIVATE = 0x10
_FR_NOT_ENUM = 0x20


def _fonts_dir() -> str:
    # Local persistente e gravável (funciona empacotado com PyInstaller).
    from utils.paths import app_data_dir
    pasta = os.path.join(app_data_dir(), "fonts")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def _baixar_fontes(pasta: str) -> bool:
    """Baixa as 4 OTFs se ainda não existirem. Retorna True se todas presentes."""
    todas_ok = True
    for nome, url_name in _FONTES.items():
        destino = os.path.join(pasta, nome)
        if os.path.exists(destino) and os.path.getsize(destino) > 1000:
            continue
        try:
            req = urllib.request.Request(
                _BASE_URL + url_name,
                headers={"User-Agent": "TaskPad-FontFetcher/1.0"},
            )
            with urllib.request.urlopen(req, timeout=15) as r, open(destino, "wb") as f:
                f.write(r.read())
        except Exception:
            todas_ok = False
    return todas_ok and all(
        os.path.exists(os.path.join(pasta, n)) for n in _FONTES
    )


def _registrar_windows(pasta: str) -> bool:
    """AddFontResourceExW para cada OTF. Retorna True se todas registradas."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        gdi = ctypes.windll.gdi32
        AddFontResourceExW = gdi.AddFontResourceExW
        AddFontResourceExW.argtypes = [
            ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_void_p,
        ]
        AddFontResourceExW.restype = ctypes.c_int
        ok = True
        for nome in _FONTES:
            caminho = os.path.join(pasta, nome)
            if not os.path.exists(caminho):
                ok = False
                continue
            res = AddFontResourceExW(caminho, _FR_PRIVATE, None)
            if res == 0:
                ok = False
        return ok
    except Exception:
        return False


def bootstrap(async_download: bool = False) -> None:
    """Garante que a fonte Inter esteja disponível. Pode rodar em thread."""
    global _FAMILY, _INTER_OK

    def _run():
        global _FAMILY, _INTER_OK
        pasta = _fonts_dir()
        if _baixar_fontes(pasta) and _registrar_windows(pasta):
            _FAMILY = "Inter"
            _INTER_OK = True
        else:
            # Fallback por SO
            if os.name == "nt":
                _FAMILY = "Segoe UI Variable"
            elif sys.platform == "darwin":
                _FAMILY = "SF Pro Display"
            else:
                _FAMILY = "Helvetica Neue"

    if async_download:
        threading.Thread(target=_run, daemon=True).start()
    else:
        _run()


def family() -> str:
    return _FAMILY


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    """CTkFont com a família Inter (ou fallback)."""
    return ctk.CTkFont(family=_FAMILY, size=size, weight=weight)


# Presets prontos para uso
def titulo() -> ctk.CTkFont:   return font(28, "bold")
def h1() -> ctk.CTkFont:       return font(22, "bold")
def h2() -> ctk.CTkFont:       return font(17, "bold")
def h3() -> ctk.CTkFont:       return font(14, "bold")
def corpo() -> ctk.CTkFont:    return font(13)
def corpo_bold() -> ctk.CTkFont: return font(13, "bold")
def caption() -> ctk.CTkFont:  return font(11)
def caption_bold() -> ctk.CTkFont: return font(11, "bold")
def micro() -> ctk.CTkFont:    return font(10)
def mono(size: int = 13) -> ctk.CTkFont:
    return ctk.CTkFont(family="Cascadia Mono", size=size)
