"""Hapus background aset proyek menjadi PNG transparan. File asli tidak pernah ditimpa.

Latar polos dibuang dari tepi (tajam, tanpa model). Latar rumit memakai rembg bila terpasang
(`pip install "rembg[cpu]"`, unduhan model sekali sekitar 170 MB).
"""
import argparse, json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage as ndi

import umum  # noqa: F401  (menolak dijalankan dari folder skill)

KELUARAN = Path(".tema/aset/hasil")


def status_latar(img):
    """'transparan', 'polos' (minimal tiga sisi satu warna), atau 'adegan'. Mengembalikan juga warna tepi."""
    rgba = np.asarray(img.convert("RGBA")).astype(float)
    if (rgba[..., 3] < 16).mean() > 0.002:  # sedikit saja sudah berarti pernah dipotong
        return "transparan", None
    sisi = [rgba[0, :, :3], rgba[-1, :, :3], rgba[:, 0, :3], rgba[:, -1, :3]]
    warna = np.median(np.concatenate(sisi), axis=0)
    # dinilai per sisi: produk berlatar putih sering menyentuh satu sisi, foto adegan tidak seragam di banyak sisi
    seragam = sum((np.sqrt(((s - warna) ** 2).sum(1)) < 22).mean() > 0.85 for s in sisi)
    return ("polos" if seragam >= 3 else "adegan"), warna


def buang_polos(img, warna, toleransi):
    a = np.asarray(img.convert("RGB")).astype(float)
    jarak = np.sqrt(((a - warna) ** 2).sum(2))
    lab, _ = ndi.label(jarak < toleransi)
    tepi = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    latar = np.isin(lab, tepi[tepi > 0])
    alpha = np.where(latar, 0.0, 1.0)
    # haluskan satu lapis piksel di perbatasan dan buang rona latar yang tersisa di sana
    pinggir = ndi.binary_dilation(latar, iterations=1) & ~latar
    alpha[pinggir] = np.clip((jarak[pinggir] - toleransi) / (toleransi * 2), 0.25, 1.0)
    bersih = a.copy()
    al = alpha[pinggir][:, None]
    bersih[pinggir] = np.clip((a[pinggir] - (1 - al) * warna) / al, 0, 255)
    return Image.fromarray(np.dstack([bersih, alpha * 255]).astype(np.uint8), "RGBA")


def buang_model(img, model):
    try:
        from rembg import new_session, remove
    except ImportError:
        return None
    return remove(img.convert("RGBA"), session=new_session(model))


def rapikan(img, sisa=0.02):
    """Potong ruang kosong supaya ukuran tampil di layout sesuai ukuran objeknya."""
    kotak = img.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    if not kotak:
        return img
    p = round(max(img.size) * sisa)
    return img.crop((max(0, kotak[0] - p), max(0, kotak[1] - p),
                     min(img.width, kotak[2] + p), min(img.height, kotak[3] + p)))


def pratinjau(asli, hasil, tujuan):
    L = 420
    kanvas = Image.new("RGB", (L * 4, L), (255, 255, 255))
    d = ImageDraw.Draw(kanvas)
    for y in range(0, L, 20):
        for x in range(L, L * 2, 20):
            d.rectangle([x, y, x + 19, y + 19], fill=(235, 235, 235) if (x // 20 + y // 20) % 2 else (195, 195, 195))
    d.rectangle([L * 2, 0, L * 3, L], fill=(20, 20, 24))
    d.rectangle([L * 3, 0, L * 4, L], fill=(226, 45, 55))
    for i, g in enumerate((asli, hasil, hasil, hasil)):
        k = g.convert("RGBA")
        k.thumbnail((L - 24, L - 24), Image.LANCZOS)
        kanvas.paste(k, (L * i + (L - k.width) // 2, (L - k.height) // 2), k)
    kanvas.save(tujuan)


def periksa_hasil(alpha, catatan):
    catatan["persen_dibuang"] = round(float((alpha < 16).mean()) * 100, 1)
    tepi = np.concatenate([alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]])
    if (tepi > 200).mean() > 0.04:
        catatan["peringatan"].append("objek menempel di tepi file: mungkin terpotong dari foto aslinya")
    kabur = ((alpha > 25) & (alpha < 230)).mean()
    if kabur > 0.3:
        catatan["gagal"] = "hasil berkabut (objek tidak terpisah). Jangan dipakai: coba --model isnet-general-use atau foto lain."
    elif kabur > 0.12:
        catatan["peringatan"].append("banyak piksel setengah tembus: periksa tepi di latar gelap")
    lab, n = ndi.label(alpha > 128)
    if n and sum(1 for v in np.bincount(lab.ravel())[1:] if v > alpha.size * 0.005) > 3:
        catatan["peringatan"].append("hasil terpecah jadi banyak bagian: periksa apakah objek ikut terbuang")
    if not 3 < catatan["persen_dibuang"] < 97:
        catatan["peringatan"].append("hampir tidak ada / hampir semua terbuang: hasil kemungkinan rusak")


def proses(path, metode, toleransi, model, potong):
    asli = ImageOps.exif_transpose(Image.open(path))
    status, warna = status_latar(asli)
    catatan = {"file": str(path), "latar_asal": status, "peringatan": []}
    hasil = None
    if status == "transparan" and metode == "auto":
        # sudah tanpa latar: piksel tidak diubah, hanya salinan yang dirapikan
        hasil, catatan["metode"] = asli.convert("RGBA"), "tidak perlu (sudah transparan)"
        if (np.asarray(hasil)[..., 3] < 16).mean() < 0.03:
            catatan["peringatan"].append("bagian transparannya sangat sedikit: lihat pratinjau; hanya kalau jelas masih "
                                         "berlatar, ulangi dengan --metode model")
    elif metode == "polos" or (metode == "auto" and status == "polos"):
        if warna is None:
            piksel = np.asarray(asli.convert("RGB"))
            warna = np.median(np.concatenate([piksel[0], piksel[-1], piksel[:, 0], piksel[:, -1]]), axis=0)
        hasil, catatan["metode"] = buang_polos(asli, warna, toleransi), "buang latar polos"
        buang = (np.asarray(hasil)[..., 3] < 16).mean()
        if metode == "auto" and not 0.03 < buang < 0.97:  # bocor ke objek, atau tidak ada yang terbuang
            hasil = None
    if hasil is None:
        hasil = buang_model(asli, model)
        catatan["metode"] = f"model {model}"
        if hasil is None:
            catatan["gagal"] = ("latar rumit dan rembg belum terpasang. Jalankan: pip install \"rembg[cpu]\" "
                                "lalu ulangi. Jangan memakai foto berlatar di slot LEPAS sebagai gantinya.")
            return catatan

    if not catatan["metode"].startswith("tidak perlu"):
        # bagian yang sudah transparan di file asli tetap transparan
        lama = np.asarray(asli.convert("RGBA"))[..., 3]
        hasil = hasil.convert("RGBA")
        hasil.putalpha(Image.fromarray(np.minimum(np.asarray(hasil)[..., 3], lama)))
        periksa_hasil(np.asarray(hasil)[..., 3], catatan)

    if potong:
        hasil = rapikan(hasil)
    KELUARAN.mkdir(parents=True, exist_ok=True)
    nama = f"{Path(path).stem}-tanpa-latar"
    tujuan = KELUARAN / f"{nama}.png"
    if tujuan.resolve() == Path(path).resolve():
        raise SystemExit("Tujuan sama dengan sumber")
    hasil.save(tujuan)
    pratinjau(asli, hasil, KELUARAN / f"{nama}-cek.png")
    catatan.update(hasil=str(tujuan), lihat=str(KELUARAN / f"{nama}-cek.png"), ukuran=list(hasil.size))
    return catatan


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("aset", nargs="+")
    p.add_argument("--metode", choices=["auto", "polos", "model"], default="auto")
    p.add_argument("--toleransi", type=int, default=24, help="jarak warna yang masih dianggap latar polos")
    p.add_argument("--model", default="u2net", help="model rembg; isnet-general-use sering lebih rapi untuk produk")
    p.add_argument("--tanpa-rapikan", action="store_true", help="jangan potong ruang kosong di sekeliling objek")
    a = p.parse_args()
    print(json.dumps([proses(f, a.metode, a.toleransi, a.model, not a.tanpa_rapikan) for f in a.aset],
                     indent=2, ensure_ascii=False))
    print("Buka setiap file *-cek.png (asli, kotak-kotak, gelap, warna) sebelum hasilnya dipakai.")


if __name__ == "__main__":
    main()
