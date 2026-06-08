import shutil
from tkinter import filedialog, messagebox

import customtkinter as ctk

from components.ui import PrimaryButton, GhostButton, styled_entry, with_shadow
from utils.auth_constants import validar_master
from utils.fonts import font, titulo, caption, corpo_bold
from utils.paths import aplicar_icone, db_path
from utils.theme import PALETA


class AtivacaoWindow(ctk.CTk):
    """Gate de ativação exibido na PRIMEIRA execução (antes de criar o DB).

    Exige a senha de administração para liberar a criação do banco e o
    cadastro do primeiro usuário — impede que cópias da ferramenta sejam
    instaladas/usadas por terceiros sem autorização.

    Também permite, na troca de PC, importar um backup já existente: com a
    senha correta, escolhe-se um .db válido e o app já abre com os dados.
    """

    def __init__(self, on_success, on_import=None):
        super().__init__()
        self.on_success = on_success
        self.on_import = on_import or (lambda: None)
        self.title("TaskPad — Ativação")
        self.geometry("460x600")
        self.resizable(False, False)
        self._centralizar(460, 600)
        self.configure(fg_color=PALETA["bg"])
        aplicar_icone(self)
        self._build()

    def _centralizar(self, w, h):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self):
        shadow, card = with_shadow(self, padx=4, pady=4)
        shadow.place(relx=0.5, rely=0.5, anchor="c", relwidth=0.86, relheight=0.9)

        cont = ctk.CTkFrame(card, fg_color="transparent")
        cont.pack(expand=True, fill="both", padx=32, pady=28)

        ctk.CTkLabel(
            cont, text="TaskPad", font=titulo(), text_color=PALETA["accent"],
        ).pack(pady=(12, 2))
        ctk.CTkLabel(
            cont, text="Ativação necessária",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(pady=(4, 2))
        ctk.CTkLabel(
            cont,
            text=("Esta é a primeira execução neste computador.\n"
                  "Informe a senha de administração para ativar."),
            font=caption(), text_color=PALETA["text_muted"],
            justify="center",
        ).pack(pady=(0, 26))

        ctk.CTkLabel(
            cont, text="Senha de administração", anchor="w",
            font=corpo_bold(), text_color=PALETA["text"],
        ).pack(fill="x")
        self.entry = styled_entry(cont, show="•")
        self.entry.pack(fill="x", pady=(4, 14))
        self.entry.bind("<Return>", lambda e: self._ativar())
        self.entry.focus()

        self.lbl_erro = ctk.CTkLabel(
            cont, text="", text_color=PALETA["danger"], font=caption(),
        )
        self.lbl_erro.pack(fill="x", pady=(0, 6))

        PrimaryButton(
            cont, "Ativar e criar usuário", command=self._ativar,
            height=44, font=font(14, "bold"),
        ).pack(fill="x", pady=(4, 8))

        GhostButton(
            cont, "⬇  Importar backup", command=self._importar,
            height=42,
        ).pack(fill="x")
        ctk.CTkLabel(
            cont,
            text="Trocou de PC? Importe seu backup e abra com os dados.",
            font=caption(), text_color=PALETA["text_muted"],
            justify="center",
        ).pack(pady=(8, 0))

    def _senha_ok(self) -> bool:
        senha = self.entry.get()
        if not senha:
            self.lbl_erro.configure(text="Informe a senha de administração.")
            return False
        if not validar_master(senha):
            self.lbl_erro.configure(text="Senha de administração incorreta.")
            self.entry.delete(0, "end")
            return False
        return True

    def _ativar(self):
        if not self._senha_ok():
            return
        self.destroy()
        self.on_success()

    def _importar(self):
        if not self._senha_ok():
            return
        origem = filedialog.askopenfilename(
            title="Selecionar arquivo de backup",
            filetypes=[("Banco SQLite", "*.db"), ("Todos", "*.*")],
        )
        if not origem:
            return
        from database.db_manager import DBManager
        if not DBManager.validar_arquivo_db(origem):
            messagebox.showerror(
                "Importar backup",
                "Arquivo inválido — não é um banco TaskPad reconhecido.",
            )
            return
        try:
            shutil.copy2(origem, db_path())
        except Exception as ex:
            messagebox.showerror("Importar backup", f"Falha ao importar:\n{ex}")
            return
        messagebox.showinfo(
            "Importar backup",
            "Backup restaurado. O TaskPad abrirá com seus dados.",
        )
        self.destroy()
        self.on_import()
