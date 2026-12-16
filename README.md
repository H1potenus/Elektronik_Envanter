<p align="center">
  <img src="assets/icon.png" width="112" alt="Elektronik Envanter ikonu">
</p>

<h1 align="center">Elektronik Envanter</h1>

<p align="center">
  Elektronik parçalarını kutu kutu takip etmek için sade, hızlı bir Windows uygulaması.<br>
  Direnç, kapasitör, sensör, modül… hepsi hangi kutuda, kaç tane — tek bakışta.
</p>

<p align="center">
  <a href="https://github.com/H1potenus/Elektronik_Envanter/releases/latest/download/ElektronikEnvanter.exe">
    <img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20%C4%B0ndir-ElektronikEnvanter.exe-5B5BF0?style=for-the-badge&logo=windows&logoColor=white" alt="İndir">
  </a>
</p>

<p align="center">
  <a href="https://github.com/H1potenus/Elektronik_Envanter/releases/latest"><img src="https://img.shields.io/github/v/release/H1potenus/Elektronik_Envanter?label=s%C3%BCr%C3%BCm&color=14B8A6" alt="Sürüm"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0EA5E9" alt="Windows">
  <img src="https://img.shields.io/badge/kurulum-gerekmez-22C55E" alt="Kurulum gerekmez">
</p>

---

## İndir ve çalıştır

1. **[ElektronikEnvanter.exe](https://github.com/H1potenus/Elektronik_Envanter/releases/latest/download/ElektronikEnvanter.exe)** dosyasını indir.
2. Çift tıkla, açılsın. Python ya da başka bir şey kurmana gerek yok.

> Windows SmartScreen "bilinmeyen yayıncı" uyarısı verirse **Ek bilgi → Yine de çalıştır** de.
> Program imzasız olduğu için bu uyarı normaldir.

## v2'de neler var?

- **Ferah yeni arayüz** — açık tema varsayılan, tek tıkla **koyu tema** (tercih hatırlanır).
- **Takılmayan arama** — yazdıkça anında süzer; Türkçe karakterden bağımsızdır
  (`sensor` yazınca *Sensörü* de bulunur, `kutu 2 10k` gibi birden çok kelimeyle arayabilirsin).
- **Kutular ekranı** — her kutunun kaç çeşit / kaç adet parça içerdiği; kutuya tıklayınca içi açılır.
- **Hızlı stok** — seçili parçada `+` / `−` ile adedi anında değiştir.
- **Filtreler** — kategori, kutu ve stok durumu (*Az* / *Bitti*); sütun başlığına tıklayınca sıralama.
- **Projeler & BOM** — projeye parça ekle, tek tıkla stoktan düş / iade et,
  eksikleri tek tuşla istek listesine aktar.
- **İstek listesi** — alınacaklar; gelince *Alındı → Envantere Ekle*.
- **CSV içe / dışa aktarma** — Excel'de açılır. İçe aktarırken aynı parça iki kez eklenmez.
- **Otomatik günlük yedek** — son 15 günün yedeği `yedekler` klasöründe tutulur.

### Kısayollar

| Tuş | İşlev |
| --- | --- |
| `Ctrl + F` | Aramaya git |
| `Ctrl + N` | Yeni komponent |
| `Ctrl + S` | Kaydet |
| `Ctrl + 1…5` | Sayfalar arası geçiş |
| `+` / `−` | Seçili parçanın adedini artır / azalt |
| `Delete` | Seçili kaydı sil |

## Verilerin nerede?

- Varsayılan olarak `%LOCALAPPDATA%\ElektronikEnvanter\inventory.db`.
- **Taşınabilir kullanım:** `ElektronikEnvanter.exe`'nin yanına bir `inventory.db` koyarsan
  (ya da `portable` adında boş bir dosya) veriler exe ile aynı klasörde tutulur — USB bellekte taşımak için ideal.
- v1'den geçiş: eski `inventory.db` dosyanı exe'nin yanına kopyalaman yeterli; v2 onu otomatik günceller.
- Menüdeki **Veri klasörünü aç** ile yerini her zaman görebilirsin.

## Kaynak koddan çalıştırma / derleme

Gereksinim: **Python 3.10+**

```bash
git clone https://github.com/H1potenus/Elektronik_Envanter.git
cd Elektronik_Envanter
pip install -r requirements.txt
python elektronik_envanter.py
```

Tek dosyalık `.exe` üretmek için `build.bat` dosyasını çalıştır; çıktı `dist\ElektronikEnvanter.exe` olur.

```
elektronik_envanter.py   giriş noktası
envanter/
  veritabani.py          SQLite katmanı (önbellekli, hızlı arama)
  sayfalar.py            Genel Bakış, Envanter, Projeler, İstek Listesi, Kategoriler
  bilesenler.py          tablo, bildirim, seçici pencereler
  tema.py                açık / koyu renk paleti
  uygulama.py            ana pencere
tools/ikon_olustur.py    uygulama ikonunu üretir
```
