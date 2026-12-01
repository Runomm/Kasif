# 0008. Ölçüm ve gerçek değer

- **Durum:** kabul, 2026-11-25; ToF maddesi 2026-12-01'de değişti ([0011](0011-kare-secimi-ve-saglamlik.md))
- **Bağlam:** Konum ve harita hatasını ölçmek için gerçek değer lazım. Kalkış tahtası geliştirmede sisteme girdi
  olmayacak; mükemmel bir başa dönüş de garanti edilemez.
- **Karar:**
  - **Kalkış tahtası ölçü aleti olarak:** drone, rotadan önce ve sonra tahtanın üstünde birkaç saniye havada durur.
    Tahtanın ölçtüğü iki konum arasındaki fark gerçek değerdir. Sistem tahtayı kullanmaz; yalnız biz ölçeriz.
  - **Kullanmadan önce doğrulama:**
    - baskı ölçeği cetvelle ölçülür (1.0'da 30 mm tasarlanmış, 28 mm basılmıştı);
    - tekrarlanabilirlik en çok 3 mm olmalı;
    - 10 cm'lik bilinen kaydırmalar ±5 mm içinde ölçülmeli;
    - menzil belirlenir.

    Ön koşul: kamera kalibrasyonu. Beklenen doğruluk, 1 m'den bakınca yaklaşık 0,5–1 cm ve 0,5°.
  - **Veri setleri:** TUM RGB-D, EuRoC MAV ve TartanAir V2. İndirmeden önce boyutlarıyla onay alınır.
  - **ToF yüksekliği:** yalnız ölçüm referansıdır. (2026-12-01: sahibinin kararıyla gerektiğinde harita girdisi de
    olur; bkz. [0011](0011-kare-secimi-ve-saglamlik.md).)
- **Sonuçlar:**
  - (+) Mezurasız ve mükemmel dönüş gerektirmeyen, 6 serbestlik dereceli gerçek değer.
  - (−) Tahtanın menzili küçük (14 × 20 cm'lik tahta için 1,5–2 m). A3 baskı menzili artırır.
