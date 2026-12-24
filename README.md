# G510 Altın Ekranı

Logitech G510 klavyesinin LCD ekranında Dünya Katılım Bankası'nın altın, gümüş,
dolar ve euro fiyatlarını gösterir.

- `g510_ekran.py` – klavye ekranı (4 sayfa: fiyatlar, altın takip, dolar takip, gün içi grafik; LCD tuşlarıyla geçilir).
  Windows'ta Logitech Gaming Software açıkken `pythonw g510_ekran.py` ile çalışır.
- `g510_foto.py` – yerel `fotolar/` klasöründeki fotoğrafları ayrı bir LCD uygulamasında yan yana gösterir
  (Pillow gerekir; fotoğraflar depoya yüklenmez).
- `g510_hava.py` – animasyonlu hava durumu uygulaması (4 sayfa: şehir manzarası, 5 gün, sade, güneşin yolu).
  1. tuşa yeniden basınca manzara değişir: buğday tarlası, leblebici, taş köprü, kuş sürüsü, at arabası, yel değirmeni (hazır kareler `sahneler/` klasöründe).
  Çizimler `hava_panorama.py`, `hava_sayfalar.py` ve `hava_cizim.py` dosyalarında.
  Veri: [Open-Meteo](https://open-meteo.com/). Pillow gerekir; şehir yerel `hava.json` dosyasından okunur:
  `{"sehir": "Ankara", "enlem": 39.92, "boylam": 32.85}`
- `g510_bilgisayar.py` – bilgisayar durumu uygulaması: işlemci, ekran kartı, RAM, disk ve devrine göre dönen fan
  (4 sayfa, LCD tuşlarıyla geçilir; çizimler `bilgisayar_cizim.py` dosyasında). Ek program gerekmez; ekran kartı
  yüzdesi, sıcaklığı ve fanı yalnızca AMD kartlarda; işlemci sıcaklığı yalnızca Intel işlemcilerde, Logitech
  Gaming Software ile gelen LgCoreTemp sürücüsü kuruluysa okunur. Üstte görünecek ad isteğe bağlı yerel
  `bilgisayar.json` dosyasından alınır: `{"ad": "ADIM"}`
- `toplayici.py` + `.github/workflows/topla.yml` – GitHub Actions ile fiyatları
  5 dakikada bir çekip `veri/YYYY-MM-DD.json` dosyalarına kaydeder; bilgisayar
  kapalıyken de gün içi geçmiş birikir.
- `g510_rss.py` – aynı fiyatları yerel bir RSS adresinden sunar (isteğe bağlı).

Fiyatlar bankanın web sitesindeki gösterge niteliğindeki değerlerdir; yatırım tavsiyesi değildir.
