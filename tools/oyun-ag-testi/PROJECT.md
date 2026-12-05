# Oyun Ağ Testi

Cross-platform Tkinter uygulaması: ISS/konum bilgisi, ağ engeli kontrolleri, ping, DNS ve Ookla Speedtest. Python 3.8+ ve tkinter gerekir.

## GitHub verileri

Uygulama, test hedeflerinin birincil kaynağı olarak bu klasördeki `data/ping_targets.json` dosyasını public GitHub Raw adresinden alır. JSON `schema_version: 1` ve `targets` listesi içerir. Alanlar `name`, `host`, `lat`, `lon` şeklindedir. Adresler/koordinatlar doğrulanır; istek başarısız veya JSON geçersizse uygulamadaki doğrulanmış yedek liste kullanılır. Listeyi güncellemek için JSON dosyasını düzenleyip GitHub'a commit etmek yeterlidir.

ISS logosu için `data/logo_manifest.json` ISS isimleri/aliasları ile dosya adlarını eşler; uygulama yalnızca eşleşen `data/logos/*.png` dosyasını çeker. Görsel dosyası kullanıcı makinesine yazılmaz, Tkinter belleğinde gösterilir. Kaynak dosya hiçbir PAT/API token içermez; bu kaynaklar public raw URL ile sunulur.

## Ağ kontrollerinin sınırları

- Captive portal, HTTPS, ICMP, UDP DNS ve seçili oyun sitelerinin TCP/443 erişimi kontrol edilir. Bu kontroller FortiGate marka/cihaz tespiti yapmaz.
- Oyuna ait hosta ICMP veya TCP/443 yanıtı gelmemesi, oyunun gerçek UDP/TCP portunun engellendiğini tek başına kanıtlamaz.
- Tek probeli traceroute, ara yönlendiricilerin ICMP yanıt önceliğinden etkilenebilir; gecikme kaynağına dair kesin hüküm değildir.
- Ping kalite etiketleri minimum/ortalama değerlerine dayanır; maksimum gecikme ve tam jitter dağılımı ayrıca incelenmelidir.

## Çalıştırma

```bash
python3 oyun_ag_test.py
```

Linux'ta Tkinter yoksa dağıtıma uygun `python3-tk` paketi gerekir. Hız testi gerekirse resmi Ookla CLI indirilir. ISS/konum sorgusu ipinfo.io veya ip-api.com servisine gider.

## Son test kaydı

2026-12-05: Linux Mint 22.3, GUI açılışı ve tam test akışı geçti. İlk sürüm ölçümünde 32 hedef, 8 DNS resolver, HTTPS/Epic/Riot kontrolleri ve Ookla Speedtest çalıştı. Tam yerel test raporu geliştirme makinesinde tutulur; genel IP içermemesi için depoya konmamıştır.
