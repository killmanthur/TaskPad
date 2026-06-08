"""Notificador de compromissos. Roda em thread daemon e dispara
notificações nativas via plyer.

Estratégia: a cada 60s, lista compromissos do dia atual com
`avisar_minutos_antes` definido. Para cada um, calcula o instante alvo
(inicio - avisar_minutos). Se now está dentro de uma janela de 60s ao
redor do alvo e ainda não foi notificado nessa sessão, dispara.
"""
import threading
import time
from datetime import datetime, timedelta


class Notifier:
    INTERVALO = 60  # segundos

    def __init__(self, db, get_user_id, get_ativo):
        self.db = db
        self.get_user_id = get_user_id
        self.get_ativo = get_ativo
        self._stop = threading.Event()
        self._notificados: set[int] = set()
        self._thread: threading.Thread | None = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.is_set():
            try:
                self._tick()
            except Exception:
                pass
            self._stop.wait(self.INTERVALO)

    def _tick(self):
        if self.db is None or not self.get_ativo():
            return
        uid = self.get_user_id()
        if not uid:
            return
        hoje = datetime.now().date().strftime("%Y-%m-%d")
        comps = self.db.listar_compromissos(uid, data=hoje)
        agora = datetime.now()
        for c in comps:
            avisar = c.get("avisar_minutos_antes")
            if not avisar:
                continue
            if c["id"] in self._notificados:
                continue
            try:
                hi = datetime.strptime(
                    f"{hoje} {c['hora_inicio']}", "%Y-%m-%d %H:%M"
                )
            except ValueError:
                continue
            alvo = hi - timedelta(minutes=int(avisar))
            delta = (agora - alvo).total_seconds()
            if -30 <= delta <= self.INTERVALO + 30:
                self._disparar(c)
                self._notificados.add(c["id"])

    def _disparar(self, c):
        try:
            from plyer import notification
            notification.notify(
                title=f"TaskPad: {c['titulo']}",
                message=(
                    f"{c['hora_inicio']}–{c['hora_fim']} ({c.get('contexto', '')})\n"
                    f"{(c.get('descricao') or '')[:120]}"
                ),
                app_name="TaskPad",
                timeout=10,
            )
        except Exception:
            # Notificação falhou (ambiente sem suporte) — silencioso
            pass
