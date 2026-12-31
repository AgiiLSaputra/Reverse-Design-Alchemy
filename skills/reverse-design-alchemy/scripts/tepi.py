"""Cari batas antar blok warna (gelap/terang) selebar halaman, dan apakah tepinya lurus (kotak) atau berbentuk
(membulat, miring, lengkung, gelombang). Bekerja dari piksel, jadi cara pembuatannya di CSS/SVG bebas."""
import argparse

# 0,1% dan 99,9% = tepi halaman; 6% dan 94% = sedikit ke dalam, di luar isi
KOLOM = (0.001, 0.06, 0.94, 0.999)


def _transisi(abu, x, minimal):
    """[(y, arah)] tempat warna di kolom x berganti. Run pendek (garis, teks) diabaikan."""
    runs = []
    for y, v in enumerate(abu.crop((x, 0, x + 1, abu.height)).tobytes()):
        if runs and runs[-1][0] == (v < 140):
            runs[-1][2] += 1
        else:
            runs.append([v < 140, y, 1])
    panjang = []
    for gelap, y, n in runs:
        if n >= minimal and (not panjang or panjang[-1][0] != gelap):
            panjang.append((gelap, y))
    return [(y, "terang-ke-gelap" if gelap else "gelap-ke-terang") for gelap, y in panjang[1:]]


def cari_tepi(img):
    abu = img.convert("L")
    lebar = abu.width
    minimal, jendela, toleransi = max(8, round(lebar * 0.025)), round(lebar * 0.2), max(3, lebar * 0.005)
    tepi, dalam, dalam2, tepi2 = [_transisi(abu, min(lebar - 1, int(lebar * k)), minimal) for k in KOLOM]
    hasil = []
    for y, arah in dalam:
        geser = []
        for lain in (tepi, dalam2, tepi2):
            dekat = [yy - y for yy, a in lain if a == arah and abs(yy - y) <= jendela]
            if dekat:
                geser.append(min(dekat, key=abs))
        selisih = max((abs(g) for g in geser), default=0)
        hasil.append({"y": y, "arah": arah, "geser_px": selisih, "lurus": selisih <= toleransi})
    return hasil


def potong_tepi(img, y):
    """Potongan selebar halaman di sekitar satu batas, untuk dilihat mata."""
    r = round(img.width * 0.12)
    return img.crop((0, max(0, y - r), img.width, min(img.height, y + r)))


def main():
    from umum import buka, potong_persen, simpan
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gambar")
    p.add_argument("--persen", help="batas halaman di gambar: x,y,lebar,tinggi")
    a = p.parse_args()
    img = potong_persen(buka(a.gambar), a.persen)
    for i, t in enumerate(cari_tepi(img), 1):
        berkas = simpan(potong_tepi(img, t["y"]), f"tepi-{i}")
        bentuk = "lurus" if t["lurus"] else "BERBENTUK"
        print(f"{i}. {t['arah']} di {100 * t['y'] / img.height:.1f}% tinggi: {bentuk} -> {berkas}")


if __name__ == "__main__":
    main()
