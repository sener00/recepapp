"""Arayüzün ortak görünümü: renk paleti, yazı tipleri ve ttk stilleri.

Yalnızca tkinter/ttk kullanılır (ek paket, resim veya .tcl dosyası yok). Temel olarak
her platformda bulunan "clam" teması seçilir ve renkleri burada değiştirilir; böylece
Windows ve Linux'ta aynı görünür. Renkler ve yazı tipleri tek kaynak olarak bu dosyadadır.
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# ----------------------------------------------------------------------
# Renk paleti
# ----------------------------------------------------------------------
BG = "#f4f6fb"  # Sayfa zemini (açık gri-mavi)
SURFACE = "#ffffff"  # Kart, tablo ve giriş kutusu zemini
BORDER = "#dfe3ec"  # İnce kenarlıklar
HEADING_BG = "#eef1f7"  # Tablo başlığı, pasif sekme, salt okunur kutu
ROW_ALT = "#f7f9fc"  # Tablolarda her ikinci satırın zemini (zebra)
HOVER = "#eaf0f9"  # İkincil butonun fare üstündeki zemini
PRESSED = "#dde5f2"  # İkincil butona basılıyken zemin
TEXT = "#1f2a44"  # Ana yazı (koyu lacivert)
MUTED = "#6b7489"  # İkincil yazı, ipuçları
ACCENT = "#2e86de"  # Vurgu: birincil buton, seçili satır, odaklı kutu
ACCENT_DARK = "#1f6fbf"  # Vurgu rengi butonun fare üstü hâli
ACCENT_PRESSED = "#185a9d"
ACCENT_LIGHT = "#e3effc"  # Açık vurgu: takvimde bugün
DANGER = "#c0392b"  # Sil, İptal Et ve Çıkış Yap
DANGER_DARK = "#a93226"
DANGER_PRESSED = "#922b21"
DISABLED_BG = "#c9cfdb"  # Devre dışı birincil buton

# Yönetici paneline özel koyu renkler (müşteri panelinden ayrı görünüm için).
SIDEBAR_BG = TEXT  # Yan menü ve giriş kartı (lacivert)
SIDEBAR_HOVER = "#2c3a5c"  # Fare üstündeyken menü butonu
LOGIN_BG = "#141b2d"  # Giriş ekranının koyu zemini
LIGHT_FG = "#e6e9f0"  # Koyu zemin üzerindeki açık yazı
SIDEBAR_MUTED = "#8a94a8"  # Koyu zemin üzerindeki soluk yazı

# ----------------------------------------------------------------------
# Yazı tipleri
# ----------------------------------------------------------------------
# Sırayla denenir; ilk bulunan kullanılır (Windows: Segoe UI, Linux: Ubuntu/Noto Sans...).
FONT_CANDIDATES = ("Segoe UI", "Inter", "Ubuntu", "Cantarell", "Noto Sans", "Helvetica")
BASE_SIZE = 10

# Adlandırılmış yazı tipleri: widget'larda font="AppTitle" gibi adıyla kullanılır.
# Ad sabit olduğu için modül yüklenirken kullanılabilir; asıl yazı tipi apply_theme'de oluşturulur.
TITLE_FONT = "AppTitle"
HEADER_FONT = "AppHeader"
MENU_FONT = "AppMenu"
BOLD_FONT = "AppBold"
CARD_VALUE_FONT = "AppCardValue"
SMALL_FONT = "AppSmall"
FONT_SPECS = {  # ad: (boyut, kalınlık)
    TITLE_FONT: (18, "bold"),
    HEADER_FONT: (13, "bold"),
    MENU_FONT: (11, "normal"),
    BOLD_FONT: (BASE_SIZE, "bold"),
    CARD_VALUE_FONT: (20, "bold"),
    SMALL_FONT: (9, "normal"),
}
# Tk, Python tarafında referansı kalmayan adlandırılmış yazı tipini siler; bu yüzden saklanır.
_fonts = {}

# Tablolarda çift/tek satırların etiketleri (fill_table verir, create_table renklendirir).
ZEBRA_TAGS = ("even", "odd")


def choose_font_family(root) -> str:
    """Sistemde yüklü yazı tiplerinden adaylar listesindeki ilkini döner."""
    installed = set(tkfont.families(root))
    for family in FONT_CANDIDATES:
        if family in installed:
            return family
    return "TkDefaultFont"  # Hiçbiri yoksa Tk'nin varsayılanı


def _create_fonts(root) -> None:
    """Tk'nin varsayılan yazı tiplerini ve uygulamanın adlandırılmış yazı tiplerini seçilen aileye ayarlar."""
    family = choose_font_family(root)
    for name in ("TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkMenuFont", "TkCaptionFont"):
        tkfont.nametofont(name, root=root).configure(family=family, size=BASE_SIZE)
    for name, (size, weight) in FONT_SPECS.items():
        _fonts[name] = tkfont.Font(root=root, name=name, family=family, size=size, weight=weight)


def _configure_button(style, name: str, bg: str, fg: str, hover: str, pressed: str,
                      border: str, disabled_bg: str = HEADING_BG) -> None:
    """Düz bir buton stili tanımlar: zemin, yazı, kenarlık ve fare üstü/basılı/devre dışı renkleri."""
    # relief="solid": clam yalnızca 1 piksellik dış kenarlığı (bordercolor) çizer, kabartma olmaz.
    # width=-6: en az 6 karakter genişlik (clam'in varsayılanı -11 dar pencerede fazla yer kaplıyor).
    # focuscolor=bg: clam'in kesikli odak çizgisi gizlenir; odak yerine koyu kenarlıkla gösterilir.
    style.configure(name, background=bg, foreground=fg, bordercolor=border,
                    lightcolor=bg, darkcolor=bg, focuscolor=bg, relief="solid",
                    padding=(10, 5), width=-6, anchor="center")
    # map: widget'ın durumuna (active=fare üstünde, pressed=basılı...) göre renk değiştirir.
    # Liste sırası önemlidir: ilk eşleşen durum kullanılır.
    background = [("disabled", disabled_bg), ("pressed", pressed), ("active", hover)]
    style.map(name, background=background, lightcolor=background, darkcolor=background,
              bordercolor=[("disabled", disabled_bg), ("focus", TEXT)],
              foreground=[("disabled", MUTED)])


def _configure_buttons(style) -> None:
    """İkincil (varsayılan), birincil (Accent), tehlike (Danger) ve sade (Link) butonları tanımlar."""
    _configure_button(style, "TButton", SURFACE, TEXT, HOVER, PRESSED, BORDER)
    _configure_button(style, "Accent.TButton", ACCENT, "white", ACCENT_DARK, ACCENT_PRESSED,
                      ACCENT, DISABLED_BG)
    _configure_button(style, "Danger.TButton", DANGER, "white", DANGER_DARK, DANGER_PRESSED,
                      DANGER, DISABLED_BG)
    _configure_button(style, "Link.TButton", SURFACE, MUTED, HOVER, PRESSED, SURFACE)


def _configure_inputs(style, root) -> None:
    """Giriş kutusu ve açılır liste: beyaz zemin, ince kenarlık, odaklanınca vurgu renkli kenarlık."""
    for name in ("TEntry", "TCombobox"):
        style.configure(name, fieldbackground=SURFACE, foreground=TEXT, bordercolor=BORDER,
                        lightcolor=SURFACE, darkcolor=SURFACE, insertcolor=TEXT, padding=(6, 3),
                        selectbackground=ACCENT, selectforeground="white")
        style.map(name, bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
                  darkcolor=[("focus", ACCENT)], foreground=[("disabled", MUTED)])
    # Salt okunur giriş kutusu (ör. güncellemede Oda No) gri görünür, değiştirilemeyeceği belli olsun.
    style.map("TEntry", fieldbackground=[("readonly", HEADING_BG), ("disabled", HEADING_BG)])
    # Açılır liste salt okunur da olsa beyaz kalır; seçili yazı açık vurgu rengiyle gösterilir.
    style.map("TCombobox", fieldbackground=[("readonly", SURFACE)],
              selectbackground=[("readonly", ACCENT_LIGHT)], selectforeground=[("readonly", TEXT)],
              background=[("active", HOVER), ("pressed", PRESSED)])
    style.configure("TCombobox", background=SURFACE, arrowcolor=MUTED, arrowsize=14)
    # Açılan listenin kendisi klasik tk Listbox'tır; seçenek veritabanıyla renklendirilir.
    root.option_add("*TCombobox*Listbox.background", SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "white")


def _configure_table(style) -> None:
    """Tablo: yüksek satırlar, düz açık başlık, vurgu renkli seçili satır ve ince kaydırma çubuğu."""
    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, foreground=TEXT,
                    bordercolor=BORDER, lightcolor=SURFACE, darkcolor=SURFACE, rowheight=26)
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
    style.configure("Treeview.Heading", background=HEADING_BG, foreground=TEXT, font=BOLD_FONT,
                    relief="flat", bordercolor=BORDER, lightcolor=HEADING_BG, darkcolor=HEADING_BG,
                    padding=(2, 4))
    style.map("Treeview.Heading", background=[("active", HOVER)])
    style.configure("TScrollbar", background=HEADING_BG, troughcolor=SURFACE, bordercolor=BORDER,
                    lightcolor=HEADING_BG, darkcolor=HEADING_BG, arrowcolor=MUTED, gripcount=0)
    style.map("TScrollbar", background=[("active", BORDER)])


def _configure_containers(style) -> None:
    """Çerçeve, etiket, başlıklı kutu (LabelFrame) ve sekme (Notebook) görünümleri."""
    style.configure("TFrame", background=SURFACE)
    style.configure("Page.TFrame", background=BG)  # Sayfa zemini
    style.configure("Card.TFrame", background=SURFACE, bordercolor=BORDER, relief="solid",
                    borderwidth=1)
    style.configure("TLabel", background=SURFACE, foreground=TEXT)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Title.TLabel", font=TITLE_FONT)
    style.configure("TSeparator", background=BORDER)
    style.configure("TLabelframe", background=SURFACE, bordercolor=BORDER, lightcolor=SURFACE,
                    darkcolor=SURFACE, relief="solid", borderwidth=1)
    style.configure("TLabelframe.Label", background=SURFACE, foreground=TEXT, font=BOLD_FONT)
    style.configure("TNotebook", background=BG, bordercolor=BORDER, lightcolor=SURFACE,
                    darkcolor=SURFACE, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background=HEADING_BG, foreground=MUTED, bordercolor=BORDER,
                    lightcolor=HEADING_BG, darkcolor=HEADING_BG, padding=(14, 7))
    # Seçili sekme beyazdır ve sekme içeriğiyle birleşir; clam'in seçili sekmeyi küçültmesi de kapatılır.
    style.map("TNotebook.Tab",
              background=[("selected", SURFACE), ("active", HOVER)],
              lightcolor=[("selected", SURFACE), ("active", HOVER)],
              foreground=[("selected", ACCENT_DARK), ("active", TEXT)],
              padding=[("selected", (14, 7))])


def apply_theme(root: tk.Tk) -> None:
    """clam temasını seçer, yazı tiplerini ayarlar ve tüm ortak ttk stillerini tanımlar (bir kez çağrılır)."""
    _create_fonts(root)
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    # "." tüm stillerin atasıdır: burada verilen değerler her widget'a varsayılan olur.
    style.configure(".", background=SURFACE, foreground=TEXT, font="TkDefaultFont",
                    selectbackground=ACCENT, selectforeground="white", troughcolor=BG)
    _configure_containers(style)
    _configure_buttons(style)
    _configure_inputs(style, root)
    _configure_table(style)
