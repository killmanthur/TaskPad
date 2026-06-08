import customtkinter as ctk

from components.entity_sidebar import EntitySidebar
from components.ui import (
    PrimaryButton, Card, styled_entry, bind_clique_recursivo,
    auto_hide_scrollbar,
)
from utils.fonts import font, h1, h2, corpo, corpo_bold, caption
from utils.locale_pt import formatar_data
from utils.theme import PALETA


class Importantes(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(
            parent, fg_color=PALETA["surface"],
            border_color=PALETA["border"], border_width=1,
            corner_radius=14,
        )
        self.app = app
        self.categoria_atual = None
        self.busca = ""
        self._sidebar = None
        self._build()
        self._render()

    def _build(self):
        esq = ctk.CTkFrame(
            self, fg_color=PALETA["surface_alt"],
            corner_radius=12, width=220,
        )
        esq.pack(side="left", fill="y", padx=(12, 6), pady=12)
        esq.pack_propagate(False)

        ctk.CTkLabel(
            esq, text="Categorias",
            font=h2(), text_color=PALETA["accent"],
        ).pack(pady=(14, 8))
        self.cat_scroll = ctk.CTkScrollableFrame(
            esq, fg_color="transparent",
        )
        self.cat_scroll.pack(fill="both", expand=True, padx=6, pady=6)

        dir_ = ctk.CTkFrame(self, fg_color="transparent")
        dir_.pack(side="right", fill="both", expand=True, padx=(6, 12), pady=12)

        top = ctk.CTkFrame(dir_, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            top, text="Notas importantes", font=h1(),
            text_color=PALETA["accent"],
        ).pack(side="left")

        PrimaryButton(
            top, "+  Nova nota",
            command=lambda: self._abrir_sidebar(None),
        ).pack(side="right")

        self.e_busca = styled_entry(top, placeholder_text="Buscar...", width=220)
        self.e_busca.pack(side="right", padx=10)
        self.e_busca.bind("<KeyRelease>", lambda e: self._buscar())

        self.list_scroll = ctk.CTkScrollableFrame(dir_, fg_color="transparent")
        self.list_scroll.pack(fill="both", expand=True)

    def _abrir_sidebar(self, registro):
        if self._sidebar is not None and self._sidebar.winfo_exists():
            self._sidebar.destroy()
        self._sidebar = EntitySidebar(
            self, self.app, "nota", registro=registro,
            on_change=self._render,
        )

    def _buscar(self):
        self.busca = self.e_busca.get().strip()
        self._render_lista()

    def _render(self):
        self._render_categorias()
        self._render_lista()

    def _render_categorias(self):
        for w in self.cat_scroll.winfo_children():
            w.destroy()
        cats = self.app.db.listar_categorias_usadas(self.app.user_id)
        self._cat_btn("Todas", None)
        for c in cats:
            self._cat_btn(c, c)

    def _cat_btn(self, label, valor):
        sel = self.categoria_atual == valor
        ctk.CTkButton(
            self.cat_scroll, text=label, anchor="w",
            fg_color=PALETA["accent"] if sel else "transparent",
            text_color="#FFFFFF" if sel else PALETA["text"],
            hover_color=PALETA["accent_soft"] if not sel else PALETA["accent_hover"],
            font=corpo_bold(), height=34, corner_radius=8,
            cursor="hand2",
            command=lambda v=valor: self._sel_cat(v),
        ).pack(fill="x", pady=2)

    def _sel_cat(self, v):
        self.categoria_atual = v
        self._render()

    def _render_lista(self):
        for w in self.list_scroll.winfo_children():
            w.destroy()
        notas = self.app.db.listar_notas(
            self.app.user_id,
            categoria=self.categoria_atual,
            busca=self.busca or None,
            contexto=self.app.contexto,
        )
        if not notas:
            ctk.CTkLabel(
                self.list_scroll, text="Nenhuma nota encontrada.",
                text_color=PALETA["text_muted"], font=corpo(),
            ).pack(pady=24)
            auto_hide_scrollbar(self.list_scroll)
            return
        for n in notas:
            self._card(n)
        auto_hide_scrollbar(self.list_scroll)

    def _card(self, n):
        card = Card(self.list_scroll, hover=True)
        card.pack(fill="x", pady=4)
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=14, pady=10)
        ctk.CTkLabel(
            body, text=n["titulo"], anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        sub = f"{n.get('categoria') or 'Sem categoria'} · {formatar_data(n.get('data_criacao', '')[:10])}"
        ctk.CTkLabel(
            body, text=sub, anchor="w",
            font=caption(), text_color=PALETA["text_muted"],
        ).pack(fill="x")
        if n.get("conteudo"):
            preview = n["conteudo"].strip().replace("\n", " ")
            if len(preview) > 180:
                preview = preview[:180].rstrip() + "…"
            ctk.CTkLabel(
                body, text=preview, anchor="w",
                font=corpo(), text_color=PALETA["text"],
                wraplength=600, justify="left",
            ).pack(fill="x")

        bind_clique_recursivo(card, lambda e, x=n: self._abrir_sidebar(x))

    def on_context_change(self, _):
        self._render()

    def recarregar(self):
        self._render()
