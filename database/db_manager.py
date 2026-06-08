import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from utils.auth_constants import hash_senha, validar_master
from utils.paths import db_path


# Tabelas obrigatórias usadas para validar arquivos de backup importados
TABELAS_OBRIGATORIAS = {
    "usuarios", "compromissos", "notas_importantes", "ferias",
    "treinamentos", "lembretes", "documentos", "rascunhos",
    "preferencias_usuario",
}


class DBManager:
    """Gerencia conexão SQLite e operações CRUD do TaskPad."""

    def __init__(self, path: str | None = None):
        self.path = path or db_path()
        self.init_schema()

    # ------------------------------------------------------------ conexão
    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    # ------------------------------------------------------------ schema
    def init_schema(self):
        with self._conn() as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password_hash TEXT NOT NULL,
                  nome_exibicao TEXT,
                  data_criacao TEXT,
                  ultimo_acesso TEXT,
                  lembrar_login INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS compromissos (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  titulo TEXT NOT NULL,
                  data TEXT NOT NULL,
                  hora_inicio TEXT NOT NULL,
                  hora_fim TEXT NOT NULL,
                  descricao TEXT,
                  contexto TEXT DEFAULT 'profissional',
                  avisar_minutos_antes INTEGER,
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS notas_importantes (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  titulo TEXT NOT NULL,
                  conteudo TEXT,
                  categoria TEXT,
                  data_criacao TEXT,
                  contexto TEXT DEFAULT 'profissional',
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS ferias (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  nome TEXT NOT NULL,
                  setor TEXT,
                  data_inicio TEXT,
                  data_fim TEXT,
                  data_vencimento TEXT,
                  observacao TEXT,
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS treinamentos (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  nome TEXT NOT NULL,
                  setor TEXT,
                  nome_treinamento TEXT,
                  data_inicio TEXT,
                  data_fim TEXT,
                  observacao TEXT,
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS lembretes (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  titulo TEXT NOT NULL,
                  conteudo TEXT,
                  data_criacao TEXT,
                  data_lembrete TEXT,
                  resolvido INTEGER DEFAULT 0,
                  contexto TEXT DEFAULT 'profissional',
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS documentos (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  titulo TEXT NOT NULL,
                  tipo TEXT,
                  valor TEXT,
                  observacao TEXT,
                  contexto TEXT DEFAULT 'profissional',
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS rascunhos (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  titulo TEXT DEFAULT 'Sem título',
                  conteudo TEXT,
                  data_criacao TEXT,
                  data_modificacao TEXT,
                  contexto TEXT DEFAULT 'profissional',
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS preferencias_usuario (
                  user_id INTEGER PRIMARY KEY,
                  ultimo_contexto TEXT DEFAULT 'profissional',
                  tema TEXT DEFAULT 'light',
                  FOREIGN KEY (user_id) REFERENCES usuarios(id)
                );
                """
            )
            # Migração defensiva: adicionar colunas se db legado existir
            self._migrar_coluna(c, "compromissos", "avisar_minutos_antes", "INTEGER")
            self._migrar_coluna(c, "lembretes", "data_lembrete", "TEXT")

    def _migrar_coluna(self, conn, tabela: str, coluna: str, tipo: str):
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({tabela})")}
        if coluna not in cols:
            conn.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}")

    # ====================================================== AUTENTICAÇÃO
    def existe_algum_usuario(self) -> bool:
        with self._conn() as c:
            return c.execute("SELECT COUNT(*) AS n FROM usuarios").fetchone()["n"] > 0

    def criar_usuario(self, username: str, senha: str, nome_exibicao: str) -> int:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO usuarios(username, password_hash, nome_exibicao, data_criacao) "
                "VALUES (?,?,?,?)",
                (username.strip(), hash_senha(senha), nome_exibicao.strip(), agora),
            )
            user_id = cur.lastrowid
            c.execute(
                "INSERT INTO preferencias_usuario(user_id, ultimo_contexto, tema) "
                "VALUES (?, 'profissional', 'light')",
                (user_id,),
            )
            return user_id

    def validar_login(self, username: str, senha: str):
        with self._conn() as c:
            row = c.execute(
                "SELECT id FROM usuarios WHERE username=? AND password_hash=?",
                (username.strip(), hash_senha(senha)),
            ).fetchone()
            return row["id"] if row else None

    def trocar_senha(self, user_id: int, senha_atual: str, senha_nova: str) -> bool:
        with self._conn() as c:
            row = c.execute(
                "SELECT password_hash FROM usuarios WHERE id=?", (user_id,)
            ).fetchone()
            if not row or row["password_hash"] != hash_senha(senha_atual):
                return False
            c.execute(
                "UPDATE usuarios SET password_hash=? WHERE id=?",
                (hash_senha(senha_nova), user_id),
            )
            return True

    def resetar_senha_com_master(self, username: str, master: str, senha_nova: str) -> bool:
        if not validar_master(master):
            return False
        with self._conn() as c:
            row = c.execute(
                "SELECT id FROM usuarios WHERE username=?", (username.strip(),)
            ).fetchone()
            if not row:
                return False
            c.execute(
                "UPDATE usuarios SET password_hash=? WHERE id=?",
                (hash_senha(senha_nova), row["id"]),
            )
            return True

    def set_ultimo_acesso(self, user_id: int):
        agora = datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            c.execute("UPDATE usuarios SET ultimo_acesso=? WHERE id=?", (agora, user_id))

    def get_usuario(self, user_id: int):
        with self._conn() as c:
            return c.execute(
                "SELECT id, username, nome_exibicao, ultimo_acesso FROM usuarios WHERE id=?",
                (user_id,),
            ).fetchone()

    # "Lembrar usuário": guarda o último username com flag=1
    def set_lembrar_login(self, user_id: int, lembrar: bool):
        with self._conn() as c:
            c.execute("UPDATE usuarios SET lembrar_login=0")
            if lembrar:
                c.execute("UPDATE usuarios SET lembrar_login=1 WHERE id=?", (user_id,))

    def get_lembrar_login(self) -> str | None:
        with self._conn() as c:
            row = c.execute(
                "SELECT username FROM usuarios WHERE lembrar_login=1 LIMIT 1"
            ).fetchone()
            return row["username"] if row else None

    # =========================================================== PREFS
    def get_preferencias(self, user_id: int) -> dict:
        with self._conn() as c:
            row = c.execute(
                "SELECT ultimo_contexto, tema FROM preferencias_usuario WHERE user_id=?",
                (user_id,),
            ).fetchone()
            if not row:
                c.execute(
                    "INSERT INTO preferencias_usuario(user_id) VALUES (?)", (user_id,)
                )
                return {"ultimo_contexto": "profissional", "tema": "light"}
            return dict(row)

    def set_preferencia(self, user_id: int, chave: str, valor: str):
        assert chave in ("ultimo_contexto", "tema")
        with self._conn() as c:
            c.execute(
                f"UPDATE preferencias_usuario SET {chave}=? WHERE user_id=?",
                (valor, user_id),
            )

    # ==================================================== COMPROMISSOS
    def listar_compromissos(self, user_id, contexto=None, data=None,
                            data_de=None, data_ate=None):
        q = "SELECT * FROM compromissos WHERE user_id=?"
        p = [user_id]
        if contexto:
            q += " AND contexto=?"
            p.append(contexto)
        if data:
            q += " AND data=?"
            p.append(data)
        if data_de:
            q += " AND data>=?"
            p.append(data_de)
        if data_ate:
            q += " AND data<=?"
            p.append(data_ate)
        q += " ORDER BY data, hora_inicio"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, p).fetchall()]

    def criar_compromisso(self, user_id, titulo, data, hora_inicio, hora_fim,
                          descricao, contexto, avisar_minutos_antes=None) -> int:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO compromissos(user_id, titulo, data, hora_inicio, hora_fim, "
                "descricao, contexto, avisar_minutos_antes) VALUES (?,?,?,?,?,?,?,?)",
                (user_id, titulo, data, hora_inicio, hora_fim, descricao, contexto,
                 avisar_minutos_antes),
            )
            return cur.lastrowid

    def editar_compromisso(self, comp_id, titulo, data, hora_inicio, hora_fim,
                           descricao, contexto, avisar_minutos_antes=None):
        with self._conn() as c:
            c.execute(
                "UPDATE compromissos SET titulo=?, data=?, hora_inicio=?, hora_fim=?, "
                "descricao=?, contexto=?, avisar_minutos_antes=? WHERE id=?",
                (titulo, data, hora_inicio, hora_fim, descricao, contexto,
                 avisar_minutos_antes, comp_id),
            )

    def excluir_compromisso(self, comp_id):
        with self._conn() as c:
            c.execute("DELETE FROM compromissos WHERE id=?", (comp_id,))

    def conflito_horario(self, user_id, data, hora_inicio, hora_fim, ignorar_id=None):
        """Retorna o primeiro compromisso conflitante (qualquer contexto) ou None."""
        q = ("SELECT id, titulo, hora_inicio, hora_fim, contexto FROM compromissos "
             "WHERE user_id=? AND data=? AND NOT (hora_fim<=? OR hora_inicio>=?)")
        p = [user_id, data, hora_inicio, hora_fim]
        if ignorar_id is not None:
            q += " AND id<>?"
            p.append(ignorar_id)
        with self._conn() as c:
            row = c.execute(q, p).fetchone()
            return dict(row) if row else None

    # =========================================================== LEMBRETES
    def listar_lembretes(self, user_id, resolvido=None, contexto=None,
                         apenas_com_data=False, data_de=None, data_ate=None):
        q = "SELECT * FROM lembretes WHERE user_id=?"
        p = [user_id]
        if resolvido is not None:
            q += " AND resolvido=?"
            p.append(1 if resolvido else 0)
        if contexto:
            q += " AND contexto=?"
            p.append(contexto)
        if apenas_com_data:
            q += " AND data_lembrete IS NOT NULL"
        if data_de:
            q += " AND data_lembrete>=?"
            p.append(data_de)
        if data_ate:
            q += " AND data_lembrete<=?"
            p.append(data_ate)
        q += " ORDER BY COALESCE(data_lembrete, data_criacao) DESC"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, p).fetchall()]

    def criar_lembrete(self, user_id, titulo, conteudo, contexto,
                       data_lembrete=None) -> int:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO lembretes(user_id, titulo, conteudo, data_criacao, "
                "data_lembrete, contexto) VALUES (?,?,?,?,?,?)",
                (user_id, titulo, conteudo, agora, data_lembrete, contexto),
            )
            return cur.lastrowid

    def editar_lembrete(self, lid, titulo, conteudo, contexto, data_lembrete=None):
        with self._conn() as c:
            c.execute(
                "UPDATE lembretes SET titulo=?, conteudo=?, contexto=?, data_lembrete=? "
                "WHERE id=?",
                (titulo, conteudo, contexto, data_lembrete, lid),
            )

    def set_lembrete_resolvido(self, lid, resolvido: bool):
        with self._conn() as c:
            c.execute(
                "UPDATE lembretes SET resolvido=? WHERE id=?",
                (1 if resolvido else 0, lid),
            )

    def excluir_lembrete(self, lid):
        with self._conn() as c:
            c.execute("DELETE FROM lembretes WHERE id=?", (lid,))

    # ============================================================ NOTAS
    def listar_categorias_usadas(self, user_id) -> list[str]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT DISTINCT categoria FROM notas_importantes "
                "WHERE user_id=? AND categoria IS NOT NULL AND categoria<>'' "
                "ORDER BY categoria",
                (user_id,),
            ).fetchall()
            return [r["categoria"] for r in rows]

    def listar_notas(self, user_id, categoria=None, busca=None, contexto=None):
        q = "SELECT * FROM notas_importantes WHERE user_id=?"
        p = [user_id]
        if categoria:
            q += " AND categoria=?"
            p.append(categoria)
        if contexto:
            q += " AND contexto=?"
            p.append(contexto)
        if busca:
            q += " AND (titulo LIKE ? OR conteudo LIKE ?)"
            t = f"%{busca}%"
            p.extend([t, t])
        q += " ORDER BY data_criacao DESC"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, p).fetchall()]

    def criar_nota(self, user_id, titulo, conteudo, categoria, contexto) -> int:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO notas_importantes(user_id, titulo, conteudo, categoria, "
                "data_criacao, contexto) VALUES (?,?,?,?,?,?)",
                (user_id, titulo, conteudo, categoria, agora, contexto),
            )
            return cur.lastrowid

    def editar_nota(self, nid, titulo, conteudo, categoria, contexto):
        with self._conn() as c:
            c.execute(
                "UPDATE notas_importantes SET titulo=?, conteudo=?, categoria=?, "
                "contexto=? WHERE id=?",
                (titulo, conteudo, categoria, contexto, nid),
            )

    def excluir_nota(self, nid):
        with self._conn() as c:
            c.execute("DELETE FROM notas_importantes WHERE id=?", (nid,))

    # ============================================================ FÉRIAS
    def listar_setores_usados(self, user_id) -> list[str]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT setor FROM ferias WHERE user_id=? AND setor IS NOT NULL "
                "UNION SELECT setor FROM treinamentos WHERE user_id=? AND setor IS NOT NULL "
                "ORDER BY setor",
                (user_id, user_id),
            ).fetchall()
            return [r["setor"] for r in rows if r["setor"]]

    def listar_ferias(self, user_id, setor=None):
        q = "SELECT * FROM ferias WHERE user_id=?"
        p = [user_id]
        if setor:
            q += " AND setor=?"
            p.append(setor)
        q += " ORDER BY data_inicio DESC"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, p).fetchall()]

    def criar_ferias(self, user_id, nome, setor, data_inicio, data_fim,
                     data_vencimento, observacao) -> int:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO ferias(user_id, nome, setor, data_inicio, data_fim, "
                "data_vencimento, observacao) VALUES (?,?,?,?,?,?,?)",
                (user_id, nome, setor, data_inicio, data_fim, data_vencimento,
                 observacao),
            )
            return cur.lastrowid

    def editar_ferias(self, fid, nome, setor, data_inicio, data_fim,
                      data_vencimento, observacao):
        with self._conn() as c:
            c.execute(
                "UPDATE ferias SET nome=?, setor=?, data_inicio=?, data_fim=?, "
                "data_vencimento=?, observacao=? WHERE id=?",
                (nome, setor, data_inicio, data_fim, data_vencimento, observacao, fid),
            )

    def excluir_ferias(self, fid):
        with self._conn() as c:
            c.execute("DELETE FROM ferias WHERE id=?", (fid,))

    # ===================================================== TREINAMENTOS
    def listar_treinamentos(self, user_id, setor=None):
        q = "SELECT * FROM treinamentos WHERE user_id=?"
        p = [user_id]
        if setor:
            q += " AND setor=?"
            p.append(setor)
        q += " ORDER BY data_inicio DESC"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, p).fetchall()]

    def criar_treinamento(self, user_id, nome, setor, nome_treinamento,
                          data_inicio, data_fim, observacao) -> int:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO treinamentos(user_id, nome, setor, nome_treinamento, "
                "data_inicio, data_fim, observacao) VALUES (?,?,?,?,?,?,?)",
                (user_id, nome, setor, nome_treinamento, data_inicio, data_fim,
                 observacao),
            )
            return cur.lastrowid

    def editar_treinamento(self, tid, nome, setor, nome_treinamento,
                           data_inicio, data_fim, observacao):
        with self._conn() as c:
            c.execute(
                "UPDATE treinamentos SET nome=?, setor=?, nome_treinamento=?, "
                "data_inicio=?, data_fim=?, observacao=? WHERE id=?",
                (nome, setor, nome_treinamento, data_inicio, data_fim, observacao, tid),
            )

    def excluir_treinamento(self, tid):
        with self._conn() as c:
            c.execute("DELETE FROM treinamentos WHERE id=?", (tid,))

    # ======================================================= DOCUMENTOS
    def listar_documentos(self, user_id, contexto=None):
        q = "SELECT * FROM documentos WHERE user_id=?"
        p = [user_id]
        if contexto:
            q += " AND contexto=?"
            p.append(contexto)
        q += " ORDER BY titulo"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, p).fetchall()]

    def criar_documento(self, user_id, titulo, tipo, valor, observacao, contexto) -> int:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO documentos(user_id, titulo, tipo, valor, observacao, "
                "contexto) VALUES (?,?,?,?,?,?)",
                (user_id, titulo, tipo, valor, observacao, contexto),
            )
            return cur.lastrowid

    def editar_documento(self, did, titulo, tipo, valor, observacao, contexto):
        with self._conn() as c:
            c.execute(
                "UPDATE documentos SET titulo=?, tipo=?, valor=?, observacao=?, "
                "contexto=? WHERE id=?",
                (titulo, tipo, valor, observacao, contexto, did),
            )

    def excluir_documento(self, did):
        with self._conn() as c:
            c.execute("DELETE FROM documentos WHERE id=?", (did,))

    # ======================================================== RASCUNHOS
    def listar_rascunhos(self, user_id, contexto=None):
        q = "SELECT * FROM rascunhos WHERE user_id=?"
        p = [user_id]
        if contexto:
            q += " AND contexto=?"
            p.append(contexto)
        q += " ORDER BY data_modificacao DESC"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, p).fetchall()]

    def criar_rascunho(self, user_id, titulo, conteudo, contexto) -> int:
        agora = datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO rascunhos(user_id, titulo, conteudo, data_criacao, "
                "data_modificacao, contexto) VALUES (?,?,?,?,?,?)",
                (user_id, titulo, conteudo, agora, agora, contexto),
            )
            return cur.lastrowid

    def atualizar_rascunho(self, rid, titulo, conteudo):
        agora = datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            c.execute(
                "UPDATE rascunhos SET titulo=?, conteudo=?, data_modificacao=? WHERE id=?",
                (titulo, conteudo, agora, rid),
            )

    def excluir_rascunho(self, rid):
        with self._conn() as c:
            c.execute("DELETE FROM rascunhos WHERE id=?", (rid,))

    # ============================================================ BACKUP
    @staticmethod
    def validar_arquivo_db(path: str) -> bool:
        if not os.path.isfile(path):
            return False
        try:
            conn = sqlite3.connect(path)
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            conn.close()
            nomes = {r["name"] for r in rows}
            return TABELAS_OBRIGATORIAS.issubset(nomes)
        except sqlite3.Error:
            return False
