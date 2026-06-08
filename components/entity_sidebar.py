"""EntitySidebar — painel lateral direito, editável inline.

Substitui os modais de cadastro. Clicar num registro (ou em "+ Novo")
abre esta sidebar deslizando da direita; o usuário edita os campos e
Salva/Exclui ali mesmo.

tipo ∈ {compromisso, lembrete, nota, ferias, treinamento, documento,
        lancamento}
  - "lancamento": modo do calendário; mostra seletor Compromisso/Lembrete.
"""
import re
from datetime import date
from tkinter import messagebox

import customtkinter as ctk

from components.date_picker import DatePicker
from components.ui import (
    PrimaryButton, GhostButton, DangerGhost, auto_hide_scrollbar,
    styled_entry, styled_textbox, styled_combo, styled_segmented,
)
from utils.fonts import font, h2, corpo, corpo_bold, caption
from utils.locale_pt import iso
from utils.theme import PALETA
from utils import transitions


RX_HORA = re.compile(r"^\d{2}:\d{2}$")

LARGURA = 410

TITULOS = {
    "compromisso": ("Novo compromisso", "Editar compromisso"),
    "lembrete":    ("Novo lembrete", "Editar lembrete"),
    "nota":        ("Nova nota", "Editar nota"),
    "ferias":      ("Nova férias", "Editar férias"),
    "treinamento": ("Novo treinamento", "Editar treinamento"),
    "documento":   ("Novo documento", "Editar documento"),
    "lancamento":  ("Novo lançamento", "Editar lançamento"),
}


class EntitySidebar(ctk.CTkFrame):
    def __init__(self, host, app, tipo, registro=None, data_padrao=None,
                 on_change=None, on_close=None):
        super().__init__(
            host, width=LARGURA,
            fg_color=PALETA["surface"],
            border_color=PALETA["border_strong"], border_width=1,
            corner_radius=16,
        )
        self.host = host
        self.app = app
        self.db = app.db
        self.registro = registro
        self.on_change = on_change or (lambda: None)
        self.on_close = on_close or (lambda: None)
        self._doc_revelado = False
        self._conflito_confirmado = False

        # Resolve o tipo concreto
        if tipo == "lancamento":
            if registro and "hora_inicio" in registro:
                self.tipo = "compromisso"
            elif registro:
                self.tipo = "lembrete"
            else:
                self.tipo = "compromisso"
            self.modo_lancamento = (registro is None)
        else:
            self.tipo = tipo
            self.modo_lancamento = False

        # data padrão ISO
        if isinstance(data_padrao, date):
            self.data_padrao_iso = iso(data_padrao)
        elif isinstance(data_padrao, str):
            self.data_padrao_iso = data_padrao
        else:
            self.data_padrao_iso = iso(date.today())

        self._build()
        transitions.slide_in_right(self, host, width=LARGURA)

    # ----------------------------------------------------------- layout
    def _build(self):
        editando = self.registro is not None
        chave = "lancamento" if self.modo_lancamento else self.tipo
        titulo = TITULOS[chave][1 if editando else 0]

        # Header
        header = ctk.CTkFrame(self, fg_color=PALETA["accent"], height=54,
                              corner_radius=14)
        header.pack(fill="x", padx=3, pady=(3, 0))
        header.pack_propagate(False)
        self.lbl_titulo = ctk.CTkLabel(
            header, text=titulo, text_color="#FFFFFF", font=h2(),
        )
        self.lbl_titulo.pack(side="left", padx=16)
        ctk.CTkButton(
            header, text="×", width=40, height=40,
            fg_color="transparent", hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", font=font(22, "bold"),
            corner_radius=10, cursor="hand2",
            command=self.fechar,
        ).pack(side="right", padx=6)

        # Corpo scrollável
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=14, pady=10)

        # Rodapé
        self.rod = ctk.CTkFrame(self, fg_color="transparent")
        self.rod.pack(fill="x", side="bottom", padx=14, pady=(0, 14))

        # Seletor de tipo (só no modo lançamento, criação)
        if self.modo_lancamento:
            self._lbl(self.body, "Tipo")
            self.var_tipo = ctk.StringVar(value=self.tipo)
            styled_segmented(
                self.body, values=["compromisso", "lembrete"],
                variable=self.var_tipo,
                command=lambda _: self._trocar_tipo(),
            ).pack(fill="x", pady=(2, 12))

        self.frm_campos = ctk.CTkFrame(self.body, fg_color="transparent")
        self.frm_campos.pack(fill="both", expand=True)

        self.lbl_aviso = ctk.CTkLabel(
            self.body, text="", text_color=PALETA["accent"],
            font=caption(), wraplength=360, justify="left",
        )
        self.lbl_aviso.pack(fill="x", pady=(2, 0))
        self.lbl_erro = ctk.CTkLabel(
            self.body, text="", text_color=PALETA["danger"],
            font=caption(), wraplength=360, justify="left",
        )
        self.lbl_erro.pack(fill="x")

        self._render_campos()
        self._render_rodape()

    def _trocar_tipo(self):
        self.tipo = self.var_tipo.get()
        self._conflito_confirmado = False
        self._render_campos()
        self._render_rodape()

    def _lbl(self, parent, texto):
        ctk.CTkLabel(parent, text=texto, anchor="w",
                     font=corpo_bold(), text_color=PALETA["text"]).pack(fill="x")

    def _render_campos(self):
        for w in self.frm_campos.winfo_children():
            w.destroy()
        getattr(self, f"_campos_{self.tipo}")()
        auto_hide_scrollbar(self.body)

    def _render_rodape(self):
        for w in self.rod.winfo_children():
            w.destroy()
        self.btn_salvar = PrimaryButton(self.rod, "Salvar", command=self._salvar)
        self.btn_salvar.pack(fill="x", pady=(0, 6))

        if self.registro is not None:
            # Ação específica: resolver lembrete
            if self.tipo == "lembrete":
                resolvido = bool(self.registro.get("resolvido"))
                txt = "↶ Restaurar" if resolvido else "✔ Marcar como resolvido"
                GhostButton(self.rod, txt,
                            command=self._toggle_resolvido).pack(fill="x", pady=(0, 6))
            DangerGhost(self.rod, "🗑 Excluir",
                        command=self._excluir).pack(fill="x")

    # =================================================== CAMPOS por tipo
    def _campos_compromisso(self):
        r = self.registro or {}
        self._lbl(self.frm_campos, "Título")
        self.e_titulo = styled_entry(self.frm_campos)
        self.e_titulo.insert(0, r.get("titulo", ""))
        self.e_titulo.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Contexto")
        self.var_ctx = ctk.StringVar(value=r.get("contexto", self.app.contexto))
        styled_segmented(self.frm_campos, values=["profissional", "pessoal"],
                         variable=self.var_ctx).pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Data")
        self.dp_data = DatePicker(self.frm_campos,
                                  valor_inicial=r.get("data", self.data_padrao_iso))
        self.dp_data.pack(fill="x", pady=(2, 10))

        frm_h = ctk.CTkFrame(self.frm_campos, fg_color="transparent")
        frm_h.pack(fill="x", pady=(2, 10))
        frm_h.columnconfigure(0, weight=1)
        frm_h.columnconfigure(1, weight=1)
        ctk.CTkLabel(frm_h, text="Início (HH:MM)", anchor="w",
                     font=corpo_bold(), text_color=PALETA["text"]).grid(
            row=0, column=0, sticky="ew")
        ctk.CTkLabel(frm_h, text="Fim (HH:MM)", anchor="w",
                     font=corpo_bold(), text_color=PALETA["text"]).grid(
            row=0, column=1, sticky="ew", padx=(8, 0))
        self.e_ini = styled_entry(frm_h)
        self.e_ini.insert(0, r.get("hora_inicio", "09:00"))
        self.e_ini.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.e_fim = styled_entry(frm_h)
        self.e_fim.insert(0, r.get("hora_fim", "10:00"))
        self.e_fim.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))

        self._lbl(self.frm_campos, "Avisar (minutos antes)")
        self.cb_aviso = styled_combo(self.frm_campos,
                                     values=["", "5", "10", "15", "30", "60", "120"])
        av = r.get("avisar_minutos_antes")
        self.cb_aviso.set("" if av is None else str(av))
        self.cb_aviso.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Descrição")
        self.tx_desc = styled_textbox(self.frm_campos, height=90)
        self.tx_desc.insert("1.0", r.get("descricao") or "")
        self.tx_desc.pack(fill="x", pady=(2, 0))

    def _campos_lembrete(self):
        r = self.registro or {}
        self._lbl(self.frm_campos, "Título")
        self.e_titulo = styled_entry(self.frm_campos)
        self.e_titulo.insert(0, r.get("titulo", ""))
        self.e_titulo.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Contexto")
        self.var_ctx = ctk.StringVar(value=r.get("contexto", self.app.contexto))
        styled_segmented(self.frm_campos, values=["profissional", "pessoal"],
                         variable=self.var_ctx).pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Data (opcional)")
        inicial = r.get("data_lembrete") if r else self.data_padrao_iso
        self.dp_data = DatePicker(self.frm_campos, valor_inicial=inicial)
        self.dp_data.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Conteúdo")
        self.tx_desc = styled_textbox(self.frm_campos, height=180)
        self.tx_desc.insert("1.0", r.get("conteudo") or "")
        self.tx_desc.pack(fill="both", expand=True, pady=(2, 0))

    def _campos_nota(self):
        r = self.registro or {}
        self._lbl(self.frm_campos, "Título")
        self.e_titulo = styled_entry(self.frm_campos)
        self.e_titulo.insert(0, r.get("titulo", ""))
        self.e_titulo.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Categoria")
        self.cb_cat = styled_combo(
            self.frm_campos,
            values=self.db.listar_categorias_usadas(self.app.user_id))
        self.cb_cat.set(r.get("categoria") or "")
        self.cb_cat.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Contexto")
        self.var_ctx = ctk.StringVar(value=r.get("contexto", self.app.contexto))
        styled_segmented(self.frm_campos, values=["profissional", "pessoal"],
                         variable=self.var_ctx).pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Conteúdo")
        self.tx_desc = styled_textbox(self.frm_campos, height=200)
        self.tx_desc.insert("1.0", r.get("conteudo") or "")
        self.tx_desc.pack(fill="both", expand=True, pady=(2, 0))

    def _campos_ferias(self):
        r = self.registro or {}
        self._lbl(self.frm_campos, "Nome do colaborador")
        self.e_nome = styled_entry(self.frm_campos)
        self.e_nome.insert(0, r.get("nome", ""))
        self.e_nome.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Setor")
        self.cb_setor = styled_combo(
            self.frm_campos,
            values=self.db.listar_setores_usados(self.app.user_id))
        self.cb_setor.set(r.get("setor") or "")
        self.cb_setor.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Data início")
        self.dp_ini = DatePicker(self.frm_campos, valor_inicial=r.get("data_inicio"))
        self.dp_ini.pack(fill="x", pady=(2, 10))
        self._lbl(self.frm_campos, "Data fim")
        self.dp_fim = DatePicker(self.frm_campos, valor_inicial=r.get("data_fim"))
        self.dp_fim.pack(fill="x", pady=(2, 10))
        self._lbl(self.frm_campos, "Vencimento das férias")
        self.dp_venc = DatePicker(self.frm_campos,
                                  valor_inicial=r.get("data_vencimento"))
        self.dp_venc.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Observação")
        self.tx_obs = styled_textbox(self.frm_campos, height=70)
        self.tx_obs.insert("1.0", r.get("observacao") or "")
        self.tx_obs.pack(fill="x", pady=(2, 0))

    def _campos_treinamento(self):
        r = self.registro or {}
        self._lbl(self.frm_campos, "Nome do colaborador")
        self.e_nome = styled_entry(self.frm_campos)
        self.e_nome.insert(0, r.get("nome", ""))
        self.e_nome.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Setor")
        self.cb_setor = styled_combo(
            self.frm_campos,
            values=self.db.listar_setores_usados(self.app.user_id))
        self.cb_setor.set(r.get("setor") or "")
        self.cb_setor.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Nome do treinamento")
        self.e_treino = styled_entry(self.frm_campos)
        self.e_treino.insert(0, r.get("nome_treinamento", ""))
        self.e_treino.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Data início")
        self.dp_ini = DatePicker(self.frm_campos, valor_inicial=r.get("data_inicio"))
        self.dp_ini.pack(fill="x", pady=(2, 10))
        self._lbl(self.frm_campos, "Data fim")
        self.dp_fim = DatePicker(self.frm_campos, valor_inicial=r.get("data_fim"))
        self.dp_fim.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Observação")
        self.tx_obs = styled_textbox(self.frm_campos, height=70)
        self.tx_obs.insert("1.0", r.get("observacao") or "")
        self.tx_obs.pack(fill="x", pady=(2, 0))

    def _campos_documento(self):
        r = self.registro or {}
        self._lbl(self.frm_campos, "Título")
        self.e_titulo = styled_entry(self.frm_campos)
        self.e_titulo.insert(0, r.get("titulo", ""))
        self.e_titulo.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Tipo")
        self.e_tipo = styled_entry(self.frm_campos)
        self.e_tipo.insert(0, r.get("tipo", ""))
        self.e_tipo.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Valor")
        self.e_valor = styled_entry(self.frm_campos)
        self.e_valor.insert(0, r.get("valor", ""))
        self.e_valor.pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Contexto")
        self.var_ctx = ctk.StringVar(value=r.get("contexto", self.app.contexto))
        styled_segmented(self.frm_campos, values=["profissional", "pessoal"],
                         variable=self.var_ctx).pack(fill="x", pady=(2, 10))

        self._lbl(self.frm_campos, "Observação")
        self.tx_obs = styled_textbox(self.frm_campos, height=80)
        self.tx_obs.insert("1.0", r.get("observacao") or "")
        self.tx_obs.pack(fill="x", pady=(2, 0))

    # =================================================== SALVAR / EXCLUIR
    def _salvar(self):
        self.lbl_erro.configure(text="")
        getattr(self, f"_salvar_{self.tipo}")()

    def _ok(self):
        self.on_change()
        self.fechar()

    def _salvar_compromisso(self):
        titulo = self.e_titulo.get().strip()
        if not titulo:
            return self._erro("Informe um título.")
        data_iso = self.dp_data.get_iso()
        if not data_iso:
            return self._erro("Selecione uma data.")
        hi, hf = self.e_ini.get().strip(), self.e_fim.get().strip()
        if not (RX_HORA.match(hi) and RX_HORA.match(hf)):
            return self._erro("Horários no formato HH:MM.")
        if hi >= hf:
            return self._erro("Hora de fim deve ser maior que início.")
        av = self.cb_aviso.get().strip()
        try:
            avisar = int(av) if av else None
        except ValueError:
            return self._erro("Aviso deve ser número de minutos.")

        ignorar = self.registro["id"] if self.registro else None
        conflito = self.db.conflito_horario(self.app.user_id, data_iso, hi, hf,
                                             ignorar_id=ignorar)
        if conflito and not self._conflito_confirmado:
            self.lbl_aviso.configure(
                text=f"⚠ Conflito com '{conflito['titulo']}' "
                     f"({conflito['hora_inicio']}–{conflito['hora_fim']}, "
                     f"{conflito['contexto']})")
            self.btn_salvar.configure(text="Salvar mesmo assim")
            self._conflito_confirmado = True
            return

        ctx = self.var_ctx.get()
        desc = self.tx_desc.get("1.0", "end").strip()
        if self.registro:
            self.db.editar_compromisso(self.registro["id"], titulo, data_iso,
                                       hi, hf, desc, ctx, avisar)
        else:
            self.db.criar_compromisso(self.app.user_id, titulo, data_iso,
                                      hi, hf, desc, ctx, avisar)
        self._ok()

    def _salvar_lembrete(self):
        titulo = self.e_titulo.get().strip()
        if not titulo:
            return self._erro("Informe um título.")
        data_iso = self.dp_data.get_iso()
        conteudo = self.tx_desc.get("1.0", "end").strip()
        ctx = self.var_ctx.get()
        if self.registro:
            self.db.editar_lembrete(self.registro["id"], titulo, conteudo, ctx, data_iso)
        else:
            self.db.criar_lembrete(self.app.user_id, titulo, conteudo, ctx, data_iso)
        self._ok()

    def _salvar_nota(self):
        titulo = self.e_titulo.get().strip()
        if not titulo:
            return self._erro("Informe um título.")
        cat = self.cb_cat.get().strip() or None
        ctx = self.var_ctx.get()
        conteudo = self.tx_desc.get("1.0", "end").strip()
        if self.registro:
            self.db.editar_nota(self.registro["id"], titulo, conteudo, cat, ctx)
        else:
            self.db.criar_nota(self.app.user_id, titulo, conteudo, cat, ctx)
        self._ok()

    def _salvar_ferias(self):
        nome = self.e_nome.get().strip()
        if not nome:
            return self._erro("Informe o nome.")
        setor = self.cb_setor.get().strip() or None
        di, df = self.dp_ini.get_iso(), self.dp_fim.get_iso()
        dv = self.dp_venc.get_iso()
        obs = self.tx_obs.get("1.0", "end").strip() or None
        if self.registro:
            self.db.editar_ferias(self.registro["id"], nome, setor, di, df, dv, obs)
        else:
            self.db.criar_ferias(self.app.user_id, nome, setor, di, df, dv, obs)
        self._ok()

    def _salvar_treinamento(self):
        nome = self.e_nome.get().strip()
        if not nome:
            return self._erro("Informe o nome.")
        setor = self.cb_setor.get().strip() or None
        treino = self.e_treino.get().strip() or None
        di, df = self.dp_ini.get_iso(), self.dp_fim.get_iso()
        obs = self.tx_obs.get("1.0", "end").strip() or None
        if self.registro:
            self.db.editar_treinamento(self.registro["id"], nome, setor, treino,
                                       di, df, obs)
        else:
            self.db.criar_treinamento(self.app.user_id, nome, setor, treino,
                                      di, df, obs)
        self._ok()

    def _salvar_documento(self):
        titulo = self.e_titulo.get().strip()
        if not titulo:
            return self._erro("Informe um título.")
        tipo = self.e_tipo.get().strip() or None
        valor = self.e_valor.get()
        ctx = self.var_ctx.get()
        obs = self.tx_obs.get("1.0", "end").strip() or None
        if self.registro:
            self.db.editar_documento(self.registro["id"], titulo, tipo, valor, obs, ctx)
        else:
            self.db.criar_documento(self.app.user_id, titulo, tipo, valor, obs, ctx)
        self._ok()

    def _toggle_resolvido(self):
        novo = not bool(self.registro.get("resolvido"))
        self.db.set_lembrete_resolvido(self.registro["id"], novo)
        self._ok()

    def _excluir(self):
        if not messagebox.askyesno("Excluir", "Confirma a exclusão?"):
            return
        rid = self.registro["id"]
        fn = {
            "compromisso": self.db.excluir_compromisso,
            "lembrete": self.db.excluir_lembrete,
            "nota": self.db.excluir_nota,
            "ferias": self.db.excluir_ferias,
            "treinamento": self.db.excluir_treinamento,
            "documento": self.db.excluir_documento,
        }[self.tipo]
        fn(rid)
        self._ok()

    def _erro(self, msg):
        self.lbl_erro.configure(text=msg)

    # ----------------------------------------------------------- fechar
    def fechar(self):
        transitions.slide_out_right(self, self.host, width=LARGURA,
                                    on_done=self._destroy_safe)

    def _destroy_safe(self):
        if self.winfo_exists():
            self.destroy()
        self.on_close()
