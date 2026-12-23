# -*- coding: utf-8 -*-
"""Logitech G510 LCD (160x43) icin Dunya Katilim fiyat ekrani.

Altin, gumus, dolar ve euro icin banka alis / satis / degisim degerlerini
tek ekranda, kendi piksel yazi tipiyle cizer.

  pythonw g510_ekran.py              -> klavye ekraninda calisir (konsolsuz)
  python  g510_ekran.py --onizleme   -> sadece onizleme.png uretir
Gereken: Logitech Gaming Software acik olmali.
"""
import ctypes
import html
import json
import os
import re
import struct
import sys
import time
import urllib.request
import zlib
from datetime import datetime, timedelta

W, H = 160, 43
YENILEME_SN = 120
DLL_PATH = r"C:\Program Files\Logitech Gaming Software\SDK\LCD\x64\LogitechLcd.dll"
SITE = "https://dunyakatilim.com.tr"
DOVIZ_URL = SITE + "/RemoteWidget/home-slider-fx?pageId=4&parentPageId=5974"
MADEN_URL = SITE + "/RemoteWidget/calculations-layer?pageId=3212&parentPageId=5974"

# ---------------------------------------------------------------- veri


def _metin(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        h = html.unescape(r.read().decode("utf-8", "replace"))
    h = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    h = re.sub(r"<[^>]+>", "|", h)
    h = re.sub(r"\s+", " ", h)
    return re.sub(r"(\| ?)+", "|", h)


def _tr(sayi):
    """'51.3191' -> '51,3191'"""
    return sayi.replace(",", "").replace(".", ",")


def banka_fiyatlari():
    """{kod: (alis, satis, degisim veya None)}"""
    doviz = _metin(DOVIZ_URL)
    maden = _metin(MADEN_URL)
    sonuc = {}
    degisim = {}
    for kod, deg, alis, satis in re.findall(
        r"\|(USD|EUR|XAU)\|(-?[\d.]+)\|Alış\|([\d.,]+)\|Satış\|([\d.,]+)", doviz
    ):
        degisim[kod] = deg
        if kod in ("USD", "EUR"):
            sonuc[kod] = (_tr(alis), _tr(satis), deg)
    for kod, alis, satis in re.findall(r"\|(XAU|XAG)\|Alış\|([\d.,]+)\|Satış\|([\d.,]+)", maden):
        sonuc[kod] = (alis, satis, degisim.get(kod))
    if len(sonuc) < 4:
        raise ValueError("Banka sayfasinin yapisi degismis")
    return sonuc


# ---------------------------------------------------------------- 3x5 piksel yazi tipi

FONT = {
    "0": "111 101 101 101 111", "1": "010 110 010 010 111", "2": "111 001 111 100 111",
    "3": "111 001 111 001 111", "4": "101 101 111 001 001", "5": "111 100 111 001 111",
    "6": "111 100 111 101 111", "7": "111 001 001 001 001", "8": "111 101 111 101 111",
    "9": "111 101 111 001 111",
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011",
    "D": "110 101 101 101 110", "E": "111 100 110 100 111", "F": "111 100 110 100 100",
    "G": "011 100 101 101 011", "H": "101 101 111 101 101", "I": "111 010 010 010 111",
    "J": "001 001 001 101 010", "K": "101 101 110 101 101", "L": "100 100 100 100 111",
    "M": "101 111 111 101 101", "N": "110 101 101 101 101", "O": "010 101 101 101 010",
    "P": "110 101 110 100 100", "R": "110 101 110 101 101", "S": "011 100 010 001 110",
    "T": "111 010 010 010 010", "U": "101 101 101 101 111", "V": "101 101 101 101 010",
    "W": "101 101 111 111 101", "X": "101 101 010 101 101", "Y": "101 101 010 010 010",
    "Z": "111 001 010 100 111",
    ".": "0 0 0 0 1", ",": "00 00 00 01 10", ":": "0 1 0 1 0", "-": "000 000 111 000 000",
    "+": "000 010 111 010 000", "%": "101 001 010 100 101", "/": "001 001 010 100 100",
    " ": "00 00 00 00 00", "!": "1 1 1 0 1",
    "^": "00000 00100 01110 11111 00000",   # yukari ok
    "v": "00000 11111 01110 00100 00000",   # asagi ok
}


class Ekran:
    def __init__(self):
        self.p = bytearray(W * H)

    def nokta(self, x, y, deger=255):
        if 0 <= x < W and 0 <= y < H:
            self.p[y * W + x] = deger

    def dolgu(self, x0, y0, x1, y1, deger=255):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.nokta(x, y, deger)

    @staticmethod
    def genislik(yazi):
        return sum(len(FONT[c].split()[0]) + 1 for c in yazi) - 1 if yazi else 0

    def yaz(self, x, y, yazi, deger=255, hiza="sol"):
        yazi = yazi.upper()
        if hiza == "sag":
            x -= self.genislik(yazi) - 1
        for c in yazi:
            satirlar = FONT[c].split()
            for dy, satir in enumerate(satirlar):
                for dx, b in enumerate(satir):
                    if b == "1":
                        self.nokta(x + dx, y + dy, deger)
            x += len(satirlar[0]) + 1

    def ok(self, x, y, yukari):
        """Sag kenari x olan 5px ok."""
        for dy, satir in enumerate(FONT["^" if yukari else "v"].split()):
            for dx, b in enumerate(satir):
                if b == "1":
                    self.nokta(x - 4 + dx, y + dy)


def ciz(fiyatlar, hata=None):
    e = Ekran()
    # ust bant (ters renk)
    e.dolgu(0, 0, W - 1, 6)
    e.yaz(2, 1, "DUNYA KATILIM", 0)
    e.yaz(W - 3, 1, datetime.now().strftime("%H:%M"), 0, "sag")
    # sutun basliklari
    AL, SAT, DEG = 82, 124, 159
    e.yaz(AL, 9, "ALIS", hiza="sag")
    e.yaz(SAT, 9, "SATIS", hiza="sag")
    e.yaz(DEG, 9, "%", hiza="sag")
    for x in range(0, W, 2):
        e.nokta(x, 15)
    if hata and not fiyatlar:
        e.yaz(W // 2 - e.genislik(hata) // 2, 26, hata)
        return e
    satirlar = [("ALTIN", "XAU"), ("GUMUS", "XAG"), ("DOLAR", "USD"), ("EURO", "EUR")]
    for i, (ad, kod) in enumerate(satirlar):
        y = 17 + i * 7
        alis, satis, deg = fiyatlar.get(kod, ("-", "-", None))
        e.yaz(0, y, ad)
        e.yaz(AL, y, alis, hiza="sag")
        e.yaz(SAT, y, satis, hiza="sag")
        if deg is not None:
            yukari = not deg.startswith("-")
            metin = _tr(deg.lstrip("-+"))
            e.yaz(DEG, y, metin, hiza="sag")
            e.ok(DEG - e.genislik(metin) - 2, y, yukari)
    if hata:  # eski veriler duruyor, kosede kucuk uyari
        e.dolgu(W - 9, 0, W - 1, 6, 0)
        e.yaz(W - 5, 1, "!", 255)
    return e


# ---------------------------------------------------------------- gun ici gecmis

GECMIS_DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gecmis.json")


def sayi(metin):
    """'6.055,06' -> 6055.06"""
    return float(metin.replace(".", "").replace(",", "."))


def gecmis_yukle():
    bugun = datetime.now().strftime("%Y-%m-%d")
    try:
        with open(GECMIS_DOSYA, encoding="utf-8") as f:
            g = json.load(f)
        if g.get("tarih") == bugun:
            return g
    except Exception:
        pass
    return {"tarih": bugun, "noktalar": {}}


GITHUB_VERI = "https://raw.githubusercontent.com/hardenix/g510-altin-ekran/main/veri/{}.json"
GITHUB_SN = 600  # GitHub kayitlarini en fazla 10 dakikada bir oku
_github_son = [0.0]


def github_birlestir(g):
    """Bilgisayar kapaliyken GitHub'in topladigi fiyatlari yerel gecmise katar."""
    if time.time() - _github_son[0] < GITHUB_SN:
        return
    _github_son[0] = time.time()
    try:
        req = urllib.request.Request(GITHUB_VERI.format(g["tarih"]),
                                     headers={"User-Agent": "g510-ekran"})
        with urllib.request.urlopen(req, timeout=15) as r:
            uzak = json.loads(r.read().decode("utf-8"))
    except Exception:
        return  # internet / GitHub yoksa yerel kayitlarla devam
    for kod, uzak_noktalar in uzak.get("noktalar", {}).items():
        hepsi = sorted(g["noktalar"].get(kod, []) + uzak_noktalar)
        temiz = []
        for n in hepsi:  # 60 sn icindeki ayni olcumleri tekille
            if temiz and n[0] - temiz[-1][0] < 60:
                continue
            temiz.append(n)
        g["noktalar"][kod] = temiz


def gecmise_ekle(g, fiyatlar):
    bugun = datetime.now().strftime("%Y-%m-%d")
    if g["tarih"] != bugun:  # gun degisti: yeni acilis
        g.clear()
        g.update({"tarih": bugun, "noktalar": {}})
    simdi = int(time.time())
    for kod, (alis, satis, _) in fiyatlar.items():
        g["noktalar"].setdefault(kod, []).append([simdi, sayi(satis)])
        if kod in ("XAU", "USD"):  # takip sayfalarinin SAT sutunu icin
            g["noktalar"].setdefault(kod + "_ALIS", []).append([simdi, sayi(alis)])
    github_birlestir(g)
    with open(GECMIS_DOSYA, "w", encoding="utf-8") as f:
        json.dump(g, f)


def _yuzde_yaz(e, x_sag, y, yuzde):
    metin = f"{abs(yuzde):.2f}".replace(".", ",")
    e.yaz(x_sag, y, metin, hiza="sag")
    e.ok(x_sag - e.genislik(metin) - 2, y, yuzde >= 0)


# ---------------------------------------------------------------- altin takip

def tl(deger, ondalik=2):
    """6055.06 -> '6.055,06'"""
    return f"{deger:,.{ondalik}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def ciz_takip(fiyatlar, gecmis, hata=None, kod="XAU", baslik="ALTIN TAKIP"):
    """AL sutunu: altin alirsan odedigin (banka satis),
    SAT sutunu: altin satarsan aldigin (banka alis)."""
    e = Ekran()
    e.dolgu(0, 0, W - 1, 6)
    e.yaz(2, 1, baslik, 0)
    ondalik = 4 if kod == "USD" else 2
    e.yaz(W - 3, 1, datetime.now().strftime("%H:%M"), 0, "sag")
    # her sutun: fiyat (sag kenari x) + saat (sag kenari x + 22)
    AL, SAT = 82, 137
    e.yaz(AL, 8, "AL", hiza="sag")
    e.yaz(SAT, 8, "SAT", hiza="sag")
    e.yaz(AL + 22, 8, "SAAT", hiza="sag")
    e.yaz(SAT + 22, 8, "SAAT", hiza="sag")
    for x in range(0, W, 2):
        e.nokta(x, 14)
    xau = fiyatlar.get(kod)
    simdi = int(time.time())
    # (sutun x, kayit anahtari, guncel fiyat)
    sutunlar = [(AL, kod, xau[1] if xau else None),
                (SAT, kod + "_ALIS", xau[0] if xau else None)]
    e.yaz(0, 16, "SIMDI")
    e.yaz(0, 23, "EN DUSUK")
    e.yaz(0, 30, "EN YUKSEK")
    e.yaz(0, 37, "DIPTEN")

    def saat(n):
        return datetime.fromtimestamp(n[0]).strftime("%H:%M")

    for x, anahtar, guncel in sutunlar:
        noktalar = list(gecmis["noktalar"].get(anahtar, []))
        if guncel:  # en guncel fiyat da hesaba katilsin
            e.yaz(x, 16, guncel, hiza="sag")
            noktalar.append([simdi, sayi(guncel)])
        if not noktalar:
            for y in (16, 23, 30, 37):
                e.yaz(x, y, "-", hiza="sag")
            continue
        dusuk = min(noktalar, key=lambda n: n[1])
        yuksek = max(noktalar, key=lambda n: n[1])
        e.yaz(x, 23, tl(dusuk[1], ondalik), hiza="sag")
        e.yaz(x + 22, 23, saat(dusuk), hiza="sag")
        e.yaz(x, 30, tl(yuksek[1], ondalik), hiza="sag")
        e.yaz(x + 22, 30, saat(yuksek), hiza="sag")
        if guncel:  # dipten ne kadar uzakta
            _yuzde_yaz(e, x, 37, (sayi(guncel) - dusuk[1]) / dusuk[1] * 100)
        else:
            e.yaz(x, 37, "-", hiza="sag")
    if hata:
        e.dolgu(W - 9, 0, W - 1, 6, 0)
        e.yaz(W - 5, 1, "!", 255)
    return e


# ---------------------------------------------------------------- tam ekran gun ici grafik

GRAFIK_URUNLER = [("ALTIN", "XAU", 2), ("GUMUS", "XAG", 2), ("DOLAR", "USD", 4), ("EURO", "EUR", 4)]


GRAFIK_BASLANGIC_SAAT = 8  # grafik bu saatten baslar (gece kayitlari seyrek)


def ciz_grafik(fiyatlar, gecmis, urun=0, hata=None, yanik=True):
    """Gun ici fiyat grafigi: kalin fiyat cizgisi, seyrek noktali dolgu,
    kesikli acilis cizgisi, en yuksek / en dusuk isaretleri, saat etiketleri."""
    ad, kod, ondalik = GRAFIK_URUNLER[urun % len(GRAFIK_URUNLER)]
    e = Ekran()
    noktalar = list(gecmis["noktalar"].get(kod, []))
    guncel = fiyatlar.get(kod)
    if guncel:
        noktalar.append([int(time.time()), sayi(guncel[1])])
    # acilis: gunun ilk kaydi; grafik ise sabah GRAFIK_BASLANGIC_SAAT'ten itibaren
    acilis = noktalar[0][1] if noktalar else None
    bas = datetime.now().replace(hour=GRAFIK_BASLANGIC_SAAT, minute=0, second=0, microsecond=0)
    if datetime.now() > bas:
        sabah = [n for n in noktalar if n[0] >= bas.timestamp()]
        if len(sabah) >= 2:
            noktalar = sabah

    # ust satir: urun, guncel fiyat, acilisa gore degisim, saat
    e.yaz(0, 0, ad)
    if guncel:
        e.yaz(e.genislik(ad) + 4, 0, guncel[1])
    if guncel and acilis:
        _yuzde_yaz(e, 134, 0, (sayi(guncel[1]) - acilis) / acilis * 100)
    e.yaz(W - 1, 0, datetime.now().strftime("%H:%M"), hiza="sag")
    if hata:
        e.dolgu(W - 21, 0, W - 1, 4, 0)
        e.yaz(W - 3, 0, "!")

    X0, X1, Y0, Y1 = 0, 125, 8, 33   # grafik alani
    if len(noktalar) < 2:
        e.yaz(X0 + 30, 19, "VERI TOPLANIYOR")
        return e

    t0, t1 = noktalar[0][0], noktalar[-1][0]
    if t1 - t0 < 60:
        t1 = t0 + 60
    degerler = [n[1] for n in noktalar] + ([acilis] if acilis else [])
    lo, hi = min(n[1] for n in noktalar), max(n[1] for n in noktalar)
    alt, ust = min(degerler), max(degerler)
    pay = (ust - alt) * 0.08 or ust * 0.0001 or 1  # ust/alt kenarda biraz bosluk
    alt, ust = alt - pay, ust + pay

    def px(t):
        return X0 + round((t - t0) / (t1 - t0) * (X1 - X0))

    def py(v):
        return Y1 - round((v - alt) / (ust - alt) * (Y1 - Y0))

    # her piksel sutunu icin son deger; aradaki bos sutunlar dogrusal doldurulur
    sutun = {}
    for t, v in noktalar:
        sutun[px(t)] = v
    xs = sorted(sutun)
    egri = {}
    for a, b in zip(xs, xs[1:]):
        for x in range(a, b):
            egri[x] = sutun[a] + (sutun[b] - sutun[a]) * (x - a) / (b - a)
    egri[xs[-1]] = sutun[xs[-1]]

    # seyrek noktali dolgu
    for x, v in egri.items():
        for y in range(py(v) + 2, Y1 + 1):
            if x % 2 == 0 and (y + x // 2) % 3 == 0:
                e.nokta(x, y)
    # kesikli acilis cizgisi
    if acilis:
        ya = py(acilis)
        for x in range(X0, X1 + 1):
            if x % 5 < 2:
                e.nokta(x, ya)
    # kalin fiyat cizgisi (2 piksel)
    onceki = None
    for x in sorted(egri):
        y = py(egri[x])
        y1, y2 = (y, y) if onceki is None else (min(y, onceki), max(y, onceki))
        for yy in range(y1, y2 + 1):
            e.nokta(x, yy)
            e.nokta(x, yy - 1)
        onceki = y
    # en yuksek / en dusuk kayitlar (sag panel icin)
    nh = max(noktalar, key=lambda n: n[1])
    nl = min(noktalar, key=lambda n: n[1])
    # guncel nokta: yanip sonen kare
    sx, sy = xs[-1], py(noktalar[-1][1])
    e.dolgu(sx - 1, sy - 2, min(X1 + 1, sx + 1), sy + 1, 255 if yanik else 0)

    # alt eksen + saat etiketleri
    for x in range(X0, X1 + 1):
        e.nokta(x, Y1 + 2)
    saat = datetime.fromtimestamp(t0).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    adim = 1 if (t1 - t0) <= 5 * 3600 else 2 if (t1 - t0) <= 10 * 3600 else 3
    while saat.timestamp() <= t1:
        x = px(saat.timestamp())
        e.nokta(x, Y1 + 3)
        if saat.hour % adim == 0:
            etiket = saat.strftime("%H")
            gx = x - e.genislik(etiket) // 2
            if 0 <= gx and gx + e.genislik(etiket) <= X1:
                e.yaz(gx, Y1 + 5, etiket)
        saat += timedelta(hours=1)

    # sag panel: en yuksek (deger + saat), en dusuk (saat + deger)
    SAG = W - 1
    e.yaz(SAG, Y0, tl(hi, ondalik), hiza="sag")
    e.ok(SAG - 20, Y0 + 7, True)
    e.yaz(SAG, Y0 + 7, datetime.fromtimestamp(nh[0]).strftime("%H:%M"), hiza="sag")
    e.ok(SAG - 20, Y1 - 6, False)
    e.yaz(SAG, Y1 - 6, datetime.fromtimestamp(nl[0]).strftime("%H:%M"), hiza="sag")
    e.yaz(SAG, Y1 + 1, tl(lo, ondalik), hiza="sag")
    return e


# ---------------------------------------------------------------- fotograf sayfasi
# Fotograflar yalnizca bu bilgisayarda, fotolar/ klasorunde durur (GitHub'a gitmez).
# fotolar/kirp.json: {"dosya.jpeg": [x0, y0, x1, y1]} ile yuz bolgesi secilebilir.
FOTO_KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fotolar")
_foto_onbellek = {}


def _foto_bitmap(yol, kutu, gw, gh):
    from PIL import Image, ImageFilter, ImageOps
    im = ImageOps.exif_transpose(Image.open(yol)).convert("L")
    if kutu:
        im = im.crop(tuple(kutu))
    im = ImageOps.fit(im, (gw, gh), Image.LANCZOS)
    im = ImageOps.equalize(ImageOps.autocontrast(im, cutoff=2)).filter(ImageFilter.SHARPEN)
    return [1 if v else 0 for v in im.convert("1").convert("L").tobytes()]  # Floyd-Steinberg tarama


def foto_listesi():
    try:
        return sorted(f for f in os.listdir(FOTO_KLASOR)
                      if f.lower().endswith((".jpg", ".jpeg", ".png")))
    except OSError:
        return []


def ciz_foto(sira=0):
    """Tek fotografi ekranin tam yuksekligine sigdirip ortalar."""
    e = Ekran()
    dosyalar = foto_listesi()
    if not dosyalar:
        e.yaz(W // 2 - 22, 18, "FOTOGRAF YOK")
        return e
    f = dosyalar[sira % len(dosyalar)]
    if f not in _foto_onbellek:
        try:
            kirp = json.load(open(os.path.join(FOTO_KLASOR, "kirp.json"), encoding="utf-8"))
        except (OSError, ValueError):
            kirp = {}
        kutu = kirp.get(f)
        oran = (kutu[2] - kutu[0]) / (kutu[3] - kutu[1]) if kutu else 2.0
        gw = max(1, min(W, round(H * oran)))
        try:
            _foto_onbellek[f] = (gw, _foto_bitmap(os.path.join(FOTO_KLASOR, f), kutu, gw, H))
        except Exception:
            _foto_onbellek[f] = (0, [])
    gw, bit = _foto_onbellek[f]
    x0 = (W - gw) // 2
    for y in range(H):
        for x in range(gw):
            if bit[y * gw + x]:
                e.nokta(x0 + x, y)
    return e


# ---------------------------------------------------------------- onizleme PNG


def png_kaydet(ekran, yol, olcek=5):
    acik, koyu, kenar = (225, 238, 255), (18, 22, 34), (40, 48, 66)
    bosluk = 6
    gw, gh = W * olcek + 2 * bosluk, H * olcek + 2 * bosluk
    satirlar = []
    for py in range(gh):
        satir = bytearray(b"\x00")
        for px in range(gw):
            x, y = (px - bosluk) // olcek, (py - bosluk) // olcek
            if not (0 <= x < W and 0 <= y < H) or px < bosluk or py < bosluk:
                renk = kenar
            elif (px - bosluk) % olcek == olcek - 1 or (py - bosluk) % olcek == olcek - 1:
                renk = koyu  # piksel izgarasi
            else:
                renk = acik if ekran.p[y * W + x] > 128 else koyu
            satir += bytes(renk)
        satirlar.append(bytes(satir))

    def blok(tip, veri):
        return struct.pack(">I", len(veri)) + tip + veri + struct.pack(">I", zlib.crc32(tip + veri))

    with open(yol, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(blok(b"IHDR", struct.pack(">IIBBBBB", gw, gh, 8, 2, 0, 0, 0)))
        f.write(blok(b"IDAT", zlib.compress(b"".join(satirlar), 9)))
        f.write(blok(b"IEND", b""))


# ---------------------------------------------------------------- calistir


def main():
    gecmis = gecmis_yukle()
    if "--onizleme" in sys.argv:
        f = banka_fiyatlari()
        png_kaydet(ciz(f), "onizleme.png")
        png_kaydet(ciz_takip(f, gecmis), "onizleme_takip.png")
        png_kaydet(ciz_takip(f, gecmis, kod="USD", baslik="DOLAR TAKIP"), "onizleme_dolar.png")
        for i, (ad, _, _) in enumerate(GRAFIK_URUNLER):
            png_kaydet(ciz_grafik(f, gecmis, i), f"onizleme_grafik_{ad.lower()}.png")
        for i in range(len(foto_listesi())):
            png_kaydet(ciz_foto(i), f"onizleme_foto{i + 1}.png")
        print("onizlemeler yazildi")
        return

    lcd = ctypes.WinDLL(DLL_PATH)
    lcd.LogiLcdInit.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
    lcd.LogiLcdInit.restype = ctypes.c_bool
    lcd.LogiLcdMonoSetBackground.argtypes = [ctypes.c_ubyte * (W * H)]
    lcd.LogiLcdMonoSetBackground.restype = ctypes.c_bool
    lcd.LogiLcdIsButtonPressed.argtypes = [ctypes.c_int]
    lcd.LogiLcdIsButtonPressed.restype = ctypes.c_bool
    # Windows acilisinda Logitech Gaming Software gec acilabilir: hazir olana kadar bekle
    while not lcd.LogiLcdInit("Dunya Katilim Fiyatlar", 1):
        time.sleep(10)
    fiyatlar, hata, son = {}, "VERI ALINIYOR", 0.0
    SAYFA_SAYISI = 4
    urun = 0  # grafik sayfasindaki urun
    foto = 0  # gosterilen fotograf
    sayfa = 0
    onceki = [False] * 4
    try:
        while True:
            simdi = time.time()
            if simdi - son >= YENILEME_SN:
                try:
                    fiyatlar, hata = banka_fiyatlari(), None
                    gecmise_ekle(gecmis, fiyatlar)
                except Exception:
                    hata = "BAGLANTI HATASI"
                son = simdi
            # sayfalar yalnizca LCD altindaki tuslarla degisir:
            # 1. tus fiyatlar; her yeni basis sirayla fotograflari gosterip fiyatlara doner, 2. tus altin takip, 3. tus dolar takip,
            # 4. tus grafik (grafikteyken her basis: altin > gumus > dolar > euro)
            tuslar = [lcd.LogiLcdIsButtonPressed(1 << i) for i in range(4)]
            for i in range(4):
                if tuslar[i] and not onceki[i]:
                    if i == 3 and sayfa == 3:
                        urun = (urun + 1) % len(GRAFIK_URUNLER)
                    if i == 0 and sayfa in (0, 4):
                        # fiyatlar > foto 1 > foto 2 > ... > fiyatlar
                        if sayfa == 0:
                            sayfa, foto = 4, 0
                        elif foto + 1 < len(foto_listesi()):
                            foto += 1
                        else:
                            sayfa = 0
                    else:
                        sayfa = i
            onceki = tuslar
            if sayfa == 0:
                ekran = ciz(fiyatlar, hata)
            elif sayfa == 1:
                ekran = ciz_takip(fiyatlar, gecmis, hata)
            elif sayfa == 2:
                ekran = ciz_takip(fiyatlar, gecmis, hata, kod="USD", baslik="DOLAR TAKIP")
            elif sayfa == 4:
                ekran = ciz_foto(foto)
            else:
                ekran = ciz_grafik(fiyatlar, gecmis, urun, hata, int(simdi * 2) % 2 == 0)
            tampon = (ctypes.c_ubyte * (W * H)).from_buffer_copy(ekran.p)
            lcd.LogiLcdMonoSetBackground(tampon)
            lcd.LogiLcdUpdate()
            time.sleep(0.1)
    finally:
        lcd.LogiLcdShutdown()


if __name__ == "__main__":
    main()
