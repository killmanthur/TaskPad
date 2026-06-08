import customtkinter as ctk

from components.ui import (
    PrimaryButton, accent_card, bind_clique_recursivo, auto_hide_scrollbar,
)
from utils.fonts import font, corpo, corpo_bold, caption
from utils.locale_pt import formatar_data_extenso
from utils.theme import (
    PALETA, COR_COMPROMISSO, COR_LEMBRETE, COR_FERIAS, COR_TREINAMENTO,
)


class DrawerDia(ctk.CTkFrame):
    """Painel lateral que lista os registros de um dia.

    Clicar num evento chama `on_abrir(tipo, registro)`; "+ Novo" chama
    `on_abrir("lancamento", None)`. A edição/exclusão acontece na
    EntitySidebar aberta pelo `pagina_principal`.
    """

    LARGURA = 380

    def __init__(self, parent, app, data_iso: str, on_close, on_abrir):
        super().__init__(
            parent, width=self.LARGURA,
            fg_color=PALETA["surface"],
            border_color=PALETA["border_strong"], border_width=1,
            corner_radius=16,
        )
        self.pack_propagate(False)
        self.app = app
        self.data_iso = data_iso
        self.on_close = on_close
        self.on_abrir = on_abrir
        self._build()
        self._recarregar()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=PALETA["accent"], height=54,
                              corner_radius=14)
        header.pack(fill="x", padx=8, pady=(8, 4))
        header.pack_propagate(False)
        ctk.CTkLabel(
            header, text=formatar_data_extenso(self.data_iso),
            text_color="#FFFFFF", font=corpo_bold(),
        ).pack(side="left", padx=14)
        ctk.CTkButton(
            header, text="×", width=40, height=40,
            fg_color="transparent", hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", font=font(22, "bold"),
            corner_radius=10, cursor="hand2",
            command=self.on_close,
        ).pack(side="right", padx=6)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=10, pady=4)

        rod = ctk.CTkFrame(self, fg_color="transparent", height=68)
        rod.pack(fill="x", side="bottom", pady=(0, 10))
        PrimaryButton(
            rod, "+  Novo lançamento neste dia",
            command=lambda: self.on_abrir("lancamento", None), height=44,
        ).pack(fill="x", padx=10)

    def _recarregar(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        regs = self._registros_do_dia()
        if not regs:
            ctk.CTkLabel(
                self.scroll, text="Nenhum registro neste dia.",
                text_color=PALETA["text_muted"], font=corpo(),
            ).pack(pady=24)
            auto_hide_scrollbar(self.scroll)
            return
        for r in regs:
            self._card(r)
        auto_hide_scrollbar(self.scroll)

    def _registros_do_dia(self):
        uid = self.app.user_id
        d = self.data_iso
        regs = []
        for c in self.app.db.listar_compromissos(uid, data=d):
            regs.append({"tipo": "compromisso", "cor": COR_COMPROMISSO, "dado": c,
                         "label": f"{c['hora_inicio']}–{c['hora_fim']} · {c['titulo']}",
                         "sub": c.get("contexto", "")})
        for l in self.app.db.listar_lembretes(uid, apenas_com_data=True,
                                              data_de=d, data_ate=d):
            regs.append({"tipo": "lembrete", "cor": COR_LEMBRETE, "dado": l,
                         "label": f"🔔 {l['titulo']}",
                         "sub": l.get("contexto", "")})
        for f in self.app.db.listar_ferias(uid):
            if f.get("data_inicio") == d:
                regs.append({"tipo": "ferias", "cor": COR_FERIAS, "dado": f,
                             "label": f"🌴 Início de férias: {f['nome']}",
                             "sub": f.get("setor", "") or ""})
            if f.get("data_fim") == d:
                regs.append({"tipo": "ferias", "cor": COR_FERIAS, "dado": f,
                             "label": f"🌴 Fim de férias: {f['nome']}",
                             "sub": f.get("setor", "") or ""})
        for t in self.app.db.listar_treinamentos(uid):
            if t.get("data_inicio") == d:
                regs.append({"tipo": "treinamento", "cor": COR_TREINAMENTO, "dado": t,
                             "label": f"🎓 Início treino: {t.get('nome_treinamento') or t['nome']}",
                             "sub": t.get("setor", "") or ""})
            if t.get("data_fim") == d:
                regs.append({"tipo": "treinamento", "cor": COR_TREINAMENTO, "dado": t,
                             "label": f"🎓 Fim treino: {t.get('nome_treinamento') or t['nome']}",
                             "sub": t.get("setor", "") or ""})
        return regs

    def _card(self, reg):
        outer, inner = accent_card(self.scroll, reg["cor"])
        outer.pack(fill="x", pady=3, anchor="n")

        body = ctk.CTkFrame(inner, fg_color="transparent")
        body.pack(fill="x", padx=10, pady=8)
        ctk.CTkLabel(
            body, text=reg["label"], anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
            wraplength=290, justify="left",
        ).pack(fill="x")
        if reg["sub"]:
            ctk.CTkLabel(
                body, text=reg["sub"].capitalize(), anchor="w",
                font=caption(), text_color=PALETA["text_muted"],
            ).pack(fill="x")

        bind_clique_recursivo(
            outer, lambda e, t=reg["tipo"], r=reg["dado"]: self.on_abrir(t, r))
