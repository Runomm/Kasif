# 0010. Rapor biçimi: Markdown rapor ve faz sonu PDF sunumu

- **Durum:** kabul, 2026-11-25
- **Bağlam:** Sahibi projeyi sunacak. Sunumda iki şey bekleniyor: gösterilen kodun ne yaptığını bilmek ve projenin
  akışını görsellerle anlatmak. Ajanların ve sürüm takibinin ise düz metin bir kaynağa ihtiyacı var.
- **Karar:**
  - **Markdown rapor (`2.0/docs/raporlar/FAZn.md`):** kaynak belgedir. Sürümlenir; şemaları Mermaid ile yazılır ve
    GitHub'da çizim olarak görünür.
  - **PDF sunum:** her faz sonunda kapsamlı bir sunum hazırlanır. Görseller, basit konu anlatımı ve örneklerle her
    araç ve önemli işlev açıklanır.
    - Kaynağı HTML'dir; şemalar elle çizilmiş SVG'dir: `2.0/docs/sunum/FAZn.html`.
    - `2.0/scripts/pdf.py` bu dosyayı Edge'in başsız (ekransız) yazdırmasıyla `2.0/docs/raporlar/FAZn.pdf`'e
      çevirir. Ek paket gerekmez.
- **Sonuçlar:**
  - (+) Ajanlar için düz metin, sunum için görsel belge.
  - (+) PDF üretimi için indirme gerekmez.
  - (−) Sunum ayrıca yazılır; Markdown raporla çelişmemesi faz sonunda denetlenir.
  - (−) Edge'in yolu bu bilgisayara özgüdür; başka makinede `pdf.py` içindeki yol güncellenir.
