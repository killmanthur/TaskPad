"""Transições visuais — fade-in para modais e overlay de loading.

Tk não suporta animações nativas; o fade usa o atributo `-alpha` do
Toplevel (Windows e macOS suportam; Linux X11 depende de compositor).
"""
import customtkinter as ctk

from utils.fonts import font
from utils.theme import PALETA


def fade_in(toplevel, duration_ms: int = 140, steps: int = 8) -> None:
    """Eleva alpha de 0 para 1 ao longo de `duration_ms`.

    Se o WM não suportar `-alpha`, falha silenciosamente e o modal
    aparece imediatamente.
    """
    try:
        toplevel.attributes("-alpha", 0.0)
    except Exception:
        return
    delta = 1.0 / steps
    interval = max(8, duration_ms // steps)

    def step(i: int = 0):
        try:
            if not toplevel.winfo_exists():
                return
            v = min(1.0, delta * (i + 1))
            toplevel.attributes("-alpha", v)
            if i + 1 < steps:
                toplevel.after(interval, lambda: step(i + 1))
        except Exception:
            pass

    toplevel.after(0, step)


def slide_in_right(panel, host, width: int = 400,
                   duration_ms: int = 160, steps: int = 12) -> None:
    """Desliza `panel` da borda direita de `host` para dentro.

    Usa `anchor="ne"` com `relx=1.0`: o canto superior-DIREITO do painel
    é ancorado à borda direita do host. Na posição de repouso (x=0) a
    borda direita do painel encosta exatamente no canto, independente de
    escala de DPI ou largura real do painel. A animação só desloca o
    offset `x` em pixels (width → 0).
    """
    panel.place(relx=1.0, x=width, rely=0, anchor="ne", relheight=1)
    panel.tkraise()
    step_px = width / steps
    interval = max(8, duration_ms // steps)

    def step(i: int = 0):
        try:
            if not panel.winfo_exists():
                return
            x = max(0, width - step_px * (i + 1))
            panel.place_configure(relx=1.0, x=x, anchor="ne")
            if x > 0:
                panel.after(interval, lambda: step(i + 1))
        except Exception:
            pass

    panel.after(0, step)


def slide_out_right(panel, host, width: int = 400,
                    duration_ms: int = 120, steps: int = 10,
                    on_done=None) -> None:
    """Desliza `panel` para fora (direita) e chama `on_done` ao terminar."""
    step_px = width / steps
    interval = max(8, duration_ms // steps)

    def step(i: int = 0):
        try:
            if not panel.winfo_exists():
                if on_done:
                    on_done()
                return
            x = min(width, step_px * (i + 1))
            panel.place_configure(relx=1.0, x=x, anchor="ne")
            if x < width:
                panel.after(interval, lambda: step(i + 1))
            elif on_done:
                on_done()
        except Exception:
            if on_done:
                on_done()

    panel.after(0, step)


class LoadingOverlay(ctk.CTkFrame):
    """Overlay simples com spinner — usado em trocas de módulo.

    CTkFrame não tem transparência real; cobre a área inteira com a
    cor de fundo + um ícone central.
    """

    def __init__(self, parent):
        super().__init__(parent, fg_color=PALETA["bg"], corner_radius=0)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.tkraise()
        ctk.CTkLabel(
            self, text="⏳",
            font=font(38, "bold"),
            text_color=PALETA["accent"],
        ).place(relx=0.5, rely=0.5, anchor="c")

    def fechar(self):
        if self.winfo_exists():
            self.destroy()
