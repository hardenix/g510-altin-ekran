# -*- coding: utf-8 -*-
"""Logitech G510 LCD icin animasyonlu "Hava Durumu" uygulamasi (veri: open-meteo.com).

1. tus: sehir manzarasi, yeniden basinca siradaki (tarla, leblebi, kopru, kuslar, at arabasi, yel degirmeni)
2. tus: manzaralar 16 saniyede bir kendiliginden degisir, yeniden basinca 5 gun
3. tus: sade, buyuk sicaklik      4. tus: gunesin yolu
Sehir yerel hava.json dosyasindan okunur (UTF-8):
  {"sehir": "Ankara", "enlem": 39.92, "boylam": 32.85}

  pythonw g510_hava.py              -> klavye ekraninda calisir
  python  g510_hava.py --onizleme   -> onizleme_hava*.gif uretir
Gereken: Pillow
"""
import ctypes
import json
import os
import sys
import threading
import time
import urllib.request
from datetime import datetime

from PIL import Image

from g510_ekran import DLL_PATH, H, W
from hava_cizim import KALIN, YAZI, durum, kucuk, mini_ikon, tuval
from hava_panorama import SAHNELER, ciz_panorama
from hava_sayfalar import ciz_sade, ciz_yol

AYAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hava.json")
YENILEME_SN = 900
TEKRAR_SN = 120  # hata olursa
KARE_SN = 0.1
DEGISIM_KARE = 160  # otomatik geciste bir manzaranin suresi: 16 sn (traktorun bir turu, seritlerin iki turu)
API = ("https://api.open-meteo.com/v1/forecast?latitude={enlem}&longitude={boylam}"
       "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,is_day"
       "&hourly=temperature_2m,precipitation_probability"
       "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset"
       "&timezone=auto&forecast_days=5")
GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def hava_al(ayar):
    url = API.format(enlem=ayar["enlem"], boylam=ayar["boylam"])
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r)


def ciz_gunler(h, t, hata=None):
    im, d = tuval()
    g = h["daily"]
    for i in range(5):
        x0, orta = i * 32, i * 32 + 15
        ad = "Bugün" if i == 0 else GUNLER[datetime.fromisoformat(g["time"][i]).weekday()]
        if i == 0:
            d.rectangle((0, 0, 30, 9), fill=1)
        d.text((orta - int(YAZI.getlength(ad)) // 2, -2), ad, font=YAZI, fill=0 if i == 0 else 1)
        im.paste(mini_ikon(durum(g["weather_code"][i])[0], t + i * 0.7), (orta - 13, 11))
        kucuk(d, orta, 32, f"{round(g['temperature_2m_max'][i])}/{round(g['temperature_2m_min'][i])}*", hiza="orta")
        # yagis ihtimali cubugu, sayfa acilinca dolar
        p = (g["precipitation_probability_max"][i] or 0) / 100
        d.rectangle((x0 + 3, 39, x0 + 27, 42), outline=1)
        dolu = round(23 * p * min(1, t / 0.8))
        if dolu:
            d.rectangle((x0 + 4, 40, x0 + 3 + dolu, 41), fill=1)
        if i:
            for y in range(0, H, 2):
                d.point((x0 - 1, y), 1)
    if hata:
        kucuk(d, W - 1, 0, "!", hiza="sag")
    return im


def ciz_mesaj(mesaj):
    im, d = tuval()
    d.text((2, 4), "Hava Durumu", font=KALIN, fill=1)
    d.text((2, 20), mesaj, font=YAZI, fill=1)
    return im


def ciz(sayfa, ayar, h, hata, t, sahne=0):
    if h is None:
        return ciz_mesaj(hata or "Veri alınıyor...")
    if sayfa == 1:
        return ciz_gunler(h, t, hata)
    if sayfa == 2:
        return ciz_sade(ayar["sehir"], h, t, hata)
    if sayfa == 3:
        return ciz_yol(ayar["sehir"], h, t, hata)
    return ciz_panorama(ayar["sehir"], h, t, hata, SAHNELER[sahne])


def tusa_bas(i, sayfa, sahne, oto):
    """i. tusa basilinca yeni (sayfa, sahne, oto). oto: manzaralar kendiliginden degisiyor."""
    if i == 0:  # otomatik gecisteyken o anki manzarada kalir, degilse siradakine gecer
        return 0, sahne if oto or sayfa != 0 else (sahne + 1) % len(SAHNELER), False
    if i == 1 and not oto:
        return 0, (sahne + 1) % len(SAHNELER), True
    return i, sahne, False


def main():
    ayar = None
    try:
        with open(AYAR, encoding="utf-8") as f:
            ayar = json.load(f)
    except (OSError, ValueError):
        pass
    if "--onizleme" in sys.argv:
        h = hava_al(ayar)
        for i, (sayfa, sahne) in enumerate([(0, n) for n in range(len(SAHNELER))] + [(1, 0), (2, 0), (3, 0)]):
            kareler = [ciz(sayfa, ayar, h, None, n * KARE_SN, sahne) for n in range(80)]
            buyuk = [k.convert("L").resize((W * 4, H * 4), Image.NEAREST) for k in kareler]
            buyuk[0].save(f"onizleme_hava{i + 1}.gif", save_all=True, append_images=buyuk[1:], duration=100, loop=0)
        print("onizlemeler yazildi")
        return

    lcd = ctypes.WinDLL(DLL_PATH)
    lcd.LogiLcdInit.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
    lcd.LogiLcdInit.restype = ctypes.c_bool
    lcd.LogiLcdMonoSetBackground.argtypes = [ctypes.c_ubyte * (W * H)]
    lcd.LogiLcdMonoSetBackground.restype = ctypes.c_bool
    lcd.LogiLcdIsButtonPressed.argtypes = [ctypes.c_int]
    lcd.LogiLcdIsButtonPressed.restype = ctypes.c_bool
    while not lcd.LogiLcdInit("Hava Durumu", 1):
        time.sleep(10)

    veri = {"h": None, "hata": None}

    def guncelle():  # ayri is parcacigi: ag beklerken animasyon durmasin
        while True:
            try:
                veri["h"], veri["hata"] = hava_al(ayar), None
                time.sleep(YENILEME_SN)
            except Exception:
                veri["hata"] = "Bağlantı hatası"
                time.sleep(TEKRAR_SN)

    if ayar is None:
        veri["hata"] = "hava.json okunamadı"
    else:
        threading.Thread(target=guncelle, daemon=True).start()

    sayfa, sahne, oto, kare, onceki, sonraki = 0, 0, False, 0, [False] * 4, time.monotonic()
    try:
        while True:
            tuslar = [lcd.LogiLcdIsButtonPressed(1 << i) for i in range(4)]
            for i in range(4):
                if tuslar[i] and not onceki[i]:
                    (sayfa, sahne, oto), kare = tusa_bas(i, sayfa, sahne, oto), 0
            onceki = tuslar
            if oto and kare and kare % DEGISIM_KARE == 0:
                sahne = (sahne + 1) % len(SAHNELER)
            im = ciz(sayfa, ayar, veri["h"], veri["hata"], kare * KARE_SN, sahne)
            tampon = (ctypes.c_ubyte * (W * H)).from_buffer_copy(im.convert("L").tobytes())
            lcd.LogiLcdMonoSetBackground(tampon)
            lcd.LogiLcdUpdate()
            # sahne saati kare sayisiyla ilerler: kucuk gecikmeler yaziyi ziplatmaz
            kare += 1
            sonraki = max(sonraki + KARE_SN, time.monotonic())
            time.sleep(max(0.001, sonraki - time.monotonic()))
    finally:
        lcd.LogiLcdShutdown()



if __name__ == "__main__":
    main()
