import customtkinter as ctk

from components.entity_sidebar import EntitySidebar
from components.ui import (
    PrimaryButton, Card, bind_clique_recursivo, auto_hide_scrollbar,
)
from utils.fonts import font, h1, corpo, corpo_bold, caption
from utils.theme import PALETA


MASCARA = "••••••••"


class Documentos(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(
            parent, fg_color=PALETA["surface"],
            border_color=PALETA["border"], border_width=1,
            corner_radius=14,
        )
        self.app = app
        self._sidebar = None
        self._build()
        self._render()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(18, 6))
        ctk.CTkLabel(
            header, text="Documentos importantes", font=h1(),
            text_color=PALETA["accent"],
        ).pack(side="left")
        PrimaryButton(
            header, "+  Novo documento",
            command=lambda: self._abrir_sidebar(None),
        ).pack(side="right")

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=18, pady=(6, 18))

    def _abrir_sidebar(self, registro):
        if self._sidebar is not None and self._sidebar.winfo_exists():
            self._sidebar.destroy()
        self._sidebar = EntitySidebar(
            self, self.app, "documento", registro=registro,
            on_change=self._render,
        )

    def _render(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        regs = self.app.db.listar_documentos(
            self.app.user_id, contexto=self.app.contexto,
        )
        if not regs:
            ctk.CTkLabel(
                self.scroll, text="Nenhum documento cadastrado.",
                text_color=PALETA["text_muted"], font=corpo(),
            ).pack(pady=24)
            auto_hide_scrollbar(self.scroll)
            return
        for r in regs:
            self._card(r)
        auto_hide_scrollbar(self.scroll)

    def _card(self, r):
        card = Card(self.scroll, hover=True)
        card.pack(fill="x", pady=4)
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=14, pady=10)
        ctk.CTkLabel(
            body, text=f"{r['titulo']}  ·  {r.get('tipo') or '—'}", anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        # Valor sempre mascarado na lista; revelar fica na sidebar de detalhes
        ctk.CTkLabel(
            body, text=MASCARA, anchor="w",
            font=corpo_bold(), text_color=PALETA["text_muted"],
        ).pack(fill="x", pady=(4, 2))
        if r.get("observacao"):
            ctk.CTkLabel(
                body, text=r["observacao"], anchor="w",
                font=caption(), text_color=PALETA["text_muted"],
                wraplength=620, justify="left",
            ).pack(fill="x")

        bind_clique_recursivo(card, lambda e, x=r: self._abrir_sidebar(x))

    def on_context_change(self, _):
        self._render()

    def recarregar(self):
        self._render()
