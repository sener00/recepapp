# Sunum Planı – Mini Otel Rezervasyon Sistemi

Bu belge sunum için 12 slaytlık bir akış ve 3 dakikalık canlı demo senaryosu içerir. Akış şemaları `docs/flowcharts/` klasöründedir. "Görsel:" satırlarındaki dosya adları [ekran_goruntuleri.md](ekran_goruntuleri.md) listesindeki önerilen adlardır.

## Slaytlar

### Slayt 1 – Başlık ve Ekip

- Mini Otel Rezervasyon Sistemi
- Python ve Tkinter ile yazılmış masaüstü uygulaması
- Ders / proje adı, ekip üyeleri ve tarih (sunumdan önce doldurulacak)
- Görsel: ekran_01_ana_ekran.png

Konuşmacı notu: Kendimizi tanıtıp projeyi tek cümleyle özetleyin: müşteri ve yönetici panelli, verileri JSON'da tutan bir otel rezervasyon programı.

### Slayt 2 – Problem ve Amaç

- Küçük bir otelde oda, rezervasyon ve gelir takibi elle yapılınca hata çıkar: aynı odaya iki rezervasyon, yanlış ücret, kayıp kayıt.
- Amaç: müsait oda arama, rezervasyon, iptal ve yönetim işlemlerini tek programda güvenli yapmak.
- Gece sayısı, ücret ve istatistikler kullanıcıdan alınmaz, her zaman hesaplanır.
- Program hatalı girişte çökmez; sebep kullanıcıya gösterilir.

Konuşmacı notu: Problemin gerçek hayattaki karşılığını anlatın. "Hesaplanır, sorulmaz" ilkesini vurgulayın; demoda bunu göstereceğiz.

### Slayt 3 – Gereksinimler ve Teknolojiler

- Dil: Python 3.10+; arayüz: tkinter (ttk)
- Yalnızca standart kütüphane: `tkinter`, `json`, `datetime`, `pathlib`, `hashlib`, `hmac`, `secrets`, `unittest`
- Zorunlu üçüncü parti paket yok; matplotlib yalnızca opsiyonel gelir grafiği için
- Nesne yönelimli tasarım; veriler `data/` altında JSON; tarih biçimi GG.AA.YYYY

Konuşmacı notu: Standart kütüphane tercihinin nedeni kurulum gerektirmemesi: klonla, `python3 main.py` ile çalıştır.

### Slayt 4 – Mimari: Katmanlar

- `models.py`: veri modelleri (`Room`, `Reservation`) ve tarih yardımcıları
- `hotel.py`: iş mantığı (`Hotel`): rezervasyon, iptal, arama, fiyat, istatistik
- `storage.py`: JSON okuma/yazma; `validators.py`: girdi doğrulama
- `gui/` (app, home, customer, admin): yalnızca `Hotel` metotlarını çağırır, hesap yapmaz
- Görsel: docs/flowcharts/01_genel_akis.png

Konuşmacı notu: GUI ile iş mantığının ayrılması en önemli tasarım kararıdır. Aynı `Hotel` sınıfı arayüz olmadan testlerde de kullanılabiliyor; bu yüzden testler pencere açmadan çalışır.

### Slayt 5 – Sınıf Yapısı

- `Room`: `no`, `tip`, `kapasite`, `gecelik_fiyat`; `to_dict` / `from_dict`
- `Reservation`: `id`, `ad`, `soyad`, `telefon`, `oda_no`, `giris`, `cikis`, `kisi_sayisi`, `toplam_ucret`, `durum`, `indirim`
- `Hotel`: `find_available_rooms`, `filter_rooms`, `create_reservation`, `preview_reservation`, `cancel_reservation`, `update_reservation`, `price_breakdown`, `get_summary`, `check_admin`
- Oda yönetimi: `add_room`, `update_room`, `delete_room`; istatistik: `occupancy_rate`, `total_revenue`, `revenue_by_room_type`

Konuşmacı notu: Sınıfların tek sorumluluğu olduğunu söyleyin: model veriyi taşır, `Hotel` kuralları uygular. Durum JSON'da yalnızca aktif veya iptal olur; "tamamlandı" çıkış tarihinden türetilir (`reservation_status`).

### Slayt 6 – Veri Saklama

- `data/rooms.json`, `data/reservations.json`, `data/admin.json`
- Dosya yolları `Path(__file__).parent` ile göreli; program hangi dizinden çalışırsa çalışsın aynı verileri bulur
- Her değişiklikte (rezervasyon, iptal, oda işlemi) ilgili dosya yeniden yazılır; yazma başarısızsa bellek de eski hâlinde kalır
- Bozuk dosya: açılışta "Veri Yükleme Uyarısı" gösterilir, boş listeyle devam edilir
- Görsel: ekran_44_json_rooms.png, ekran_45_json_reservations.png

Konuşmacı notu: Gece sayısı kayıtta tutulmaz, tarihlerden hesaplanır. Veritabanı yerine JSON seçtik çünkü proje küçük ve gereksinimler bunu istiyor.

### Slayt 7 – Tarih Çakışması Algoritması

- Koşul: `yeni_giris < mevcut_cikis and yeni_cikis > mevcut_giris` (`Hotel.dates_overlap`)
- Çıkış günü müsaittir: biri 13'ünde çıkıyorsa, başka biri aynı gün girebilir
- İptal edilen rezervasyonlar kontrole katılmaz
- Çakışmada hata: "... numaralı oda seçilen tarihlerde dolu."
- Görsel: docs/flowcharts/04_tarih_cakismasi.png ve docs/flowcharts/02_uygun_oda_arama.png

Konuşmacı notu: Tahtada bir örnek verin: 10-13 Haziran dolu iken 11-12 çakışır, 13-15 çakışmaz. Bu örneği demoda canlı göstereceğiz.

### Slayt 8 – Ücret ve Gece Hesabı

- Gece sayısı = çıkış - giriş (gün farkı); ücret = gecelik fiyat x gece
- 7 ve üzeri gecede ara toplamdan %10 indirim (`DISCOUNT_MIN_NIGHTS = 7`, `DISCOUNT_RATE = 0.10`)
- Örnek: 202 numaralı oda (çift, 1.600,00 TL), 7 gece: ara toplam 11.200,00 TL, indirim 1.120,00 TL, ödenecek 10.080,00 TL
- Hesap tek yerde: `Hotel.price_breakdown`; onay penceresi bu sonucu gösterir
- Görsel: docs/flowcharts/03_rezervasyon_olusturma.png, ekran_07_rezervasyon_onayi.png, ekran_40_ek_indirimli_onay.png

Konuşmacı notu: Kullanıcı gece sayısı veya ücret girmez. Rezervasyon sonrası oda fiyatı değişse bile kayıtlı ücret korunur (yalnızca tarih veya oda değişince yeniden hesaplanır).

### Slayt 9 – Hata Yönetimi

- `validators.py`: tarih, ad, telefon, kişi sayısı, fiyat doğrulamaları; hata `ValidationError` ile bildirilir
- `storage.py`: dosya yazılamazsa `StorageError`
- `App.run_safely`: GUI'deki her `Hotel` çağrısını sarar; hatayı yakalar ve `messagebox.showerror("Hata", ...)` ile gösterir
- Güvenlik ağı: `report_callback_exception` beklenmeyen hatayı da pencereyle bildirir, program çökmez
- Görsel: ekran_25_hata_gecersiz_tarih.png, ekran_29_hata_tarih_cakismasi.png

Konuşmacı notu: Hata mesajları sebebi söyler (ör. "Kişi sayısı (3) oda kapasitesini (2) aşıyor."). Doğrulama GUI'de değil validators ve Hotel katmanında yapılır.

### Slayt 10 – Yönetici Paneli ve Şifre Hash'leme

- Yönetici Girişi sonrası bölümler: Özet, Oda Yönetimi, Rezervasyon Yönetimi, Müşteriler, Doluluk, Gelir ve İstatistik
- Tüm kartlar ve tablolar verilerden hesaplanır; sabit değer yok
- Şifre dosyada düz metin değil: rastgele tuz + PBKDF2-HMAC-SHA256 (200.000 tekrar), karşılaştırma `hmac.compare_digest`
- Gelir grafiği opsiyonel (matplotlib); yoksa buton devre dışı kalır, program çalışır
- Görsel: docs/flowcharts/06_yonetici_girisi.png, ekran_13_yonetici_ozet.png, ekran_24_gelir_istatistik.png, ekran_42_ek_gelir_grafigi.png

Konuşmacı notu: Hash'in tek yönlü olduğunu ve tuzun aynı şifrelerin farklı hash üretmesini sağladığını anlatın. İptal akışı için docs/flowcharts/05_rezervasyon_iptali.png de gösterilebilir.

### Slayt 11 – Testler

- `unittest` ile 120 test (`tests/test_hotel.py`, `tests/test_save_errors.py`)
- Çakışma, çıkış günü, iptal, indirim sınırı (6 ve 7 gece), kapasite, doğrulama ve kaydetme hatası senaryoları
- Testler geçici klasör kullanır; gerçek `data/` dosyalarına dokunmaz
- Çalıştırma: `python3 -m unittest discover -s tests`
- Elle test senaryoları: docs/test_senaryolari.md

Konuşmacı notu: İş mantığı GUI'den ayrı olduğu için bu testler yazılabildi. Sunumdan önce komutu bir kez çalıştırıp sonucun "OK" olduğunu doğrulayın.

### Slayt 12 – Canlı Demo ve Kapanış

- Canlı demo (3 dakika): arama, rezervasyon, çakışma, hatalı giriş, iptal, yönetici paneli
- Geliştirme önerileri: veritabanı (SQLite), çok kullanıcılı erişim, oda fotoğrafları, ödeme ve e-posta bildirimi, rezervasyon güncelleme geçmişi
- Öğrendiklerimiz: katmanlı mimari, doğrulama, test yazmanın hata yakalamadaki değeri
- Teşekkürler, sorular

Konuşmacı notu: Demo senaryosunu aşağıdaki zaman çizelgesine göre yapın. Soru-cevaba geçmeden önce yapılabilecek geliştirmeleri kısaca sayın.

---

## 3 Dakikalık Canlı Demo Senaryosu

### Demo öncesi hazırlık

1. Repo kökünde örnek veriyi sıfırlayın: `python3 seed_data.py --evet` (20 oda, 25 rezervasyon yazar; mevcut veriyi `data/yedek/` altına yedekler). Demo, rezervasyon numaralarının 26 ve 27 olarak çıkacağı varsayımıyla yazılmıştır.
2. Uygulamayı açın: `python3 main.py`. Pencere varsayılan olarak 900x620'dir; ekran paylaşımında yazıların okunması için değiştirmeyin veya büyütün.
3. Demo tarihleri 2027 Haziran-Temmuz ayındadır. Örnek veri yalnızca çalıştırıldığı günden sonraki yaklaşık 4 haftayı kullandığı için bu tarihler boştur. Demoyu 2027 Haziran'dan sonra yapacaksanız tarihleri bir yıl ileri kaydırın (tarih geçmişte kalırsa "Giriş tarihi geçmiş bir tarih olamaz." hatası çıkar).
4. Müşteri bilgisi her yerde: Ad `Ayşe`, Soyad `Demir`, Telefon `05551234567`.
5. Oda: 202 (çift, kapasite 2, 1.600,00 TL). Veri sıfırlandıktan sonra yönetici ekranında şu başlangıç değerleri görünür (demo sonunda karşılaştırmak için not edin): Toplam Rezervasyon 25, Aktif Rezervasyon 12, İptal Edilen Rezervasyon 2, Toplam Gelir 248.380,00 TL.
6. Hesaplar önceden doğrulandı: 202, 10-13 Haziran = 3 gece x 1.600 = 4.800,00 TL; 13-15 Haziran = 2 gece = 3.200,00 TL; 1-8 Temmuz = 7 gece, ara toplam 11.200,00 TL, indirim 1.120,00 TL, toplam 10.080,00 TL.

### Zaman çizelgesi

**0:00 - 0:15 – Ana ekran**
- Ana ekran ("Mini Otel Rezervasyon Sistemi"). "Müşteri Paneli" butonuna tıklayın.
- Kural: giriş ekranı iki rol sunar; yönetici paneli şifrelidir.

**0:15 - 0:40 – Odalar ve Uygun Oda Ara**
- "Odalar" sekmesini gösterin (tüm odalar, tip, kapasite, gecelik fiyat). "Uygun Oda Ara" sekmesine geçin.
- Giriş Tarihi `10.06.2027`, Çıkış Tarihi `13.06.2027`, Kişi Sayısı `2`, Oda Tipi "Tümü"; "Ara". Tabloda 202 görünür. 202 satırını seçip "Bu Odayı Seç" butonuna tıklayın: form otomatik "Rezervasyon Yap" sekmesinde dolar.
- Kural: tarih ve kişi sayısına göre yalnızca müsait ve kapasitesi yeten odalar listelenir.

**0:40 - 1:05 – Başarılı rezervasyon**
- "Rezervasyon Yap" sekmesinde Ad `Ayşe`, Soyad `Demir`, Telefon `05551234567` yazın (Oda No 202, tarihler ve kişi sayısı aktarılmıştır). "Rezervasyon Yap" butonuna tıklayın.
- "Rezervasyon Onayı" penceresinde Gece Sayısı: 3, Gecelik Fiyat: 1.600,00 TL, Toplam Tutar: 4.800,00 TL görünür; "Evet" deyin. "Rezervasyon Oluşturuldu" penceresi "Rezervasyon numaranız: 26" der.
- Kural: gece sayısı ve ücret kullanıcıdan alınmaz, otomatik hesaplanır.

**1:05 - 1:25 – Çakışan tarih denemesi**
- Aynı sekmede "Temizle"ye tıklayın. Ad `Ayşe`, Soyad `Demir`, Telefon `05551234567`, Oda No `202`, Giriş `11.06.2027`, Çıkış `12.06.2027`, Kişi Sayısı `2`; "Rezervasyon Yap".
- "Hata" penceresi: "202 numaralı oda seçilen tarihlerde dolu." Onay penceresi açılmaz.
- Kural: `yeni_giris < mevcut_cikis and yeni_cikis > mevcut_giris`.

**1:25 - 1:50 – Çıkış gününe rezervasyon**
- Giriş Tarihi'ni `13.06.2027`, Çıkış Tarihi'ni `15.06.2027` yapın (diğer alanlar aynı); "Rezervasyon Yap".
- Onay penceresinde Gece Sayısı: 2, Toplam Tutar: 3.200,00 TL; "Evet". Numara: 27.
- Kural: çıkış günü müsaittir; ilk rezervasyon 13'ünde bitiyor, yenisi aynı gün başlıyor.

**1:50 - 2:10 – Hatalı girişler**
- "Temizle"; Ad, Soyad, Telefon doldurun, Oda No `202`, Giriş Tarihi `31.02.2027`, Çıkış Tarihi `03.03.2027`, Kişi Sayısı `2`; "Rezervasyon Yap". Hata: "Giriş tarihi geçersiz. GG.AA.YYYY biçiminde geçerli bir tarih girin (ör. 15.11.2026)."
- Sonra Giriş `20.06.2027`, Çıkış `22.06.2027`, Kişi Sayısı `abc`; "Rezervasyon Yap". Hata: "Kişi sayısı pozitif bir tam sayı olmalıdır."
- Kural: hatalı girişte program çökmez, sebep messagebox ile gösterilir.

**2:10 - 2:25 – 7+ gece indirimi (isteğe bağlı, süre yetmezse atlayın)**
- Oda No `202`, Giriş `01.07.2027`, Çıkış `08.07.2027`, Kişi Sayısı `2`; "Rezervasyon Yap".
- Onayda Ara Toplam: 11.200,00 TL, İndirim (%10, 7+ gece): -1.120,00 TL, Toplam Tutar: 10.080,00 TL. "Hayır" deyin (kayıt oluşmaz, yönetici sayıları etkilenmez).

**2:25 - 2:40 – Rezervasyon iptali**
- "Rezervasyon Sorgula / İptal" sekmesi: Rezervasyon No `26`, "Sorgula"; bilgi kutusu 3 gece, 4.800,00 TL, Durum "Aktif" gösterir. "Rezervasyonu İptal Et", "İptal Onayı" penceresinde "Evet"; "26 numaralı rezervasyon iptal edildi." Durum "İptal Edildi" olur.
- "Uygun Oda Ara" sekmesinde `10.06.2027` - `13.06.2027`, Kişi Sayısı `2` ile tekrar "Ara": 202 yine listelenir (iptal edilen rezervasyon çakışmaya sayılmaz).

**2:40 - 3:00 – Yönetici paneli**
- "Ana Sayfaya Dön", "Yönetici Girişi"; Kullanıcı Adı `admin`, Şifre `admin123`, "Giriş Yap". "Özet": Aktif Rezervasyon 13, Toplam Gelir 251.580,00 TL (başlangıç 248.380,00 TL + yalnızca 27 numaralı rezervasyonun 3.200,00 TL'si; iptal edilen 26 numaralı rezervasyon gelire katılmaz).
- Yan menüden "Gelir ve İstatistik": Toplam Rezervasyon 27, İptal Edilen Rezervasyon 3. Değerler verilerden hesaplanır, sabit değildir.
- Kural: istatistikler kayıtlardan canlı hesaplanır; yönetici girişi şifrelidir (tuzlu hash).

### Demo aksarsa B planı

- Beklenmeyen bir hata penceresi çıkarsa: pencereyi kapatıp devam edin; program çökmez, bu da hata yönetimi anlatısını destekler.
- Rezervasyon numaraları 26/27'den farklı çıkarsa (veri sıfırlanmamış): ekranda görünen numarayı kullanın, anlatıyı değiştirmeyin.
- Tarihler geçmişte kaldıysa veya 202 dolu çıkarsa: `python3 seed_data.py --evet` ile veriyi sıfırlayıp uygulamayı yeniden açın, ya da demo tarihlerini boş başka bir döneme taşıyın.
- Uygulama hiç açılmazsa (ör. tkinter eksik): ekran görüntülerine geçin (ekran_07, ekran_08, ekran_29, ekran_25, ekran_13, ekran_24) ve testleri terminalde gösterin: `python3 -m unittest discover -s tests`.
- Süre kısalırsa: 7+ gece adımını ve "Odalar" sekmesi tanıtımını atlayın.
