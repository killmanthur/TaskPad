from datetime import date

import customtkinter as ctk

from components.entity_sidebar import EntitySidebar
from components.ui import (
    PrimaryButton, accent_card, styled_combo, bind_clique_recursivo,
    auto_hide_scrollbar,
)
from utils.fonts import font, h1, h3, corpo, corpo_bold, caption
from utils.locale_pt import formatar_data, parse_iso
from utils.theme import PALETA, COR_TREINAMENTO


def _truncar(s: str, n: int = 120) -> str:
    if not s:
        return ""
    return s if len(s) <= n else s[:n].rstrip() + "..."


class Treinamentos(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(
            parent, fg_color=PALETA["surface"],
            border_color=PALETA["border"], border_width=1,
            corner_radius=14,
        )
        self.app = app
        self.filtro_setor = ""
        self._sidebar = None
        self._build()
        self._render()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(18, 6))
        ctk.CTkLabel(
            header, text="Treinamentos", font=h1(),
            text_color=PALETA["accent"],
        ).pack(side="left")
        PrimaryButton(
            header, "+  Novo treinamento",
            command=lambda: self._abrir_sidebar(None),
        ).pack(side="right")

        ctk.CTkLabel(
            header, text="Setor:",
            text_color=PALETA["text_muted"], font=corpo(),
        ).pack(side="right", padx=(0, 6))
        self.cb_setor = styled_combo(
            header,
            values=[""] + self.app.db.listar_setores_usados(self.app.user_id),
            width=160, command=self._mudar_setor,
        )
        self.cb_setor.set("")
        self.cb_setor.pack(side="right", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=18, pady=(0, 18))

    def _mudar_setor(self, v):
        self.filtro_setor = v.strip()
        self._render()

    def _abrir_sidebar(self, registro):
        if self._sidebar is not None and self._sidebar.winfo_exists():
            self._sidebar.destroy()
        self._sidebar = EntitySidebar(
            self, self.app, "treinamento", registro=registro,
            on_change=self._render,
        )

    def _render(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self.cb_setor.configure(
            values=[""] + self.app.db.listar_setores_usados(self.app.user_id)
        )

        regs = self.app.db.listar_treinamentos(
            self.app.user_id, setor=self.filtro_setor or None,
        )
        hoje = date.today()
        atual, agendado, concluido, hist = [], [], [], []
        for r in regs:
            di = parse_iso(r["data_inicio"]) if r.get("data_inicio") else None
            df = parse_iso(r["data_fim"]) if r.get("data_fim") else None
            if di and df:
                if di <= hoje <= df: atual.append(r)
                elif di > hoje: agendado.append(r)
                elif 0 <= (hoje - df).days <= 90: concluido.append(r)
                else: hist.append(r)
            else:
                hist.append(r)

        self._grupo("Em treinamento agora", atual)
        self._grupo("Agendados", agendado)
        self._grupo("Concluídos recentes (≤90 dias)", concluido)
        self._grupo("Histórico", hist)
        auto_hide_scrollbar(self.scroll)

    def _grupo(self, titulo, regs):
        ctk.CTkLabel(
            self.scroll, text=titulo, anchor="w",
            font=h3(), text_color=PALETA["accent"],
        ).pack(fill="x", pady=(14, 4))
        if not regs:
            ctk.CTkLabel(
                self.scroll, text="— nenhum —",
                text_color=PALETA["text_subtle"], font=corpo(), anchor="w",
            ).pack(fill="x", padx=4)
            return
        wrap = ctk.CTkFrame(self.scroll, fg_color="transparent")
        wrap.pack(fill="x")
        wrap.columnconfigure(0, weight=1, uniform="cards")
        wrap.columnconfigure(1, weight=1, uniform="cards")
        for idx, r in enumerate(regs):
            row, col = divmod(idx, 2)
            self._card(wrap, r, row, col)

    def _card(self, parent, r, row, col):
        outer, inner = accent_card(parent, COR_TREINAMENTO)
        outer.grid(row=row, column=col, sticky="new", padx=3, pady=3)

        body = ctk.CTkFrame(inner, fg_color="transparent")
        body.pack(side="left", fill="x", expand=True, padx=10, pady=6)
        ctk.CTkLabel(
            body, anchor="w",
            text=f"{r['nome']}  ·  {r.get('nome_treinamento') or '—'}",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        ctk.CTkLabel(
            body, anchor="w",
            text=f"{r.get('setor') or '—'}  ·  "
                 f"{formatar_data(r.get('data_inicio'))} → "
                 f"{formatar_data(r.get('data_fim'))}",
            font=caption(), text_color=PALETA["text_muted"],
        ).pack(fill="x")
        if r.get("observacao"):
            ctk.CTkLabel(
                body, text=_truncar(r["observacao"]), anchor="w",
                font=caption(), text_color=PALETA["text_muted"],
                wraplength=320, justify="left",
            ).pack(fill="x")

        bind_clique_recursivo(outer, lambda e, x=r: self._abrir_sidebar(x))

    def on_context_change(self, _):
        pass

    def recarregar(self):
        self._render()
