# -*- coding: utf-8 -*-
"""fotolar/ klasorundeki bir fotografi ayri bir LCD uygulamasi olarak gosterir.

  pythonw g510_foto.py 1   -> "Fotograf 1" (klasordeki ilk fotograf)
  pythonw g510_foto.py 2   -> "Fotograf 2"
Ekranin solundaki uygulama dugmesiyle fiyatlar ve fotograflar arasinda gecilir.
"""
import ctypes
import sys
import time

from g510_ekran import DLL_PATH, H, W, ciz_foto


def main():
    no = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    lcd = ctypes.WinDLL(DLL_PATH)
    lcd.LogiLcdInit.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
    lcd.LogiLcdInit.restype = ctypes.c_bool
    lcd.LogiLcdMonoSetBackground.argtypes = [ctypes.c_ubyte * (W * H)]
    lcd.LogiLcdMonoSetBackground.restype = ctypes.c_bool
    while not lcd.LogiLcdInit(f"Fotograf {no}", 1):
        time.sleep(10)
    tampon = (ctypes.c_ubyte * (W * H)).from_buffer_copy(ciz_foto(no - 1).p)
    try:
        while True:
            lcd.LogiLcdMonoSetBackground(tampon)
            lcd.LogiLcdUpdate()
            time.sleep(0.5)
    finally:
        lcd.LogiLcdShutdown()


if __name__ == "__main__":
    main()
