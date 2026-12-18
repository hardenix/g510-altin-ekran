# -*- coding: utf-8 -*-
"""Altin, dolar ve gumus fiyatlarini yerel bir RSS adresinden sunar.

Logitech LCD RSS Reader'a eklenecek adres:  http://127.0.0.1:8765/fiyat.xml
Calistirma: pythonw g510_rss.py  (konsolsuz)
"""
import html
import re
import time
import urllib.request
from datetime import datetime
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape

# Kaynak: Dunya Katilim Bankasi web sitesi (gosterge niteligindeki banka fiyatlari)
SITE = "https://dunyakatilim.com.tr"
DOVIZ_URL = SITE + "/RemoteWidget/home-slider-fx?pageId=4&parentPageId=5974"
MADEN_URL = SITE + "/RemoteWidget/calculations-layer?pageId=3212&parentPageId=5974"
PORT = 8765
ONBELLEK_SN = 120  # siteyi en fazla 2 dakikada bir cagir

_onbellek = {"zaman": 0.0, "xml": b""}


def _metin(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        h = html.unescape(r.read().decode("utf-8", "replace"))
    h = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    h = re.sub(r"<[^>]+>", "|", h)
    h = re.sub(r"\s+", " ", h)
    return re.sub(r"(\| ?)+", "|", h)


def _tr(sayi):
    """'51.3191' -> '51,3191' (nokta ondalikli sayiyi Turkce yaz)."""
    return sayi.replace(",", "").replace(".", ",")


def banka_fiyatlari():
    """[(ad, satis, degisim_yuzde_veya_None)] dondurur."""
    doviz = _metin(DOVIZ_URL)
    maden = _metin(MADEN_URL)
    degisim = dict(re.findall(r"\|(USD|XAU)\|(-?[\d.]+)\|Alış", doviz))
    usd = re.search(r"\|USD\|-?[\d.]+\|Alış\|[\d.,]+\|Satış\|([\d.,]+)", doviz)
    xau = re.search(r"\|XAU\|Alış\|([\d.,]+)\|Satış\|([\d.,]+)", maden)
    xag = re.search(r"\|XAG\|Alış\|([\d.,]+)\|Satış\|([\d.,]+)", maden)
    if not (usd and xau and xag):
        raise ValueError("Banka sayfasinin yapisi degismis")
    return [
        ("Gram Altın", xau.group(2), degisim.get("XAU")),
        ("Dolar", _tr(usd.group(1)), degisim.get("USD")),
        ("Gümüş", xag.group(2), None),
    ]


def rss_uret():
    saat = datetime.now().strftime("%H:%M")
    ogeler = []
    for ad, satis, degisim in banka_fiyatlari():
        anahtar = {"Gram Altın": "altin", "Dolar": "dolar", "Gümüş": "gumus"}[ad]
        ek = f"  (%{_tr(degisim)})" if degisim else ""
        baslik = f"{ad}: {satis} TL{ek}  {saat}"
        damga = int(time.time())
        ogeler.append(
            "<item><title>{t}</title>"
            "<link>https://dunyakatilim.com.tr/?{a}={d}</link>"
            "<description>{t}</description>"
            "<pubDate>{p}</pubDate>"
            "<guid isPermaLink=\"false\">{a}-{d}</guid></item>".format(
                t=escape(baslik), a=anahtar, d=damga, p=formatdate(usegmt=True)
            )
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0"><channel>'
        "<title>Dünya Katılım Altın Dolar Gümüş</title>"
        "<link>https://dunyakatilim.com.tr/</link>"
        "<description>Güncel fiyatlar</description>"
        f"<lastBuildDate>{formatdate(usegmt=True)}</lastBuildDate>"
        + "".join(ogeler)
        + "</channel></rss>"
    )
    return xml.encode("utf-8")


class Isleyici(BaseHTTPRequestHandler):
    def do_GET(self):
        if time.time() - _onbellek["zaman"] > ONBELLEK_SN or not _onbellek["xml"]:
            try:
                _onbellek["xml"] = rss_uret()
                _onbellek["zaman"] = time.time()
            except Exception:
                pass  # hata olursa son basarili veri kullanilir
        govde = _onbellek["xml"]
        if not govde:
            self.send_error(503)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/rss+xml; charset=utf-8")
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(govde)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Isleyici).serve_forever()
