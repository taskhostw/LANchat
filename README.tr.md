# LAN Chat

[![CI](https://github.com/taskhostw/lan-chat/actions/workflows/ci.yml/badge.svg)](https://github.com/taskhostw/lan-chat/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

Yerel ağınız için **doğrulamalı dosya aktarımı** olan, küçük, uçtan uca (peer-to-peer) bir terminal sohbet uygulaması.
Sunucu yok, hesap yok, üçüncü parti paket yok: bir taraf dinler, diğeri bağlanır, konuşursunuz.

> 🇬🇧 English documentation: [README.md](README.md)

## Özellikler

- LAN üzerinde TCP ile **birebir sohbet** (varsayılan port `54321`).
- Yerel dosya seçici (`/dosya`) veya yol vererek (`/dosya C:\klasor\dosya.zip`) **iki yönlü dosya gönderimi**.
- **Bütünlük kontrolü**: her dosya SHA-256 özetiyle gelir; bozuk veya yarım kalan dosya reddedilir ve kaydedilmez.
- **Güvenli tasarım**: gelen dosya adları temizlenir (klasör dışına yazma ve Windows'un ayrılmış adları engellenir),
  var olan dosyaların üzerine yazılmaz (`dosya (1).uzanti`), veri önce `.part` dosyasına yazılır.
- **Terminal güvenliği**: karşı taraftan gelen mesajlardaki kontrol karakterleri temizlenir.
- **Büyük dosyalar** 64 KiB parçalarla akıtılır; bellek kullanımı dosya boyutundan bağımsızdır.
- **Sıfır bağımlılık**: yalnızca standart kütüphane (`tkinter` sadece isteğe bağlı dosya penceresi için).
- Ayarlar proje klasörünün dışında, kullanıcıya özel saklanır.

## Hızlı başlangıç

### Seçenek A: Windows çalıştırılabilir dosyası

[Releases](../../releases) sayfasından `lanchat.exe` dosyasını indirip çalıştırın. Python gerekmez.

### Seçenek B: Kaynak koddan

Python 3.9+ gerekir.

```bash
git clone https://github.com/taskhostw/lan-chat.git
cd lan-chat
python -m lanchat
```

Windows'ta `run.bat` dosyasına çift tıklamanız da yeterlidir.

### İki bilgisayarı bağlama

1. **A** bilgisayarında **`1. Sunucu Ol`** seçeneğini seçin. Adresini gösterir, örneğin `192.168.1.20:54321`.
2. **B** bilgisayarında **`3. Ayarları Düzenle`** ile A'nın IP adresini bir kez girin, sonra **`2. İstemci Ol`** seçin.
3. Sohbet edin. Dosya göndermek için `/dosya` yazın.

İki makine de aynı ağda olmalı ve sunucu tarafında güvenlik duvarı portu açmalıdır
(Windows ilk çalıştırmada sorar; *özel ağlar* için izin verin).

## Komutlar

| Komut            | Ne yapar                                   |
| ---------------- | ------------------------------------------ |
| `/dosya`         | Dosya seçici açar ve seçileni gönderir     |
| `/dosya <yol>`   | Verilen dosyayı gönderir                   |
| `/yardim`        | Komut listesini gösterir                   |
| `exit`           | Sohbetten çıkıp ana menüye döner           |

Gelen dosyalar varsayılan olarak `~/Downloads/LANChat` klasörüne kaydedilir
(**Ayarları Düzenle** ile değiştirilebilir).

## Yapılandırma

Ayarlar kullanıcı profilinizdeki bir JSON dosyasında tutulur:

| Platform      | Konum                                     |
| ------------- | ----------------------------------------- |
| Windows       | `%APPDATA%\LANChat\config.json`           |
| Linux / macOS | `~/.config/LANChat/config.json`           |

Konumu `LANCHAT_CONFIG` ortam değişkeniyle değiştirebilirsiniz.

```json
{
    "nickname": "ayse",
    "target_ip": "192.168.1.20",
    "port": 54321,
    "download_dir": "C:\\Users\\ayse\\Downloads\\LANChat"
}
```

## Nasıl çalışır

Dosya gönderen taraf önce dosyanın SHA-256 özetini hesaplar ve `{ad, boyut, sha256}` bilgisini yollar. Alan taraf adı
temizler, `ad.part` dosyası açar, gelen 64 KiB'lık parçaları yazarken özeti de günceller. Boyut ve özet tutarsa `.part`
dosyası asıl adına çevrilir; tutmazsa silinir ve kullanıcıya hata gösterilir.

Tüm trafik tek bir TCP akışında, uzunluk önekli paketlerle taşınır:

```text
[ TÜR : 1 bayt ][ UZUNLUK : 4 bayt, big-endian ][ VERİ : UZUNLUK bayt ]
```

| Tür | Ad          | İçerik                                    |
| --- | ----------- | ----------------------------------------- |
| 1   | `CHAT`      | UTF-8 metin                               |
| 2   | `FILE_META` | JSON `{"name", "size", "sha256"}`         |
| 3   | `FILE_DATA` | bir dosya parçasının ham baytları         |

Paket boyutları sınırlıdır (metin/üst veri için 64 KiB, dosya parçası için 1 MiB); kötü niyetli bir taraf alıcının
sınırsız bellek ayırmasını sağlayamaz. `sha256` alanı isteğe bağlıdır, bu sayede protokol uygulamanın önceki
sürümleriyle uyumludur.

## Proje yapısı

```text
lan-chat/
├── lanchat/
│   ├── __main__.py   # python -m lanchat giriş noktası
│   ├── cli.py        # menü, komut döngüsü, dosya penceresi (tek arayüz kodu)
│   ├── session.py    # ChatSession: alıcı thread, yönlendirme, gönderim
│   ├── transfer.py   # dosya adı güvenliği, FileReceiver, send_file
│   ├── protocol.py   # paket çerçeveleme ve thread-safe Connection
│   ├── network.py    # dinleme / bağlanma / yerel IP bulma
│   └── config.py     # kullanıcıya özel ayarlar
├── tests/            # pytest (gerçek loopback TCP, büyük dosya, kötü niyetli taraf)
├── scripts/          # build_exe.ps1 (PyInstaller)
├── .github/workflows # CI ve sürüm otomasyonu
├── run.bat           # Windows başlatıcı
└── pyproject.toml
```

Bağımlılık yönü tek taraflıdır: `cli → session → transfer → protocol`; `network` ve `config` yaprak modüllerdir.
Yalnızca `cli.py` ekrana yazar ve girdi okur; geri kalanı test etmek ve yeniden kullanmak kolaydır.

## Geliştirme

```bash
pip install pytest
python -m pytest
```

Bağımsız Windows çalıştırılabilir dosyası üretmek için:

```powershell
powershell -File scripts/build_exe.ps1   # -> dist/lanchat.exe
```

`v3.1.0` gibi bir etiket (tag) gönderdiğinizde GitHub Actions testleri çalıştırır, `lanchat.exe` üretir ve sürüm olarak yayımlar.

## Güvenlik notları

LAN Chat **güvenilir yerel ağlar** için tasarlanmıştır.

- Trafik **şifreli değildir** ve karşı taraf **doğrulanmaz**: sunucu beklerken porta ulaşabilen herkes bağlanabilir,
  yol üzerindeki herkes trafiği okuyabilir. İnternet üzerinden veya güvenilmeyen Wi-Fi'da kullanmayın.
  Uzaktan kullanım için VPN ya da SSH tüneli kullanın.
- Gelen dosyalar otomatik kabul edilir. İndirme klasörüne hapsedilir ve var olan dosyaların üzerine yazılmaz, ancak
  disk alanı kullanır; yalnızca güvendiğiniz kişilerle bağlanın.
- Aynı anda tek kişi; yalnızca IPv4.

## Sorun giderme

| Belirti | Çözüm |
| ------- | ----- |
| `BAĞLANTI HATASI` / zaman aşımı | IP'yi kontrol edin, karşı tarafın *Sunucu Ol* ile beklediğinden ve güvenlik duvarının izin verdiğinden emin olun. |
| Adres zaten kullanımda | Aynı portta başka bir kopya dinliyor; kapatın veya yapılandırmada `port` değerini değiştirin. |
| Dosya penceresi açılmıyor | `/dosya <yol>` kullanın (uygulama yol da sorar). |
| Windows'ta bozuk karakterler | Windows Terminal kullanın veya `cmd` içinde `chcp 65001` çalıştırın. |

## Lisans

[MIT](LICENSE)
