import customtkinter as ctk
from tkinter import messagebox

from components.ui import PrimaryButton, GhostButton, center_on_parent, styled_entry
from utils.fonts import font, h2, corpo, corpo_bold, caption
from utils.theme import PALETA


class SettingsMenu(ctk.CTkToplevel):
    """Popup ancorado ao botão ⚙ da topbar."""

    def __init__(self, app, anchor_widget):
        super().__init__(app.root)
        self.app = app
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        try:
            self.attributes("-alpha", 0.98)
        except Exception:
            pass

        x = anchor_widget.winfo_rootx() - 180
        y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height() + 4
        self.geometry(f"220x200+{x}+{y}")
        self.configure(fg_color=PALETA["bg"])

        self._build()
        self.bind("<FocusOut>", lambda e: self.destroy())
        self.focus_set()

    def _build(self):
        frm = ctk.CTkFrame(
            self,
            fg_color=PALETA["surface"],
            border_color=PALETA["border_strong"], border_width=1,
            corner_radius=14,
        )
        frm.pack(fill="both", expand=True, padx=4, pady=4)

        tema_label = "🌙  Tema escuro" if self.app.tema == "light" else "☀  Tema claro"
        self._item(frm, tema_label, self._toggle_tema)
        self._item(frm, "🔑  Trocar senha", self._trocar_senha)
        self._item(frm, "ℹ  Sobre", self._sobre)
        self._item(frm, "⏻  Sair", self._sair, perigo=True)

    def _item(self, parent, texto, cmd, perigo=False):
        cor = PALETA["danger"] if perigo else PALETA["text"]
        hover = PALETA["danger_soft"] if perigo else PALETA["hover_subtle"]
        ctk.CTkButton(
            parent, text=texto, anchor="w",
            fg_color="transparent", hover_color=hover,
            text_color=cor, height=38, corner_radius=8,
            font=corpo_bold(),
            cursor="hand2",
            command=lambda: (self.destroy(), cmd()),
        ).pack(fill="x", padx=6, pady=2)

    def _toggle_tema(self):
        novo = "dark" if self.app.tema == "light" else "light"
        self.app.set_tema(novo)

    def _trocar_senha(self):
        TrocarSenhaModal(self.app)

    def _sobre(self):
        messagebox.showinfo(
            "Sobre o TaskPad",
            "TaskPad — Sua agenda local\n"
            "100% offline, dados em %APPDATA%\\TaskPad\\agenda.db\n\n"
            "Esqueceu a senha? Use 'Esqueci minha senha' no login.",
        )

    def _sair(self):
        self.app.logout()


class TrocarSenhaModal(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("Trocar senha")
        center_on_parent(self, app.root, 420, 460)
        self.minsize(400, 420)
        self.transient(app.root)
        self.grab_set()
        self.configure(fg_color=PALETA["bg"])

        ctk.CTkLabel(
            self, text="Trocar senha",
            font=h2(), text_color=PALETA["accent"],
        ).pack(pady=(18, 12))

        frm = ctk.CTkFrame(self, fg_color="transparent")
        frm.pack(fill="both", expand=True, padx=28, pady=(0, 16))

        rod = ctk.CTkFrame(frm, fg_color="transparent")
        rod.pack(side="bottom", fill="x", pady=(8, 0))
        PrimaryButton(rod, "Salvar", command=self._salvar).pack(side="right", padx=(6, 0))
        GhostButton(rod, "Cancelar", command=self.destroy).pack(side="right")

        self.lbl_msg = ctk.CTkLabel(
            frm, text="", text_color=PALETA["danger"], font=caption(),
        )
        self.lbl_msg.pack(side="bottom", fill="x", pady=(4, 4))

        for label, attr in (
            ("Senha atual", "e_atual"),
            ("Nova senha", "e_nova"),
            ("Confirmar nova senha", "e_conf"),
        ):
            ctk.CTkLabel(
                frm, text=label, anchor="w",
                font=corpo_bold(), text_color=PALETA["text"],
            ).pack(fill="x")
            e = styled_entry(frm, show="•")
            e.pack(fill="x", pady=(2, 10))
            setattr(self, attr, e)

        from utils.transitions import fade_in
        fade_in(self)

    def _salvar(self):
        a, n, c = self.e_atual.get(), self.e_nova.get(), self.e_conf.get()
        if not (a and n):
            self.lbl_msg.configure(text="Preencha todos os campos.",
                                   text_color=PALETA["danger"])
            return
        if n != c:
            self.lbl_msg.configure(text="As senhas não coincidem.",
                                   text_color=PALETA["danger"])
            return
        if not self.app.db.trocar_senha(self.app.user_id, a, n):
            self.lbl_msg.configure(text="Senha atual incorreta.",
                                   text_color=PALETA["danger"])
            return
        self.lbl_msg.configure(text="Senha alterada!",
                               text_color=PALETA["accent"])
        self.after(900, self.destroy)
