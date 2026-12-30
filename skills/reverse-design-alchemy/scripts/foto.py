"""Bedah tiap foto: potongan utuh beserta bingkainya, detail per seperempat, serta angka warna dan tone.

Letak foto ditentukan dengan melihat gambar (bantu dengan potong.py --grid). Script hanya mengukur piksel:
subjek, pose, arah cahaya, bentuk potongan, dan lapisan di atas foto tetap harus dilihat sendiri.
"""
import argparse, json, math, shutil
from PIL import Image, ImageChops, ImageFilter, ImageStat
from umum import KELUARAN, buka, label_gambar, potong_persen
from ukur import warna_dominan

RASIO = {"9:16": 9 / 16, "2:3": 2 / 3, "3:4": 3 / 4, "4:5": 4 / 5, "1:1": 1, "5:4": 5 / 4,
         "4:3": 4 / 3, "3:2": 3 / 2, "16:9": 16 / 9, "21:9": 21 / 9}


def persentil(hist, p):
    batas, n = sum(hist) * p / 100, 0
    for nilai, jumlah in enumerate(hist):
        n += jumlah
        if n >= batas:
            return nilai
    return len(hist) - 1


def keseragaman_rona(img):
    """(1.0 = semua piksel berwarna ronanya sama, bagian piksel yang berwarna)."""
    kecil = img.copy()
    kecil.thumbnail((200, 200), Image.NEAREST)
    hsv = kecil.convert("HSV")
    ambil = getattr(hsv, "get_flattened_data", None) or hsv.getdata
    x = y = bobot = 0.0
    n = berwarna = 0
    for h, s, v in ambil():
        n += 1
        c = s * v / 255
        if c > 15:
            sudut = h / 256 * 2 * math.pi
            x += c * math.cos(sudut)
            y += c * math.sin(sudut)
            bobot += c
            berwarna += 1
    return (math.hypot(x, y) / bobot if bobot else 0.0), berwarna / max(1, n)


def butiran(abu):
    """Noise halus di bagian foto yang paling rata. Diukur pada resolusi asli."""
    w, h = abu.size
    if max(w, h) > 1024:
        abu = abu.crop((max(0, w // 2 - 512), max(0, h // 2 - 512), min(w, w // 2 + 512), min(h, h // 2 + 512)))
    selisih = ImageChops.difference(abu, abu.filter(ImageFilter.MedianFilter(3)))
    blok = sorted(ImageStat.Stat(selisih.crop((x, y, x + 16, y + 16))).mean[0]
                  for y in range(0, selisih.height - 15, 16)
                  for x in range(0, selisih.width - 15, 16))
    return blok[len(blok) // 4] if blok else None


def analisis(img, sisip=8):
    """Angka perlakuan foto. Tepi sebesar `sisip` persen dibuang supaya bingkai tidak ikut terukur."""
    W, H = img.size
    dx, dy = int(W * sisip / 100), int(H * sisip / 100)
    dalam = img.crop((dx, dy, W - dx, H - dy))
    r, g, b = dalam.split()
    kroma = ImageChops.subtract(ImageChops.lighter(ImageChops.lighter(r, g), b),
                                ImageChops.darker(ImageChops.darker(r, g), b))
    hk = kroma.histogram()
    abu = dalam.convert("L")
    hl = abu.histogram()
    tengah, atas = persentil(hk, 50), persentil(hk, 95)
    porsi = sum(hk[40:]) / sum(hk)
    seragam, berwarna = keseragaman_rona(dalam)

    if atas < 14:
        warna = "hitam putih"
    elif tengah < 14:
        warna = ("sebagian besar netral, warna hanya di sebagian kecil" if porsi >= 0.01
                 else "nyaris netral")
    elif seragam >= 0.97 and berwarna >= 0.6:
        warna = "satu rona (tint, sepia, duotone, atau subjeknya memang satu warna)"
    elif tengah >= 70:
        warna = "berwarna jenuh"
    elif tengah < 30:
        warna = "berwarna kalem"
    else:
        warna = "berwarna"

    rata = ImageStat.Stat(abu).mean[0]
    rentang = persentil(hl, 95) - persentil(hl, 5)
    catatan = []
    if persentil(hl, 2) > 45:
        catatan.append("tidak ada hitam pekat (mungkin efek pudar)")
    if persentil(hl, 98) < 205:
        catatan.append("tidak ada putih terang (mungkin diredam)")

    suhu = "netral"
    if atas >= 14:
        selisih = ImageStat.Stat(r).mean[0] - ImageStat.Stat(b).mean[0]
        suhu = "hangat" if selisih > 18 else "dingin" if selisih < -18 else "netral"

    halus = butiran(abu)
    rasio = W / H
    hasil = {
        "ukuran_px": [W, H],
        "rasio": round(rasio, 2),
        "rasio_terdekat": min(RASIO, key=lambda k: abs(math.log(RASIO[k] / rasio))),
        "warna": warna,
        "terang": "gelap" if rata < 85 else "terang" if rata > 170 else "sedang",
        "kontras": "rendah" if rentang < 90 else "tinggi" if rentang > 170 else "sedang",
        "suhu": suhu,
        "butiran": ("tidak terukur" if halus is None
                    else "ada butiran atau tekstur halus" if halus > 1.5 else "halus"),
        "warna_dominan": warna_dominan(dalam, 4),
        "catatan": catatan,
    }
    if max(W, H) < 300:
        hasil["peringatan"] = "foto di gambar ini kecil, detailnya tidak bisa dinilai dengan andal"
    return hasil


def beda_foto(a, b):
    hasil = [f"{k}: referensi '{a[k]}', hasil '{b[k]}'"
             for k in ("warna", "terang", "kontras", "suhu", "butiran") if a[k] != b[k]]
    if abs(a["rasio"] - b["rasio"]) / a["rasio"] > 0.08:
        hasil.append(f"rasio: referensi {a['rasio']}, hasil {b['rasio']}")
    return hasil


def perbesar(img, target):
    skala = min(4, max(1, target / max(img.size)))
    if skala == 1:
        return img
    return img.resize((round(img.width * skala), round(img.height * skala)), Image.LANCZOS)


def simpan_potongan(img, persen, folder):
    x, y, w, h = (float(v) for v in persen.split(","))
    W, H = img.size
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    # utuh + sedikit sekeliling, supaya bingkai, bayangan, dan subjek yang keluar bingkai terlihat
    luas = img.crop((max(0, round((x - w * 0.1) * W / 100)), max(0, round((y - h * 0.1) * H / 100)),
                     min(W, round((x + w * 1.1) * W / 100)), min(H, round((y + h * 1.1) * H / 100))))
    berkas = [folder / "utuh.png"]
    perbesar(luas, 1200).save(berkas[0])
    kotak = potong_persen(img, persen)
    if max(kotak.size) >= 400:
        lw, lh = kotak.width / 2, kotak.height / 2
        for i, (kol, bar) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1)), 1):
            c = kotak.crop((max(0, round(kol * lw - lw * 0.1)), max(0, round(bar * lh - lh * 0.1)),
                            min(kotak.width, round((kol + 1) * lw + lw * 0.1)),
                            min(kotak.height, round((bar + 1) * lh + lh * 0.1))))
            berkas.append(folder / f"detail-{i}.png")
            perbesar(c, 1000).save(berkas[-1])
    return [str(f) for f in berkas]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gambar")
    p.add_argument("--foto", action="append", required=True,
                   help="nama=x,y,lebar,tinggi dalam persen; ulangi untuk tiap foto")
    p.add_argument("--sisip", type=int, default=8, help="persen tepi kotak yang tidak ikut diukur")
    a = p.parse_args()
    img = buka(a.gambar)
    laporan = {}
    for item in a.foto:
        if "=" not in item:
            raise SystemExit("--foto harus berbentuk nama=x,y,lebar,tinggi")
        nama, persen = item.split("=", 1)
        nama = "".join(c if c.isalnum() or c in "-_" else "-" for c in nama)
        kotak = potong_persen(img, persen)
        folder = KELUARAN / "foto" / label_gambar(a.gambar) / nama
        laporan[nama] = {"buka_semua": simpan_potongan(img, persen, folder), **analisis(kotak, a.sisip)}
    print(json.dumps(laporan, indent=2, ensure_ascii=False))
