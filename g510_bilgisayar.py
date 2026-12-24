# -*- coding: utf-8 -*-
"""Logitech G510 LCD icin "Bilgisayar" uygulamasi: islemci, ekran karti, RAM, disk, fan.

1. tus: dort sutun               2. tus: uc kadran
3. tus: canli grafik ve fan      4. tus: kadranlar ve fan
Ek program gerekmez: degerler Windows'tan, ekran karti sicakligi ve fani AMD surucusunden, islemci
sicakligi Logitech yazilimiyla gelen LgCoreTemp surucusunden okunur.
Ustte gorunecek ad yerel bilgisayar.json dosyasindan alinir (istege bagli, UTF-8): {"ad": "ADIM"}

  pythonw g510_bilgisayar.py            calistirir
  python g510_bilgisayar.py --degerler  okunan degerleri yazar
"""
import ctypes
import json
import os
import platform
import random
import shutil
import sys
import threading
import time
from ctypes import wintypes
from datetime import datetime

from bilgisayar_cizim import SAYFALAR, fan_adimi
from g510_ekran import DLL_PATH, FONT, H, W
from hava_panorama import TR, buyult

AYAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bilgisayar.json")
KARE_SN = 0.1
OKUMA_SN = 0.5
GECMIS = 110  # grafikte gorunen en fazla deger


class Bellek(ctypes.Structure):
    _fields_ = [("boy", wintypes.DWORD), ("yuk", wintypes.DWORD)] + [(f"x{i}", ctypes.c_ulonglong) for i in range(7)]


class Islemci:
    """Iki okuma arasinda islemcinin yuzde kac calistigi."""

    def __init__(self):
        self.bos, self.toplam = self._sayac()

    @staticmethod
    def _sayac():
        z = [wintypes.FILETIME() for _ in range(3)]  # bos, cekirdek (bos dahil), kullanici
        ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in z))
        bos, cekirdek, kullanici = ((x.dwHighDateTime << 32) | x.dwLowDateTime for x in z)
        return bos, cekirdek + kullanici

    def oku(self):
        bos, toplam = self._sayac()
        fark = toplam - self.toplam
        yuzde = 100 * (1 - (bos - self.bos) / fark) if fark else 0
        self.bos, self.toplam = bos, toplam
        return max(0, min(100, yuzde))


class AmdKart:
    """AMD surucusundeki ADL kitapligi; yalnizca okur. Kart AMD degilse degerler None kalir."""

    def __init__(self):
        self.adl = None
        try:
            adl = ctypes.WinDLL("atiadlxx.dll")
        except OSError:
            return
        i, p, ip = ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)
        self._bellek = []

        def ayir(n):
            self._bellek.append(ctypes.create_string_buffer(max(n, 16)))
            return ctypes.addressof(self._bellek[-1])

        self._ayir = ctypes.WINFUNCTYPE(p, i)(ayir)  # kitaplik cagirabildigi surece yasamali
        self.ctx, sayi, etkin = p(), i(), i()
        adl.ADL2_Main_Control_Create.argtypes = [type(self._ayir), i, ctypes.POINTER(p)]
        adl.ADL2_Adapter_NumberOfAdapters_Get.argtypes = [p, ip]
        adl.ADL2_Adapter_Active_Get.argtypes = [p, i, ip]
        adl.ADL2_OverdriveN_Temperature_Get.argtypes = [p, i, i, p]
        adl.ADL2_OverdriveN_PerformanceStatus_Get.argtypes = [p, i, p]
        adl.ADL2_OverdriveN_FanControl_Get.argtypes = [p, i, p]
        if adl.ADL2_Main_Control_Create(self._ayir, 1, ctypes.byref(self.ctx)):
            return
        adl.ADL2_Adapter_NumberOfAdapters_Get(self.ctx, ctypes.byref(sayi))
        for n in range(sayi.value):
            if adl.ADL2_Adapter_Active_Get(self.ctx, n, ctypes.byref(etkin)) == 0 and etkin.value:
                self.adl, self.no = adl, n
                break

    def _al(self, islev, sira, *ek):
        if not self.adl:
            return None
        tampon = (ctypes.c_int * 256)()  # yapilardan bol bol buyuk
        if getattr(self.adl, islev)(self.ctx, self.no, *ek, ctypes.addressof(tampon)):
            return None
        return tampon[sira]

    def yuk(self, sure):
        """sure boyunca ortalama calisma yuzdesi. Surucu yalnizca o ani (0 ya da 100) soyler; bu yuzden
        ekran yenilemesine denk gelmeyen duzensiz araliklarla cok kez okunup ortalamasi alinir."""
        son, okunan = time.monotonic() + sure, []
        while time.monotonic() < son:
            time.sleep(random.uniform(0.01, 0.04))
            x = self._al("ADL2_OverdriveN_PerformanceStatus_Get", 6)
            if x is None:
                time.sleep(max(0, son - time.monotonic()))
                return None
            okunan.append(max(0, min(100, x)))
        return sum(okunan) / len(okunan) if okunan else None

    def isi_fan(self):
        isi = self._al("ADL2_OverdriveN_Temperature_Get", 0, 1)
        return None if isi is None else round(isi / 1000), self._al("ADL2_OverdriveN_FanControl_Get", 3)


class IslemciIsisi:
    """Intel islemcinin sicakligi; Logitech Gaming Software'in kendi surucusunden (LgCoreTemp) okunur.

    Surucuye yalnizca asagidaki iki kayit ve yalnizca 0. cekirdek sorulur: olmayan bir cekirdek
    numarasi Windows'u cokertebilir. Surucu ya da Intel islemci yoksa deger None kalir.
    """

    KAYIT_OKU = 0xC3502084
    UST_SINIR, PAKET = 0x1A2, 0x1B1

    def __init__(self):
        self.tutamac, self.tj, self.son, self.tekrar = None, 0, [], 0
        self.k = k = ctypes.WinDLL("kernel32")
        k.CreateFileW.restype = wintypes.HANDLE
        k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                  wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        k.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                      wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]

    def _ac(self):
        if "GenuineIntel" not in platform.processor() or time.monotonic() < self.tekrar:
            return False
        self.tekrar = time.monotonic() + 30  # surucu gec acilirsa yeniden dener
        t = self.k.CreateFileW(r"\\.\lgHwAccess", 0x80000000, 3, None, 3, 0, None)
        if t in (None, ctypes.c_void_p(-1).value):
            return False
        self.tutamac = t
        self.tj = ((self._kayit(self.UST_SINIR) or 0) >> 16) & 0xFF
        return True

    def _kayit(self, no):
        soru, cevap, n = (ctypes.c_uint32 * 2)(0, no), ctypes.c_uint64(0), wintypes.DWORD(0)
        tamam = self.k.DeviceIoControl(self.tutamac, self.KAYIT_OKU, soru, 8, ctypes.byref(cevap), 8, ctypes.byref(n), None)
        return cevap.value if tamam and n.value == 8 else None

    def oku(self):
        """Son iki saniyenin ortalamasi (derece)."""
        if self.tutamac is None and not self._ac():
            return None
        x = self._kayit(self.PAKET)
        if x is None or not x >> 31 & 1 or not 80 <= self.tj <= 115:
            return None
        self.son = (self.son + [self.tj - (x >> 16 & 0x7F)])[-4:]
        return round(sum(self.son) / len(self.son))


def ram_yuzde():
    b = Bellek()
    b.boy = ctypes.sizeof(b)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(b))
    return b.yuk


def ad_oku():
    try:
        with open(AYAR, encoding="utf-8-sig") as f:
            ad = buyult(str(json.load(f).get("ad", "")))
    except (OSError, ValueError, AttributeError):
        return ""
    return "".join(c for c in ad if TR.get(c, (c,))[0] in FONT)[:16]


class Okuyucu(threading.Thread):
    """Degerleri arka planda okur; cizim hic beklemez."""

    def __init__(self):
        super().__init__(daemon=True)
        self.v = dict(cpu=0, gpu=None, ram=ram_yuzde(), isi=None, isi_cpu=None, fan=None, disk=None, bos=None)
        self.g = dict(cpu=[], gpu=[], ram=[])

    def run(self):
        islemci, isi, kart, disk_zamani, son_gpu = Islemci(), IslemciIsisi(), AmdKart(), 0, [None]
        while True:
            yuk = kart.yuk(OKUMA_SN)  # bu kadar bekler
            v = dict(self.v)
            v["cpu"], v["isi_cpu"], v["ram"] = islemci.oku(), isi.oku(), ram_yuzde()
            son_gpu = [x for x in (son_gpu[-1], yuk) if x is not None] or [None]
            v["gpu"] = None if yuk is None else sum(son_gpu) / len(son_gpu)  # son bir saniye
            v["isi"], v["fan"] = kart.isi_fan()
            if time.monotonic() >= disk_zamani:
                disk_zamani = time.monotonic() + 60
                try:
                    c = shutil.disk_usage("C:\\")
                    v["disk"], v["bos"] = 100 * c.used / c.total, round(c.free / 2**30)
                except OSError:
                    v["disk"] = v["bos"] = None
            self.g = {k: (self.g[k] + [v[k] or 0])[-GECMIS:] for k in self.g}
            self.v = v


def yaklas(eski, yeni):
    """Ibre ziplamasin: gosterilen deger gercege yumusakca yaklasir."""
    return yeni if eski is None or yeni is None else eski + (yeni - eski) * 0.2


def main():
    okuyucu = Okuyucu()
    okuyucu.start()
    if "--degerler" in sys.argv:
        for _ in range(5):
            time.sleep(1)
            print({k: x if x is None else round(x) for k, x in okuyucu.v.items()})
        return

    lcd = ctypes.WinDLL(DLL_PATH)
    lcd.LogiLcdInit.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
    lcd.LogiLcdInit.restype = ctypes.c_bool
    lcd.LogiLcdMonoSetBackground.argtypes = [ctypes.c_ubyte * (W * H)]
    lcd.LogiLcdMonoSetBackground.restype = ctypes.c_bool
    lcd.LogiLcdIsButtonPressed.argtypes = [ctypes.c_int]
    lcd.LogiLcdIsButtonPressed.restype = ctypes.c_bool
    while not lcd.LogiLcdInit("Bilgisayar", 1):
        time.sleep(10)

    ad, sayfa, kare, aci, onceki = ad_oku(), 0, 0, 0.0, [False] * 4
    goster, sonraki = {}, time.monotonic()
    try:
        while True:
            tuslar = [lcd.LogiLcdIsButtonPressed(1 << i) for i in range(4)]
            for i in range(4):
                if tuslar[i] and not onceki[i]:
                    sayfa = i
            onceki = tuslar
            v, simdi = okuyucu.v, datetime.now()
            goster = {k: yaklas(goster.get(k), v[k]) for k in ("cpu", "gpu", "ram")}
            aci += fan_adimi(v["fan"])  # devir artinca hizlanir, dusunce yavaslar
            im = SAYFALAR[sayfa]({**v, **goster, "fan_aci": aci, "ad": ad, "tarih": f"{simdi:%d.%m.%Y}",
                                  "saat": f"{simdi:%H:%M}"}, okuyucu.g, kare * KARE_SN)
            tampon = (ctypes.c_ubyte * (W * H)).from_buffer_copy(im.convert("L").tobytes())
            lcd.LogiLcdMonoSetBackground(tampon)
            lcd.LogiLcdUpdate()
            kare += 1
            sonraki = max(sonraki + KARE_SN, time.monotonic())
            time.sleep(max(0.001, sonraki - time.monotonic()))
    finally:
        lcd.LogiLcdShutdown()


if __name__ == "__main__":
    main()
