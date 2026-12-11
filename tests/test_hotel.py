"""Otel rezervasyon sistemi için birim testleri (unittest).

Testler gerçek data/ klasörüne dokunmaz; her test kendi geçici
klasörünü (tests/_tmp_data) oluşturur ve sonunda siler.
Geçmiş tarih kontrolü olduğu için tarihler bugüne göre hesaplanır.
"""

import json
import unittest
from datetime import date, timedelta
from pathlib import Path

import hotel
import storage
import validators
from hotel import DISCOUNT_MIN_NIGHTS, DISCOUNT_RATE, Hotel
from models import ALL_ROOM_TYPES, STATUS_ACTIVE, STATUS_CANCELLED, STATUS_COMPLETED, Reservation, Room, date_to_str
from validators import ValidationError

TMP_DIR = Path(__file__).parent / "_tmp_data"
PHONE = "05321234567"


def day(n: int) -> date:
    """Bugünden n gün sonrasının tarihini döndürür (gün 10 = bugün+10)."""
    return date.today() + timedelta(days=n)


def remove_tmp_dir() -> None:
    """Geçici klasördeki dosyaları ve klasörün kendisini siler."""
    if TMP_DIR.exists():
        for file in TMP_DIR.iterdir():
            file.unlink()
        TMP_DIR.rmdir()


class HotelTestCase(unittest.TestCase):
    """Her test için geçici klasör ve 3 odalı bir otel kurar."""

    def setUp(self) -> None:
        """Geçici klasörü oluşturur; 101 tek, 102 çift, 201 aile odası ekler."""
        remove_tmp_dir()
        TMP_DIR.mkdir()
        self.hotel = Hotel(data_dir=TMP_DIR)
        self.hotel.add_room(101, "tek", 1, 1000)
        self.hotel.add_room(102, "çift", 2, 1500)
        self.hotel.add_room(201, "aile", 4, 2500)

    def tearDown(self) -> None:
        """Geçici klasörü siler."""
        remove_tmp_dir()

    def _make_reservation(self, oda_no, gun_giris, gun_cikis, kisi=1) -> Reservation:
        """Verilen oda ve gün aralığı için örnek bir rezervasyon oluşturur."""
        return self.hotel.create_reservation(
            "Ali", "Yılmaz", PHONE, oda_no, day(gun_giris), day(gun_cikis), kisi
        )

    def _add_raw_reservation(
        self, oda_no, gun_giris, gun_cikis, telefon=PHONE, kisi=1, durum=STATUS_ACTIVE
    ) -> Reservation:
        """Geçmiş/bugün tarihli rezervasyonu doğrulamayı atlayarak doğrudan listeye ekler."""
        rez = Reservation(
            len(self.hotel.reservations) + 1, "Ali", "Yılmaz", telefon, oda_no,
            day(gun_giris), day(gun_cikis), kisi, 1000, durum,
        )
        self.hotel.reservations.append(rez)
        return rez


class OverlapTests(HotelTestCase):
    """Tarih çakışması kuralları."""

    def test_overlapping_dates_conflict(self) -> None:
        """10-15 ile 12-17 çakışır; aynı odaya ikinci rezervasyon reddedilir."""
        self.assertTrue(Hotel.dates_overlap(day(10), day(15), day(12), day(17)))
        self._make_reservation(101, 10, 15)
        with self.assertRaises(ValidationError):
            self._make_reservation(101, 12, 17)

    def test_checkout_day_is_available(self) -> None:
        """10-15 ile 15-17 çakışmaz; çıkış günü müsait olduğu için oluşur."""
        self.assertFalse(Hotel.dates_overlap(day(10), day(15), day(15), day(17)))
        self._make_reservation(101, 10, 15)
        yeni = self._make_reservation(101, 15, 17)
        self.assertEqual(yeni.giris, day(15))

    def test_cancelled_reservation_is_ignored(self) -> None:
        """İptal edilen rezervasyon çakışma sayılmaz."""
        rez = self._make_reservation(101, 10, 15)
        self.assertFalse(self.hotel.is_room_available(101, day(12), day(17)))
        self.hotel.cancel_reservation(rez.id)
        self.assertTrue(self.hotel.is_room_available(101, day(12), day(17)))
        self.assertIsNotNone(self._make_reservation(101, 12, 17))

    def test_update_does_not_conflict_with_itself(self) -> None:
        """Güncellemede rezervasyon kendisiyle çakışmaz (aynı ve kaydırılmış tarih)."""
        rez = self._make_reservation(101, 10, 15)
        self.hotel.update_reservation(rez.id, "Ali", "Yılmaz", PHONE, 101, day(10), day(15), 1)
        guncel = self.hotel.update_reservation(
            rez.id, "Ali", "Yılmaz", PHONE, 101, day(11), day(16), 1
        )
        self.assertEqual((guncel.giris, guncel.cikis), (day(11), day(16)))

    def test_update_conflicting_with_other_is_rejected(self) -> None:
        """Başka bir rezervasyonla çakışacak güncelleme reddedilir."""
        self._make_reservation(101, 10, 15)
        diger = self._make_reservation(101, 20, 25)
        with self.assertRaises(ValidationError):
            self.hotel.update_reservation(
                diger.id, "Ali", "Yılmaz", PHONE, 101, day(12), day(22), 1
            )
        self.assertEqual(self.hotel.get_reservation(diger.id).giris, day(20))


class CapacityTests(HotelTestCase):
    """Kapasite kontrolleri."""

    def test_capacity_exceeded_on_create(self) -> None:
        """Kapasitesi 1 olan odaya 2 kişilik rezervasyon yapılamaz."""
        with self.assertRaises(ValidationError):
            self._make_reservation(101, 10, 15, kisi=2)

    def test_capacity_exceeded_on_update(self) -> None:
        """Güncellemede kişi sayısını kapasitenin üstüne çıkarmak reddedilir."""
        rez = self._make_reservation(102, 10, 15, kisi=2)
        with self.assertRaises(ValidationError):
            self.hotel.update_reservation(
                rez.id, "Ali", "Yılmaz", PHONE, 102, day(10), day(15), 3
            )
        self.assertEqual(self.hotel.get_reservation(rez.id).kisi_sayisi, 2)



class UpdatePastDateTests(HotelTestCase):
    """Güncellemede yalnızca değiştirilen tarih geçmiş olamaz (bugün kabul edilir)."""

    def setUp(self) -> None:
        """102 numaralı odada (gecelik 1500) devam eden bir konaklamayı dosyaya kaydeder."""
        super().setUp()
        self.rez = self._add_raw_reservation(102, -3, 3)
        self.hotel._save_reservations(self.hotel.reservations)

    def _update_dates(self, gun_giris, gun_cikis, telefon=PHONE, rez=None) -> Reservation:
        """Rezervasyonun yalnızca tarihlerini (ve istenirse telefonunu) günceller."""
        rez = rez or self.rez
        return self.hotel.update_reservation(
            rez.id, "Ali", "Yılmaz", telefon, rez.oda_no, day(gun_giris), day(gun_cikis), 1
        )

    def test_checkout_moved_to_past_rejected(self) -> None:
        """Devam eden konaklamada çıkışı düne çekmek reddedilir; kayıt ve dosya değişmez."""
        dosya_once = self.hotel.reservations_file.read_bytes()
        with self.assertRaises(ValidationError) as ctx:
            self._update_dates(-3, -1)
        self.assertEqual(str(ctx.exception), "Çıkış tarihi geçmiş bir tarih olamaz.")
        self.assertEqual(self.hotel.get_reservation(self.rez.id), self.rez)
        self.assertEqual(self.hotel.reservations_file.read_bytes(), dosya_once)

    def test_checkout_moved_to_today_accepted(self) -> None:
        """Çıkışı bugüne çekmek kabul edilir; ücret yeni gece sayısıyla (3 x 1500) hesaplanır."""
        guncel = self._update_dates(-3, 0)
        self.assertEqual(guncel.cikis, day(0))
        self.assertEqual(guncel.toplam_ucret, 4500)

    def test_checkout_extended_accepted(self) -> None:
        """Çakışma yoksa çıkışı ileri uzatmak kabul edilir; 9 gece olduğu için %10 indirim uygulanır."""
        guncel = self._update_dates(-3, 6)
        self.assertEqual(guncel.cikis, day(6))
        self.assertEqual(guncel.indirim, 1350)
        self.assertEqual(guncel.toplam_ucret, 9 * 1500 - 1350)

    def test_finished_stay_phone_change_accepted(self) -> None:
        """Tamamlanmış rezervasyonda tarihler aynı kalırsa yalnızca telefon değiştirilebilir."""
        bitmis = self._add_raw_reservation(101, -5, -2)
        guncel = self._update_dates(-5, -2, telefon="05339998877", rez=bitmis)
        self.assertEqual(guncel.telefon, "05339998877")
        self.assertEqual((guncel.giris, guncel.cikis), (day(-5), day(-2)))

    def test_checkin_moved_to_past_still_rejected(self) -> None:
        """Giriş tarihini geçmişe çekmek hâlâ reddedilir."""
        with self.assertRaises(ValidationError) as ctx:
            self._update_dates(-4, 3)
        self.assertEqual(str(ctx.exception), "Giriş tarihi geçmiş bir tarih olamaz.")
        self.assertEqual(self.hotel.get_reservation(self.rez.id), self.rez)


class UpdateKeepsPriceTests(HotelTestCase):
    """Güncellemede ücret yalnızca oda veya tarih değişirse yeniden hesaplanır."""

    def _update(self, rez, oda_no=None, gun_giris=10, gun_cikis=13, telefon=PHONE, ad="Ali", kisi=1) -> Reservation:
        """Rezervasyonu verilen alanlarla günceller (oda verilmezse mevcut oda kalır)."""
        return self.hotel.update_reservation(
            rez.id, ad, "Yılmaz", telefon, oda_no or rez.oda_no, day(gun_giris), day(gun_cikis), kisi
        )

    def test_guest_info_change_keeps_booked_price(self) -> None:
        """Oda fiyatı artsa da yalnızca telefon, ad veya kişi sayısı değişirse ücret korunur ve dosyaya yazılır."""
        rez = self._make_reservation(102, 10, 13)  # 3 x 1500 = 4500
        self.hotel.update_room(102, "çift", 2, 3000)
        guncel = self._update(rez, telefon="05339998877")
        self.assertEqual((guncel.toplam_ucret, guncel.indirim), (4500, 0.0))
        yuklenen = Hotel(data_dir=TMP_DIR).get_reservation(rez.id)
        self.assertEqual((yuklenen.telefon, yuklenen.toplam_ucret, yuklenen.indirim), ("05339998877", 4500, 0.0))
        guncel = self._update(rez, ad="Veli", kisi=2)
        self.assertEqual((guncel.ad, guncel.kisi_sayisi, guncel.toplam_ucret), ("Veli", 2, 4500))

    def test_date_change_uses_current_price(self) -> None:
        """Oda fiyatı değişmişken tarih değişirse ücret yeni fiyatla (4 x 3000) hesaplanır."""
        rez = self._make_reservation(102, 10, 13)
        self.hotel.update_room(102, "çift", 2, 3000)
        guncel = self._update(rez, gun_cikis=14)
        self.assertEqual((guncel.toplam_ucret, guncel.indirim), (12000, 0.0))

    def test_room_change_uses_new_room_price(self) -> None:
        """Oda değişirse ücret yeni odanın fiyatıyla (3 x 2500) hesaplanır."""
        rez = self._make_reservation(102, 10, 13)
        guncel = self._update(rez, oda_no=201)
        self.assertEqual((guncel.oda_no, guncel.toplam_ucret), (201, 7500))

    def test_phone_change_keeps_discount(self) -> None:
        """8 gecelik indirimli rezervasyonda oda fiyatı artsa da yalnızca telefon değişirse indirim korunur."""
        rez = self._make_reservation(101, 10, 18)  # 8000 - 800 = 7200
        self.hotel.update_room(101, "tek", 1, 2000)
        guncel = self._update(rez, gun_cikis=18, telefon="05339998877")
        self.assertEqual((guncel.indirim, guncel.toplam_ucret), (800, 7200))
        yuklenen = Hotel(data_dir=TMP_DIR).get_reservation(rez.id)
        self.assertEqual((yuklenen.indirim, yuklenen.toplam_ucret), (800, 7200))


class CancelRuleTests(HotelTestCase):
    """İptal kuralları: iptal edilmiş ve tamamlanmış rezervasyon iptal edilemez."""

    def test_completed_reservation_cannot_be_cancelled(self) -> None:
        """Çıkışı geçmişte olan rezervasyon iptal edilemez; kayıt, dosya ve gelir değişmez."""
        rez = self._add_raw_reservation(101, -5, -2)
        self.hotel._save_reservations(self.hotel.reservations)
        dosya_once = self.hotel.reservations_file.read_bytes()
        gelir_once = self.hotel.total_revenue()
        with self.assertRaises(ValidationError) as ctx:
            self.hotel.cancel_reservation(rez.id)
        self.assertEqual(str(ctx.exception), f"{rez.id} numaralı rezervasyon tamamlanmış; iptal edilemez.")
        self.assertEqual(self.hotel.get_reservation(rez.id).durum, STATUS_ACTIVE)
        self.assertEqual(self.hotel.total_revenue(), gelir_once)
        self.assertEqual(self.hotel.reservations_file.read_bytes(), dosya_once)

    def test_checkout_today_cannot_be_cancelled(self) -> None:
        """Çıkış günü bugün olan rezervasyon tamamlanmış sayılır ve iptal edilemez."""
        rez = self._add_raw_reservation(102, -2, 0)
        with self.assertRaises(ValidationError) as ctx:
            self.hotel.cancel_reservation(rez.id)
        self.assertEqual(str(ctx.exception), f"{rez.id} numaralı rezervasyon tamamlanmış; iptal edilemez.")
        self.assertEqual(self.hotel.reservation_status(self.hotel.get_reservation(rez.id)), STATUS_COMPLETED)

    def test_ongoing_stay_can_be_cancelled(self) -> None:
        """Devam eden konaklama (giriş geçmişte, çıkış gelecekte) aktif sayılır ve iptal edilebilir."""
        rez = self._add_raw_reservation(201, -1, 2)
        iptal = self.hotel.cancel_reservation(rez.id)
        self.assertEqual(iptal.durum, STATUS_CANCELLED)
        self.assertEqual(self.hotel.total_revenue(), 0.0)

    def test_future_reservation_can_be_cancelled(self) -> None:
        """Gelecekteki rezervasyon iptal edilebilir."""
        rez = self._make_reservation(101, 10, 12)
        self.assertEqual(self.hotel.cancel_reservation(rez.id).durum, STATUS_CANCELLED)

    def test_already_cancelled_cannot_be_cancelled_again(self) -> None:
        """İptal edilmiş rezervasyon tekrar iptal edilemez; tarihi geçmiş olsa da önce bu mesaj verilir."""
        rez = self._make_reservation(101, 10, 12)
        self.hotel.cancel_reservation(rez.id)
        eski_iptal = self._add_raw_reservation(102, -5, -2, durum=STATUS_CANCELLED)
        for kayit in (rez, eski_iptal):
            with self.subTest(rez_id=kayit.id):
                with self.assertRaises(ValidationError) as ctx:
                    self.hotel.cancel_reservation(kayit.id)
                self.assertEqual(str(ctx.exception), f"{kayit.id} numaralı rezervasyon zaten iptal edilmiş.")

    def test_cancelled_reservation_cannot_be_updated(self) -> None:
        """İptal edilmiş rezervasyon güncellenemez; kayıt değişmez."""
        rez = self._make_reservation(101, 10, 12)
        iptal = self.hotel.cancel_reservation(rez.id)
        with self.assertRaises(ValidationError) as ctx:
            self.hotel.update_reservation(rez.id, "Veli", "Yılmaz", PHONE, 101, day(10), day(12), 1)
        self.assertEqual(str(ctx.exception), "İptal edilmiş rezervasyon güncellenemez.")
        self.assertEqual(self.hotel.get_reservation(rez.id), iptal)


class RoomTests(HotelTestCase):
    """Oda ekleme ve silme kuralları."""

    def test_duplicate_room_number_rejected(self) -> None:
        """Aynı oda numarası ikinci kez eklenemez."""
        with self.assertRaises(ValidationError):
            self.hotel.add_room(101, "suit", 2, 5000)
        self.assertEqual(self.hotel.total_rooms(), 3)

    def test_room_with_active_reservation_cannot_be_deleted(self) -> None:
        """Aktif rezervasyonlu oda silinemez; iptalden sonra silinebilir."""
        rez = self._make_reservation(101, 10, 15)
        with self.assertRaises(ValidationError):
            self.hotel.delete_room(101)
        self.hotel.cancel_reservation(rez.id)
        deleted = self.hotel.delete_room(101)
        self.assertEqual(deleted.no, 101)  # Silinen oda döner (GUI başarıyı buradan anlar).
        self.assertEqual(self.hotel.total_rooms(), 2)

    def test_room_with_finished_stay_can_be_deleted(self) -> None:
        """Çıkışı bugün veya geçmişte olan rezervasyon odanın silinmesini engellemez."""
        self._add_raw_reservation(101, -3, 0)
        self._add_raw_reservation(102, -5, -2)
        self.hotel.delete_room(101)
        self.assertEqual(self.hotel.total_rooms(), 2)
        self.hotel.delete_room(102)
        self.assertEqual(self.hotel.total_rooms(), 1)

    def test_room_with_ongoing_stay_cannot_be_deleted(self) -> None:
        """Bugünü içeren (devam eden) konaklaması olan oda silinemez."""
        self._add_raw_reservation(101, -1, 2)
        with self.assertRaises(ValidationError):
            self.hotel.delete_room(101)
        self.assertEqual(self.hotel.total_rooms(), 3)

    def test_update_room_capacity_respects_future_reservations(self) -> None:
        """Geçmişte biten 2 kişilik rezervasyon kapasite düşürmeyi engellemez; gelecekteki engeller."""
        self._add_raw_reservation(102, -5, -2, kisi=2)
        self.hotel.update_room(102, "çift", 1, 1500)
        self.assertEqual(self.hotel.get_room(102).kapasite, 1)
        self.hotel.update_room(102, "çift", 2, 1500)
        self._add_raw_reservation(102, 5, 7, kisi=2)
        with self.assertRaises(ValidationError):
            self.hotel.update_room(102, "çift", 1, 1500)

    def test_add_room_accepts_raw_text(self) -> None:
        """GUI'den gelen ham metinler (oda no, kapasite, fiyat) kabul edilir."""
        oda = self.hotel.add_room("301", "SUIT", "2", "3000,5")
        self.assertEqual((oda.no, oda.tip, oda.kapasite, oda.gecelik_fiyat), (301, "suit", 2, 3000.5))


class OccupancyTests(HotelTestCase):
    """Doluluk hesapları."""

    def test_occupancy_rate_15_of_20(self) -> None:
        """20 odadan 15'i doluysa doluluk oranı %75 olur."""
        for no in range(301, 318):  # 17 oda daha: toplam 20
            self.hotel.add_room(no, "tek", 1, 1000)
        dolu_odalar = [101, 102, 201] + list(range(301, 313))  # 15 oda
        for no in dolu_odalar:
            self._make_reservation(no, 10, 15)
        tarih = day(12)
        self.assertEqual(self.hotel.total_rooms(), 20)
        self.assertEqual(self.hotel.occupancy_rate(tarih), 75.0)
        self.assertEqual(len(self.hotel.occupied_rooms_on(tarih)), 15)
        self.assertEqual(len(self.hotel.empty_rooms_on(tarih)), 5)

    def test_checkout_day_is_empty(self) -> None:
        """Çıkış günü oda dolu sayılmaz; veriler ham metin tarihle de sorgulanır."""
        self._make_reservation(101, 10, 15)
        self.assertAlmostEqual(self.hotel.occupancy_rate(date_to_str(day(14))), 100 / 3)
        self.assertEqual(self.hotel.occupancy_rate(date_to_str(day(15))), 0.0)


class ReservationTests(HotelTestCase):
    """Rezervasyon id, ücret, arama ve istatistik testleri."""

    def test_ids_are_unique_after_cancel(self) -> None:
        """İlk id 1'dir; iptalden sonra yeni id tekrar etmez (max+1)."""
        ilk = self._make_reservation(101, 10, 15)
        ikinci = self._make_reservation(102, 10, 15)
        self.hotel.cancel_reservation(ikinci.id)
        ucuncu = self._make_reservation(102, 20, 25)
        self.assertEqual((ilk.id, ikinci.id, ucuncu.id), (1, 2, 3))

    def test_nights_and_price_are_calculated(self) -> None:
        """Gece sayısı ve toplam ücret (gece * gecelik fiyat) hesaplanır."""
        self.assertEqual(self.hotel.calculate_nights(day(10), day(15)), 5)
        rez = self._make_reservation(102, 10, 13, kisi=2)
        self.assertEqual(rez.toplam_ucret, 3 * 1500)
        self.assertEqual(self.hotel.calculate_price(102, day(10), day(13)), 4500)

    def test_search_reservations(self) -> None:
        """Rezervasyon no, ad, telefon ve oda numarası ile arama yapılır."""
        rez = self._make_reservation(201, 10, 15)
        self._make_reservation(101, 10, 15)
        for sorgu in (str(rez.id), "ali yılmaz", "yılm", "0532 123", "201"):
            sonuc = self.hotel.search_reservations(sorgu)
            self.assertIn(rez, sonuc, f"Sorgu bulunamadı: {sorgu}")
        self.assertEqual(self.hotel.search_reservations("yok kimse"), [])

    def test_statistics_exclude_cancelled(self) -> None:
        """Toplam/aktif/iptal sayıları doğrudur; gelir iptalleri hariç tutar."""
        self._make_reservation(101, 10, 12)  # 2 gece * 1000
        iptal = self._make_reservation(102, 10, 12, kisi=2)  # 2 gece * 1500
        self._make_reservation(201, 10, 11)  # 1 gece * 2500
        self.hotel.cancel_reservation(iptal.id)
        self.assertEqual(self.hotel.count_reservations(), 3)
        self.assertEqual(self.hotel.count_reservations(STATUS_ACTIVE), 2)
        self.assertEqual(self.hotel.count_reservations(STATUS_CANCELLED), 1)
        self.assertEqual(self.hotel.total_revenue(), 2000 + 2500)


class CustomerCountTests(HotelTestCase):
    """Konaklayan müşteri sayısı (farklı telefon sayısı)."""

    def test_customer_count_counts_only_current_guests(self) -> None:
        """Sadece o tarihte konaklayan, iptal edilmemiş farklı müşteriler sayılır."""
        self._add_raw_reservation(101, -1, 2, telefon="05321234567")
        self._add_raw_reservation(102, 0, 3, telefon="05339876543")
        self._add_raw_reservation(201, 5, 7, telefon="05441112233")
        self._add_raw_reservation(
            201, -1, 2, telefon="05551112233", durum=STATUS_CANCELLED
        )
        self.assertEqual(self.hotel.customer_count(), 2)
        self.assertEqual(self.hotel.get_summary(date.today())["musteri_sayisi"], 2)
        self.assertEqual(self.hotel.customer_count(day(5)), 1)

    def test_same_phone_with_two_rooms_counts_once(self) -> None:
        """Aynı telefonla bugün iki oda tutan müşteri 1 sayılır."""
        self._add_raw_reservation(101, -1, 2)
        self._add_raw_reservation(102, 0, 3)
        self.assertEqual(self.hotel.customer_count(), 1)


class TotalCustomerCountTests(HotelTestCase):
    """Tüm zamanlarda rezervasyon oluşturmuş farklı müşteri sayısı."""

    def test_empty_hotel_has_no_customers(self) -> None:
        """Rezervasyon yoksa toplam müşteri 0'dır."""
        self.assertEqual(self.hotel.total_customer_count(), 0)

    def test_counts_all_phones_including_cancelled(self) -> None:
        """Geçmiş, gelecek ve iptal edilen rezervasyonlar sayılır; aynı telefon bir kez sayılır."""
        self._add_raw_reservation(101, -5, -2, telefon="05321234567")
        self._add_raw_reservation(102, 5, 7, telefon="05321234567")  # aynı müşteri, ikinci rezervasyon
        self._add_raw_reservation(201, 3, 4, telefon="05339876543", durum=STATUS_CANCELLED)
        self._add_raw_reservation(101, 10, 12, telefon="05441112233")
        self.assertEqual(self.hotel.total_customer_count(), 3)
        # Bugün kimse konaklamıyor: iki kart farklı şeyleri sayar.
        self.assertEqual(self.hotel.customer_count(), 0)

    def test_summary_has_total_customers(self) -> None:
        """get_summary hem bugünkü hem toplam müşteri sayısını içerir."""
        self._add_raw_reservation(101, -1, 2, telefon="05321234567")
        self._add_raw_reservation(102, 5, 7, telefon="05339876543")
        ozet = self.hotel.get_summary(date.today())
        self.assertEqual(ozet["musteri_sayisi"], 1)
        self.assertEqual(ozet["toplam_musteri"], 2)


class RoomDeletableTests(HotelTestCase):
    """Silme onayı sorulmadan önce yapılan check_room_deletable kontrolü."""

    def test_room_with_future_reservation_is_not_deletable(self) -> None:
        """Gelecek rezervasyonu olan oda için hata verilir; kontrol odayı silmez."""
        self._make_reservation(101, 10, 15)
        with self.assertRaises(ValidationError):
            self.hotel.check_room_deletable(101)
        self.assertEqual(self.hotel.total_rooms(), 3)

    def test_room_with_ongoing_stay_is_not_deletable(self) -> None:
        """Bugünü içeren konaklaması olan oda için hata verilir."""
        self._add_raw_reservation(102, -1, 2)
        with self.assertRaises(ValidationError):
            self.hotel.check_room_deletable(102)

    def test_room_with_finished_stay_is_deletable(self) -> None:
        """Bitmiş rezervasyon engel değildir; kontrol odayı döner ama silmez, silme ayrıca yapılır."""
        self._add_raw_reservation(101, -3, 0)
        self.assertEqual(self.hotel.check_room_deletable("101").no, 101)
        self.assertEqual(self.hotel.total_rooms(), 3)
        self.assertEqual(self.hotel.delete_room(101).no, 101)
        self.assertEqual(self.hotel.total_rooms(), 2)

    def test_missing_room_is_rejected(self) -> None:
        """Olmayan oda veya geçersiz numara için hata verilir."""
        for no in (999, "abc", ""):
            with self.assertRaises(ValidationError):
                self.hotel.check_room_deletable(no)

    def test_delete_room_still_refuses_unfinished(self) -> None:
        """delete_room aynı kuralı uygular: devam eden/gelecek rezervasyonlu oda silinmez."""
        self._make_reservation(201, 3, 5)
        with self.assertRaises(ValidationError):
            self.hotel.delete_room(201)
        self.assertEqual(self.hotel.total_rooms(), 3)


class SearchTests(HotelTestCase):
    """Rezervasyon/müşteri araması: kısa sayılar ve Türkçe karakter toleransı."""

    def setUp(self) -> None:
        """Telefonlarında 1 geçen iki rezervasyon ekler (id 1 -> oda 201, id 2 -> oda 101)."""
        super().setUp()
        self.yilmaz = self.hotel.create_reservation("Ali", "Yılmaz", "05321234567", 201, day(10), day(12), 1)
        self.sahin = self.hotel.create_reservation("Ayşe", "Şahin", "05331112299", 101, day(10), day(12), 1)

    def test_single_digit_matches_only_id_and_room(self) -> None:
        """'1' telefonda alt metin olarak aranmaz; yalnızca 1 numaralı rezervasyon (ve oda) eşleşir."""
        self.assertEqual(self.hotel.search_reservations("1"), [self.yilmaz])
        self.assertEqual(self.hotel.search_reservations("2"), [self.sahin])

    def test_two_digits_do_not_search_phone(self) -> None:
        """İki rakamlı sorgu telefonda aranmaz; id/oda no ile tam eşleşme yoksa sonuç boştur."""
        self.assertEqual(self.hotel.search_reservations("12"), [])
        self.assertEqual(self.hotel.search_reservations("20"), [])  # oda 201 tam eşleşmez

    def test_room_number_exact_match(self) -> None:
        """Oda numarası tam eşleşir."""
        self.assertEqual(self.hotel.search_reservations("201"), [self.yilmaz])
        self.assertEqual(self.hotel.search_reservations("101"), [self.sahin])

    def test_three_or_more_digits_search_phone(self) -> None:
        """En az 3 rakamlı sorgu telefonun bir parçası olarak aranır; boşluklar yok sayılır."""
        self.assertEqual(self.hotel.search_reservations("0532"), [self.yilmaz])
        self.assertEqual(self.hotel.search_reservations("299"), [self.sahin])
        self.assertEqual(self.hotel.search_reservations("053"), [self.yilmaz, self.sahin])
        self.assertEqual(self.hotel.search_reservations("0533 111"), [self.sahin])

    def test_turkish_letters_are_tolerated(self) -> None:
        """'yilmaz' -> Yılmaz, 'sahin'/'SAHİN'/'SAHIN' -> Şahin; Türkçe yazım da çalışmaya devam eder."""
        for sorgu in ("yilmaz", "YILMAZ", "Yılmaz", "ali yilmaz"):
            self.assertEqual(self.hotel.search_reservations(sorgu), [self.yilmaz], sorgu)
        for sorgu in ("sahin", "SAHİN", "SAHIN", "Şahin", "ŞAHİN", "ayse"):
            self.assertEqual(self.hotel.search_reservations(sorgu), [self.sahin], sorgu)


class DerivedStatusTests(HotelTestCase):
    """Aktif / tamamlandı / iptal durumunun tarihten türetilmesini test eder."""

    def setUp(self) -> None:
        """Beş farklı durumda birer rezervasyon ekler."""
        super().setUp()
        self.gecmis = self._add_raw_reservation(101, -5, -2)
        self.bugun_cikis = self._add_raw_reservation(102, -2, 0)
        self.devam = self._add_raw_reservation(201, -1, 2)
        self.gelecek = self._add_raw_reservation(101, 5, 7)
        self.iptal = self._add_raw_reservation(102, 3, 4, durum=STATUS_CANCELLED)

    def test_counts_by_derived_status(self) -> None:
        """Aktif = devam eden + gelecek; tamamlanan ve iptal ayrı sayılır."""
        self.assertEqual(self.hotel.count_reservations(STATUS_ACTIVE), 2)
        self.assertEqual(self.hotel.count_reservations(STATUS_COMPLETED), 2)
        self.assertEqual(self.hotel.count_reservations(STATUS_CANCELLED), 1)
        self.assertEqual(self.hotel.count_reservations(), 5)

    def test_summary_total_is_sum_of_statuses(self) -> None:
        """Özette toplam = aktif + tamamlanan + iptal."""
        ozet = self.hotel.get_summary(date.today())
        self.assertEqual(ozet["aktif_rezervasyon"], 2)
        self.assertEqual(ozet["tamamlanan_rezervasyon"], 2)
        self.assertEqual(
            ozet["toplam_rezervasyon"],
            ozet["aktif_rezervasyon"] + ozet["tamamlanan_rezervasyon"] + ozet["iptal_rezervasyon"],
        )

    def test_reservation_status_and_details(self) -> None:
        """reservation_status ve reservation_details türetilmiş durumu döner; JSON alanı değişmez."""
        beklenen = [
            (self.gecmis, STATUS_COMPLETED),
            (self.bugun_cikis, STATUS_COMPLETED),
            (self.devam, STATUS_ACTIVE),
            (self.gelecek, STATUS_ACTIVE),
            (self.iptal, STATUS_CANCELLED),
        ]
        for rez, durum in beklenen:
            self.assertEqual(self.hotel.reservation_status(rez), durum)
            self.assertEqual(self.hotel.reservation_details(rez.id)["durum"], durum)
        self.assertEqual(self.gecmis.durum, STATUS_ACTIVE)

    def test_active_definition_matches_delete_rule(self) -> None:
        """Devam eden kaydın odası silinemez; yalnızca tamamlanmış kaydı olan oda silinebilir."""
        with self.assertRaises(ValidationError):
            self.hotel.delete_room(201)
        self.hotel.cancel_reservation(self.gelecek.id)
        self.assertEqual(self.hotel._unfinished_room_reservations(101), [])
        self.hotel.delete_room(101)


class ValidationTests(HotelTestCase):
    """Hatalı girişlerde ValidationError fırlatılır."""

    def test_invalid_dates(self) -> None:
        """Hatalı tarih metinleri reddedilir."""
        for metin in ("32.13.2026", "abc", ""):
            with self.assertRaises(ValidationError):
                validators.parse_date(metin)
            with self.assertRaises(ValidationError):
                self.hotel.create_reservation(
                    "Ali", "Yılmaz", PHONE, 101, metin, day(15), 1
                )

    def test_checkout_not_after_checkin(self) -> None:
        """Çıkış tarihi girişten sonra olmalıdır (eşit de olamaz)."""
        for cikis in (10, 9):
            with self.assertRaises(ValidationError):
                self._make_reservation(101, 10, cikis)

    def test_past_date_rejected(self) -> None:
        """Geçmiş giriş tarihi reddedilir."""
        with self.assertRaises(ValidationError):
            self._make_reservation(101, -3, 2)

    def test_invalid_guest_count(self) -> None:
        """Kişi sayısı pozitif tam sayı olmalıdır."""
        for kisi in ("abc", "0", "-1", "2.5"):
            with self.assertRaises(ValidationError):
                validators.parse_positive_int(kisi, "Kişi sayısı")
            with self.assertRaises(ValidationError):
                self._make_reservation(201, 10, 15, kisi=kisi)

    def test_empty_numeric_fields_say_cannot_be_empty(self) -> None:
        """Boş veya boşluk metin 'boş bırakılamaz' mesajı verir; diğer hatalı değerler eski mesajı korur."""
        for bos in ("", "   "):
            with self.assertRaises(ValidationError) as ctx:
                validators.parse_positive_int(bos, "Kişi sayısı")
            self.assertEqual(str(ctx.exception), "Kişi sayısı boş bırakılamaz.")
            with self.assertRaises(ValidationError) as ctx:
                validators.parse_positive_float(bos, "Gecelik fiyat")
            self.assertEqual(str(ctx.exception), "Gecelik fiyat boş bırakılamaz.")
        with self.assertRaises(ValidationError) as ctx:
            validators.parse_positive_int("abc", "Kişi sayısı")
        self.assertEqual(str(ctx.exception), "Kişi sayısı pozitif bir tam sayı olmalıdır.")
        with self.assertRaises(ValidationError) as ctx:
            validators.parse_positive_float("-1", "Gecelik fiyat")
        self.assertEqual(str(ctx.exception), "Gecelik fiyat pozitif bir sayı olmalıdır.")
        self.assertEqual(validators.parse_positive_int(" 3 ", "Kişi sayısı"), 3)
        self.assertEqual(validators.parse_positive_float("1,5", "Gecelik fiyat"), 1.5)

    def test_empty_fields_through_hotel(self) -> None:
        """Hotel metotları boş alanlarda doğru 'boş bırakılamaz' mesajını verir."""
        cagrilar = (
            (lambda: self.hotel.find_available_rooms(day(1), day(2), ""), "Kişi sayısı boş bırakılamaz."),
            (lambda: self.hotel.reservation_details(""), "Rezervasyon numarası boş bırakılamaz."),
            (lambda: self.hotel.add_room("", "tek", "1", "100"), "Oda numarası boş bırakılamaz."),
            (lambda: self.hotel.add_room("9", "tek", "", "100"), "Kapasite boş bırakılamaz."),
            (lambda: self.hotel.add_room("9", "tek", "1", ""), "Gecelik fiyat boş bırakılamaz."),
        )
        for cagri, mesaj in cagrilar:
            with self.subTest(mesaj=mesaj):
                with self.assertRaises(ValidationError) as ctx:
                    cagri()
                self.assertEqual(str(ctx.exception), mesaj)
        self.assertEqual(self.hotel.total_rooms(), 3)
        self.assertEqual(len(self.hotel.rooms_for_guests("")), 3)

    def test_non_positive_capacity_and_price_rejected(self) -> None:
        """Sıfır/negatif kapasite ve fiyat add_room ve update_room'da reddedilir; odalar değişmez."""
        onceki = [room.to_dict() for room in self.hotel.rooms]
        for kapasite, fiyat in ((0, 100), (-1, 100), (1, 0), (1, -5)):
            with self.subTest(kapasite=kapasite, fiyat=fiyat):
                with self.assertRaises(ValidationError):
                    self.hotel.add_room(9, "tek", kapasite, fiyat)
                with self.assertRaises(ValidationError):
                    self.hotel.update_room(101, "tek", kapasite, fiyat)
        self.assertEqual([room.to_dict() for room in self.hotel.rooms], onceki)

    def test_invalid_phone(self) -> None:
        """Hatalı telefon numaraları reddedilir."""
        gecersizler = (
            "123", "abcdefghijk", "053212345678901", "", "0532 123 45 67",
            "5321234567", "+905321234567", "0532123456a", "053212345678",
        )
        for telefon in gecersizler:
            with self.assertRaises(ValidationError):
                validators.validate_phone(telefon)
            with self.assertRaises(ValidationError):
                self.hotel.create_reservation(
                    "Ali", "Yılmaz", telefon, 101, day(10), day(15), 1
                )

    def test_valid_phone(self) -> None:
        """11 haneli ve 0 ile başlayan telefonlar kabul edilir, aynen döner."""
        for telefon in ("05321234567", "02121234567"):
            self.assertEqual(validators.validate_phone(telefon), telefon)

    def test_empty_name_rejected(self) -> None:
        """Boş veya sadece boşluk olan ad reddedilir."""
        for ad in ("", "   "):
            with self.assertRaises(ValidationError):
                self.hotel.create_reservation(
                    ad, "Yılmaz", PHONE, 101, day(10), day(15), 1
                )

    def test_unknown_room_rejected(self) -> None:
        """Olmayan odaya rezervasyon yapılamaz."""
        with self.assertRaises(ValidationError):
            self._make_reservation(999, 10, 15)

    def test_raw_text_dates_are_accepted(self) -> None:
        """GUI'den gelen ham 'GG.AA.YYYY' metinleri kabul edilir."""
        rez = self.hotel.create_reservation(
            "Ali", "Yılmaz", PHONE, "101", date_to_str(day(10)), date_to_str(day(12)), "1"
        )
        self.assertEqual((rez.giris, rez.cikis, rez.oda_no), (day(10), day(12), 101))


class StorageTests(HotelTestCase):
    """Dosyadan okuma/yazma ve kalıcılık."""

    def test_missing_file_does_not_crash(self) -> None:
        """Eksik dosyada boş liste ve hata mesajı döner."""
        yok = TMP_DIR / "yok.json"
        for yukle in (storage.load_rooms, storage.load_reservations):
            liste, mesaj = yukle(yok)
            self.assertEqual(liste, [])
            self.assertIsNotNone(mesaj)

    def test_corrupt_json_does_not_crash(self) -> None:
        """Bozuk JSON'da çökmez; Hotel boş açılır ve load_errors dolar."""
        (TMP_DIR / "rooms.json").write_text("{bozuk", encoding="utf-8")
        (TMP_DIR / "reservations.json").write_text("{bozuk", encoding="utf-8")
        for yukle, dosya in (
            (storage.load_rooms, "rooms.json"),
            (storage.load_reservations, "reservations.json"),
        ):
            liste, mesaj = yukle(TMP_DIR / dosya)
            self.assertEqual(liste, [])
            self.assertIsNotNone(mesaj)
        yeni = Hotel(data_dir=TMP_DIR)
        self.assertEqual((yeni.rooms, yeni.reservations), ([], []))
        self.assertEqual(len(yeni.load_errors), 2)

    def test_corrupt_room_record_is_skipped(self) -> None:
        """rooms.json'da sağlam kayıt yüklenir, bozuk kayıtlar atlanır ve sayısı mesajda yazar."""
        (TMP_DIR / "rooms.json").write_text(
            json.dumps([{"no": 1, "tip": "tek", "kapasite": 1, "gecelik_fiyat": 100}, {"no": "x"}, 5]),
            encoding="utf-8",
        )
        odalar, mesaj = storage.load_rooms(TMP_DIR / "rooms.json")
        self.assertEqual([oda.no for oda in odalar], [1])
        self.assertEqual(
            mesaj, "rooms.json dosyasındaki 2 kayıt bozuk olduğu için atlandı (eksik veya hatalı alan)."
        )
        self.assertEqual(Hotel(data_dir=TMP_DIR).total_rooms(), 1)

    def test_corrupt_reservation_record_is_skipped(self) -> None:
        """reservations.json'da sağlam kayıt yüklenir, bozuk kayıt atlanır."""
        self._make_reservation(101, 10, 12)
        dosya = TMP_DIR / "reservations.json"
        veri = json.loads(dosya.read_text(encoding="utf-8"))
        dosya.write_text(json.dumps(veri + [{"id": 9}]), encoding="utf-8")
        rezler, mesaj = storage.load_reservations(dosya)
        self.assertEqual(len(rezler), 1)
        self.assertEqual(
            mesaj, "reservations.json dosyasındaki 1 kayıt bozuk olduğu için atlandı (eksik veya hatalı alan)."
        )

    def test_reservations_persist_across_hotels(self) -> None:
        """Aynı klasörle açılan yeni Hotel kayıtlı rezervasyon ve odaları yükler."""
        rez = self._make_reservation(102, 10, 15, kisi=2)
        yeni = Hotel(data_dir=TMP_DIR)
        self.assertEqual(yeni.load_errors, [])
        self.assertEqual(yeni.get_reservation(rez.id), rez)
        self.assertEqual(yeni.total_rooms(), 3)

    def test_saved_file_is_valid_json(self) -> None:
        """Kaydedilen oda dosyası geçerli JSON'dur ve oda sayısı kadar kayıt içerir."""
        veri = json.loads((TMP_DIR / "rooms.json").read_text(encoding="utf-8"))
        self.assertEqual([Room.from_dict(d) for d in veri], self.hotel.rooms)


class PreviewAndDetailsTests(HotelTestCase):
    """Önizleme, rezervasyon detayı ve oda listesi."""

    def _preview(self, oda_no=102, gun_giris=10, gun_cikis=13, kisi=2) -> dict:
        """Geçerli bir önizleme özeti üretir."""
        return self.hotel.preview_reservation(
            "Ali", "Yılmaz", PHONE, oda_no, day(gun_giris), day(gun_cikis), kisi
        )

    def test_preview_returns_summary_without_saving(self) -> None:
        """Önizleme doğru özeti döner; rezervasyon eklemez ve dosya oluşturmaz."""
        self.assertFalse((TMP_DIR / "reservations.json").exists())
        ozet = self._preview()
        self.assertEqual(ozet["oda_no"], 102)
        self.assertEqual(ozet["oda_tipi"], "çift")
        self.assertEqual(ozet["giris"], date_to_str(day(10)))
        self.assertEqual(ozet["cikis"], date_to_str(day(13)))
        self.assertEqual(ozet["gece"], 3)
        self.assertEqual(ozet["gecelik_fiyat"], 1500)
        self.assertEqual(ozet["toplam_ucret"], 4500)
        self.assertEqual(ozet["kisi_sayisi"], 2)
        self.assertEqual(self.hotel.reservations, [])
        self.assertFalse((TMP_DIR / "reservations.json").exists())

    def test_preview_accepts_raw_text_input(self) -> None:
        """Önizleme formdan gelen ham metinleri (\"102\", \"2\", GG.AA.YYYY) kabul eder."""
        ozet = self.hotel.preview_reservation(
            "Ali", "Yılmaz", PHONE, "102", date_to_str(day(10)), date_to_str(day(12)), "2"
        )
        self.assertEqual((ozet["oda_no"], ozet["kisi_sayisi"], ozet["gece"]), (102, 2, 2))

    def test_preview_invalid_input_raises(self) -> None:
        """Kapasite aşımı ve çakışan tarihte hata verir; rezervasyon sayısı değişmez."""
        with self.assertRaises(ValidationError):
            self._preview(oda_no=101, kisi=2)
        self._make_reservation(102, 10, 15, kisi=2)
        with self.assertRaises(ValidationError):
            self._preview(oda_no=102, gun_giris=12, gun_cikis=17)
        self.assertEqual(len(self.hotel.reservations), 1)

    def test_reservation_details(self) -> None:
        """Detay gece, gecelik fiyat, oda tipi ve durumu içerir; iptal sonrası durum değişir."""
        rez = self._make_reservation(201, 10, 12, kisi=3)
        ozet = self.hotel.reservation_details(rez.id)
        self.assertEqual(ozet["gece"], 2)
        self.assertEqual(ozet["gecelik_fiyat"], 2500)
        self.assertEqual(ozet["oda_tipi"], "aile")
        self.assertEqual(ozet["durum"], STATUS_ACTIVE)
        self.hotel.cancel_reservation(rez.id)
        self.assertEqual(self.hotel.reservation_details(rez.id)["durum"], STATUS_CANCELLED)

    def test_reservation_details_unknown_id_raises(self) -> None:
        """Olmayan rezervasyon numarası hata verir."""
        with self.assertRaises(ValidationError):
            self.hotel.reservation_details(99)

    def test_nightly_price_stays_as_booked(self) -> None:
        """Oda fiyatı sonradan değişse de detaydaki gecelik fiyat rezervasyon anındaki kalır."""
        rez = self._make_reservation(102, 10, 12, kisi=2)
        self.hotel.update_room(102, "çift", 2, 3000)
        ozet = self.hotel.reservation_details(rez.id)
        self.assertEqual(ozet["gecelik_fiyat"], 1500)
        self.assertEqual(ozet["toplam_ucret"], 3000)

    def test_get_rooms_sorted_and_copy(self) -> None:
        """Odalar numara sırasıyla döner; dönen listeyi değiştirmek otelin listesini etkilemez."""
        odalar = self.hotel.get_rooms()
        self.assertEqual([room.no for room in odalar], [101, 102, 201])
        odalar.clear()
        self.assertEqual(self.hotel.total_rooms(), 3)


class RoomsForGuestsTests(HotelTestCase):
    def _numbers(self, kisi) -> list[int]:
        return [room.no for room in self.hotel.rooms_for_guests(kisi)]

    def test_capacity_filter(self) -> None:
        """Kapasitesi yeten odalar numara sırasıyla döner."""
        self.assertEqual(self._numbers(2), [102, 201])
        self.assertEqual(self._numbers(1), [101, 102, 201])
        self.assertEqual(self._numbers(5), [])

    def test_text_input(self) -> None:
        """Metin olarak girilen kişi sayısı (boşluklu da) sayı gibi çalışır."""
        self.assertEqual(self._numbers("2"), [102, 201])
        self.assertEqual(self._numbers(" 2 "), [102, 201])

    def test_invalid_input_returns_all_rooms(self) -> None:
        """Boş veya geçersiz girdide hata fırlatılmaz, tüm odalar döner."""
        for kisi in ("", "abc", "0", "-1", None, "2.5"):
            with self.subTest(kisi=kisi):
                self.assertEqual(self._numbers(kisi), [101, 102, 201])

    def test_returned_list_is_a_copy(self) -> None:
        """Dönen liste değiştirilirse otelin odaları bozulmaz."""
        self.hotel.rooms_for_guests(1).clear()
        self.hotel.rooms_for_guests("abc").clear()
        self.assertEqual(self.hotel.total_rooms(), 3)


class AdminTests(HotelTestCase):
    """Yönetici bilgisi okuma/yazma, şifre hash'i ve giriş kontrolü."""

    ADMIN_FILE = TMP_DIR / "admin.json"

    def _write_admin(self, icerik: str | None = None) -> None:
        """Geçici klasöre admin.json yazar; içerik verilmezse admin/admin123 hash'lenerek yazılır."""
        if icerik is None:
            hotel.write_admin("admin", "admin123", self.ADMIN_FILE)
        else:
            self.ADMIN_FILE.write_text(icerik, encoding="utf-8")

    def test_load_admin_success(self) -> None:
        """Geçerli dosyada kullanıcı adı, tuz ve hash döner, hata mesajı None olur."""
        self._write_admin()
        admin, mesaj = storage.load_admin(self.ADMIN_FILE)
        self.assertIsNone(mesaj)
        self.assertEqual(set(admin), {"kullanici_adi", "tuz", "sifre_hash"})
        self.assertEqual(admin["kullanici_adi"], "admin")
        self.assertTrue(hotel.verify_password("admin123", admin["tuz"], admin["sifre_hash"]))
        self.assertFalse(hotel.verify_password("yanlis", admin["tuz"], admin["sifre_hash"]))

    def test_load_admin_missing_file(self) -> None:
        """Dosya yoksa (None, mesaj) döner."""
        admin, mesaj = storage.load_admin(self.ADMIN_FILE)
        self.assertIsNone(admin)
        self.assertEqual(mesaj, "admin.json dosyası bulunamadı.")

    def test_load_admin_bad_files(self) -> None:
        """Bozuk JSON, sözlük olmayan kök, eksik, metin olmayan veya hex olmayan alan çökmeden hata verir."""
        for icerik in ("{bozuk", "[]", '{"kullanici_adi": "admin"}',
                       '{"tuz": "ab", "sifre_hash": "cd"}',
                       '{"kullanici_adi": "admin", "tuz": "ab"}',
                       '{"kullanici_adi": "admin", "tuz": 12, "sifre_hash": "cd"}',
                       '{"kullanici_adi": "admin", "tuz": "xyz", "sifre_hash": "cd"}',
                       '{"kullanici_adi": "admin", "tuz": "ab", "sifre_hash": ""}'):
            with self.subTest(icerik=icerik):
                self._write_admin(icerik)
                admin, mesaj = storage.load_admin(self.ADMIN_FILE)
                self.assertIsNone(admin)
                self.assertIsNotNone(mesaj)
                with self.assertRaises(ValidationError) as ctx:
                    self.hotel.check_admin("admin", "admin123")
                self.assertTrue(str(ctx.exception).startswith("Yönetici bilgileri okunamadı: "))

    def test_old_plain_text_format_rejected(self) -> None:
        """Düz metin şifreli eski format kabul edilmez; anlaşılır mesaj verilir, dosya değiştirilmez."""
        eski = '{"kullanici_adi": "admin", "sifre": "admin123"}'
        self._write_admin(eski)
        with self.assertRaises(ValidationError) as ctx:
            self.hotel.check_admin("admin", "admin123")
        self.assertEqual(
            str(ctx.exception),
            "Yönetici bilgileri okunamadı: admin.json eski formatta (düz metin şifre); "
            "şifreyi hash'leyerek yeniden oluşturun (README'ye bakın).",
        )
        self.assertEqual(self.ADMIN_FILE.read_text(encoding="utf-8"), eski)
        # Hash'in yanında düz şifre de duruyorsa yine reddedilir.
        self._write_admin('{"kullanici_adi": "admin", "tuz": "ab", "sifre_hash": "cd", "sifre": "admin123"}')
        admin, mesaj = storage.load_admin(self.ADMIN_FILE)
        self.assertIsNone(admin)
        self.assertIn("eski formatta", mesaj)

    def test_written_file_has_no_plain_password(self) -> None:
        """Yazılan dosyada düz şifre ve 'sifre' anahtarı bulunmaz."""
        self._write_admin()
        metin = self.ADMIN_FILE.read_text(encoding="utf-8")
        self.assertNotIn("admin123", metin)
        self.assertEqual(set(json.loads(metin)), {"kullanici_adi", "tuz", "sifre_hash"})

    def test_same_password_gets_different_salt_and_hash(self) -> None:
        """Aynı şifre iki kez yazılınca tuz ve hash farklı olur; ikisi de doğrulanır."""
        kayitlar = []
        for _ in range(2):
            self._write_admin()
            kayitlar.append(json.loads(self.ADMIN_FILE.read_text(encoding="utf-8")))
            self.assertTrue(self.hotel.check_admin("admin", "admin123"))
        self.assertNotEqual(kayitlar[0]["tuz"], kayitlar[1]["tuz"])
        self.assertNotEqual(kayitlar[0]["sifre_hash"], kayitlar[1]["sifre_hash"])

    def test_write_admin_rejects_empty(self) -> None:
        """Boş veya yalnızca boşluk olan kullanıcı adı/şifre reddedilir; dosya yazılmaz."""
        for kullanici, sifre in (("", "x"), ("   ", "x"), ("admin", ""), ("admin", "   "), (None, None)):
            with self.subTest(kullanici=kullanici, sifre=sifre):
                with self.assertRaises(ValidationError):
                    hotel.write_admin(kullanici, sifre, self.ADMIN_FILE)
                self.assertFalse(self.ADMIN_FILE.exists())

    def test_write_admin_write_error(self) -> None:
        """Dosya yazılamazsa (yol bir klasör) StorageError fırlar."""
        with self.assertRaises(storage.StorageError) as ctx:
            hotel.write_admin("admin", "admin123", TMP_DIR)
        self.assertIn("kaydedilemedi", str(ctx.exception))

    def test_check_admin_correct(self) -> None:
        """Doğru bilgilerde True döner; kullanıcı adındaki boşluk yok sayılır."""
        self._write_admin()
        self.assertTrue(self.hotel.check_admin("admin", "admin123"))
        self.assertTrue(self.hotel.check_admin("  admin ", "admin123"))

    def test_check_admin_wrong_credentials_same_message(self) -> None:
        """Yanlış kullanıcı ve yanlış şifre aynı mesajı verir; şifre boşluğu önemlidir."""
        self._write_admin()
        mesajlar = []
        for kullanici, sifre in (("baska", "admin123"), ("admin", "yanlis"), ("admin", "admin123 ")):
            with self.assertRaises(ValidationError) as ctx:
                self.hotel.check_admin(kullanici, sifre)
            mesajlar.append(str(ctx.exception))
        self.assertEqual(set(mesajlar), {"Kullanıcı adı veya şifre hatalı."})

    def test_check_admin_empty_fields(self) -> None:
        """Boş, boşluk veya None alanlar hata verir."""
        self._write_admin()
        for kullanici, sifre in (("", "admin123"), ("admin", ""), ("   ", "x"), (None, None)):
            with self.subTest(kullanici=kullanici, sifre=sifre):
                with self.assertRaises(ValidationError) as ctx:
                    self.hotel.check_admin(kullanici, sifre)
                self.assertEqual(str(ctx.exception), "Kullanıcı adı ve şifre boş bırakılamaz.")

    def test_check_admin_missing_file_raises(self) -> None:
        """admin.json yoksa giriş reddedilir; Hotel açılışında hata uyarısı çıkmaz."""
        self.assertFalse(any("admin" in hata for hata in self.hotel.load_errors))
        with self.assertRaises(ValidationError) as ctx:
            self.hotel.check_admin("admin", "admin123")
        self.assertTrue(str(ctx.exception).startswith("Yönetici bilgileri okunamadı: "))

    def test_repo_admin_file_is_hashed_and_valid(self) -> None:
        """Depodaki data/admin.json yalnızca okunur: hash'li formattadır ve admin/admin123 doğrulanır."""
        gercek = Path(hotel.__file__).parent / "data" / "admin.json"
        self.assertNotIn("admin123", gercek.read_text(encoding="utf-8"))
        admin, mesaj = storage.load_admin(gercek)
        self.assertIsNone(mesaj)
        self.assertEqual(admin["kullanici_adi"], "admin")
        self.assertTrue(hotel.verify_password("admin123", admin["tuz"], admin["sifre_hash"]))


class RoomTypeStatsTests(HotelTestCase):
    """Oda tipine göre en popüler tip ve gelir istatistikleri."""

    def test_no_reservations(self) -> None:
        """Rezervasyon yoksa en popüler tip None, gelirler 0.0 olur."""
        self.assertIsNone(self.hotel.most_popular_room_type())
        self.assertEqual(
            self.hotel.revenue_by_room_type(), {"tek": 0.0, "çift": 0.0, "aile": 0.0, "suit": 0.0}
        )

    def test_most_popular_ignores_cancelled(self) -> None:
        """İptal edilmiş rezervasyonlar sayılmaz."""
        self._make_reservation(101, 10, 12)
        for gun in (20, 30):
            self.hotel.cancel_reservation(self._make_reservation(102, gun, gun + 2).id)
        self.assertEqual(self.hotel.most_popular_room_type(), "tek")

    def test_most_popular_tie_uses_room_types_order(self) -> None:
        """Eşitlikte ROOM_TYPES sırasında önce gelen tip seçilir."""
        self._make_reservation(201, 10, 12)
        self._make_reservation(102, 10, 12)
        self.assertEqual(self.hotel.most_popular_room_type(), "çift")

    def test_most_popular_ignores_deleted_room(self) -> None:
        """Odası silinmiş rezervasyon sayılmaz."""
        self._add_raw_reservation(101, -5, -3)
        self._add_raw_reservation(101, -3, -1)
        self._make_reservation(201, 10, 12)
        self.hotel.delete_room(101)
        self.assertEqual(self.hotel.most_popular_room_type(), "aile")

    def test_most_popular_only_deleted_rooms_is_none(self) -> None:
        """Yalnızca silinmiş odalara ait rezervasyon varsa None döner."""
        self._add_raw_reservation(101, -5, -3)
        self.hotel.delete_room(101)
        self.assertIsNone(self.hotel.most_popular_room_type())

    def test_revenue_has_all_types_and_excludes_cancelled(self) -> None:
        """Tüm tipler sırayla bulunur; iptaller hariç tutulur."""
        self._make_reservation(101, 10, 12)  # 2 x 1000
        self._make_reservation(102, 10, 11)  # 1 x 1500
        iptal = self._make_reservation(201, 10, 11)
        self.hotel.cancel_reservation(iptal.id)
        gelir = self.hotel.revenue_by_room_type()
        self.assertEqual(list(gelir), ["tek", "çift", "aile", "suit"])
        self.assertEqual(gelir, {"tek": 2000.0, "çift": 1500.0, "aile": 0.0, "suit": 0.0})

    def test_revenue_deleted_room_goes_to_dash_key(self) -> None:
        """Odası silinmiş rezervasyonun geliri "-" altında toplanır; toplam total_revenue ile aynıdır."""
        self._add_raw_reservation(101, -5, -3)  # toplam_ucret 1000
        self._make_reservation(102, 10, 12)  # 3000
        self.hotel.delete_room(101)
        gelir = self.hotel.revenue_by_room_type()
        self.assertEqual(gelir["-"], 1000.0)
        self.assertEqual(gelir["çift"], 3000.0)
        self.assertEqual(sum(gelir.values()), self.hotel.total_revenue())

    def test_revenue_has_no_dash_key_without_deleted_rooms(self) -> None:
        """Silinmiş oda yoksa "-" anahtarı eklenmez ve toplam total_revenue ile aynıdır."""
        self._make_reservation(201, 10, 12)
        gelir = self.hotel.revenue_by_room_type()
        self.assertNotIn("-", gelir)
        self.assertEqual(sum(gelir.values()), self.hotel.total_revenue())


class DiscountTests(HotelTestCase):
    """7 ve üzeri gecelik konaklamada %10 indirim."""

    def test_constants(self) -> None:
        """İndirim kuralı sabitlerden okunur: en az 7 gece, %10."""
        self.assertEqual((DISCOUNT_MIN_NIGHTS, DISCOUNT_RATE), (7, 0.10))

    def test_calculate_discount(self) -> None:
        """6 gecede indirim yok, 7 ve üzerinde ara toplamın %10'u."""
        self.assertEqual(self.hotel.calculate_discount(6000, 6), 0.0)
        self.assertEqual(self.hotel.calculate_discount(7000, 7), 700)
        self.assertEqual(self.hotel.calculate_discount(10000, 10), 1000)

    def test_six_nights_no_discount(self) -> None:
        """6 gece: indirim 0, toplam = gecelik x gece."""
        fiyat = self.hotel.price_breakdown(101, day(10), day(16))
        self.assertEqual(
            fiyat,
            {"gece": 6, "gecelik_fiyat": 1000, "ara_toplam": 6000, "indirim": 0.0, "toplam_ucret": 6000},
        )
        self.assertEqual(self.hotel.calculate_price(101, day(10), day(16)), 6000)

    def test_exactly_seven_nights_discount(self) -> None:
        """Tam 7 gece (sınır): ara toplam 7000, indirim 700, toplam 6300."""
        fiyat = self.hotel.price_breakdown("101", date_to_str(day(10)), date_to_str(day(17)))
        self.assertEqual(
            fiyat,
            {"gece": 7, "gecelik_fiyat": 1000, "ara_toplam": 7000, "indirim": 700, "toplam_ucret": 6300},
        )
        self.assertEqual(self.hotel.calculate_price(101, day(10), day(17)), 6300)

    def test_price_breakdown_invalid_input_raises(self) -> None:
        """Olmayan oda veya hatalı tarih aralığı ValidationError verir."""
        with self.assertRaises(ValidationError):
            self.hotel.price_breakdown(999, day(10), day(17))
        with self.assertRaises(ValidationError):
            self.hotel.price_breakdown(101, day(17), day(10))

    def test_reservation_stores_discount_and_persists(self) -> None:
        """10 gecelik rezervasyonda indirim ve indirimli toplam kaydedilir, dosyadan yeniden yüklenince korunur."""
        rez = self._make_reservation(102, 10, 20, kisi=2)  # 10 x 1500 = 15000
        self.assertEqual(rez.indirim, 1500)
        self.assertEqual(rez.toplam_ucret, 13500)
        veri = json.loads(self.hotel.reservations_file.read_text(encoding="utf-8"))
        self.assertEqual((veri[0]["indirim"], veri[0]["toplam_ucret"]), (1500, 13500))
        yuklenen = Hotel(data_dir=TMP_DIR).get_reservation(rez.id)
        self.assertEqual(yuklenen, rez)
        self.assertEqual((yuklenen.indirim, yuklenen.toplam_ucret), (1500, 13500))

    def test_short_reservation_has_zero_discount(self) -> None:
        """7 geceden kısa rezervasyonda indirim 0 olarak kaydedilir."""
        rez = self._make_reservation(101, 10, 12)
        self.assertEqual((rez.indirim, rez.toplam_ucret), (0.0, 2000))

    def test_preview_and_details_show_discount(self) -> None:
        """Önizleme ve detayda ara toplam, indirim ve indirimsiz gecelik fiyat doğru gösterilir."""
        ozet = self.hotel.preview_reservation("Ali", "Yılmaz", PHONE, 201, day(10), day(17), 3)
        beklenen = {"gece": 7, "gecelik_fiyat": 2500, "ara_toplam": 17500, "indirim": 1750, "toplam_ucret": 15750}
        self.assertEqual({anahtar: ozet[anahtar] for anahtar in beklenen}, beklenen)
        rez = self._make_reservation(201, 10, 17, kisi=3)
        detay = self.hotel.reservation_details(rez.id)
        self.assertEqual({anahtar: detay[anahtar] for anahtar in beklenen}, beklenen)

    def test_details_keep_booked_price_after_room_price_change(self) -> None:
        """Oda fiyatı sonradan değişse de indirimli rezervasyonun detayı rezervasyon anındaki tutarları gösterir."""
        rez = self._make_reservation(101, 10, 17)
        self.hotel.update_room(101, "tek", 1, 5000)
        detay = self.hotel.reservation_details(rez.id)
        self.assertEqual((detay["gecelik_fiyat"], detay["ara_toplam"], detay["indirim"]), (1000, 7000, 700))
        self.assertEqual(detay["toplam_ucret"], 6300)

    def test_details_without_discount(self) -> None:
        """İndirimsiz rezervasyonda ara toplam toplam ücrete eşittir, indirim 0'dır."""
        rez = self._make_reservation(102, 10, 13, kisi=2)
        detay = self.hotel.reservation_details(rez.id)
        self.assertEqual((detay["ara_toplam"], detay["indirim"], detay["toplam_ucret"]), (4500, 0.0, 4500))

    def test_update_recalculates_discount(self) -> None:
        """Güncellemede gece sayısı 7'nin üstüne çıkınca indirim eklenir, altına inince kalkar."""
        rez = self._make_reservation(101, 10, 15)  # 5 gece, indirimsiz
        uzun = self.hotel.update_reservation(rez.id, "Ali", "Yılmaz", PHONE, 101, day(10), day(18), 1)
        self.assertEqual((uzun.indirim, uzun.toplam_ucret), (800, 7200))
        kisa = self.hotel.update_reservation(rez.id, "Ali", "Yılmaz", PHONE, 101, day(10), day(16), 1)
        self.assertEqual((kisa.indirim, kisa.toplam_ucret), (0.0, 6000))
        self.assertEqual(Hotel(data_dir=TMP_DIR).get_reservation(rez.id), kisa)

    def test_cancel_keeps_discount(self) -> None:
        """İptal edilen rezervasyonun indirim bilgisi korunur."""
        rez = self._make_reservation(101, 10, 17)
        iptal = self.hotel.cancel_reservation(rez.id)
        self.assertEqual((iptal.indirim, iptal.toplam_ucret), (700, 6300))

    def test_old_record_without_discount_loads(self) -> None:
        """İndirim alanı olmayan eski kayıt yüklenir; indirim 0 sayılır ve detay eskisi gibi hesaplanır."""
        eski = {
            "id": 1, "ad": "Ali", "soyad": "Yılmaz", "telefon": PHONE, "oda_no": 101,
            "giris": date_to_str(day(10)), "cikis": date_to_str(day(18)),
            "kisi_sayisi": 1, "toplam_ucret": 8000, "durum": STATUS_ACTIVE,
        }
        self.hotel.reservations_file.write_text(json.dumps([eski]), encoding="utf-8")
        otel = Hotel(data_dir=TMP_DIR)
        self.assertEqual(otel.load_errors, [])
        rez = otel.get_reservation(1)
        self.assertEqual((rez.indirim, rez.toplam_ucret), (0.0, 8000))
        detay = otel.reservation_details(1)
        self.assertEqual((detay["gecelik_fiyat"], detay["ara_toplam"], detay["indirim"]), (1000, 8000, 0.0))

    def test_total_revenue_uses_discounted_total(self) -> None:
        """Gelir istatistikleri indirimli toplamı kullanır; iptal edilen dahil edilmez."""
        self._make_reservation(101, 10, 17)  # 7000 - 700 = 6300
        self._make_reservation(102, 10, 12, kisi=2)  # 3000, indirimsiz
        iptal = self._make_reservation(201, 10, 20, kisi=3)
        self.hotel.cancel_reservation(iptal.id)
        self.assertEqual(self.hotel.total_revenue(), 9300)
        self.assertEqual(self.hotel.revenue_by_room_type()["tek"], 6300)


class FilterRoomsTests(HotelTestCase):
    """Uygun oda aramada oda tipi ve fiyat aralığı filtresi (101 tek 1000, 102 çift 1500, 201 aile 2500)."""

    def _numbers(self, **filtre) -> list[int]:
        """Tüm odalara filtreyi uygulayıp kalan oda numaralarını döner."""
        return [room.no for room in self.hotel.filter_rooms(self.hotel.get_rooms(), **filtre)]

    def test_no_filter_returns_all(self) -> None:
        """None, boş metin ve "Tümü" filtre uygulanmadığı anlamına gelir."""
        for tip in (None, "", "   ", ALL_ROOM_TYPES):
            with self.subTest(tip=tip):
                self.assertEqual(self._numbers(tip=tip, min_fiyat="", max_fiyat=" "), [101, 102, 201])

    def test_type_filter(self) -> None:
        """Yalnızca seçilen tipteki odalar kalır; büyük harf/boşluk kabul edilir."""
        self.assertEqual(self._numbers(tip="çift"), [102])
        self.assertEqual(self._numbers(tip=" AİLE "), [201])
        self.assertEqual(self._numbers(tip="suit"), [])

    def test_price_limits_are_inclusive(self) -> None:
        """Minimum ve maksimum sınırlar dahildir; metin ve virgüllü ondalık kabul edilir."""
        self.assertEqual(self._numbers(min_fiyat=1500), [102, 201])
        self.assertEqual(self._numbers(max_fiyat="1500"), [101, 102])
        self.assertEqual(self._numbers(min_fiyat="1500", max_fiyat="1500"), [102])
        self.assertEqual(self._numbers(min_fiyat="999,5", max_fiyat="1499,99"), [101])

    def test_type_and_price_together(self) -> None:
        """Tip ve fiyat filtresi birlikte uygulanır."""
        self.assertEqual(self._numbers(tip="aile", max_fiyat=2000), [])
        self.assertEqual(self._numbers(tip="aile", min_fiyat=2000, max_fiyat=3000), [201])

    def test_min_greater_than_max_raises(self) -> None:
        """Minimum fiyat maksimumdan büyükse hata verir."""
        with self.assertRaises(ValidationError) as ctx:
            self._numbers(min_fiyat="2000", max_fiyat="1000")
        self.assertEqual(str(ctx.exception), "Minimum fiyat maksimum fiyattan büyük olamaz.")

    def test_invalid_price_raises(self) -> None:
        """Sayı olmayan veya pozitif olmayan fiyat sınırı alan adıyla hata verir."""
        with self.assertRaises(ValidationError) as ctx:
            self._numbers(min_fiyat="abc")
        self.assertEqual(str(ctx.exception), "Minimum fiyat pozitif bir sayı olmalıdır.")
        with self.assertRaises(ValidationError) as ctx:
            self._numbers(max_fiyat="-5")
        self.assertEqual(str(ctx.exception), "Maksimum fiyat pozitif bir sayı olmalıdır.")

    def test_invalid_type_raises(self) -> None:
        """Geçersiz oda tipi hata verir."""
        with self.assertRaises(ValidationError):
            self._numbers(tip="kral dairesi")

    def test_find_available_rooms_without_filters_unchanged(self) -> None:
        """Ek parametre verilmezse arama eskisi gibi çalışır."""
        numaralar = [room.no for room in self.hotel.find_available_rooms(day(10), day(12), 1)]
        self.assertEqual(numaralar, [101, 102, 201])

    def test_find_available_rooms_with_filters_and_dates(self) -> None:
        """Filtre, tarih uygunluğu ve kapasiteyle birlikte uygulanır."""
        self.hotel.add_room(202, "aile", 4, 2600)
        self._make_reservation(201, 10, 15, kisi=3)

        def ara(**filtre) -> list[int]:
            """12-14 tarihleri ve 2 kişi için filtreli arama yapıp oda numaralarını döner."""
            return [room.no for room in self.hotel.find_available_rooms(day(12), day(14), 2, **filtre)]

        self.assertEqual(ara(tip="aile"), [202])
        self.assertEqual(ara(min_fiyat="1500", max_fiyat="2600"), [102, 202])
        self.assertEqual(ara(tip=ALL_ROOM_TYPES, max_fiyat="1000"), [])  # 101'in kapasitesi yetmez
        # Rezervasyon bitince (çıkış günü müsait) 201 yeniden listelenir.
        self.assertEqual(
            [room.no for room in self.hotel.find_available_rooms(day(15), day(17), 2, tip="aile")], [201, 202]
        )

    def test_find_available_rooms_invalid_filter_raises(self) -> None:
        """Arama sırasında geçersiz filtre ValidationError verir."""
        with self.assertRaises(ValidationError):
            self.hotel.find_available_rooms(day(10), day(12), 1, min_fiyat="abc")
        with self.assertRaises(ValidationError):
            self.hotel.find_available_rooms(day(10), day(12), 1, min_fiyat="3000", max_fiyat="1000")


if __name__ == "__main__":
    unittest.main()
