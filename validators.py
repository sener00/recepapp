"""Kullanıcı girişlerini doğrulayan ve doğru tipe çeviren fonksiyonlar."""

from datetime import date

from models import ROOM_TYPES, str_to_date


class ValidationError(Exception):
    """Kullanıcıya gösterilebilir (Türkçe) doğrulama hatası."""


def require_text(value, field_name: str) -> str:
    """Boş olmayan metni baştaki/sondaki boşluklar silinmiş olarak döner."""
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValidationError(f"{field_name} boş bırakılamaz.")
    return text


def parse_date(value, field_name: str = "Tarih") -> date:
    """GG.AA.YYYY metnini (veya date nesnesini) date olarak döner."""
    if isinstance(value, date):
        return value
    text = require_text(value, field_name)
    try:
        return str_to_date(text)
    except (ValueError, TypeError):
        raise ValidationError(
            f"{field_name} geçersiz. GG.AA.YYYY biçiminde geçerli bir tarih girin (ör. 15.11.2026)."
        ) from None


def validate_date_range(giris: date, cikis: date) -> None:
    """Çıkış tarihi girişten sonra değilse hata verir."""
    if cikis <= giris:
        raise ValidationError("Çıkış tarihi giriş tarihinden sonra olmalıdır.")


def validate_not_past(tarih: date, field_name: str = "Giriş tarihi", today: date | None = None) -> None:
    """Tarih bugünden önceyse hata verir (bugün kabul edilir)."""
    if today is None:
        today = date.today()
    if tarih < today:
        raise ValidationError(f"{field_name} geçmiş bir tarih olamaz.")


def parse_positive_int(value, field_name: str) -> int:
    """Pozitif tam sayıyı int olarak döner; bool, ondalık ve metin hatalıdır."""
    hata = ValidationError(f"{field_name} pozitif bir tam sayı olmalıdır.")
    if isinstance(value, str):
        require_text(value, field_name)  # Boş metin için "boş bırakılamaz" hatası
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise hata
    try:
        number = int(value.strip() if isinstance(value, str) else value)
    except ValueError:
        raise hata from None
    if number <= 0:
        raise hata
    return number


def parse_positive_float(value, field_name: str) -> float:
    """Pozitif sayıyı float olarak döner; metindeki virgül noktaya çevrilir."""
    hata = ValidationError(f"{field_name} pozitif bir sayı olmalıdır.")
    if isinstance(value, str):
        require_text(value, field_name)  # Boş metin için "boş bırakılamaz" hatası
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise hata
    try:
        number = float(value.strip().replace(",", ".") if isinstance(value, str) else value)
    except (ValueError, OverflowError):
        raise hata from None
    if not 0 < number < float("inf"):
        raise hata
    return number


def validate_phone(value) -> str:
    """Telefonun 0 ile başlayan 11 haneli bir sayı olduğunu doğrulayıp döner."""
    text = require_text(value, "Telefon numarası")
    if not (text.isascii() and text.isdigit() and len(text) == 11 and text.startswith("0")):
        raise ValidationError(
            "Telefon numarası 0 ile başlayan 11 haneli bir sayı olmalıdır (ör. 05321234567)."
        )
    return text


def validate_room_type(value) -> str:
    """Oda tipini küçük harfe çevirip geçerli tiplerden biri olduğunu doğrular."""
    text = require_text(value, "Oda tipi").replace("İ", "i").lower()  # Türkçe İ harfi için
    if text not in ROOM_TYPES:
        raise ValidationError(f"Oda tipi şunlardan biri olmalıdır: {', '.join(ROOM_TYPES)}.")
    return text
