# -*- coding: utf-8 -*-
"""GitHub Actions'ta calisir: Dunya Katilim fiyatlarini ceker ve
veri/YYYY-MM-DD.json dosyasina ekler (tarih Istanbul saatine gore)."""
import json
import os
import time
from datetime import datetime, timedelta, timezone

from g510_ekran import banka_fiyatlari, sayi

ISTANBUL = timezone(timedelta(hours=3))


def main():
    fiyatlar = banka_fiyatlari()
    simdi = datetime.now(ISTANBUL)
    yol = os.path.join("veri", simdi.strftime("%Y-%m-%d") + ".json")
    os.makedirs("veri", exist_ok=True)
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except FileNotFoundError:
        veri = {"tarih": simdi.strftime("%Y-%m-%d"), "noktalar": {}}
    ts = int(time.time())
    for kod, (alis, satis, _) in fiyatlar.items():
        veri["noktalar"].setdefault(kod, []).append([ts, sayi(satis)])
        if kod in ("XAU", "USD"):  # takip sayfalarinin SAT sutunu icin
            veri["noktalar"].setdefault(kod + "_ALIS", []).append([ts, sayi(alis)])
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, separators=(",", ":"))
    print(simdi.strftime("%H:%M"), {k: v[1] for k, v in fiyatlar.items()})


if __name__ == "__main__":
    main()
