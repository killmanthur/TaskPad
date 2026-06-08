import customtkinter as ctk

from components.entity_sidebar import EntitySidebar
from components.ui import (
    PrimaryButton, accent_card, styled_segmented, bind_clique_recursivo,
    auto_hide_scrollbar,
)
from utils.fonts import font, h1, corpo, corpo_bold, caption, caption_bold
from utils.locale_pt import formatar_data
from utils.theme import PALETA, COR_LEMBRETE


class Lembretes(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(
            parent, fg_color=PALETA["surface"],
            border_color=PALETA["border"], border_width=1,
            corner_radius=14,
        )
        self.app = app
        self.mostrar_resolvidos = False
        self._sidebar = None
        self._build()
        self._render()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(18, 6))

        ctk.CTkLabel(
            header, text="Lembretes", font=h1(),
            text_color=PALETA["accent"],
        ).pack(side="left")

        PrimaryButton(
            header, "+  Novo lembrete",
            command=lambda: self._abrir_sidebar(None),
        ).pack(side="right")

        self.var_filtro = ctk.StringVar(value="Ativos")
        styled_segmented(
            header, values=["Ativos", "Arquivados"], variable=self.var_filtro,
            command=lambda _: self._mudar_filtro(),
        ).pack(side="right", padx=10)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=18, pady=(0, 18))

    def _mudar_filtro(self):
        self.mostrar_resolvidos = self.var_filtro.get() == "Arquivados"
        self._render()

    def _abrir_sidebar(self, registro):
        if self._sidebar is not None and self._sidebar.winfo_exists():
            self._sidebar.destroy()
        self._sidebar = EntitySidebar(
            self, self.app, "lembrete", registro=registro,
            on_change=self._render,
        )

    def _render(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        # Lista TODOS os contextos — usuário vê tudo num lugar só.
        regs = self.app.db.listar_lembretes(
            self.app.user_id,
            resolvido=self.mostrar_resolvidos,
            contexto=None,
        )
        if not regs:
            ctk.CTkLabel(
                self.scroll, text="Nenhum lembrete.",
                text_color=PALETA["text_muted"], font=corpo(),
            ).pack(pady=24)
            auto_hide_scrollbar(self.scroll)
            return
        for r in regs:
            self._card(r)
        auto_hide_scrollbar(self.scroll)

    def _card(self, r):
        outer, inner = accent_card(self.scroll, COR_LEMBRETE)
        outer.pack(fill="x", pady=4)

        # Badge de contexto (ações ficam na sidebar de detalhes)
        ctx = (r.get("contexto") or "profissional").capitalize()
        ctk.CTkLabel(
            inner, text=f" {ctx} ",
            fg_color=PALETA["surface_strong"],
            text_color=PALETA["text_muted"],
            font=caption_bold(), corner_radius=6, height=22,
        ).pack(side="right", padx=10, pady=8)

        body = ctk.CTkFrame(inner, fg_color="transparent")
        body.pack(side="left", fill="x", expand=True, padx=12, pady=8)
        ctk.CTkLabel(
            body, text=r["titulo"], anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        if r.get("data_lembrete"):
            ctk.CTkLabel(
                body, text=f"📅 {formatar_data(r['data_lembrete'])}",
                anchor="w",
                font=caption(), text_color=PALETA["text_muted"],
            ).pack(fill="x")
        if r.get("conteudo"):
            preview = r["conteudo"].strip().replace("\n", " ")
            if len(preview) > 160:
                preview = preview[:160].rstrip() + "…"
            ctk.CTkLabel(
                body, text=preview, anchor="w",
                font=corpo(), text_color=PALETA["text"],
                wraplength=560, justify="left",
            ).pack(fill="x")

        bind_clique_recursivo(outer, lambda e, x=r: self._abrir_sidebar(x))

    def on_context_change(self, _):
        # Lembretes mostram todos os contextos — não reagem à topbar.
        pass

    def recarregar(self):
        self._render()
