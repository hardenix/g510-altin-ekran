# -*- coding: utf-8 -*-
"""Hava Durumu ilk sayfasi: saat, tarih, hava, bilgiler ve altta animasyonlu sehir silueti."""
import math
import os
import random
from datetime import datetime

from PIL import Image, ImageChops, ImageDraw, ImageFont

from g510_ekran import FONT, H, W
from hava_cizim import BUYUK, KALIN, bulut, derece, durum, gunes, kucuk, mini_ikon, tuval
from hava_sayfalar import uc_degerler

SAAT = ImageFont.truetype("tahomabd.ttf", 14)
GUNLER = ["PAZARTESİ", "SALI", "ÇARŞAMBA", "PERŞEMBE", "CUMA", "CUMARTESİ", "PAZAR"]
TR = {"Ç": ("C", "cengel"), "Ş": ("S", "cengel"), "Ğ": ("G", "cizgi"), "İ": ("I", "nokta"),
      "Ö": ("O", "iki"), "Ü": ("U", "iki")}
GOK_ACIK = ("acik", "az", "parcali")
YILDIZLAR = ((44, 9), (76, 12), (45, 27), (116, 20), (115, 10), (117, 30))
KULELER = (3, 28)
KAPI = 35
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


def sur(d):
    """Hattusa'nin kerpic suru: iki kule, ucgen disler, kucuk pencereler, kapi."""
    d.rectangle((0, 37, 41, 41), fill=1)
    for x in range(1, 42, 4):  # surun disleri
        d.line((x - 1, 36, x + 1, 36), fill=1)
        d.point((x, 35), 1)
    d.line((0, 38, 41, 38), fill=0)
    for a in KULELER:
        d.rectangle((a - 1, 27, a + 11, 41), fill=0)
        d.rectangle((a, 31, a + 10, 41), fill=1)
        for x in (a + 1, a + 5, a + 9):
            d.line((x - 1, 30, x + 1, 30), fill=1)
            d.point((x, 29), 1)
        d.line((a, 32, a + 10, 32), fill=0)
        for x in (a + 2, a + 5, a + 8):  # pencereler
            d.line((x, 34, x, 35), fill=0)
    d.rectangle((KAPI, 38, KAPI + 2, 41), fill=0)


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


def resim(d, x, y, satirlar, kontur=True):
    for sira in ((0, 1) if kontur else (1,)):
        for dy, satir in enumerate(satirlar):
            for dx, c in enumerate(satir):
                if c == "#":
                    if sira:
                        d.point((x + dx, y + dy), 1)
                    else:
                        d.rectangle((x + dx - 1, y + dy - 1, x + dx + 1, y + dy + 1), fill=0)


TRAKTOR = ("######......", "#....#...#..", "#....#...#..", "############", "############", "############", ".....#######")
TEKER = ((".###.", "#...#", "#.#.#", "#...#", ".###."), (".###.", "#.#.#", "##.##", "#.#.#", ".###."))


def serit(ad):
    """sahneler/ klasorundeki hazir animasyonu kare kare (89x16) yukler."""
    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sahneler", ad + ".png")
    with Image.open(yol) as f:
        f = f.convert("1")
        return [f.crop((0, y, 89, y + 16)) for y in range(0, f.height, 16)]


SERITLER = {ad: serit(ad) for ad in ("kopru", "kuslar", "at_arabasi", "degirmen")}


def tarla(d, t):
    """Corum ovasi: ruzgarda sallanan bugday, bicerek ilerleyen traktor."""
    trk = 42 + round(t * 10) % 160  # her karede tam 1 nokta: takilmadan gider, 16 sn'de bir bastan baslar
    for i, x in enumerate(range(57, 137, 3)):
        if trk - 2 < x < trk + 14:
            continue
        if x < trk:  # bicilen yer aniz
            d.point((x, 41), 1)
            continue
        e = round(math.sin(t * 2.5 - i * 0.5))
        d.line((x, 39, x, 41), fill=1)
        d.line((x + e, 36, x + e, 38), fill=1)
        d.point([(x + e - 1, 37), (x + e + 1, 36)], 1)
    resim(d, trk, 34, TRAKTOR, False)
    d.rectangle((trk - 1, 37, trk + 4, 41), fill=0)
    resim(d, trk - 1, 37, TEKER[int(t * 5) % 2], False)
    d.rectangle((trk + 8, 39, trk + 10, 41), fill=1)
    d.point((trk + 9, 40), 0)


CUVAL = ("...#.#.#.#...", ".#.#.#.#.#.#.", ".............", "#############", ".###########.", "#############", "#############", ".###########.")
KASE = ("....#.#.#....", "..#.#.#.#.#..", ".............", "#############", ".###########.", "..#########..", "....#####....")
NOHUT = ((".###.", "##.##", "#####", "#####", ".###."), (".###.", "#####", "###.#", "#####", ".###."),
         (".###.", "#####", "#####", "##.##", ".###."), (".###.", "#####", "#.###", "#####", ".###."))


def leblebi(d, t):
    """Corum leblebisi: cuvaldan cikan iri taneler yuvarlanip kaseye gider."""
    for i in range(3):
        f = (t * 0.25 + i / 3) % 1
        zipla = round(2 * abs(math.sin(f * math.pi * 4)))
        resim(d, round(65 + f * 27), 37 - zipla, NOHUT[int(f * 16) % 4], False)
    d.rectangle((55, 33, 69, 41), fill=0)
    resim(d, 56, 34, CUVAL, False)
    d.rectangle((91, 34, 104, 41), fill=0)
    resim(d, 91, 35, KASE, False)
    kucuk_tr(d, 107, 35, "LEBLEBİ")


SAHNELER = ("tarla", "leblebi", "kopru", "kuslar", "at_arabasi", "degirmen")


def sahne_ciz(t, sahne):
    im, d = tuval()
    if sahne in SERITLER:  # tas kopru ve dere, kus surusu, at arabasi, yel degirmeni
        kareler = SERITLER[sahne]
        im.paste(kareler[int(t * 10 + 0.01) % len(kareler)], (51, 26))
    else:
        {"tarla": tarla, "leblebi": leblebi}[sahne](d, t)
    im.paste(0, (0, 0, 48, H))
    return im


def siluet(t, gunduz, tur, sahne="kopru"):
    im = sahne_ciz(t, sahne)
    d = ImageDraw.Draw(im)
    sur(d)
    bayrak(d, 14, 26, t)
    kule(d, 46, 41)
    for x, boy in ((53, 6), (139, 6), (146, 8), (154, 10)):
        if x > 140 or sahne == "tarla" or (x == 139 and sahne == "leblebi"):
            agac(d, x, 41, boy)
    d.line((0, 42, W, 42), fill=1)
    if tur == "kar":
        d.line((48, 41, W, 41), fill=1)
    if not gunduz and t % 7 < 5:  # gece pencerelerde isik
        d.line((KAPI + 1, 39, KAPI + 1, 41), fill=1)
    return im


def kuslar(im, yazilar, t):
    """16 saniyede bir iki kus gecer; yazilarin arkasinda kalirlar."""
    d = ImageDraw.Draw(im)
    f = round(t * 10) % 160
    for k, (dx, dy) in enumerate(((0, 0), (-8, 2))):
        x = 2 * f - 6 + dx  # her karede tam 2 nokta
        y = round(28 + dy + x / 53)
        kutu = (max(0, x - 3), y - 2, min(W, x + 4), y + 3)
        if kutu[0] >= kutu[2] or yazilar.crop(kutu).getbbox():
            continue
        uc = -1 if int(t * 4 + k) % 2 else 1
        kanat = [(x - 2, y + uc), (x - 1, y), (x, y), (x + 1, y), (x + 2, y + uc)]
        for px, py in kanat:  # siyah kontur
            d.rectangle((px - 1, py - 1, px + 1, py + 1), fill=0)
        d.point(kanat, 1)


def tane(d, x, y):
    """Arti seklinde kar tanesi."""
    d.point([(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], 1)


def yagis_ciz(im, sehir_im, kar, ruzgar, t):
    """Yagmur / kar yalnizca ortadaki bos gokyuzunde gorunur; kaleye ve sagdaki bilgilere hic yagmaz."""
    d = ImageDraw.Draw(im)
    rast = random.Random(3)
    egim = min(ruzgar / 30, 0.8) * (0.4 if kar else 1)
    nokta = sehir_im.load()
    ust = {x: next((y for y in range(H) if nokta[x, y]), H) for x in range(52, 118)}  # sehrin ust siniri
    for i in range(26 if kar else 60):
        x0, f, hiz = rast.randrange(W), rast.random(), (3 if kar else 26) + rast.random() * (2 if kar else 5)
        yol = (f * 17 + t * hiz) % 17
        y = int(24 + yol)
        x = int(x0 + yol * egim + (2 * math.sin(t * 0.8 + f * 9) if kar else 0)) % W
        if not 53 <= x < 116:  # solda kale, sagda bilgiler var
            continue
        r = 1 if kar and i % 3 else 0  # iri ve ufak taneler
        alt = y + (r if kar else 1)
        if alt >= min(ust[n] for n in range(x - r, x + r + 1)) - 1:
            continue
        if im.crop((x - r - 1, y - r - 1, x + r + 2, alt + 2)).getbbox() is None:
            if r:
                tane(d, x, y)
            else:
                d.line((x, y, x, alt), fill=1)


# ---------------------------------------------------------------- sayfa


def hilal(d, x, y, r):
    """Uclari kivrilan dolgun hilal; ici, saga kaymis kucuk bir daire kadar bostur."""
    ic, kay = r * 0.74, r * 0.42
    for yy in range(y - r, y + r + 1):
        for xx in range(x - r, x + r + 1):
            if (xx - x) ** 2 + (yy - y) ** 2 <= (r + 0.3) ** 2 and (xx - x - kay) ** 2 + (yy - y) ** 2 > ic ** 2:
                d.point((xx, yy), 1)


def simsek(im, t):
    """Dort saniyede bir: once zikzak simsek iner, sonra ekran iki kez parlar."""
    f = t % 4
    if 1.8 < f < 2.5:
        d = ImageDraw.Draw(im)
        yol = ((48, 8), (44, 15), (48, 16), (45, 25))  # saat kulesinin tepesine iner
        n = 2 if f < 1.9 else 3 if f < 2.0 else 4
        d.line(yol[:n], fill=1)
        d.line([(x + 1, y) for x, y in yol[:n]], fill=1)
    if 2.05 < f < 2.13 or 2.22 < f < 2.35:
        im = ImageChops.invert(im)
    return im


def simge(tur, gunduz, t):
    """27x17 hareketli hava simgesi."""
    im, d = tuval(27, 20)
    sal = round(1.4 * math.sin(t * 0.6))
    if tur in GOK_ACIK:
        x, y = (13, 8) if tur == "acik" else (9, 7)
        if gunduz:
            gunes(d, x, y, 4, t * 0.8)
        else:
            hilal(d, x - 2 if tur == "acik" else x, y, 8 if tur == "acik" else 7)
            if tur == "acik":  # hilalin yaninda goz kirpan yildiz
                d.point((20, 8), 1)
                if t % 3 < 2.2:
                    d.point([(19, 8), (21, 8), (20, 7), (20, 9)], 1)
        if tur == "az":
            bulut(im, 11 + sal, 9, 14, 7)
        elif tur == "parcali":
            bulut(im, 6 + sal, 6, 20, 10)
    elif tur == "bulut":
        bulut(im, 1 - sal, 0, 17, 9, True)
        bulut(im, 5 + sal, 5, 20, 10)
    elif tur == "kar":
        for i, x in enumerate((7, 14, 21)):  # buluttan suzulen iri taneler
            f = (t * 0.45 + i * 0.37) % 1
            tane(d, x + round(math.sin(t * 1.2 + i * 2)), round(8 + f * 9))
        d.rectangle((3, 4, 24, 9), fill=0)
        bulut(im, 3, 0, 22, 9)
    else:
        im = mini_ikon(tur, t * 0.6)
    return im.crop((0, 0, 27, 17))


def ciz_panorama(sehir, h, t, hata=None, sahne="kopru"):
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
        kucuk(d, 21, 11, f"{simdi:%d.%m.%Y}", hiza="orta")
    if t > 0.7:
        kucuk_tr(d, 21, 18, GUNLER[simdi.weekday()], "orta")

    # orta: sehir, simge, sicaklik, durum
    yazi = buyult(yazi)
    dar = sahne in ("kuslar", "at_arabasi", "degirmen")  # altta resim var: hava yazisi baslikta sehirle sirayla gorunur
    if dar and t % 9 > 5:
        x, en = 81 - 36, 72
        kucuk_tr(d, 81, 3, yazi, "orta")
    else:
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
    if t < 1.5:
        yazi = yazi[:int(t * 20)]
    if yazi and not dar:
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
    sehir_im = siluet(t, gunduz, tur, sahne)
    im.paste(1, (0, round(14 * acilis(0, 0.9))), sehir_im)
    if gunduz and sahne not in SERITLER and tur in GOK_ACIK + ("bulut",):
        kuslar(im, yazilar, t)
    if tur in ("yagmur", "kar", "firtina"):
        yagis_ciz(im, sehir_im, tur == "kar", ruzgar, t)
    if tur == "firtina":
        im = simsek(im, t)
    if hata:
        kucuk(ImageDraw.Draw(im), 43, 1, "!")
    return im
