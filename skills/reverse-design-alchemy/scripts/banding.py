"""Taruh komponen referensi dan hasil bersebelahan tanpa mengecilkan, buat juga detail per bagian."""
import argparse, json, math
from PIL import Image, ImageDraw
from umum import KELUARAN, buka, potong_persen, simpan
from ukur import ukur
from foto import analisis, beda_foto

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--ref", required=True)
p.add_argument("--ref-persen")
p.add_argument("--hasil", required=True)
p.add_argument("--hasil-persen")
p.add_argument("--nama", default="komponen")
p.add_argument("--ambang", type=int, default=24)
p.add_argument("--foto", action="store_true", help="kedua kotak berisi foto: bandingkan juga perlakuannya")
a = p.parse_args()

ref = potong_persen(buka(a.ref), a.ref_persen)
hasil = potong_persen(buka(a.hasil), a.hasil_persen)


def susun(x, y):
    """Gambar melebar ditumpuk atas-bawah, lainnya berdampingan. Yang kecil diperbesar, tidak ada yang dikecilkan."""
    tumpuk = x.width > x.height * 1.2
    sisi = "width" if tumpuk else "height"
    target = max(getattr(x, sisi), getattr(y, sisi))

    def samakan(img):
        s = min(4, target / getattr(img, sisi))
        if s == 1:
            return img
        return img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)

    x, y = samakan(x), samakan(y)
    if tumpuk:
        ukuran = (max(x.width, y.width), x.height + y.height + 48)
        letak, label = [(0, 24), (0, x.height + 48)], [(6, 6), (6, x.height + 30)]
    else:
        ukuran = (x.width + y.width + 24, max(x.height, y.height) + 24)
        letak, label = [(0, 24), (x.width + 24, 24)], [(6, 6), (x.width + 30, 6)]
    kanvas = Image.new("RGB", ukuran, (255, 0, 255))
    d = ImageDraw.Draw(kanvas)
    for img, di, tulis, teks in zip((x, y), letak, label, ("REFERENSI", "HASIL")):
        kanvas.paste(img, di)
        d.text(tulis, teks, fill=(255, 255, 255))
    return kanvas


def bagian(img, kol, bar, k, b):
    lw, lh = img.width / k, img.height / b
    return img.crop((max(0, round(kol * lw - lw * 0.05)), max(0, round(bar * lh - lh * 0.05)),
                     min(img.width, round((kol + 1) * lw + lw * 0.05)),
                     min(img.height, round((bar + 1) * lh + lh * 0.05))))


print(simpan(susun(ref, hasil), f"banding-{a.nama}"))
for lama in KELUARAN.glob(f"banding-{a.nama}-detail-*.png"):
    lama.unlink()
k, b = min(3, math.ceil(ref.width / 600)), min(3, math.ceil(ref.height / 600))
if k * b > 1:
    for bar in range(b):
        for kol in range(k):
            pasang = susun(bagian(ref, kol, bar, k, b), bagian(hasil, kol, bar, k, b))
            print(simpan(pasang, f"banding-{a.nama}-detail-{bar * k + kol + 1}"))

laporan = {"referensi": ukur(ref, a.ambang), "hasil": ukur(hasil, a.ambang)}
if a.foto:
    fr, fh = analisis(ref), analisis(hasil)
    laporan["foto"] = {"referensi": fr, "hasil": fh, "beda": beda_foto(fr, fh)}
print(json.dumps(laporan, indent=2, ensure_ascii=False))
