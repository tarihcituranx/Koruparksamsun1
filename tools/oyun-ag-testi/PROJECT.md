# Ağ Testi

## Speedtest CLI

ISS ve konum bilgisi uygulama açılır açılmaz arka planda tespit edilir; test başlatmayı beklemez. Test akışında ağ değişikliği ihtimaline karşı tekrar sorgulanır. Aktif Wi-Fi için SSID, WPA güvenliği, kanal ve frekans bandı da işletim sisteminin ağ aracından okunup üst satırda gösterilir; şifreli ağ 🔑, açık ağ 🔓 simgesiyle belirtilir.

Uygulama önce `PATH` içindeki resmi Ookla `speedtest` komutunu bulup `--version` çıktısıyla doğrular. Bulamazsa Ookla'nın `install.speedtest.net/app/cli/` adresindeki resmi portable paketi indirir. Her hız testi öncesinde bulunan CLI sürümü raporlanır ve resmi kararlı paket URL'si kontrol edilir; kurulu sürüm bilinen resmi paket sürümünden eskiyse uygulama kendi kopyasını günceller. İndirilen uygulama verileri taşınabilir indirme klasöründe değil, kalıcı kullanıcı veri dizininde tutulur: Windows `%LOCALAPPDATA%/OyunAgTesti`, macOS `~/Library/Application Support/OyunAgTesti`, Linux `$XDG_DATA_HOME/oyun-ag-testi` veya `~/.local/share/oyun-ag-testi`. Sistem genelindeki paketlere yönetici izniyle müdahale etmez.



Cross-platform Tkinter uygulaması: ISS/konum bilgisi, ağ erişim kontrolleri, ping, DNS, Ookla Speedtest ve oyun sunucusu ölçümleri. Pencere ve yazılar ekran çözünürlüğüne göre başlangıçta ölçeklenir. Python 3.8+ ve tkinter gerekir.

## GitHub veri kaynakları

Uygulama, test hedeflerinin birincil kaynağı olarak `data/ping_targets.json` dosyasını public GitHub Raw adresinden alır. JSON `schema_version: 1` ve `targets` listesi içerir; her hedef `name`, `host`, `lat`, `lon` alanlarını taşır. Adresler ve koordinatlar doğrulanır. İstek başarısız veya JSON geçersizse uygulama içindeki doğrulanmış yedek listeyi kullanır. Listeyi değiştirmek için JSON'u düzenleyip GitHub'a commit etmek yeterlidir.

ISS logosu `data/logo_manifest.json`; oyun ve DNS logoları `data/service_logo_manifest.json` ile eşleştirilir. Uygulama yalnızca gerekli PNG'leri GitHub Raw'dan belleğe alır, diske kaydetmez. Oyun ve DNS sağlayıcılarının eşleşen ikonları ping/DNS tablolarında gösterilir. Uygulama simgesi `data/ag_testi_icon.png` dosyasından yüklenir. Servis ikonları Simple Icons CC0 kaynağından rasterize edilmiştir; atıf `data/SERVICE_LOGO_ATTRIBUTION.md` içindedir. Kodda PAT/API token yoktur.

Hata ve çalışma günlükleri kalıcı kullanıcı veri dizininde `logs/ag_testi.log` dosyasına yazılır (1 MB x 4 döngü). IP/MAC, e-posta, ISS/konum, SSID, kullanıcı dizini ve token benzeri değerler diske yazılmadan temizlenir. Gelişmiş > Sistem & Günlük bölümündeki düğme temizlenmiş günlüğü panoya kopyalar.

Pencere boyutu, yazı tipi ve tablo ölçüleri etkin ekran çözünürlüğüne göre açılışta ölçeklenir. Wi-Fi satırı SSID, WPA tipi, kanal ve bant bilgisini verir; Linux, VPN arayüzü varsayılan rotada olsa bile NetworkManager `nmcli` veya yedek olarak `iw` ile fiziksel Wi-Fi bağlantısını arar.

## Ağ kontrollerinin sınırları

- Captive portal, HTTPS, ICMP, UDP DNS ve Epic/Riot TCP/443 erişimi kontrol edilir. Bu kontroller FortiGate marka/cihaz tespiti yapmaz.
- Oyuna ait hosta ICMP veya TCP/443 yanıtı gelmemesi, oyunun gerçek UDP/TCP portunun engellendiğini tek başına kanıtlamaz.
- Tek probeli traceroute, ara yönlendiricilerin ICMP yanıt önceliğinden etkilenebilir; gecikme kaynağı hakkında kesin hüküm değildir.
- Ping kalite etiketi minimum/ortalama değerlerine dayanır; maksimum gecikme ve tam dağılımı ayrıca incelenmelidir.

## Çalıştırma

```bash
python3 oyun_ag_test.py
```

Linux'ta tkinter yoksa `python3-tk` paketi gerekir. Hız testi gerekirse resmi Ookla CLI indirilir. ISS/konum sorgusu ipinfo.io veya ip-api.com servisine gider.

## Test kaydı

2026-12-05: Linux Mint 22.3'te GUI ve tam akış çalıştırıldı. 32 hedef GitHub Raw'dan yüklendi; ISS logosu eşleşip GUI'de bellekte gösterildi. Ağ engel kontrolleri, DNS ve Ookla Speedtest tamamlandı. Tam yerel test raporu geliştirme makinesinde tutulur, genel IP maskelidir ve depoya eklenmemiştir.

2026-12-05 son güncelleme doğrulaması: Python derleme kontrolü geçti. Linux Mint 22.3'te aktif Wi-Fi `nmcli` ile okundu; VPN rotası senaryosu için `iw` yedeği eklendi. 16 oyun/DNS ikonu GitHub Raw'dan belleğe yüklendi ve tablo hücresinde gösterildi. ISS logosu eşleme manifesti önceden paralel yüklenerek canlı kontrolde logo yaklaşık 1 saniyede geldi. 1920×1080 ekranda ölçek 1.50 olarak hesaplandı. Gizlenmiş arayüz duman testinde log dosyasında IP, SSID ve kullanıcı dizini sızıntısı bulunmadı.
