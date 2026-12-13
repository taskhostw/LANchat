<p align="center">
  <img src="docs/assets/thumbnail.png" alt="LAN Chat: doğrulamalı dosya aktarımlı peer-to-peer terminal sohbeti" width="100%">
</p>

<p align="center">
  <a href="https://github.com/taskhostw/LANchat/actions/workflows/ci.yml"><img src="https://github.com/taskhostw/LANchat/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/taskhostw/LANchat/releases/latest"><img src="https://img.shields.io/github/v/release/taskhostw/LANchat?color=2dd4bf" alt="Son sürüm"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-818cf8" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/ba%C4%9F%C4%B1ml%C4%B1l%C4%B1k-yok-4ade80" alt="Bağımlılık yok">
  <a href="LICENSE"><img src="https://img.shields.io/badge/lisans-MIT-lightgrey" alt="MIT lisansı"></a>
</p>

<p align="center">
  <b>Ağınızdaki bir bilgisayarla konuşun, dosya gönderin: sunucu yok, hesap yok, kurulacak paket yok.</b><br>
  Bir taraf dinler, diğeri bağlanır. Her dosya kaydedilmeden önce SHA-256 ile doğrulanır.
</p>

<p align="center">
  <a href="#features">Özellikler</a> ·
  <a href="#screenshots">Ekran görüntüleri</a> ·
  <a href="#quick-start">Hızlı başlangıç</a> ·
  <a href="#how-it-works">Nasıl çalışır</a> ·
  <a href="#security">Güvenlik</a> ·
  <a href="README.md">🇬🇧 English</a>
</p>

---

<a id="features"></a>

## ✨ Özellikler

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>💬 Birebir sohbet</h3>
      LAN üzerinde iki makine arasında düz TCP. Araya giren bir şey yok, kayıt olmak gerekmiyor.
    </td>
    <td width="50%" valign="top">
      <h3>📁 İki yönlü dosya gönderimi</h3>
      Yerel dosya seçiciyle (<code>/dosya</code>) veya yol vererek gönderin. Her boyuttaki dosya 64 KiB parçalarla akar, bellek kullanımı sabit kalır.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>✅ Doğrulanmış teslimat</h3>
      Her dosya SHA-256 özetiyle gelir. Bozuk veya yarım kalan dosya reddedilir ve klasörünüze hiç girmez.
    </td>
    <td valign="top">
      <h3>🛡️ Tasarımdan güvenli</h3>
      Gelen adlar temizlenir (klasör dışına yazma ve Windows'un ayrılmış adları engellenir), var olan dosyaların üzerine yazılmaz, veri önce <code>.part</code> dosyasına yazılır.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>🧼 Terminal güvenliği</h3>
      Karşı taraftan gelen mesajlardaki kontrol karakterleri temizlenir; terminalinize kaçış dizisi enjekte edilemez.
    </td>
    <td valign="top">
      <h3>📦 Sıfır bağımlılık</h3>
      Yalnızca Python standart kütüphanesi (<code>tkinter</code> sadece isteğe bağlı dosya penceresi için). Ya da tek dosyalık <code>.exe</code>'yi indirin.
    </td>
  </tr>
</table>

<a id="screenshots"></a>

## 🖼️ Ekran görüntüleri

<p align="center">
  <img src="docs/assets/chat.png" alt="İki terminal: mehmet (sunucu) ve ayse (istemci) sohbet edip rapor.pdf dosyasını aktarıyor" width="100%">
  <br>
  <sub>İki makine arasında sohbet ve dosya aktarımı: solda sunucu, sağda istemci.</sub>
</p>

<p align="center">
  <img src="docs/assets/menu.png" alt="LAN Chat ana menüsü ve sunucuya bağlanma" width="62%">
  <br>
  <sub>Ana menü: sunucu ol, istemci ol veya ayarları düzenle.</sub>
</p>

> Ekran görüntüleri, çalışan iki kopyanın gerçek çıktısından üretilmiştir; adlar, adresler ve yollar örnek değerlerdir.

<a id="quick-start"></a>

## 🚀 Hızlı başlangıç

### Seçenek A: Windows çalıştırılabilir dosyası

[Son sürümden](https://github.com/taskhostw/LANchat/releases/latest) **`lanchat.exe`** dosyasını indirip çalıştırın. Python gerekmez.

### Seçenek B: Kaynak koddan

Python 3.10 veya üstü gerekir.

```bash
git clone https://github.com/taskhostw/LANchat.git
cd LANchat
python -m lanchat
```

Windows'ta `run.bat` dosyasına çift tıklamanız da yeterlidir.

### İki bilgisayarı bağlama

1. **A** bilgisayarında **`1. Sunucu Ol`** seçeneğini seçin. Adresini gösterir, örneğin `192.168.1.20:54321`.
2. **B** bilgisayarında **`3. Ayarları Düzenle`** ile A'nın IP adresini bir kez girin, sonra **`2. İstemci Ol`** seçin.
3. Sohbet edin. Dosya göndermek için `/dosya` yazın.

İki makine de aynı ağda olmalı ve sunucu tarafında güvenlik duvarı portu açmalıdır
(Windows ilk çalıştırmada sorar; *özel ağlar* için izin verin).

## ⌨️ Komutlar

| Komut            | Ne yapar                                   |
| ---------------- | ------------------------------------------ |
| `/dosya`         | Dosya seçici açar ve seçileni gönderir     |
| `/dosya <yol>`   | Verilen dosyayı gönderir                   |
| `/yardim`        | Komut listesini gösterir                   |
| `exit`           | Sohbetten çıkıp ana menüye döner           |

Gelen dosyalar varsayılan olarak `~/Downloads/LANChat` klasörüne kaydedilir
(**Ayarları Düzenle** ile değiştirilebilir).

## ⚙️ Yapılandırma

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

<a id="how-it-works"></a>

## 🔧 Nasıl çalışır

```mermaid
sequenceDiagram
    participant G as Gönderen
    participant A as Alıcı
    G->>G: Dosyanın SHA-256 özeti
    G->>A: FILE_META {ad, boyut, sha256}
    A->>A: adı temizle, ad.part aç
    loop 64 KiB parçalar
        G->>A: FILE_DATA baytlar
        A->>A: yaz + özeti güncelle
    end
    A->>A: boyut ve SHA-256 tuttu mu? .part dosyasını asıl adına çevir
```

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

### Proje yapısı

```text
LANchat/
├── lanchat/
│   ├── __main__.py   # python -m lanchat giriş noktası
│   ├── cli.py        # menü, komut döngüsü, dosya penceresi (tek arayüz kodu)
│   ├── session.py    # ChatSession: alıcı thread, yönlendirme, gönderim
│   ├── transfer.py   # dosya adı güvenliği, FileReceiver, send_file
│   ├── protocol.py   # paket çerçeveleme ve thread-safe Connection
│   ├── network.py    # dinleme / bağlanma / yerel IP bulma
│   └── config.py     # kullanıcıya özel ayarlar
├── tests/            # pytest (gerçek loopback TCP, büyük dosya, kötü niyetli taraf)
├── docs/assets/      # README görselleri (ve HTML kaynakları)
├── scripts/          # build_exe.ps1 (PyInstaller)
├── .github/workflows # CI ve sürüm otomasyonu
├── run.bat           # Windows başlatıcı
└── pyproject.toml
```

Bağımlılık yönü tek taraflıdır: `cli → session → transfer → protocol`; `network` ve `config` yaprak modüllerdir.
Yalnızca `cli.py` ekrana yazar ve girdi okur; geri kalanı test etmek ve yeniden kullanmak kolaydır.

## 🧪 Geliştirme

```bash
pip install pytest
python -m pytest
```

Testler gerçek loopback TCP bağlantılarıyla çalışır: çok megabaytlık aktarımlar, boş dosyalar, Unicode adlar,
kötü niyetli dosya adları, yarım paketler ve aktarım ortasında kopan taraflar.

Bağımsız Windows çalıştırılabilir dosyası üretmek için:

```powershell
powershell -File scripts/build_exe.ps1   # -> dist/lanchat.exe
```

`v3.1.0` gibi bir etiket (tag) gönderdiğinizde GitHub Actions testleri çalıştırır, `lanchat.exe` üretir ve sürüm olarak yayımlar.

<a id="security"></a>

## 🔒 Güvenlik notları

LAN Chat **güvenilir yerel ağlar** için tasarlanmıştır.

- Trafik **şifreli değildir** ve karşı taraf **doğrulanmaz**: sunucu beklerken porta ulaşabilen herkes bağlanabilir,
  yol üzerindeki herkes trafiği okuyabilir. İnternet üzerinden veya güvenilmeyen Wi-Fi'da kullanmayın.
  Uzaktan kullanım için VPN ya da SSH tüneli kullanın.
- Gelen dosyalar otomatik kabul edilir. İndirme klasörüne hapsedilir ve var olan dosyaların üzerine yazılmaz, ancak
  disk alanı kullanır; yalnızca güvendiğiniz kişilerle bağlanın.
- Aynı anda tek kişi; yalnızca IPv4.

## 🩺 Sorun giderme

| Belirti | Çözüm |
| ------- | ----- |
| `BAĞLANTI HATASI` / zaman aşımı | IP'yi kontrol edin, karşı tarafın *Sunucu Ol* ile beklediğinden ve güvenlik duvarının izin verdiğinden emin olun. |
| Adres zaten kullanımda | Aynı portta başka bir kopya dinliyor; kapatın veya yapılandırmada `port` değerini değiştirin. |
| Dosya penceresi açılmıyor | `/dosya <yol>` kullanın (uygulama yol da sorar). |
| Windows'ta bozuk karakterler | Windows Terminal kullanın veya `cmd` içinde `chcp 65001` çalıştırın. |

## 📄 Lisans

[MIT](LICENSE)

## 👤 Yazar

**Behçet Akbulut**, yapay zekâ ve full-stack yazılım geliştirici.

- Proje sayfası: [behcet.tr/projeler/lanchat](https://behcet.tr/projeler/lanchat)
- Web sitesi: [behcet.tr](https://behcet.tr)
- LinkedIn: [linkedin.com/in/behcet-akbulut](https://www.linkedin.com/in/behcet-akbulut)
- GitHub: [github.com/taskhostw](https://github.com/taskhostw)
