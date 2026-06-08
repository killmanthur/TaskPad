import calendar
from datetime import date

import customtkinter as ctk

from components.drawer_dia import DrawerDia
from components.entity_sidebar import EntitySidebar
from components.ui import (
    GhostButton, Pill, styled_check, bind_hover, bind_clique_recursivo,
)
from utils.fonts import font, h1, corpo, corpo_bold, caption, caption_bold
from utils.locale_pt import MESES, DIAS_SEMANA_ABREV, iso
from utils.theme import (
    PALETA, COR_COMPROMISSO, COR_LEMBRETE, COR_FERIAS, COR_TREINAMENTO,
)


class PaginaPrincipal(ctk.CTkFrame):
    """Calendário mensal unificado."""

    def __init__(self, parent, app):
        super().__init__(
            parent, fg_color=PALETA["surface"],
            border_color=PALETA["border"], border_width=1,
            corner_radius=14,
        )
        self.app = app
        hoje = date.today()
        self.ano = hoje.year
        self.mes = hoje.month
        self.var_prof = ctk.BooleanVar(value=True)
        self.var_pess = ctk.BooleanVar(value=True)
        self._drawer = None
        self._sidebar = None
        self._build()
        self._render()

    # ----------------------------------------------------------- layout
    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 6))

        ctk.CTkButton(
            header, text="‹", width=42, height=38,
            fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", corner_radius=10,
            font=font(16, "bold"),
            cursor="hand2",
            command=self._mes_anterior,
        ).pack(side="left")

        self.lbl_mes = ctk.CTkLabel(
            header, text="", font=h1(),
            text_color=PALETA["accent"],
        )
        self.lbl_mes.pack(side="left", padx=14)

        ctk.CTkButton(
            header, text="›", width=42, height=38,
            fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", corner_radius=10,
            font=font(16, "bold"),
            cursor="hand2",
            command=self._proximo_mes,
        ).pack(side="left")

        GhostButton(
            header, "Hoje", command=self._ir_hoje, width=84, height=38,
        ).pack(side="left", padx=10)

        styled_check(
            header, "Pessoal", self.var_pess, command=self._render,
        ).pack(side="right", padx=8)
        styled_check(
            header, "Profissional", self.var_prof, command=self._render,
        ).pack(side="right", padx=8)

        leg = ctk.CTkFrame(self, fg_color="transparent")
        leg.pack(fill="x", padx=20)
        for cor, label in (
            (COR_COMPROMISSO, "Compromissos"),
            (COR_LEMBRETE, "Lembretes"),
            (COR_FERIAS, "Férias"),
            (COR_TREINAMENTO, "Treinamentos"),
        ):
            self._chip(leg, cor, label).pack(side="left", padx=6, pady=6)

        self.grid_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True, padx=20, pady=(6, 20))

    def _chip(self, parent, cor, label):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkFrame(f, width=14, height=14, fg_color=cor, corner_radius=4).pack(
            side="left", padx=(0, 6)
        )
        ctk.CTkLabel(
            f, text=label, font=caption(),
            text_color=PALETA["text_muted"],
        ).pack(side="left")
        return f

    # ----------------------------------------------------------- navegação
    def _mes_anterior(self):
        if self.mes == 1:
            self.mes, self.ano = 12, self.ano - 1
        else:
            self.mes -= 1
        self._render()

    def _proximo_mes(self):
        if self.mes == 12:
            self.mes, self.ano = 1, self.ano + 1
        else:
            self.mes += 1
        self._render()

    def _ir_hoje(self):
        h = date.today()
        self.ano, self.mes = h.year, h.month
        self._render()

    # ----------------------------------------------------------- render
    def _render(self):
        self.lbl_mes.configure(text=f"{MESES[self.mes - 1]} {self.ano}")

        for w in self.grid_frame.winfo_children():
            w.destroy()

        for i, dia in enumerate(DIAS_SEMANA_ABREV):
            ctk.CTkLabel(
                self.grid_frame, text=dia.upper(),
                font=caption_bold(),
                text_color=PALETA["text_muted"],
            ).grid(row=0, column=i, sticky="nsew", padx=2, pady=(0, 4))

        for i in range(7):
            self.grid_frame.columnconfigure(i, weight=1, uniform="col")

        cal = calendar.Calendar(firstweekday=0)
        semanas = cal.monthdatescalendar(self.ano, self.mes)
        eventos = self._eventos_do_mes(semanas[0][0], semanas[-1][-1])

        hoje = date.today()
        for r, semana in enumerate(semanas, start=1):
            self.grid_frame.rowconfigure(r, weight=1, uniform="row")
            for c, dia in enumerate(semana):
                self._celula(r, c, dia, hoje, eventos.get(iso(dia), []))

    def _celula(self, r, c, dia, hoje, eventos):
        fora_mes = dia.month != self.mes
        is_hoje = dia == hoje

        if fora_mes:
            fg = PALETA["surface_alt"]
            border_color = PALETA["border"]
            border_w = 1
            text_color = PALETA["text_subtle"]
        else:
            fg = PALETA["surface"]
            border_color = PALETA["accent"] if is_hoje else PALETA["border"]
            border_w = 2 if is_hoje else 1
            text_color = PALETA["accent"] if is_hoje else PALETA["text"]

        cell = ctk.CTkFrame(
            self.grid_frame, fg_color=fg,
            border_color=border_color, border_width=border_w,
            corner_radius=10,
        )
        cell.grid(row=r, column=c, sticky="nsew", padx=2, pady=2)
        cell.pack_propagate(False)

        d_iso = iso(dia)
        weight = "bold" if is_hoje else "normal"
        lbl_num = ctk.CTkLabel(
            cell, text=str(dia.day),
            font=font(13, weight),
            text_color=text_color,
        )
        lbl_num.pack(anchor="nw", padx=8, pady=(4, 2))

        for ev in eventos[:3]:
            pill = Pill(cell, ev["label"][:24], ev["cor"])
            pill.pack(fill="x", padx=5, pady=1)

        if len(eventos) > 3:
            more = ctk.CTkLabel(
                cell, text=f"+{len(eventos) - 3} mais",
                font=caption(),
                text_color=PALETA["text_muted"],
                cursor="hand2",
            )
            more.pack(anchor="w", padx=6)

        # Bind clique + hover (recursivo nos filhos)
        bind_clique_recursivo(cell, lambda e, d=d_iso: self._click_dia(d))
        # Hover: borda destaque (sem alterar a borda fixa de "hoje")
        if not is_hoje and not fora_mes:
            def _enter(_, cw=cell):
                cw.configure(border_color=PALETA["accent"], border_width=2)
            def _leave(_, cw=cell):
                cw.configure(border_color=PALETA["border"], border_width=1)
            cell.bind("<Enter>", _enter)
            cell.bind("<Leave>", _leave)
            for filho in cell.winfo_children():
                filho.bind("<Enter>", _enter)
                filho.bind("<Leave>", _leave)

    # ----------------------------------------------------------- dados
    def _eventos_do_mes(self, inicio, fim):
        uid = self.app.user_id
        mostrar_prof = self.var_prof.get()
        mostrar_pess = self.var_pess.get()
        de, ate = iso(inicio), iso(fim)
        out: dict[str, list] = {}

        def add(data_iso, ev):
            out.setdefault(data_iso, []).append(ev)

        for c in self.app.db.listar_compromissos(uid, data_de=de, data_ate=ate):
            ctx = c.get("contexto", "profissional")
            if ctx == "profissional" and not mostrar_prof: continue
            if ctx == "pessoal" and not mostrar_pess: continue
            add(c["data"], {
                "cor": COR_COMPROMISSO,
                "label": f"{c['hora_inicio']} {c['titulo']}",
            })

        for l in self.app.db.listar_lembretes(
                uid, apenas_com_data=True, data_de=de, data_ate=ate):
            ctx = l.get("contexto", "profissional")
            if ctx == "profissional" and not mostrar_prof: continue
            if ctx == "pessoal" and not mostrar_pess: continue
            add(l["data_lembrete"], {
                "cor": COR_LEMBRETE,
                "label": f"🔔 {l['titulo']}",
            })

        if mostrar_prof:
            for f in self.app.db.listar_ferias(uid):
                if f.get("data_inicio") and de <= f["data_inicio"] <= ate:
                    add(f["data_inicio"], {"cor": COR_FERIAS,
                                           "label": f"🌴 {f['nome']} início"})
                if f.get("data_fim") and de <= f["data_fim"] <= ate:
                    add(f["data_fim"], {"cor": COR_FERIAS,
                                        "label": f"🌴 {f['nome']} fim"})
            for t in self.app.db.listar_treinamentos(uid):
                nome = t.get("nome_treinamento") or t["nome"]
                if t.get("data_inicio") and de <= t["data_inicio"] <= ate:
                    add(t["data_inicio"], {"cor": COR_TREINAMENTO,
                                           "label": f"🎓 {nome} início"})
                if t.get("data_fim") and de <= t["data_fim"] <= ate:
                    add(t["data_fim"], {"cor": COR_TREINAMENTO,
                                        "label": f"🎓 {nome} fim"})
        return out

    # ----------------------------------------------------------- drawer
    def _click_dia(self, data_iso: str):
        if self._drawer is not None:
            self._drawer.destroy()
        self._drawer = DrawerDia(
            self, self.app, data_iso,
            on_close=self._fechar_drawer,
            on_abrir=self._drawer_abrir,
        )
        from utils.transitions import slide_in_right
        slide_in_right(self._drawer, self, width=DrawerDia.LARGURA)

    def _fechar_drawer(self):
        if self._drawer is not None:
            self._drawer.destroy()
            self._drawer = None

    def _drawer_abrir(self, tipo, registro):
        data = self._drawer.data_iso if self._drawer is not None else None
        self._abrir_sidebar(tipo, registro=registro, data_padrao=data)

    def _abrir_sidebar(self, tipo, registro=None, data_padrao=None):
        if self._sidebar is not None and self._sidebar.winfo_exists():
            self._sidebar.destroy()
        self._sidebar = EntitySidebar(
            self, self.app, tipo, registro=registro, data_padrao=data_padrao,
            on_change=self._after_sidebar,
        )

    def _after_sidebar(self):
        self._render()
        if self._drawer is not None and self._drawer.winfo_exists():
            self._drawer._recarregar()

    def on_context_change(self, _):
        self._render()

    def recarregar(self):
        self._render()
