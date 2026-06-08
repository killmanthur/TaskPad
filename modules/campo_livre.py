from tkinter import messagebox

import customtkinter as ctk

from components.ui import PrimaryButton, DangerGhost, styled_entry, styled_textbox
from utils.fonts import font, h2, corpo, corpo_bold, caption
from utils.theme import PALETA


class CampoLivre(ctk.CTkFrame):
    """Editor de rascunhos com auto-save (debounce 2s)."""

    DEBOUNCE_MS = 2000

    def __init__(self, parent, app):
        super().__init__(
            parent, fg_color=PALETA["surface"],
            border_color=PALETA["border"], border_width=1,
            corner_radius=14,
        )
        self.app = app
        self.rascunho_atual = None
        self._dirty = False
        self._save_after = None
        self._build()
        self._render_lista()

    def _build(self):
        esq = ctk.CTkFrame(
            self, fg_color=PALETA["surface_alt"],
            corner_radius=12, width=260,
        )
        esq.pack(side="left", fill="y", padx=(12, 6), pady=12)
        esq.pack_propagate(False)

        topo = ctk.CTkFrame(esq, fg_color="transparent")
        topo.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(
            topo, text="Rascunhos", font=h2(),
            text_color=PALETA["accent"],
        ).pack(side="left")
        PrimaryButton(
            topo, "+ Novo", command=self._novo,
            width=80, height=32,
        ).pack(side="right")

        self.lista_scroll = ctk.CTkScrollableFrame(esq, fg_color="transparent")
        self.lista_scroll.pack(fill="both", expand=True, padx=6, pady=4)

        dir_ = ctk.CTkFrame(self, fg_color="transparent")
        dir_.pack(side="right", fill="both", expand=True, padx=(6, 12), pady=12)

        top = ctk.CTkFrame(dir_, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))

        self.e_titulo = styled_entry(
            top, font=font(18, "bold"),
            placeholder_text="Título do rascunho...",
        )
        self.e_titulo.pack(side="left", fill="x", expand=True)
        self.e_titulo.bind("<KeyRelease>", lambda e: self._on_change())

        self.lbl_status = ctk.CTkLabel(
            top, text="", text_color=PALETA["text_muted"],
            font=caption(), width=160,
        )
        self.lbl_status.pack(side="right", padx=8)

        DangerGhost(top, "🗑 Excluir", command=self._excluir,
                    width=110, height=38).pack(side="right", padx=6)

        self.tx = styled_textbox(dir_, font=corpo())
        self.tx.pack(fill="both", expand=True)
        self.tx.bind("<KeyRelease>", lambda e: self._on_change())

        self._mostrar_vazio()

    def _mostrar_vazio(self):
        self.e_titulo.configure(state="disabled")
        self.tx.configure(state="disabled")

    def _ativar_editor(self):
        self.e_titulo.configure(state="normal")
        self.tx.configure(state="normal")

    def _render_lista(self):
        for w in self.lista_scroll.winfo_children():
            w.destroy()
        regs = self.app.db.listar_rascunhos(
            self.app.user_id, contexto=self.app.contexto,
        )
        if not regs:
            ctk.CTkLabel(
                self.lista_scroll,
                text="Nenhum rascunho.\nClique em + Novo.",
                text_color=PALETA["text_muted"], font=corpo(),
                wraplength=200, justify="center",
            ).pack(pady=24)
        for r in regs:
            self._item(r)

    def _item(self, r):
        sel = self.rascunho_atual and self.rascunho_atual["id"] == r["id"]
        ctk.CTkButton(
            self.lista_scroll,
            text=r["titulo"][:28] or "Sem título",
            anchor="w", height=40, corner_radius=8,
            fg_color=PALETA["accent"] if sel else PALETA["surface"],
            text_color="#FFFFFF" if sel else PALETA["text"],
            hover_color=PALETA["accent_soft"] if not sel else PALETA["accent_hover"],
            border_color=PALETA["border"], border_width=1 if not sel else 0,
            font=corpo_bold(),
            cursor="hand2",
            command=lambda x=r: self._abrir(x),
        ).pack(fill="x", pady=2)

    def _novo(self):
        self._salvar_se_dirty()
        rid = self.app.db.criar_rascunho(
            self.app.user_id, "Sem título", "", self.app.contexto,
        )
        regs = self.app.db.listar_rascunhos(
            self.app.user_id, contexto=self.app.contexto)
        novo = next((r for r in regs if r["id"] == rid), None)
        if novo:
            self._abrir(novo)
        self._render_lista()

    def _abrir(self, r):
        self._salvar_se_dirty()
        self.rascunho_atual = r
        self._ativar_editor()
        self.e_titulo.delete(0, "end")
        self.e_titulo.insert(0, r.get("titulo") or "")
        self.tx.delete("1.0", "end")
        self.tx.insert("1.0", r.get("conteudo") or "")
        self._dirty = False
        self.lbl_status.configure(text="✓ Salvo")
        self._render_lista()

    def _on_change(self):
        if self.rascunho_atual is None:
            return
        self._dirty = True
        self.lbl_status.configure(text="Editando…")
        if self._save_after:
            self.after_cancel(self._save_after)
        self._save_after = self.after(self.DEBOUNCE_MS, self._salvar)

    def _salvar(self):
        if self.rascunho_atual is None or not self._dirty:
            return
        titulo = self.e_titulo.get().strip() or "Sem título"
        conteudo = self.tx.get("1.0", "end").rstrip()
        self.app.db.atualizar_rascunho(self.rascunho_atual["id"], titulo, conteudo)
        self.rascunho_atual["titulo"] = titulo
        self._dirty = False
        self.lbl_status.configure(text="✓ Salvo automaticamente")
        self._render_lista()

    def _salvar_se_dirty(self):
        if self._save_after:
            self.after_cancel(self._save_after)
            self._save_after = None
        if self._dirty:
            self._salvar()

    def _excluir(self):
        if self.rascunho_atual is None:
            return
        if not messagebox.askyesno(
            "Excluir", f"Excluir rascunho '{self.rascunho_atual['titulo']}'?"
        ):
            return
        self.app.db.excluir_rascunho(self.rascunho_atual["id"])
        self.rascunho_atual = None
        self._dirty = False
        self.e_titulo.delete(0, "end")
        self.tx.delete("1.0", "end")
        self._mostrar_vazio()
        self.lbl_status.configure(text="")
        self._render_lista()

    def on_context_change(self, _):
        self._salvar_se_dirty()
        self.rascunho_atual = None
        self.e_titulo.delete(0, "end")
        self.tx.delete("1.0", "end")
        self._mostrar_vazio()
        self.lbl_status.configure(text="")
        self._render_lista()

    def recarregar(self):
        self._render_lista()

    def on_close(self):
        self._salvar_se_dirty()
