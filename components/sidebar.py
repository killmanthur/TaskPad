import shutil
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from utils.fonts import font, corpo, corpo_bold, h2
from utils.paths import db_path
from utils.theme import PALETA


MODULOS = [
    ("pagina_principal", "📅  Página Principal"),
    ("agenda_semanal",   "📆  Agenda Semanal"),
    ("importantes",      "⭐  Importantes"),
    ("ferias",           "🌴  Férias"),
    ("treinamentos",     "🎓  Treinamentos"),
    ("lembretes",        "🔔  Lembretes"),
    ("documentos",       "🔒  Documentos"),
    ("campo_livre",      "✏️  Campo Livre"),
]


class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, db, on_nav, on_logout_apos_import):
        super().__init__(
            parent, width=240,
            fg_color=PALETA["sidebar"], corner_radius=0,
        )
        self.pack_propagate(False)
        self.db = db
        self.on_nav = on_nav
        self.on_logout_apos_import = on_logout_apos_import
        self._botoes = {}
        self._build()

    def _build(self):
        # Logo
        ctk.CTkLabel(
            self, text="TaskPad",
            font=h2(),
            text_color=PALETA["sidebar_text"],
        ).pack(pady=(22, 28))

        # Navegação
        for key, label in MODULOS:
            b = ctk.CTkButton(
                self, text=label, anchor="w",
                fg_color="transparent",
                hover_color=PALETA["sidebar_hover"],
                text_color=PALETA["sidebar_text"],
                height=42, corner_radius=10,
                font=corpo_bold(),
                cursor="hand2",
                command=lambda k=key: self._click(k),
            )
            b.pack(fill="x", padx=12, pady=2)
            self._botoes[key] = b

        # Rodapé
        rod = ctk.CTkFrame(self, fg_color="transparent")
        rod.pack(side="bottom", fill="x", padx=12, pady=14)

        ctk.CTkButton(
            rod, text="⬆  Exportar backup",
            fg_color="#FFFFFF",
            hover_color=PALETA["accent_soft"],
            text_color=PALETA["accent_hover"],
            font=corpo_bold(),
            border_color="#FFFFFF", border_width=1,
            height=38, corner_radius=10,
            cursor="hand2",
            command=self._exportar_backup,
        ).pack(fill="x", pady=3)

        ctk.CTkButton(
            rod, text="⬇  Importar backup",
            fg_color="transparent",
            hover_color=PALETA["sidebar_hover"],
            text_color=PALETA["sidebar_text"],
            border_color="#FFFFFF", border_width=1,
            font=corpo_bold(),
            height=38, corner_radius=10,
            cursor="hand2",
            command=self._importar_backup,
        ).pack(fill="x", pady=3)

    def _click(self, key):
        for k, b in self._botoes.items():
            b.configure(fg_color=PALETA["accent"] if k == key else "transparent")
        self.on_nav(key)

    def set_ativo(self, key):
        for k, b in self._botoes.items():
            b.configure(fg_color=PALETA["accent"] if k == key else "transparent")

    def _exportar_backup(self):
        nome = f"agenda_backup_{datetime.now().strftime('%Y%m%d')}.db"
        destino = filedialog.asksaveasfilename(
            defaultextension=".db",
            initialfile=nome,
            filetypes=[("Banco SQLite", "*.db"), ("Todos", "*.*")],
            title="Salvar backup como",
        )
        if not destino:
            return
        try:
            shutil.copy2(db_path(), destino)
            messagebox.showinfo("Backup", f"Backup salvo em:\n{destino}")
        except Exception as ex:
            messagebox.showerror("Backup", f"Falha ao salvar:\n{ex}")

    def _importar_backup(self):
        if not messagebox.askyesno(
            "Importar backup",
            "Isso substituirá todos os dados atuais. Deseja continuar?",
        ):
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
            "Backup restaurado. A aplicação retornará à tela de login.",
        )
        self.on_logout_apos_import()
