import customtkinter as ctk

from components.ui import (
    PrimaryButton, GhostButton, center_on_parent,
    styled_entry, styled_check, with_shadow,
)
from utils.fonts import font, titulo, corpo, caption, corpo_bold
from utils.theme import PALETA


class LoginWindow(ctk.CTk):
    """Tela de login: 460x600, não redimensionável."""

    def __init__(self, db, on_success):
        super().__init__()
        self.db = db
        self.on_success = on_success

        self.title("TaskPad — Entrar")
        self.geometry("460x600")
        self.resizable(False, False)
        self._centralizar(460, 600)
        self.configure(fg_color=PALETA["bg"])
        from utils.paths import aplicar_icone
        aplicar_icone(self)

        self._build_ui()

        ult = self.db.get_lembrar_login()
        if ult:
            self.entry_user.insert(0, ult)
            self.var_lembrar.set(True)
            self.entry_senha.focus()
        else:
            self.entry_user.focus()

    def _centralizar(self, w, h):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build_ui(self):
        # Card central com sombra simulada
        shadow, card = with_shadow(self, padx=4, pady=4)
        shadow.place(relx=0.5, rely=0.5, anchor="c", relwidth=0.86, relheight=0.92)

        cont = ctk.CTkFrame(card, fg_color="transparent")
        cont.pack(expand=True, fill="both", padx=32, pady=28)

        # Logo
        ctk.CTkLabel(
            cont, text="TaskPad",
            font=titulo(),
            text_color=PALETA["accent"],
        ).pack(pady=(8, 2))
        ctk.CTkLabel(
            cont, text="Sua agenda local",
            font=caption(),
            text_color=PALETA["text_muted"],
        ).pack(pady=(0, 28))

        # Username
        ctk.CTkLabel(
            cont, text="Usuário", anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        self.entry_user = styled_entry(cont)
        self.entry_user.pack(fill="x", pady=(4, 14))

        # Senha
        ctk.CTkLabel(
            cont, text="Senha", anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        self.entry_senha = styled_entry(cont, show="•")
        self.entry_senha.pack(fill="x", pady=(4, 14))
        self.entry_senha.bind("<Return>", lambda e: self._entrar())

        # Lembrar
        self.var_lembrar = ctk.BooleanVar(value=False)
        styled_check(cont, "Lembrar usuário", self.var_lembrar).pack(
            anchor="w", pady=(2, 18)
        )

        # Erro
        self.lbl_erro = ctk.CTkLabel(
            cont, text="", text_color=PALETA["danger"], font=caption(),
        )
        self.lbl_erro.pack(fill="x", pady=(0, 6))

        # Entrar
        PrimaryButton(
            cont, text="Entrar", command=self._entrar,
            height=44, font=font(14, "bold"),
        ).pack(fill="x", pady=(4, 10))

        # Esqueci minha senha
        link = ctk.CTkLabel(
            cont, text="Esqueci minha senha",
            text_color=PALETA["accent"],
            font=font(12, "normal"),
            cursor="hand2",
        )
        link.pack(pady=(2, 0))
        link.bind("<Button-1>", lambda e: self._abrir_recuperar())

    def _entrar(self):
        u = self.entry_user.get().strip()
        s = self.entry_senha.get()
        if not u or not s:
            self.lbl_erro.configure(text="Informe usuário e senha.")
            return
        uid = self.db.validar_login(u, s)
        if not uid:
            self.lbl_erro.configure(text="Usuário ou senha inválidos.")
            return
        self.db.set_lembrar_login(uid, self.var_lembrar.get())
        self.db.set_ultimo_acesso(uid)
        self.destroy()
        self.on_success(uid)

    def _abrir_recuperar(self):
        RecuperarSenhaModal(self, self.db)


class RecuperarSenhaModal(ctk.CTkToplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.title("Recuperar senha")
        center_on_parent(self, parent, 440, 540)
        self.minsize(420, 500)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color=PALETA["bg"])

        ctk.CTkLabel(
            self, text="Recuperar senha",
            font=font(20, "bold"), text_color=PALETA["accent"],
        ).pack(pady=(22, 4))
        ctk.CTkLabel(
            self, text="Informe a senha mestra de administração",
            text_color=PALETA["text_muted"], font=caption(),
        ).pack(pady=(0, 14))

        frm = ctk.CTkFrame(self, fg_color="transparent")
        frm.pack(fill="both", expand=True, padx=32, pady=(0, 16))

        # Botões ancorados no rodapé (não somem se conteúdo crescer)
        rod = ctk.CTkFrame(frm, fg_color="transparent")
        rod.pack(side="bottom", fill="x", pady=(8, 0))
        PrimaryButton(rod, "Redefinir", command=self._resetar).pack(
            side="right", padx=(6, 0))
        GhostButton(rod, "Cancelar", command=self.destroy).pack(side="right")

        self.lbl_msg = ctk.CTkLabel(frm, text="",
                                    text_color=PALETA["danger"], font=caption())
        self.lbl_msg.pack(side="bottom", fill="x", pady=(4, 4))

        for label, attr, show in (
            ("Usuário", "e_user", None),
            ("Senha mestra", "e_master", "•"),
            ("Nova senha", "e_nova", "•"),
            ("Confirmar nova senha", "e_conf", "•"),
        ):
            ctk.CTkLabel(
                frm, text=label, anchor="w",
                font=corpo_bold(), text_color=PALETA["text"],
            ).pack(fill="x")
            e = styled_entry(frm, show=show if show else "")
            e.pack(fill="x", pady=(2, 10))
            setattr(self, attr, e)

        from utils.transitions import fade_in
        fade_in(self)

    def _resetar(self):
        u = self.e_user.get().strip()
        m = self.e_master.get()
        n = self.e_nova.get()
        c = self.e_conf.get()
        if not (u and m and n):
            self.lbl_msg.configure(text="Preencha todos os campos.",
                                   text_color=PALETA["danger"])
            return
        if n != c:
            self.lbl_msg.configure(text="As senhas não coincidem.",
                                   text_color=PALETA["danger"])
            return
        if self.db.resetar_senha_com_master(u, m, n):
            self.lbl_msg.configure(
                text="Senha redefinida! Faça login com a nova senha.",
                text_color=PALETA["accent"],
            )
            self.after(1500, self.destroy)
        else:
            self.lbl_msg.configure(
                text="Usuário ou senha mestra incorretos.",
                text_color=PALETA["danger"],
            )
