"""Otel iş mantığı (Hotel sınıfı): uygun oda arama (oda tipi ve fiyat aralığı filtresiyle), rezervasyon
oluşturma/iptal, tarih çakışması kontrolü, gece sayısı ve toplam ücret hesabı (7 ve üzeri gecede %10 indirim),
oda yönetimi, doluluk ve gelir istatistikleri. GUI'den bağımsızdır."""

import hashlib
import hmac
import secrets
from datetime import date, timedelta
from pathlib import Path

from models import ALL_ROOM_TYPES, ROOM_TYPES, STATUS_ACTIVE, STATUS_CANCELLED, STATUS_COMPLETED, Reservation, Room
from storage import load_admin, load_reservations, load_rooms, save_admin, save_reservations, save_rooms
from validators import (
    ValidationError,
    parse_date,
    parse_positive_float,
    parse_positive_int,
    require_text,
    validate_date_range,
    validate_not_past,
    validate_phone,
    validate_room_type,
)

DEFAULT_DATA_DIR = Path(__file__).parent / "data"

# Uzun konaklama indirimi: en az DISCOUNT_MIN_NIGHTS gecelik konaklamada ara toplamdan DISCOUNT_RATE oranında düşülür.
DISCOUNT_MIN_NIGHTS = 7
DISCOUNT_RATE = 0.10

# Yönetici şifresi PBKDF2-HMAC-SHA256 ile hash'lenir; tekrar sayısı tahmin denemelerini yavaşlatır.
# Değiştirilirse mevcut admin.json write_admin ile yeniden üretilmelidir.
PASSWORD_ITERATIONS = 200_000
SALT_BYTES = 16


def hash_password(sifre: str, tuz: bytes) -> str:
    """Şifreyi verilen tuzla PBKDF2-HMAC-SHA256 ile hash'ler; sonucu hex metin olarak döner."""
    return hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), tuz, PASSWORD_ITERATIONS).hex()


def verify_password(sifre: str, tuz_hex: str, sifre_hash_hex: str) -> bool:
    """Şifre, kayıtlı tuz ve hash ile eşleşiyorsa True döner (sabit süreli karşılaştırma)."""
    hesaplanan = bytes.fromhex(hash_password(sifre, bytes.fromhex(tuz_hex)))
    return hmac.compare_digest(hesaplanan, bytes.fromhex(sifre_hash_hex))


def write_admin(kullanici_adi: str, sifre: str, path: Path = DEFAULT_DATA_DIR / "admin.json") -> None:
    """Yönetici bilgisini yeni rastgele tuz ve şifre hash'iyle admin.json'a yazar; düz şifre saklanmaz."""
    kullanici_adi = require_text(kullanici_adi, "Kullanıcı adı")
    require_text(sifre, "Şifre")  # yalnızca boşluk kontrolü; şifrenin kendisi kırpılmaz
    tuz = secrets.token_bytes(SALT_BYTES)
    save_admin({"kullanici_adi": kullanici_adi, "tuz": tuz.hex(), "sifre_hash": hash_password(sifre, tuz)}, path)


def _normalize(text: str) -> str:
    """Metni Türkçe kurallarına göre küçük harfe çevirir (I -> ı, İ -> i)."""
    return text.replace("I", "ı").replace("İ", "i").lower()


# Aramada Türkçe harfler ASCII karşılığına indirilir; böylece "yilmaz" araması "Yılmaz"ı bulur.
TURKISH_TO_ASCII = str.maketrans("ığüşöç", "igusoc")

# Telefonda alt metin araması için gereken en az rakam sayısı; daha kısa sayılar ("1") yalnızca
# rezervasyon no ve oda no ile tam eşleşir, yoksa telefonunda 1 geçen herkes listelenirdi.
MIN_PHONE_SEARCH_DIGITS = 3


def _search_key(text: str) -> str:
    """Metni arama karşılaştırması için hazırlar: Türkçe küçük harfe çevirir, Türkçe harfleri ASCII'ye indirir."""
    # Büyük harfler önce _normalize ile küçülür (Ş -> ş), sonra ASCII'ye iner (ş -> s).
    return _normalize(text).translate(TURKISH_TO_ASCII)


class Hotel:
    """Odaları ve rezervasyonları yöneten, tüm iş kurallarını uygulayan sınıf."""

    def __init__(self, data_dir: Path = DEFAULT_DATA_DIR) -> None:
        """Oda ve rezervasyon verilerini JSON dosyalarından yükler."""
        self.rooms_file = data_dir / "rooms.json"
        self.reservations_file = data_dir / "reservations.json"
        # Yönetici dosyası burada okunmaz; check_admin her çağrıda okur.
        self.admin_file = data_dir / "admin.json"
        rooms, rooms_error = load_rooms(self.rooms_file)
        self.rooms = self._sorted_rooms(rooms)
        self.reservations, reservations_error = load_reservations(self.reservations_file)
        # Yükleme hataları programı durdurmaz; GUI bunları kullanıcıya gösterir.
        self.load_errors = [error for error in (rooms_error, reservations_error) if error is not None]

    # ------------------------------------------------------------------
    # Hesaplamalar
    # ------------------------------------------------------------------
    def calculate_nights(self, giris: date | str, cikis: date | str) -> int:
        """Giriş ve çıkış tarihleri arasındaki gece sayısını hesaplar."""
        giris, cikis = self._parse_stay(giris, cikis)
        return (cikis - giris).days

    def calculate_price(self, oda_no: int | str, giris: date | str, cikis: date | str) -> float:
        """Ödenecek toplam ücreti (varsa indirim düşülmüş olarak) döner."""
        return self.price_breakdown(oda_no, giris, cikis)["toplam_ucret"]

    @staticmethod
    def calculate_discount(ara_toplam: float, gece: int) -> float:
        """Gece sayısı DISCOUNT_MIN_NIGHTS veya fazlaysa ara toplamın %10'unu, değilse 0 döner."""
        if gece >= DISCOUNT_MIN_NIGHTS:
            # Para tutarı olduğu için kuruşa yuvarlanır (ör. 864.1500000000001 yerine 864.15).
            return round(ara_toplam * DISCOUNT_RATE, 2)
        return 0.0

    def price_breakdown(self, oda_no: int | str, giris: date | str, cikis: date | str) -> dict:
        """Ücret dökümünü döner: gece, gecelik fiyat, ara toplam, indirim ve indirimli toplam ücret."""
        room = self.get_room(oda_no)
        gece = self.calculate_nights(giris, cikis)
        ara_toplam = room.gecelik_fiyat * gece
        indirim = self.calculate_discount(ara_toplam, gece)
        return {
            "gece": gece,
            "gecelik_fiyat": room.gecelik_fiyat,
            "ara_toplam": ara_toplam,
            "indirim": indirim,
            "toplam_ucret": ara_toplam - indirim,
        }

    @staticmethod
    def dates_overlap(giris1: date, cikis1: date, giris2: date, cikis2: date) -> bool:
        """İki tarih aralığı çakışıyorsa True döner (çıkış günü müsait sayılır)."""
        return giris1 < cikis2 and cikis1 > giris2

    # ------------------------------------------------------------------
    # Odalar
    # ------------------------------------------------------------------
    def get_room(self, oda_no: int | str) -> Room:
        """Numarası verilen odayı döner; yoksa hata verir."""
        no = parse_positive_int(oda_no, "Oda numarası")
        room = self._find_room(no)
        if room is None:
            raise ValidationError(f"{no} numaralı oda bulunamadı.")
        return room

    def get_rooms(self) -> list[Room]:
        """Tüm odaları oda numarası sırasıyla (liste kopyası olarak) döner."""
        return list(self.rooms)

    def rooms_for_guests(self, kisi_sayisi: int | str) -> list[Room]:
        """Kapasitesi kişi sayısına yeten odaları oda numarası sırasıyla döner; kişi sayısı boş veya geçersizse tüm odaları döner."""
        try:
            kisi_sayisi = parse_positive_int(kisi_sayisi, "Kişi sayısı")
        except ValidationError:
            # Kullanıcı kişi sayısını yazarken ("", "a", "0") hata penceresi çıkmasın diye tüm odalar gösterilir.
            return self.get_rooms()
        return [room for room in self.rooms if room.kapasite >= kisi_sayisi]

    def add_room(self, no: int | str, tip: str, kapasite: int | str, gecelik_fiyat: float | str) -> Room:
        """Yeni oda ekler ve rooms.json dosyasına kaydeder."""
        no = parse_positive_int(no, "Oda numarası")
        tip, kapasite, gecelik_fiyat = self._parse_room_fields(tip, kapasite, gecelik_fiyat)
        if self._find_room(no) is not None:
            raise ValidationError(f"{no} numaralı oda zaten mevcut.")
        room = Room(no, tip, kapasite, gecelik_fiyat)
        self._save_rooms(self._sorted_rooms(self.rooms + [room]))
        return room

    def update_room(self, no: int | str, tip: str, kapasite: int | str, gecelik_fiyat: float | str) -> Room:
        """Odanın tipini, kapasitesini ve fiyatını günceller (numara değişmez)."""
        room = self.get_room(no)
        tip, kapasite, gecelik_fiyat = self._parse_room_fields(tip, kapasite, gecelik_fiyat)
        # Kapasite, odanın devam eden/gelecek rezervasyonlarındaki kişi sayısının altına düşürülemez.
        max_guests = max((rez.kisi_sayisi for rez in self._unfinished_room_reservations(room.no)), default=0)
        if kapasite < max_guests:
            raise ValidationError(
                f"Yeni kapasite ({kapasite}), odanın devam eden veya gelecekteki rezervasyonlarındaki "
                f"en yüksek kişi sayısından ({max_guests}) küçük olamaz."
            )
        # Eski nesne değiştirilmez; yazma başarısız olursa bellek eski hâlinde kalsın diye yeni nesne kurulur.
        updated = Room(room.no, tip, kapasite, gecelik_fiyat)
        self._save_rooms(self._replaced(self.rooms, room, updated))
        return updated

    def check_room_deletable(self, no: int | str) -> Room:
        """Oda silinebiliyorsa odayı döner; oda yoksa veya devam eden/gelecek rezervasyonu varsa hata verir.

        Çıkışı bugün ya da geçmişte olan (bitmiş) rezervasyonlar silmeyi engellemez. GUI silme onayı
        sormadan önce bunu çağırır ki silinemeyecek oda için boşuna onay istenmesin.
        """
        room = self.get_room(no)
        if self._unfinished_room_reservations(room.no):
            raise ValidationError(
                f"{room.no} numaralı odanın devam eden veya gelecekteki bir rezervasyonu olduğu için silinemez."
            )
        return room

    def delete_room(self, no: int | str) -> Room:
        """Silinebilir odayı (check_room_deletable kuralı) siler, dosyayı günceller ve silinen odayı döner."""
        room = self.check_room_deletable(no)
        self._save_rooms([other for other in self.rooms if other is not room])
        return room

    # ------------------------------------------------------------------
    # Uygunluk
    # ------------------------------------------------------------------
    def is_room_available(
        self, oda_no: int | str, giris: date | str, cikis: date | str, haric_rez_id: int | str | None = None
    ) -> bool:
        """Oda verilen tarihlerde boşsa True döner (haric_rez_id'li rezervasyon yok sayılır)."""
        room = self.get_room(oda_no)
        giris, cikis = self._parse_stay(giris, cikis)
        if haric_rez_id is not None:
            haric_rez_id = parse_positive_int(haric_rez_id, "Rezervasyon numarası")
        for rez in self._room_reservations(room.no):
            if rez.id != haric_rez_id and self.dates_overlap(giris, cikis, rez.giris, rez.cikis):
                return False
        return True

    def find_available_rooms(
        self,
        giris: date | str,
        cikis: date | str,
        kisi_sayisi: int | str,
        tip: str | None = None,
        min_fiyat: float | str | None = None,
        max_fiyat: float | str | None = None,
    ) -> list[Room]:
        """Kapasitesi yeten, tarihlerde boş olan ve filtrelere uyan odaları oda numarası sırasıyla döner."""
        giris, cikis = self._parse_stay(giris, cikis, check_past=True)
        kisi_sayisi = parse_positive_int(kisi_sayisi, "Kişi sayısı")
        candidates = self.filter_rooms(self.rooms_for_guests(kisi_sayisi), tip, min_fiyat, max_fiyat)
        return [room for room in candidates if self.is_room_available(room.no, giris, cikis)]

    def filter_rooms(
        self,
        rooms: list[Room],
        tip: str | None = None,
        min_fiyat: float | str | None = None,
        max_fiyat: float | str | None = None,
    ) -> list[Room]:
        """Odaları tipe ve gecelik fiyat aralığına göre süzer (sınırlar dahil); boş bırakılan filtre uygulanmaz."""
        tip = self._parse_type_filter(tip)
        min_fiyat = self._parse_price_limit(min_fiyat, "Minimum fiyat")
        max_fiyat = self._parse_price_limit(max_fiyat, "Maksimum fiyat")
        if min_fiyat is not None and max_fiyat is not None and min_fiyat > max_fiyat:
            raise ValidationError("Minimum fiyat maksimum fiyattan büyük olamaz.")
        return [
            room for room in rooms
            if (tip is None or room.tip == tip)
            and (min_fiyat is None or room.gecelik_fiyat >= min_fiyat)
            and (max_fiyat is None or room.gecelik_fiyat <= max_fiyat)
        ]

    # ------------------------------------------------------------------
    # Rezervasyonlar
    # ------------------------------------------------------------------
    def create_reservation(
        self,
        ad: str,
        soyad: str,
        telefon: str,
        oda_no: int | str,
        giris: date | str,
        cikis: date | str,
        kisi_sayisi: int | str,
    ) -> Reservation:
        """Bilgileri doğrular, yeni rezervasyon oluşturur ve kaydeder."""
        rez = self._build_reservation(ad, soyad, telefon, oda_no, giris, cikis, kisi_sayisi)
        self._save_reservations(self.reservations + [rez])
        return rez

    def preview_reservation(
        self,
        ad: str,
        soyad: str,
        telefon: str,
        oda_no: int | str,
        giris: date | str,
        cikis: date | str,
        kisi_sayisi: int | str,
    ) -> dict:
        """Rezervasyonu create_reservation ile aynı kurallarla doğrular ama kaydetmez; onay için özet döner."""
        return self._reservation_summary(
            self._build_reservation(ad, soyad, telefon, oda_no, giris, cikis, kisi_sayisi)
        )

    def reservation_details(self, rez_id: int | str) -> dict:
        """Numarası verilen rezervasyonun gece sayısı, gecelik fiyatı ve oda tipiyle birlikte özetini döner."""
        return self._reservation_summary(self.get_reservation(rez_id))

    def get_reservation(self, rez_id: int | str) -> Reservation:
        """Numarası verilen rezervasyonu döner; yoksa hata verir."""
        rez_id = parse_positive_int(rez_id, "Rezervasyon numarası")
        for rez in self.reservations:
            if rez.id == rez_id:
                return rez
        raise ValidationError(f"{rez_id} numaralı rezervasyon bulunamadı.")

    def cancel_reservation(self, rez_id: int | str) -> Reservation:
        """Rezervasyonu iptal eder; oda o tarihler için yeniden müsait olur.

        Zaten iptal edilmiş veya tamamlanmış (çıkışı bugün/geçmişte) rezervasyon iptal edilemez;
        devam eden ve gelecekteki rezervasyonlar iptal edilebilir.
        """
        rez = self.get_reservation(rez_id)
        if rez.durum == STATUS_CANCELLED:
            raise ValidationError(f"{rez.id} numaralı rezervasyon zaten iptal edilmiş.")
        # Gerçekleşmiş konaklama iptal edilirse geliri sonradan düşer; bu yüzden engellenir.
        if self.reservation_status(rez) == STATUS_COMPLETED:
            raise ValidationError(f"{rez.id} numaralı rezervasyon tamamlanmış; iptal edilemez.")
        # Diğer alanları aynı, yalnızca durumu "iptal" olan yeni bir nesne kurulur.
        cancelled = Reservation.from_dict({**rez.to_dict(), "durum": STATUS_CANCELLED})
        self._save_reservations(self._replaced(self.reservations, rez, cancelled))
        return cancelled

    def update_reservation(
        self,
        rez_id: int | str,
        ad: str,
        soyad: str,
        telefon: str,
        oda_no: int | str,
        giris: date | str,
        cikis: date | str,
        kisi_sayisi: int | str,
    ) -> Reservation:
        """Rezervasyonu günceller; kapasite ve tarih çakışmasını yeniden kontrol eder.

        Oda veya tarihler değişirse ücret odanın güncel fiyatıyla yeniden hesaplanır; yalnızca ad, soyad,
        telefon veya kişi sayısı değişirse kayıtlı toplam ücret ve indirim korunur.
        """
        rez = self.get_reservation(rez_id)
        if rez.durum == STATUS_CANCELLED:
            raise ValidationError("İptal edilmiş rezervasyon güncellenemez.")
        ad, soyad, telefon = self._validate_guest(ad, soyad, telefon)
        room = self.get_room(oda_no)
        giris, cikis = self._parse_stay(giris, cikis)
        # Devam eden/bitmiş konaklamanın eski tarihleri geçmişte kalabilir; yalnızca değişen tarih kontrol edilir.
        self._check_changed_not_past(giris, rez.giris, "Giriş tarihi")
        self._check_changed_not_past(cikis, rez.cikis, "Çıkış tarihi")
        # Rezervasyon kendi eski tarihleriyle çakışmasın diye kendi id'si hariç tutulur.
        kisi_sayisi = self._validate_booking(room, giris, cikis, kisi_sayisi, haric_rez_id=rez.id)
        # Rezervasyon anındaki fiyat bir anlaşmadır: yalnızca konaklama (oda veya tarih) değişirse yeniden
        # fiyatlanır. Kişi sayısı ücreti etkilemez (price_breakdown kişi sayısı almaz).
        if (room.no, giris, cikis) == (rez.oda_no, rez.giris, rez.cikis):
            fiyat = {"toplam_ucret": rez.toplam_ucret, "indirim": rez.indirim}
        else:
            # Gece sayısı değiştiyse indirim de yeniden hesaplanır (7 gecenin altına inerse indirim kalkar).
            fiyat = self.price_breakdown(room.no, giris, cikis)
        updated = Reservation(
            id=rez.id,
            ad=ad,
            soyad=soyad,
            telefon=telefon,
            oda_no=room.no,
            giris=giris,
            cikis=cikis,
            kisi_sayisi=kisi_sayisi,
            toplam_ucret=fiyat["toplam_ucret"],
            durum=rez.durum,
            indirim=fiyat["indirim"],
        )
        self._save_reservations(self._replaced(self.reservations, rez, updated))
        return updated

    def search_reservations(self, sorgu: str | None) -> list[Reservation]:
        """Rezervasyon no, ad soyad, telefon veya oda numarasına göre arama yapar.

        Rezervasyon no ve oda no tam eşleşir; ad soyad Türkçe harf farkı gözetmeden, telefon ise sorgu en az
        MIN_PHONE_SEARCH_DIGITS rakamsa metnin bir parçası olarak aranır.
        """
        query = _search_key("" if sorgu is None else str(sorgu).strip())
        if not query:
            return list(self.reservations)
        return [rez for rez in self.reservations if self._matches(rez, query)]

    # ------------------------------------------------------------------
    # İstatistikler (hepsi o anki verilerden hesaplanır)
    # ------------------------------------------------------------------
    def total_rooms(self) -> int:
        """Oteldeki toplam oda sayısını döner."""
        return len(self.rooms)

    def occupied_rooms_on(self, tarih: date | str) -> list[Room]:
        """Verilen tarihin gecesinde dolu olan odaları döner."""
        day, next_day = self._night_of(tarih)
        return [room for room in self.rooms if not self.is_room_available(room.no, day, next_day)]

    def empty_rooms_on(self, tarih: date | str) -> list[Room]:
        """Verilen tarihin gecesinde boş olan odaları döner."""
        occupied = self.occupied_rooms_on(tarih)
        return [room for room in self.rooms if room not in occupied]

    def guests_on(self, tarih: date | str) -> list[Reservation]:
        """Verilen tarihin gecesinde otelde kalan (iptal edilmemiş) rezervasyonları döner."""
        day, next_day = self._night_of(tarih)
        # Bir günlük aralıkla çakışma = giris <= tarih < cikis.
        return [
            rez for rez in self._active_reservations()
            if self.dates_overlap(day, next_day, rez.giris, rez.cikis)
        ]

    def occupancy_rate(self, tarih: date | str) -> float:
        """Doluluk oranını yüzde olarak döner (ör. 20 odadan 15'i doluysa 75.0)."""
        occupied_count = len(self.occupied_rooms_on(tarih))
        if self.total_rooms() == 0:
            return 0.0
        return occupied_count / self.total_rooms() * 100

    def count_reservations(self, durum: str | None = None) -> int:
        """Toplam ya da verilen durumdaki rezervasyon sayısını döner.

        "aktif" = devam eden + gelecek, "tamamlandi" = çıkışı bugün/geçmişte olan, "iptal" = iptal edilen.
        """
        if durum is None:
            return len(self.reservations)
        return len([rez for rez in self.reservations if self.reservation_status(rez) == durum])

    def reservation_status(self, rez: Reservation) -> str:
        """Rezervasyonun ekranda gösterilecek durumunu tarihten türetir: iptal, aktif veya tamamlandi."""
        if rez.durum == STATUS_CANCELLED:
            return STATUS_CANCELLED
        return STATUS_ACTIVE if self._is_unfinished(rez) else STATUS_COMPLETED

    def total_revenue(self) -> float:
        """İptal edilmemiş rezervasyonların toplam gelirini döner."""
        return float(sum(rez.toplam_ucret for rez in self._active_reservations()))

    def customer_count(self, tarih: date | str | None = None) -> int:
        """Verilen tarihte (verilmezse bugün) otelde konaklayan farklı müşteri sayısını döner (telefona göre)."""
        if tarih is None:
            tarih = date.today()
        return len({rez.telefon for rez in self.guests_on(tarih)})

    def total_customer_count(self) -> int:
        """Sistemde rezervasyon oluşturmuş farklı müşteri sayısını döner (telefona göre, iptaller dahil).

        Müşteriler listesi de iptal edilenleri gösterdiği için bu sayı o listeyle tutarlıdır.
        """
        return len({rez.telefon for rez in self.reservations})

    def get_summary(self, tarih: date | str) -> dict:
        """Yönetici özet ekranı için tüm istatistikleri tek sözlükte toplar."""
        occupied_count = len(self.occupied_rooms_on(tarih))
        return {
            "toplam_oda": self.total_rooms(),
            "dolu_oda": occupied_count,
            "bos_oda": self.total_rooms() - occupied_count,
            "doluluk_orani": self.occupancy_rate(tarih),
            "toplam_rezervasyon": self.count_reservations(),
            "aktif_rezervasyon": self.count_reservations(STATUS_ACTIVE),
            "tamamlanan_rezervasyon": self.count_reservations(STATUS_COMPLETED),
            "iptal_rezervasyon": self.count_reservations(STATUS_CANCELLED),
            "toplam_gelir": self.total_revenue(),
            "musteri_sayisi": self.customer_count(tarih),
            "toplam_musteri": self.total_customer_count(),
        }

    def most_popular_room_type(self) -> str | None:
        """İptal edilmemiş rezervasyonlarda en çok tercih edilen oda tipini döner; yoksa None (eşitlikte ROOM_TYPES sırası)."""
        counts = {}
        for rez in self._active_reservations():
            tip = self._room_type_of(rez)
            if tip != "-":
                counts[tip] = counts.get(tip, 0) + 1
        if not counts:
            return None
        # ROOM_TYPES sırasında ilk en yüksek sayıya sahip tip seçilir.
        return max((tip for tip in ROOM_TYPES if tip in counts), key=lambda tip: counts[tip])

    def revenue_by_room_type(self) -> dict[str, float]:
        """İptal edilmemiş rezervasyonların gelirini oda tipine göre döner; odası silinenler "-" altında toplanır."""
        revenue = {tip: 0.0 for tip in ROOM_TYPES}
        for rez in self._active_reservations():
            tip = self._room_type_of(rez)
            revenue[tip] = revenue.get(tip, 0.0) + rez.toplam_ucret
        return revenue

    # ------------------------------------------------------------------
    # Yönetici girişi
    # ------------------------------------------------------------------
    def check_admin(self, kullanici_adi: str, sifre: str) -> bool:
        """Yönetici giriş bilgisini kontrol eder; doğruysa True, değilse ValidationError fırlatır."""
        kullanici_adi = "" if kullanici_adi is None else str(kullanici_adi).strip()
        sifre = "" if sifre is None else str(sifre)
        if not kullanici_adi or not sifre:
            raise ValidationError("Kullanıcı adı ve şifre boş bırakılamaz.")
        admin, hata = load_admin(self.admin_file)
        if admin is None:
            raise ValidationError(f"Yönetici bilgileri okunamadı: {hata}")
        sifre_dogru = verify_password(sifre, admin["tuz"], admin["sifre_hash"])
        if kullanici_adi != admin["kullanici_adi"] or not sifre_dogru:
            raise ValidationError("Kullanıcı adı veya şifre hatalı.")
        return True

    # ------------------------------------------------------------------
    # Özel yardımcılar
    # ------------------------------------------------------------------
    def _find_room(self, no: int) -> Room | None:
        """Numarası verilen odayı döner; yoksa None döner."""
        for room in self.rooms:
            if room.no == no:
                return room
        return None

    @staticmethod
    def _sorted_rooms(rooms: list[Room]) -> list[Room]:
        """Odaların oda numarasına göre sıralanmış yeni bir listesini döner."""
        return sorted(rooms, key=lambda room: room.no)

    @staticmethod
    def _replaced(items: list, old: object, new: object) -> list:
        """Listenin, old nesnesinin yerine new konmuş yeni bir kopyasını döner (asıl liste değişmez)."""
        return [new if item is old else item for item in items]

    @staticmethod
    def _parse_type_filter(tip) -> str | None:
        """Oda tipi filtresini doğrular; boş veya "Tümü" ise None (filtre yok) döner."""
        text = "" if tip is None else str(tip).strip()
        if not text or _normalize(text) == _normalize(ALL_ROOM_TYPES):
            return None
        return validate_room_type(text)

    @staticmethod
    def _parse_price_limit(value, field_name: str) -> float | None:
        """Fiyat sınırını sayıya çevirir; boş bırakılmışsa None (sınır yok) döner."""
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return parse_positive_float(value, field_name)

    def _parse_room_fields(self, tip, kapasite, gecelik_fiyat) -> tuple[str, int, float]:
        """Oda tipi, kapasite ve gecelik fiyatı doğrulayıp dönüştürür."""
        tip = validate_room_type(tip)
        kapasite = parse_positive_int(kapasite, "Kapasite")
        gecelik_fiyat = parse_positive_float(gecelik_fiyat, "Gecelik fiyat")
        return tip, kapasite, gecelik_fiyat

    def _active_reservations(self) -> list[Reservation]:
        """İptal edilmemiş rezervasyonları döner (geçmiş dahil; gelir ve doluluk hesabı için)."""
        return [rez for rez in self.reservations if rez.durum != STATUS_CANCELLED]

    def _room_reservations(self, oda_no: int) -> list[Reservation]:
        """Bir odanın iptal edilmemiş rezervasyonlarını döner."""
        return [rez for rez in self._active_reservations() if rez.oda_no == oda_no]

    def _is_unfinished(self, rez: Reservation) -> bool:
        """Devam eden veya gelecekteki mi: iptal edilmemiş ve çıkışı bugünden sonra (çıkış günü bitmiş sayılır)."""
        return rez.durum != STATUS_CANCELLED and rez.cikis > date.today()

    def _unfinished_reservations(self) -> list[Reservation]:
        """Devam eden veya gelecekteki (aktif) tüm rezervasyonları döner."""
        return [rez for rez in self.reservations if self._is_unfinished(rez)]

    def _unfinished_room_reservations(self, oda_no: int) -> list[Reservation]:
        """Bir odanın devam eden veya gelecekteki rezervasyonlarını döner."""
        return [rez for rez in self._unfinished_reservations() if rez.oda_no == oda_no]

    def _parse_stay(self, giris, cikis, check_past: bool = False) -> tuple[date, date]:
        """Giriş/çıkış tarihlerini çevirir; çıkışın girişten sonra olduğunu kontrol eder."""
        giris = parse_date(giris, "Giriş tarihi")
        cikis = parse_date(cikis, "Çıkış tarihi")
        validate_date_range(giris, cikis)
        if check_past:
            validate_not_past(giris)
        return giris, cikis

    @staticmethod
    def _check_changed_not_past(yeni: date, eski: date, field_name: str) -> None:
        """Tarih değiştirildiyse yeni tarihin geçmişte olmadığını kontrol eder (bugün kabul edilir)."""
        if yeni != eski:
            validate_not_past(yeni, field_name)

    def _night_of(self, tarih) -> tuple[date, date]:
        """Tarihi o gecenin aralığına (tarih, ertesi gün) çevirir."""
        day = parse_date(tarih, "Tarih")
        if day == date.max:
            raise ValidationError("Tarih çok ileri bir tarih olamaz.")
        return day, day + timedelta(days=1)

    def _validate_guest(self, ad, soyad, telefon) -> tuple[str, str, str]:
        """Ad, soyad ve telefonu doğrulayıp temizlenmiş hâllerini döner."""
        return require_text(ad, "Ad"), require_text(soyad, "Soyad"), validate_phone(telefon)

    def _validate_booking(self, room: Room, giris: date, cikis: date, kisi_sayisi, haric_rez_id=None) -> int:
        """Kişi sayısını, oda kapasitesini ve tarih uygunluğunu kontrol eder; kişi sayısını döner."""
        kisi_sayisi = parse_positive_int(kisi_sayisi, "Kişi sayısı")
        if kisi_sayisi > room.kapasite:
            raise ValidationError(f"Kişi sayısı ({kisi_sayisi}) oda kapasitesini ({room.kapasite}) aşıyor.")
        if not self.is_room_available(room.no, giris, cikis, haric_rez_id):
            raise ValidationError(f"{room.no} numaralı oda seçilen tarihlerde dolu.")
        return kisi_sayisi

    def _build_reservation(
        self, ad, soyad, telefon, oda_no, giris, cikis, kisi_sayisi
    ) -> Reservation:
        """Bilgileri doğrulayıp yeni Reservation nesnesi üretir; listeye eklemez ve kaydetmez."""
        ad, soyad, telefon = self._validate_guest(ad, soyad, telefon)
        room = self.get_room(oda_no)
        giris, cikis = self._parse_stay(giris, cikis, check_past=True)
        kisi_sayisi = self._validate_booking(room, giris, cikis, kisi_sayisi)
        fiyat = self.price_breakdown(room.no, giris, cikis)
        return Reservation(
            id=self._next_reservation_id(),
            ad=ad,
            soyad=soyad,
            telefon=telefon,
            oda_no=room.no,
            giris=giris,
            cikis=cikis,
            kisi_sayisi=kisi_sayisi,
            toplam_ucret=fiyat["toplam_ucret"],
            indirim=fiyat["indirim"],
        )

    def _reservation_summary(self, rez: Reservation) -> dict:
        """Rezervasyonu GUI için sözlüğe çevirir; gece, gecelik fiyat, ara toplam, indirim ve oda tipini ekler."""
        summary = rez.to_dict()
        # Ekranda gösterilecek durum tarihten türetilir (JSON'daki durum alanı değişmez).
        summary["durum"] = self.reservation_status(rez)
        gece = self.calculate_nights(rez.giris, rez.cikis)
        summary["gece"] = gece
        # Oda fiyatı sonradan değişebilir; rezervasyon anındaki fiyat kayıtlı tutarlardan türetilir ki toplamla
        # tutarlı kalsın. toplam_ucret indirimli olduğundan indirim geri eklenerek indirimsiz ara toplam bulunur.
        ara_toplam = rez.toplam_ucret + rez.indirim
        summary["ara_toplam"] = ara_toplam
        summary["gecelik_fiyat"] = ara_toplam / gece
        summary["oda_tipi"] = self._room_type_of(rez)
        return summary

    def _room_type_of(self, rez: Reservation) -> str:
        """Rezervasyonun odasının şu anki tipini döner; oda silinmişse "-" döner."""
        room = self._find_room(rez.oda_no)
        return room.tip if room is not None else "-"

    def _next_reservation_id(self) -> int:
        """Yeni benzersiz rezervasyon numarası üretir (iptaller dahil en büyük id + 1)."""
        return max((rez.id for rez in self.reservations), default=0) + 1

    def _matches(self, rez: Reservation, query: str) -> bool:
        """Rezervasyonun (_search_key ile hazırlanmış) arama sorgusuyla eşleşip eşleşmediğini kontrol eder."""
        full_name = _search_key(f"{rez.ad} {rez.soyad}")
        phone_query = query.replace(" ", "")  # "0532 123" gibi boşluklu yazım da bulunsun
        return (
            str(rez.id) == query
            or query in full_name
            or (len(phone_query) >= MIN_PHONE_SEARCH_DIGITS and phone_query in rez.telefon)
            or str(rez.oda_no) == query
        )

    # Önce dosyaya yazılır, yazma başarılıysa bellek güncellenir. Yazma başarısız olursa
    # StorageError fırlar ve self.rooms / self.reservations eski hâlinde kalır (bellek ile dosya tutarlı olur).
    def _save_rooms(self, rooms: list[Room]) -> None:
        """Yeni oda listesini rooms.json'a yazar; yazma başarılıysa bellekteki listeyi onunla değiştirir."""
        save_rooms(rooms, self.rooms_file)
        self.rooms = rooms

    def _save_reservations(self, reservations: list[Reservation]) -> None:
        """Yeni rezervasyon listesini reservations.json'a yazar; yazma başarılıysa bellekteki listeyi onunla değiştirir."""
        save_reservations(reservations, self.reservations_file)
        self.reservations = reservations
