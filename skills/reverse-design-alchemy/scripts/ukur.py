"""Ukur warna, sudut, border, dan bayangan dari satu komponen.

Kotak harus berisi SATU komponen dengan sedikit latar polos di keempat sisi.
Hasil adalah perkiraan. null berarti tidak bisa diukur dengan andal.
"""
import argparse, json
from statistics import median
from umum import buka, potong_persen


def beda(a, b):
    return sum(abs(i - j) for i, j in zip(a, b))


def hexa(c):
    return "#%02X%02X%02X" % tuple(c)


def warna_dominan(img, maks=6):
    kecil = img.copy()
    kecil.thumbnail((300, 300), resample=0)  # nearest: tidak membuat warna baru
    ambil = getattr(kecil, "get_flattened_data", None) or kecil.getdata
    px = list(ambil())
    kelompok = {}
    for c in px:
        kelompok.setdefault(tuple(v >> 3 for v in c), []).append(c)
    hasil = []
    for g in sorted(kelompok.values(), key=len, reverse=True):
        rata = tuple(int(median(c[i] for c in g)) for i in range(3))
        dekat = next((h for h in hasil if beda(h[0], rata) < 18), None)
        if dekat:
            dekat[1] += len(g)
        else:
            hasil.append([rata, len(g)])
    hasil.sort(key=lambda h: -h[1])
    return [{"hex": hexa(c), "persen": round(100 * n / len(px), 1)}
            for c, n in hasil[:maks] if n / len(px) >= 0.005]


def warna_aksen(img, sudah_ada):
    """Warna jenuh berluas kecil (tombol, ikon, coretan) yang tidak masuk daftar warna dominan."""
    kecil = img.copy()
    kecil.thumbnail((800, 800), resample=0)
    ambil = getattr(kecil, "get_flattened_data", None) or kecil.getdata
    px = list(ambil())
    kelompok = {}
    for c in px:
        if max(c) - min(c) >= 80:
            kelompok.setdefault(tuple(v >> 4 for v in c), []).append(c)
    ada = [tuple(int(w["hex"][i:i + 2], 16) for i in (1, 3, 5)) for w in sudah_ada]
    hasil = []
    for g in sorted(kelompok.values(), key=len, reverse=True):
        if len(g) / len(px) < 0.0003 or len(hasil) == 4:
            break
        rata = tuple(int(median(c[i] for c in g)) for i in range(3))
        if all(beda(rata, x) >= 40 for x in ada):
            ada.append(rata)
            hasil.append({"hex": hexa(rata), "persen": round(100 * len(g) / len(px), 2)})
    return hasil


def tepi_pertama(garis, ambang):
    """Posisi tepi: lompatan terbesar di sekitar lompatan tajam pertama."""
    lompat = [beda(garis[i], garis[i - 1]) for i in range(1, len(garis))]
    for i, v in enumerate(lompat):
        if v > ambang:
            # abaikan halo tipis akibat resize atau anti-alias
            jendela = lompat[i:i + 3]
            return float(i + 1 + jendela.index(max(jendela)))
    return None


def ukur_bentuk(img, ambang):
    W, H = img.size
    g = img.load()
    cincin = [g[x, y] for x in range(W) for y in (0, H - 1)]
    cincin += [g[x, y] for y in range(H) for x in (0, W - 1)]
    latar = tuple(int(median(c[i] for c in cincin)) for i in range(3))
    kosong = {"latar_luar": hexa(latar), "ukuran_komponen": None,
              "radius_px": None, "radius_per_tinggi": None, "isi": None,
              "border": None, "bayangan_px": None}

    tengah_x = [W * f // 100 for f in (35, 45, 50, 55, 65)]
    tengah_y = [H * f // 100 for f in (35, 45, 50, 55, 65)]

    def semua(garis_garis):
        return [t for t in (tepi_pertama(l, ambang) for l in garis_garis) if t is not None]

    def cari(garis_garis):
        v = semua(garis_garis)
        return int(median(v)) if len(v) >= 2 else None

    def terluar(garis_garis, kira, jangkau):
        """Tepi paling luar. Nilai yang meleset lebih jauh dari radius terbesar dianggap elemen lain."""
        v = semua(garis_garis)
        if len(v) < 2:
            return kira
        tengah = median(v)
        return int(min(t for t in v if tengah - t <= jangkau))

    kiri = cari([[g[x, y] for x in range(W // 2)] for y in tengah_y])
    kanan = cari([[g[x, y] for x in range(W - 1, W // 2, -1)] for y in tengah_y])
    atas = cari([[g[x, y] for y in range(H // 2)] for x in tengah_x])
    bawah = cari([[g[x, y] for y in range(H - 1, H // 2, -1)] for x in tengah_x])
    if None in (kiri, kanan, atas, bawah):
        return kosong
    # pindai ulang mengikuti letak komponen, supaya sudut membulat tidak menggeser tepi
    lk, tk = W - kanan - kiri, H - bawah - atas
    jangkau = min(lk, tk) / 2 + 2
    baris = [min(H - 1, max(0, atas + tk * f // 10)) for f in (3, 4, 5, 6, 7)]
    kolom = [min(W - 1, max(0, kiri + lk * f // 10)) for f in (3, 4, 5, 6, 7)]
    kiri = terluar([[g[x, y] for x in range(W // 2)] for y in baris], kiri, jangkau)
    kanan = terluar([[g[x, y] for x in range(W - 1, W // 2, -1)] for y in baris], kanan, jangkau)
    atas = terluar([[g[x, y] for y in range(H // 2)] for x in kolom], atas, jangkau)
    bawah = terluar([[g[x, y] for y in range(H - 1, H // 2, -1)] for x in kolom], bawah, jangkau)
    x0, y0, x1, y1 = kiri, atas, W - 1 - kanan, H - 1 - bawah
    lebar, tinggi = x1 - x0 + 1, y1 - y0 + 1
    if lebar < 8 or tinggi < 8:
        return kosong

    isi = warna_dominan(img.crop((x0 + lebar // 5, y0 + tinggi // 5,
                                  x1 - lebar // 5 + 1, y1 - tinggi // 5 + 1)), 1)[0]["hex"]
    isi_rgb = tuple(int(isi[i:i + 2], 16) for i in (1, 3, 5))

    # Border: pita warna di tepi yang berbeda dari isi
    def pita(titik):
        awal = g[titik(0)]
        if beda(awal, isi_rgb) <= ambang:
            return 0, None
        n = 1
        while n < 32 and beda(g[titik(n)], awal) < beda(g[titik(n)], isi_rgb):
            n += 1
        if n >= 32:
            return 0, None
        campuran = beda(latar, awal) + beda(awal, isi_rgb) <= beda(latar, isi_rgb) * 1.1 + 6
        if n == 1 and campuran:  # hanya piksel anti-alias
            return 0, None
        return n, g[titik(n // 2)]  # tengah pita: piksel pertama sering kena anti-alias

    mx, my = x0 + lebar // 2, y0 + tinggi // 2
    sisi = [pita(lambda i: (x0 + i, my)), pita(lambda i: (x1 - i, my)),
            pita(lambda i: (mx, y0 + i)), pita(lambda i: (mx, y1 - i))]
    lebar_sisi = [s[0] for s in sisi]
    keras = None
    if max(lebar_sisi) - min(lebar_sisi) > 2:
        # bayangan keras ke kanan/bawah: sisi itu lebih tebal daripada kiri/atas sebesar offset-nya
        kr, kn, at, bw = lebar_sisi
        dx, dy = kn - kr, bw - at
        dx, dy = (dx if dx > 2 else 0 if dx >= -2 else dx), (dy if dy > 2 else 0 if dy >= -2 else dy)
        if not (dx >= 0 and dy >= 0 and 0 < max(dx, dy) <= 24 and abs(kr - at) <= 2):
            kosong["catatan"] = ("Tebal tepi tidak sama di keempat sisi: mungkin border satu sisi, "
                                 "bayangan ke kiri/atas, atau kotak memuat elemen lain. Ukur manual.")
            return kosong
        keras = {"x": dx, "y": dy, "warna": hexa((sisi[1] if dx else sisi[3])[1])}
        x1, y1 = x1 - dx, y1 - dy
        lebar, tinggi = lebar - dx, tinggi - dy
        tebal = round((kr + at) / 2)
        sisi = [sisi[0], sisi[2]]
    else:
        tebal = int(median(lebar_sisi))
    border = {"tebal_px": tebal, "warna": None}
    if tebal:
        border["warna"] = hexa(next(s[1] for s in sisi if s[1]))

    # Radius: jarak sudut kotak ke busur sepanjang diagonal = r * (1 - 1/akar2)
    tepi_rgb = next((s[1] for s in sisi if s[1]), isi_rgb)
    radius = []
    batas = min(lebar, tinggi) // 2
    pojok = ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1))
    # dengan bayangan keras, hanya pojok kiri atas yang bersih dari bayangan
    for cx, cy, dx, dy in pojok[:1] if keras else pojok:
        luar = g[min(max(cx - dx, 0), W - 1), min(max(cy - dy, 0), H - 1)]
        separuh = max(ambang / 3, beda(tepi_rgb, luar) / 2)
        for d in range(batas):
            if beda(g[cx + dx * d, cy + dy * d], luar) > separuh:
                radius.append(min(d / 0.2929, batas))
                break
    r = round(median(radius)) if len(radius) >= (1 if keras else 3) else None

    # Bayangan lembut: sisa perbedaan dengan latar di luar tepi
    def sebar(titik, maks):
        n = 0
        for i in range(2, maks):
            if beda(g[titik(i)], latar) >= 4:
                n = i
        return n if n > 3 else 0  # 1-3 piksel biasanya halo resize

    bayang = {"atas": 0, "bawah": 0, "kiri": 0, "kanan": 0} if keras else {
              "atas": sebar(lambda i: (mx, y0 - i), y0 + 1),
              "bawah": sebar(lambda i: (mx, y1 + i), H - y1),
              "kiri": sebar(lambda i: (x0 - i, my), x0 + 1),
              "kanan": sebar(lambda i: (x1 + i, my), W - x1)}

    return {"latar_luar": hexa(latar), "ukuran_komponen": [lebar, tinggi],
            "radius_px": r,
            "radius_per_tinggi": round(r / tinggi, 3) if r is not None else None,
            "pil": r is not None and r >= tinggi * 0.45,
            "isi": isi, "border": border, "bayangan_px": bayang, "bayangan_keras": keras}


def ukur(img, ambang=24):
    dominan = warna_dominan(img)
    return {"warna_dominan": dominan, "warna_aksen": warna_aksen(img, dominan),
            "bentuk": ukur_bentuk(img, ambang)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gambar")
    p.add_argument("--persen", help="x,y,lebar,tinggi dalam persen")
    p.add_argument("--ambang", type=int, default=24,
                   help="kepekaan tepi; turunkan (mis. 10) untuk kontras rendah")
    a = p.parse_args()
    print(json.dumps(ukur(potong_persen(buka(a.gambar), a.persen), a.ambang), indent=2))
