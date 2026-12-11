"""Gelir grafiği penceresi. matplotlib opsiyoneldir; yoksa grafik özelliği kapalı kalır.

Bu dosyada hesaplama yapılmaz; çizilecek veriyi çağıran verir.
"""

import tkinter as tk

from gui.theme import ACCENT, BORDER, MUTED, SURFACE, TEXT
from gui.widgets import format_price

try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_AVAILABLE = True
except ImportError:  # matplotlib veya Tk desteği (Pillow ImageTk) yoksa program yine çalışır, yalnızca grafik kapalıdır.
    MATPLOTLIB_AVAILABLE = False


def show_revenue_chart(parent, labels: list[str], values: list[float]) -> tk.Toplevel:
    """Oda tiplerine göre geliri çubuk grafik olarak yeni bir pencerede gösterir ve pencereyi döner.

    Pencere ana pencereye bağlıdır (transient): onunla birlikte simge durumuna küçülür ve hep üstünde durur.
    Aynı anda tek pencere olması ve çıkışta kapatılması çağıranın (StatsSection) işidir.
    """
    if not MATPLOTLIB_AVAILABLE:
        raise RuntimeError("Grafik için matplotlib gerekli, ancak yüklü değil.")
    window = tk.Toplevel(parent)
    window.title("Oda Tipine Göre Gelir Grafiği")
    window.transient(parent.winfo_toplevel())
    window.configure(bg=SURFACE)
    # pyplot yerine Figure kullanılır: global durum/backend tutmaz, doğrudan Tkinter'a gömülür.
    figure = Figure(figsize=(6, 4), dpi=100, facecolor=SURFACE)
    axis = figure.add_subplot(111)
    bars = axis.bar(labels, values, color=ACCENT, width=0.6)
    axis.bar_label(bars, labels=[format_price(value) for value in values], padding=3, color=TEXT)
    axis.margins(y=0.15)  # En yüksek çubuğun üstündeki değer yazısı çerçeveye taşmasın.
    axis.set_title("Oda Tipine Göre Gelir", color=TEXT, fontweight="bold")
    axis.set_xlabel("Oda Tipi", color=MUTED)
    axis.set_ylabel("Gelir (TL)", color=MUTED)
    # Sade görünüm: üst ve sağ çerçeve çizgileri gizlenir, kalan çizgiler palete uyar.
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color(BORDER)
    axis.tick_params(colors=MUTED)
    figure.tight_layout()
    canvas = FigureCanvasTkAgg(figure, master=window)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)
    return window
