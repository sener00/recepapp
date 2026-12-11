"""Otel rezervasyon sisteminin veri modelleri (Room ve Reservation).

Bu modülde yalnızca veriyi tutan sınıflar ve sözlük (JSON) dönüşümleri
bulunur. Tarih çakışması, ücret hesabı ve doğrulama gibi iş mantığı
hotel.py ve validators.py dosyalarındadır.
"""

from datetime import date, datetime

# Tarihlerin metin olarak saklandığı biçim (GG.AA.YYYY).
DATE_FORMAT = "%d.%m.%Y"

# İzin verilen oda tipleri.
ROOM_TYPES = ("tek", "çift", "aile", "suit")
# Oda tipi filtresinde "filtre yok" seçeneği (bir oda tipi değildir).
ALL_ROOM_TYPES = "Tümü"

# Rezervasyon durumları.
STATUS_ACTIVE = "aktif"
STATUS_CANCELLED = "iptal"
# JSON'a yazılmaz; iptal edilmemiş ve çıkışı bugün/geçmişte olan rezervasyonun hesaplanan (türetilen) durumudur.
STATUS_COMPLETED = "tamamlandi"
RESERVATION_STATUSES = (STATUS_ACTIVE, STATUS_CANCELLED)


def date_to_str(d: date) -> str:
    """date nesnesini 'GG.AA.YYYY' biçiminde metne çevirir."""
    return d.strftime(DATE_FORMAT)


def str_to_date(text: str) -> date:
    """'GG.AA.YYYY' biçimindeki metni date nesnesine çevirir."""
    return datetime.strptime(text, DATE_FORMAT).date()


class Room:
    """Oteldeki bir odayı temsil eder."""

    def __init__(self, no: int, tip: str, kapasite: int, gecelik_fiyat: float) -> None:
        """Oda bilgilerini nesneye kaydeder."""
        self.no = no
        self.tip = tip
        self.kapasite = kapasite
        self.gecelik_fiyat = gecelik_fiyat

    def __eq__(self, other: object) -> bool:
        """İki odanın tüm bilgileri aynıysa eşit sayar."""
        if not isinstance(other, Room):
            return NotImplemented
        return self.to_dict() == other.to_dict()

    def __repr__(self) -> str:
        """Odayı okunabilir bir metin olarak gösterir."""
        return f"Room({self.to_dict()})"

    def to_dict(self) -> dict:
        """Odayı JSON'a yazılabilecek bir sözlüğe çevirir."""
        return {
            "no": self.no,
            "tip": self.tip,
            "kapasite": self.kapasite,
            "gecelik_fiyat": self.gecelik_fiyat,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Room":
        """JSON'dan okunan sözlükten Room nesnesi oluşturur."""
        return cls(
            no=int(data["no"]),
            tip=data["tip"],
            kapasite=int(data["kapasite"]),
            gecelik_fiyat=float(data["gecelik_fiyat"]),
        )


class Reservation:
    """Bir müşterinin oda rezervasyonunu temsil eder."""

    def __init__(
        self,
        id: int,
        ad: str,
        soyad: str,
        telefon: str,
        oda_no: int,
        giris: date,
        cikis: date,
        kisi_sayisi: int,
        toplam_ucret: float,
        durum: str = STATUS_ACTIVE,
        indirim: float = 0.0,
    ) -> None:
        """Rezervasyon bilgilerini nesneye kaydeder."""
        self.id = id
        self.ad = ad
        self.soyad = soyad
        self.telefon = telefon  # Başta 0 olabileceği için metin olarak tutulur.
        self.oda_no = oda_no
        self.giris = giris
        self.cikis = cikis
        self.kisi_sayisi = kisi_sayisi
        self.toplam_ucret = toplam_ucret  # İndirim düşülmüş, ödenecek tutar.
        self.durum = durum
        self.indirim = indirim  # Rezervasyon anında uygulanan indirim tutarı (TL).

    def __eq__(self, other: object) -> bool:
        """İki rezervasyonun tüm bilgileri aynıysa eşit sayar."""
        if not isinstance(other, Reservation):
            return NotImplemented
        return self.to_dict() == other.to_dict()

    def __repr__(self) -> str:
        """Rezervasyonu okunabilir bir metin olarak gösterir."""
        return f"Reservation({self.to_dict()})"

    def to_dict(self) -> dict:
        """Rezervasyonu JSON'a yazılabilecek bir sözlüğe çevirir."""
        return {
            "id": self.id,
            "ad": self.ad,
            "soyad": self.soyad,
            "telefon": self.telefon,
            "oda_no": self.oda_no,
            "giris": date_to_str(self.giris),
            "cikis": date_to_str(self.cikis),
            "kisi_sayisi": self.kisi_sayisi,
            "toplam_ucret": self.toplam_ucret,
            "durum": self.durum,
            "indirim": self.indirim,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Reservation":
        """JSON'dan okunan sözlükten Reservation nesnesi oluşturur."""
        return cls(
            id=int(data["id"]),
            ad=data["ad"],
            soyad=data["soyad"],
            telefon=str(data["telefon"]),
            oda_no=int(data["oda_no"]),
            giris=str_to_date(data["giris"]),
            cikis=str_to_date(data["cikis"]),
            kisi_sayisi=int(data["kisi_sayisi"]),
            toplam_ucret=float(data["toplam_ucret"]),
            durum=data.get("durum", STATUS_ACTIVE),
            # Eski kayıtlarda indirim alanı yoktur; indirimsiz (0) sayılır.
            indirim=float(data.get("indirim", 0.0)),
        )
