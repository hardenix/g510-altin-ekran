# -*- coding: utf-8 -*-
"""Hava Durumu uygulamasinin ortak cizim parcalari: yazi, bulut, gunes, ay, simgeler."""
import math
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from g510_ekran import FONT, H, W

YAZI = ImageFont.truetype("tahoma.ttf", 11)
KALIN = ImageFont.truetype("tahomabd.ttf", 11)
ORTA = ImageFont.truetype("tahomabd.ttf", 15)
BUYUK = ImageFont.truetype("tahomabd.ttf", 21)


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


KAYMA_HIZI = 10  # piksel / saniye; g510_hava.KARE_SN ile karede tam 1 piksel


@lru_cache(4)
def _serit(yazi):
    """Kayan yazinin tamami, bir kez cizilir."""
    uz = int(YAZI.getlength(yazi))
    im, d = tuval(uz, 11)
    d.rectangle((0, 0, uz, 11), fill=1)
    d.text((0, -2), yazi, font=YAZI, fill=0)
    return im


def bilgi_bandi(im, x0, y, x1, bilgiler, t):
    """Alt bant: ters renkli, yavas kayan yazi."""
    en = x1 - x0 + 1
    serit = _serit("".join(b + "   •   " for b in bilgiler))
    bant = Image.new("1", (en, 11))
    for x in range(-(round(t * KAYMA_HIZI) % serit.width), en, serit.width):
        bant.paste(serit, (x, 0))
    im.paste(bant, (x0, y))
