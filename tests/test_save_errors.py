"""Kayıt sırasında dosyaya yazma hatası olduğunda bellek ile dosyanın tutarlı kalmasını test eder.

Yazma hatası, dosya yolu geçici klasörün kendisine yönlendirilerek taklit edilir
(bir klasöre metin yazılamaz, storage StorageError fırlatır). Hata sonrası
Hotel'in bellekteki verisi işlemden önceki hâliyle aynı kalmalıdır.
"""

from hotel import Hotel
from models import STATUS_ACTIVE, STATUS_CANCELLED
from storage import StorageError
from tests.test_hotel import PHONE, TMP_DIR, HotelTestCase, day


class SaveErrorTests(HotelTestCase):
    """Altı değiştiren metodun yazma hatasında belleği değiştirmediğini kontrol eder."""

    def _snapshot(self) -> tuple[list[dict], list[dict]]:
        """Bellekteki tüm oda ve rezervasyonların sözlük hâlini döner."""
        return (
            [room.to_dict() for room in self.hotel.rooms],
            [rez.to_dict() for rez in self.hotel.reservations],
        )

    def _assert_save_fails(self, file_attr: str, method, *args) -> None:
        """Verilen dosya yolunu klasöre çevirip metodu çağırır; StorageError fırlamalı ve bellek değişmemeli."""
        before = self._snapshot()
        original_path = getattr(self.hotel, file_attr)
        setattr(self.hotel, file_attr, TMP_DIR)
        try:
            with self.assertRaises(StorageError) as context:
                method(*args)
        finally:
            setattr(self.hotel, file_attr, original_path)
        self.assertIn("kaydedilemedi", str(context.exception))
        self.assertEqual(self._snapshot(), before)
        # Dosyadan yeniden okunan veri bellekle aynı olmalı.
        reloaded = Hotel(data_dir=TMP_DIR)
        self.assertEqual(reloaded.rooms, self.hotel.rooms)
        self.assertEqual(reloaded.reservations, self.hotel.reservations)

    def test_add_room_write_error(self) -> None:
        """Oda eklenemezse oda listeye girmez; yol düzelince ekleme çalışır ve sıra korunur."""
        self._assert_save_fails("rooms_file", self.hotel.add_room, 150, "suit", 2, 3000)
        self.assertEqual(self.hotel.total_rooms(), 3)
        self.hotel.add_room(150, "suit", 2, 3000)
        self.assertEqual([room.no for room in self.hotel.rooms], [101, 102, 150, 201])

    def test_update_room_write_error(self) -> None:
        """Oda güncellenemezse eski tip, kapasite ve fiyat kalır; yol düzelince güncelleme çalışır."""
        room = self.hotel.get_room(102)
        self._assert_save_fails("rooms_file", self.hotel.update_room, 102, "suit", 3, 9999)
        self.assertEqual((room.tip, room.kapasite, room.gecelik_fiyat), ("çift", 2, 1500))
        updated = self.hotel.update_room(102, "suit", 3, 9999)
        self.assertEqual(updated.no, 102)
        self.assertEqual(self.hotel.get_room(102).gecelik_fiyat, 9999)

    def test_delete_room_write_error(self) -> None:
        """Oda silinemezse odada kalır; yol düzelince silme çalışır."""
        self._assert_save_fails("rooms_file", self.hotel.delete_room, 101)
        self.assertEqual(self.hotel.get_room(101).tip, "tek")
        self.hotel.delete_room(101)
        self.assertEqual([room.no for room in self.hotel.rooms], [102, 201])

    def test_create_reservation_write_error(self) -> None:
        """Rezervasyon kaydedilemezse listeye girmez ve numara harcanmaz; yol düzelince oluşturma çalışır."""
        args = ("Ali", "Yılmaz", PHONE, 101, day(10), day(15), 1)
        self._assert_save_fails("reservations_file", self.hotel.create_reservation, *args)
        self.assertEqual(self.hotel.count_reservations(), 0)
        self.assertTrue(self.hotel.is_room_available(101, day(10), day(15)))
        rez = self.hotel.create_reservation(*args)
        self.assertEqual(rez.id, 1)

    def test_cancel_reservation_write_error(self) -> None:
        """İptal kaydedilemezse rezervasyon aktif kalır ve oda dolu görünür; yol düzelince iptal çalışır."""
        rez = self._make_reservation(101, 10, 15)
        self._assert_save_fails("reservations_file", self.hotel.cancel_reservation, rez.id)
        self.assertEqual(self.hotel.get_reservation(rez.id).durum, STATUS_ACTIVE)
        self.assertFalse(self.hotel.is_room_available(101, day(10), day(15)))
        cancelled = self.hotel.cancel_reservation(rez.id)
        self.assertEqual(cancelled.durum, STATUS_CANCELLED)
        self.assertEqual(self.hotel.get_reservation(rez.id).durum, STATUS_CANCELLED)

    def test_update_reservation_write_error(self) -> None:
        """Güncelleme kaydedilemezse eski oda, tarih ve ücret kalır; yol düzelince güncelleme çalışır."""
        rez = self._make_reservation(101, 10, 15)
        args = (rez.id, "Ayşe", "Kaya", PHONE, 201, day(20), day(22), 3)
        self._assert_save_fails("reservations_file", self.hotel.update_reservation, *args)
        current = self.hotel.get_reservation(rez.id)
        self.assertEqual((current.ad, current.oda_no, current.giris), ("Ali", 101, day(10)))
        self.assertEqual(current.toplam_ucret, 5 * 1000)
        updated = self.hotel.update_reservation(*args)
        self.assertEqual((updated.id, updated.oda_no, updated.toplam_ucret), (rez.id, 201, 2 * 2500))
        self.assertEqual(self.hotel.get_reservation(rez.id).ad, "Ayşe")
