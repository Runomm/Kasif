# Poz grafiği (`kasif.graph`, Faz 5b)

## Ne için

Zincir ([ZINCIR](ZINCIR.md)) her anahtar karenin yerini bir öncekilere göre bulur; küçük hatalar uçuş boyunca birikir
(kayma). Döngü kapama ([DONGU](DONGU.md)) "bu kare, şu eski kareyle aynı yeri görüyor" dediğinde biriken hata ortaya
çıkar. Poz grafiği bütün ölçümleri birlikte tartıp her anahtar karenin yerini yeniden bulur: biriken hata bütün yola
dağılır. Karar 0012: Map2SLAM'in yöntemi.

## Girdi ve çıktı

- **Düğüm:** anahtar karenin pozu (4 × 4, kameradan dünyaya, metre).
- **Yay** (`link`): iki düğüm arasındaki ölçüm: b'nin a'ya göre pozu ve bilgi matrisi (6 × 6; sıra: yer, dönme;
  kovaryansın tersi). Türü: zincir, köprü (parça köprüsü) ya da döngü (yalnız döngü kırılabilir).
- **Çapalar** (dünyanın yukarısı verilince): yükseklik (kameranın zeminden yüksekliği, m), yön ve eğim (kameranın
  dünyadaki yönü, gimbalden; σ radyan).
- **Çıktı** (`optimize`): bütün düğümlerin yeni pozu, zeminin düzeyi ve özet (`Solution`): adım ve aşama sayısı, son
  hata, en büyük yer ve yön değişimi, atılan döngüler.

## Nasıl çalışır

Benzetme: anahtar kareler boncuk, ölçümler yay. Zincirin her ölçümü iki boncuğu bağlar; döngü uzak iki boncuğu bağlar.
Boncuklar bütün yayların gerginliği en aza inecek biçimde yerleşir.

1. **Hata.** Yayın hatası E = Z⁻¹ · A⁻¹ · B (Z ölçülen, A ve B düğümlerin pozu). Hata vektörü: E'nin yeri ve E'nin
   dönmesinin logaritması (eksen-açı); bilgi matrisiyle tartılır. Bilgi matrisi ölçümün güvenini söyler: yerde 2 cm,
   yönde 0,5° belirsizlik (`information`).
2. **Çözüm.** Gauss-Newton (Levenberg-Marquardt sönümlemesiyle): her düğüm kendi çerçevesinde küçük bir adımla (yer
   ve dönme) oynatılır; adımlar, toplam hatayı en çok azaltacak biçimde birlikte bulunur (normal denklemler, seyrek
   matris: her yay yalnız iki düğümü bağlar; scipy'nin seyrek çözücüsü). Sönümleme, adım hatayı artırırsa adımı
   kısaltır. İlk düğüm sabittir (dünya ona bağlı); ona yaylarla bağlı olmayan düğümler çözülmez.
3. **Kırılabilir yay** (GNC-TLS; Yang ve ark. 2020; Map2SLAM ve RiSAM'deki gibi). Yanlış döngü (benzer iki farklı yer)
   haritayı bozar. Döngülerin ağırlığı adım adım bulunur: önce bütün döngüler yumuşak (dışbükey bir işlevle), sonra
   aşama aşama keskinleşir (μ her aşamada 1,4 katı). Zincirle ve öbür döngülerle çelişen döngünün ağırlığı sıfıra
   iner. Sonunda ağırlığı 0,5'in altındaki döngü atılır (Map2SLAM), kalanlar tam ağırlıkla bir kez daha çözülür.
   Her çözüm önce bir önceki ağırlıklarla yapılır (yeni döngü tam ağırlıkla). Sınıflama tutarlıysa (kalan döngülerin
   hepsi tutuyor, atılanlar hâlâ tutmuyor) GNC'ye girilmez. Değilse bütün döngüler baştan değerlendirilir: önce atılan
   bir döngü yeni kanıtla geri gelebilir. GNC'nin her aşaması en çok 5 adım (bir önceki aşamanın çözümünden başlar);
   ağırlıklar oturunca durur. Bunlar olmadan EuRoC'ta (250 düğüm, 40 döngü) GNC her döngüde baştan onlarca aşama
   koşuyordu: dizi saatlerce sürüyordu (2026-12-10).
4. **Çapalar** tek boncuğu dünyaya bağlayan yaylardır:
   - **Yükseklik** (sahibinin kararı, 2026-12-09): kameranın zeminden yüksekliği (ToF + algılayıcının kameraya
     uzaklığı). Bütün uçuşta tek zemin; zeminin düzeyi de çözülür. Faz 4'teki çapa her zincir parçasına ayrı zemin
     koyuyordu (31 Ekim'de 7–11 cm basamak); burada bütün yol tek zemine oturur.
   - **Yön** (sahibinin isteği: pusula): dünyanın yukarısı çevresindeki dönüş.
   - **Eğim** (öneri): yatay eksenler çevresindeki dönüş; gimbal yerçekimine göre dengelenir.
   Çapalar gürbüzdür (Huber): hatası σ'nın 2 katını aşınca doğrusal sayılır; ToF'un eşyanın üstüne düşmesi ya da
   pusulanın bir metal yanında sapması yolu bozmaz.

Neden SE(3), Sim(3) değil: Map2SLAM'in modeli ölçeği keyfî bulur, ölçek yol boyunca kayar; Sim(3) bunu düzeltir.
Nested her pencerenin ölçeğini ayrı (metrik) bulur, ToF da düzeltir: ölçek hatası birikmez, pencereden pencereye
gürültü gibi oynar. Bu gürültü, zincir yayının yerdeki belirsizliğine adımın %10'u olarak girer ([DONGU](DONGU.md)).

Seçilmeyenler:
- **GTSAM** (Map2SLAM'in kütüphanesi): bu makinede kurulu değil, Windows'ta derleme ister (indirme).
- **Open3D'nin poz grafiği:** kurulu ve hızlı; ama çapaları (tek düğümü dünyaya bağlayan, yalnız bir eksendeki yay)
  desteklemiyor ve aykırı döngü için başka bir yöntem kullanıyor (çizgi süreci). Kendi çözücümüz ~300 satır, her
  adımı test ediliyor.

## Önemli işlevler

- `PoseGraph.add`, `link`, `anchor_height`, `anchor_attitude`: grafiği kurar.
- `PoseGraph.optimize(robust)`: çözer; robust kapalıyken bütün döngüler tam ağırlıkla (ölçüm için).
- `PoseGraph.connected()`: ilk düğüme bağlı düğümler (ağırlığı sıfır olmayan yaylarla).
- `edge_terms(a, b, measured)`: yayın hatası ve iki düğüme göre Jakobyenleri (testte sayısal türevle denetleniyor).
- `tls_weight(r², μ)`: GNC-TLS'in ağırlık kuralı.
- `exp_so3`, `log_so3`, `right_jacobian_inv`: dönme hesapları (180°'ye yakında da kararlı).

## Ayarlar

| Sabit | Değer | Etkisi |
|---|---|---|
| `TLS_CHI2` | 16,81 | Döngünün tartılmış hatasının karesi bundan büyükse aykırı (6 serbestlikte χ²'nin %99'u). |
| `GNC_STEP` | 1,4 | GNC'nin her aşamada keskinleşmesi (Yang ve ark.). |
| `KEEP` | 0,5 | Ağırlığı bundan küçük döngü atılır (Map2SLAM). |
| `HUBER` | 2 | Çapaların gürbüzlük sınırı (σ'nın katı). |
| `ITERATIONS`, `STEP_TOL` | 30, 10⁻⁷ | Bir çözümde en çok adım; adım bundan küçükse durur. |
| `STAGE_ITERATIONS`, `SETTLED` | 5, 10⁻³ | GNC'nin aşama başına en çok adımı; ağırlıkların durma eşiği. |

Yayların ve çapaların belirsizlikleri döngü kapamada (`kasif.loop`): [DONGU](DONGU.md), "Ayarlar".

## Hata durumları

- Çapa için dünyanın yukarısı verilmemişse `ValueError`.
- Olmayan düğüme bağlanan yay yok sayılır; ilk düğüme bağlı olmayan düğüm çözülmez, yerinde kalır.
- Adım hatayı azaltmıyorsa sönümleme büyür; çok büyürse (10⁸) çözüm durur, son iyi hâl kalır.

## Testler

`tests/unit/test_graph.py` (yapay yol: 4 × 3 m'lik dikdörtgen, 40 anahtar kare; zincirin her adımı 1° dönük ölçülmüş):
- dönme hesapları: exp ve log birbirinin tersi (180°'ye yakında da); sağ Jakobyenin tersi sayısal türevi tutuyor;
- yayın Jakobyenleri sayısal türevle aynı;
- çelişkisiz zincir olduğu gibi kalır;
- başa dönüş döngüsü kaymayı yola dağıtır: yerlerin hatası 69 cm'den ~1 cm'ye;
- **bilerek yanlış döngü:** dikdörtgenin karşı kenarlarındaki iki kare "aynı yer" denmiş; doğru döngüler varken GNC onu
  atar (yol 15 cm içinde kalır); GNC'siz yol bükülür (hata 3 kattan çok);
- sınıflama tutarlıyken GNC yeniden koşmaz (atılan yanlış döngü atılı kalır, yeni doğru döngü eklenince de); döngünün
  ölçümü düzeltilince geri gelir;
- yükseklik çapası bütün yolu tek zemine oturtur, zeminin düzeyini bulur; eşyanın üstündeki ölçüm (50 cm kısa) yolu
  bozmaz;
- yön ve eğim çapası (pusula, yerçekimi) dönme kaymasını giderir (39° → 2°'nin altı), döngü olmadan da;
- bağsız düğüm çözülmez; çapa yukarı bilinmeden kurulamaz; GNC-TLS'in ağırlık kuralı.

## 25010

- **İşlevsel uygunluk (doğruluk):** veri setlerinde ve kendi uçuşlarımızda döngüden önce ve sonra yolun hatası
  ([DONGU](DONGU.md), "Ölçüm"; FAZ5B).
- **Güvenilirlik (hata toleransı):** yanlış döngü GNC'yle atılır (test); doğrulamasız ve GNC'siz ölçümler FAZ5B'de.
- **Performans verimliliği (kapasite):** bir çözümün süresi (zincir ve her 50 düğümde bir döngü, sentetik; 2026-12-12):

  | Düğüm | 100 | 200 | 400 | 800 | 1600 |
  |---|---|---|---|---|---|
  | Yoğun matrisle (Faz 5) | 1,3 s | 2,2 s | 4,6 s | 11,8 s | — |
  | Seyrek matrisle (Faz 6) | 0,1 s | 0,2 s | 0,5 s | 1,0 s | 3,1 s |

  Yoğun çözüm düğüm sayısının kübüyle büyüyordu: 30 dakikalık bir uçuş (~250 anahtar kare) her döngü kapanışında
  haritayı ~3 s bekletirdi; seyrekle ~0,3 s. Kalan süre çoğunlukla Python'daki terim döngüsü (düğümle doğrusal
  büyür).

## Bilinen sınırlar

- Her döngü kapanışında bütün grafik yeniden çözülür: binlerce düğümde (2 saatin üstü) bir çözüm birkaç saniye.
  Gerekirse: terimlerin hesabını dizilerle toplu yapmak ya da yalnız değişen bölgeyi çözmek.
- Birbirini tutan iki yanlış döngü GNC'yi de geçer: GNC yalnız çelişkiyi yakalar. Bu yüzden döngü önce Nested'le
  doğrulanır ([DONGU](DONGU.md)).
- İkinci dereceden etkiler (dönmenin yere sızması) sağ Jakobyenle hesaplanıyor; çok büyük düzeltmelerde (> 30°) birkaç
  adım daha gerekir.
