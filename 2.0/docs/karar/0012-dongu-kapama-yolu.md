# 0012. Döngü kapamanın yolu: Map2SLAM'in yöntemi, göz olarak Nested

- **Durum:** kabul, 2026-12-07 (sahibinin kararı: "A yolundan devam edelim")
- **Bağlam:** Sahibi döngü kapama için LingBot-Map 2.0'ı düşünüyordu. İnceleme
  ([inceleme/LINGBOT_MAP2SLAM.md](../inceleme/LINGBOT_MAP2SLAM.md); sade anlatımı
  [inceleme/DONGU_KAPAMA.pdf](../inceleme/DONGU_KAPAMA.pdf)) şunu gösterdi:
  - LingBot-Map 2.0'ın geçmişi yeniden yorumlayarak kaymayı düzelten parçası (GCR) yayımlanmadı; indirilebilen 2.0 yalnız
    ileriye akar, döngü kapamaz.
  - Map2SLAM döngü kapamayı LingBot-Map 1.0'ın çevresine kurduğu düzenle yapıyor: parmak izi, benzer eski kareyi
    bulma, iki karelik çifte kontrol, kırılabilir yaylı poz grafiği. Linux ve 24 GB'lık kart istiyor; bu makinede olduğu
    gibi çalışmaz.
  - Map2SLAM'in ölçümü: çifte kontrolsüz döngü, hiç döngü kapamamaktan 5 kat kötü (KITTI'de 15 m'ye karşı 72 m);
    kırılabilir yaylar ayrı bir dizide 36 m'yi 4,5 m'ye indirdi.
  - Bu yöntem PLAN'daki Faz 5 tasarımıyla (karar 0005, 0011) aynı.
  - Seçenekler: A, Map2SLAM'in yöntemi ve göz olarak Nested; B, LingBot-Map'i göz yapmak; C, önce LingBot-Map 1.0'ı
    kendi verimizde karşılaştırmak (indirme ister).
- **Karar:**
  - Faz 5 yol A ile yapılır: Map2SLAM'in yöntemi, göz olarak Nested. Yeni model yok; karar 0003 değişmez.
  - Adımlar (başlangıç tasarımı; eşikler Map2SLAM'in değerlerinden başlar, veriyle ayarlanır):
    1. Parmak izi: Nested'in omurgasının ara katmanından, eğitimsiz bir toplamayla anahtar kare başına bir vektör;
       döngülü veri seti dizilerinde doğru adayın bulunma oranı ölçülür.
    2. Aday: yeterince eski karelerden (zaman ve yolla: ör. 30 s ve 3 m; Map2SLAM'deki gibi anahtar kare sayısıyla
       değil, çünkü drone dururken anahtar kare gelmez); gimbale göre bakış ve telemetrinin kaba yeri de uymalı.
       - **Güncelleme (2026-12-14, sahibinin kararı):** yaş kuralı yalnız aynı zincir parçasındaki adaylara
         uygulanır. Kopan zincirin öbür parçasındaki kareler beklemeden aday olur: kuralın gerekçesi ("yakın geçmiş
         zincirle zaten bağlı") yalnız aynı parçada doğru. Zincir koptuğunda geri bakış böylece hemen bağlanabilir.
    3. Çifte kontrol: yeni kare ve aday Nested'e iki karelik pencereyle; iki yönlü derinlik tutarlılığı (Map2SLAM:
       %10 içinde, iki yönde ≥ %40); ek olarak yön (gimbal), dikey (barometre, ToF) ve en küçük paralaks (Map2SLAM'de
       yok: neredeyse aynı yerden çekilmiş iki kare kolayca geçer).
    4. Kırılabilir yaylı poz grafiği: aykırı döngünün ağırlığı kademeli sıfıra iner (GNC-TLS); ölçek de düzelir.
    5. Düzeltme anahtar karelerden ara karelere orantılı yayılır; alt haritalar kaydırılır (karar 0005, 5a–5b).
  - C (LingBot-Map 1.0 karşılaştırması) şimdi yapılmaz: indirme gerekiyor (model 4,63 GB, ortam ~3–4 GB), sahibi mobil
    veriden çalışıyor. İstenirse sonra.
  - Faz sırası değişmez: önce Faz 4 (harita), sonra Faz 5.
- **Sonuçlar:**
  - (+) 8 GB'a sığar, Windows'ta çalışır, metre ölçeği ve drone'un algılayıcıları korunur.
  - (+) Map2SLAM'in denenmiş eşikleri ve ölçülmüş dersleri başlangıç noktası.
  - (−) Parmak izini ve poz grafiğinin çözücüsünü kendimiz kuracağız (Map2SLAM'in parmak izi başlığı LingBot'a özel
    ve GPL-3.0; GTSAM bu makinede kurulu değil ve kurulması indirme ister).
  - (−) LingBot'un uzun hafızasından ve her karede sonuç vermesinden yararlanılmaz.
