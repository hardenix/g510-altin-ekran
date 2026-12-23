# -*- coding: utf-8 -*-
"""Hava Durumu icin Hitit temali sayfalar: Gunes Kursu, Yazilikaya'nin 12 tanrisi, Aslanli Kapi."""
import math
from datetime import datetime, timedelta

from PIL import Image, ImageDraw, ImageFilter

from g510_ekran import H, W
from hava_cizim import (BULUTLAR, BUYUK, KALIN, ORTA, ay, bulut, derece, durum, gunes, kayan_yazi, kucuk,
                        mini_ikon, siddet, tuval, yagis_ciz, yildizlar)


def bilgi_yazisi(h):
    s, g = h["current"], h["daily"]
    return (f"{durum(s['weather_code'])[1]}   •   Hissedilen {round(s['apparent_temperature'])}°   •   "
            f"Yağış ihtimali %{round(g['precipitation_probability_max'][0] or 0)}   •   "
            f"Rüzgar {round(s['wind_speed_10m'])} km/sa   •   Nem %{round(s['relative_humidity_2m'])}   •   "
            f"Gün batımı {g['sunset'][0][-5:]}   •   ")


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
        q = (x + t * 6) * math.pi / 6
        a, b = round(2 * math.sin(q)), round(-2 * math.sin(q))
        ust_a = math.cos(q) > 0
        d.point((x, y + 2 + (a if ust_a else b)), 1)
        if abs(a) != 0 or ust_a:
            d.point((x, y + 2 + (b if ust_a else a)), 1)
        if int(x + t * 6) % 6 == 3:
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
    kayan_yazi(im, X - 2, H - 11, W - 1, bilgi_yazisi(h), t)
    return im


# ---------------------------------------------------------------- 2. Yazilikaya: on iki tanri

TANRI = """
.....#.....
.....#.....
....##.....
#...###....
#...###....
#..####....
#..######..
.#.###.#...
.#.#####...
.#..####...
..#..##....
..#######..
...#######.
...####.##.
...####..#.
...###.###.
...####....
...#.#.#...
...#####...
..#.#.#.#..
..#######..
""".split()
BACAK = ("""
...##.##...
...#...##..
..##....#..
..#.....##.
.##.....#.#
.###....##.
""".split(), """
....###....
....###....
....#.#....
....#.#....
....#.##...
....#######
""".split())


def ciz_tanrilar(h, t, hata=None):
    """Yazilikaya'daki 12 tanri kabartmasi: her tanri onumuzdeki 12 saatten biri."""
    im, d = tuval()
    bas = datetime.fromisoformat(h["current"]["time"]).replace(minute=0)
    sa = h["hourly"]
    i0 = sa["time"].index(bas.strftime("%Y-%m-%dT%H:%M"))
    secili = int(t / 1.0) % 12
    for i in range(12):
        x = 2 + i * 13
        saat = bas + timedelta(hours=i)
        gelis = max(0, 1 - (t - i * 0.08) / 0.5) if t < 2 else 0  # sirayla sahneye girerler
        gx = round(x + gelis * -170)
        zipla = 1 if i == secili else 0
        yagis = sa["precipitation_probability"][i0 + i] or 0
        if yagis >= 30:  # yagis beklenen saatin tanrisi yagmur altinda
            for k in range(7):
                xx, yy = x - 1 + (k * 5 + i) % 13, 7 + int(t * 24 + k * 11 + i * 3) % 25
                d.line((xx, yy, xx, yy + 2), fill=1)
        faz = int(t * 3 + i) % 2
        for dy, satir in enumerate(TANRI + list(BACAK[faz])):
            for dx, c in enumerate(satir):
                if c == "#":
                    d.point((gx + dx, 8 + dy - zipla), 1)
        yazi = derece(sa["temperature_2m"][i0 + i])
        if i == secili:
            d.rectangle((x - 1, 0, x + 11, 6), fill=1)
        kucuk(d, x + 6, 1, yazi, 0 if i == secili else 1, "orta")
        kucuk(d, x + 5, 38, f"{saat:%H}", hiza="orta")
    d.line((0, 35, W, 35), fill=1)
    for x in range(int(-t * 6) % 4, W, 4):  # ayaklarin altinda akan zemin
        d.point((x, 36), 1)
    if hata:
        kucuk(d, W - 1, 38, "!", hiza="sag")
    return im


# ---------------------------------------------------------------- 3. Hattusa Aslanli Kapi

ASLAN = """
.##.........##.
####.#####.####
.#############.
###############
###...###...###
###.#.###.#.###
###...###...###
#######.#######
######...######
##.####.####.##
##...........##
###..#####..###
.###..###..###.
.####.....####.
..###########..
.#.#.#.#.#.#.#.
.##.#.#.#.#.##.
.#.#.#.#.#.#.#.
.####..#..####.
.####.....####.
.####.....####.
.####.....####.
#####.....#####
#.#.#.....#.#.#
#####.....#####
""".split()


def _aslan(im, x, y, t):
    d = ImageDraw.Draw(im)
    d.rectangle((x - 1, y, x + 15, y + 25), fill=0)
    for dy, satir in enumerate(ASLAN):
        for dx, c in enumerate(satir):
            if c == "#":
                d.point((x + dx, y + dy), 1)
    bak = round(math.sin(t * 0.9))  # goz bebekleri gezinir
    for gx in (4, 10):
        d.line((x + gx - 1, y + 5, x + gx + 1, y + 5), fill=0)
        d.point((x + gx + bak, y + 5), 1)
    if t % 4 < 0.25:  # goz kirpma
        for gx in (4, 10):
            d.rectangle((x + gx - 1, y + 4, x + gx + 1, y + 6), fill=1)
            d.line((x + gx - 1, y + 5, x + gx + 1, y + 5), fill=0)


def ciz_kapi(h, t, hata=None):
    """Aslanli Kapi: havanin kendisi kemerin icinden ve surlarin ustunden gorunur."""
    s, g = h["current"], h["daily"]
    tur = durum(s["weather_code"])[0]
    gunduz = bool(s["is_day"])
    im, d = tuval()
    # gokyuzu
    if not gunduz:
        yildizlar(d, W, 30, t)
    if tur in ("acik", "az", "parcali"):
        (gunes(d, 80, 17, 5, t) if gunduz else ay(d, 80, 16, 7))
    hiz = min(2 + s["wind_speed_10m"] * 0.35, 14)
    for bas, y, en, boy, arka, carpan in sorted(BULUTLAR[tur], key=lambda b: not b[4]):
        x = (bas * 90 + t * hiz * carpan) % 90 + 20
        bulut(im, x, y + 4, en, boy, arka)
    yagis_ciz(im, tur, s["wind_speed_10m"], t, siddet(s["weather_code"]), 41)
    if tur == "firtina" and t % 3.4 < 0.35:
        d.line([(82, 14), (77, 23), (83, 23), (78, 36)], fill=1, width=2)
    # surlar: kemer disini maske ile kapat
    duvar = Image.new("1", (W, H))
    dd = ImageDraw.Draw(duvar)
    dd.rectangle((0, 0, W, H), fill=1)
    kemer = [(80 + u, 3 + (abs(u) / 19) ** 2.6 * 40) for u in [v / 2 for v in range(-38, 39)]]
    dd.polygon([(61, H)] + kemer + [(99, H)], fill=0)
    if tur == "firtina" and 0.18 < t % 3.4 < 0.27:  # simsek kapidan parlar
        d.rectangle((0, 0, W, H), fill=1)
    im.paste(0, (0, 0), duvar)
    # tas orgusu
    tas = Image.new("1", (W, H))
    td = ImageDraw.Draw(tas)
    for sira, y in enumerate((0, 10, 21, 32)):
        td.line((0, y, W, y + (sira % 2)), fill=1)
        for x in range((7, 0, 11, 4)[sira], W, 19):
            td.line((x, y, x + (2 if sira % 2 else -2), y + 11), fill=1)
    im.paste(tas, (0, 0), duvar)
    kenar = duvar.convert("L").filter(ImageFilter.MinFilter(3)).convert("1")
    im.paste(1, (0, 0), Image.composite(Image.new("1", (W, H)), duvar, kenar))
    _aslan(im, 44, 18, t)
    _aslan(im, 101, 18, t + 1.7)
    # sol sur: sicaklik levhasi, sag sur: saat ve en yuksek / en dusuk
    d.rectangle((0, 3, 40, 27), fill=0)
    d.rectangle((0, 3, 40, 27), outline=1)
    sic = str(round(s["temperature_2m"]))
    yt = BUYUK if BUYUK.getlength(sic) < 31 else ORTA
    en = int(yt.getlength(sic))
    x = 18 - en // 2
    d.text((x, 2 if yt is BUYUK else 5), sic, font=yt, fill=1)
    d.ellipse((x + en + 1, 7, x + en + 4, 10), outline=1)
    d.rectangle((119, 3, W - 1, 27), fill=0)
    d.rectangle((119, 3, W - 1, 27), outline=1)
    saat_yaz(d, 149, 6, t)
    kucuk(d, 126, 13, "^")
    kucuk(d, 153, 13, derece(g["temperature_2m_max"][0]), hiza="sag")
    kucuk(d, 126, 20, "v")
    kucuk(d, 153, 20, derece(g["temperature_2m_min"][0]), hiza="sag")
    if hata:
        kucuk(d, 122, 6, "!")
    return im
