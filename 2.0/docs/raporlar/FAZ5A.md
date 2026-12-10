# Faz 5a raporu: alt haritalar

- **Tarih:** 2026-12-10 (sahibinin gece talimatıyla: "faz 5 bitene kadar durma")
- **Dal ve commit:** `claude/kasif-project-continuation-feb56e` (çalışma kopyası `sleepy-newton-1d052f`); commit
  sahibinin isteğiyle (yarın topluca sorulacak, DURUM)

## Ne yapıldı

Harita artık parçalardan oluşuyor (karar 0005; [ALT_HARITA](../bilesenler/ALT_HARITA.md)). Her parça birkaç anahtar
karenin gördüğü yerin TSDF'i ve dünyada bir taban pozu. Döngü kapama (5b) karelerin yerini düzeltince parçalar yalnız
kaydırılıyor; tek parça haritada bu, bütün karelerin baştan işlenmesi demekti.

```mermaid
flowchart LR
    Z["Zincir"] --> G["Poz grafiği: karenin dünyadaki yeri"]
    G --> A["Açık parça: kare tabana göre işlenir"]
    A -->|"10 kare / zincirin yeni parçası / döngü"| Y["Yeni parça"]
    D["Döngü kapandı (5b)"] --> K["Parçalar üyelerine katı olarak oturtulur"]
    A --> S["Sorgular: durum, engel, uzaklık"]
    K --> S
```

- `kasif.submaps.Atlas`: parçaları açar, kareyi işler, kaydırır (`move`), bütün parçalardan sorgular.
- `kasif.mapping`: tek parça harita değişmedi; alt haritalı harita için iki parça eklendi: kıyının adayları
  (`Map.edges`) ve ortak uzaklık hesabı (`mapping.clearance`, `mapping.Space`). Parçaların başlangıçta ayırdığı yer
  küçük (`SUBMAP_BLOCKS`, ~10 MB; gerekince büyüyor): tek parça haritanınki her parçaya ayrılınca EuRoC'ta bellek
  15 GB'ı aştı (ölçüm sırasında görüldü, düzeltildi).
- Kayıttan harita (`scripts/harita.py`) ve veri testi (`--dongu --harita`) alt haritalı haritayı kullanıyor.

## Bileşenler ve önemli işlevler

| Bileşen | Belge | Önemli işlevler |
|---|---|---|
| Alt haritalar (`kasif.submaps`) | [ALT_HARITA](../bilesenler/ALT_HARITA.md) | `Atlas.add`, `Atlas.move`, `Atlas.state` (temkinli: dolu > boş > bilinmiyor), `Atlas.obstacles` (kıyı birleşik haritada), `Atlas.fused` (ağ ve sarı alan), `rigid_fit` |
| Harita (`kasif.mapping`) | [HARITA](../bilesenler/HARITA.md) | `Map.edges`, `mapping.clearance`, `mapping.Space` |

## Kapı sonuçları

FAZ5B'de (Faz 5'in kapısı tek; iki adım birlikte).

## Ölçümler (25010)

Kabul ölçütü: döngü kapamasız alt haritalı harita, tek parça haritanın ölçülerini vermeli (aynı kareler, aynı yerler;
yalnız parçalara bölünmüş).

Ölçüm (2026-12-10; `veri_testi.py --zincir --olcek --dongu --harita`, bütün veri setleri; sonuç
`data\veri_testi\20261210_043752\zincir.json`): aynı zincirden tek parça harita (Faz 4) ve döngüsüz alt haritalı
harita (10 karelik parçalar). Haritalar gerçeğe ölçekli oturtuldu; küme başına dizilerin ortancası (ETH3D'de gerçek
derinlik yok).

| Küme (dizi) | Doğruluk ortancası (cm): tek / alt | F: tek / alt | Yanlış boş: tek / alt | Yanlış güven (30 cm): tek / alt | Blok: tek / alt |
|---|---|---|---|---|---|
| TUM (14) | 13,6 / 13,7 | %27 / %27 | %6,2 / %6,0 | %1,3 / %1,5 | 3 456 / 6 648 |
| ICL-NUIM (4) | 9,6 / 9,5 | %31 / %30 | %5,2 / %5,1 | %0,1 / %0,1 | 3 368 / 6 066 |
| EuRoC (6) | 29,9 / 30,2 | %13 / %13 | %6,3 / %5,9 | %0,4 / %0,4 | 15 908 / 95 162 |

- **Kabul: geçti.** Dizi dizi doğruluğun farkı en çok 0,4 cm (yalnız insanların yürüdüğü fr3 walking_xyz'de 3,1 cm);
  F, yanlış boş ve yanlış güven bir puan içinde. Kalan küçük farklar küplerin parçadan parçaya farklı ızgaraya
  düşmesinden.
- **Bellek:** parçalar örtüşen yerin küplerini ayrı ayrı tutuyor: blok sayısı 2–6 kat (EuRoC'ta ~950 MB). Voxgraph'taki
  gibi bilinen bedel; uzun uçuşta uzak parçaları diske almak Faz 6'da.

## Plandan sapmalar

- **Parça büyüklüğü:** PLAN "birkaç metrelik yol" diyordu; kural anahtar kare sayısıyla (10 kare: 0,3 m ya da 15°'de
  bir anahtar kare, ~3 m ya da ~150°), çünkü drone yerinde dönerken yol uzamaz ama görüş değişir.
- **Poz grafiğinin düğümü anahtar kare** (Map2SLAM gibi), parça değil (Voxgraph): döngünün düzeltmesi kare kare
  dağılır; parça, üyelerine katı uydurulur.
- **Ağ ve sarı alan birleşik haritadan** (bütün kareler yeniden işlenir): uçuşta gerekmiyor, sorgular parçalardan.

## Bilinen sınırlar ve açık konular

- Parçanın içindeki kayma düzelmez (parça katı; küçük tutuldu).
- Poz grafiğine bağlanmamış parça (köprüsüz zincir parçası) haritaya girmez; döngü sonradan bağlasa da girmez.
- Sorgu her parçaya ayrı; parça yüzleri bulunca yavaşlar (sınır kutusuyla eleme Faz 6'da).

## Sonraki faz

Faz 5b: döngü kapama ([FAZ5B](FAZ5B.md)).
