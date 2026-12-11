"""JSON dosyalarından oda ve rezervasyon okuma/yazma işlemleri."""

import json
from pathlib import Path

from models import Reservation, Room

DATA_DIR = Path(__file__).parent / "data"
ROOMS_FILE = DATA_DIR / "rooms.json"
RESERVATIONS_FILE = DATA_DIR / "reservations.json"
ADMIN_FILE = DATA_DIR / "admin.json"

_SUFFIX = "Boş liste ile devam ediliyor."


class StorageError(Exception):
    """Dosyaya yazılamadığında fırlatılır; mesajı Türkçe ve kullanıcıya gösterilebilir."""


def _read_json(path: Path) -> tuple[object, str | None]:
    """JSON dosyasını okuyup çözer; (veri, None) veya hata olursa (None, hata nedeni) döner."""
    ad = path.name
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None, f"{ad} dosyası bulunamadı."
    except (OSError, UnicodeDecodeError) as hata:
        return None, f"{ad} dosyası okunamadı ({hata})."
    try:
        return json.loads(text), None
    except ValueError:
        return None, f"{ad} dosyası bozuk (geçersiz JSON)."


def _convert(kayit, from_dict):
    """Tek kaydı from_dict ile nesneye çevirir; kayıt bozuksa None döner."""
    try:
        return from_dict(kayit)
    except (KeyError, ValueError, TypeError, AttributeError):
        return None


def _read_json_list(path: Path, from_dict) -> tuple[list, str | None]:
    """JSON listesini okuyup sağlam kayıtları nesneye çevirir; bozuk kayıtları atlar ve mesajla bildirir."""
    ad = path.name
    data, hata = _read_json(path)
    if hata is not None:
        return [], f"{hata} {_SUFFIX}"
    if not isinstance(data, list):
        return [], f"{ad} dosyası bozuk (kök eleman liste olmalıdır). {_SUFFIX}"
    items = [_convert(kayit, from_dict) for kayit in data]
    good = [item for item in items if item is not None]
    atlanan = len(items) - len(good)
    if atlanan:
        return good, f"{ad} dosyasındaki {atlanan} kayıt bozuk olduğu için atlandı (eksik veya hatalı alan)."
    return good, None


def _write_json(data, path: Path) -> None:
    """Veriyi JSON olarak yazar; OSError olursa StorageError fırlatır."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(data, ensure_ascii=False, indent=4)
        path.write_text(text, encoding="utf-8")
    except OSError as hata:
        # Sistemin İngilizce hata metni yerine kullanıcıya Türkçe açıklama gösterilir.
        raise StorageError(
            f"{path.name} dosyasına kaydedilemedi; değişiklik yapılmadı. "
            "Dosyanın yazılabilir olduğunu ve diskte yer bulunduğunu kontrol edin."
        ) from hata


def _write_json_list(items: list, path: Path) -> None:
    """Nesnelerin to_dict listesini JSON olarak yazar; yazılamazsa StorageError fırlatır."""
    _write_json([item.to_dict() for item in items], path)


def _is_hex(text: str) -> bool:
    """Metin boş değilse ve geçerli onaltılık (hex) bayt dizisiyse True döner."""
    try:
        return bytes.fromhex(text) != b""
    except ValueError:
        return False


def load_rooms(path: Path = ROOMS_FILE) -> tuple[list[Room], str | None]:
    """Odaları dosyadan okur; (oda listesi, hata mesajı veya None) döner."""
    return _read_json_list(path, Room.from_dict)


def load_reservations(path: Path = RESERVATIONS_FILE) -> tuple[list[Reservation], str | None]:
    """Rezervasyonları dosyadan okur; (rezervasyon listesi, hata mesajı veya None) döner."""
    return _read_json_list(path, Reservation.from_dict)


def load_admin(path: Path = ADMIN_FILE) -> tuple[dict | None, str | None]:
    """Yönetici bilgisini okur; ({"kullanici_adi", "tuz", "sifre_hash"}, None) veya (None, hata mesajı) döner."""
    data, hata = _read_json(path)
    if hata is not None:
        return None, hata
    if not isinstance(data, dict):
        return None, f"{path.name} dosyası bozuk (kök eleman sözlük olmalıdır)."
    if "sifre" in data:
        # Düz metin şifre kabul edilmez (yanında hash olsa bile); giriş sırasında dosya otomatik dönüştürülmez.
        return None, (f"{path.name} eski formatta (düz metin şifre); "
                      "şifreyi hash'leyerek yeniden oluşturun (README'ye bakın).")
    for anahtar in ("kullanici_adi", "tuz", "sifre_hash"):
        if not isinstance(data.get(anahtar), str):
            return None, f"{path.name} dosyasında '{anahtar}' alanı eksik veya hatalı."
    for anahtar in ("tuz", "sifre_hash"):
        if not _is_hex(data[anahtar]):
            return None, f"{path.name} dosyasında '{anahtar}' alanı geçerli bir hex metin değil."
    return {anahtar: data[anahtar] for anahtar in ("kullanici_adi", "tuz", "sifre_hash")}, None


def save_admin(admin: dict, path: Path = ADMIN_FILE) -> None:
    """Yönetici bilgisini ({"kullanici_adi", "tuz", "sifre_hash"}) JSON olarak yazar; yazılamazsa StorageError fırlatır."""
    _write_json(admin, path)


def save_rooms(rooms: list[Room], path: Path = ROOMS_FILE) -> None:
    """Odaları JSON dosyasına yazar; yazılamazsa StorageError fırlatır."""
    _write_json_list(rooms, path)


def save_reservations(reservations: list[Reservation], path: Path = RESERVATIONS_FILE) -> None:
    """Rezervasyonları JSON dosyasına yazar; yazılamazsa StorageError fırlatır."""
    _write_json_list(reservations, path)
