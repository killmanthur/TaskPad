import re
from datetime import datetime, date

import customtkinter as ctk

from components.date_picker import DatePicker
from components.ui import (
    PrimaryButton, GhostButton, center_on_parent,
    styled_entry, styled_textbox, styled_combo, styled_segmented,
)
from utils.fonts import font, h2, corpo_bold, caption
from utils.locale_pt import iso
from utils.theme import PALETA


RX_HORA = re.compile(r"^\d{2}:\d{2}$")


class ModalLancamento(ctk.CTkToplevel):
    """Cria/edita Compromisso ou Lembrete."""

    def __init__(self, app, data_padrao=None, tipo="compromisso",
                 registro=None, modo=None, on_saved=None):
        super().__init__(app.root)
        self.app = app
        self.db = app.db
        self.user_id = app.user_id
        self.on_saved = on_saved or (lambda: None)
        self.registro = registro
        self.modo_fixo = modo

        if registro:
            self.tipo = "compromisso" if "hora_inicio" in registro else "lembrete"
        else:
            self.tipo = tipo

        if isinstance(data_padrao, date):
            self.data_padrao_iso = iso(data_padrao)
        elif isinstance(data_padrao, str):
            self.data_padrao_iso = data_padrao
        else:
            self.data_padrao_iso = iso(date.today())

        self.title("Editar" if registro else "Novo lançamento")
        center_on_parent(self, app.root, 520, 700)
        self.minsize(500, 600)
        self.transient(app.root)
        self.grab_set()
        self.configure(fg_color=PALETA["bg"])

        self._build()
        self._render_campos()
        from utils.transitions import fade_in
        fade_in(self)

    def _build(self):
        ctk.CTkLabel(
            self,
            text="Editar lançamento" if self.registro else "Novo lançamento",
            font=h2(), text_color=PALETA["accent"],
        ).pack(pady=(18, 12))

        self.cont = ctk.CTkFrame(self, fg_color="transparent")
        self.cont.pack(fill="both", expand=True, padx=24, pady=(0, 14))

        # ============ RODAPÉ (ancora primeiro para nunca sumir) ============
        frm_btn = ctk.CTkFrame(self.cont, fg_color="transparent")
        frm_btn.pack(side="bottom", fill="x", pady=(10, 0))
        self.btn_save = PrimaryButton(frm_btn, "Salvar", command=self._salvar)
        self.btn_save.pack(side="right", padx=(6, 0))
        GhostButton(frm_btn, "Cancelar", command=self.destroy).pack(side="right")

        self.lbl_erro = ctk.CTkLabel(
            self.cont, text="", text_color=PALETA["danger"], font=caption(),
        )
        self.lbl_erro.pack(side="bottom", fill="x", pady=(2, 4))

        self.lbl_aviso = ctk.CTkLabel(
            self.cont, text="", text_color=PALETA["accent"],
            font=caption(), wraplength=440, justify="left",
        )
        self.lbl_aviso.pack(side="bottom", fill="x", pady=(2, 0))

        # ============ ÁREA DE CAMPOS (cresce do topo para baixo) ============
        if not self.modo_fixo and not self.registro:
            ctk.CTkLabel(
                self.cont, text="Tipo", anchor="w",
                font=corpo_bold(), text_color=PALETA["text"],
            ).pack(fill="x")
            self.var_tipo = ctk.StringVar(value=self.tipo)
            styled_segmented(
                self.cont, values=["compromisso", "lembrete"],
                variable=self.var_tipo,
                command=lambda _: self._mudar_tipo(),
            ).pack(fill="x", pady=(4, 12))

        ctk.CTkLabel(
            self.cont, text="Contexto", anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        ctx_atual = (self.registro or {}).get("contexto", self.app.contexto)
        self.var_ctx = ctk.StringVar(value=ctx_atual)
        styled_segmented(
            self.cont, values=["profissional", "pessoal"], variable=self.var_ctx,
        ).pack(fill="x", pady=(4, 12))

        self.frm_dyn = ctk.CTkFrame(self.cont, fg_color="transparent")
        self.frm_dyn.pack(fill="both", expand=True)

    def _mudar_tipo(self):
        self.tipo = self.var_tipo.get()
        self._render_campos()

    def _render_campos(self):
        for w in self.frm_dyn.winfo_children():
            w.destroy()
        if self.tipo == "compromisso":
            self._render_compromisso()
        else:
            self._render_lembrete()

    def _label(self, parent, texto):
        ctk.CTkLabel(
            parent, text=texto, anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")

    def _render_compromisso(self):
        r = self.registro or {}
        self._label(self.frm_dyn, "Título")
        self.e_titulo = styled_entry(self.frm_dyn)
        self.e_titulo.insert(0, r.get("titulo", ""))
        self.e_titulo.pack(fill="x", pady=(2, 10))

        self._label(self.frm_dyn, "Data")
        self.dp_data = DatePicker(
            self.frm_dyn, valor_inicial=r.get("data", self.data_padrao_iso),
        )
        self.dp_data.pack(fill="x", pady=(2, 10))

        frm_h = ctk.CTkFrame(self.frm_dyn, fg_color="transparent")
        frm_h.pack(fill="x", pady=(2, 10))
        frm_h.columnconfigure(0, weight=1)
        frm_h.columnconfigure(1, weight=1)
        ctk.CTkLabel(
            frm_h, text="Início (HH:MM)", anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            frm_h, text="Fim (HH:MM)", anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self.e_ini = styled_entry(frm_h)
        self.e_ini.insert(0, r.get("hora_inicio", "09:00"))
        self.e_ini.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.e_fim = styled_entry(frm_h)
        self.e_fim.insert(0, r.get("hora_fim", "10:00"))
        self.e_fim.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 0))

        self._label(self.frm_dyn, "Avisar (minutos antes)")
        self.cb_aviso = styled_combo(
            self.frm_dyn, values=["", "5", "10", "15", "30", "60", "120"],
        )
        atual_av = r.get("avisar_minutos_antes")
        self.cb_aviso.set("" if atual_av is None else str(atual_av))
        self.cb_aviso.pack(fill="x", pady=(2, 10))

        self._label(self.frm_dyn, "Descrição")
        self.tx_desc = styled_textbox(self.frm_dyn, height=80)
        self.tx_desc.insert("1.0", r.get("descricao") or "")
        self.tx_desc.pack(fill="x", pady=(2, 0))

        self.btn_save.configure(text="Salvar")

    def _render_lembrete(self):
        r = self.registro or {}
        self._label(self.frm_dyn, "Título")
        self.e_titulo = styled_entry(self.frm_dyn)
        self.e_titulo.insert(0, r.get("titulo", ""))
        self.e_titulo.pack(fill="x", pady=(2, 10))

        self._label(self.frm_dyn, "Data (opcional)")
        if r:
            inicial = r.get("data_lembrete")
        else:
            inicial = self.data_padrao_iso
        self.dp_data = DatePicker(self.frm_dyn, valor_inicial=inicial)
        self.dp_data.pack(fill="x", pady=(2, 10))

        self._label(self.frm_dyn, "Conteúdo")
        self.tx_desc = styled_textbox(self.frm_dyn, height=200)
        self.tx_desc.insert("1.0", r.get("conteudo") or "")
        self.tx_desc.pack(fill="both", expand=True, pady=(2, 0))

    def _salvar(self):
        self.lbl_erro.configure(text="")
        if self.tipo == "compromisso":
            self._salvar_compromisso()
        else:
            self._salvar_lembrete()

    def _salvar_compromisso(self):
        titulo = self.e_titulo.get().strip()
        if not titulo:
            self.lbl_erro.configure(text="Informe um título.")
            return
        data_iso = self.dp_data.get_iso()
        if not data_iso:
            self.lbl_erro.configure(text="Selecione uma data.")
            return
        hi = self.e_ini.get().strip()
        hf = self.e_fim.get().strip()
        if not (RX_HORA.match(hi) and RX_HORA.match(hf)):
            self.lbl_erro.configure(text="Horários no formato HH:MM.")
            return
        if hi >= hf:
            self.lbl_erro.configure(text="Hora de fim deve ser maior que início.")
            return

        av = self.cb_aviso.get().strip()
        try:
            avisar = int(av) if av else None
        except ValueError:
            self.lbl_erro.configure(text="Aviso deve ser número de minutos.")
            return

        ignorar = self.registro["id"] if self.registro else None
        conflito = self.db.conflito_horario(
            self.user_id, data_iso, hi, hf, ignorar_id=ignorar,
        )
        if conflito and self.btn_save.cget("text") != "Salvar mesmo assim":
            self.lbl_aviso.configure(
                text=f"⚠ Conflito com '{conflito['titulo']}' "
                     f"({conflito['hora_inicio']}–{conflito['hora_fim']}, "
                     f"{conflito['contexto']})"
            )
            self.btn_save.configure(text="Salvar mesmo assim")
            return

        contexto = self.var_ctx.get()
        descricao = self.tx_desc.get("1.0", "end").strip()
        if self.registro:
            self.db.editar_compromisso(
                self.registro["id"], titulo, data_iso, hi, hf,
                descricao, contexto, avisar,
            )
        else:
            self.db.criar_compromisso(
                self.user_id, titulo, data_iso, hi, hf,
                descricao, contexto, avisar,
            )
        self.on_saved()
        self.destroy()

    def _salvar_lembrete(self):
        titulo = self.e_titulo.get().strip()
        if not titulo:
            self.lbl_erro.configure(text="Informe um título.")
            return
        data_iso_val = self.dp_data.get_iso()  # pode ser None
        conteudo = self.tx_desc.get("1.0", "end").strip()
        contexto = self.var_ctx.get()
        if self.registro:
            self.db.editar_lembrete(
                self.registro["id"], titulo, conteudo, contexto, data_iso_val,
            )
        else:
            self.db.criar_lembrete(
                self.user_id, titulo, conteudo, contexto, data_iso_val,
            )
        self.on_saved()
        self.destroy()
