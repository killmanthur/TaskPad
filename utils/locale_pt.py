from datetime import date, datetime

MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]

MESES_ABREV = [
    "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
    "Jul", "Ago", "Set", "Out", "Nov", "Dez",
]

# Segunda → Domingo (compatível com datetime.weekday())
DIAS_SEMANA_ABREV = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
DIAS_SEMANA_COMPLETO = [
    "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
    "Sexta-feira", "Sábado", "Domingo",
]


def nome_mes(m: int) -> str:
    return MESES[m - 1]


def formatar_data(d) -> str:
    if d is None:
        return ""
    if isinstance(d, str):
        try:
            d = datetime.strptime(d, "%Y-%m-%d").date()
        except ValueError:
            return d
    return d.strftime("%d/%m/%Y")


def formatar_data_extenso(d) -> str:
    if isinstance(d, str):
        d = datetime.strptime(d, "%Y-%m-%d").date()
    return f"{DIAS_SEMANA_COMPLETO[d.weekday()]}, {d.day} de {nome_mes(d.month)} de {d.year}"


def iso(d: date) -> str:
    return d.strftime("%Y-%m-%d")


def parse_iso(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()
