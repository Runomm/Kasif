# ISO/IEC 25010 değerlendirmesi (Faz 6'nın sonunda)

- **Tarih:** 2026-12-12
- **Kapsam:** bütün sistem (Faz 0–6A): yer istasyonu (`2.0/src/kasif`), köprü (`2.0/android_bridge`), belgeler ve
  testler. Hedefler ve ölçüler [KALITE.md](../KALITE.md)'de; bu belge her birinin bugünkü değerini ve kaynağını yazar.
- **Yöntem:** ISO/IEC 25040'ın adımları kısaca: istekler (KALITE) → ölçüler (ISO/IEC 25023'ün karşılıkları) → ölçüm
  (testler, veri setleri, kayıtlar) → yargı. Bu bir öz değerlendirmedir; sertifika için yetkili bir kurumun
  değerlendirmesi gerekir (KALITE).
- **Sınır:** gerçek uçuşla ölçülmesi gerekenler (6B) henüz yok; onlar "uçuşta ölçülecek" diye yazıldı.

Yargılar: **geçti** (eşik tutuyor), **taban çizgisi** (eşik henüz sayıya bağlanmadı; değer ölçüldü), **kaldı**,
**uygulanmadı** (gerekçesiyle), **uçuşta ölçülecek**.

## Özet

| Özellik | Yargı | Kısaca |
|---|---|---|
| İşlevsel uygunluk | taban çizgisi | Konum ve harita hatası veri setlerinde ve iki uçuşta ölçüldü; eşik önerileri sahibinin kararında |
| Performans verimliliği | geçti | 3 karelik pencere p95 0,55 s, bellek 4,38 GB; canlıda gecikme %95'te 2,4 s; uzun uçuşta poz grafiği ve bekçinin sorgusu artık patlamıyor |
| Uyumluluk | geçti | Sözleşme 3 testleri (Python ve Kotlin), bütün kayıtlar okunuyor |
| Etkileşim yeteneği | geçti (bir ölçü uygulanmadı) | Uyarı ve durum testleri geçiyor; arayüz tehlikeli komut yollamıyor |
| Güvenilirlik | geçti | 2 saatlik kayıtta 0 çökme; GPU süreci ≤ 10 s'de yeniden başlıyor; uzun oturumda bellek ve döngü adımı büyüyor (sınır yazıldı) |
| Bilgi güvenliği | geçti | Kimlik doğrulama ve her mesajın imzası; anahtar ve oda görüntüsü depoda yok |
| Bakım yapılabilirlik | geçti | ruff ve mypy 0 uyarı, kapsam %97,33, her bileşenin belgesi var |
| Esneklik | geçti (kısmen ölçüldü) | Motor arayüzü, kilit dosyası; dış mekânda harita boyutu ölçüldü (Faz 4) |
| Emniyet | geçti (masada) | Her tetik hata enjeksiyonuyla denendi; uçuşta ölçülecek |

## 1. İşlevsel uygunluk (tamlık, doğruluk, uygunluk)

İstek: konum ve harita doğru.

| Ölçü | Değer | Kaynak | Yargı |
|---|---|---|---|
| Yolun konum hatası (ATE), veri setleri, döngü kapamayla | TUM 8,1 cm; ICL-NUIM 9,7; ETH3D 11,1; EuRoC 23,9 (ortanca) | FAZ5B | taban çizgisi; önerilen eşikler (TUM ≤ 10, ICL ≤ 12, ETH3D ≤ 15, EuRoC ≤ 30 cm) sahibinin kararında |
| Döngünün ATE'yi kötüleştirmemesi | döngü bulunan hiçbir dizide kötüleşmedi | FAZ5B | geçti (öneri: en çok 1 cm) |
| Yanlış yer döngüsü | EuRoC dışında 0 | FAZ5B | taban çizgisi (öneri: 0) |
| Başa dönüş hatası (tahtayla), D uçuşu | 1,86 m (Faz 3) → döngüyle 0,60 m (yön sınırı 10° ile; sahibinin kararında) | FAZ3, FAZ5B | taban çizgisi |
| Haritanın gerçek yüzeye uzaklığı (ortanca) | TUM 9,1 cm; ICL-NUIM 10,3; EuRoC 30,5 | FAZ4A | taban çizgisi |
| Yanlış boş (gerçekte dolu küp boş görünüyor) | %4,2–6,1 | FAZ4B | taban çizgisi |
| Yanlış güven (engel 30 / 50 cm içinde sanılandan yakın) | %0–1 | FAZ4C | taban çizgisi |
| Hız ve yatay denetimleri (Faz 6) | yapay sıçramada tutmuyor; eski kayıtlarda devre dışı, sonuçlar aynı | birim testleri | geçti (uçuşta ölçülecek) |

Not: hayalet küp sayısının yerine yanlış boş ve yanlış güven ölçüldü (Faz 4b–c); ikisi de güvenlik açısından aynı
soruyu sorar.

## 2. Performans verimliliği (zaman davranışı, kaynak kullanımı, kapasite)

İstek: sistem yetişir.

| Ölçü | Eşik | Değer | Kaynak | Yargı |
|---|---|---|---|---|
| 3 karelik pencerenin süresi (p95) | ≤ 0,7 s | 0,55 s (ortanca 0,52 s; ışın kolu budandı) | `test_nested.py`, MOTOR | geçti |
| En yüksek ekran kartı belleği | ≤ 7 GB | 4,38 GB ayrılan, 5,07 GB tutulan | `test_nested.py` | geçti |
| Karenin haritaya girdiği andaki yaşı, canlı (%95) | — (emniyet: 2 s'de yavaşla, 5 s'de dur) | 2,4 s (ortanca 1,4 s, en çok 3,8 s; 31 Ekim, gerçek hızda; önce 5,5–6,1 s) | ISTASYON, FAZ6A | taban çizgisi |
| Harita belleği | taban çizgisi | anahtar kare başına ~10 MB (çoğu alt haritaların TSDF küpleri); uzun oynatmada 1010 karede en çok 10,4 GB; motor süreci 2,2 GB, ekran kartı 5,3 GB sabit | ALT_HARITA, uzun oynatma | taban çizgisi |
| Poz grafiğinin çözümü (kapasite) | — | 800 düğümde 1,0 s (önce 11,8 s) | POZ_GRAFIGI | taban çizgisi |
| Emniyetin uzaklık sorgusu (kapasite) | — | her kareden sonra 0,2–0,8 s, parça sayısıyla büyümüyor (önce 26 parçada 4,6 s); döngüden sonraki ilk sorgu 27 parçada 0,86 s | ALT_HARITA | taban çizgisi |

## 3. Uyumluluk (birlikte var olma, birlikte çalışabilirlik)

İstek: köprüyle ve kayıtlarla çalışır.

| Ölçü | Değer | Yargı |
|---|---|---|
| İletişim sözleşmesi testleri | Python 72 test (`test_protocol.py`), Kotlin 12/12 (`ProtocolTest.kt`); aynı örnek değerler iki tarafta | geçti |
| Sahte köprüyle uçtan uca | 23 test (`test_live.py`): imza, yeniden bağlanma, kayıp kare | geçti |
| Kayıt okuma | bütün kayıtların bütün satırları sözleşmeye uyuyor (`test_recordings.py`) | geçti |

Not: sözleşme 3 eski köprüyle (2.0.1) bağlanmaz; köprü 3.0.0 telefona kurulmalı (6B'nin ilk adımı).

## 4. Etkileşim yeteneği (tanınabilirlik, öğrenilebilirlik, işletilebilirlik, kullanıcı hatasından koruma, kullanıcı yardımı, kendini açıklama)

İstek: operatör olanı anlar; yanlış komuttan korunur.

| Ölçü | Değer | Yargı |
|---|---|---|
| Uyarı ve durum testleri | öğütler 7, arayüz 12, emniyet 20 test | geçti |
| Tehlikeli komut için onay | arayüz komut yollamıyor (kalkış, iniş, sanal çubuk yok); tek otomatik komut gimbal taraması | uygulanmadı: otonom uçuşla gerekecek |
| Kendini açıklama | her bulgu Türkçe bir cümle ve nedeniyle ("Harita 2,5 s geride: yavaşla.") | geçti |

## 5. Güvenilirlik (hatasızlık, erişilebilirlik, hata toleransı, kurtarılabilirlik)

İstek: çökmeden sürer, toparlanır.

| Ölçü | Eşik | Değer | Yargı |
|---|---|---|---|
| 2 saatlik kayıt oynatmada çökme | 0 | 0 (31 Ekim × 10 tur: 118 dk kayıt, 1010 anahtar kare, 312 döngü; 4 kat hızda; motor hatası 0) | geçti |
| GPU süreci çökünce yeniden başlama | ≤ 10 s | kapıda eşiğin içinde (2026-12-12; ölçüm 2026-12-05: 8,6–9,1 s; sahibi 11,0 s'yi de kabul etmişti, 2026-12-09) | geçti |
| Bağlantı kopmasında veri kaybı | yok | kayıt sürer, kaynak yeniden bağlanır, eski komut atılır (`test_live.py`, `test_live_recording.py`) | geçti |
| Motor hatası, beklenmeyen hata | hat ayakta kalır | motor hatası kareyi atlar; beklenmeyen hata "dur" olarak görünür (`test_station.py`) | geçti |

## 6. Bilgi güvenliği (gizlilik, bütünlük, inkâr edilemezlik, hesap verebilirlik, kimlik doğruluğu, direnç)

İstek: izinsiz komut ve sızıntı yok.

| Ölçü | Değer | Yargı |
|---|---|---|
| Köprüde kimlik doğrulama | ortak anahtarla sorgu-yanıt (sözleşme 2); yalnız yerel ağ | geçti |
| Mesajların bütünlüğü (Faz 6) | her satır ve video karesi oturum anahtarıyla imzalı; değiştirilen, yeniden oynatılan, ters yönden gelen satır ve sahte kare reddediliyor (testler) | geçti |
| DJI ve köprü anahtarı, oda görüntüsü depoda yok | koruma testi (`test_protection.py`) | geçti |
| Model ağırlığı doğru | SHA-256 (`test_environment.py`) | geçti |

## 7. Bakım yapılabilirlik (modülerlik, yeniden kullanılabilirlik, analiz edilebilirlik, değiştirilebilirlik, test edilebilirlik)

| Ölçü | Eşik | Değer | Yargı |
|---|---|---|---|
| `ruff` ve `mypy --strict` uyarısı | 0 | 0 (ruff; mypy --strict, 43 kaynak dosya) | geçti |
| Satır ve dal kapsamı | ≥ %90 | %97,33 (satır ve dal birlikte; pytest-cov) | geçti |
| Belgeli bileşen oranı | %100 | her modülün bileşen belgesi var (Faz 6: ISTASYON, EMNIYET, UYARI, ARAYUZ; FARK, ZINCIR, MOTOR, POZ_GRAFIGI güncellendi) | geçti |

## 8. Esneklik (uyarlanabilirlik, ölçeklenebilirlik, kurulabilirlik, değiştirilebilirlik)

| Ölçü | Değer | Yargı |
|---|---|---|
| Derinlik motoru arayüzü | sahte motor ve Nested aynı arayüzden; arayüz testleri geçiyor | geçti |
| Kilit dosyasıyla kurulum | README'nin adımları; Faz 6'da scipy eklendi. Sıfırdan kurulum bu fazda yeniden denenmedi | kısmen |
| Dış mekânda harita boyutu | Faz 4'te ölçüldü (HARITA) | taban çizgisi |

## 9. Emniyet (işletim kısıtı, risk tanımlama, güvenli durma, tehlike uyarısı, güvenli entegrasyon)

İstek: tehlikede durur ve uyarır.

| Ölçü | Eşik | Değer | Yargı |
|---|---|---|---|
| Düşük güvende, gecikmede, bağlantı kaybında, IMU şüphesinde dur ve uyar | her tetik hata enjeksiyonuyla denenmiş | birim testlerinde her tetik; bütün hatla görüntü kaybı, köprü kapanması, harita gecikmesi, IMU şüphesi (`test_safety_faults.py`) | geçti (masada) |
| Hız ve irtifa sınırı | — | otonomda "yavaşla" 0,3 m/s; ToF 0,7 m'de uyarı, otonomda alçalma yasağı; DJI'ın kendi korumaları sürer | geçti (masada) |
| Güvenli durma | — | otonomda dur komutu köprüye gider ve onaylanır (sahte köprü); köprünün bekçisi bağlantı kopunca sanal çubuğu sıfırlar | geçti (masada) |
| Gerçek uçuşta yanlış alarm | — | — | uçuşta ölçülecek (UCUS_PLANI) |

## Uygulanmayan alt özellikler

KALITE'deki gerekçelerle: inkâr edilemezlik (tek operatör; sözleşme 3'ün imzası ortak anahtarlı HMAC, iki taraf da
aynı anahtarı bildiği için kimin imzaladığını kanıtlamaz; amacı bütünlük) ve kullanıcı ilgisi. Ek olarak bu fazda:
"tehlikeli komut için onay" (arayüzde tehlikeli komut yok).

## Sonuç

Sistem, uçuş istemeyen bütün ölçütlerde hedefini tutuyor ya da taban çizgisi ölçülmüş durumda. Kapı geçti (551
test, kapsam %97,33). Faz 6'da bulunup düzeltilen beş sorunun dördü performansla ilgiliydi (OpenBLAS, ışın kolu,
poz grafiğinin yoğun çözümü, bekçinin harita sorgusu); beşincisi emniyetle (yollanamayan dur komutu). İkisi (poz
grafiği, harita sorgusu) uçuş uzadıkça büyüyen türdendi; ancak uzun oynatma ve yapay odada parça sayısını büyütmek
onları gösterdi.

Açık kalanlar:
- **Uçuşta ölçülecekler** (6B, [UCUS_PLANI](../UCUS_PLANI.md)): canlı köprü 3.0.0, emniyetin gerçek uçuştaki yanlış
  alarmları, hız ve yatay denetimleri, DJI'ın refleksleri.
- **Eşikler:** Faz 5'in önerdiği konum eşikleri ve Faz 6'nın başlangıç eşikleri sahibinin kararında.
- **Uzun oturum:** bellek anahtar kare başına ~10 MB, döngü adımı grafikle uzuyor (30 dakikalık uçuşa yetiyor).
