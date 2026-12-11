"""Yönetici giriş ekranı ve yönetici paneli (dashboard, oda/rezervasyon yönetimi, müşteriler, doluluk, gelir).

Bu dosyada hiçbir hesaplama, sayma veya filtreleme yapılmaz; istatistikler, doğrulama,
uygunluk ve şifre kontrolü Hotel sınıfındadır. Burada yalnızca Hotel metotları çağrılır
ve sonuçları gösterilir.
"""

import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from gui.charts import MATPLOTLIB_AVAILABLE, show_revenue_chart
from gui.theme import (
    ACCENT,
    ACCENT_DARK,
    BOLD_FONT,
    BORDER,
    CARD_VALUE_FONT,
    DANGER,
    DANGER_DARK,
    HEADER_FONT,
    LIGHT_FG,
    LOGIN_BG,
    MENU_FONT,
    MUTED,
    SIDEBAR_BG,
    SIDEBAR_HOVER,
    SIDEBAR_MUTED,
    SMALL_FONT,
    SURFACE,
    TITLE_FONT,
)
from gui.widgets import (
    ROOM_COLUMNS,
    add_form_row,
    create_details_frame,
    create_table,
    fill_room_table,
    fill_table,
    format_percent,
    format_price,
    set_entry,
    selected_row_id,
    show_details,
    status_text,
)
from models import ROOM_TYPES, date_to_str

# Renkler ve yazı tipleri gui/theme.py'den gelir (tek kaynak). Yönetici paneli koyu yan menü ve
# mavi başlık şeridiyle müşteri panelinden ayrı görünür; butonlar, tablolar ve giriş kutuları ortaktır.
SIDEBAR_WIDTH = 180


def configure_admin_styles() -> None:
    """Yönetici ekranlarına özel ttk stillerini tanımlar; yalnızca 'Admin.' önekli stiller değişir, müşteri paneli etkilenmez."""
    style = ttk.Style()
    style.configure("Admin.Login.TFrame", background=LOGIN_BG)
    style.configure("Admin.Header.TLabel", background=ACCENT, foreground="white",
                    font=HEADER_FONT, padding=(14, 7))
    # Admin.Treeview ortak Treeview stilini devralır; yalnızca başlığı lacivert yapılır.
    style.configure("Admin.Treeview.Heading", background=SIDEBAR_BG, foreground="white",
                    bordercolor=SIDEBAR_BG, lightcolor=SIDEBAR_BG, darkcolor=SIDEBAR_BG)
    style.map("Admin.Treeview.Heading", background=[("active", SIDEBAR_HOVER)])


def create_flat_button(parent, text: str, command, bg: str = SIDEBAR_BG,
                       active_bg: str = SIDEBAR_HOVER) -> tk.Button:
    """Koyu zemin için düz, açık yazılı bir tk butonu oluşturur (yerleşimi çağıran yapar)."""
    return tk.Button(
        parent, text=text, command=command, anchor="w", font=MENU_FONT,
        bg=bg, fg=LIGHT_FG, activebackground=active_bg, activeforeground="white",
        relief="flat", bd=0, highlightthickness=0, padx=16, pady=8, cursor="hand2",
    )


def add_button_row(parent, buttons) -> ttk.Frame:
    """(metin, komut, stil) demetlerinden yan yana butonlar içeren bir çerçeve oluşturur (yerleşimi çağıran yapar)."""
    row = ttk.Frame(parent)
    for text, command, style in buttons:
        ttk.Button(row, text=text, command=command, style=style).pack(side="left", padx=(0, 5))
    return row


# ----------------------------------------------------------------------
# Yönetici giriş ekranı
# ----------------------------------------------------------------------
class AdminLoginPage(ttk.Frame):
    """Yönetici giriş ekranı: kullanıcı adı ve şifre ister; kontrolü App/Hotel yapar."""

    def __init__(self, parent, app) -> None:
        """Koyu zemin üzerinde ortalanmış giriş kartını oluşturur."""
        configure_admin_styles()
        super().__init__(parent, style="Admin.Login.TFrame")
        self.app = app

        card = tk.Frame(self, bg=SIDEBAR_BG, padx=40, pady=30)
        card.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(card, text="Yönetici Girişi", font=TITLE_FONT, bg=SIDEBAR_BG, fg="white").grid(
            row=0, column=0, columnspan=2, pady=(0, 4))
        tk.Label(card, text="Yönetim paneline erişmek için giriş yapın.", bg=SIDEBAR_BG, fg=SIDEBAR_MUTED).grid(
            row=1, column=0, columnspan=2, pady=(0, 20))
        self.username_entry = self._add_field(card, 2, "Kullanıcı Adı:")
        self.password_entry = self._add_field(card, 3, "Şifre:", show="*")

        create_flat_button(card, "Giriş Yap", self.login, bg=ACCENT, active_bg=ACCENT_DARK).grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=(20, 6))
        create_flat_button(card, "Ana Sayfaya Dön", self._back_home,
                           bg=SIDEBAR_HOVER, active_bg=LOGIN_BG).grid(row=5, column=0, columnspan=2, sticky="ew")

    def _add_field(self, card, row: int, label: str, show: str = "") -> ttk.Entry:
        """Karta etiket ve giriş kutusundan oluşan bir satır ekler; kutuda Enter tuşu girişi başlatır."""
        tk.Label(card, text=label, bg=SIDEBAR_BG, fg=LIGHT_FG).grid(row=row, column=0, sticky="w", pady=6)
        entry = ttk.Entry(card, width=28, show=show)
        entry.grid(row=row, column=1, sticky="w", padx=(10, 0), pady=6)
        entry.bind("<Return>", self.login)
        return entry

    def on_show(self) -> None:
        """Ekran her açıldığında imleci kullanıcı adı kutusuna koyar."""
        self.username_entry.focus_set()

    def login(self, event=None) -> None:
        """Bilgileri App.login_admin'e gönderir; başarısızsa şifreyi temizler (hata mesajını run_safely gösterir)."""
        if not self.app.login_admin(self.username_entry.get(), self.password_entry.get()):
            self.password_entry.delete(0, "end")
            self.password_entry.focus_set()

    def clear(self) -> None:
        """Kullanıcı adı ve şifre kutularını boşaltır (oturum kapatılınca ve ana sayfaya dönülünce çağrılır)."""
        self.username_entry.delete(0, "end")
        self.password_entry.delete(0, "end")

    def _back_home(self) -> None:
        """Yazılmış kullanıcı adı/şifreyi temizleyip ana sayfaya döner (bilgiler ekranda kalmasın)."""
        self.clear()
        self.app.show_frame("home")


# ----------------------------------------------------------------------
# Panel bölümleri
# ----------------------------------------------------------------------
class AdminSection(ttk.Frame):
    """Tüm panel bölümlerinin ortak tabanı: renkli başlık şeridi ve altında beyaz içerik kartı (self.body)."""

    def __init__(self, parent, app, title: str) -> None:
        """Açık zemin üzerinde başlık şeridini ve bölüm içeriğinin yerleşeceği beyaz kartı oluşturur."""
        super().__init__(parent, style="Page.TFrame")
        self.app = app
        self.title = title
        self.header = ttk.Label(self, text=title, style="Admin.Header.TLabel")
        self.header.pack(fill="x", padx=10, pady=(10, 0))
        self.body = ttk.Frame(self, style="Card.TFrame", padding=10)
        self.body.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def on_show(self) -> None:
        """Bölüm her açıldığında çağrılır; verisi olan bölümler bunu ezip tazeler."""
        pass

    def reset(self) -> None:
        """Oturum kapatılınca çağrılır; girilmiş arama/form/tarih bilgisi olan bölümler bunu ezip temizler."""
        pass


# Özet kartları: (get_summary anahtarı, başlık, biçimlendirme fonksiyonu, alt not).
SUMMARY_CARDS = (
    ("toplam_oda", "Toplam Oda", str, ""),
    ("dolu_oda", "Bugün Dolu Oda", str, ""),
    ("bos_oda", "Bugün Boş Oda", str, ""),
    ("aktif_rezervasyon", "Aktif Rezervasyon", str, "Devam eden ve gelecekteki"),
    ("musteri_sayisi", "Otelde Konaklayan (Bugün)", str, "Bugün otelde kalan farklı müşteri"),
    ("toplam_musteri", "Toplam Müşteri", str, "Tüm zamanlar, farklı telefon (iptaller dahil)"),
    ("toplam_gelir", "Toplam Gelir", format_price, "İptaller hariç"),
)
CARD_COLUMNS = 2  # Dar pencerede (800 px) de büyük değerler kesilmesin diye iki sütun


def create_card(parent, row: int, column: int, label: str, note: str = "", columnspan: int = 1) -> tk.StringVar:
    """Başlık, büyük değer ve küçük nottan oluşan bir kart ekler; değerin StringVar'ını döner."""
    card = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1,
                    padx=14, pady=10)
    card.grid(row=row, column=column, columnspan=columnspan, sticky="nsew", padx=5, pady=4)
    value = tk.StringVar()
    tk.Label(card, text=label, bg=SURFACE, fg=MUTED, font=BOLD_FONT).pack(anchor="w")
    tk.Label(card, textvariable=value, bg=SURFACE, fg=SIDEBAR_BG, font=CARD_VALUE_FONT).pack(
        anchor="w", pady=(2, 0))
    tk.Label(card, text=note, bg=SURFACE, fg=MUTED, font=SMALL_FONT).pack(anchor="w")
    return value


def create_search_bar(parent, on_search, on_show_all, hint: str) -> ttk.Entry:
    """Arama kutusu, 'Ara' ve 'Tümünü Göster' butonlarından oluşan satırı ekler; Enter da arar. Kutuyu döner."""
    bar = ttk.Frame(parent)
    bar.pack(fill="x")
    ttk.Label(bar, text="Ara:").pack(side="left")
    entry = ttk.Entry(bar, width=20)
    entry.pack(side="left", padx=5)
    entry.bind("<Return>", on_search)
    ttk.Button(bar, text="Ara", command=on_search, style="Accent.TButton").pack(side="left")
    ttk.Button(bar, text="Tümünü Göster", command=on_show_all).pack(side="left", padx=5)
    ttk.Label(bar, text=hint, style="Muted.TLabel").pack(side="left")
    return entry


class SummarySection(AdminSection):
    """Özet (dashboard): otelin bugünkü durumunu kartlarla gösterir; değerler Hotel.get_summary'den gelir."""

    def __init__(self, parent, app, title: str) -> None:
        """Özet kartlarını oluşturur."""
        super().__init__(parent, app, title)
        cards = ttk.Frame(self.body)
        cards.pack(fill="x")
        self.card_vars = {}
        for index, (key, label, _, note) in enumerate(SUMMARY_CARDS):
            row, column = divmod(index, CARD_COLUMNS)
            # Kart sayısı tekse son kart (Toplam Gelir) satırda yalnız kalır; boşluk olmasın diye tüm satırı kaplar.
            is_last = index == len(SUMMARY_CARDS) - 1
            span = CARD_COLUMNS - column if is_last else 1
            self.card_vars[key] = create_card(cards, row, column, label, note, columnspan=span)
        for column in range(CARD_COLUMNS):
            cards.columnconfigure(column, weight=1, uniform="card")

    def on_show(self) -> None:
        """Bugünün tarihini başlıkta gösterir ve kartları Hotel'den alınan güncel değerlerle doldurur."""
        today = date.today()
        self.header.configure(text=f"{self.title}  |  Bugün: {date_to_str(today)}")
        summary = self.app.run_safely(self.app.hotel.get_summary, today)
        if summary is None:
            return
        for key, _, formatter, _ in SUMMARY_CARDS:
            self.card_vars[key].set(formatter(summary[key]))


class RoomSection(AdminSection):
    """Oda Yönetimi: odaları listeler; oda ekleme, güncelleme ve silme işlemlerini Hotel'e yaptırır."""

    def __init__(self, parent, app, title: str) -> None:
        """Oda formunu (alta) ve oda tablosunu (kalan alana) yerleştirir."""
        super().__init__(parent, app, title)
        # Form önce alta yerleştirilir ki pencere küçülünce tablo küçülsün, butonlar görünür kalsın.
        self._build_form()
        self.table = create_table(self.body, ROOM_COLUMNS, height=8, style="Admin.Treeview")
        self.table.bind("<<TreeviewSelect>>", self._on_select)

    def _build_form(self) -> None:
        """Oda No, Tip, Kapasite ve Gecelik Fiyat alanlarını ve işlem butonlarını kurar."""
        form = ttk.LabelFrame(self.body, text="Oda Bilgileri", padding=(10, 5))
        form.pack(side="bottom", fill="x", pady=(10, 0))
        # Sözlüğün sırası Hotel.add_room ve update_room parametre sırasıyla aynıdır.
        self.form = {
            "no": add_form_row(form, 0, "Oda No:"),
            "tip": add_form_row(form, 1, "Tip:", widget_class=ttk.Combobox),
            "kapasite": add_form_row(form, 2, "Kapasite:", "kişi"),
            "fiyat": add_form_row(form, 3, "Gecelik Fiyat:", "TL"),
        }
        self.form["tip"].configure(values=ROOM_TYPES, state="readonly")
        add_button_row(form, (
            ("Ekle", self._add_room, "Accent.TButton"),
            ("Güncelle", self._update_room, "Accent.TButton"),
            ("Sil", self._delete_room, "Danger.TButton"),
            ("Temizle", self._clear_form, "TButton"),
        )).grid(row=4, column=0, columnspan=4, sticky="w", padx=5, pady=(8, 4))

    def on_show(self) -> None:
        """Oda tablosunu Hotel'den tazeler ve formu boşaltır."""
        rooms = self.app.run_safely(self.app.hotel.get_rooms)
        if rooms is not None:
            fill_room_table(self.table, rooms)
        self._clear_form()

    def _form_values(self) -> list:
        """Formdaki değerleri Hotel metotlarının parametre sırasıyla döner."""
        return [widget.get() for widget in self.form.values()]

    def _clear_form(self) -> None:
        """Formu boşaltır, Oda No'yu yeniden yazılabilir yapar ve tablo seçimini kaldırır."""
        for widget in self.form.values():
            set_entry(widget, "")
        self.form["no"].configure(state="normal")
        self.table.selection_remove(*self.table.selection())

    def _selected_room_no(self):
        """Tabloda seçili odanın numarasını döner; seçim yoksa uyarı gösterip None döner."""
        return selected_row_id(self.table, self, "Lütfen tablodan bir oda seçin.")

    def _on_select(self, event=None) -> None:
        """Seçilen odanın bilgilerini Hotel'den alıp forma yazar; Oda No değiştirilemez olur."""
        selection = self.table.selection()
        if not selection:
            return
        room = self.app.run_safely(self.app.hotel.get_room, selection[0])
        if room is None:
            return
        set_entry(self.form["no"], room.no)
        set_entry(self.form["tip"], room.tip)
        set_entry(self.form["kapasite"], room.kapasite)
        set_entry(self.form["fiyat"], room.gecelik_fiyat)
        # Güncellemede oda numarası değişmez.
        self.form["no"].configure(state="readonly")

    def reset(self) -> None:
        """Oturum kapatılınca oda formunu ve tablo seçimini temizler."""
        self._clear_form()

    def _add_room(self) -> None:
        """Formdaki bilgilerle yeni oda ekler (aynı numara varsa Hotel reddeder)."""
        room = self.app.run_safely(self.app.hotel.add_room, *self._form_values())
        if room is None:
            return
        messagebox.showinfo("Oda Eklendi", f"{room.no} numaralı oda eklendi.", parent=self)
        self.on_show()

    def _update_room(self) -> None:
        """Seçili odanın tipini, kapasitesini ve fiyatını günceller."""
        if self._selected_room_no() is None:
            return
        room = self.app.run_safely(self.app.hotel.update_room, *self._form_values())
        if room is None:
            return
        messagebox.showinfo("Oda Güncellendi", f"{room.no} numaralı oda güncellendi.", parent=self)
        self.on_show()

    def _delete_room(self) -> None:
        """Seçili odayı siler: önce Hotel silinebilir mi diye bakar (değilse sebebi gösterilir), sonra onay alır."""
        no = self._selected_room_no()
        if no is None:
            return
        # Silinemeyecek oda için önce "silinsin mi?" sorup sonra "silinemez" dememek için kontrol önce yapılır.
        if self.app.run_safely(self.app.hotel.check_room_deletable, no) is None:
            return
        if not messagebox.askyesno("Silme Onayı", f"{no} numaralı oda silinsin mi?", parent=self):
            return
        if self.app.run_safely(self.app.hotel.delete_room, no) is None:
            return
        messagebox.showinfo("Oda Silindi", f"{no} numaralı oda silindi.", parent=self)
        self.on_show()


# Rezervasyon tablosunun sütunları: (anahtar, başlık, genişlik).
RESERVATION_COLUMNS = (
    ("id", "No", 40),
    ("musteri", "Müşteri", 110),
    ("oda", "Oda", 45),
    ("giris", "Giriş", 80),
    ("cikis", "Çıkış", 80),
    ("kisi", "Kişi", 40),
    ("ucret", "Ücret", 100),
    ("durum", "Durum", 85),
)
# Dar pencerede (800 px) form ile bilgi kutusu yan yana sığsın diye form kutuları biraz daraltılır.
EDIT_ENTRY_WIDTH = 14


class SearchableSection(AdminSection):
    """Arama satırı olan ve rezervasyon tablosu gösteren bölümlerin ortak tabanı (arama Hotel'de yapılır)."""

    SEARCH_HINT = ""  # Arama kutusunun yanındaki gri ipucu

    def __init__(self, parent, app, title: str) -> None:
        """Arama satırını kurar; tabloyu alt sınıf oluşturur (self.table)."""
        super().__init__(parent, app, title)
        self.query = ""  # Tablo yenilenirken kullanılan son arama metni
        self.search_entry = create_search_bar(self.body, self._search, self._show_all, self.SEARCH_HINT)

    def _refresh_table(self):
        """Son arama metniyle Hotel'den rezervasyonları alıp tabloya yazar; listeyi döner (hatada None)."""
        reservations = self.app.run_safely(self.app.hotel.search_reservations, self.query)
        if reservations is None:
            return None
        fill_table(self.table, [self._table_row(rez) for rez in reservations])
        return reservations

    def _status_text(self, rez) -> str:
        """Rezervasyonun Hotel'den alınan türetilmiş durumunu (Aktif/Tamamlandı/İptal) ekran metnine çevirir."""
        return status_text(self.app.hotel.reservation_status(rez))

    def _table_row(self, rez):
        """Rezervasyonu tablo satırına (satır kimliği, değerler) çevirir; alt sınıf yazar."""
        raise NotImplementedError

    def _clear_form(self) -> None:
        """Arama sonrası temizlenecek seçim/form varsa alt sınıf ezer."""
        pass

    def _search(self, event=None) -> None:
        """Arama kutusundaki metinle tabloyu süzdürür; sonuç boşsa bilgi verir."""
        self.query = self.search_entry.get()
        reservations = self._refresh_table()
        self._clear_form()
        if reservations is not None and not reservations:  # Arama başarılı ama sonuç boş
            messagebox.showinfo("Sonuç", "Aramaya uygun rezervasyon bulunamadı.", parent=self)

    def reset(self) -> None:
        """Arama kutusunu, son arama metnini ve seçimi/formu temizler (tablo bir sonraki açılışta tazelenir)."""
        set_entry(self.search_entry, "")
        self.query = ""
        self._clear_form()

    def _show_all(self) -> None:
        """Aramayı temizleyip tüm rezervasyonları gösterir."""
        self.reset()
        self._refresh_table()


class ReservationSection(SearchableSection):
    """Rezervasyon Yönetimi: arama, listeleme, detay, güncelleme ve iptal (kurallar Hotel'de)."""

    SEARCH_HINT = "No, ad, telefon, oda"

    def __init__(self, parent, app, title: str) -> None:
        """Arama satırı tabanda kurulur; burada düzenleme/detay alanı (alta) ve rezervasyon tablosu eklenir."""
        super().__init__(parent, app, title)
        # Düzenleme alanı tablodan önce alta yerleştirilir; tablo kalan alanı doldurur.
        self._build_edit_area()
        self.table = create_table(self.body, RESERVATION_COLUMNS, height=6, style="Admin.Treeview")
        self.table.bind("<<TreeviewSelect>>", self._on_select)

    def _build_edit_area(self) -> None:
        """Solda düzenleme formunu, sağda rezervasyon bilgi kutusunu kurar."""
        area = ttk.Frame(self.body)
        area.pack(side="bottom", fill="x", pady=(10, 0))
        form = ttk.LabelFrame(area, text="Rezervasyonu Düzenle", padding=(5, 2))
        form.pack(side="left", fill="y")
        # Sözlüğün sırası Hotel.update_reservation parametre sırasıyla ve
        # reservation_details sözlüğünün anahtarlarıyla aynıdır.
        self.form = {
            "ad": add_form_row(form, 0, "Ad:"),
            "soyad": add_form_row(form, 1, "Soyad:"),
            "telefon": add_form_row(form, 2, "Telefon:"),
            "oda_no": add_form_row(form, 3, "Oda No:", widget_class=ttk.Combobox),
            "giris": add_form_row(form, 4, "Giriş Tarihi:", calendar=True),
            "cikis": add_form_row(form, 5, "Çıkış Tarihi:", calendar=True),
            "kisi_sayisi": add_form_row(form, 6, "Kişi Sayısı:"),
        }
        for entry in self.form.values():
            entry.configure(width=EDIT_ENTRY_WIDTH)
        add_button_row(form, (
            ("Güncelle", self._update_reservation, "Accent.TButton"),
            ("İptal Et", self._cancel_reservation, "Danger.TButton"),
        )).grid(row=7, column=0, columnspan=3, sticky="w", padx=5, pady=(6, 2))

        details, self.detail_vars = create_details_frame(area)
        details.configure(padding=(10, 2))
        details.pack(side="left", fill="both", expand=True, padx=(10, 0))

    def on_show(self) -> None:
        """Oda seçeneklerini ve tabloyu tazeler; seçimi, formu ve detayı temizler."""
        rooms = self.app.run_safely(self.app.hotel.get_rooms)
        if rooms is not None:
            self.form["oda_no"]["values"] = [str(room.no) for room in rooms]
        self._refresh_table()
        self._clear_form()

    def _table_row(self, rez):
        """Rezervasyonu tablo satırına (satır kimliği, gösterilecek değerler) çevirir."""
        values = (
            rez.id, f"{rez.ad} {rez.soyad}", rez.oda_no, date_to_str(rez.giris), date_to_str(rez.cikis),
            rez.kisi_sayisi, format_price(rez.toplam_ucret), self._status_text(rez),
        )
        return str(rez.id), values

    def _clear_form(self) -> None:
        """Tablo seçimini, düzenleme formunu ve bilgi kutusunu temizler."""
        self.table.selection_remove(*self.table.selection())
        for entry in self.form.values():
            set_entry(entry, "")
        show_details(self.detail_vars, None)

    def _selected_id(self):
        """Tabloda seçili rezervasyonun numarasını döner; seçim yoksa uyarı gösterip None döner."""
        return selected_row_id(self.table, self, "Lütfen tablodan bir rezervasyon seçin.")

    def _on_select(self, event=None) -> None:
        """Seçilen rezervasyonun bilgilerini Hotel'den alıp bilgi kutusunda ve düzenleme formunda gösterir."""
        selection = self.table.selection()
        if not selection:
            return
        details = self.app.run_safely(self.app.hotel.reservation_details, selection[0])
        show_details(self.detail_vars, details)
        if details is None:
            return
        for key, entry in self.form.items():
            set_entry(entry, details[key])

    def _reload_and_select(self, rez_id: int) -> None:
        """Tabloyu son aramayla tazeler; rezervasyon listede hâlâ varsa yeniden seçer (seçim formu ve detayı tazeler)."""
        self._refresh_table()
        self._clear_form()
        if self.table.exists(str(rez_id)):
            self.table.selection_set(str(rez_id))
            self.table.see(str(rez_id))

    def _update_reservation(self) -> None:
        """Seçili rezervasyonu formdaki bilgilerle günceller; uygunluk ve çakışmayı Hotel yeniden kontrol eder."""
        rez_id = self._selected_id()
        if rez_id is None:
            return
        values = [entry.get() for entry in self.form.values()]
        rez = self.app.run_safely(self.app.hotel.update_reservation, rez_id, *values)
        if rez is None:
            return
        messagebox.showinfo(
            "Rezervasyon Güncellendi",
            f"{rez.id} numaralı rezervasyon güncellendi.\nYeni toplam ücret: {format_price(rez.toplam_ucret)}",
            parent=self,
        )
        self._reload_and_select(rez.id)

    def _cancel_reservation(self) -> None:
        """Onay alarak seçili rezervasyonu iptal eder (zaten iptal edilmişse Hotel uyarır)."""
        rez_id = self._selected_id()
        if rez_id is None:
            return
        question = f"{rez_id} numaralı rezervasyonu iptal etmek istediğinize emin misiniz?"
        if not messagebox.askyesno("İptal Onayı", question, parent=self):
            return
        rez = self.app.run_safely(self.app.hotel.cancel_reservation, rez_id)
        if rez is None:
            return
        messagebox.showinfo("İptal Edildi", f"{rez.id} numaralı rezervasyon iptal edildi.", parent=self)
        self._reload_and_select(rez.id)


# Müşteri tablosunun sütunları: (anahtar, başlık, genişlik). Her satır bir rezervasyondur.
CUSTOMER_COLUMNS = (
    ("ad", "Ad", 80),
    ("soyad", "Soyad", 80),
    ("telefon", "Telefon", 95),
    ("id", "Rez. No", 60),
    ("oda", "Oda", 45),
    ("giris", "Giriş", 80),
    ("cikis", "Çıkış", 80),
    ("durum", "Durum", 85),
)


class CustomerSection(SearchableSection):
    """Müşteriler: rezervasyon yapmış müşterileri (iptaller dahil) listeler; yalnızca görüntüleme."""

    SEARCH_HINT = "Ad, telefon, rez. no, oda"

    def __init__(self, parent, app, title: str) -> None:
        """Arama satırı tabanda kurulur; burada müşteri tablosu eklenir."""
        super().__init__(parent, app, title)
        self.table = create_table(self.body, CUSTOMER_COLUMNS, height=12, style="Admin.Treeview")

    def on_show(self) -> None:
        """Tabloyu son arama metniyle tazeler (arama korunur)."""
        self._refresh_table()

    def _table_row(self, rez):
        """Rezervasyonu müşteri tablosu satırına çevirir."""
        values = (
            rez.ad, rez.soyad, rez.telefon, rez.id, rez.oda_no,
            date_to_str(rez.giris), date_to_str(rez.cikis), self._status_text(rez),
        )
        return str(rez.id), values


# Doluluk tablolarının sütunları: (anahtar, başlık, genişlik).
OCCUPANCY_ROOM_COLUMNS = (("no", "Oda No", 70), ("tip", "Tip", 90))
GUEST_COLUMNS = (
    ("id", "Rez. No", 60),
    ("musteri", "Ad Soyad", 130),
    ("telefon", "Telefon", 95),
    ("oda", "Oda", 45),
    ("giris", "Giriş", 80),
    ("cikis", "Çıkış", 80),
)


class OccupancySection(AdminSection):
    """Doluluk: seçilen tarihteki doluluk oranını, dolu/boş odaları ve o gece kalan müşterileri gösterir."""

    def __init__(self, parent, app, title: str) -> None:
        """Tarih satırını, doluluk etiketini ve üç tabloyu kurar."""
        super().__init__(parent, app, title)
        self._build_date_bar()
        self.summary_var = tk.StringVar()
        self.table_frames = {}  # tablo -> (çerçeve, tarihsiz başlık)
        ttk.Label(self.body, textvariable=self.summary_var, font=HEADER_FONT).pack(anchor="w", pady=(8, 0))
        rooms_row = ttk.Frame(self.body)
        rooms_row.pack(fill="both", expand=True)
        self.occupied_table = self._add_table(rooms_row, "Dolu Odalar", OCCUPANCY_ROOM_COLUMNS, side="left")
        self.empty_table = self._add_table(rooms_row, "Boş Odalar", OCCUPANCY_ROOM_COLUMNS, side="left")
        self.guest_table = self._add_table(self.body, "O Tarihte Otelde Bulunan Müşteriler", GUEST_COLUMNS)

    def _build_date_bar(self) -> None:
        """Takvim butonlu tarih kutusunu ve 'Göster' butonunu kurar; Enter da gösterir."""
        bar = ttk.Frame(self.body)
        bar.pack(fill="x")
        self.date_entry = add_form_row(bar, 0, "Tarih:", calendar=True)
        self.date_entry.bind("<Return>", self._show)
        ttk.Button(bar, text="Göster", command=self._show, style="Accent.TButton").grid(row=0, column=3, padx=5)

    def _add_table(self, parent, title: str, columns, side: str = "top") -> ttk.Treeview:
        """Başlıklı bir çerçeve içine tablo koyar; tabloyu döner (çerçeve ve başlık self.table_frames'te saklanır)."""
        frame = ttk.LabelFrame(parent, text=title, padding=(5, 0, 5, 5))
        frame.pack(side=side, fill="both", expand=True, padx=(0, 5) if side == "left" else 0, pady=(8, 0))
        table = create_table(frame, columns, height=4, style="Admin.Treeview")
        self.table_frames[table] = (frame, title)
        return table

    def on_show(self) -> None:
        """İlk açılışta tarihi bugüne ayarlar; sonraki açılışlarda girilen tarihi koruyup yeniden hesaplar."""
        if not self.date_entry.get().strip():
            set_entry(self.date_entry, date_to_str(date.today()))
        self._show()

    def reset(self) -> None:
        """Tarih kutusunu boşaltır; bir sonraki açılışta on_show tarihi yeniden bugüne ayarlar."""
        set_entry(self.date_entry, "")

    def _show(self, event=None) -> None:
        """Tarihi Hotel'e doğrulatır (hatalıysa tek mesaj), sonra etiketi ve tabloları doldurur."""
        day = self.date_entry.get()
        summary = self.app.run_safely(self.app.hotel.get_summary, day)
        if summary is None:
            return
        self.summary_var.set(
            f"Doluluk Oranı: {format_percent(summary['doluluk_orani'])}  "
            f"({summary['dolu_oda']} / {summary['toplam_oda']} oda dolu)"
        )
        self._fill_room_table(self.occupied_table, self.app.hotel.occupied_rooms_on, day)
        self._fill_room_table(self.empty_table, self.app.hotel.empty_rooms_on, day)
        guests = self.app.run_safely(self.app.hotel.guests_on, day)
        if guests is not None:
            self._set_title(self.guest_table, day)
            fill_table(self.guest_table, [self._guest_row(rez) for rez in guests])

    def _fill_room_table(self, table, hotel_method, day: str) -> None:
        """Hotel'den o tarihin odalarını alıp tabloya yazar ve çerçeve başlığına tarihi ekler."""
        rooms = self.app.run_safely(hotel_method, day)
        if rooms is None:
            return
        self._set_title(table, day)
        fill_table(table, [(str(room.no), (room.no, room.tip.capitalize())) for room in rooms])

    def _set_title(self, table, day: str) -> None:
        """Tablonun çerçeve başlığına seçilen tarihi ekler."""
        frame, title = self.table_frames[table]
        frame.configure(text=f"{title} ({day.strip()})")

    @staticmethod
    def _guest_row(rez):
        """Rezervasyonu konuk tablosu satırına çevirir."""
        values = (
            rez.id, f"{rez.ad} {rez.soyad}", rez.telefon, rez.oda_no,
            date_to_str(rez.giris), date_to_str(rez.cikis),
        )
        return str(rez.id), values


# Gelir tablosunun sütunları ve istatistik kartları.
REVENUE_COLUMNS = (("tip", "Oda Tipi", 200), ("gelir", "Gelir", 200))
DELETED_ROOM_TEXT = "Silinmiş oda"  # revenue_by_room_type'ın "-" anahtarının ekran karşılığı


def _type_label(tip: str) -> str:
    """Gelir anahtarını ekran etiketine çevirir: '-' silinmiş odadır, diğerleri baş harfi büyük yazılır."""
    return DELETED_ROOM_TEXT if tip == "-" else tip.capitalize()


class StatsSection(AdminSection):
    """Gelir ve İstatistik: rezervasyon sayıları, gelir, en popüler oda tipi ve oda tipine göre gelir."""

    def __init__(self, parent, app, title: str) -> None:
        """Kartları ve gelir tablosunu kurar."""
        super().__init__(parent, app, title)
        self.chart_window = None  # Açık gelir grafiği penceresi (aynı anda en fazla bir tane)
        cards = ttk.Frame(self.body)
        cards.pack(fill="x")
        self.total_var = create_card(cards, 0, 0, "Toplam Rezervasyon", "Aktif + tamamlanan + iptal")
        self.active_var = create_card(cards, 0, 1, "Aktif Rezervasyon", "Devam eden ve gelecekteki")
        self.completed_var = create_card(cards, 1, 0, "Tamamlanan Rezervasyon",
                                         "Çıkış tarihi geçmiş, iptal edilmemiş")
        self.cancelled_var = create_card(cards, 1, 1, "İptal Edilen Rezervasyon")
        self.revenue_var = create_card(cards, 2, 0, "Toplam Gelir", "İptaller hariç")
        self.popular_var = create_card(cards, 2, 1, "En Çok Tercih Edilen Oda Tipi",
                                       "İptaller hariç, rezervasyon sayısına göre")
        for column in range(2):
            cards.columnconfigure(column, weight=1, uniform="card")
        revenue_frame = ttk.LabelFrame(self.body, text="Oda Tipine Göre Gelir", padding=(5, 0, 5, 5))
        revenue_frame.pack(fill="both", expand=True, pady=(8, 0))
        # Grafik butonu tablodan önce alta yerleştirilir; tablo kalan alanı doldurur.
        chart_row = ttk.Frame(revenue_frame)
        chart_row.pack(side="bottom", anchor="w", pady=(5, 0))
        chart_button = ttk.Button(chart_row, text="Gelir Grafiğini Göster", style="Accent.TButton",
                                  command=self._show_chart)
        chart_button.pack(side="left")
        if not MATPLOTLIB_AVAILABLE:  # matplotlib opsiyoneldir; yoksa buton kapatılır.
            chart_button.configure(state="disabled")
            ttk.Label(chart_row, text="Grafik için matplotlib (Tk desteğiyle) gerekli; yüklü değil.",
                      style="Muted.TLabel", font=SMALL_FONT).pack(side="left", padx=8)
        self.revenue_table = create_table(revenue_frame, REVENUE_COLUMNS, height=4, style="Admin.Treeview")

    def on_show(self) -> None:
        """Kartları ve gelir tablosunu Hotel'den alınan güncel değerlerle doldurur."""
        summary = self.app.run_safely(self.app.hotel.get_summary, date.today())
        if summary is not None:
            self.total_var.set(str(summary["toplam_rezervasyon"]))
            self.active_var.set(str(summary["aktif_rezervasyon"]))
            self.completed_var.set(str(summary["tamamlanan_rezervasyon"]))
            self.cancelled_var.set(str(summary["iptal_rezervasyon"]))
            self.revenue_var.set(format_price(summary["toplam_gelir"]))
        popular = self.app.run_safely(self.app.hotel.most_popular_room_type)
        self.popular_var.set(popular.capitalize() if popular else "-")
        revenue = self.app.run_safely(self.app.hotel.revenue_by_room_type)
        if revenue is not None:
            fill_table(self.revenue_table, [
                (tip, (_type_label(tip), format_price(amount)))
                for tip, amount in revenue.items()
            ])

    def _show_chart(self) -> None:
        """Oda tipine göre geliri Hotel'den alıp grafik penceresinde gösterir; açık eski pencere önce kapatılır."""
        revenue = self.app.run_safely(self.app.hotel.revenue_by_room_type)
        if revenue is None:
            return
        # Eski pencere yeniden çizilmek yerine kapatılıp yenisi açılır: hem tek pencere kalır hem veri günceldir.
        self.close_chart()
        labels = [_type_label(tip) for tip in revenue]
        self.chart_window = self.app.run_safely(show_revenue_chart, self, labels, list(revenue.values()))

    def close_chart(self) -> None:
        """Açık gelir grafiği penceresi varsa kapatır (kullanıcı pencereyi kendisi kapatmış olabilir)."""
        if self.chart_window is not None and self.chart_window.winfo_exists():
            self.chart_window.destroy()
        self.chart_window = None

    def reset(self) -> None:
        """Oturum kapatılınca açık grafik penceresini kapatır."""
        self.close_chart()


# Panel bölümleri: (ad, menü başlığı, sınıf). Yeni bölüm eklemek için buraya bir satır yeterli.
SECTIONS = (
    ("summary", "Özet", SummarySection),
    ("rooms", "Oda Yönetimi", RoomSection),
    ("reservations", "Rezervasyon Yönetimi", ReservationSection),
    ("customers", "Müşteriler", CustomerSection),
    ("occupancy", "Doluluk", OccupancySection),
    ("stats", "Gelir ve İstatistik", StatsSection),
)


# ----------------------------------------------------------------------
# Yönetici paneli
# ----------------------------------------------------------------------
class AdminPage(ttk.Frame):
    """Yönetici paneli: solda koyu yan menü, sağda seçilen bölüm (bölümler aynı hücrede üst üste)."""

    def __init__(self, parent, app) -> None:
        """Yan menüyü ve tüm bölümleri oluşturur."""
        configure_admin_styles()
        super().__init__(parent)
        self.app = app
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.menu_buttons = {}
        self.sections = {}
        self._build_sidebar()
        self._build_sections()

    def _build_sidebar(self) -> None:
        """Başlığı, bölüm butonlarını ve en altta 'Çıkış Yap' butonunu içeren yan menüyü kurar."""
        sidebar = tk.Frame(self, bg=SIDEBAR_BG, width=SIDEBAR_WIDTH)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.pack_propagate(False)  # Genişlik içerikten bağımsız sabit kalsın.
        tk.Label(sidebar, text="Yönetici Paneli", font=HEADER_FONT, bg=SIDEBAR_BG, fg="white").pack(
            anchor="w", padx=16, pady=(20, 0))
        tk.Label(sidebar, text="Mini Otel", font=SMALL_FONT, bg=SIDEBAR_BG, fg=SIDEBAR_MUTED).pack(
            anchor="w", padx=16, pady=(0, 16))
        # Çıkış butonu önce alta yerleştirilir ki menüden ayrı dursun.
        create_flat_button(sidebar, "Çıkış Yap", self.app.logout_admin, bg=DANGER, active_bg=DANGER_DARK).pack(
            side="bottom", fill="x", padx=12, pady=16)
        for name, title, _ in SECTIONS:
            button = create_flat_button(sidebar, title, lambda name=name: self.show_section(name))
            button.pack(fill="x")
            self.menu_buttons[name] = button

    def _build_sections(self) -> None:
        """SECTIONS listesindeki her bölümü sağdaki içerik alanında aynı hücreye yerleştirir."""
        content = ttk.Frame(self, style="Page.TFrame")
        content.grid(row=0, column=1, sticky="nsew")
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)
        for name, title, section_class in SECTIONS:
            section = section_class(content, self.app, title)
            section.grid(row=0, column=0, sticky="nsew")
            self.sections[name] = section

    def on_show(self) -> None:
        """Panel her açıldığında (girişten sonra) Özet bölümünü gösterir."""
        self.show_section("summary")

    def reset(self) -> None:
        """Oturum kapatılınca tüm bölümlerin arama/form/tarih bilgisini ve açık grafik penceresini temizler."""
        for section in self.sections.values():
            section.reset()

    def show_section(self, name: str) -> None:
        """Bölümün verisini tazeler, öne çıkarır ve menüdeki butonunu vurgular."""
        section = self.sections[name]
        section.on_show()
        section.tkraise()
        for key, button in self.menu_buttons.items():
            button.configure(bg=ACCENT if key == name else SIDEBAR_BG)
