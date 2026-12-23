# -*- coding: utf-8 -*-
"""Hava Durumu sayfalari: Sade ve Gunesin Yolu."""
import math
from datetime import datetime

from PIL import ImageFont

from g510_ekran import H, W
from hava_cizim import BUYUK, KALIN, YAZI, ay, bilgi_bandi, bulut, derece, durum, gunes, kucuk, tuval

DEV = ImageFont.truetype("tahomabd.ttf", 28)


def bilgiler(h):
    s, g = h["current"], h["daily"]
    return (durum(s["weather_code"])[1],
            f"Hissedilen {round(s['apparent_temperature'])}°",
            f"Yağış ihtimali %{round(g['precipitation_probability_max'][0] or 0)}",
            f"Rüzgar {round(s['wind_speed_10m'])} km/sa",
            f"Nem %{round(s['relative_humidity_2m'])}",
            f"Gün batımı {g['sunset'][0][-5:]}")


# ---------------------------------------------------------------- Sade


def buyuk_ikon(tur, gunduz, t):
    """46x31, sakin hareketli hava simgesi."""
    im, d = tuval(46, 31)
    sal = round(1.5 * math.sin(t * 0.5))
    if tur in ("acik", "az", "parcali"):
        x = 22 if tur == "acik" else 15
        if gunduz:
            gunes(d, x, 14 if tur == "acik" else 11, 7 if tur == "acik" else 5, t * 0.4)
        else:
            ay(d, x, 13, 9)
        if tur == "az":
            bulut(im, 21 + sal, 15, 21, 10)
        elif tur == "parcali":
            bulut(im, 11 + sal, 11, 32, 16)
    elif tur == "bulut":
        bulut(im, 2 - sal, 2, 28, 14, True)
        bulut(im, 8 + sal, 10, 35, 17)
    elif tur == "sis":
        for i in range(6):
            k = round(3 * math.sin(t * 0.5 + i))
            d.rectangle((6 + k + i % 2 * 3, 3 + i * 4, 39 + k - i % 2 * 3, 4 + i * 4), fill=1)
    else:
        bulut(im, 5, 0, 36, 17)
        for i in range(7):
            x = 9 + i * 5
            if tur == "kar":
                x, y = x + round(math.sin(t + i)), int(18 + (t * 3 + i * 5.3) % 12)
                d.rectangle((x, y, x + 1, y + 1), fill=1)
            else:
                y = int(18 + (t * 12 + i * 5.3) % 12)
                d.line((x, y, x - 1, y + 3), fill=1)
        if tur == "firtina" and t % 3 < 1.6:
            d.rectangle((17, 18, 29, 30), fill=0)
            d.line([(25, 16), (19, 23), (26, 23), (20, 30)], fill=1, width=2)
    return im


def uc_degerler(h):
    """Gunun en yuksek ve en dusuk sicakligi (su anki deger de sayilir)."""
    s, g = h["current"]["temperature_2m"], h["daily"]
    return max(g["temperature_2m_max"][0], s), min(g["temperature_2m_min"][0], s)


def ciz_sade(sehir, h, t, hata=None):
    im, d = tuval()
    s = h["current"]
    im.paste(buyuk_ikon(durum(s["weather_code"])[0], bool(s["is_day"]), t), (0, 0))
    sic = str(round(s["temperature_2m"]))
    en = int(DEV.getlength(sic))
    x = 78 - en // 2
    d.text((x, -3), sic, font=DEV, fill=1)
    d.ellipse((x + en + 1, 4, x + en + 6, 9), outline=1)
    saat = f"{datetime.now():%H:%M}"
    d.text((W - int(KALIN.getlength(saat)), -2), saat, font=KALIN, fill=1)
    for y, ok, v in zip((9, 20), "^v", uc_degerler(h)):
        yazi = f"{round(v)}°"
        kucuk(d, 124, y + 3, ok)
        d.text((W - int(YAZI.getlength(yazi)), y - 1), yazi, font=YAZI, fill=1)
    for y in range(0, 31, 2):
        d.point((117, y), 1)
    if hata:
        kucuk(d, 113, 1, "!")
    bilgi_bandi(im, 0, H - 11, W - 1, (sehir,) + bilgiler(h), t)
    return im


# ---------------------------------------------------------------- Gunesin yolu


def ciz_yol(sehir, h, t, hata=None, simdi=None):
    """Yay, gun dogumundan batimina gunesin yolu; gece batimdan doguma ayin yolu."""
    im, d = tuval()
    g = h["daily"]
    simdi = simdi or datetime.now()
    dogus, batis = (datetime.fromisoformat(g[k][0]) for k in ("sunrise", "sunset"))
    a, b, m = (z.hour * 60 + z.minute for z in (dogus, batis, simdi))
    gunduz = a <= m < b
    if gunduz:
        p, sol, sag = (m - a) / (b - a), dogus, batis
    else:
        p, sol, sag = (m - b) % 1440 / ((a - b) % 1440), batis, dogus

    def yer(q):
        return round(18 + q * 124), round(23 - 19 * math.sin(math.pi * q))

    for i in range(241):
        if i / 240 <= p or i % 6 == 0:  # gecilen yol dolu, kalan noktali
            d.point(yer(i / 240), 1)
    d.line((8, 24, 151, 24), fill=1)
    x, y = yer(p)
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=0)
    if gunduz:
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=1)
        for k in range(8):
            q = k * math.pi / 4
            d.point((round(x + 5 * math.cos(q)), round(y + 5 * math.sin(q))), 1)
    else:
        ay(d, x, y, 5)
    d.rectangle((0, 25, W, 31), fill=0)
    kucuk(d, 18, 26, f"{sol:%H:%M}", hiza="orta")
    kucuk(d, 142, 26, f"{sag:%H:%M}", hiza="orta")
    sic = str(round(h["current"]["temperature_2m"]))
    en = int(BUYUK.getlength(sic))
    x = 79 - en // 2
    d.rectangle((x - 2, 12, x + en + 7, 23), fill=0)
    d.text((x, 3), sic, font=BUYUK, fill=1)
    d.ellipse((x + en + 1, 11, x + en + 5, 15), outline=1)
    kucuk(d, 0, 1, f"{datetime.now():%H:%M}")
    for y, ok, v in zip((1, 8), "^v", uc_degerler(h)):
        kucuk(d, W - 20, y, ok)
        kucuk(d, W - 1, y, derece(v), hiza="sag")
    if hata:
        kucuk(d, 22, 1, "!")
    bilgi_bandi(im, 0, H - 11, W - 1, (sehir,) + bilgiler(h), t)
    return im
