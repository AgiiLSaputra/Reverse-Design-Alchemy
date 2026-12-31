"""Potong seluruh referensi jadi bagian yang lebih rinci agar elemen kecil tidak terlewat."""
import argparse
import math
import shutil

from PIL import Image, ImageDraw
from umum import KELUARAN, buka, label_gambar, potong_persen

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("gambar")
p.add_argument("--persen", help="batas desain, x,y,lebar,tinggi dalam persen (buang latar mockup)")
p.add_argument("--sisi", type=int, default=420, help="lebar/tinggi target satu potongan di gambar asli; kecilkan untuk detail lebih halus")
p.add_argument("--maks", type=int, default=64, help="jumlah potongan paling banyak; default lebih tinggi agar bagian kecil tidak terlewat")
p.add_argument("--skala", type=int, default=5, help="pembesaran maksimal tiap potongan")
a = p.parse_args()

img = potong_persen(buka(a.gambar), a.persen)
W, H = img.size


def posisi(panjang, sisi):
    """Titik awal potongan: menutup seluruh panjang dengan tumpang tindih minimal 10%."""
    if panjang <= sisi:
        return [0]
    n = 1 + math.ceil((panjang - sisi) / (sisi * 0.9))
    return [round(i * (panjang - sisi) / (n - 1)) for i in range(n)]


sisi = max(120, a.sisi)
maks = max(1, a.maks)
while True:
    lebar = math.ceil(W / math.ceil(W / sisi) * (1.1 if W > sisi else 1))
    kolom, baris = posisi(W, lebar), posisi(H, lebar)
    if len(kolom) * len(baris) <= maks:
        break
    sisi = int(sisi * 1.12) + 1

folder = KELUARAN / "lembar" / label_gambar(a.gambar)
shutil.rmtree(folder, ignore_errors=True)
folder.mkdir(parents=True)
peta = img.copy()
gambar_peta = ImageDraw.Draw(peta)
nomor = 0
for y in baris:
    for x in kolom:
        nomor += 1
        c = img.crop((x, y, min(W, x + lebar), min(H, y + lebar)))
        skala = max(1, min(a.skala, 1400 / max(c.size)))
        c.resize((round(c.width * skala), round(c.height * skala)), Image.Resampling.LANCZOS).save(folder / f"{nomor:02d}.png")
        x2, y2 = min(W, x + lebar), min(H, y + lebar)
        gambar_peta.rectangle([x, y, x2 - 1, y2 - 1], outline=(255, 0, 255), width=2)
        gambar_peta.rectangle([x + 4, y + 4, x + 36, y + 20], fill=(0, 0, 0))
        gambar_peta.text((x + 8, y + 6), str(nomor), fill=(255, 255, 255))
peta.save(folder / "peta.png")
print(f"{nomor} potongan di {folder} (peta.png menunjukkan letaknya). Buka semua potongan, terutama nomor yang memuat ikon/foto kecil.")
