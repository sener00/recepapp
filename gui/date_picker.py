"""Tarih seçici: tarih giriş kutuları için modal takvim penceresi.

Yalnızca tkinter ve datetime kullanılır (calendar modülü yok). Takvim hiçbir
kural uygulamaz ve hiçbir günü devre dışı bırakmaz; geçmiş tarih, çıkışın
girişten sonra olması gibi kontroller Hotel tarafında yapılır.
"""

import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk

from gui.theme import ACCENT, ACCENT_LIGHT, BOLD_FONT, HOVER, SURFACE, TEXT
from models import date_to_str, str_to_date

MONTH_NAMES = (
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
)
# date.weekday() 0=Pazartesi döndüğü için sıra doğrudan uyar.
WEEKDAY_NAMES = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")
GRID_SIZE = 42  # 6 satır x 7 sütun: her ay bu ızgaraya sığar.

# Renkler gui/theme.py'deki paletten gelir.
TODAY_BG = ACCENT_LIGHT  # Bugünün açık mavi arka planı
SELECTED_BG = ACCENT  # Giriş kutusundaki tarihin mavi arka planı
SELECTED_FG = "white"


def _first_of_next_month(year: int, month: int) -> date:
    """Verilen aydan sonraki ayın ilk gününü döner."""
    if month == 12:
        return date(year + 1, 1, 1)
    return date(year, month + 1, 1)


def add_calendar_button(parent, entry) -> ttk.Button:
    """Verilen giriş kutusu için takvimi açan 'Takvim' butonunu oluşturup döner (yerleşimi çağıran yapar)."""
    button = ttk.Button(parent, text="Takvim")
    button.configure(command=lambda: DatePicker.open_for(entry, button))
    return button


class DatePicker(tk.Toplevel):
    """Bir giriş kutusuna GG.AA.YYYY tarihini yazan modal takvim penceresi."""

    current = None  # Açık olan takvim; aynı anda en fazla bir takvim açılır.

    @classmethod
    def open_for(cls, entry, button) -> None:
        """Takvim zaten açıksa onu öne getirir; değilse entry için yeni takvim açar."""
        if cls.current is not None and cls.current.winfo_exists():
            cls.current.lift()
            cls.current.focus_set()
            return
        cls.current = cls(entry, button)

    def __init__(self, entry, button) -> None:
        """Takvim penceresini kurar, butonun altına yerleştirir ve modal yapar."""
        parent = entry.winfo_toplevel()
        super().__init__(parent)
        self.entry = entry
        self.title("Tarih Seç")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(bg=SURFACE)

        self.selected = self._initial_date()
        start = self.selected or date.today()
        self.year, self.month = start.year, start.month
        self.header = tk.StringVar()
        self.day_buttons = []

        self._build_header()
        self._build_grid()
        self._show_month()

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda _event: self.close())
        self._place_near(button)
        self.focus_set()
        self._grab_safely()

    def _initial_date(self):
        """Giriş kutusundaki tarihi döner; boş veya hatalıysa None döner."""
        try:
            return str_to_date(self.entry.get().strip())
        except ValueError:
            return None

    def _build_header(self) -> None:
        """'<' butonu, ay-yıl başlığı ve '>' butonundan oluşan üst satırı kurar."""
        top = ttk.Frame(self, padding=(6, 6, 6, 0))
        top.pack(fill="x")
        ttk.Button(top, text="<", width=3, command=self.prev_month).pack(side="left")
        ttk.Label(top, textvariable=self.header, anchor="center", font=BOLD_FONT).pack(
            side="left", expand=True, fill="x"
        )
        ttk.Button(top, text=">", width=3, command=self.next_month).pack(side="right")

    def _build_grid(self) -> None:
        """Gün başlıklarını ve 42 gün butonunu bir kez oluşturur."""
        grid = ttk.Frame(self, padding=6)
        grid.pack()
        for column, name in enumerate(WEEKDAY_NAMES):
            ttk.Label(grid, text=name, anchor="center", style="Muted.TLabel").grid(row=0, column=column)
        for index in range(GRID_SIZE):
            # index=index: her buton kendi hücre numarasını sabit olarak saklar.
            button = tk.Button(
                grid, width=3, relief="flat", bd=0, highlightthickness=0, pady=4, cursor="hand2",
                activebackground=HOVER, activeforeground=TEXT,
                command=lambda index=index: self._on_cell(index),
            )
            button.grid(row=index // 7 + 1, column=index % 7, padx=1, pady=1)
            self.day_buttons.append(button)
        self.default_bg = SURFACE
        self.default_fg = TEXT

    def _show_month(self) -> None:
        """Gösterilen ayın başlığını ve gün butonlarını günceller."""
        self.header.set(f"{MONTH_NAMES[self.month - 1]} {self.year}")
        first = date(self.year, self.month, 1)
        offset = first.weekday()  # Ayın ilk gününden önceki boş hücre sayısı
        last_day = (_first_of_next_month(self.year, self.month) - timedelta(days=1)).day
        for index, button in enumerate(self.day_buttons):
            day = index - offset + 1
            if 1 <= day <= last_day:
                self._style_day(button, date(self.year, self.month, day))
            else:
                button.configure(text="", state="disabled", bg=self.default_bg)

    def _style_day(self, button, day_date: date) -> None:
        """Ay içi bir gün butonunu etkin yapar; bugünü ve seçili günü vurgular."""
        bg, fg = self.default_bg, self.default_fg
        if day_date == self.selected:
            bg, fg = SELECTED_BG, SELECTED_FG
        elif day_date == date.today():
            bg = TODAY_BG
        button.configure(text=str(day_date.day), state="normal", bg=bg, fg=fg)

    def _on_cell(self, index: int) -> None:
        """Tıklanan hücredeki gün numarasını okuyup select_day'e iletir."""
        text = self.day_buttons[index].cget("text")
        if text:
            self.select_day(int(text))

    def prev_month(self) -> None:
        """Bir önceki ayı gösterir (Ocak'tan önceki yılın Aralık ayına geçer)."""
        previous = date(self.year, self.month, 1) - timedelta(days=1)
        self.year, self.month = previous.year, previous.month
        self._show_month()

    def next_month(self) -> None:
        """Bir sonraki ayı gösterir (Aralık'tan sonraki yılın Ocak ayına geçer)."""
        following = _first_of_next_month(self.year, self.month)
        self.year, self.month = following.year, following.month
        self._show_month()

    def select_day(self, day: int) -> None:
        """Seçilen günü GG.AA.YYYY olarak giriş kutusuna yazar ve takvimi kapatır."""
        self.entry.delete(0, "end")
        self.entry.insert(0, date_to_str(date(self.year, self.month, day)))
        self.close()

    def close(self) -> None:
        """Modal kilidi bırakır, takvimi kapatır ve odağı giriş kutusuna döndürür."""
        try:
            self.grab_release()
        except tk.TclError:
            pass
        DatePicker.current = None
        self.destroy()
        if self.entry.winfo_exists():
            self.entry.focus_set()

    def _place_near(self, button) -> None:
        """Pencereyi butonun hemen altına, ekrandan taşmayacak şekilde konumlandırır."""
        self.update_idletasks()
        x = button.winfo_rootx()
        y = button.winfo_rooty() + button.winfo_height()
        x = max(0, min(x, self.winfo_screenwidth() - self.winfo_reqwidth()))
        y = max(0, min(y, self.winfo_screenheight() - self.winfo_reqheight()))
        self.geometry(f"+{x}+{y}")

    def _grab_safely(self) -> None:
        """Pencereyi modal yapar; pencere henüz görünür değilse kısa süre sonra yeniden dener."""
        if not self.winfo_exists():
            return
        try:
            self.grab_set()
        except tk.TclError:
            self.after(50, self._grab_safely)
