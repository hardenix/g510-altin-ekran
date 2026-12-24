# -*- coding: utf-8 -*-
"""Bilgisayar uygulamasinin dort sayfasi.

v: anlik degerler (cpu, gpu, ram, disk yuzde; isi ekran kartinin, isi_cpu islemcinin sicakligi; fan devir; bos GB)
   okunamayan deger None olur
g: gecmis yuzde listeleri (cpu, gpu, ram), en yeni deger sonda
"""
import math

from g510_ekran import FONT, H, W
from hava_cizim import KALIN, kucuk, tuval
from hava_panorama import TR, kucuk_tr


def grafik(d, x, y, en, boy, dizi):
    """Dolu alan grafigi: en yeni deger sagda."""
    for i, p in enumerate(dizi[-en:]):
        yk = max(1, round(p / 100 * boy))
        d.line((x + i, y + boy - yk, x + i, y + boy - 1), fill=1)


def derece(isi):
    return "" if isi is None else f"{isi}*"


def isili(ad, isi):
    return ad if isi is None else f"{ad} {isi}*C"


def isili_tr(d, cx, y, ad, isi):
    """Turkce harfli ad + sicaklik, ortali."""
    def en(yazi):
        return sum((2 if c == "*" else len(FONT[TR.get(c, (c,))[0]].split()[0])) + 1 for c in yazi)

    ek = derece(isi)
    x = cx - (en(f"{ad} {ek}" if ek else ad) - 1) // 2
    kucuk_tr(d, x, y, ad)
    kucuk(d, x + en(ad + " "), y, ek)


def devir(rpm):
    return "--" if rpm is None else f"{rpm} RPM"


def orta(d, x, y, yazi):
    k = KALIN.getbbox(yazi)
    d.text((x - (k[0] + k[2]) // 2, y - k[1]), yazi, font=KALIN, fill=1)


def yuzde(d, x, y, n):
    """Kalin sayi + kucuk yuzde isareti, ortali."""
    s = "--" if n is None else str(round(n))
    k = KALIN.getbbox(s)
    en = k[2] - k[0] + 5
    x0 = x - en // 2
    kucuk(d, x0, y + 3, "%")
    d.text((x0 + 5 - k[0], y - k[1]), s, font=KALIN, fill=1)


def ciz_sablon(v, g, t):
    """2021 sablonunun benzeri: ustte tarih, ad, saat; altta dort sutun."""
    im, d = tuval()
    kucuk(d, 1, 2, v["tarih"])
    kucuk_tr(d, 80, 2, v["ad"], "orta")
    kucuk(d, W - 2, 2, v["saat"] if t % 2 < 1.4 else v["saat"].replace(":", " "), hiza="sag")
    d.line((0, 9, W, 9), fill=1)
    for i, (ad, ek, dizi, deger) in enumerate((("CPU", derece(v["isi_cpu"]), "cpu", v["cpu"]),
                                               ("GPU", derece(v["isi"]), "gpu", v["gpu"]),
                                               ("RAM", "", "ram", v["ram"]), ("C:", "BOŞ", None, v["disk"]))):
        x = i * 40
        if i:
            for y in range(11, H, 2):
                d.point((x, y), 1)
        kucuk(d, x + 3, 12, ad)
        if ek:
            kucuk_tr(d, x + 38 - 4 * len(ek) + 1, 12, ek) if ek == "BOŞ" else kucuk(d, x + 38, 12, ek, hiza="sag")
        if dizi:
            d.rectangle((x + 3, 19, x + 38, 31), outline=1)
            grafik(d, x + 4, 20, 34, 11, g[dizi])
            yuzde(d, x + 21, 34, deger)
        else:  # disk: silindir gibi dolan kutu
            d.rectangle((x + 3, 19, x + 38, 31), outline=1)
            dolu = max(1, round(32 * (deger or 0) / 100))
            d.rectangle((x + 5, 21, x + 4 + dolu, 29), fill=1)
            kucuk_tr(d, x + 21, 35, "--" if v["bos"] is None else f"{v['bos']} GB", "orta")
    return im


def kadran(im, d, cx, cy, r, p, kalin=4, cizgi=2):
    a0 = math.pi * (1 + (p or 0) / 100)
    for i in range(0, 181, 2):  # dis yay; dolu kismi kalin
        a = math.pi + math.radians(i)
        dolu = a <= a0
        for rr in (range(r, r - kalin, -1) if dolu else (r,)):
            d.point((round(cx + rr * math.cos(a)), round(cy + rr * math.sin(a))), 1)
    for i in range(0, 101, 25):  # cizgiler
        a = math.pi * (1 + i / 100)
        d.line((round(cx + (r + 1) * math.cos(a)), round(cy + (r + 1) * math.sin(a)),
                round(cx + (r + cizgi) * math.cos(a)), round(cy + (r + cizgi) * math.sin(a))), fill=1)
    uz = r - kalin - 2
    x, y = cx + uz * math.cos(a0), cy + uz * math.sin(a0)
    d.line((cx, cy, round(x), round(y)), fill=1)
    d.line((cx, cy - 1, round(x), round(y)), fill=1)
    d.rectangle((cx - 1, cy - 1, cx + 1, cy + 1), fill=1)


def ciz_kadran(v, g, t):
    """Uc ibreli gosterge: araba gosterge paneli gibi."""
    im, d = tuval()
    for cx, ad, isi, p in ((27, "İŞLEMCİ", v["isi_cpu"], v["cpu"]), (80, "EKRAN", v["isi"], v["gpu"]), (133, "RAM", None, v["ram"])):
        kadran(im, d, cx, 22, 19, p)
        yuzde(d, cx, 26, p)
        isili_tr(d, cx, 37, ad, isi)
    for x in (53, 107):
        for y in range(26, H, 2):
            d.point((x, y), 1)
    return im


def fan(d, cx, cy, r, aci):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=1)
    for k in range(4):
        a = aci + k * math.pi / 2
        u = [(cx, cy)]
        u += [(cx + (r - 2) * math.cos(a + b), cy + (r - 2) * math.sin(a + b)) for b in (0.05, 0.4, 0.75)]
        d.polygon([(round(x), round(y)) for x, y in u], fill=1)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=1)
    d.point((cx, cy), 0)


def ciz_grafik(v, g, t):
    """Solda akan iki grafik, sagda donen fan, sicaklik ve RAM."""
    im, d = tuval()
    for y, ad, k in ((0, "İŞLEMCİ", "cpu"), (22, "EKRAN KARTI", "gpu")):
        kucuk_tr(d, 0, y + 2, ad)
        kucuk(d, 99, y + 2, "--" if v[k] is None else f"%{round(v[k])}", hiza="sag")
        for x in range(0, 100, 2):
            d.point((x, y + 9), 1)
        grafik(d, 0, y + 9, 100, 12, g[k])
    for y in range(0, H, 2):
        d.point((103, y), 1)
    fan(d, 117, 11, 10, v["fan_aci"])
    yazi = "--" if v["isi"] is None else str(v["isi"])
    orta(d, 143, 2, yazi)
    k = KALIN.getbbox(yazi)
    sag = 143 - (k[0] + k[2]) // 2 + k[2]
    d.ellipse((sag + 1, 1, sag + 4, 4), outline=1)
    kucuk(d, 144, 15, devir(v["fan"]), hiza="orta")
    d.line((107, 24, W, 24), fill=1)
    kucuk(d, 107, 27, "RAM")
    kucuk(d, W - 1, 27, f"%{round(v['ram'])}", hiza="sag")
    d.rectangle((107, 35, W - 1, 41), outline=1)
    d.rectangle((109, 37, 109 + round(48 * v["ram"] / 100), 39), fill=1)
    return im


def fan_adimi(rpm):
    """Bir karede donecek aci (radyan): devirle orantili. 4 kanat 45 dereceyi gecerse ters donuyor gibi gorunur."""
    return math.radians(min(35, (rpm or 0) * 0.012))


def ciz_kadranli_sablon(v, g, t):
    """1. tasarimin duzeni: ustte tarih, ad, saat; altta uc kadran ve devrine gore donen fan."""
    im, d = tuval()
    kucuk(d, 1, 2, v["tarih"])
    kucuk_tr(d, 80, 2, v["ad"], "orta")
    kucuk(d, W - 2, 2, v["saat"] if t % 2 < 1.4 else v["saat"].replace(":", " "), hiza="sag")
    d.line((0, 9, W, 9), fill=1)
    for i, (ad, p) in enumerate(((isili("CPU", v["isi_cpu"]), v["cpu"]), (isili("GPU", v["isi"]), v["gpu"]), ("RAM", v["ram"]))):
        cx = 20 + i * 40
        kucuk(d, cx, 11, ad, hiza="orta")
        kadran(im, d, cx, 31, 13, p, 3, 1)
        yuzde(d, cx, 34, p)
        for y in range(11, H, 2):
            d.point((40 + i * 40, y), 1)
    kucuk(d, 141, 11, "FAN", hiza="orta")
    fan(d, 141, 26, 9, v["fan_aci"])
    kucuk(d, 141, 37, devir(v["fan"]), hiza="orta")
    return im


SAYFALAR = (ciz_sablon, ciz_kadran, ciz_grafik, ciz_kadranli_sablon)
