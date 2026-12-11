"""Müşteri paneli: oda görüntüleme, uygun oda arama, rezervasyon oluşturma, sorgulama ve iptal.

Bu dosyada hiçbir hesaplama yapılmaz; gece sayısı, ücret, uygunluk ve doğrulama
Hotel sınıfında yapılır. Burada yalnızca Hotel metotları çağrılır ve sonuçlar gösterilir.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from gui.widgets import (
    DATE_HINT, ROOM_COLUMNS, add_form_row, create_details_frame, create_table,
    fill_room_table, format_price, selected_row_id, set_entry, show_details,
)
from hotel import DISCOUNT_MIN_NIGHTS, DISCOUNT_RATE
from models import ALL_ROOM_TYPES, ROOM_TYPES


class CustomerPage(ttk.Frame):
    """Müşteri paneli ekranı: odalar, uygun oda arama, rezervasyon yapma ve sorgulama/iptal sekmeleri."""

    def __init__(self, parent, app) -> None:
        """Başlığı, sekmeleri ve ana sayfaya dönüş butonunu oluşturur."""
        super().__init__(parent, style="Page.TFrame")
        self.app = app
        self.last_search = None  # Son başarılı aramanın (giriş, çıkış, kişi sayısı) değerleri
        self.queried_id = None  # Son sorgulanan rezervasyonun numarası

        # Üstte beyaz başlık şeridi: solda başlık, sağda ana sayfaya dönüş butonu.
        header = ttk.Frame(self, padding=(20, 10))
        header.pack(fill="x")
        # Buton başlıktan önce sağa yerleştirilir ki pencere daralsa da görünür kalsın.
        ttk.Button(header, text="Ana Sayfaya Dön", command=self.go_home).pack(side="right")
        ttk.Label(header, text="Müşteri Paneli", style="Title.TLabel").pack(side="left")
        ttk.Separator(self).pack(fill="x")
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(12, 16))

        self._build_rooms_tab()
        self._build_search_tab()
        self._build_booking_tab()
        self._build_query_tab()

    def on_show(self) -> None:
        """Sayfa her gösterildiğinde odaları tazeler ve eskimiş arama sonuçlarını temizler."""
        rooms = self.app.run_safely(self.app.hotel.get_rooms)
        if rooms is None:
            return
        fill_room_table(self.rooms_table, rooms)
        self._refresh_room_choices()
        fill_room_table(self.result_table, [])

    def go_home(self) -> None:
        """Paneli temizleyip ana sayfaya döner; sonraki müşteri öncekinin verisini görmez.

        Temizlik on_show'da değil burada yapılır: on_show rezervasyon ve iptal sonrası da
        çağrılır ve iptal sonrası 'İptal Edildi' durumunun ekranda kalması gerekir.
        """
        self._clear_booking_form()
        self.query_entry.delete(0, "end")
        self._clear_details()
        for entry in (self.search_giris, self.search_cikis, self.search_kisi, self.search_min, self.search_max):
            entry.delete(0, "end")
        self.search_tip.set(ALL_ROOM_TYPES)
        self.last_search = None
        fill_room_table(self.result_table, [])
        self.notebook.select(0)
        self.app.show_frame("home")

    # ------------------------------------------------------------------
    # Sekmelerin oluşturulması
    # ------------------------------------------------------------------
    def _add_tab(self, title: str) -> ttk.Frame:
        """Notebook'a yeni bir sekme ekler ve sekmenin çerçevesini döner."""
        tab = ttk.Frame(self.notebook, padding=14)
        self.notebook.add(tab, text=title)
        return tab

    def _build_rooms_tab(self) -> None:
        """Oteldeki tüm odaları gösteren 'Odalar' sekmesini kurar."""
        tab = self._add_tab("Odalar")
        self.rooms_table = create_table(tab, ROOM_COLUMNS)

    def _build_search_tab(self) -> None:
        """Tarih ve kişi sayısına göre uygun oda arama sekmesini kurar."""
        tab = self._add_tab("Uygun Oda Ara")
        form = ttk.Frame(tab)
        form.pack(anchor="w")
        self.search_giris = add_form_row(form, 0, "Giriş Tarihi:", DATE_HINT, calendar=True)
        self.search_cikis = add_form_row(form, 1, "Çıkış Tarihi:", DATE_HINT, calendar=True)
        self.search_kisi = add_form_row(form, 2, "Kişi Sayısı:")
        self.search_tip = add_form_row(form, 3, "Oda Tipi:", widget_class=ttk.Combobox)
        self.search_tip.configure(values=(ALL_ROOM_TYPES,) + ROOM_TYPES, state="readonly")
        self.search_tip.set(ALL_ROOM_TYPES)
        self.search_min = add_form_row(form, 4, "Min. Fiyat:", "TL (opsiyonel)")
        self.search_max = add_form_row(form, 5, "Maks. Fiyat:", "TL (opsiyonel)")
        ttk.Button(form, text="Ara", style="Accent.TButton", command=self._search_rooms).grid(
            row=6, column=1, sticky="w", padx=5, pady=5)

        # Seçim butonu tablodan önce alta yerleştirilir; tablo kalan alanı doldurur.
        ttk.Button(tab, text="Bu Odayı Seç", style="Accent.TButton", command=self._select_room).pack(
            side="bottom", pady=(8, 0))
        self.result_table = create_table(tab, ROOM_COLUMNS)
        self.result_table.bind("<Double-1>", self._select_room)

    def _build_booking_tab(self) -> None:
        """Müşteri ve konaklama bilgileriyle rezervasyon yapma sekmesini kurar."""
        self.booking_tab = self._add_tab("Rezervasyon Yap")
        form = ttk.Frame(self.booking_tab)
        form.pack(anchor="w")
        # Sözlüğün sırası Hotel metotlarının parametre sırasıyla aynıdır.
        self.booking = {
            "ad": add_form_row(form, 0, "Ad:"),
            "soyad": add_form_row(form, 1, "Soyad:"),
            "telefon": add_form_row(form, 2, "Telefon:", "05XXXXXXXXX"),
            "oda_no": add_form_row(form, 3, "Oda No:", widget_class=ttk.Combobox),
            "giris": add_form_row(form, 4, "Giriş Tarihi:", DATE_HINT, calendar=True),
            "cikis": add_form_row(form, 5, "Çıkış Tarihi:", DATE_HINT, calendar=True),
            "kisi_sayisi": add_form_row(form, 6, "Kişi Sayısı:"),
        }
        # Kişi sayısı kutusu bir StringVar'a bağlanır; kutu her değiştiğinde (yazma, yapıştırma,
        # programla doldurma) oda no seçenekleri yenilenir. İzleme, self.booking hazır olduktan
        # sonra eklenir ki kurulum sırasında tetiklenip hata vermesin.
        self.guest_count = tk.StringVar()
        self.booking["kisi_sayisi"].configure(textvariable=self.guest_count)
        self.guest_count.trace_add("write", lambda *_: self._refresh_room_choices())

        buttons = ttk.Frame(form)
        buttons.grid(row=7, column=1, sticky="w", padx=5, pady=10)
        ttk.Button(buttons, text="Rezervasyon Yap", style="Accent.TButton",
                   command=self._make_reservation).pack(side="left")
        ttk.Button(buttons, text="Temizle", command=self._clear_booking_form).pack(side="left", padx=(5, 0))

    def _build_query_tab(self) -> None:
        """Rezervasyon numarasıyla sorgulama ve iptal sekmesini kurar."""
        tab = self._add_tab("Rezervasyon Sorgula / İptal")
        form = ttk.Frame(tab)
        form.pack(anchor="w")
        self.query_entry = add_form_row(form, 0, "Rezervasyon No:")
        ttk.Button(form, text="Sorgula", style="Accent.TButton", command=self._query_reservation).grid(
            row=0, column=2, padx=5)

        details, self.detail_vars = create_details_frame(tab)
        details.pack(anchor="w", fill="x", pady=10)

        ttk.Button(tab, text="Rezervasyonu İptal Et", style="Danger.TButton",
                   command=self._cancel_reservation).pack(anchor="w")

    # ------------------------------------------------------------------
    # Uygun oda arama
    # ------------------------------------------------------------------
    def _search_rooms(self) -> None:
        """Girilen tarih ve kişi sayısına uygun odaları Hotel'den alıp tabloda gösterir."""
        values = (self.search_giris.get(), self.search_cikis.get(), self.search_kisi.get())
        filters = (self.search_tip.get(), self.search_min.get(), self.search_max.get())
        rooms = self.app.run_safely(self.app.hotel.find_available_rooms, *values, *filters)
        if rooms is None:  # Hata mesajı run_safely tarafından gösterildi.
            return
        self.last_search = values  # Oda seçilince rezervasyon formuna bu değerler aktarılır.
        fill_room_table(self.result_table, rooms)
        if not rooms:
            messagebox.showinfo("Sonuç", "Bu kriterlere uygun oda bulunamadı.", parent=self)

    def _select_room(self, event=None) -> None:
        """Seçili odayı ve son aramanın bilgilerini rezervasyon formuna aktarıp o sekmeye geçer."""
        room_no = selected_row_id(self.result_table, self, "Lütfen tablodan bir oda seçin.")
        if room_no is None:
            return
        giris, cikis, kisi_sayisi = self.last_search
        self._clear_booking_form()  # Önceki müşterinin bilgileri yeni seçime karışmasın.
        set_entry(self.booking["oda_no"], room_no)
        set_entry(self.booking["giris"], giris)
        set_entry(self.booking["cikis"], cikis)
        set_entry(self.booking["kisi_sayisi"], kisi_sayisi)
        self.notebook.select(self.booking_tab)

    # ------------------------------------------------------------------
    # Rezervasyon yapma
    # ------------------------------------------------------------------
    def _refresh_room_choices(self) -> None:
        """Oda no listesini kişi sayısına yeten odalarla günceller; kutudaki yazılı değere dokunmaz."""
        rooms = self.app.run_safely(self.app.hotel.rooms_for_guests, self.guest_count.get())
        if rooms is None:
            return
        # Yalnızca açılır listenin seçenekleri değişir; seçili oda no olduğu gibi kalır.
        self.booking["oda_no"]["values"] = [str(room.no) for room in rooms]

    def _clear_booking_form(self) -> None:
        """Rezervasyon formundaki tüm alanları boşaltır.

        Kişi sayısı boşalınca StringVar izlemesi oda no listesini kendiliğinden tüm odalara döndürür.
        """
        for entry in self.booking.values():
            entry.delete(0, "end")

    def _make_reservation(self) -> None:
        """Önce özeti gösterip onay alır, onaylanırsa rezervasyonu oluşturur."""
        values = [entry.get() for entry in self.booking.values()]
        # 1) Hotel bilgileri doğrular ve kaydetmeden özet hazırlar (hatalar onaydan önce görülür).
        summary = self.app.run_safely(self.app.hotel.preview_reservation, *values)
        if summary is None:
            return
        # 2) Müşteri özeti görüp onaylar.
        if not messagebox.askyesno("Rezervasyon Onayı", self._summary_text(summary), parent=self):
            return
        # 3) Rezervasyon kaydedilir; numarası Hotel tarafından üretilir.
        rez = self.app.run_safely(self.app.hotel.create_reservation, *values)
        if rez is None:
            return
        messagebox.showinfo(
            "Rezervasyon Oluşturuldu",
            f"Rezervasyonunuz başarıyla oluşturuldu.\n\nRezervasyon numaranız: {rez.id}\n\n"
            "Sorgulama ve iptal işlemleri için bu numarayı saklayın.",
            parent=self,
        )
        self._clear_booking_form()
        self.on_show()  # Odaları tazeler, artık güncel olmayan arama sonuçlarını temizler.

    @staticmethod
    def _summary_text(summary: dict) -> str:
        """Hotel'in hazırladığı rezervasyon özetini onay penceresi metnine çevirir."""
        discount_lines = ""
        if summary["indirim"] > 0:
            percent = f"%{DISCOUNT_RATE * 100:.0f}"  # Yalnızca etiket metni; hesap Hotel'de yapılır.
            discount_lines = (
                f"Ara Toplam: {format_price(summary['ara_toplam'])}\n"
                f"İndirim ({percent}, {DISCOUNT_MIN_NIGHTS}+ gece): -{format_price(summary['indirim'])}\n"
            )
        return (
            "Aşağıdaki bilgilerle rezervasyon oluşturulsun mu?\n\n"
            f"Müşteri: {summary['ad']} {summary['soyad']}\n"
            f"Telefon: {summary['telefon']}\n"
            f"Oda: {summary['oda_no']} ({summary['oda_tipi']})\n"
            f"Giriş Tarihi: {summary['giris']}\n"
            f"Çıkış Tarihi: {summary['cikis']}\n"
            f"Kişi Sayısı: {summary['kisi_sayisi']}\n"
            f"Gece Sayısı: {summary['gece']}\n"
            f"Gecelik Fiyat: {format_price(summary['gecelik_fiyat'])}\n"
            f"{discount_lines}"
            f"Toplam Tutar: {format_price(summary['toplam_ucret'])}"
        )

    # ------------------------------------------------------------------
    # Rezervasyon sorgulama ve iptal
    # ------------------------------------------------------------------
    def _query_reservation(self) -> None:
        """Girilen numaradaki rezervasyonun bilgilerini gösterir."""
        self._show_details(self.query_entry.get())

    def _show_details(self, rez_id) -> None:
        """Önceki bilgileri temizler, rezervasyonu Hotel'den alıp etiketlerde gösterir."""
        self._clear_details()
        details = self.app.run_safely(self.app.hotel.reservation_details, rez_id)
        if details is None:
            return
        self.queried_id = details["id"]
        show_details(self.detail_vars, details)

    def _clear_details(self) -> None:
        """Gösterilen rezervasyon bilgilerini ve sorgulanan numarayı temizler."""
        self.queried_id = None
        show_details(self.detail_vars, None)

    def _cancel_reservation(self) -> None:
        """Sorgulanan rezervasyonu onay alarak iptal eder ve güncel durumunu gösterir."""
        if self.queried_id is None:
            messagebox.showwarning("Uyarı", "Önce bir rezervasyon sorgulayın.", parent=self)
            return
        question = f"{self.queried_id} numaralı rezervasyonu iptal etmek istediğinize emin misiniz?"
        if not messagebox.askyesno("İptal Onayı", question, parent=self):
            return
        # Zaten iptal edilmiş veya tamamlanmışsa Hotel hata verir; mesajı run_safely gösterir.
        rez = self.app.run_safely(self.app.hotel.cancel_reservation, self.queried_id)
        if rez is None:
            return
        messagebox.showinfo("İptal Edildi", f"{rez.id} numaralı rezervasyon iptal edildi.", parent=self)
        self._show_details(rez.id)  # Durumun "İptal Edildi" olarak görünmesi için yeniden sorgulanır.
        self.on_show()
