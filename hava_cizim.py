# -*- coding: utf-8 -*-
"""Hava Durumu uygulamasinin ortak cizim parcalari: yazi, bulut, gunes, ay, yagis, simgeler."""
import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from g510_ekran import FONT, H, W

YAZI = ImageFont.truetype("tahoma.ttf", 11)
KALIN = ImageFont.truetype("tahomabd.ttf", 11)
ORTA = ImageFont.truetype("tahomabd.ttf", 15)
BUYUK = ImageFont.truetype("tahomabd.ttf", 21)

BULUTLAR = {  # (baslangic orani, y, en, boy, arka mi, hiz carpani)
    "acik": [],
    "az": [(0.55, 12, 20, 8, False, 1.0)],
    "parcali": [(0.1, 3, 22, 8, True, 0.6), (0.45, 9, 28, 12, False, 1.0)],
    "bulut": [(0.0, 0, 34, 11, True, 0.5), (0.5, 1, 30, 10, True, 0.6), (0.2, 6, 32, 12, False, 1.0),
              (0.72, 4, 26, 10, False, 0.8)],
    "sis": [(0.3, 2, 34, 11, True, 0.4)],
}
BULUTLAR["yagmur"] = BULUTLAR["kar"] = BULUTLAR["firtina"] = [
    (0.0, -2, 36, 11, True, 0.4), (0.5, -2, 36, 11, True, 0.5),
    (0.15, 0, 34, 12, False, 0.8), (0.65, -1, 32, 12, False, 0.8)]


def durum(kod):
    """WMO hava kodu -> (sahne turu, yazi)"""
    tablo = {0: ("acik", "Açık"), 1: ("az", "Az bulutlu"), 2: ("parcali", "Parçalı bulutlu"),
             3: ("bulut", "Çok bulutlu"), 45: ("sis", "Sisli"), 48: ("sis", "Kırağılı sis"),
             51: ("yagmur", "Hafif çiseleme"), 53: ("yagmur", "Çiseleme"), 55: ("yagmur", "Yoğun çiseleme"),
             56: ("yagmur", "Donan çiseleme"), 57: ("yagmur", "Donan çiseleme"),
             61: ("yagmur", "Hafif yağmur"), 63: ("yagmur", "Yağmurlu"), 65: ("yagmur", "Kuvvetli yağmur"),
             66: ("yagmur", "Donan yağmur"), 67: ("yagmur", "Donan yağmur"),
             71: ("kar", "Hafif kar"), 73: ("kar", "Karlı"), 75: ("kar", "Yoğun kar"), 77: ("kar", "Kar taneleri"),
             80: ("yagmur", "Hafif sağanak"), 81: ("yagmur", "Sağanak"), 82: ("yagmur", "Kuvvetli sağanak"),
             85: ("kar", "Kar sağanağı"), 86: ("kar", "Yoğun kar sağanağı"),
             95: ("firtina", "Gök gürültülü"), 96: ("firtina", "Dolulu fırtına"), 99: ("firtina", "Dolulu fırtına")}
    return tablo.get(kod, ("bulut", "Bulutlu"))


def siddet(kod):
    """Yagmur / kar yogunlugu."""
    if kod in (51, 56, 61, 66, 71, 80):
        return 0.5
    return 1.6 if kod in (55, 65, 67, 75, 82, 86, 99) else 1.0


def tuval(w=W, h=H):
    im = Image.new("1", (w, h))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"  # yumusatma yok
    return im, d


def kucuk(d, x, y, yazi, renk=1, hiza="sol"):
    """g510_ekran'daki 3x5 yazi; '*' derece isaretidir."""
    if hiza != "sol":
        en = sum((2 if c == "*" else len(FONT[c].split()[0])) + 1 for c in yazi) - 1
        x -= en - 1 if hiza == "sag" else en // 2
    for c in yazi:
        satirlar = ["11", "11"] if c == "*" else FONT[c].split()
        for dy, s in enumerate(satirlar):
            for dx, b in enumerate(s):
                if b == "1":
                    d.point((x + dx, y + dy), renk)
        x += len(satirlar[0]) + 1


def derece(v):
    return f"{round(v)}*"


@lru_cache(None)
def desen(w, h, tur):
    im = Image.new("1", (w, h))
    kural = {"yarim": lambda x, y: (x + y) % 2 == 0, "seyrek": lambda x, y: x % 2 == 0 and (y + x // 2) % 3 == 0}[tur]
    im.putdata([255 if kural(x, y) else 0 for y in range(h) for x in range(w)])
    return im


@lru_cache(None)
def bulut_resmi(en, boy, arka):
    """(siyah dis kenar maskesi, bulut maskesi, bulut resmi)"""
    m = Image.new("L", (en + 2, boy + 2))
    d = ImageDraw.Draw(m)
    a = boy * 0.62
    d.rounded_rectangle((1, boy - a, en, boy), radius=a / 2, fill=255)
    d.ellipse((en * 0.16, boy * 0.22, en * 0.52, boy * 0.98), fill=255)
    d.ellipse((en * 0.38, 1, en * 0.80, boy * 0.95), fill=255)
    kenar = m.filter(ImageFilter.MaxFilter(3)).convert("1")
    m = m.convert("1")
    if arka:
        return kenar, m, ImageChops.logical_and(m, desen(en + 2, boy + 2, "yarim"))
    # alt kenarda hafif golge
    golge = m.copy()
    ic = ImageChops.offset(m, 0, -3)
    ImageDraw.Draw(ic).rectangle((0, boy - 1, en + 2, boy + 2), fill=0)
    alt = ImageChops.logical_and(m, ImageChops.invert(ic))
    golge.paste(desen(en + 2, boy + 2, "yarim"), (0, 0), alt)
    return kenar, m, golge


def bulut(im, x, y, en, boy, arka=False):
    kenar, m, resim = bulut_resmi(en, boy, arka)
    k = (round(x), round(y))
    im.paste(0, k, kenar)
    im.paste(resim, k, m)


def gunes(d, cx, cy, r, t):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=1)
    for i in range(8):
        a = i * math.pi / 4 + t * 0.35
        uz = r + 5 + (1.2 * math.sin(t * 3 + i * math.pi))
        d.line((round(cx + (r + 3) * math.cos(a)), round(cy + (r + 3) * math.sin(a)),
                round(cx + uz * math.cos(a)), round(cy + uz * math.sin(a))), fill=1)


def ay(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=1)
    d.ellipse((cx - r + r * 0.75, cy - r - 1, cx + r + r * 0.75, cy + r - 1), fill=0)


def yildizlar(d, w, h, t):
    rast = random.Random(7)
    for i in range(w // 6):
        x, y, f = rast.randrange(w), rast.randrange(h), rast.random() * 6
        p = math.sin(t * 1.5 + f)
        if p > -0.5:
            d.point((x, y), 1)
        if p > 0.93:
            d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], 1)


def yagis_ciz(im, tur, ruzgar, t, yogunluk, zemin):
    """Tepesiz sahneler icin yagmur / kar; zemin: damlalarin durdugu satir."""
    d = ImageDraw.Draw(im)
    rast = random.Random(5)
    w, boy, egim = im.width, zemin - 9, min(ruzgar / 25, 1.2)
    if tur not in ("yagmur", "firtina", "kar"):
        return
    kar = tur == "kar"
    for i in range(int(w / (3.2 if kar else 2.2) * yogunluk)):
        x0, f, v = rast.randrange(w), rast.random(), (6 if kar else 38) + rast.random() * 8
        yol = (f * boy + t * v) % boy
        x = round(x0 + yol * egim + (2.5 * math.sin(t * 1.3 + f * 9) if kar else 0)) % w
        y = round(9 + yol)
        if kar:
            d.rectangle((x, y, x + (i % 3 == 0), y + (i % 3 == 0)), fill=1)
        else:
            d.line((x, y, round(x + 2 * egim), y + 2), fill=1)


def mini_ikon(tur, t):
    """5 gun sayfasi icin 27x20 hareketli simge."""
    im, d = tuval(27, 20)
    sal = round(math.sin(t * 1.2))
    if tur in ("acik", "az"):
        gunes(d, 13, 9, 4, t)
        if tur == "az":
            bulut(im, 12 + sal, 10, 13, 6)
    elif tur == "parcali":
        gunes(d, 9, 8, 3, t)
        bulut(im, 7 + sal, 6, 18, 9)
    elif tur == "bulut":
        bulut(im, 1 - sal, 1, 17, 9, True)
        bulut(im, 5 + sal, 5, 20, 10)
    elif tur == "sis":
        for i in range(5):
            kay = round(2 * math.sin(t + i))
            d.line((4 + kay + i % 2 * 2, 3 + i * 3, 21 + kay - i % 2 * 2, 3 + i * 3), fill=1)
    else:
        bulut(im, 3, 0, 21, 10)
        for i in range(5):
            x = 6 + i * 4
            if tur == "kar":
                y = 12 + (t * 5 + i * 3.3) % 8
                d.point([(x + round(math.sin(t * 2 + i)), int(y)), (x + 1 + round(math.sin(t * 2 + i)), int(y))], 1)
            else:
                y = int(12 + (t * 16 + i * 3.3) % 8)
                d.line((x, y, x - 1, y + 1), fill=1)
        if tur == "firtina" and t % 2 < 1.2:
            d.rectangle((10, 11, 17, 19), fill=0)
            d.line([(15, 10), (12, 14), (16, 14), (12, 19)], fill=1)
    return im


BILGI_SN = 4.0  # her bilgi bu kadar durur
GECIS_SN = 0.5


@lru_cache(32)
def _bilgi_resmi(yazi, en):
    im, d = tuval(en, 11)
    d.rectangle((0, 0, en, 11), fill=1)
    d.text(((en - int(YAZI.getlength(yazi))) // 2, -2), yazi, font=YAZI, fill=0)
    return im


def bilgi_bandi(im, x0, y, x1, bilgiler, t):
    """Alt bant: bilgiler sirayla sabit durur, yenisi alttan yukari kayarak gelir."""
    en = x1 - x0 + 1
    i, gecen = int(t / BILGI_SN), t % BILGI_SN
    bant = _bilgi_resmi(bilgiler[i % len(bilgiler)], en)
    if i and gecen < GECIS_SN:
        kay = round(11 * gecen / GECIS_SN)
        yeni, bant = bant, Image.new("1", (en, 11))
        bant.paste(_bilgi_resmi(bilgiler[(i - 1) % len(bilgiler)], en), (0, -kay))
        bant.paste(yeni, (0, 11 - kay))
    im.paste(bant, (x0, y))
