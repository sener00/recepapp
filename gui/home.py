"""Ana giriş ekranı (Müşteri Paneli / Yönetici Girişi seçimi)."""

from tkinter import ttk


class HomePage(ttk.Frame):
    """Karşılama sayfası; müşteri veya yönetici girişini seçtirir."""

    def __init__(self, parent, app):
        """Açık zeminde ortalanmış beyaz kartı, başlığı ve panel seçme butonlarını oluşturur."""
        super().__init__(parent, style="Page.TFrame")
        self.app = app

        card = ttk.Frame(self, style="Card.TFrame", padding=(48, 36))
        card.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(card, text="Mini Otel Rezervasyon Sistemi", style="Title.TLabel").pack(pady=(0, 6))
        ttk.Label(card, text="Devam etmek için bir panel seçin.", style="Muted.TLabel").pack(pady=(0, 24))
        ttk.Button(card, text="Müşteri Paneli", width=26, style="Accent.TButton",
                   command=lambda: app.show_frame("customer")).pack(ipady=6, pady=5)
        ttk.Button(card, text="Yönetici Girişi", width=26,
                   command=lambda: app.show_frame("admin_login")).pack(ipady=6, pady=5)
        ttk.Button(card, text="Çıkış", width=26, style="Link.TButton",
                   command=app.destroy).pack(pady=(14, 0))

    def on_show(self) -> None:
        """Ana ekranda tazelenecek veri yoktur."""
        pass
