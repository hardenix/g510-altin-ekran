# -*- coding: utf-8 -*-
"""Hava Durumu sayfalari: Gunes Kursu, Sade, Gunesin Yolu."""
import math
from datetime import datetime

from PIL import ImageFont

from g510_ekran import H, W
from hava_cizim import (BUYUK, KALIN, ORTA, YAZI, ay, bilgi_bandi, bulut, derece, durum, gunes, kucuk, mini_ikon,
                        tuval)

DEV = ImageFont.truetype("tahomabd.ttf", 28)


def bilgiler(h):
    s, g = h["current"], h["daily"]
    return (durum(s["weather_code"])[1],
            f"Hissedilen {round(s['apparent_temperature'])}°",
            f"Yağış ihtimali %{round(g['precipitation_probability_max'][0] or 0)}",
            f"Rüzgar {round(s['wind_speed_10m'])} km/sa",
            f"Nem %{round(s['relative_humidity_2m'])}",
            f"Gün batımı {g['sunset'][0][-5:]}")


def saat_yaz(d, x, y, t, renk=1):
    """Sag kenari x olan, iki noktasi yanip sonen saat."""
    s = datetime.now()
    kucuk(d, x - 10, y, f"{s:%H}", renk, "sag")
    if t % 1 < 0.5:
        kucuk(d, x - 8, y, ":", renk)
    kucuk(d, x, y, f"{s:%M}", renk, "sag")


def orgu(d, x0, x1, y, t):
    """Akan sac orgusu (giyos) bezemesi, 5 px yuksek."""
    for x in range(x0, x1 + 1):
        q = (x + t * 1.5) * math.pi / 6
        a, b = round(2 * math.sin(q)), round(-2 * math.sin(q))
        ust_a = math.cos(q) > 0
        d.point((x, y + 2 + (a if ust_a else b)), 1)
        if abs(a) != 0 or ust_a:
            d.point((x, y + 2 + (b if ust_a else a)), 1)
        if int(x + t * 1.5) % 6 == 3:
            d.point((x, y + 2), 1)


# ---------------------------------------------------------------- 1. Gunes Kursu


def ciz_kurs(sehir, h, t, hata=None):
    """Halkanin ortasinda sicaklik; 24 isin = bugunun 24 saati (tepe 12:00), boyu = o saatin sicakligi."""
    im, d = tuval()
    s, g = h["current"], h["daily"]
    cx, cy = 22, 21
    sic = h["hourly"]["temperature_2m"][:24]
    lo, hi = min(sic), max(sic)
    simdi = datetime.fromisoformat(s["time"]).hour
    acilis = min(1, t / 1.2)
    for i, v in enumerate(sic):
        a = math.radians(90 + i * 15)  # gece yarisi altta, saat yonunde
        boy = (1 + 5.5 * (v - lo) / max(hi - lo, 1)) * acilis
        if i == simdi and t % 0.8 < 0.4:
            continue  # simdiki saat yanip soner
        ca, sa = math.cos(a), math.sin(a)
        if i < simdi:  # gecmis saatler noktali
            for k in range(0, int(boy) + 1, 2):
                d.point((round(cx + (15 + k) * ca), round(cy + (15 + k) * sa)), 1)
        else:
            d.line((round(cx + 15 * ca), round(cy + 15 * sa),
                    round(cx + (15 + boy) * ca), round(cy + (15 + boy) * sa)), fill=1)
    d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=1)
    d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=0)
    # halkada donen isilti
    for k in range(3):
        q = t * 1.6 + k * math.tau / 3
        for e in range(4):
            d.point((round(cx + 12 * math.cos(q + e * 0.09)), round(cy + 12 * math.sin(q + e * 0.09))), 0)
    yazi = str(round(s["temperature_2m"]))
    yt = ORTA if ORTA.getlength(yazi) < 19 else KALIN
    en = int(yt.getlength(yazi))
    d.text((cx - en // 2 - 1, cy - (10 if yt is ORTA else 7)), yazi, font=yt, fill=1)
    if en < 17:
        kucuk(d, cx - en // 2 + en, cy - 6, "*")

    X = 50
    d.text((X, -2), sehir, font=KALIN, fill=1)
    saat_yaz(d, W - 2, 2, t)
    if hata:
        kucuk(d, W - 23, 2, "!", hiza="sag")
    kucuk(d, X, 14, "^")
    kucuk(d, X + 8, 14, derece(max(g["temperature_2m_max"][0], s["temperature_2m"])))
    kucuk(d, X + 28, 14, "v")
    kucuk(d, X + 36, 14, derece(min(g["temperature_2m_min"][0], s["temperature_2m"])))
    im.paste(mini_ikon(durum(s["weather_code"])[0], t).crop((0, 0, 27, 17)), (W - 29, 9))
    orgu(d, X, W - 34, 23, t)
    bilgi_bandi(im, X - 2, H - 11, W - 1, bilgiler(h), t)
    return im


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
