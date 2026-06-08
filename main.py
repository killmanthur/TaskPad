"""TaskPad — desktop. Ponto de entrada.

Fluxo: cadastro inicial (se nenhum usuário) → login → janela principal.
"""
import customtkinter as ctk

from components.cadastro_inicial import CadastroInicialWindow
from components.login import LoginWindow
from components.sidebar import Sidebar
from components.topbar import Topbar
from database.db_manager import DBManager
from modules.agenda_semanal import AgendaSemanal
from modules.campo_livre import CampoLivre
from modules.documentos import Documentos
from modules.ferias import Ferias
from modules.importantes import Importantes
from modules.lembretes import Lembretes
from modules.pagina_principal import PaginaPrincipal
from modules.treinamentos import Treinamentos
from utils import fonts
from utils.notifier import Notifier
from utils.theme import PALETA


MAPA_MODULOS = {
    "pagina_principal": PaginaPrincipal,
    "agenda_semanal": AgendaSemanal,
    "importantes": Importantes,
    "ferias": Ferias,
    "treinamentos": Treinamentos,
    "lembretes": Lembretes,
    "documentos": Documentos,
    "campo_livre": CampoLivre,
}


class TaskPadApp:
    """Orquestra ciclo de vida do app (db, telas, notifier)."""

    def __init__(self):
        # DB criado apenas após o gate de ativação (1ª execução).
        self.db = None
        self.user_id: int | None = None
        self.contexto: str = "profissional"
        self.tema: str = "light"
        self.root: ctk.CTk | None = None
        self.modulo_atual = None
        self.modulo_atual_key: str = "pagina_principal"
        self.notifier = Notifier(
            None,
            get_user_id=lambda: self.user_id,
            get_ativo=lambda: self.root is not None,
        )

    # =================================================== fluxo de telas
    def iniciar(self):
        import os
        from utils.paths import db_path
        primeira_vez = not os.path.exists(db_path())
        if primeira_vez:
            # Gate de ativação ANTES de criar o banco de dados.
            from components.ativacao import AtivacaoWindow
            AtivacaoWindow(
                on_success=self._pos_ativacao,
                on_import=self._pos_import,
            ).mainloop()
        else:
            self.db = DBManager()
            self.notifier.db = self.db
            self._rotear_inicial()

    def _pos_ativacao(self):
        # Ativação OK → cria o DB e segue para o cadastro inicial.
        self.db = DBManager()
        self.notifier.db = self.db
        self._rotear_inicial()

    def _pos_import(self):
        # Backup já copiado para db_path pela tela de ativação → abre os dados.
        self.db = DBManager()
        self.notifier.db = self.db
        self._rotear_inicial()

    def _rotear_inicial(self):
        if not self.db.existe_algum_usuario():
            CadastroInicialWindow(self.db, on_success=self._abrir_login).mainloop()
        else:
            self._abrir_login()

    def _abrir_login(self):
        win = LoginWindow(self.db, on_success=self._on_login_ok)
        win.mainloop()

    def _on_login_ok(self, user_id: int):
        self.user_id = user_id
        prefs = self.db.get_preferencias(user_id)
        self.contexto = prefs["ultimo_contexto"]
        self.tema = prefs["tema"]
        ctk.set_appearance_mode(self.tema)
        self._abrir_principal()

    def _abrir_principal(self):
        self.root = JanelaPrincipal(self)
        self.notifier.start()
        self.root.protocol("WM_DELETE_WINDOW", self._encerrar)
        self.root.mainloop()

    def _encerrar(self):
        self.notifier.stop()
        if self.modulo_atual and hasattr(self.modulo_atual, "on_close"):
            try:
                self.modulo_atual.on_close()
            except Exception:
                pass
        if self.root is not None:
            self.root.destroy()
            self.root = None

    # =================================================== sessão
    def logout(self):
        self.notifier.stop()
        if self.root is not None:
            self.root.destroy()
            self.root = None
        self.user_id = None
        self._abrir_login()

    def reiniciar_apos_import(self):
        self.notifier.stop()
        self.db = DBManager()
        self.notifier.db = self.db
        if self.root is not None:
            self.root.destroy()
            self.root = None
        self.user_id = None
        if not self.db.existe_algum_usuario():
            CadastroInicialWindow(self.db, on_success=self._abrir_login).mainloop()
        else:
            self._abrir_login()

    # =================================================== contexto/tema
    def set_contexto(self, novo: str):
        self.contexto = novo
        self.db.set_preferencia(self.user_id, "ultimo_contexto", novo)
        # Recria o módulo atual para que cabeçalhos/filtros reflitam o
        # novo contexto. Mais simples e confiável que propagar o evento.
        if self.root is not None and self.modulo_atual_key:
            self.root._abrir_modulo(self.modulo_atual_key)

    def set_tema(self, novo: str):
        self.tema = novo
        self.db.set_preferencia(self.user_id, "tema", novo)
        # Como todas as cores usam tuplas (light, dark), o CTk cascateia
        # automaticamente. Sem destruir a janela.
        ctk.set_appearance_mode(novo)


class JanelaPrincipal(ctk.CTk):
    """Janela principal: sidebar + topbar + área de módulo."""

    def __init__(self, app: TaskPadApp, modulo_inicial: str = "pagina_principal"):
        super().__init__()
        self.app = app
        app.root = self

        self.title("TaskPad")
        self.geometry("1340x860")
        self.minsize(1280, 800)
        # Fundo geral (atrás dos cards)
        self.configure(fg_color=PALETA["bg"])
        from utils.paths import aplicar_icone
        aplicar_icone(self)

        # Layout
        self.sidebar = Sidebar(
            self, app.db,
            on_nav=self._abrir_modulo,
            on_logout_apos_import=app.reiniciar_apos_import,
        )
        self.sidebar.pack(side="left", fill="y")

        right = ctk.CTkFrame(self, fg_color=PALETA["bg"], corner_radius=0)
        right.pack(side="right", fill="both", expand=True)

        self.topbar = Topbar(right, app)
        self.topbar.pack(fill="x")

        self.area = ctk.CTkFrame(right, fg_color=PALETA["bg"], corner_radius=0)
        self.area.pack(fill="both", expand=True, padx=14, pady=14)

        self._abrir_modulo(modulo_inicial)

    def _abrir_modulo(self, key: str):
        if self.app.modulo_atual and hasattr(self.app.modulo_atual, "on_close"):
            try:
                self.app.modulo_atual.on_close()
            except Exception:
                pass
        for w in self.area.winfo_children():
            w.destroy()

        # Loading overlay durante a troca (feedback visual)
        from utils.transitions import LoadingOverlay
        overlay = LoadingOverlay(self.area)
        self.update_idletasks()

        cls = MAPA_MODULOS[key]
        modulo = cls(self.area, self.app)
        modulo.pack(fill="both", expand=True)
        overlay.fechar()

        self.app.modulo_atual = modulo
        self.app.modulo_atual_key = key
        self.sidebar.set_ativo(key)


def main():
    # Carrega Inter (download na 1ª run, registro privado)
    fonts.bootstrap()
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")  # ignorado; usamos paleta própria
    app = TaskPadApp()
    app.iniciar()


if __name__ == "__main__":
    main()
