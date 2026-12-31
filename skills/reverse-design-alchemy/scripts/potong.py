"""Potong dan perbesar komponen, atau buat grid bantu koordinat."""
import argparse
from PIL import Image, ImageDraw
from umum import buka, potong_persen, simpan

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("gambar")
p.add_argument("--persen", help="x,y,lebar,tinggi dalam persen")
p.add_argument("--skala", type=int, default=3)
p.add_argument("--nama", default="potongan")
p.add_argument("--grid", action="store_true", help="garis bantu tiap 10 persen")
a = p.parse_args()

img = buka(a.gambar)
if a.grid:
    d = ImageDraw.Draw(img)
    W, H = img.size
    for i in range(1, 10):
        x, y = W * i // 10, H * i // 10
        d.line([(x, 0), (x, H)], fill=(255, 0, 255), width=1)
        d.line([(0, y), (W, y)], fill=(255, 0, 255), width=1)
        for pos in ((x + 2, 2), (2, y + 2)):
            d.rectangle([pos, (pos[0] + 16, pos[1] + 11)], fill=(0, 0, 0))
            d.text(pos, str(i * 10), fill=(255, 255, 255))
    print(simpan(img, "grid"))
else:
    c = potong_persen(img, a.persen)
    skala = max(1, min(a.skala, 2000 // max(c.size) or 1))
    c = c.resize((c.width * skala, c.height * skala), Image.LANCZOS)
    print(simpan(c, a.nama))
