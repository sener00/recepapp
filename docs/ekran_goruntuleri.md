# Rapor ve Sunum İçin Ekran Görüntüsü Listesi

Bu liste, proje raporuna (ve sunuma) konacak tüm ekran görüntülerini, her birinin hangi ekranda ve hangi durumda alınacağını gösterir. Ekran, sekme, buton, alan ve mesaj adları uygulamadaki gerçek metinlerdir. Şartname (docs/proje.pdf) her görselin altında ekranın amacının ve kullanıcının yapabildiği işlemlerin yazılmasını ister; son sütundaki metinler doğrudan bu amaçla kullanılabilir.

## Hazırlık

1. Repo kökünde örnek veriyi yükleyin: `python3 seed_data.py --evet`
   - Tarihleri çalıştırıldığı güne göre ayarlar (bugünü kapsayan, geçmiş ve gelecek rezervasyonlar üretir).
   - Mevcut veriyi `data/yedek/` altına zaman damgalı yedekler.
   - 20 oda ve 25 rezervasyon (23 aktif, 2 iptal) yazar. Rezervasyon numaraları 1-25'tir.
2. Uygulamayı başlatın (`python3 main.py`). Yönetici bilgileri: kullanıcı adı `admin`, şifre `admin123`.
3. Pencere boyutu 900x620 varsayılandır; tüm görüntüleri aynı boyutta alın.
4. Dosya adı önerisi: `ekran_01_ana_ekran.png`, `ekran_02_...` biçiminde, `docs/ekran/` klasörüne kaydedin (klasörü siz oluşturun). Tablodaki "Dosya adı" sütunu bu önerilere göredir.
5. Seed verisinden beklenen değerler (bugüne göre hesaplanmıştır, ekranla karşılaştırın): bugün otelde 7 oda dolu, doluluk %35,0 (7 / 20); Aktif Rezervasyon 12, Tamamlanan 11, İptal Edilen 2, Toplam 25. 202 numaralı odada çıkış günü = sonraki giriş zinciri vardır (geçmişte rez. 6 → 7; gelecekte rez. 20: bugün+8 / bugün+11, rez. 23: bugün+11 / bugün+14). 9 ve 22 numaralı rezervasyonlar iptaldir. 5, 19 ve 24 numaralı rezervasyonlar 7+ gecedir (indirimli).
6. Başarı örneklerinde (Rezervasyon Oluşturuldu, Oda Eklendi vb.) veri değişir. Her bölümü çekmeden önce gerekirse `python3 seed_data.py --evet` ile veriyi sıfırlayın.

---

## 1. Ana ekran

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-01 | ekran_01_ana_ekran.png | Ana ekran ("Mini Otel Rezervasyon Sistemi") | Uygulama yeni açılmış hâl. Başlık, "Devam etmek için bir panel seçin." metni ve "Müşteri Paneli", "Yönetici Girişi", "Çıkış" butonları görünmeli. | Program açıldığında karşılayan ekrandır. Kullanıcı Müşteri Paneli'ne veya Yönetici Girişi'ne geçebilir ya da programdan çıkabilir. |

## 2. Müşteri paneli

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-02 | ekran_02_musteri_odalar.png | Müşteri Paneli > "Odalar" sekmesi | Ana ekranda "Müşteri Paneli"ne tıklayın. Tabloda Oda No, Tip, Kapasite, Gecelik Fiyat sütunları ve 20 oda görünmeli; altta "Ana Sayfaya Dön" butonu. | Oteldeki tüm odaları listeler. Müşteri oda tipini, kapasiteyi ve gecelik fiyatı inceleyebilir. |
| EG-03 | ekran_03_musteri_ara_form.png | Müşteri Paneli > "Uygun Oda Ara" sekmesi (form) | Sekmeyi açın; Giriş Tarihi, Çıkış Tarihi, Kişi Sayısı, Oda Tipi ("Tümü" seçili), Min. Fiyat, Maks. Fiyat alanları, "Takvim" butonları ve "Ara" butonu görünmeli. Alanlar boş. | Müşteri tarih aralığı ve kişi sayısına göre uygun oda arar; oda tipi ve fiyat aralığıyla sonucu daraltabilir. |
| EG-04 | ekran_04_takvim_penceresi.png | "Tarih Seç" takvim penceresi | "Uygun Oda Ara" sekmesinde Giriş Tarihi yanındaki "Takvim" butonuna tıklayın. Ay-yıl başlığı, "<" ve ">" butonları, Pzt-Paz gün başlıkları ve bugünün açık mavi vurgusu görünmeli. | Tarih elle yazılmak yerine takvimden seçilebilir; seçilen gün GG.AA.YYYY biçiminde kutuya yazılır. |
| EG-05 | ekran_05_musteri_ara_sonuc.png | "Uygun Oda Ara" sekmesi (sonuç dolu) | Giriş: bugünden 3 gün sonra, Çıkış: bugünden 5 gün sonra, Kişi Sayısı: 2, Oda Tipi: Tümü, fiyat boş; "Ara"ya tıklayın. Tabloda müsait odalar listelenmeli. | Seçilen tarihlerde boş olan ve kişi sayısına yeten odalar listelenir; tablodan oda seçilip rezervasyona geçilebilir. |
| EG-06 | ekran_06_musteri_rezervasyon_formu.png | Müşteri Paneli > "Rezervasyon Yap" sekmesi | EG-05'te bir satır seçip "Bu Odayı Seç"e tıklayın (veya sekmeyi açıp elle doldurun). Ad, Soyad, Telefon (ipucu "05XXXXXXXXX"), Oda No, Giriş/Çıkış Tarihi, Kişi Sayısı dolu; "Rezervasyon Yap" ve "Temizle" butonları görünmeli. Ad: Ayşe, Soyad: Demir, Telefon: 05551234567 gibi örnek bilgi girin. | Müşteri bilgilerini ve konaklama bilgilerini girerek rezervasyon oluşturur. Seçilen oda ve tarihler arama sekmesinden otomatik aktarılır. |
| EG-07 | ekran_07_rezervasyon_onayi.png | "Rezervasyon Onayı" penceresi (normal, indirimsiz) | Formu doldurup "Rezervasyon Yap"a tıklayın. Müşteri, Telefon, Oda, Giriş/Çıkış Tarihi, Kişi Sayısı, Gece Sayısı, Gecelik Fiyat ve "Toplam Tutar" satırları görünmeli. Örnek: 202 numaralı oda, bugün+5 / bugün+8 (çıkış günü bir sonraki girişe eşit olduğu için müsaittir), 2 kişi. | Kayıttan önce özet gösterilir. Gece sayısı ve ücret sistem tarafından hesaplanır; müşteri onaylar veya vazgeçer. |
| EG-08 | ekran_08_rezervasyon_olusturuldu.png | "Rezervasyon Oluşturuldu" bilgi penceresi | EG-07'de "Evet"e tıklayın. "Rezervasyonunuz başarıyla oluşturuldu." ve "Rezervasyon numaranız: 26" metni görünmeli. | Rezervasyon kaydedilir; sistem rezervasyon numarasını üretir ve müşteriye bildirir. |
| EG-09 | ekran_09_sorgulama_bilgi.png | Müşteri Paneli > "Rezervasyon Sorgula / İptal" sekmesi (bilgi kutusu dolu) | Rezervasyon No: 20 yazıp "Sorgula"ya tıklayın. "Rezervasyon Bilgileri" kutusunda Rezervasyon No, Ad Soyad, Telefon, Oda No, Oda Tipi, Giriş Tarihi, Çıkış Tarihi, Gece Sayısı, Kişi Sayısı, Gecelik Fiyat, Toplam Ücret, Durum ("Aktif") görünmeli; "Rezervasyonu İptal Et" butonu görünür. | Müşteri rezervasyon numarasıyla kaydını sorgular; tüm bilgiler ve durum gösterilir. |
| EG-10 | ekran_10_iptal_onayi.png | "İptal Onayı" penceresi | EG-09'dan sonra "Rezervasyonu İptal Et"e tıklayın. "20 numaralı rezervasyonu iptal etmek istediğinize emin misiniz?" sorusu görünmeli. | İptal işlemi onay alınarak yapılır; yanlışlıkla iptal engellenir. |
| EG-11 | ekran_11_iptal_edildi.png | "İptal Edildi" bilgi penceresi ve sorgu ekranı | Onayda "Evet"e tıklayın. "20 numaralı rezervasyon iptal edildi." penceresi görünmeli; pencere kapatılınca bilgi kutusunda Durum "İptal Edildi" olmalı (iki ayrı görüntü de alınabilir). | İptal edilen rezervasyon silinmez, durumu "İptal Edildi" olur ve odanın tarihleri yeniden müsait olur. |

## 3. Yönetici girişi

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-12 | ekran_12_yonetici_giris.png | Yönetici Girişi ekranı | Ana ekranda "Yönetici Girişi"ne tıklayın. Koyu zeminde "Yönetici Girişi" başlığı, "Yönetim paneline erişmek için giriş yapın." metni, "Kullanıcı Adı:" ve "Şifre:" alanları, "Giriş Yap" ve "Ana Sayfaya Dön" butonları görünmeli. Alanlar boş. | Yönetim paneline yalnızca doğru kullanıcı adı ve şifreyle girilir. Şifre yıldızlı gösterilir. |

## 4. Yönetici paneli

Her görüntüde solda "Yönetici Paneli" / "Mini Otel" başlığı, menü (Özet, Oda Yönetimi, Rezervasyon Yönetimi, Müşteriler, Doluluk, Gelir ve İstatistik) ve en altta "Çıkış Yap" butonu görünür. Girişten sonra `admin` / `admin123` ile ilerleyin.

### 4.1 Özet

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-13 | ekran_13_yonetici_ozet.png | Yönetici Paneli > "Özet" | Giriş yapınca açılan ilk bölüm. Başlık "Özet  \|  Bugün: GG.AA.YYYY". Altı kart görünmeli: Toplam Oda (20), Bugün Dolu Oda (7), Bugün Boş Oda (13), Aktif Rezervasyon (12), Otelde Konaklayan Müşteri (7), Toplam Gelir (İptaller hariç). | Otelin anlık durumunu tek bakışta gösterir. Tüm değerler kayıtlardan hesaplanır, sabit değildir. |

### 4.2 Oda Yönetimi

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-14 | ekran_14_oda_yonetimi.png | "Oda Yönetimi" (genel görünüm) | Menüden "Oda Yönetimi"ni seçin. Oda tablosu ve altta "Oda Bilgileri" kutusu (Oda No, Tip, Kapasite "kişi", Gecelik Fiyat "TL") ile "Ekle", "Güncelle", "Sil", "Temizle" butonları görünmeli. | Yönetici odaları listeler; oda ekleyebilir, güncelleyebilir ve silebilir. |
| EG-15 | ekran_15_oda_secili.png | "Oda Yönetimi" (satır seçili) | Tablodan bir odaya (ör. 303) tıklayın. Oda bilgileri forma dolmalı, Oda No alanı salt okunur olmalı. | Seçilen odanın bilgileri forma yüklenir; güncelleme veya silme bu odaya uygulanır. |
| EG-16 | ekran_16_oda_eklendi.png | "Oda Eklendi" bilgi penceresi ve tablo | Form: Oda No 501, Tip suit, Kapasite 2, Gecelik Fiyat 6000; "Ekle"ye tıklayın. "501 numaralı oda eklendi." penceresi görünmeli; arkadaki tabloda 501 satırı olmalı. | Yeni oda bilgileri doğrulanarak eklenir ve tabloda anında görünür. |

### 4.3 Rezervasyon Yönetimi

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-17 | ekran_17_rezervasyon_yonetimi.png | "Rezervasyon Yönetimi" (genel görünüm) | Menüden seçin. "Ara:" kutusu (ipucu "No, ad, telefon, oda"), "Ara" ve "Tümünü Göster" butonları; tabloda No, Müşteri, Oda, Giriş, Çıkış, Kişi, Ücret, Durum sütunları ve Aktif/Tamamlandı/İptal Edildi durumları görünmeli. | Tüm rezervasyonlar listelenir; yönetici arama yapabilir. |
| EG-18 | ekran_18_rezervasyon_arama.png | "Rezervasyon Yönetimi" (arama sonucu) | "Ara:" kutusuna "Yılmaz" yazıp "Ara"ya tıklayın. Yalnızca eşleşen satırlar (rez. 1 ve 12) görünmeli. | Ad, telefon, numara veya odaya göre arama yapılır; "Tümünü Göster" listeyi sıfırlar. |
| EG-19 | ekran_19_rezervasyon_duzenle.png | "Rezervasyon Yönetimi" (satır seçili, "Rezervasyonu Düzenle" ve "Rezervasyon Bilgileri" dolu) | Tablodan 5 numaralı rezervasyonu (Mustafa Şahin, 8 gece) seçin. Sol altta düzenleme formu (Ad, Soyad, Telefon, Oda No, Giriş Tarihi, Çıkış Tarihi, Kişi Sayısı; "Güncelle", "İptal Et" butonları), sağda bilgi kutusu görünmeli. Bilgi kutusunda Toplam Ücret yanında indirim yazısı olmalı. | Seçilen rezervasyonun bilgileri yönetici tarafından düzenlenebilir veya rezervasyon iptal edilebilir; çakışma ve kapasite yeniden kontrol edilir. |
| EG-20 | ekran_20_rezervasyon_guncellendi.png | "Rezervasyon Güncellendi" bilgi penceresi | 23 numaralı rezervasyonu seçin, Kişi Sayısı'nı 1 yapıp "Güncelle"ye tıklayın. "23 numaralı rezervasyon güncellendi." ve "Yeni toplam ücret: ..." metni görünmeli. | Güncellemeden sonra gece sayısı ve toplam ücret yeniden hesaplanır. |

### 4.4 Müşteriler

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-21 | ekran_21_musteriler.png | "Müşteriler" | Menüden seçin. "Ara:" kutusu (ipucu "Ad, telefon, rez. no, oda"); tabloda Ad, Soyad, Telefon, Rez. No, Oda, Giriş, Çıkış, Durum sütunları görünmeli. Tekrar gelen müşteri (Ahmet Yılmaz) iki satırda yer almalı. | Müşterilerin geçmiş ve gelecek konaklamaları listelenir; ad, telefon veya numaraya göre aranır. |

### 4.5 Doluluk

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-22 | ekran_22_doluluk_bugun.png | "Doluluk" (bugün) | Menüden seçin. "Tarih:" kutusunda bugünün tarihi, "Göster" butonu; "Doluluk Oranı: %35,0  (7 / 20 oda dolu)" etiketi; "Dolu Odalar (tarih)", "Boş Odalar (tarih)" ve "O Tarihte Otelde Bulunan Müşteriler (tarih)" tabloları görünmeli. | Seçilen tarihteki doluluk oranını, dolu ve boş odaları ve o tarihte otelde kalan müşterileri gösterir. |
| EG-23 | ekran_23_doluluk_baska_tarih.png | "Doluluk" (başka tarih) | "Takvim" ile bugünden yaklaşık 20 gün sonrasını seçip "Göster"e tıklayın. Oran ve tablolar o güne göre değişmeli, çerçeve başlıklarında o tarih yazmalı. | Yönetici ileri veya geri tarihli doluluk durumunu sorgulayabilir. |

### 4.6 Gelir ve İstatistik

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-24 | ekran_24_gelir_istatistik.png | "Gelir ve İstatistik" | Menüden seçin. Altı kart: Toplam Rezervasyon (25), Aktif Rezervasyon (12), Tamamlanan Rezervasyon (11), İptal Edilen Rezervasyon (2), Toplam Gelir (İptaller hariç), En Çok Tercih Edilen Oda Tipi; altında "Oda Tipine Göre Gelir" tablosu (Oda Tipi, Gelir) ve "Gelir Grafiğini Göster" butonu görünmeli. | Rezervasyon sayılarını, toplam geliri, en çok tercih edilen oda tipini ve oda tipine göre geliri gösterir. Tüm değerler verilerden hesaplanır. |

## 5. Hata ve bilgilendirme mesajları

Hata pencerelerinin başlığı "Hata"dır. Her görüntüde mesaj penceresi ile arkadaki ekran birlikte görünsün. Aksi belirtilmedikçe müşteri paneli "Rezervasyon Yap" sekmesi kullanılır.

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-25 | ekran_25_hata_gecersiz_tarih.png | "Hata": hatalı tarih | Giriş Tarihi alanına 31.02.2026 yazıp "Rezervasyon Yap"a tıklayın. Mesaj: "Giriş tarihi geçersiz. GG.AA.YYYY biçiminde geçerli bir tarih girin (ör. 15.11.2026)." | Var olmayan veya yanlış biçimli tarih kabul edilmez; kullanıcıya doğru biçim gösterilir. |
| EG-26 | ekran_26_hata_cikis_giristen_once.png | "Hata": çıkış girişten önce | Giriş bugün+10, Çıkış bugün+8 yazıp "Rezervasyon Yap"a tıklayın. Mesaj: "Çıkış tarihi giriş tarihinden sonra olmalıdır." | Çıkış tarihi girişten önce veya aynı gün olamaz. |
| EG-27 | ekran_27_hata_gecmis_tarih.png | "Hata": geçmiş tarih | Giriş tarihine dünün tarihini, çıkışa bugünü yazın. Mesaj: "Giriş tarihi geçmiş bir tarih olamaz." | Geçmişe rezervasyon yapılamaz (bugün kabul edilir). |
| EG-28 | ekran_28_hata_kapasite_asimi.png | "Hata": kapasite aşımı | Oda No 202 (kapasite 2), Kişi Sayısı 3, geçerli tarihler (bugün+5 / bugün+8) girin. Mesaj: "Kişi sayısı (3) oda kapasitesini (2) aşıyor." | Kişi sayısı oda kapasitesini aşarsa rezervasyon oluşturulmaz. |
| EG-29 | ekran_29_hata_tarih_cakismasi.png | "Hata": tarih çakışması | Oda No 202, Giriş bugün+9, Çıkış bugün+10, 2 kişi. Mesaj: "202 numaralı oda seçilen tarihlerde dolu." (202 numaralı oda bugün+8 / bugün+11 arasında rezerve olduğu için). | Aynı odaya çakışan tarihli ikinci rezervasyon engellenir. Çıkış günü müsait sayıldığından zincirleme rezervasyonlar (EG-07) kabul edilir; iptal edilen rezervasyonlar çakışmaya sayılmaz. |
| EG-30 | ekran_30_hata_olmayan_oda.png | "Hata": olmayan oda numarası | Oda No 999, geçerli tarihler ve bilgilerle "Rezervasyon Yap"a tıklayın. Mesaj: "999 numaralı oda bulunamadı." | Sistemde bulunmayan oda için rezervasyon yapılamaz. |
| EG-31 | ekran_31_hata_olmayan_rezervasyon.png | "Hata": olmayan rezervasyon numarası | "Rezervasyon Sorgula / İptal" sekmesinde Rezervasyon No 999 yazıp "Sorgula"ya tıklayın. Mesaj: "999 numaralı rezervasyon bulunamadı." | Kayıtlı olmayan numara sorgulanamaz; program çökmez. |
| EG-32 | ekran_32_hata_yanlis_yonetici.png | "Hata": yanlış yönetici bilgisi | Yönetici Girişi'nde Kullanıcı Adı admin, Şifre yanlış1 yazıp "Giriş Yap"a tıklayın. Mesaj: "Kullanıcı adı veya şifre hatalı." (Alanlar boşsa mesaj: "Kullanıcı adı ve şifre boş bırakılamaz.") | Yanlış bilgiyle yönetim paneline girilemez; şifre kutusu temizlenir. |
| EG-33 | ekran_33_hata_gecersiz_telefon.png | "Hata": geçersiz telefon (ek doğrulama) | Telefon alanına 12345 yazıp "Rezervasyon Yap"a tıklayın. Mesaj: "Telefon numarası 0 ile başlayan 11 haneli bir sayı olmalıdır (ör. 05321234567)." | Zorunlu alanlar ve biçimler girişte doğrulanır (boş ad için: "Ad boş bırakılamaz."). |
| EG-34 | ekran_34_hata_zaten_iptal.png | "Hata": zaten iptal edilmiş rezervasyon | Sorgulama sekmesinde 9 numaralı rezervasyonu sorgulayın (Durum "İptal Edildi"), "Rezervasyonu İptal Et"e tıklayıp onaylayın. Mesaj: "9 numaralı rezervasyon zaten iptal edilmiş." | İptal edilmiş rezervasyon tekrar iptal edilemez. |
| EG-35 | ekran_35_hata_oda_silinemez.png | "Hata": oda silme engeli (yönetici paneli) | "Oda Yönetimi"nde 202 numaralı odayı seçin, "Sil"e tıklayın ve onaylayın (önce "Silme Onayı": "202 numaralı oda silinsin mi?"). Mesaj: "202 numaralı odanın devam eden veya gelecekteki bir rezervasyonu olduğu için silinemez." | Aktif rezervasyonu olan oda silinemez; veri tutarlılığı korunur. |
| EG-36 | ekran_36_bilgi_sonuc_bulunamadi.png | "Sonuç" bilgi penceresi | "Uygun Oda Ara" sekmesinde geçerli tarihler girin, Oda Tipi suit, Maks. Fiyat 1000 yazıp "Ara"ya tıklayın. Mesaj: "Bu kriterlere uygun oda bulunamadı." | Uygun oda yoksa kullanıcı bilgilendirilir. Aynı pencere başlığı yönetici aramasında "Aramaya uygun rezervasyon bulunamadı." metniyle de görünür. |
| EG-37 | ekran_37_uyari_secim_yok.png | "Uyarı" penceresi | "Uygun Oda Ara" sekmesinde tablodan satır seçmeden "Bu Odayı Seç"e tıklayın. Mesaj: "Lütfen tablodan bir oda seçin." | Gerekli seçim yapılmadan işlem yapılamaz; kullanıcı yönlendirilir. |
| EG-38 | ekran_38_uyari_veri_yukleme.png | "Veri Yükleme Uyarısı" (açılışta) | Önce veriyi yedekleyin (seed zaten `data/yedek/` yedeği alır). `data/rooms.json` dosyasını geçici olarak bozun (ör. içine geçersiz JSON yazın), uygulamayı açın. Mesaj: "rooms.json dosyası bozuk (geçersiz JSON). Boş liste ile devam ediliyor." Görüntüden sonra `python3 seed_data.py --evet` ile veriyi geri yükleyin. | Veri dosyası bozuksa program çökmez; kullanıcı uyarılır ve boş listeyle devam edilir. |

## 6. Ek özellikler

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-39 | ekran_39_ek_oda_tipi_fiyat_filtresi.png | "Uygun Oda Ara" (oda tipi ve fiyat filtresi, dolu sonuç) | Giriş bugün+3, Çıkış bugün+5, Kişi Sayısı 2, Oda Tipi "çift", Min. Fiyat 1600, Maks. Fiyat 1800 yazıp "Ara"ya tıklayın. Tabloda yalnızca bu aralıktaki çift kişilik odalar listelenmeli. | Arama oda tipine ve fiyat aralığına göre daraltılabilir (ek özellik). |
| EG-40 | ekran_40_ek_indirimli_onay.png | "Rezervasyon Onayı" (7+ gece indirimi) | "Rezervasyon Yap" sekmesinde Oda No 405, Giriş bugün+2, Çıkış bugün+10 (8 gece), Kişi Sayısı 4 ve geçerli kişi bilgileriyle "Rezervasyon Yap"a tıklayın. Pencerede "Ara Toplam:", "İndirim (%10, 7+ gece):" ve "Toplam Tutar" satırları görünmeli. | 7 ve daha fazla gecelik konaklamalarda %10 indirim uygulanır; ara toplam, indirim ve ödenecek tutar ayrı gösterilir. |
| EG-41 | ekran_41_ek_sorgu_indirimli_ucret.png | "Rezervasyon Sorgula / İptal" (indirimli Toplam Ücret) | Rezervasyon No 5 (veya 19) için "Sorgula"ya tıklayın. "Toplam Ücret" satırında tutarın yanında "(... indirim)" ifadesi, Durum "Tamamlandı" (19 için "Aktif") görünmeli. | Sorgulamada indirim tutarı da görünür. |
| EG-42 | ekran_42_ek_gelir_grafigi.png | "Oda Tipine Göre Gelir Grafiği" penceresi | "Gelir ve İstatistik"te "Gelir Grafiğini Göster"e tıklayın. Başlıkta "Oda Tipine Göre Gelir" grafiği, X ekseni "Oda Tipi", Y ekseni "Gelir (TL)", çubukların üstünde Türkçe biçimli tutarlar görünmeli. | Oda tipine göre gelir çubuk grafikle görselleştirilir (isteğe bağlı matplotlib özelliği). |
| EG-43 | ekran_43_ek_grafik_devre_disi.png | "Gelir ve İstatistik" (grafik kapalı hâli) | matplotlib veya Tk desteği (Pillow ImageTk) yokken açın: "Gelir Grafiğini Göster" butonu devre dışı (soluk), yanında gri "Grafik için matplotlib (Tk desteğiyle) gerekli; yüklü değil." açıklaması görünmeli. | Opsiyonel kütüphane yoksa program çökmez; grafik özelliği kapanır, diğer tüm ekranlar çalışır. |

Not (grafik): Grafik penceresi için matplotlib'in Tk desteği (Pillow `ImageTk`) gerekir; eksikse `sudo apt install python3-pil.imagetk` ile kurulur ve uygulama yeniden başlatılır. Bu makinede artık kurulu olduğu için EG-42 doğrudan çekilebilir. EG-43 (devre dışı hâl) için matplotlib'i kaldırmaya gerek yoktur; uygulamayı matplotlib yokmuş gibi başlatın: `python3 -c "import sys; sys.modules['matplotlib'] = None; import main; main.main()"`.

## 7. Veri dosyaları (JSON örnekleri)

Bunlar uygulama ekranı değil, metin editörü veya terminal görüntüsüdür. Seed verisi yüklendikten sonra alınır. Telefon ve ad gibi kişisel görünen alanlar örnek (uydurma) veridir.

| No | Dosya adı | Ekran | Durum / Nasıl hazırlanır | Rapordaki açıklama |
|----|-----------|-------|--------------------------|--------------------|
| EG-44 | ekran_44_json_rooms.png | `data/rooms.json` | Dosyanın ilk birkaç kaydı (no, tip, kapasite, gecelik_fiyat alanları). | Odalar JSON biçiminde saklanır; program kapanınca veri kaybolmaz. |
| EG-45 | ekran_45_json_reservations.png | `data/reservations.json` | Birkaç kayıt: id, ad, soyad, telefon, oda_no, giris (GG.AA.YYYY), cikis, kisi_sayisi, toplam_ucret, durum, indirim. Bir iptal ("iptal") ve bir indirimli kayıt içerenleri seçin. | Rezervasyonlar tarih, ücret ve durum bilgisiyle saklanır; gece sayısı kayıtta tutulmaz, tarihlerden hesaplanır. |
| EG-46 | ekran_46_proje_dosya_yapisi.png | Proje klasör yapısı (terminalde `ls` / `tree` çıktısı veya editör dosya ağacı) | main.py, models.py, hotel.py, validators.py, storage.py, seed_data.py, gui/ ve data/ klasörleri görünmeli. | Arayüz (gui/) ile iş mantığının (hotel.py, models.py) ayrı olduğu katmanlı yapıyı gösterir. |

---

## Kontrol listesi (raporun hangi bölümü hangi görselleri kullanır)

| Rapor bölümü | Kullanılacak görseller |
|--------------|------------------------|
| Ana giriş ekranı | EG-01 |
| Müşteri Paneli | EG-02 ... EG-11 |
| Yönetici Giriş Ekranı | EG-12, EG-32 |
| Yönetici Paneli (genel, Özet) | EG-13 |
| Oda yönetimi | EG-14, EG-15, EG-16, EG-35 |
| Rezervasyon yönetimi | EG-17 ... EG-20, EG-21 (Müşteriler) |
| Raporlama ekranları (Doluluk, Gelir ve İstatistik) | EG-22, EG-23, EG-24 |
| Hata ve bilgilendirme mesajları | EG-25 ... EG-38 |
| Ek özellikler | EG-39 ... EG-43 |
| Dosya yapısı (JSON) | EG-44, EG-45, EG-46 |
| Sunum (önerilen kısa seçki) | EG-01, EG-05, EG-07, EG-40, EG-08, EG-12, EG-13, EG-19, EG-22, EG-24, EG-42, EG-29 |

Toplam: 46 görsel (46 satır; sunumda yalnızca seçki kullanılabilir).
