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
from datetime import datetime

W, H = 160, 43
YENILEME_SN = 120
SAYFA_SN = 10      # iki sayfa arasinda otomatik gecis suresi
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


# ---------------------------------------------------------------- gun ici gecmis ve trend

GECMIS_DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gecmis.json")
ALARM_ESIK = 1.0        # acilisa gore |%| bunu gecerse satir adi ters renk yanar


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
    for kod, (_, satis, _) in fiyatlar.items():
        g["noktalar"].setdefault(kod, []).append([simdi, sayi(satis)])
    github_birlestir(g)
    with open(GECMIS_DOSYA, "w", encoding="utf-8") as f:
        json.dump(g, f)


def acilisa_gore(noktalar):
    """Gunun ilk kaydina gore yuzde degisim (veri yoksa None)."""
    if not noktalar:
        return None
    acilis, son = noktalar[0][1], noktalar[-1][1]
    return (son - acilis) / acilis * 100


def _yuzde_yaz(e, x_sag, y, yuzde):
    metin = f"{abs(yuzde):.2f}".replace(".", ",")
    e.yaz(x_sag, y, metin, hiza="sag")
    e.ok(x_sag - e.genislik(metin) - 2, y, yuzde >= 0)


def mini_grafik(e, x0, y0, gen, yuk, noktalar):
    if len(noktalar) < 2:
        for x in range(x0, x0 + gen, 3):
            e.nokta(x, y0 + yuk // 2)
        return
    degerler = [n[1] for n in noktalar]
    # genislige yeniden ornekle
    orn = [degerler[min(len(degerler) - 1, i * len(degerler) // gen)] for i in range(gen)]
    orn[-1] = degerler[-1]
    lo, hi = min(orn), max(orn)
    aralik = (hi - lo) or 1
    onceki = None
    for i, v in enumerate(orn):
        py = y0 + yuk - 1 - round((v - lo) / aralik * (yuk - 1))
        if onceki is not None:  # sutunlar arasini dikey bagla
            for yy in range(min(onceki, py), max(onceki, py) + 1):
                e.nokta(x0 + i, yy)
        e.nokta(x0 + i, py)
        onceki = py


def ciz_trend(fiyatlar, gecmis, hata=None):
    e = Ekran()
    e.dolgu(0, 0, W - 1, 6)
    e.yaz(2, 1, "GUN ICI TREND", 0)
    e.yaz(W - 3, 1, datetime.now().strftime("%H:%M"), 0, "sag")
    ACL, GRF0, GRF1 = 58, 66, 160
    e.yaz(ACL, 9, "ACILIS", hiza="sag")
    e.yaz(GRF0 + (GRF1 - GRF0) // 2 - 12, 9, "GRAFIK")
    for x in range(0, W, 2):
        e.nokta(x, 15)
    satirlar = [("ALTIN", "XAU"), ("GUMUS", "XAG"), ("DOLAR", "USD"), ("EURO", "EUR")]
    for i, (ad, kod) in enumerate(satirlar):
        y = 17 + i * 7
        noktalar = gecmis["noktalar"].get(kod, [])
        acl = acilisa_gore(noktalar)
        if acl is not None and abs(acl) >= ALARM_ESIK:  # buyuk hareket: ters renk
            e.dolgu(0, y - 1, e.genislik(ad) + 1, y + 5)
            e.yaz(1, y, ad, 0)
        else:
            e.yaz(0, y, ad)
        if acl is None:
            e.yaz(ACL, y, "-", hiza="sag")
        else:
            _yuzde_yaz(e, ACL, y, acl)
        mini_grafik(e, GRF0, y, GRF1 - GRF0, 5, noktalar)
    if hata:
        e.dolgu(W - 9, 0, W - 1, 6, 0)
        e.yaz(W - 5, 1, "!", 255)
    return e


# ---------------------------------------------------------------- altin takip

def tl(deger):
    """6055.06 -> '6.055,06'"""
    return f"{deger:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def ciz_takip(fiyatlar, gecmis, hata=None):
    e = Ekran()
    e.dolgu(0, 0, W - 1, 6)
    e.yaz(2, 1, "ALTIN TAKIP", 0)
    e.yaz(W - 3, 1, datetime.now().strftime("%H:%M"), 0, "sag")
    noktalar = gecmis["noktalar"].get("XAU", [])
    xau = fiyatlar.get("XAU")
    DEG, SAAT = 104, 159
    # 1) simdi: alirsan / satarsan
    if xau:
        e.yaz(0, 9, "AL")
        e.yaz(DEG - 46, 9, xau[1], hiza="sag")
        e.yaz(DEG - 26, 9, "SAT")
        e.yaz(SAAT, 9, xau[0], hiza="sag")
    for x in range(0, W, 2):
        e.nokta(x, 15)
    # 2-3) gunun en dusugu / en yuksegi (banka satis fiyati, kaydedilenler)
    if xau:  # en guncel fiyat da hesaba katilsin
        noktalar = noktalar + [[int(time.time()), sayi(xau[1])]]
    if noktalar:
        dusuk = min(noktalar, key=lambda n: n[1])
        yuksek = max(noktalar, key=lambda n: n[1])
        for y, ad, n in ((17, "GUN EN DUSUK", dusuk), (24, "GUN EN YUKSEK", yuksek)):
            e.yaz(0, y, ad)
            e.yaz(DEG + 12, y, tl(n[1]), hiza="sag")
            e.yaz(SAAT, y, datetime.fromtimestamp(n[0]).strftime("%H:%M"), hiza="sag")
        if xau:  # dipten ne kadar uzakta
            fark = (sayi(xau[1]) - dusuk[1]) / dusuk[1] * 100
            e.yaz(0, 31, "DIPTEN UZAKLIK")
            _yuzde_yaz(e, SAAT, 31, fark)
    else:
        e.yaz(0, 24, "VERI TOPLANIYOR")
    if hata:
        e.dolgu(W - 9, 0, W - 1, 6, 0)
        e.yaz(W - 5, 1, "!", 255)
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
        png_kaydet(ciz_trend(f, gecmis), "onizleme_trend.png")
        png_kaydet(ciz_takip(f, gecmis), "onizleme_takip.png")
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
    SAYFA_SAYISI = 3
    sayfa, sayfa_zaman, elle_zaman = 0, time.time(), 0.0
    onceki = [False, False]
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
            # LCD altindaki tuslar: 1 onceki sayfa, 2 sonraki sayfa
            tuslar = [lcd.LogiLcdIsButtonPressed(1), lcd.LogiLcdIsButtonPressed(2)]
            for i in range(2):
                if tuslar[i] and not onceki[i]:
                    sayfa = (sayfa + (1 if i == 1 else -1)) % SAYFA_SAYISI
                    elle_zaman = simdi
            onceki = tuslar
            # tusa 60 sn basilmadiysa SAYFA_SN saniyede bir otomatik gecis
            if simdi - elle_zaman > 60 and simdi - sayfa_zaman >= SAYFA_SN:
                sayfa, sayfa_zaman = (sayfa + 1) % SAYFA_SAYISI, simdi
            if sayfa == 0:
                ekran = ciz(fiyatlar, hata)
            elif sayfa == 1:
                ekran = ciz_trend(fiyatlar, gecmis, hata)
            else:
                ekran = ciz_takip(fiyatlar, gecmis, hata)
            tampon = (ctypes.c_ubyte * (W * H)).from_buffer_copy(ekran.p)
            lcd.LogiLcdMonoSetBackground(tampon)
            lcd.LogiLcdUpdate()
            time.sleep(0.1)
    finally:
        lcd.LogiLcdShutdown()


if __name__ == "__main__":
    main()
