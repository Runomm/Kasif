# Kâşif

DJI Mini 3 drone'unun kamerasından derinlik, konum ve harita çıkaran yer istasyonu.

| Klasör | İçerik |
|---|---|
| [2.0/](2.0/) | Sıfırdan yazılan yeni sistem: kod, belgeler, testler. Kurulum: [2.0/README.md](2.0/README.md) |
| `1.0/` | Eski sistem; yalnız arşiv (özel depoda; public kopyaya girmez) |

- **Plan ve mimari:** [2.0/docs/PLAN.md](2.0/docs/PLAN.md)
- **Güncel durum:** [2.0/docs/DURUM.md](2.0/docs/DURUM.md)
- **Faz raporları (Markdown ve PDF):** [2.0/docs/raporlar/](2.0/docs/raporlar/)
- **Yapay zekâ ajanları için başlangıç:** [AGENTS.md](AGENTS.md)

## Lisans

Kâşif'in kodu [Apache 2.0](LICENSE) lisanslıdır.

Derinlik ve konum için [Depth Anything 3](https://github.com/ByteDance-Seed/Depth-Anything-3) (ByteDance Seed)
kullanılır. DA3'ün kodu Apache 2.0; Kâşif'in kullandığı
[DA3NESTED-GIANT-LARGE-1.1](https://huggingface.co/depth-anything/DA3NESTED-GIANT-LARGE-1.1) ağırlıkları ise
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), yani yalnız ticari olmayan kullanıma açık.
Ağırlıklar bu depoda yok; Hugging Face'ten indirilir ve kendi lisanslarına tabidir. Bu yüzden Kâşif bu modelle
ticari amaçla kullanılamaz.

> Lin, H., Chen, S., Liew, J. H., Chen, D. Y., Li, Z., Shi, G., Feng, J. ve Kang, B. (2025). Depth Anything 3:
> Recovering the visual space from any views. arXiv:2511.10647.

Android köprüsü DJI Mobile SDK'yı kullanır; SDK kendi koşullarına tabidir ve derlemek için bir DJI uygulama
anahtarı gerekir (depoda yok).
