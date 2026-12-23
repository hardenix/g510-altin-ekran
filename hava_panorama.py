# -*- coding: utf-8 -*-
"""Hava Durumu ilk sayfasi: saat, tarih, hava, bilgiler ve altta animasyonlu sehir silueti."""
import math
import random
from datetime import datetime

from PIL import ImageChops, ImageDraw, ImageFont

from g510_ekran import FONT, H, W
from hava_cizim import BUYUK, KALIN, ay, bulut, derece, durum, gunes, kucuk, mini_ikon, tuval
from hava_sayfalar import uc_degerler

SAAT = ImageFont.truetype("tahomabd.ttf", 14)
GUNLER = ["PAZARTESİ", "SALI", "ÇARŞAMBA", "PERŞEMBE", "CUMA", "CUMARTESİ", "PAZAR"]
TR = {"Ç": ("C", "cengel"), "Ş": ("S", "cengel"), "Ğ": ("G", "cizgi"), "İ": ("I", "nokta"),
      "Ö": ("O", "iki"), "Ü": ("U", "iki")}
GOK_ACIK = ("acik", "az", "parcali")
YILDIZLAR = ((44, 9), (76, 12), (45, 27), (116, 20), (115, 10), (117, 30))
KEMERLER = (13, 19, 25)
DALGA = (0, 0, 1, 1, 1, 2, 3, 3, 3, 4, 5, 5)
BAYRAK = """
############
###..#######
##.####.####
##.###...###
##.####.####
###..#######
############
""".split()


def buyult(yazi):
    return yazi.replace("i", "İ").replace("ı", "I").upper()


def kucuk_tr(d, x, y, yazi, hiza="sol"):
    """3x5 yaziyi Turkce harf isaretleriyle yazar."""
    if hiza == "orta":
        x -= (sum(len(FONT[TR.get(c, c)[0]].split()[0]) + 1 for c in yazi) - 1) // 2
    for c in yazi:
        harf, isaret = TR.get(c, (c, None))
        kucuk(d, x, y, harf)
        if isaret == "cengel":
            d.line((x + 1, y + 5, x + 1, y + 6), fill=1)
        elif isaret == "nokta":
            d.point((x + 1, y - 2), 1)
        elif isaret == "iki":
            d.point([(x, y - 2), (x + 2, y - 2)], 1)
        elif isaret == "cizgi":
            d.line((x, y - 2, x + 2, y - 2), fill=1)
        x += len(FONT[harf].split()[0]) + 1


def rakam(im, x, y, yazi, saga=False):
    """Pillow bazi rakamlari 1 px kaydirir; gercek sinirina gore hizala."""
    r, d = tuval(60, 30)
    d.text((9, 5), yazi, font=SAAT, fill=1)
    r = r.crop(r.getbbox())
    im.paste(1, (x - r.width + 1 if saga else x, y), r)


# ---------------------------------------------------------------- sehir silueti


AGAC = {10: (0, 1, 2, 1, 2, 3, 1, 2, 3), 8: (0, 1, 2, 1, 2, 3, 3), 6: (0, 1, 0, 1, 2)}


def agac(d, x, taban, boy):
    yarilar = AGAC[boy]
    ust, r = taban - len(yarilar), yarilar[-1] + 1
    d.polygon([(x - r, taban), (x, ust - 1), (x + r, taban)], fill=0)  # arkasindakinden ayrilsin
    for i, r in enumerate(yarilar):
        d.line((x - r, ust + i, x + r, ust + i), fill=1)
    d.point((x, taban), 1)


def tepe(d, x0, x1, yukseklik, kar):
    """Kalin sirtli, altinda egimi izleyen golge cizgileri olan tepe; karda dolu beyaz."""
    for x in range(x0, x1 + 1):
        q = (x - x0) / (x1 - x0)
        y = round(41.4 - yukseklik * max(0, math.sin(q * math.pi)) ** 1.15)
        d.line((x, y - 1, x, 41), fill=0)
        d.line((x, y, x, 41 if kar else min(41, y + 1)), fill=1)
        if not kar:
            if (0.2 < q < 0.4 or 0.42 < q < 0.8) and y + 3 <= 40:
                d.point((x, y + 3), 1)
            if 0.5 < q < 0.68 and y + 5 <= 40:
                d.point((x, y + 5), 1)


def kale(d):
    def ust(x):
        return 31 if x < 9 else 30 + round((x - 10) * 4 / 23)

    for x in range(34):
        d.line((x, ust(x), x, 41), fill=1)
        if x % 3 != 2:  # mazgallar
            d.point((x, ust(x) - 1), 1)
    d.line((9, 28, 9, 41), fill=0)  # kose golgesi
    d.rectangle((30, 33, 34, 41), fill=1)  # uc burc
    d.line((29, 35, 29, 41), fill=0)
    d.point([(30, 32), (32, 32), (34, 32)], 1)
    d.point([(x, ust(x) + 3) for x in range(10, 29) if x % 4 != 1], 0)  # tas siralari
    d.point([(1, 34), (2, 34), (4, 34), (5, 34), (7, 34), (11, 37), (17, 38), (23, 38), (32, 36), (32, 37)], 0)
    d.rectangle((3, 38, 6, 41), fill=0)  # kapi ve kemerler
    d.line((4, 37, 5, 37), fill=0)
    for x in KEMERLER:
        d.rectangle((x, 39, x + 2, 41), fill=0)
        d.point((x + 1, 38), 0)


def bayrak(d, x, y, t):
    """Dalgalanan Turk bayragi: dolu zemin, ay ve yildiz bos."""
    en = len(BAYRAK[0])
    d.rectangle((x - 1, y - 1, x + en + 1, y + 9), fill=0)  # arkasindan ayrilsin
    d.line((x, y - 1, x, y + 10), fill=1)  # direk
    for i in range(en):
        g = DALGA[i]  # ay ve yildiz bozulmasin diye sutunlar grup grup oynar
        kay = round(1 + min(1, (g + 1) / 2) * math.sin(t * 4 - g * 0.65))
        for dy, satir in enumerate(BAYRAK):
            if satir[i] == "#":
                d.point((x + 1 + i, y + dy + kay), 1)


def kule(d, x, taban):
    d.rectangle((x - 4, taban - 14, x + 4, taban), fill=0)
    d.rectangle((x - 2, taban - 10, x + 2, taban), fill=1)
    for dy, r in ((15, 0), (14, 0), (13, 1), (12, 2), (11, 3), (6, 3)):  # kulah ve serefe
        d.line((x - r, taban - dy, x + r, taban - dy), fill=1)
    d.rectangle((x - 1, taban - 10, x + 1, taban - 8), fill=0)  # saat
    d.point((x, taban - 9), 1)
    d.line((x, taban - 4, x, taban - 3), fill=0)
    d.line((x, taban - 1, x, taban), fill=0)


def siluet(t, gunduz, tur):
    im, d = tuval()
    tepe(d, 48, 104, 6, tur == "kar")
    tepe(d, 88, 152, 8, tur == "kar")
    kale(d)
    bayrak(d, 21, 24, t)
    kule(d, 40, 41)
    for x, boy in ((47, 8), (54, 6), (139, 6), (146, 8), (154, 10)):
        agac(d, x, 41, boy)
    d.line((0, 42, W, 42), fill=1)
    if not gunduz and t % 7 < 5:  # gece kemerlerde isik
        for x in KEMERLER:
            d.line((x + 1, 40, x + 1, 41), fill=1)
    return im


def kuslar(im, yazilar, t):
    """12 saniyede bir iki kus gecer: tepelere dogru suzulup yukselir, sehrin onunden, yazilarin arkasindan."""
    d = ImageDraw.Draw(im)
    f = t % 12
    for k, (dx, dy) in enumerate(((0, 0), (-8, 2))):
        x = round(f * 20 - 6 + dx)
        y = round(28 + dy + 8 * math.exp(-((x - 80) / 28) ** 2))
        kutu = (max(0, x - 3), y - 2, min(W, x + 4), y + 3)
        if kutu[0] >= kutu[2] or yazilar.crop(kutu).getbbox():
            continue
        uc = -1 if int(t * 4 + k) % 2 else 1
        kanat = [(x - 2, y + uc), (x - 1, y), (x, y), (x + 1, y), (x + 2, y + uc)]
        for px, py in kanat:  # siyah kontur
            d.rectangle((px - 1, py - 1, px + 1, py + 1), fill=0)
        d.point(kanat, 1)


def yagis_ciz(im, sehir_im, kar, ruzgar, t):
    """Yagmur / kar yalnizca bos gokyuzunde gorunur; kaleye, tepelere ve yazilara cizilmez."""
    d = ImageDraw.Draw(im)
    rast = random.Random(3)
    egim = min(ruzgar / 30, 0.8)
    ust = [next((y for y in range(H) if sehir_im.getpixel((x, y))), H) for x in range(W)]
    for _ in range(34):
        x0, f, hiz = rast.randrange(W), rast.random(), (5 if kar else 26) + rast.random() * 5
        yol = (f * 17 + t * hiz) % 17
        y = int(24 + yol)
        x = int(x0 + yol * egim + (1.5 * math.sin(t + f * 9) if kar else 0)) % W
        if (43 < x < 118 and y < 34) or (x >= 119 and y < 31):
            continue
        boy = 1 if kar else 2
        # sehrin ustune en fazla bir piksel kala biter
        if y + boy < ust[x] and im.crop((max(0, x - 1), y - 1, min(W, x + 2), y + boy + 1)).getbbox() is None:
            d.line((x, y, x, y + boy - 1), fill=1)


# ---------------------------------------------------------------- sayfa


def simge(tur, gunduz, t):
    """27x17 hareketli hava simgesi."""
    im, d = tuval(27, 20)
    sal = round(1.4 * math.sin(t * 0.6))
    if tur in GOK_ACIK:
        x, y = (13, 8) if tur == "acik" else (9, 7)
        if gunduz:
            gunes(d, x, y, 4, t * 0.8)
        else:
            ay(d, x, y, 6)
        if tur == "az":
            bulut(im, 11 + sal, 9, 14, 7)
        elif tur == "parcali":
            bulut(im, 6 + sal, 6, 20, 10)
    elif tur == "bulut":
        bulut(im, 1 - sal, 0, 17, 9, True)
        bulut(im, 5 + sal, 5, 20, 10)
    else:
        im = mini_ikon(tur, t * 0.6)
    return im.crop((0, 0, 27, 17))


def ciz_panorama(sehir, h, t, hata=None):
    im, d = tuval()
    s, g, simdi = h["current"], h["daily"], datetime.now()
    tur, yazi = durum(s["weather_code"])
    gunduz, ruzgar = bool(s["is_day"]), s["wind_speed_10m"]

    def acilis(bas, sure):
        """Sayfa acilirken 1'den 0'a iner."""
        return max(0.0, 1 - max(0, t - bas) / sure) ** 2

    # sol: saat, tarih, gun
    y = -round(14 * acilis(0, 0.7))
    rakam(im, 18, y, f"{simdi:%H}", saga=True)
    rakam(im, 24, y, f"{simdi:%M}")
    if t % 2 < 1.4:
        d.rectangle((20, y + 2, 21, y + 3), fill=1)
        d.rectangle((20, y + 6, 21, y + 7), fill=1)
    if t > 0.5:
        kucuk(d, 21, 12, f"{simdi:%d.%m.%Y}", hiza="orta")
    if t > 0.7:
        kucuk_tr(d, 21, 18, GUNLER[simdi.weekday()], "orta")

    # orta: sehir, simge, sicaklik, durum
    en = int(KALIN.getlength(sehir))
    x = 81 - en // 2
    d.text((x, -2), sehir, font=KALIN, fill=1)
    u = 1 - acilis(0.2, 0.8)
    if x > 53:
        d.line((x - 4 - round((x - 51) * u), 5, x - 4, 5), fill=1)
        d.line((x + en + 3, 5, x + en + 3 + round((112 - x - en) * u), 5), fill=1)
    im.paste(1, (47 - round(40 * acilis(0.1, 0.8)), 9), simge(tur, gunduz, t))
    sic = str(round(s["temperature_2m"] * min(1, t / 1.2)))
    en = int(BUYUK.getlength(sic))
    birim = en < 30  # -12 gibi genis degerlerde C sigmaz
    x = 97 - (en + (14 if birim else 6)) // 2
    d.text((x, 5), sic, font=BUYUK, fill=1)
    d.ellipse((x + en + 1, 10, x + en + 4, 13), outline=1)
    if birim:
        d.text((x + en + 6, 9), "C", font=KALIN, fill=1)
    yazi = buyult(yazi)
    if t < 1.5:
        yazi = yazi[:int(t * 20)]
    if yazi:
        kucuk_tr(d, 81, 28, yazi, "orta")

    # sag: en yuksek / en dusuk, yagis, ruzgar
    for y in range(0, 31, 2):
        d.point((119, y), 1)
    k = round(45 * acilis(0.2, 0.8))
    d.rectangle((k + 123, 0, k + 125, 7), outline=1)  # termometre
    d.ellipse((k + 122, 6, k + 126, 10), fill=1)
    d.line((k + 124, 5 - round(1.5 + 1.5 * math.sin(t * 1.2)), k + 124, 7), fill=1)
    for y, ad, v in zip((0, 7), ("MAX", "MIN"), uc_degerler(h)):
        kucuk(d, k + 130, y, ad)
        kucuk(d, k + W - 1, y, derece(v), hiza="sag")
    d.line((k + 122, 13, k + W - 1, 13), fill=1)
    y = 1 if t % 3 < 0.3 else 0  # damla arada ziplar
    d.polygon([(k + 124, 15 + y), (k + 121, 20 + y), (k + 127, 20 + y)], fill=1)
    d.ellipse((k + 121, 17 + y, k + 127, 22), fill=1)
    d.point([(k + 123, 20), (k + 124, 21)], 0)
    ihtimal = round(g["precipitation_probability_max"][0] or 0)
    if ihtimal < 100:  # %100 yazinca etikete yer kalmaz
        kucuk_tr(d, k + 129, 17, "YAĞIŞ")
    kucuk(d, k + W - 1, 17, f"%{ihtimal}", hiza="sag")
    hiz = 3 + min(ruzgar, 60) * 0.35
    for y, uz, f in ((25, 6, 0), (27, 7, 3), (29, 5, 6)):  # akan ruzgar cizgileri
        for i in range(uz):
            if (i - int(t * hiz) - f) % 8 < 6:
                d.point((k + 121 + i, y), 1)
        d.point((k + 121 + uz, y - 1), 1)
    kucuk(d, k + 130, 25, f"{round(ruzgar)} KM/SA")

    if not gunduz and tur in GOK_ACIK:
        for i, nokta in enumerate(YILDIZLAR):
            if math.sin(t * 1.7 + i * 2) > -0.2:
                d.point(nokta, 1)
    yazilar = im.copy()
    sehir_im = siluet(t, gunduz, tur)
    im.paste(1, (0, round(14 * acilis(0, 0.9))), sehir_im)
    if gunduz and tur in GOK_ACIK + ("bulut",):
        kuslar(im, yazilar, t)
    if tur in ("yagmur", "kar", "firtina"):
        yagis_ciz(im, sehir_im, tur == "kar", ruzgar, t)
    if tur == "firtina" and (2.05 < t % 4 < 2.13 or 2.22 < t % 4 < 2.35):
        im = ImageChops.invert(im)  # simsek
    if hata:
        kucuk(ImageDraw.Draw(im), 43, 1, "!")
    return im
