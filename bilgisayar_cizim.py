# -*- coding: utf-8 -*-
"""Bilgisayar uygulamasinin ekrani: ustte tarih, ad, saat; altta uc kadran ve devrine gore donen fan.

v: anlik degerler (cpu, gpu, ram yuzde; isi ekran kartinin, isi_cpu islemcinin sicakligi; fan devir;
   fan_aci radyan; tarih, saat, ad yazi). Okunamayan deger None olur.
"""
import math

from g510_ekran import H, W
from hava_cizim import KALIN, kucuk, tuval
from hava_panorama import kucuk_tr


def isili(ad, isi):
    return ad if isi is None else f"{ad} {isi}*C"


def devir(rpm):
    return "--" if rpm is None else f"{rpm} RPM"


def yuzde(d, x, y, n):
    """Kalin sayi + kucuk yuzde isareti, ortali."""
    s = "--" if n is None else str(round(n))
    k = KALIN.getbbox(s)
    en = k[2] - k[0] + 5
    x0 = x - en // 2
    kucuk(d, x0, y + 3, "%")
    d.text((x0 + 5 - k[0], y - k[1]), s, font=KALIN, fill=1)


def kadran(d, cx, cy, r, p):
    kalin = 3
    a0 = math.pi * (1 + (p or 0) / 100)
    for i in range(0, 181, 2):  # dis yay; dolu kismi kalin
        a = math.pi + math.radians(i)
        dolu = a <= a0
        for rr in (range(r, r - kalin, -1) if dolu else (r,)):
            d.point((round(cx + rr * math.cos(a)), round(cy + rr * math.sin(a))), 1)
    for i in range(0, 101, 25):  # cizgiler
        a = math.pi * (1 + i / 100)
        d.point((round(cx + (r + 1) * math.cos(a)), round(cy + (r + 1) * math.sin(a))), 1)
    uz = r - kalin - 2
    x, y = cx + uz * math.cos(a0), cy + uz * math.sin(a0)
    d.line((cx, cy, round(x), round(y)), fill=1)
    d.line((cx, cy - 1, round(x), round(y)), fill=1)
    d.rectangle((cx - 1, cy - 1, cx + 1, cy + 1), fill=1)


def fan(d, cx, cy, r, aci):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=1)
    for k in range(4):
        a = aci + k * math.pi / 2
        u = [(cx, cy)]
        u += [(cx + (r - 2) * math.cos(a + b), cy + (r - 2) * math.sin(a + b)) for b in (0.05, 0.4, 0.75)]
        d.polygon([(round(x), round(y)) for x, y in u], fill=1)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=1)
    d.point((cx, cy), 0)


def fan_adimi(rpm):
    """Bir karede donecek aci (radyan): devirle orantili. 4 kanat 45 dereceyi gecerse ters donuyor gibi gorunur."""
    return math.radians(min(35, (rpm or 0) * 0.012))


def ciz(v, t):
    im, d = tuval()
    kucuk(d, 1, 2, v["tarih"])
    kucuk_tr(d, 80, 2, v["ad"], "orta")
    kucuk(d, W - 2, 2, v["saat"] if t % 2 < 1.4 else v["saat"].replace(":", " "), hiza="sag")
    d.line((0, 9, W, 9), fill=1)
    for i, (ad, p) in enumerate(((isili("CPU", v["isi_cpu"]), v["cpu"]), (isili("GPU", v["isi"]), v["gpu"]), ("RAM", v["ram"]))):
        cx = 20 + i * 40
        kucuk(d, cx, 11, ad, hiza="orta")
        kadran(d, cx, 31, 13, p)
        yuzde(d, cx, 34, p)
        for y in range(11, H, 2):
            d.point((40 + i * 40, y), 1)
    kucuk(d, 141, 11, "FAN", hiza="orta")
    fan(d, 141, 26, 9, v["fan_aci"])
    kucuk(d, 141, 37, devir(v["fan"]), hiza="orta")
    return im
