"""Componentes UI compartilhados — Card, Pill, botões e helpers de hover.

Padroniza o look "Apple-like" com glassmorphism simulado:
- Cards: surface + borda 1px + corner 12 sobre fundo bg
- Painéis elevados: borda mais forte + corner 14 + frame-sombra atrás
- Pílulas: cor única, hover lighten 8%
- Botões: hover_color + press effect via after()
"""
import customtkinter as ctk

from utils.fonts import font, corpo, corpo_bold, caption
from utils.theme import PALETA, lighten, darken


# =============================================================== HELPERS
def bind_hover(widget, cor_normal, cor_hover, recursivo: bool = True):
    """Adiciona efeito de hover trocando fg_color. Funciona em CTkFrame/Label.

    Se recursivo=True, propaga o evento para os filhos (assim hover em
    qualquer parte do card dispara).
    """
    def _enter(_):
        try:
            widget.configure(fg_color=cor_hover)
        except Exception:
            pass

    def _leave(_):
        try:
            widget.configure(fg_color=cor_normal)
        except Exception:
            pass

    def _bind(w):
        w.bind("<Enter>", _enter)
        w.bind("<Leave>", _leave)
        if recursivo:
            for filho in w.winfo_children():
                _bind(filho)

    _bind(widget)


def bind_clique_recursivo(widget, handler):
    """Bind <Button-1> no widget e em toda a árvore de descendentes."""
    def _aplicar(w):
        try:
            w.bind("<Button-1>", handler)
            w.configure(cursor="hand2")
        except Exception:
            pass
        for filho in w.winfo_children():
            _aplicar(filho)
    _aplicar(widget)


def auto_hide_scrollbar(sf):
    """Esconde a scrollbar de um CTkScrollableFrame quando o conteúdo cabe.

    Reavalia ao final da renderização e quando o canvas é redimensionado.
    Usa o estado mapeado (grid_info) para alternar só quando necessário,
    evitando oscilação.
    """
    def _check():
        try:
            canvas = sf._parent_canvas
            sb = sf._scrollbar
            bbox = canvas.bbox("all")
            if not bbox:
                return
            precisa = bbox[3] > canvas.winfo_height() + 2
            mapeado = bool(sb.grid_info())
            if precisa and not mapeado:
                sb.grid()
            elif not precisa and mapeado:
                sb.grid_remove()
        except Exception:
            pass

    sf.after(80, _check)
    if not getattr(sf, "_autohide_bound", False):
        sf._autohide_bound = True
        try:
            sf._parent_canvas.bind(
                "<Configure>", lambda e: sf.after(30, _check), add="+")
        except Exception:
            pass


# ===================================================================== CARD
class Card(ctk.CTkFrame):
    """Painel com fundo `surface` + borda fina + cantos arredondados.

    Auto-dimensiona pelo conteúdo (width=1, height=1 forçam o gerenciador
    de geometria a pedir o mínimo, e os filhos elevam o tamanho).

    Args:
        elevado: usa borda mais forte (modais/drawers).
        hover: se True, ganha cor `hover_subtle` ao passar o mouse.
        clicavel: muda cursor para hand2 (combine com bind manual).
    """

    def __init__(self, parent, elevado: bool = False, hover: bool = False,
                 clicavel: bool = False, padding: int = 0, **kw):
        cor_borda = PALETA["border_strong"] if elevado else PALETA["border"]
        kw.setdefault("fg_color", PALETA["surface"])
        kw.setdefault("border_color", cor_borda)
        kw.setdefault("border_width", 1)
        kw.setdefault("corner_radius", 14 if elevado else 12)
        # Sobrescreve defaults 200x200 do CTkFrame para que o card
        # encolha até o tamanho dos filhos.
        kw.setdefault("width", 1)
        kw.setdefault("height", 1)
        super().__init__(parent, **kw)

        if hover:
            bind_hover(self, PALETA["surface"], PALETA["hover_subtle"])
        if clicavel:
            try:
                self.configure(cursor="hand2")
            except Exception:
                pass

        self._padding = padding


# ================================================================ ACCENT CARD
def accent_card(parent, cor, hover: bool = True):
    """Card com faixa de acento à esquerda, SEM usar fill="y".

    Estrutura aninhada: frame externo colorido (a faixa aparece como uma
    borda esquerda de 3px) + frame interno `surface`. Auto-dimensiona pelo
    conteúdo — evita o bug de `fill="y"` inflar o card dentro de
    ScrollableFrames.

    Retorna (outer, inner). Coloque o conteúdo em `inner`; faça o bind de
    clique em `outer` (via bind_clique_recursivo).
    """
    outer = ctk.CTkFrame(
        parent, fg_color=cor, corner_radius=10, width=1, height=1,
    )
    inner = ctk.CTkFrame(
        outer, fg_color=PALETA["surface"], corner_radius=8,
        width=1, height=1,
    )
    inner.pack(fill="both", expand=True, padx=(3, 1), pady=1)
    if hover:
        bind_hover(inner, PALETA["surface"], PALETA["hover_subtle"])
    return outer, inner


# ================================================================ GLASS PANEL
class GlassPanel(ctk.CTkFrame):
    """Painel translúcido secundário (surface_alt). Bom para sub-áreas."""

    def __init__(self, parent, **kw):
        kw.setdefault("fg_color", PALETA["surface_alt"])
        kw.setdefault("border_color", PALETA["border"])
        kw.setdefault("border_width", 1)
        kw.setdefault("corner_radius", 12)
        super().__init__(parent, **kw)


# ================================================================== BOTÕES
class PrimaryButton(ctk.CTkButton):
    """Botão laranja sólido com press effect."""

    def __init__(self, parent, text: str, command=None, **kw):
        kw.setdefault("fg_color", PALETA["accent"])
        kw.setdefault("hover_color", PALETA["accent_hover"])
        kw.setdefault("text_color", "#FFFFFF")
        kw.setdefault("corner_radius", 10)
        kw.setdefault("height", 38)
        kw.setdefault("font", corpo_bold())
        super().__init__(parent, text=text, command=command, **kw)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.configure(cursor="hand2")

    def _press(self, _):
        try:
            self.configure(fg_color=PALETA["accent_press"])
        except Exception:
            pass

    def _release(self, _):
        try:
            self.after(80, lambda: self.configure(fg_color=PALETA["accent"]))
        except Exception:
            pass


class GhostButton(ctk.CTkButton):
    """Botão branco com borda laranja (estilo secundário)."""

    def __init__(self, parent, text: str, command=None, **kw):
        kw.setdefault("fg_color", "transparent")
        kw.setdefault("hover_color", PALETA["accent_soft"])
        kw.setdefault("text_color", PALETA["accent"])
        kw.setdefault("border_color", PALETA["accent"])
        kw.setdefault("border_width", 1)
        kw.setdefault("corner_radius", 10)
        kw.setdefault("height", 38)
        kw.setdefault("font", corpo_bold())
        super().__init__(parent, text=text, command=command, **kw)
        self.configure(cursor="hand2")


class DangerGhost(ctk.CTkButton):
    def __init__(self, parent, text: str, command=None, **kw):
        kw.setdefault("fg_color", "transparent")
        kw.setdefault("hover_color", PALETA["danger_soft"])
        kw.setdefault("text_color", PALETA["danger"])
        kw.setdefault("border_color", PALETA["danger"])
        kw.setdefault("border_width", 1)
        kw.setdefault("corner_radius", 10)
        kw.setdefault("height", 38)
        kw.setdefault("font", corpo_bold())
        super().__init__(parent, text=text, command=command, **kw)
        self.configure(cursor="hand2")


class IconButton(ctk.CTkButton):
    """Botão ícone pequeno, transparente por padrão."""

    def __init__(self, parent, text: str, command=None,
                 tom: str = "muted", **kw):
        cor_txt = {
            "muted":  PALETA["text_muted"],
            "accent": PALETA["accent"],
            "danger": PALETA["danger"],
        }.get(tom, PALETA["text_muted"])
        kw.setdefault("fg_color", "transparent")
        kw.setdefault("hover_color", PALETA["accent_soft"]
                      if tom != "danger" else PALETA["danger_soft"])
        kw.setdefault("text_color", cor_txt)
        kw.setdefault("corner_radius", 8)
        kw.setdefault("width", 32)
        kw.setdefault("height", 32)
        kw.setdefault("font", font(15))
        super().__init__(parent, text=text, command=command, **kw)
        self.configure(cursor="hand2")


# ================================================================== PILL
class Pill(ctk.CTkLabel):
    """Pílula colorida do calendário. Hover escurece 12%."""

    def __init__(self, parent, texto: str, cor: str, **kw):
        kw.setdefault("fg_color", cor)
        kw.setdefault("text_color", "#FFFFFF")
        kw.setdefault("corner_radius", 8)
        kw.setdefault("height", 18)
        kw.setdefault("font", caption())
        kw.setdefault("anchor", "w")
        super().__init__(parent, text=texto, **kw)
        self._cor_base = cor
        self._cor_hover = darken(cor, 0.15)
        self.bind("<Enter>", lambda _: self.configure(fg_color=self._cor_hover))
        self.bind("<Leave>", lambda _: self.configure(fg_color=self._cor_base))
        self.configure(cursor="hand2")


# ================================================================== INPUTS
def styled_entry(parent, **kw) -> ctk.CTkEntry:
    """Entry com borda fina cinza + foco laranja (CTk não dá callback de foco
    fácil, então mantemos sempre laranja sutil — bom o suficiente)."""
    kw.setdefault("border_color", PALETA["border_strong"])
    kw.setdefault("border_width", 1)
    kw.setdefault("fg_color", PALETA["surface"])
    kw.setdefault("text_color", PALETA["text"])
    kw.setdefault("corner_radius", 8)
    kw.setdefault("height", 38)
    kw.setdefault("font", corpo())
    return ctk.CTkEntry(parent, **kw)


def styled_textbox(parent, **kw) -> ctk.CTkTextbox:
    kw.setdefault("fg_color", PALETA["surface"])
    kw.setdefault("text_color", PALETA["text"])
    kw.setdefault("border_color", PALETA["border_strong"])
    kw.setdefault("border_width", 1)
    kw.setdefault("corner_radius", 8)
    kw.setdefault("font", corpo())
    return ctk.CTkTextbox(parent, **kw)


def styled_combo(parent, values, **kw) -> ctk.CTkComboBox:
    kw.setdefault("border_color", PALETA["border_strong"])
    kw.setdefault("button_color", PALETA["accent"])
    kw.setdefault("button_hover_color", PALETA["accent_hover"])
    kw.setdefault("fg_color", PALETA["surface"])
    kw.setdefault("text_color", PALETA["text"])
    kw.setdefault("dropdown_fg_color", PALETA["surface"])
    kw.setdefault("dropdown_text_color", PALETA["text"])
    kw.setdefault("corner_radius", 8)
    kw.setdefault("font", corpo())
    return ctk.CTkComboBox(parent, values=values, **kw)


def styled_segmented(parent, values, variable=None, **kw) -> ctk.CTkSegmentedButton:
    kw.setdefault("selected_color", PALETA["accent"])
    kw.setdefault("selected_hover_color", PALETA["accent_hover"])
    kw.setdefault("unselected_color", PALETA["surface_alt"])
    kw.setdefault("unselected_hover_color", PALETA["hover_subtle"])
    kw.setdefault("text_color", PALETA["text"])
    kw.setdefault("text_color_disabled", PALETA["text_muted"])
    kw.setdefault("corner_radius", 10)
    kw.setdefault("font", corpo_bold())
    return ctk.CTkSegmentedButton(
        parent, values=values, variable=variable, **kw,
    )


def styled_check(parent, text: str, variable, command=None) -> ctk.CTkCheckBox:
    return ctk.CTkCheckBox(
        parent, text=text, variable=variable, command=command,
        fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
        text_color=PALETA["text"],
        font=corpo(),
        border_color=PALETA["border_strong"], border_width=2,
        corner_radius=4,
    )


# ============================================================ VER MAIS
def texto_truncado(parent, texto: str, limite: int = 90, titulo_modal="Detalhes",
                   **label_kw):
    """Cria um label com texto truncado + link 'Ver mais...' se exceder o
    limite. O link abre um modal pequeno com o conteúdo completo.

    Devolve o frame container (já pode ser empacotado pelo chamador).
    """
    cont = ctk.CTkFrame(parent, fg_color="transparent")
    texto = (texto or "").strip()
    label_kw.setdefault("anchor", "w")
    label_kw.setdefault("justify", "left")
    label_kw.setdefault("text_color", PALETA["text_muted"])
    label_kw.setdefault("font", caption())

    if len(texto) <= limite:
        ctk.CTkLabel(cont, text=texto, **label_kw).pack(fill="x")
        return cont

    visivel = texto[:limite].rstrip() + "…"
    ctk.CTkLabel(cont, text=visivel, **label_kw).pack(fill="x")
    link = ctk.CTkLabel(
        cont, text="Ver mais…", anchor="w",
        text_color=PALETA["accent"], font=caption_bold(),
        cursor="hand2",
    )
    link.pack(fill="x")
    link.bind("<Button-1>",
              lambda e: _mostrar_texto_completo(parent, titulo_modal, texto))
    return cont


def _mostrar_texto_completo(parent, titulo: str, texto: str):
    top = ctk.CTkToplevel(parent)
    top.title(titulo)
    raiz = parent.winfo_toplevel()
    center_on_parent(top, raiz, 460, 420)
    top.transient(raiz)
    top.grab_set()
    top.configure(fg_color=PALETA["bg"])

    ctk.CTkLabel(top, text=titulo, font=corpo_bold(),
                 text_color=PALETA["accent"]).pack(pady=(16, 8))
    box = ctk.CTkTextbox(
        top, fg_color=PALETA["surface"], text_color=PALETA["text"],
        border_color=PALETA["border_strong"], border_width=1,
        corner_radius=10, font=corpo(),
    )
    box.pack(fill="both", expand=True, padx=16, pady=(0, 8))
    box.insert("1.0", texto)
    box.configure(state="disabled")
    ctk.CTkButton(
        top, text="Fechar", fg_color=PALETA["accent"],
        hover_color=PALETA["accent_hover"], corner_radius=10,
        command=top.destroy,
    ).pack(pady=(0, 14), padx=16, fill="x")
    try:
        from utils.transitions import fade_in
        fade_in(top)
    except Exception:
        pass


# =========================================================== POSICIONAMENTO
def center_on_parent(toplevel, parent, w: int, h: int):
    """Centraliza Toplevel sobre a janela pai (monitor correto).

    Sem isso, CTkToplevel abre no monitor primário do SO, ignorando
    em qual monitor a janela do TaskPad está.
    """
    try:
        parent.update_idletasks()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        toplevel.geometry(f"{w}x{h}+{x}+{y}")
    except Exception:
        toplevel.geometry(f"{w}x{h}")


# ================================================================ SHADOW WRAP
def with_shadow(parent, padx=4, pady=4):
    """Cria um frame-sombra (cinza claro) e devolve um frame interno para o
    conteúdo. Use assim:

        shadow, inner = with_shadow(parent)
        shadow.pack(...)
        # construa dentro de `inner`
    """
    shadow = ctk.CTkFrame(
        parent, fg_color=PALETA["border"],
        corner_radius=16, border_width=0,
    )
    inner = ctk.CTkFrame(
        shadow, fg_color=PALETA["surface"],
        border_color=PALETA["border_strong"], border_width=1,
        corner_radius=14,
    )
    inner.pack(padx=padx, pady=pady, fill="both", expand=True)
    return shadow, inner
