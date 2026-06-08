import customtkinter as ctk

from components.context_selector import ContextSelector
from components.settings_menu import SettingsMenu
from utils.fonts import h2, corpo, corpo_bold
from utils.theme import PALETA


class Topbar(ctk.CTkFrame):
    """Barra superior 60px, laranja sólida (identidade)."""

    def __init__(self, parent, app):
        super().__init__(
            parent, height=60,
            fg_color=PALETA["topbar"], corner_radius=0,
        )
        self.pack_propagate(False)
        self.app = app
        self._build()

    def _build(self):
        # Logo / título
        ctk.CTkLabel(
            self, text="TaskPad",
            font=h2(),
            text_color=PALETA["topbar_text"],
        ).pack(side="left", padx=22)

        # Botão configurações (direita)
        self.btn_set = ctk.CTkButton(
            self, text="⚙", width=46, height=42,
            fg_color="transparent",
            hover_color=PALETA["topbar_hover"],
            text_color=PALETA["topbar_text"],
            font=ctk.CTkFont(size=22),
            corner_radius=10,
            cursor="hand2",
            command=self._abrir_menu,
        )
        self.btn_set.pack(side="right", padx=12)

        # Nome do usuário (chip translúcido)
        usr = self.app.db.get_usuario(self.app.user_id)
        nome = usr["nome_exibicao"] or usr["username"]
        chip = ctk.CTkFrame(
            self, fg_color=PALETA["topbar_hover"],
            corner_radius=14,
        )
        chip.pack(side="right", padx=10)
        ctk.CTkLabel(
            chip, text=f"  👤  {nome}  ",
            text_color=PALETA["topbar_text"], font=corpo_bold(),
            height=34,
        ).pack(padx=4, pady=2)

        # Seletor de contexto
        self.seletor = ContextSelector(
            self, self.app.contexto, self._on_context_change,
        )
        self.seletor.pack(side="right", padx=12)

    def _on_context_change(self, novo: str):
        self.app.set_contexto(novo)

    def _abrir_menu(self):
        SettingsMenu(self.app, self.btn_set)
