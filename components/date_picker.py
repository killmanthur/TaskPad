"""DatePicker — entry somente-leitura + popup de calendário estilizado.

Substitui os campos de data em formato livre `dd/mm/aaaa` por um seletor
visual integrado ao tema. API minimalista:
    dp = DatePicker(parent, valor_inicial=iso_str_ou_date_ou_None)
    dp.pack(...)
    dp.get()       # "dd/mm/aaaa" ou ""
    dp.get_iso()   # "YYYY-MM-DD" ou None
    dp.set_iso(s)  # preenche a partir de ISO
"""
import calendar
from datetime import date, datetime
from typing import Optional

import customtkinter as ctk

from utils.fonts import caption, caption_bold, corpo, corpo_bold, h3
from utils.locale_pt import (
    DIAS_SEMANA_ABREV, MESES, formatar_data, iso, parse_iso,
)
from utils.theme import PALETA


class DatePicker(ctk.CTkFrame):
    LARGURA_POPUP = 300
    ALTURA_POPUP = 320

    def __init__(self, parent, valor_inicial=None, placeholder="dd/mm/aaaa",
                 **kw):
        kw.setdefault("fg_color", "transparent")
        super().__init__(parent, **kw)

        self._data: Optional[date] = None

        # Entry somente-leitura
        self.entry = ctk.CTkEntry(
            self,
            border_color=PALETA["border_strong"], border_width=1,
            fg_color=PALETA["surface"], text_color=PALETA["text"],
            corner_radius=8, height=38, font=corpo(),
            placeholder_text=placeholder,
        )
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.configure(state="readonly")

        # Botão de calendário
        self.btn = ctk.CTkButton(
            self, text="📅", width=42, height=38,
            fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", corner_radius=8,
            font=ctk.CTkFont(size=16),
            cursor="hand2",
            command=self._abrir,
        )
        self.btn.pack(side="left", padx=(6, 0))

        # Permite limpar via Delete/Backspace mesmo readonly
        self.entry.bind("<Delete>", lambda e: self._limpar())
        self.entry.bind("<BackSpace>", lambda e: self._limpar())
        # Permite clicar no entry para abrir o picker também
        self.entry.bind("<Button-1>", lambda e: self._abrir())

        # Valor inicial
        if isinstance(valor_inicial, date):
            self.set_data(valor_inicial)
        elif isinstance(valor_inicial, str) and valor_inicial:
            self.set_iso(valor_inicial)

    # ----------------------------------------------------------- API
    def get(self) -> str:
        return formatar_data(self._data) if self._data else ""

    def get_iso(self) -> Optional[str]:
        return iso(self._data) if self._data else None

    def set_iso(self, s: Optional[str]):
        if not s:
            self._limpar()
            return
        try:
            self.set_data(parse_iso(s))
        except Exception:
            self._limpar()

    def set_data(self, d: Optional[date]):
        self._data = d
        self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        if d:
            self.entry.insert(0, formatar_data(d))
        self.entry.configure(state="readonly")

    def _limpar(self):
        self.set_data(None)

    # ----------------------------------------------------------- popup
    def _abrir(self):
        if getattr(self, "_popup", None) and self._popup.winfo_exists():
            self._popup.destroy()
        self._popup = _CalendarPopup(self, self._on_pick)

    def _on_pick(self, d: date):
        self.set_data(d)
        if getattr(self, "_popup", None) and self._popup.winfo_exists():
            self._popup.destroy()


class _CalendarPopup(ctk.CTkToplevel):
    def __init__(self, anchor: DatePicker, on_pick):
        super().__init__(anchor)
        # Esconde imediatamente para evitar flash no monitor errado
        self.withdraw()
        self.anchor = anchor
        self.on_pick = on_pick
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=PALETA["bg"])

        # Posiciona logo abaixo do widget âncora, dentro dos limites da
        # JANELA do app (não da tela primária) — assim funciona no monitor
        # correto em setups multi-monitor.
        anchor.update_idletasks()
        x = anchor.winfo_rootx()
        y = anchor.winfo_rooty() + anchor.winfo_height() + 4
        w, h = DatePicker.LARGURA_POPUP, DatePicker.ALTURA_POPUP

        top = anchor.winfo_toplevel()
        win_right = top.winfo_rootx() + top.winfo_width()
        win_bottom = top.winfo_rooty() + top.winfo_height()
        if x + w > win_right:
            x = win_right - w - 4
        if y + h > win_bottom:
            y = anchor.winfo_rooty() - h - 4  # abre para cima
        self._pos = (w, h, x, y)
        self.geometry(f"{w}x{h}+{x}+{y}")

        ref = anchor._data or date.today()
        self.ano, self.mes = ref.year, ref.month

        self._build()
        self.update_idletasks()
        self.deiconify()
        # Reaplica a posição após deiconify: janelas overrideredirect no
        # Windows ignoram geometry definida enquanto withdrawn.
        self.geometry(f"{w}x{h}+{x}+{y}")
        # Fade-in (importado tardiamente para evitar ciclo)
        try:
            from utils.transitions import fade_in
            fade_in(self, duration_ms=120, steps=6)
        except Exception:
            pass
        self.bind("<FocusOut>", lambda e: self.destroy())
        self.after(50, self.focus_set)

    def _build(self):
        wrap = ctk.CTkFrame(
            self, fg_color=PALETA["surface"],
            border_color=PALETA["border_strong"], border_width=1,
            corner_radius=12,
        )
        wrap.pack(fill="both", expand=True, padx=4, pady=4)

        # Header
        header = ctk.CTkFrame(wrap, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(8, 4))

        ctk.CTkButton(
            header, text="‹", width=32, height=30,
            fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", corner_radius=8,
            font=ctk.CTkFont(size=14, weight="bold"),
            cursor="hand2",
            command=self._mes_anterior,
        ).pack(side="left")

        self.lbl_mes = ctk.CTkLabel(
            header, text="", font=h3(),
            text_color=PALETA["accent"],
        )
        self.lbl_mes.pack(side="left", expand=True)

        ctk.CTkButton(
            header, text="›", width=32, height=30,
            fg_color=PALETA["accent"], hover_color=PALETA["accent_hover"],
            text_color="#FFFFFF", corner_radius=8,
            font=ctk.CTkFont(size=14, weight="bold"),
            cursor="hand2",
            command=self._proximo_mes,
        ).pack(side="left")

        # Dias da semana
        dias_frm = ctk.CTkFrame(wrap, fg_color="transparent")
        dias_frm.pack(fill="x", padx=8)
        for i, dn in enumerate(DIAS_SEMANA_ABREV):
            dias_frm.columnconfigure(i, weight=1, uniform="dow")
            ctk.CTkLabel(
                dias_frm, text=dn[:1],
                font=caption_bold(),
                text_color=PALETA["text_muted"],
            ).grid(row=0, column=i, sticky="nsew", pady=(2, 2))

        # Grid
        self.grid_frm = ctk.CTkFrame(wrap, fg_color="transparent")
        self.grid_frm.pack(fill="both", expand=True, padx=8, pady=(0, 6))

        # Rodapé com Hoje/Limpar
        rod = ctk.CTkFrame(wrap, fg_color="transparent")
        rod.pack(fill="x", padx=8, pady=(0, 8))
        ctk.CTkButton(
            rod, text="Hoje", height=28,
            fg_color="transparent",
            border_color=PALETA["accent"], border_width=1,
            text_color=PALETA["accent"],
            hover_color=PALETA["accent_soft"],
            corner_radius=8, font=caption_bold(),
            cursor="hand2",
            command=lambda: self.on_pick(date.today()),
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ctk.CTkButton(
            rod, text="Limpar", height=28,
            fg_color="transparent",
            border_color=PALETA["text_muted"], border_width=1,
            text_color=PALETA["text_muted"],
            hover_color=PALETA["hover_subtle"],
            corner_radius=8, font=caption_bold(),
            cursor="hand2",
            command=lambda: (self.anchor._limpar(), self.destroy()),
        ).pack(side="left", expand=True, fill="x", padx=(4, 0))

        self._render()

    def _mes_anterior(self):
        if self.mes == 1:
            self.mes, self.ano = 12, self.ano - 1
        else:
            self.mes -= 1
        self._render()

    def _proximo_mes(self):
        if self.mes == 12:
            self.mes, self.ano = 1, self.ano + 1
        else:
            self.mes += 1
        self._render()

    def _render(self):
        self.lbl_mes.configure(text=f"{MESES[self.mes - 1]} {self.ano}")
        for w in self.grid_frm.winfo_children():
            w.destroy()
        for i in range(7):
            self.grid_frm.columnconfigure(i, weight=1, uniform="dpcol")

        cal = calendar.Calendar(firstweekday=0)
        semanas = cal.monthdatescalendar(self.ano, self.mes)
        hoje = date.today()
        sel = self.anchor._data

        for r, semana in enumerate(semanas):
            self.grid_frm.rowconfigure(r, weight=1, uniform="dprow")
            for c, dia in enumerate(semana):
                fora = dia.month != self.mes
                is_sel = sel == dia
                is_hoje = dia == hoje
                if is_sel:
                    fg = PALETA["accent"]; txt = "#FFFFFF"; hover = PALETA["accent_hover"]
                elif is_hoje and not fora:
                    fg = "transparent"; txt = PALETA["accent"]; hover = PALETA["accent_soft"]
                elif fora:
                    fg = "transparent"; txt = PALETA["text_subtle"]; hover = PALETA["hover_subtle"]
                else:
                    fg = "transparent"; txt = PALETA["text"]; hover = PALETA["hover_subtle"]
                ctk.CTkButton(
                    self.grid_frm, text=str(dia.day),
                    width=32, height=28,
                    fg_color=fg, hover_color=hover, text_color=txt,
                    corner_radius=8,
                    font=caption_bold() if (is_hoje or is_sel) else caption(),
                    cursor="hand2",
                    command=lambda d=dia: self.on_pick(d),
                ).grid(row=r, column=c, sticky="nsew", padx=1, pady=1)
