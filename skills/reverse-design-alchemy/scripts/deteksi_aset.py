"""Cari semua gambar di referensi, termasuk yang kecil (ikon, foto mini, thumbnail), lalu perbesar satu per satu.

Script hanya MENEMUKAN calon gambar. Berlatar atau tidaknya diputuskan dengan melihat lembarnya
(references/aset.md), karena angka tidak bisa membedakan bentuk siluet dari bingkai.
"""
import argparse, json, shutil

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from umum import KELUARAN, buka, label_gambar, potong_persen

LEBAR_KERJA = (820, 1500)  # dua skala: gambar besar, dan thumbnail kecil pada screenshot lebar


def cari(img):
    W, H = img.size
    a = np.asarray(img).astype(float)
    g = np.zeros((H, W))
    for c in range(3):
        halus = ndi.gaussian_filter(a[..., c], 0.6)
        g = np.maximum(g, np.hypot(ndi.sobel(halus, 0), ndi.sobel(halus, 1)))
    calon = []

    # 1. daerah bertekstur: foto, ilustrasi, ikon berwarna banyak
    panjang = int(W * 0.12)
    for ambang, tutup in ((60, 1), (60, 3), (140, 2)):
        m = g > ambang
        for bentuk in (np.ones((1, panjang)), np.ones((panjang, 1))):  # buang garis tepi section dan card
            m = m & ~ndi.binary_opening(m, structure=bentuk)
        m = ndi.binary_closing(m, structure=np.ones((3, 3)), iterations=tutup)
        m = ndi.binary_opening(ndi.binary_fill_holes(m), structure=np.ones((2, 2)))
        lab, _ = ndi.label(m, structure=np.ones((3, 3)))
        for sl in ndi.find_objects(lab):
            y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
            w, h = x1 - x0, y1 - y0
            if w < 14 or h < 14 or w > W * 0.6 or h > H * 0.3:
                continue
            px = a[sl].reshape(-1, 3)
            q = (px // 32).astype(int)
            _, jumlah = np.unique(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2], return_counts=True)
            ragam = int((jumlah > max(2, 0.004 * len(px))).sum())
            sebar = float(np.sqrt(max(np.sort(np.linalg.eigvalsh(np.cov((px - px.mean(0)).T)))[::-1][1], 0)))
            rasio = w / h
            kaya = ragam >= 18 and sebar >= 11
            ringkas = 0.6 <= rasio <= 1.7 and w <= W * 0.3
            if not (kaya or ringkas) or (rasio > 2.2 and (ragam < 22 or sebar < 20)):
                continue
            calon.append((x0, y0, x1, y1))

    # 2. ikon datar kecil: gumpalan warna yang beda dari latar sekitarnya
    separuh = np.asarray(img.resize((W // 2, H // 2)))
    for jendela in (21, 45):  # ikon dan thumbnail, lalu foto bulat berukuran sedang
        latar = np.stack([ndi.median_filter(separuh[..., c], size=jendela) for c in range(3)], -1)
        latar = np.asarray(Image.fromarray(latar).resize((W, H))).astype(float)
        m = np.sqrt(((a - latar) ** 2).sum(2)) > 60
        m = ndi.binary_opening(ndi.binary_fill_holes(ndi.binary_closing(m)), structure=np.ones((3, 3)))
        lab, _ = ndi.label(m)
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
            w, h = x1 - x0, y1 - y0
            if (13 <= w <= 820 * 0.18 and 13 <= h <= 820 * 0.18 and 0.65 <= w / h <= 1.55
                    and (lab[sl] == i).mean() >= 0.55):
                calon.append((x0, y0, x1, y1))
    return calon


def saring(calon):
    """Buang kotak ganda dari beberapa lintasan dan skala, lalu urutkan dari atas."""
    def tindih(p, q):
        x = max(0, min(p[2], q[2]) - max(p[0], q[0]))
        y = max(0, min(p[3], q[3]) - max(p[1], q[1]))
        sama = x * y
        luas = (p[2] - p[0]) * (p[3] - p[1]) + (q[2] - q[0]) * (q[3] - q[1]) - sama
        kecil = min((p[2] - p[0]) * (p[3] - p[1]), (q[2] - q[0]) * (q[3] - q[1]))
        besar = luas + sama - kecil
        # satu kotak nyaris di dalam kotak lain dan ukurannya berdekatan: gambar yang sama
        return 1 if sama > 0.9 * kecil and kecil > 0.4 * besar else sama / luas

    simpan = []
    for k in sorted(calon, key=lambda k: (k[2] - k[0]) * (k[3] - k[1])):
        if not any(tindih(k, s) > 0.5 for s in simpan):
            simpan.append(k)
    return sorted(simpan, key=lambda k: (int(k[1] / k[4]), k[0]))


def lembar(asli, kotak, folder, per_lembar=20):
    sel_w, sel_h, kolom = 340, 280, 4
    for awal in range(0, len(kotak), per_lembar):
        bagian = kotak[awal:awal + per_lembar]
        kanvas = Image.new("RGB", (sel_w * kolom, sel_h * ((len(bagian) + kolom - 1) // kolom)), (90, 90, 90))
        d = ImageDraw.Draw(kanvas)
        for i, (x0, y0, x1, y1) in enumerate(bagian):
            # beri sekeliling supaya terlihat apakah gambar menyatu dengan permukaan atau punya bingkai
            px, py = max(6, (x1 - x0) * 0.25), max(6, (y1 - y0) * 0.25)
            c = asli.crop((max(0, int(x0 - px)), max(0, int(y0 - py)),
                           min(asli.width, int(x1 + px)), min(asli.height, int(y1 + py))))
            s = min(8, (sel_w - 12) / c.width, (sel_h - 30) / c.height)
            c = c.resize((max(1, round(c.width * s)), max(1, round(c.height * s))), Image.LANCZOS)
            x, y = (i % kolom) * sel_w, (i // kolom) * sel_h
            kanvas.paste(c, (x + (sel_w - c.width) // 2, y + 24 + (sel_h - 30 - c.height) // 2))
            d.text((x + 8, y + 6), f"#{awal + i + 1}", fill=(255, 255, 0))
        tujuan = folder / f"lembar-{awal // per_lembar + 1:02d}.png"
        kanvas.save(tujuan)
        print(tujuan)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gambar")
    p.add_argument("--persen", help="batas desain x,y,lebar,tinggi dalam persen (buang latar mockup)")
    a = p.parse_args()

    utuh = buka(a.gambar)
    area = potong_persen(utuh, a.persen)
    geser = [float(v) for v in a.persen.split(",")[:2]] if a.persen else [0, 0]
    gx, gy = geser[0] * utuh.width / 100, geser[1] * utuh.height / 100
    baris = 40 * area.width / 820  # tinggi satu "baris" untuk mengurutkan nomor
    calon = []
    for lebar in LEBAR_KERJA:
        if lebar > LEBAR_KERJA[0] and area.width < lebar * 0.8:
            continue  # referensi kecil: skala besar hanya menambah serpihan
        s = lebar / area.width
        kerja = area.resize((lebar, max(1, round(area.height * s))), Image.LANCZOS)
        calon += [(x0 / s, y0 / s, x1 / s, y1 / s) for x0, y0, x1, y1 in cari(kerja)]
    kotak = [(k[0] + gx, k[1] + gy, k[2] + gx, k[3] + gy) for k in saring([c + (baris,) for c in calon])]

    folder = KELUARAN / "deteksi" / label_gambar(a.gambar)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    data = [{"id": i, "kotak": ",".join(f"{v:.2f}" for v in (
        x0 / utuh.width * 100, y0 / utuh.height * 100,
        (x1 - x0) / utuh.width * 100, (y1 - y0) / utuh.height * 100))}
        for i, (x0, y0, x1, y1) in enumerate(kotak, 1)]
    (folder / "kandidat.json").write_text(json.dumps(data, indent=1), encoding="utf-8")

    besar = max(1, round(1600 / utuh.width))
    peta = utuh.resize((utuh.width * besar, utuh.height * besar), Image.LANCZOS)
    d = ImageDraw.Draw(peta)
    for i, (x0, y0, x1, y1) in enumerate(kotak, 1):
        d.rectangle([x0 * besar, y0 * besar, x1 * besar, y1 * besar], outline=(0, 0, 255), width=2)
        d.rectangle([x0 * besar, y0 * besar, x0 * besar + 22, y0 * besar + 13], fill=(0, 0, 0))
        d.text((x0 * besar + 3, y0 * besar + 1), str(i), fill=(255, 255, 0))
    peta.save(folder / "peta.png")
    lembar(utuh, kotak, folder)
    print(f"{len(data)} calon gambar di {folder}. Buka peta.png dan SEMUA lembar. Tiap nomor masuk ke "
          f"'slot_aset' atau 'bukan_aset' di bedah.json. Gambar yang terlihat tetapi tidak bernomor, tambahkan sendiri.")


if __name__ == "__main__":
    main()
