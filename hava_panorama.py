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
YILDIZLAR = ((44, 9), (76, 12), (45, 26), (116, 20), (115, 10), (77, 27))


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


def cam(d, x, taban, yarilar=(0, 1, 0, 1, 2, 1, 2)):
    ust = taban - len(yarilar)
    for dy, r in enumerate(yarilar):
        d.line((x - r, ust + dy, x + r, ust + dy), fill=1)
    d.point((x, taban), 1)


def kucuk_cam(d, x, taban):
    cam(d, x, taban, (0, 1, 0, 1))


def kale(d, t):
    d.rectangle((7, 35, 29, 41), fill=1)  # sur
    for x in range(8, 30, 3):
        d.line((x, 34, x + 1, 34), fill=1)
    for a, c in ((1, 8), (27, 34)):  # burclar
        d.rectangle((a, 32, c, 41), fill=1)
        for x in range(a, c, 3):
            d.line((x, 31, x + 1, 31), fill=1)
        d.line((a, 34, c, 34), fill=0)
        d.line((a + 3, 36, a + 3, 37), fill=0)
    for x in (12, 19):  # kemerler
        d.rectangle((x, 39, x + 3, 41), fill=0)
        d.line((x + 1, 38, x + 2, 38), fill=0)
    d.point([(10, 37), (16, 36), (18, 38), (24, 37), (25, 39), (15, 40), (3, 39), (7, 38), (29, 39), (32, 37)], 0)
    d.line((4, 26, 4, 30), fill=1)  # dalgalanan bayrak
    for i in range(6):
        kay = round(0.5 + 0.5 * math.sin(t * 5 - i * 1.3))
        d.line((5 + i, 26 + kay, 5 + i, 28 + kay), fill=1)


def kule(d, x, taban):
    d.rectangle((x - 2, taban - 9, x + 2, taban), fill=1)
    d.line((x - 3, taban - 10, x + 3, taban - 10), fill=1)
    d.line((x - 1, taban - 11, x + 1, taban - 11), fill=1)
    d.line((x, taban - 14, x, taban - 12), fill=1)
    d.rectangle((x - 1, taban - 8, x + 1, taban - 6), fill=0)  # saat
    d.point((x, taban - 7), 1)
    d.line((x - 3, taban - 5, x + 3, taban - 5), fill=1)
    d.line((x, taban - 3, x, taban - 2), fill=0)
    d.point((x, taban), 0)


def siluet(t, gunduz, tur):
    im, d = tuval()
    kale(d, t)
    kule(d, 39, 41)
    cam(d, 46, 41)
    kucuk_cam(d, 51, 41)
    for x in range(54, 140):  # iki tepe
        k = (x - 54) % 43
        y = round(39.5 - (2.2 if x < 97 else 2.6) * math.sin(k / 43 * math.pi))
        d.point((x, y), 1)
        if 0 < k < 30:
            d.point((x, y + 1), 1)
        if tur == "kar":
            d.line((x, y, x, 41), fill=1)
        elif x % 7 < 4:
            d.point((x, 41 if y < 39 else y + 1), 1)
    kucuk_cam(d, 142, 41)
    cam(d, 148, 41)
    cam(d, 155, 41)
    d.line((0, 42, W, 42), fill=1)
    if not gunduz and t % 7 < 5:  # gece kemerlerde isik
        for x in (13, 20):
            d.line((x, 40, x + 1, 40), fill=1)
    return im


def kuslar(im, d, t):
    """12 saniyede bir iki kus gecer; yazilarin arkasinda kalirlar."""
    f = t % 12
    for k, (dx, dy) in enumerate(((0, 0), (-7, 2))):
        x, y = round(f * 22 - 12 + dx), round(28 + dy + 1.2 * math.sin(f * 2))
        kutu = (max(0, x - 3), y - 2, min(W, x + 4), y + 3)
        if kutu[0] < kutu[2] and im.crop(kutu).getbbox() is None:
            uc = -1 if int(t * 4 + k) % 2 else 1
            d.point([(x - 2, y + uc), (x - 1, y), (x, y), (x + 1, y), (x + 2, y + uc)], 1)


def yagis_ciz(im, kar, ruzgar, t):
    """Siluetin onunde ince yagmur / kar; yazilarin ustune gelmez."""
    d = ImageDraw.Draw(im)
    rast = random.Random(3)
    egim = min(ruzgar / 30, 0.8)
    for _ in range(26):
        x0, f, hiz = rast.randrange(W), rast.random(), (5 if kar else 26) + rast.random() * 5
        yol = (f * 14 + t * hiz) % 14
        y = int(28 + yol)
        x = int(x0 + yol * egim + (1.5 * math.sin(t + f * 9) if kar else 0)) % W
        if (43 < x < 118 and y < 36) or (x >= 119 and y < 33) or (x <= 41 and y < 30):
            continue
        for yy in range(y, min(y + (1 if kar else 2), 42)):
            d.point((x, yy), 0 if im.getpixel((x, yy)) else 1)


# ---------------------------------------------------------------- sayfa


def simge(tur, gunduz, t):
    """27x20 hareketli hava simgesi."""
    im, d = tuval(27, 20)
    sal = round(1.4 * math.sin(t * 0.6))
    if tur in GOK_ACIK:
        x, y = (13, 10) if tur == "acik" else (9, 8)
        if gunduz:
            gunes(d, x, y, 4, t * 0.8)
        else:
            ay(d, x, y, 6)
        if tur == "az":
            bulut(im, 11 + sal, 11, 14, 7)
        elif tur == "parcali":
            bulut(im, 6 + sal, 9, 20, 10)
    elif tur == "bulut":
        bulut(im, 1 - sal, 1, 17, 9, True)
        bulut(im, 5 + sal, 6, 20, 10)
    else:
        return mini_ikon(tur, t * 0.6)
    return im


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
    u = round(20 * (1 - acilis(0.2, 0.7)))
    d.line((21 - u, 11, 21 + u, 11), fill=1)
    d.line((18, 11, 24, 11), fill=0)
    d.line((20, 11, 22, 11), fill=1)
    d.line((21, 10, 21, 12), fill=1)
    if t > 0.5:
        kucuk(d, 21, 14, f"{simdi:%d.%m.%Y}", hiza="orta")
    if t > 0.7:
        kucuk_tr(d, 21, 20, GUNLER[simdi.weekday()], "orta")

    # orta: sehir, simge, sicaklik, durum
    en = int(KALIN.getlength(sehir))
    x = 81 - en // 2
    d.text((x, -2), sehir, font=KALIN, fill=1)
    u = 1 - acilis(0.2, 0.8)
    if x > 53:
        d.line((x - 4 - round((x - 51) * u), 5, x - 4, 5), fill=1)
        d.line((x + en + 3, 5, x + en + 3 + round((112 - x - en) * u), 5), fill=1)
    im.paste(simge(tur, gunduz, t), (47 - round(40 * acilis(0.1, 0.8)), 10))
    sic = str(round(s["temperature_2m"] * min(1, t / 1.2)))
    en = int(BUYUK.getlength(sic))
    birim = en < 30  # -12 gibi genis degerlerde C sigmaz
    x = 97 - (en + (14 if birim else 6)) // 2
    d.text((x, 7), sic, font=BUYUK, fill=1)
    d.ellipse((x + en + 1, 12, x + en + 4, 15), outline=1)
    if birim:
        d.text((x + en + 6, 11), "C", font=KALIN, fill=1)
    yazi = buyult(yazi)
    if t < 1.5:
        yazi = yazi[:int(t * 20)]
    if yazi:
        kucuk_tr(d, 81, 31, yazi, "orta")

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

    if gunduz and tur in GOK_ACIK + ("bulut",):
        kuslar(im, d, t)
    if not gunduz and tur in GOK_ACIK:
        for i, nokta in enumerate(YILDIZLAR):
            if math.sin(t * 1.7 + i * 2) > -0.2:
                d.point(nokta, 1)
    im.paste(1, (0, round(14 * acilis(0, 0.9))), siluet(t, gunduz, tur))
    if tur in ("yagmur", "kar", "firtina"):
        yagis_ciz(im, tur == "kar", ruzgar, t)
    if tur == "firtina" and (2.05 < t % 4 < 2.13 or 2.22 < t % 4 < 2.35):
        im = ImageChops.invert(im)  # simsek
    if hata:
        kucuk(ImageDraw.Draw(im), 43, 1, "!")
    return im
