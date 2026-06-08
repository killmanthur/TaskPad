import customtkinter as ctk

from utils.fonts import corpo_bold
from utils.theme import PALETA


class ContextSelector(ctk.CTkFrame):
    """Seletor Profissional / Pessoal customizado para a topbar.

    CTkSegmentedButton não permite text_color diferente para estados
    selecionado/não-selecionado, e na topbar laranja isso resulta em
    contraste insuficiente. Usamos dois CTkButton lado a lado.
    """

    def __init__(self, parent, valor_inicial: str, on_change):
        super().__init__(
            parent,
            fg_color=PALETA["topbar_hover"],
            corner_radius=10,
        )
        self.on_change = on_change
        self.valor = valor_inicial if valor_inicial in ("profissional", "pessoal") else "profissional"

        self.btn_prof = ctk.CTkButton(
            self, text="Profissional",
            width=110, height=32, corner_radius=8,
            font=corpo_bold(), cursor="hand2",
            command=lambda: self._set("profissional"),
        )
        self.btn_prof.pack(side="left", padx=3, pady=3)

        self.btn_pess = ctk.CTkButton(
            self, text="Pessoal",
            width=92, height=32, corner_radius=8,
            font=corpo_bold(), cursor="hand2",
            command=lambda: self._set("pessoal"),
        )
        self.btn_pess.pack(side="left", padx=(0, 3), pady=3)

        self._aplicar_estilo()

    def _aplicar_estilo(self):
        for btn, chave in ((self.btn_prof, "profissional"),
                           (self.btn_pess, "pessoal")):
            if chave == self.valor:
                # Ativo: fundo branco, texto laranja escuro
                btn.configure(
                    fg_color="#FFFFFF",
                    hover_color="#FFE3CC",
                    text_color=PALETA["accent_hover"],
                )
            else:
                # Inativo: transparente sobre laranja, texto branco
                btn.configure(
                    fg_color="transparent",
                    hover_color=PALETA["accent_press"],
                    text_color="#FFFFFF",
                )

    def _set(self, novo: str):
        if novo == self.valor:
            return
        self.valor = novo
        self._aplicar_estilo()
        self.on_change(novo)
