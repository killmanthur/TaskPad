import customtkinter as ctk

from components.ui import PrimaryButton, styled_entry, with_shadow
from utils.fonts import font, titulo, caption, corpo_bold
from utils.theme import PALETA


class CadastroInicialWindow(ctk.CTk):
    """Tela de cadastro do primeiro usuário do sistema."""

    def __init__(self, db, on_success):
        super().__init__()
        self.db = db
        self.on_success = on_success

        self.title("TaskPad — Primeiro acesso")
        self.geometry("480x640")
        self.resizable(False, False)
        self._centralizar(480, 640)
        self.configure(fg_color=PALETA["bg"])
        from utils.paths import aplicar_icone
        aplicar_icone(self)
        self._build_ui()

    def _centralizar(self, w, h):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build_ui(self):
        shadow, card = with_shadow(self, padx=4, pady=4)
        shadow.place(relx=0.5, rely=0.5, anchor="c", relwidth=0.88, relheight=0.94)

        cont = ctk.CTkFrame(card, fg_color="transparent")
        cont.pack(expand=True, fill="both", padx=32, pady=24)

        ctk.CTkLabel(
            cont, text="TaskPad", font=titulo(),
            text_color=PALETA["accent"],
        ).pack(pady=(4, 2))
        ctk.CTkLabel(
            cont, text="Bem-vindo! Crie seu usuário",
            font=caption(), text_color=PALETA["text_muted"],
        ).pack(pady=(0, 24))

        for label, attr, show in (
            ("Nome de exibição", "e_nome", None),
            ("Usuário (login)", "e_user", None),
            ("Senha", "e_senha", "•"),
            ("Confirmar senha", "e_conf", "•"),
        ):
            ctk.CTkLabel(
                cont, text=label, anchor="w",
                font=corpo_bold(), text_color=PALETA["text"],
            ).pack(fill="x")
            e = styled_entry(cont, show=show if show else "")
            e.pack(fill="x", pady=(2, 12))
            setattr(self, attr, e)

        self.lbl_erro = ctk.CTkLabel(
            cont, text="", text_color=PALETA["danger"], font=caption(),
        )
        self.lbl_erro.pack(fill="x", pady=(4, 4))

        PrimaryButton(
            cont, text="Criar usuário",
            command=self._criar,
            height=44, font=font(14, "bold"),
        ).pack(fill="x", pady=(10, 0))

    def _criar(self):
        nome = self.e_nome.get().strip()
        user = self.e_user.get().strip()
        senha = self.e_senha.get()
        conf = self.e_conf.get()
        if not (nome and user and senha):
            self.lbl_erro.configure(text="Preencha todos os campos.")
            return
        if senha != conf:
            self.lbl_erro.configure(text="As senhas não coincidem.")
            return
        try:
            self.db.criar_usuario(user, senha, nome)
        except Exception as ex:
            self.lbl_erro.configure(text=f"Erro: {ex}")
            return
        self.destroy()
        self.on_success()
