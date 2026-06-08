"""Paleta TaskPad — laranja & branco com suporte real a tema dark.

Cores são tuplas (light, dark) — formato que CustomTkinter consome em
`fg_color`, `text_color`, `border_color`, `hover_color`. Quando o
appearance_mode muda, o CTk pega automaticamente a cor da posição
correta da tupla.
"""

PALETA = {
    # Fundos — off-white macOS, suave aos olhos
    "bg":            ("#ECECF0", "#0F0F12"),     # fundo geral (atrás dos cards)
    "surface":       ("#F8F8FA", "#1C1C1E"),     # cards/painéis
    "surface_alt":   ("#F1F1F4", "#2A2A2E"),     # frosted secundário
    "surface_strong":("#E5E5EA", "#252528"),     # áreas elevadas/hover

    # Bordas
    "border":        ("#E5E5EA", "#3A3A3D"),
    "border_strong": ("#D1D1D6", "#48484A"),

    # Texto
    "text":          ("#1C1C1E", "#F2F2F7"),
    "text_muted":    ("#6E6E73", "#9A9AA0"),
    "text_subtle":   ("#8E8E93", "#7C7C82"),

    # Identidade laranja (constante em ambos os temas)
    "sidebar":       ("#BF5208", "#7A3406"),
    "sidebar_hover": ("#E8670A", "#9C4307"),
    "sidebar_text":  ("#FFFFFF", "#FFFFFF"),
    "topbar":        ("#E8670A", "#C75808"),
    "topbar_hover":  ("#C75808", "#A04606"),
    "topbar_text":   ("#FFFFFF", "#FFFFFF"),
    "accent":        ("#E8670A", "#FF8533"),
    "accent_hover":  ("#BF5208", "#E8670A"),
    "accent_press":  ("#9C4307", "#BF5208"),
    "accent_soft":   ("#FFE3CC", "#3A2A1F"),     # hover ghost button

    # Hover sutil em cards
    "hover_subtle":  ("#F2F2F7", "#2A2A2E"),

    # Sombra simulada (halo atrás de painéis elevados)
    "shadow":        ("#C9C9D2", "#050507"),

    # Status
    "danger":        ("#D93832", "#FF6B6B"),
    "danger_hover":  ("#B82A24", "#E55555"),
    "danger_soft":   ("#FFE3E0", "#3A1F1F"),
    "success":       ("#34C759", "#30D158"),
    "warning":       ("#FF9F0A", "#FFB340"),

    # Pílulas (cor única, sem variação)
    "pill_compr":    "#E8670A",
    "pill_lembr":    "#2E86AB",
    "pill_ferias":   "#4CAF50",
    "pill_treino":   "#7B2D8B",
}


def cor(chave: str):
    """Atalho para PALETA[chave]."""
    return PALETA[chave]


# ---------------------------------------------------------- aliases legados
# Mantidos para não quebrar imports até o redesign chegar em cada arquivo.
LARANJA = "#E8670A"
LARANJA_ESCURO = "#BF5208"
LARANJA_CLARO = "#FF8533"
BRANCO = "#FFFFFF"
CINZA_CLARO = PALETA["surface_alt"]
CINZA_MEDIO = PALETA["border"]
CINZA_TEXTO = PALETA["text_muted"]
PRETO = "#1A1A1A"
PRETO_SIDEBAR = "#0F0F0F"
VERMELHO = PALETA["danger"]

COR_COMPROMISSO = PALETA["pill_compr"]
COR_LEMBRETE = PALETA["pill_lembr"]
COR_FERIAS = PALETA["pill_ferias"]
COR_TREINAMENTO = PALETA["pill_treino"]


# ---------------------------------------------------------- utilitários
def _hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def darken(hex_color: str, fator: float = 0.1) -> str:
    """Escurece uma cor hex (0.0–1.0)."""
    r, g, b = _hex_to_rgb(hex_color)
    return _rgb_to_hex((
        max(0, int(r * (1 - fator))),
        max(0, int(g * (1 - fator))),
        max(0, int(b * (1 - fator))),
    ))


def lighten(hex_color: str, fator: float = 0.1) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    return _rgb_to_hex((
        min(255, int(r + (255 - r) * fator)),
        min(255, int(g + (255 - g) * fator)),
        min(255, int(b + (255 - b) * fator)),
    ))
