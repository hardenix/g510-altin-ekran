# -*- coding: utf-8 -*-
"""fotolar/ klasorundeki ilk iki fotografi "Fotograflar" adli ayri bir LCD
uygulamasinda yan yana gosterir.

  pythonw g510_foto.py
Ekranin solundaki uygulama dugmesiyle fiyatlar ve fotograflar arasinda gecilir.
"""
import ctypes
import time

from g510_ekran import DLL_PATH, H, W, ciz_foto


def main():
    lcd = ctypes.WinDLL(DLL_PATH)
    lcd.LogiLcdInit.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
    lcd.LogiLcdInit.restype = ctypes.c_bool
    lcd.LogiLcdMonoSetBackground.argtypes = [ctypes.c_ubyte * (W * H)]
    lcd.LogiLcdMonoSetBackground.restype = ctypes.c_bool
    while not lcd.LogiLcdInit("Fotograflar", 1):
        time.sleep(10)
    tampon = (ctypes.c_ubyte * (W * H)).from_buffer_copy(ciz_foto().p)
    try:
        while True:
            lcd.LogiLcdMonoSetBackground(tampon)
            lcd.LogiLcdUpdate()
            time.sleep(0.5)
    finally:
        lcd.LogiLcdShutdown()


if __name__ == "__main__":
    main()
