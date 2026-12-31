"""Ukur ukuran judul, jarak antar elemen, dan padding sebagai persen lebar halaman."""
import argparse, json
from PIL import Image, ImageChops
from umum import buka

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("gambar")
p.add_argument("--halaman", default="0,0,100,100", help="batas halaman, x,y,w,h persen")
p.add_argument("--kotak", action="append", required=True, help="nama=x,y,w,h persen")
p.add_argument("--rapatkan", action="append", default=[],
               help="nama kotak teks yang dipangkas sampai ke tintanya")
p.add_argument("--jarak", action="append", default=[], help="atas:bawah")
p.add_argument("--padding", action="append", default=[], help="luar:dalam")
a = p.parse_args()

img = buka(a.gambar)
W, H = img.size


def piksel(teks):
    x, y, w, h = (float(v) for v in teks.split(","))
    return [round(x * W / 100), round(y * H / 100),
            round((x + w) * W / 100), round((y + h) * H / 100)]


def rapat(k):
    c = img.crop(tuple(k))
    latar = Image.new("RGB", c.size, c.getpixel((0, 0)))
    topeng = ImageChops.difference(c, latar).convert("L").point(lambda v: 255 if v > 30 else 0)
    b = topeng.getbbox()
    return [k[0] + b[0], k[1] + b[1], k[0] + b[2], k[1] + b[3]] if b else k


hal = piksel(a.halaman)
lebar_hal = hal[2] - hal[0]
kotak = {}
for item in a.kotak:
    nama, nilai = item.split("=", 1)
    kotak[nama] = piksel(nilai)
for nama in a.rapatkan:
    kotak[nama] = rapat(kotak[nama])


def persen(px):
    return {"px": px, "persen_lebar_halaman": round(100 * px / lebar_hal, 2)}


hasil = {"lebar_halaman_px": lebar_hal, "elemen": {}, "jarak": {}, "padding": {}}
for n, k in kotak.items():
    hasil["elemen"][n] = {"lebar": persen(k[2] - k[0]), "tinggi": persen(k[3] - k[1])}
for item in a.jarak:
    atas, bawah = item.split(":")
    hasil["jarak"][item] = persen(kotak[bawah][1] - kotak[atas][3])
for item in a.padding:
    luar, dalam = item.split(":")
    o, i = kotak[luar], kotak[dalam]
    hasil["padding"][item] = {"kiri": persen(i[0] - o[0]), "atas": persen(i[1] - o[1])}
print(json.dumps(hasil, indent=2))
