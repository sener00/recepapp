"""Sunum için data/ klasörüne gerçekçi örnek oda ve rezervasyon verisi yazar."""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from hotel import Hotel
from models import STATUS_ACTIVE, STATUS_CANCELLED, Reservation, Room
from storage import save_reservations, save_rooms

DEFAULT_DATA_DIR = Path(__file__).parent / "data"
DATA_FILES = ("rooms.json", "reservations.json")

# (no, tip, kapasite, gecelik_fiyat)
ROOMS = [
    (101, "tek", 1, 1000.0), (102, "tek", 1, 1000.0), (103, "tek", 1, 1100.0),
    (104, "tek", 1, 1100.0), (105, "tek", 1, 1200.0), (201, "tek", 1, 1200.0),
    (202, "çift", 2, 1600.0), (203, "çift", 2, 1600.0), (204, "çift", 2, 1700.0),
    (205, "çift", 2, 1700.0), (301, "çift", 2, 1800.0), (302, "çift", 2, 1900.0),
    (303, "aile", 3, 2400.0), (304, "aile", 3, 2500.0), (305, "aile", 4, 2700.0),
    (401, "aile", 4, 2600.0), (402, "aile", 4, 2800.0), (403, "suit", 2, 4000.0),
    (404, "suit", 4, 4800.0), (405, "suit", 4, 5500.0),
]

# (ad, soyad, telefon, oda_no, giriş_ofseti (bugüne göre gün), gece, kişi, iptal_mi)
BOOKINGS = [
    # Geçmişte bitmiş konaklamalar
    ("Ahmet", "Yılmaz", "05321110001", 101, -30, 2, 1, False),
    ("Elif", "Kaya", "05332220002", 202, -28, 3, 2, False),
    ("Mehmet", "Demir", "05423330003", 303, -26, 4, 3, False),
    ("Ayşe", "Çelik", "05054440004", 403, -24, 3, 2, False),
    ("Mustafa", "Şahin", "05365550005", 305, -20, 8, 4, False),  # 7+ gece
    ("Zeynep", "Arslan", "05326660006", 202, -18, 2, 2, False),
    ("Can", "Öztürk", "05337770007", 202, -16, 3, 2, False),  # çıkış günü = sonraki giriş
    ("Fatma", "Koç", "05448880008", 404, -15, 5, 4, False),
    ("Orhan", "Kaya", "05369090028", 203, -12, 2, 2, True),  # iptal (geçmiş)
    ("Burak", "Aydın", "05059990009", 102, -10, 4, 1, False),
    ("Deniz", "Kurt", "05352220012", 405, -6, 4, 3, False),
    ("Ahmet", "Yılmaz", "05321110001", 101, -5, 3, 1, False),  # tekrar gelen müşteri
    # Bugünü kapsayan (devam eden) konaklamalar
    ("Okan", "Aksoy", "05426660016", 304, -3, 5, 3, False),
    ("Hasan", "Erdem", "05324440014", 103, -2, 4, 1, False),
    ("Merve", "Tan", "05057770017", 401, -2, 4, 4, False),
    ("Gül", "Yıldız", "05335550015", 204, -1, 3, 2, False),
    ("Kemal", "Bulut", "05368880018", 201, -1, 2, 1, False),
    ("Seda", "Korkmaz", "05329990019", 302, 0, 3, 2, False),
    ("Ali", "Çetin", "05341010020", 402, -4, 7, 3, False),  # 7 gece
    # Gelecek rezervasyonlar (sunum dönemi ve yılbaşı)
    ("Pınar", "Doğan", "05422020021", 202, 8, 3, 2, False),
    ("Leyla", "Sönmez", "05364040023", 403, 9, 4, 2, False),
    ("Nur", "Kılıç", "05058080027", 301, 9, 3, 2, True),  # iptal (gelecek)
    ("Tolga", "Ak", "05053030022", 202, 11, 3, 2, False),  # çıkış günü = sonraki giriş
    ("Murat", "Işık", "05325050024", 405, 19, 8, 4, False),  # 7+ gece, yılbaşı
    ("Büşra", "Tekin", "05336060025", 305, 22, 6, 4, False),  # yılbaşını kapsar
]


def check_bookings(rooms: list[Room], bookings: list[tuple], today: date) -> None:
    """Tanımlarda kapasite aşımı veya aktif çakışma varsa ValueError verir."""
    capacity = {room.no: room.kapasite for room in rooms}
    active = []
    for ad, soyad, _tel, oda_no, offset, nights, kisi, iptal in bookings:
        if oda_no not in capacity or kisi > capacity[oda_no]:
            raise ValueError(f"{ad} {soyad}: oda {oda_no} yok veya kapasite aşıldı.")
        giris = today + timedelta(days=offset)
        cikis = giris + timedelta(days=nights)
        if iptal:
            continue
        for other_no, other_giris, other_cikis in active:
            if other_no == oda_no and Hotel.dates_overlap(giris, cikis, other_giris, other_cikis):
                raise ValueError(f"{ad} {soyad}: oda {oda_no} için tarih çakışması var.")
        active.append((oda_no, giris, cikis))


def build_reservations(hotel: Hotel, bookings: list[tuple], today: date) -> list[Reservation]:
    """Tanımlardan rezervasyon nesneleri üretir; ücreti Hotel.price_breakdown hesaplar."""
    result = []
    for number, (ad, soyad, tel, oda_no, offset, nights, kisi, iptal) in enumerate(bookings, start=1):
        giris = today + timedelta(days=offset)
        cikis = giris + timedelta(days=nights)
        fiyat = hotel.price_breakdown(oda_no, giris, cikis)
        durum = STATUS_CANCELLED if iptal else STATUS_ACTIVE
        result.append(Reservation(
            number, ad, soyad, tel, oda_no, giris, cikis, kisi,
            fiyat["toplam_ucret"], durum, fiyat["indirim"],
        ))
    return result


def seed(data_dir: Path, today: date | None = None) -> tuple[int, int]:
    """Örnek odaları ve rezervasyonları yazar; (oda sayısı, rezervasyon sayısı) döner."""
    today = today or date.today()
    rooms = [Room(*row) for row in ROOMS]
    check_bookings(rooms, BOOKINGS, today)
    data_dir.mkdir(parents=True, exist_ok=True)
    save_rooms(rooms, data_dir / "rooms.json")
    save_reservations([], data_dir / "reservations.json")
    reservations = build_reservations(Hotel(data_dir), BOOKINGS, today)
    save_reservations(reservations, data_dir / "reservations.json")
    return len(rooms), len(reservations)


def has_data(data_dir: Path) -> bool:
    """Oda veya rezervasyon dosyalarından biri boş olmayan veri içeriyorsa True döner."""
    for name in DATA_FILES:
        path = data_dir / name
        if path.exists() and path.read_text(encoding="utf-8").strip() not in ("", "[]"):
            return True
    return False


def backup_files(data_dir: Path, now: datetime | None = None) -> list[Path]:
    """Mevcut veri dosyalarını data/yedek/ altına zaman damgalı kopyalar; yolları döner."""
    stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    backup_dir = data_dir / "yedek"
    backup_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in DATA_FILES:
        source = data_dir / name
        if source.exists():
            target = backup_dir / f"{source.stem}_{stamp}.json"
            target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            paths.append(target)
    return paths


def confirmed(args: list[str]) -> bool:
    """--evet verilmişse veya kullanıcı 'e' derse True döner."""
    if "--evet" in args:
        return True
    try:
        answer = input("Mevcut veriler yedeklenip örnek verilerle değiştirilecek. Devam edilsin mi? (e/h): ")
    except (EOFError, KeyboardInterrupt):  # Cevap verilemezse (Ctrl+C/Ctrl+D) "hayır" sayılır.
        print()
        return False
    return answer.strip().lower() in ("e", "evet")


def main(args: list[str] | None = None, data_dir: Path = DEFAULT_DATA_DIR) -> None:
    """Gerekirse onay alıp yedekler, sonra örnek veriyi yazar ve özet basar."""
    args = sys.argv[1:] if args is None else args
    backups = []
    if has_data(data_dir):
        print("Uyarı: data/ klasöründe mevcut veri var.")
        if not confirmed(args):
            print("İptal edildi; hiçbir şey yazılmadı.")
            return
        backups = backup_files(data_dir)
    room_count, reservation_count = seed(data_dir)
    cancelled = sum(1 for row in BOOKINGS if row[7])
    print(f"{room_count} oda yazıldı.")
    print(f"{reservation_count} rezervasyon yazıldı ({reservation_count - cancelled} aktif, {cancelled} iptal).")
    for path in backups:
        print(f"Yedek: {path}")


if __name__ == "__main__":
    main()
