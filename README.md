# G510 Altın Ekranı

Logitech G510 klavyesinin LCD ekranında Dünya Katılım Bankası'nın altın, gümüş,
dolar ve euro fiyatlarını gösterir.

- `g510_ekran.py` – klavye ekranı (4 sayfa: fiyatlar, altın takip, dolar takip, gün içi grafik; LCD tuşlarıyla geçilir).
  Windows'ta Logitech Gaming Software açıkken `pythonw g510_ekran.py` ile çalışır.
- `g510_foto.py` – yerel `fotolar/` klasöründeki fotoğrafları ayrı bir LCD uygulamasında yan yana gösterir
  (Pillow gerekir; fotoğraflar depoya yüklenmez).
- `toplayici.py` + `.github/workflows/topla.yml` – GitHub Actions ile fiyatları
  5 dakikada bir çekip `veri/YYYY-MM-DD.json` dosyalarına kaydeder; bilgisayar
  kapalıyken de gün içi geçmiş birikir.
- `g510_rss.py` – aynı fiyatları yerel bir RSS adresinden sunar (isteğe bağlı).

Fiyatlar bankanın web sitesindeki gösterge niteliğindeki değerlerdir; yatırım tavsiyesi değildir.
