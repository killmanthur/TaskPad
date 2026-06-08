from datetime import date, timedelta

import customtkinter as ctk

from components.entity_sidebar import EntitySidebar
from components.ui import (
    GhostButton, accent_card, bind_clique_recursivo, auto_hide_scrollbar,
)
from utils.fonts import font, h1, corpo, corpo_bold, caption, caption_bold
from utils.locale_pt import DIAS_SEMANA_ABREV, MESES, iso
from utils.theme import (
    PALETA, COR_COMPROMISSO, COR_LEMBRETE, COR_FERIAS, COR_TREINAMENTO,
)


class AgendaSemanal(ctk.CTkFrame):
    """Agenda semanal — todos os tipos de evento (sincronizada com a mensal)."""

    def __init__(self, parent, app):
        super().__init__(
            parent, fg_color=PALETA["surface"],
            border_color=PALETA["border"], border_width=1,
            corner_radius=14,
        )
        self.app = app
        hoje = date.today()
        self.inicio_semana = hoje - timedelta(days=hoje.weekday())
        self._sidebar = None
        self._build()
        self._render()

    def _abrir_sidebar(self, tipo, registro=None, data_padrao=None):
        if self._sidebar is not None and self._sidebar.winfo_exists():
            self._sidebar.destroy()
        self._sidebar = EntitySidebar(
            self, self.app, tipo, registro=registro, data_padrao=data_padrao,
            on_change=self._render,
        )

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 6))

        ctk.CTkButton(
            header, text="‹ Semana", width=100, height=38,
            fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", corner_radius=10,
            font=corpo_bold(), cursor="hand2",
            command=self._semana_anterior,
        ).pack(side="left")

        self.lbl_per = ctk.CTkLabel(
            header, text="", font=h1(), text_color=PALETA["accent"],
        )
        self.lbl_per.pack(side="left", padx=14)

        ctk.CTkButton(
            header, text="Semana ›", width=100, height=38,
            fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", corner_radius=10,
            font=corpo_bold(), cursor="hand2",
            command=self._proxima_semana,
        ).pack(side="left")

        GhostButton(
            header, "Hoje", command=self._ir_hoje, width=84, height=38,
        ).pack(side="left", padx=10)

        ctk.CTkLabel(
            header, text=f"Contexto: {self.app.contexto.capitalize()}",
            text_color=PALETA["text_muted"], font=caption(),
        ).pack(side="right")

        # Legenda (mesma do calendário mensal)
        leg = ctk.CTkFrame(self, fg_color="transparent")
        leg.pack(fill="x", padx=20)
        for cor, label in (
            (COR_COMPROMISSO, "Compromissos"),
            (COR_LEMBRETE, "Lembretes"),
            (COR_FERIAS, "Férias"),
            (COR_TREINAMENTO, "Treinamentos"),
        ):
            self._chip(leg, cor, label).pack(side="left", padx=6, pady=4)

        self.grid_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True, padx=16, pady=(6, 20))

    def _chip(self, parent, cor, label):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkFrame(f, width=12, height=12, fg_color=cor, corner_radius=3).pack(
            side="left", padx=(0, 5)
        )
        ctk.CTkLabel(
            f, text=label, font=caption(),
            text_color=PALETA["text_muted"],
        ).pack(side="left")
        return f

    def _semana_anterior(self):
        self.inicio_semana -= timedelta(days=7)
        self._render_animado()

    def _proxima_semana(self):
        self.inicio_semana += timedelta(days=7)
        self._render_animado()

    def _ir_hoje(self):
        hoje = date.today()
        self.inicio_semana = hoje - timedelta(days=hoje.weekday())
        self._render_animado()

    def _render_animado(self):
        """Mostra um spinner breve enquanto reconstrói as colunas."""
        from utils.transitions import LoadingOverlay
        ov = LoadingOverlay(self.grid_frame)
        self.update_idletasks()
        self.after(120, lambda: (self._render(), ov.fechar()))

    def _render(self):
        fim = self.inicio_semana + timedelta(days=6)
        self.lbl_per.configure(
            text=f"{self.inicio_semana.day} {MESES[self.inicio_semana.month - 1][:3]} "
                 f"– {fim.day} {MESES[fim.month - 1][:3]} {fim.year}"
        )

        for w in self.grid_frame.winfo_children():
            w.destroy()
        for i in range(7):
            self.grid_frame.columnconfigure(i, weight=1, uniform="col")
        self.grid_frame.rowconfigure(1, weight=1)

        eventos = self._eventos_da_semana(self.inicio_semana, fim)
        hoje = date.today()
        for i in range(7):
            d = self.inicio_semana + timedelta(days=i)
            self._coluna_dia(i, d, d == hoje, eventos.get(iso(d), []))

    # ----------------------------------------------------------- dados
    def _eventos_da_semana(self, inicio: date, fim: date):
        """Devolve dict {iso_data: [eventos]} para a semana.

        Filtros:
        - Compromissos e Lembretes: filtrados pelo contexto global da topbar.
        - Férias e Treinamentos: mostrados apenas em contexto 'profissional'
          (são sempre profissionais por definição da spec).
        """
        uid = self.app.user_id
        ctx = self.app.contexto
        de, ate = iso(inicio), iso(fim)
        out: dict[str, list] = {}

        def add(d_iso, ev):
            out.setdefault(d_iso, []).append(ev)

        for c in self.app.db.listar_compromissos(
                uid, contexto=ctx, data_de=de, data_ate=ate):
            add(c["data"], {"tipo": "compromisso", "cor": COR_COMPROMISSO,
                            "dado": c, "ordem": c.get("hora_inicio", "")})

        for l in self.app.db.listar_lembretes(
                uid, contexto=ctx, apenas_com_data=True,
                data_de=de, data_ate=ate):
            add(l["data_lembrete"], {"tipo": "lembrete", "cor": COR_LEMBRETE,
                                     "dado": l, "ordem": "zzz"})

        if ctx == "profissional":
            for f in self.app.db.listar_ferias(uid):
                if f.get("data_inicio") and de <= f["data_inicio"] <= ate:
                    add(f["data_inicio"], {
                        "tipo": "ferias", "cor": COR_FERIAS, "dado": f,
                        "marca": "início", "ordem": "zzy",
                    })
                if f.get("data_fim") and de <= f["data_fim"] <= ate:
                    add(f["data_fim"], {
                        "tipo": "ferias", "cor": COR_FERIAS, "dado": f,
                        "marca": "fim", "ordem": "zzy",
                    })
            for t in self.app.db.listar_treinamentos(uid):
                if t.get("data_inicio") and de <= t["data_inicio"] <= ate:
                    add(t["data_inicio"], {
                        "tipo": "treinamento", "cor": COR_TREINAMENTO, "dado": t,
                        "marca": "início", "ordem": "zzy",
                    })
                if t.get("data_fim") and de <= t["data_fim"] <= ate:
                    add(t["data_fim"], {
                        "tipo": "treinamento", "cor": COR_TREINAMENTO, "dado": t,
                        "marca": "fim", "ordem": "zzy",
                    })

        # Ordena cada dia: compromissos por hora, depois férias/treino, depois lembretes
        for k in out:
            out[k].sort(key=lambda x: x["ordem"])
        return out

    # ----------------------------------------------------------- coluna
    def _coluna_dia(self, col, d, hoje, eventos):
        head = ctk.CTkFrame(
            self.grid_frame,
            fg_color=PALETA["accent"] if hoje else PALETA["surface_strong"],
            border_color=PALETA["accent"] if hoje else PALETA["border_strong"],
            border_width=1,
            corner_radius=10,
        )
        head.grid(row=0, column=col, sticky="ew", padx=3, pady=(0, 4))
        ctk.CTkLabel(
            head,
            text=f"{DIAS_SEMANA_ABREV[d.weekday()]}  {d.day:02d}/{d.month:02d}",
            text_color="#FFFFFF" if hoje else PALETA["text"],
            font=caption_bold(),
        ).pack(pady=8)

        col_frame = ctk.CTkScrollableFrame(
            self.grid_frame, fg_color=PALETA["surface_alt"],
            border_color=PALETA["border_strong"], border_width=1,
            corner_radius=10,
            scrollbar_button_color=PALETA["accent"],
            scrollbar_button_hover_color=PALETA["accent_hover"],
        )
        col_frame.grid(row=1, column=col, sticky="nsew", padx=3)

        for ev in eventos:
            self._card(col_frame, ev)

        ctk.CTkButton(
            col_frame, text="+  Lançamento", height=32,
            fg_color="transparent",
            border_color=PALETA["accent"], border_width=1,
            text_color=PALETA["accent"],
            hover_color=PALETA["accent_soft"],
            corner_radius=10, font=corpo_bold(),
            cursor="hand2",
            command=lambda di=d: self._abrir_sidebar("lancamento", data_padrao=di),
        ).pack(fill="x", pady=(6, 4))

        auto_hide_scrollbar(col_frame)

    def _card(self, parent, ev):
        """Card compacto, clicável — abre a sidebar de detalhes."""
        outer, inner = accent_card(parent, ev["cor"])
        outer.pack(fill="x", pady=2, anchor="n")

        tipo = ev["tipo"]
        d = ev["dado"]

        if tipo == "compromisso":
            texto = f"{d['hora_inicio']} · {d['titulo']}"
        elif tipo == "lembrete":
            texto = f"🔔 {d['titulo']}"
        elif tipo == "ferias":
            texto = f"🌴 {d['nome']} ({ev.get('marca', '')})"
        else:  # treinamento
            nome = d.get("nome_treinamento") or d["nome"]
            texto = f"🎓 {nome} ({ev.get('marca', '')})"

        ctk.CTkLabel(
            inner, text=texto,
            font=caption_bold(), text_color=PALETA["text"], anchor="w",
            wraplength=160, justify="left",
        ).pack(fill="x", padx=8, pady=5)

        bind_clique_recursivo(
            outer, lambda e, t=tipo, r=d: self._abrir_sidebar(t, registro=r))

    def on_context_change(self, _):
        self._render()

    def recarregar(self):
        self._render()
