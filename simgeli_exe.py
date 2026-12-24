# -*- coding: utf-8 -*-
"""Logitech'in uygulama listesinde her programin kendi simgesi gorunsun diye pythonw.exe'nin
simgesi degistirilmis kopyalarini programlar/ klasorune uretir.

Logitech Gaming Software simgeyi programin .exe dosyasindan alir; hepsi pythonw.exe ile acilinca
hepsinde Python simgesi cikar. baslangica_ekle.ps1 bu betigi calistirir; eksik ya da eskimis dosya
yoksa hicbir sey yapmaz. Fotograflar uygulamasinin simgesi, varsa fotolar/ klasorundeki ilk iki
fotograftan bu bilgisayarda uretilir (fotolar/simge_kirp.json: {"dosya": [x0, y0, x1, y1]}).
"""
import ctypes
import hashlib
import io
import json
import os
import shutil
import struct
import sys
from ctypes import wintypes

from PIL import Image, ImageDraw, ImageOps

KLASOR = os.path.dirname(os.path.abspath(__file__))
HEDEF = os.path.join(KLASOR, "programlar")
SIMGELER = os.path.join(KLASOR, "simgeler")
FOTOLAR = os.path.join(KLASOR, "fotolar")
PROGRAMLAR = {"G510 Altin Ekrani": "fiyat", "G510 Hava Durumu": "hava", "G510 Fotograflar": "fotograf",
              "G510 Bilgisayar": "bilgisayar"}
BOYLAR = (256, 48, 32, 24, 16)
RT_ICON, RT_GROUP_ICON = 3, 14


def foto_dosyalari():
    try:
        return sorted(f for f in os.listdir(FOTOLAR) if f.lower().endswith((".jpg", ".jpeg", ".png")))[:2]
    except OSError:
        return []


def foto_simgesi():
    """Yuvarlak cercevenin icinde bir ya da yan yana iki fotograf."""
    try:
        with open(os.path.join(FOTOLAR, "simge_kirp.json"), encoding="utf-8") as f:
            kirp = json.load(f)
    except (OSError, ValueError):
        kirp = {}
    dosyalar = foto_dosyalari()
    s, en = 1024, 880 // len(dosyalar)
    im = Image.new("RGB", (s, s), "white")
    for i, ad in enumerate(dosyalar):
        with Image.open(os.path.join(FOTOLAR, ad)) as acik:
            f = ImageOps.exif_transpose(acik).convert("RGB")
        if ad in kirp:
            f = f.crop(tuple(kirp[ad]))
        im.paste(ImageOps.fit(f, (en, 880), Image.LANCZOS), (72 + i * en, 72))
    if len(dosyalar) == 2:
        ImageDraw.Draw(im).rectangle((s // 2 - 9, 60, s // 2 + 9, s - 60), fill="white")
    maske = Image.new("L", (s, s), 0)
    ImageDraw.Draw(maske).ellipse((78, 78, s - 78, s - 78), fill=255)
    im = im.convert("RGBA")
    im.putalpha(maske)
    im = im.resize((256, 256), Image.LANCZOS)
    im.alpha_composite(Image.open(os.path.join(SIMGELER, "cerceve.png")).convert("RGBA"))
    return im


def simge_al(ad):
    if ad == "fotograf" and foto_dosyalari():
        return foto_simgesi()
    return Image.open(os.path.join(SIMGELER, ad + ".png")).convert("RGBA")


def simge_izi(ad):
    """Simgenin kaynak dosyalarinin ozeti; degisince program yeniden uretilir."""
    y = [os.path.join(SIMGELER, ad + ".png"), os.path.join(SIMGELER, "cerceve.png")]
    if ad == "fotograf":
        y += [os.path.join(FOTOLAR, f) for f in foto_dosyalari() + ["simge_kirp.json"]]
    ozet = hashlib.sha1()
    for x in y:
        if os.path.exists(x):
            with open(x, "rb") as f:
                ozet.update(f.read())
    return ozet.hexdigest()


def imzayi_sil(yol):
    """Simge degisince Python'un imzasi gecersiz kalir; bozuk imza yerine imzasiz dosya birakilir."""
    with open(yol, "rb") as f:
        b = bytearray(f.read())
    ust = struct.unpack_from("<I", b, 0x3C)[0] + 24
    dizin = ust + (112 if struct.unpack_from("<H", b, ust)[0] == 0x20B else 96) + 4 * 8
    yer, boy = struct.unpack_from("<II", b, dizin)
    if yer and yer + boy == len(b):
        struct.pack_into("<II", b, dizin, 0, 0)
        struct.pack_into("<I", b, ust + 64, 0)
        with open(yol, "wb") as f:
            f.write(b[:yer])


def ikon_verisi(im, s):
    q = im if im.width == s else im.resize((s, s), Image.LANCZOS)
    if s == 256:
        f = io.BytesIO()
        q.save(f, "PNG")
        return f.getvalue()
    pikseller = q.transpose(Image.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
    maske = bytes((s + 31) // 32 * 4 * s)
    baslik = struct.pack("<IiiHHIIiiII", 40, s, s * 2, 1, 32, 0, len(pikseller) + len(maske), 0, 0, 0, 0)
    return baslik + pikseller + maske


def simge_tak(yol, im):
    """Dosyadaki simgeleri siler, yerine im'i koyar."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    p, kelime, sayi, uzun = ctypes.c_void_p, wintypes.WORD, wintypes.DWORD, ctypes.c_ssize_t
    ad_islevi = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMODULE, p, p, uzun)
    dil_islevi = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMODULE, p, p, kelime, uzun)
    k.LoadLibraryExW.restype = wintypes.HMODULE
    k.LoadLibraryExW.argtypes = [wintypes.LPCWSTR, wintypes.HANDLE, sayi]
    k.FreeLibrary.argtypes = [wintypes.HMODULE]
    k.EnumResourceNamesW.argtypes = [wintypes.HMODULE, p, ad_islevi, uzun]
    k.EnumResourceLanguagesW.argtypes = [wintypes.HMODULE, p, p, dil_islevi, uzun]
    k.BeginUpdateResourceW.restype = wintypes.HANDLE
    k.BeginUpdateResourceW.argtypes = [wintypes.LPCWSTR, wintypes.BOOL]
    k.UpdateResourceW.argtypes = [wintypes.HANDLE, p, p, kelime, p, sayi]
    k.EndUpdateResourceW.argtypes = [wintypes.HANDLE, wintypes.BOOL]

    eski = []
    modul = k.LoadLibraryExW(yol, None, 2)  # yalnizca veri olarak ac
    for tur in (RT_ICON, RT_GROUP_ICON):
        def ad_bul(_m, _t, ad, _p, tur=tur):
            def dil_bul(_m2, _t2, _a2, dil, _p2):
                eski.append((tur, ad, dil))
                return True
            k.EnumResourceLanguagesW(modul, tur, ad, dil_islevi(dil_bul), 0)
            return True
        k.EnumResourceNamesW(modul, tur, ad_islevi(ad_bul), 0)
    k.FreeLibrary(modul)

    is_ = k.BeginUpdateResourceW(yol, False)
    tamam = bool(is_)
    for tur, ad, dil in eski:
        tamam = tamam and k.UpdateResourceW(is_, tur, ad, dil, None, 0)
    grup = struct.pack("<HHH", 0, 1, len(BOYLAR))
    for i, s in enumerate(BOYLAR, 1):
        v = ikon_verisi(im, s)
        tamam = tamam and k.UpdateResourceW(is_, RT_ICON, i, 0, v, len(v))
        grup += struct.pack("<BBBBHHIH", s % 256, s % 256, 0, 0, 1, 32, len(v), i)
    tamam = tamam and k.UpdateResourceW(is_, RT_GROUP_ICON, 1, 0, grup, len(grup))
    if not (tamam and k.EndUpdateResourceW(is_, False)):
        raise OSError(ctypes.get_last_error(), "simge yazilamadi")


def main():
    kok, surum = sys.base_prefix, sys.version.split()[0]
    ayar, ayar_yolu = f"home = {kok}\ninclude-system-site-packages = true\nversion = {surum}\n", os.path.join(HEDEF, "pyvenv.cfg")
    try:
        with open(ayar_yolu, encoding="utf-8") as f:
            python_ayni = f.read() == ayar
    except OSError:
        python_ayni = False
    iz_yolu = os.path.join(HEDEF, "simgeler.json")
    try:
        with open(iz_yolu, encoding="utf-8") as f:
            izler = json.load(f)
    except (OSError, ValueError):
        izler = {}
    os.makedirs(HEDEF, exist_ok=True)
    if not python_ayni:
        for d in ("python3.dll", f"python{sys.version_info[0]}{sys.version_info[1]}.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
            if os.path.exists(os.path.join(kok, d)):
                shutil.copy2(os.path.join(kok, d), HEDEF)
    for ad, simge in PROGRAMLAR.items():
        yol = os.path.join(HEDEF, ad + ".exe")
        iz = simge_izi(simge)
        if python_ayni and os.path.exists(yol) and izler.get(ad) == iz:
            continue
        gecici = yol + ".yeni"
        shutil.copyfile(os.path.join(kok, "pythonw.exe"), gecici)
        imzayi_sil(gecici)
        simge_tak(gecici, simge_al(simge))
        os.replace(gecici, yol)
        izler[ad] = iz
        with open(iz_yolu, "w", encoding="utf-8") as f:
            json.dump(izler, f, indent=1)
        print("Simgeli program:", ad)
    with open(ayar_yolu, "w", encoding="utf-8") as f:
        f.write(ayar)


if __name__ == "__main__":
    try:
        main()
    except OSError as e:  # ornegin program calisirken dosyasi degistirilemez
        sys.exit(f"Simgeli programlar guncellenemedi: {e}")
