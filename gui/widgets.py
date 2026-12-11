"""Müşteri ve yönetici panellerinin ortak kullandığı arayüz yardımcıları.

Burada yalnızca gösterim biçimlendirmesi ve widget kurulumu yapılır; iş mantığı yoktur.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from gui.date_picker import add_calendar_button
from gui.theme import ROW_ALT, SURFACE, ZEBRA_TAGS
from models import STATUS_ACTIVE, STATUS_CANCELLED, STATUS_COMPLETED

# Oda tablolarının sütunları: (anahtar, başlık, genişlik).
ROOM_COLUMNS = (
    ("no", "Oda No", 90),
    ("tip", "Tip", 120),
    ("kapasite", "Kapasite", 90),
    ("fiyat", "Gecelik Fiyat", 150),
)

# Rezervasyon bilgi kutusunda gösterilen alanlar: (anahtar, başlık).
DETAIL_FIELDS = (
    ("id", "Rezervasyon No"),
    ("ad_soyad", "Ad Soyad"),
    ("telefon", "Telefon"),
    ("oda_no", "Oda No"),
    ("oda_tipi", "Oda Tipi"),
    ("giris", "Giriş Tarihi"),
    ("cikis", "Çıkış Tarihi"),
    ("gece", "Gece Sayısı"),
    ("kisi_sayisi", "Kişi Sayısı"),
    ("gecelik_fiyat", "Gecelik Fiyat"),
    ("toplam_ucret", "Toplam Ücret"),
    ("durum", "Durum"),
)

# Rezervasyon durumunun ekranda okunaklı gösterimi.
STATUS_TEXTS = {
    STATUS_ACTIVE: "Aktif",
    STATUS_COMPLETED: "Tamamlandı",
    STATUS_CANCELLED: "İptal Edildi",
}

DATE_HINT = "GG.AA.YYYY"


def _to_turkish_number(text: str) -> str:
    """İngilizce ayırıcıları Türkçeye çevirir: virgül <-> nokta."""
    return text.replace(",", "#").replace(".", ",").replace("#", ".")


def format_price(value: float) -> str:
    """Fiyatı Türkçe biçimde metne çevirir (ör. 1000.0 -> '1.000,00 TL')."""
    return _to_turkish_number(f"{value:,.2f}") + " TL"


def format_percent(value: float) -> str:
    """Yüzdeyi Türkçe biçimde metne çevirir (ör. 75.0 -> '%75,0')."""
    return "%" + _to_turkish_number(f"{value:,.1f}")


def status_text(durum: str) -> str:
    """Rezervasyon durumunu okunaklı metne çevirir; bilinmeyen durum olduğu gibi döner."""
    return STATUS_TEXTS.get(durum, durum)


def add_form_row(parent, row: int, label: str, hint: str = "", widget_class=ttk.Entry,
                 calendar: bool = False):
    """Etiket, giriş kutusu, (istenirse) takvim butonu ve (varsa) ipucundan oluşan bir form satırı ekler; giriş kutusunu döner."""
    ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=5, pady=4)
    widget = widget_class(parent, width=25)
    widget.grid(row=row, column=1, sticky="w", padx=5, pady=4)
    if calendar:
        add_calendar_button(parent, widget).grid(row=row, column=2, sticky="w", padx=5)
    if hint:
        ttk.Label(parent, text=hint, style="Muted.TLabel").grid(row=row, column=3, sticky="w", padx=5)
    return widget


def set_entry(entry, value) -> None:
    """Giriş kutusunun içeriğini değiştirir; kutu salt okunur/devre dışı olsa da çalışır."""
    old_state = str(entry.cget("state"))
    entry.configure(state="normal")
    entry.delete(0, "end")
    entry.insert(0, str(value))
    entry.configure(state=old_state)


def create_table(parent, columns, height: int = 10, style: str = "Treeview") -> ttk.Treeview:
    """Verilen (anahtar, başlık, genişlik) sütunlarıyla tablo ve dikey kaydırma çubuğu oluşturup tabloyu döner."""
    container = ttk.Frame(parent)
    container.pack(fill="both", expand=True, pady=(10, 0))
    keys = [key for key, _, _ in columns]
    table = ttk.Treeview(container, columns=keys, show="headings", height=height,
                         selectmode="browse", style=style)
    for key, title, width in columns:
        table.heading(key, text=title)
        table.column(key, width=width, anchor="center")
    # Zebra görünüm: fill_table satırlara sırayla "even"/"odd" etiketi verir, renkleri burada atanır.
    table.tag_configure(ZEBRA_TAGS[0], background=SURFACE)
    table.tag_configure(ZEBRA_TAGS[1], background=ROW_ALT)
    scrollbar = ttk.Scrollbar(container, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    table.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    return table


def fill_table(table: ttk.Treeview, rows) -> None:
    """Tabloyu temizler ve (satır kimliği, değerler) demetlerini satır olarak ekler; satırlar sırayla renklenir."""
    table.delete(*table.get_children())
    for index, (iid, values) in enumerate(rows):
        table.insert("", "end", iid=iid, values=values, tags=(ZEBRA_TAGS[index % 2],))


def fill_room_table(table: ttk.Treeview, rooms) -> None:
    """Tabloyu temizler ve verilen odaları ekler (satır kimliği oda numarasıdır)."""
    fill_table(table, [
        (str(room.no), (room.no, room.tip, room.kapasite, format_price(room.gecelik_fiyat)))
        for room in rooms
    ])


def selected_row_id(table: ttk.Treeview, parent, message: str) -> str | None:
    """Tabloda seçili satırın kimliğini döner; seçim yoksa uyarı gösterip None döner."""
    selection = table.selection()
    if not selection:
        messagebox.showwarning("Uyarı", message, parent=parent)
        return None
    return selection[0]


def create_details_frame(parent, text: str = "Rezervasyon Bilgileri"):
    """Rezervasyon bilgi kutusunu oluşturur (yerleştirmez); (çerçeve, {anahtar: StringVar}) döner."""
    frame = ttk.LabelFrame(parent, text=text, padding=10)
    detail_vars = {}
    for row, (key, title) in enumerate(DETAIL_FIELDS):
        ttk.Label(frame, text=f"{title}:", style="Muted.TLabel").grid(
            row=row, column=0, sticky="w", padx=5, pady=1)
        detail_vars[key] = tk.StringVar()
        ttk.Label(frame, textvariable=detail_vars[key]).grid(row=row, column=1, sticky="w", padx=5)
    return frame, detail_vars


def format_details(details: dict) -> dict:
    """Rezervasyon bilgilerini ekranda gösterilecek metinlere çevirir (ad soyad, fiyat, durum)."""
    total = format_price(details["toplam_ucret"])
    if details.get("indirim", 0) > 0:
        total += f" ({format_price(details['indirim'])} indirim)"
    return {
        **details,
        "ad_soyad": f"{details['ad']} {details['soyad']}",
        "gecelik_fiyat": format_price(details["gecelik_fiyat"]),
        "toplam_ucret": total,
        "durum": status_text(details["durum"]),
    }


def show_details(detail_vars: dict, details: dict | None) -> None:
    """Bilgi kutusunu doldurur; details None ise tüm alanları boşaltır."""
    shown = format_details(details) if details is not None else {}
    for key, var in detail_vars.items():
        var.set(shown.get(key, ""))
