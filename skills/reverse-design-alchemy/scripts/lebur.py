"""Card yang melebur ke latar, dan latar bercahaya/bergradasi: diukur, bukan ditebak.
Tidak terikat pada satu gaya: latar gelap atau terang, cahaya di posisi mana pun, card memudar ke arah mana pun.

  lebur.py cahaya referensi/a.jpg [--persen x,y,w,h] [--abaikan x,y,w,h ...]  -> .tema/lebur/cahaya.css
  lebur.py kartu referensi/a.jpg --kartu nama=x,y,w,h [...]   -> .tema/lebur/kartu.css (warna tembus yang memudar)
  lebur.py cek http://localhost:5173                          -> periksa card dan garis potong di hasil
  lebur.py cek screenshot.png                                 -> cari garis potong cahaya di sebuah screenshot
Kotak --kartu dalam persen halaman, pas di tepi card (bukan diberi ruang). Urutan bebas: kartu
mengukur ulang latar supaya card tidak ikut terbaca sebagai cahaya. --abaikan menutup foto atau blok lain yang bukan latar.
"""
import argparse, base64, hashlib, io, json, re, sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, optimize, sparse
from scipy.sparse.linalg import spsolve

from umum import buka, potong_persen  # menolak dijalankan dari folder skill

FOLDER = Path(".tema/lebur")
LUM = np.array([0.299, 0.587, 0.114])
N = 9      # baris dan kolom sampel per card
BIN = 8    # titik warna sepanjang gradasi card
LEBAR = 200  # lebar kerja pengukuran latar


def sidik(gambar):
    """Ciri isi file: kalau referensi diganti dengan nama sama, ukuran lama tidak boleh terpakai."""
    return hashlib.md5(Path(gambar).read_bytes()).hexdigest()[:12]


def muat(gambar, persen=None):
    return np.asarray(potong_persen(buka(gambar), persen), float)


def hexa(c):
    return "#%02x%02x%02x" % tuple(int(round(float(v))) for v in np.clip(c, 0, 255))


def rgba(c, a):
    return "rgba({}, {}, {}, {:.3g})".format(*(int(round(float(v))) for v in np.clip(c, 0, 255)), round(float(a), 3))


# ---------------------------------------------------------------- card melebur

def tepi_latar(arr, kotak, jarak, n=25):
    """Warna latar tepat di luar keempat sisi card. Sisi yang di luar gambar dipinjam dari seberangnya."""
    x0, y0, x1, y1 = kotak
    H, W = arr.shape[:2]
    t = np.linspace(0, 1, n)
    garis = {"atas": (x0 + t * (x1 - x0), np.full(n, y0 - jarak)), "bawah": (x0 + t * (x1 - x0), np.full(n, y1 + jarak)),
             "kiri": (np.full(n, x0 - jarak), y0 + t * (y1 - y0)), "kanan": (np.full(n, x1 + jarak), y0 + t * (y1 - y0))}
    sisi = {}
    for nama, (xs, ys) in garis.items():
        tetap = ys[0] if nama in ("atas", "bawah") else xs[0]
        if not 2 <= tetap < (H if nama in ("atas", "bawah") else W) - 2:
            continue
        xs, ys = np.clip(np.round(xs), 2, W - 3).astype(int), np.clip(np.round(ys), 2, H - 3).astype(int)
        c = np.array([np.median(arr[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3), axis=0) for x, y in zip(xs, ys)])
        sisi[nama] = ndimage.median_filter(c, size=(7, 1), mode="nearest")  # buang ikon atau teks yang tersenggol
    if not sisi:
        raise SystemExit("Card menempel di semua tepi gambar: latar di sekitarnya tidak bisa diambil")
    for a, b in (("atas", "bawah"), ("kiri", "kanan")):
        if a in sisi or b in sisi:
            sisi.setdefault(a, sisi.get(b))
            sisi.setdefault(b, sisi.get(a))
    return sisi


def latar_di_bawah(sisi, u, v):
    """Latar yang tertutup card, disambung dari tepinya (tambalan Coons: tepat untuk gradasi lurus)."""
    ambil = lambda c, p: np.array([np.interp(p, np.linspace(0, 1, len(c)), c[:, i]) for i in range(3)])
    bagian = []
    if "atas" in sisi:
        bagian.append((1 - v) * ambil(sisi["atas"], u) + v * ambil(sisi["bawah"], u))
    if "kiri" in sisi:
        bagian.append((1 - u) * ambil(sisi["kiri"], v) + u * ambil(sisi["kanan"], v))
    if len(bagian) == 1:
        return bagian[0]
    T, B, L, R = (sisi[n] for n in ("atas", "bawah", "kiri", "kanan"))
    sudut = ((1 - u) * (1 - v) * (T[0] + L[0]) + u * (1 - v) * (T[-1] + R[0])
             + (1 - u) * v * (B[0] + L[-1]) + u * v * (B[-1] + R[-1])) / 2
    return bagian[0] + bagian[1] - sudut


def sampel_card(arr, kotak):
    """Untuk tiap sel N x N: warna permukaan (teks dibuang), latar di bawahnya, dan letak selnya (0-1)."""
    x0, y0, x1, y1 = kotak
    w, h = x1 - x0, y1 - y0
    if w < 2 * N or h < 2 * N:
        raise SystemExit("Card terlalu kecil untuk diukur")
    sisi = tepi_latar(arr, kotak, max(3, round(arr.shape[1] * 0.006)))
    gelap = np.median(arr[int(y0):int(y1), int(x0):int(x1)] @ LUM) < 140
    isi, bawah, uv = np.zeros((N, N, 3)), np.zeros((N, N, 3)), np.zeros((N, N, 2))
    tepi_u = np.linspace(x0 + 0.03 * w, x1 - 0.03 * w, N + 1)
    tepi_v = np.linspace(y0 + 0.03 * h, y1 - 0.03 * h, N + 1)
    for j in range(N):
        for i in range(N):
            a, b, c, d = int(tepi_v[j]), int(tepi_v[j + 1]), int(tepi_u[i]), int(tepi_u[i + 1])
            petak = arr[a:max(b, a + 1), c:max(d, c + 1)].reshape(-1, 3)
            L = petak @ LUM
            pilih = L <= np.percentile(L, 40) if gelap else L >= np.percentile(L, 60)
            isi[j, i] = np.median(petak[pilih], axis=0)
            u, v = ((tepi_u[i] + tepi_u[i + 1]) / 2 - x0) / w, ((tepi_v[j] + tepi_v[j + 1]) / 2 - y0) / h
            uv[j, i] = u, v
            bawah[j, i] = latar_di_bawah(sisi, u, v)
    return isi, bawah, uv


def warna_tembus(isi, bawah):
    """Warna paling jauh di garis latar -> permukaan, supaya alfanya sekecil mungkin dan latar apa pun tetap tembus."""
    beda = (isi - bawah).reshape(-1, 3)
    kuat = np.argsort(np.linalg.norm(beda, axis=1))[-8:]
    d, b = beda[kuat].mean(axis=0), bawah.reshape(-1, 3)[kuat].mean(axis=0)
    batas = [(255 - bb) / v if v > 0 else -bb / v for bb, v in zip(b, d) if abs(v) > 0.5]
    k = max(1.0, min(batas + [20.0]))
    return np.clip(b + k * d, 0, 255)


def alfa(isi, bawah, tembus):
    arah = tembus - bawah
    return np.clip(((isi - bawah) * arah).sum(axis=-1) / np.maximum((arah ** 2).sum(axis=-1), 1), 0, 1)


def letak(uv, w, h, bentuk, sudut=180, pusat=(0.5, 0.5)):
    """Posisi 0-1 tiap sel sepanjang gradasi, sama dengan cara CSS menghitungnya."""
    u, v = uv[..., 0], uv[..., 1]
    if bentuk == "radial":
        cx, cy = pusat
        jauh = np.hypot(max(cx, 1 - cx) * w, max(cy, 1 - cy) * h)
        return np.hypot((u - cx) * w, (v - cy) * h) / jauh
    s, c = np.sin(np.radians(sudut)), np.cos(np.radians(sudut))
    return ((u - 0.5) * w * s - (v - 0.5) * h * c) / (abs(w * s) + abs(h * c)) + 0.5


def ringkas(t, nilai):
    """Median per bin sepanjang gradasi (tahan ikon atau teks)."""
    t, nilai = t.reshape(-1), nilai.reshape(len(t.reshape(-1)), -1)
    tepi = np.linspace(t.min(), t.max() + 1e-6, BIN + 1)
    pos, val = [], []
    for a, b in zip(tepi[:-1], tepi[1:]):
        m = (t >= a) & (t < b)
        if m.any():
            pos.append(float(np.median(t[m])))
            val.append(np.median(nilai[m], axis=0))
    return np.array(pos), np.array(val)


def cari_bentuk(a, uv, w, h):
    """Arah pudar: lurus dengan sudut apa pun, atau radial dari sudut/tepi/tengah."""
    def sisa(t):
        pos, val = ringkas(t, a)
        return float(np.abs(a - np.interp(t, pos, val[:, 0])).mean())
    halus = ndimage.median_filter(a, 3, mode="nearest")
    X = np.c_[np.ones(N * N), uv[..., 0].ravel() * w, uv[..., 1].ravel() * h]
    _, gx, gy = np.linalg.lstsq(X, halus.ravel(), rcond=None)[0]
    sudut = 180.0
    if np.hypot(gx * w, gy * h) > 0.02:
        sudut = float(np.degrees(np.arctan2(-gx, gy)) % 360)  # dari sisi kuat ke sisi pudar
        if abs(sudut - round(sudut / 90) * 90) <= 8:
            sudut = round(sudut / 90) * 90.0 % 360
    lurus = sisa(letak(uv, w, h, "linear", sudut))
    radial = min((sisa(letak(uv, w, h, "radial", pusat=(cx, cy))), cx, cy) for cx in (0, 0.5, 1) for cy in (0, 0.5, 1))
    if lurus > 0.012 and radial[0] < 0.6 * lurus:
        return {"bentuk": "radial", "sudut": 0, "pusat": [radial[1], radial[2]]}
    return {"bentuk": "linear", "sudut": round(sudut, 1), "pusat": [0.5, 0.5]}


def profil(arr, kotak, acuan=None):
    isi, bawah, uv = sampel_card(arr, kotak)
    w, h = kotak[2] - kotak[0], kotak[3] - kotak[1]
    tembus = warna_tembus(isi, bawah)
    a = alfa(isi, bawah, tembus)
    geo = {k: acuan[k] for k in ("bentuk", "sudut", "pusat")} if acuan else cari_bentuk(a, uv, w, h)
    t = letak(uv, w, h, **geo)
    pos, av = ringkas(t, a)
    av = av[:, 0]
    beda = ringkas(t, np.abs(isi - bawah).max(axis=2))[1][:, 0]
    warna = [[round(float(v)) for v in tembus]] * len(pos)
    meleset = float(np.median(np.abs(bawah + np.interp(t, pos, av)[..., None] * (tembus - bawah) - isi).max(axis=2)))
    if meleset > 4:  # rona berubah sepanjang card: satu warna tidak cukup, ukur per titik
        d, b = ringkas(t, isi - bawah)[1], ringkas(t, bawah)[1]
        besar = np.linalg.norm(d, axis=1)
        i = int(besar.argmax())
        perlu = lambda d_, b_: max([v / (255 - bb) if v > 0 else -v / bb for bb, v in zip(b_, d_)
                                    if abs(v) > 0.5 and 0 < (255 - bb if v > 0 else bb)] + [0.0])
        puncak = min(1.0, perlu(d[i], b[i]))
        av = np.array([min(1.0, max(puncak * n / max(besar[i], 1e-6), perlu(dd, bb))) for n, dd, bb in zip(besar, d, b)])
        warna = [[round(float(v)) for v in np.clip(bb + dd / max(al, 1e-3), 0, 255)] for dd, bb, al in zip(d, b, av)]
        ct = np.stack([np.interp(t, pos, np.array(warna, float)[:, k]) for k in range(3)], axis=-1)
        meleset = float(np.median(np.abs(bawah + np.interp(t, pos, av)[..., None] * (ct - bawah) - isi).max(axis=2)))
    padat = bool((np.percentile(isi, 95, axis=(0, 1)) - np.percentile(isi, 5, axis=(0, 1))).max() < 4
                 and beda.min() > 8)  # warna permukaannya tetap walau latar di bawahnya berubah
    return {"padat": padat, "tembus": [round(float(v)) for v in tembus], **geo, "posisi": [round(float(p), 3) for p in pos],
            "alfa": [round(float(v), 3) for v in av], "warna": warna, "meleset": round(meleset, 1),
            "awal": float(av[:2].mean()), "akhir": float(av[-2:].mean()),
            "beda_awal": float(beda[:2].mean()), "beda_akhir": float(beda[-2:].mean())}


def css_card(nama, p):
    a, t, c = p["alfa"], p["posisi"], p["warna"]
    def ujung(i, j, ke):
        beda_t = t[i] - t[j]
        miring = (a[i] - a[j]) / beda_t if abs(beda_t) > 1e-6 else 0.0
        return max(0.0, min(1.0, a[i] + miring * (ke - t[i])))
    awal, akhir = ujung(0, 1, 0), ujung(-1, -2, 1)
    kuat = max(p["awal"], p["akhir"])
    if p["akhir"] < 0.35 * kuat:
        akhir = 0.0  # benar-benar menyatu dengan latar apa pun
    if p["awal"] < 0.35 * kuat:
        awal = 0.0
    titik = [(c[0], awal, 0)] + [(w, v, round(x * 100, 1)) for w, v, x in zip(c, a, t)] + [(c[-1], akhir, 100)]
    isi = ", ".join(f"{rgba(w, v)} {pos}%" for w, v, pos in titik)
    if p["bentuk"] == "radial":
        cx, cy = p["pusat"]
        gambar = f"radial-gradient(circle farthest-corner at {cx * 100:g}% {cy * 100:g}%, {isi})"
    else:
        gambar = f"linear-gradient({p['sudut']:g}deg, {isi})"
    return f'[data-lebur="{nama}"] {{ background-color: transparent; background-image: {gambar}; border: 0; box-shadow: none; }}'


def jenis_card(p):
    kuat, lemah = max(p["awal"], p["akhir"]), min(p["awal"], p["akhir"])
    if lemah < 0.35 * kuat:
        return "MELEBUR (memudar sampai sama dengan latar)"
    return "memudar sebagian" if lemah < 0.75 * kuat else "rata (tidak memudar)"


def kartu(args):
    asal = buka(args.gambar).size
    potongan = potong_persen(buka(args.gambar), args.persen)
    geser = (0, 0)
    if args.persen:
        x, y, *_ = (float(v) for v in args.persen.split(","))
        geser = (max(0, round(x * asal[0] / 100)), max(0, round(y * asal[1] / 100)))
    arr = np.asarray(potongan, float)
    H, W = arr.shape[:2]
    FOLDER.mkdir(parents=True, exist_ok=True)
    berkas = FOLDER / "kartu.json"
    semua = json.loads(berkas.read_text(encoding="utf-8")) if berkas.exists() else {}
    nama_file, ciri = Path(args.gambar).name, sidik(args.gambar)
    basi = lambda p: p.get("sumber") == nama_file and p.get("sidik") != ciri  # gambarnya sudah diganti
    semua = {n: p for n, p in semua.items() if "bentuk" in p and not basi(p)}  # hasil versi lama diukur ulang
    for k in args.kartu:
        try:
            nama, angka = k.split("=")
            x, y, w, h = (float(v) for v in angka.split(","))
        except ValueError:
            raise SystemExit("--kartu harus nama=x,y,lebar,tinggi (persen)")
        kotak = (x * W / 100, y * H / 100, (x + w) * W / 100, (y + h) * H / 100)
        p = profil(arr, kotak)
        kotak_px = [kotak[0] + geser[0], kotak[1] + geser[1], kotak[2] + geser[0], kotak[3] + geser[1]]
        tutup = FOLDER / "tutup.json"  # semua card yang pernah diukur: bukan latar
        daftar = json.loads(tutup.read_text(encoding="utf-8")) if tutup.exists() else {}
        daftar = {n: v for n, v in daftar.items() if not basi(v)}
        daftar[nama] = {"sumber": nama_file, "sidik": ciri, "kotak_px": kotak_px}
        tutup.write_text(json.dumps(daftar, indent=1), encoding="utf-8")
        if p["padat"]:
            semua.pop(nama, None)
            warna = hexa(np.median(sampel_card(arr, kotak)[0].reshape(-1, 3), axis=0))
            print(f"{nama}: PADAT (warnanya rata dan tidak memudar), bukan card melebur. Pakai warna biasa "
                  f"{warna} dan tulis \"material\": \"padat\" di bedah.json")
            continue
        semua[nama] = p
        p["sumber"], p["sidik"] = nama_file, ciri
        im = Image.fromarray(arr.astype(np.uint8)).crop(tuple(int(v) for v in kotak))
        im.resize((im.width * 3, im.height * 3), Image.LANCZOS).save(FOLDER / f"{nama}.png")
        arah = f"radial dari {p['pusat']}" if p["bentuk"] == "radial" else f"sudut {p['sudut']:g} derajat"
        print(f"{nama}: {jenis_card(p)}, {arah}, warna tembus {hexa(p['tembus'])}, "
              f"alfa {p['awal']:.2f} -> {p['akhir']:.2f}, beda dengan latar {p['beda_awal']:.0f} -> {p['beda_akhir']:.0f}. "
              f"Buka {FOLDER / (nama + '.png')}: isinya harus satu card pas di tepinya")
        if p["meleset"] > 10:
            print(f"  RUMIT: {nama} punya pola, foto, atau bentuk warna yang tidak bisa ditiru satu gradasi. "
                  "Tulis CSS-nya sendiri dan bandingkan dengan mata")
    berkas.write_text(json.dumps(semua, indent=1), encoding="utf-8")
    (FOLDER / "kartu.css").write_text("\n".join(css_card(n, p) for n, p in semua.items()) + "\n", encoding="utf-8")
    print(f'Salin {FOLDER / "kartu.css"}, lalu beri tiap card data-lebur="<nama>". Sudut membulat ditulis sendiri.')
    sinar = FOLDER / "cahaya.json"
    lama = json.loads(sinar.read_text(encoding="utf-8")).get("argumen") if sinar.exists() else None
    if lama and Path(lama["gambar"]).name == nama_file and Path(lama["gambar"]).exists() and sidik(lama["gambar"]) == ciri:
        print("Latar diukur ulang supaya card ini tidak terbaca sebagai cahaya (salin lagi cahaya.css):")
        cahaya(argparse.Namespace(**lama))


# ---------------------------------------------------------------- cahaya dan gradasi latar

def topeng_latar(arr, tutup):
    """Piksel yang benar-benar latar: tenang dan tersambung ke tepi kiri/kanan halaman."""
    def tenang(a):  # lengkungan kecil: gradasi securam apa pun lolos, tepi benda dan teks tidak
        return np.abs(a - ndimage.uniform_filter(a, (3, 3, 1))).max(axis=2) < 2.2
    halus, berbutir = tenang(arr), False
    if halus.mean() < 0.25:  # latar berbutir atau bertekstur: ratakan dulu
        arr = ndimage.gaussian_filter(arr, (2, 2, 0))
        halus, berbutir = tenang(arr), True
    halus &= ~tutup
    label, _ = ndimage.label(halus)
    pinggir = np.setdiff1d(np.r_[label[:, :3].ravel(), label[:, -3:].ravel()], [0])
    topeng = ndimage.binary_erosion(np.isin(label, pinggir), border_value=1)
    if topeng.mean() < 0.05:
        topeng = halus if halus.any() else ~tutup
    return arr, topeng, berbutir


def isi_lubang(arr, kenal):
    """Sambung latar di bawah teks, foto, dan card (interpolasi harmonik)."""
    H, W = kenal.shape
    bolong = ~kenal
    n = int(bolong.sum())
    if not n:
        return arr.copy()
    nomor = -np.ones((H, W), int)
    nomor[bolong] = np.arange(n)
    ys, xs = np.nonzero(bolong)
    diag, b = np.zeros(n), np.zeros((n, 3))
    baris, kolom = [np.arange(n)], [np.arange(n)]
    nilai = []
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        y, x = ys + dy, xs + dx
        ada = (y >= 0) & (y < H) & (x >= 0) & (x < W)
        diag += ada
        i, y, x = np.arange(n)[ada], y[ada], x[ada]
        j = nomor[y, x]
        baris.append(i[j >= 0]); kolom.append(j[j >= 0]); nilai.append(-np.ones((j >= 0).sum()))
        np.add.at(b, i[j < 0], arr[y[j < 0], x[j < 0]])
    A = sparse.csc_matrix((np.r_[diag + 1e-9, np.concatenate(nilai)], (np.concatenate(baris), np.concatenate(kolom))), (n, n))
    keluar = arr.copy()
    keluar[bolong] = np.asarray(spsolve(A, b)).reshape(n, 3)
    return keluar


def batas_blok(arr, H):
    """Baris tempat warna di KEDUA tepi halaman meloncat: blok warna yang disengaja, bukan cahaya."""
    loncat = np.ones(H, bool)
    for tepi in (arr[:, :4], arr[:, -4:]):
        k = np.median(tepi, axis=1)
        d = np.zeros(H)
        d[2:-2] = np.abs(k[4:] - k[:-4]).max(axis=1)
        loncat &= d > 14
    label, n = ndimage.label(ndimage.binary_closing(loncat, np.ones(5)))
    return [int(round(np.mean(np.nonzero(label == i)[0]))) for i in range(1, n + 1)]


def model_bercak(q, X, Y, turunan=False):
    """dasar, lalu tiap bercak ditimpa di atasnya (persis cara CSS menumpuk radial-gradient)."""
    dasar, B = q[:3], q[3:].reshape(-1, 7)
    g = [np.exp(-(((X - cx) / sx) ** 2 + ((Y - cy) / sy) ** 2))[:, None] for cx, cy, sx, sy, *_ in B]
    keluar = [np.zeros((len(X), 3)) + dasar]
    for gi, p in zip(g, B):
        keluar.append(keluar[-1] * (1 - gi) + p[4:] * gi)
    if not turunan:
        return keluar[-1]
    J = np.zeros((len(X), 3, len(q)))
    sisa = np.ones((len(X), 1))
    for i in range(len(B) - 1, -1, -1):
        cx, cy, sx, sy = B[i, :4]
        k = 3 + 7 * i
        pengaruh = (B[i, 4:] - keluar[i]) * sisa * g[i]
        for m, dg in enumerate((2 * (X - cx) / sx ** 2, 2 * (Y - cy) / sy ** 2,
                                2 * (X - cx) ** 2 / sx ** 3, 2 * (Y - cy) ** 2 / sy ** 3)):
            J[:, :, k + m] = pengaruh * dg[:, None]
        for ch in range(3):
            J[:, ch, k + 4 + ch] = (g[i] * sisa)[:, 0]
        sisa = sisa * (1 - g[i])
    for ch in range(3):
        J[:, ch, ch] = sisa[:, 0]
    return J


def cocok_bercak(medan, topeng):
    H, W = topeng.shape
    acak = np.random.default_rng(0)
    def ambil(m, n):
        yy, xx = np.nonzero(m)
        pilih = acak.choice(len(yy), min(n, len(yy)), replace=False)
        return yy[pilih], xx[pilih]
    # latar asli berbobot penuh; bagian sambungan (bawah teks/foto) ikut sedikit supaya tidak dikarang cahaya di sana
    (y1, x1), (y2, x2) = ambil(topeng, 3000), ambil(~topeng, 900)
    yy, xx = np.r_[y1, y2], np.r_[x1, x2]
    bobot = np.r_[np.ones(len(y1)), np.full(len(y2), 0.3)][:, None]
    X, Y, isi = (xx + 0.5) / W, (yy + 0.5) / W, medan[yy, xx]  # satuan: lebar halaman
    GY, GX = np.mgrid[0:H, 0:W]
    GX, GY = (GX.ravel() + 0.5) / W, (GY.ravel() + 0.5) / W
    q = np.median(isi, axis=0)
    for _ in range(12):
        sisa = ndimage.uniform_filter(np.abs(medan - model_bercak(q, GX, GY).reshape(H, W, 3)).max(axis=2), 9)
        if np.percentile(sisa[topeng], 99) <= 4:
            break
        y, x = np.unravel_index(sisa.argmax(), sisa.shape)
        q = np.r_[q, (x + 0.5) / W, (y + 0.5) / W, 0.25, 0.25, medan[y, x]]
        n = (len(q) - 3) // 7
        lo = np.r_[[0] * 3, [-0.3, -0.3, 0.06, 0.06, 0, 0, 0] * n]
        hi = np.r_[[255] * 3, [1.3, H / W + 0.3, 1.6, 1.6, 255, 255, 255] * n]
        q = optimize.least_squares(lambda p: ((model_bercak(p, X, Y) - isi) * bobot).ravel(), np.clip(q, lo, hi),
                                   jac=lambda p: (model_bercak(p, X, Y, True) * bobot[:, :, None]).reshape(-1, len(p)),
                                   bounds=(lo, hi), loss="soft_l1", f_scale=4, max_nfev=60).x
    return q, model_bercak(q, GX, GY).reshape(H, W, 3)


def cocok_lurus(medan, topeng):
    H, W = topeng.shape
    yy, xx = np.nonzero(topeng)
    isi = medan[yy, xx]
    terbaik = None
    for sudut in range(0, 180, 3):
        s, c = np.sin(np.radians(sudut)), np.cos(np.radians(sudut))
        L = abs(W * s) + abs(H * c)
        t = ((xx + 0.5 - W / 2) * s - (yy + 0.5 - H / 2) * c) / L + 0.5
        X = np.c_[1 - t, t]
        warna = np.linalg.lstsq(X, isi, rcond=None)[0]
        e = np.abs(X @ warna - isi).mean()
        if terbaik is None or e < terbaik[0]:
            terbaik = (e, sudut, np.clip(warna, 0, 255), s, c, L)
    _, sudut, warna, s, c, L = terbaik
    GY, GX = np.mgrid[0:H, 0:W]
    t = np.clip(((GX + 0.5 - W / 2) * s - (GY + 0.5 - H / 2) * c) / L + 0.5, 0, 1)[..., None]
    return sudut, warna, warna[0] * (1 - t) + warna[1] * t


def ukur_latar(arr, topeng):
    """Pilih cara paling sederhana yang masih tepat: polos, gradasi lurus, bercak cahaya, atau gambar lunak."""
    medan = ndimage.median_filter(isi_lubang(arr, topeng), (5, 5, 1))
    H, W = topeng.shape
    dasar = np.median(medan[topeng], axis=0)
    rentang = float((np.percentile(medan[topeng], 99, axis=0) - np.percentile(medan[topeng], 1, axis=0)).max())
    galat = lambda t: np.abs(t - medan).max(axis=2)[topeng]
    hasil = {"dasar": hexa(dasar), "rentang": round(rentang), "cahaya": []}
    if np.percentile(np.abs(medan - dasar).max(axis=2)[topeng], 99) <= 4:
        tiruan = np.zeros_like(medan) + dasar
        hasil["cara"] = "polos"
        return hasil, medan, tiruan, [], galat(tiruan)
    sudut, warna, tiruan = cocok_lurus(medan, topeng)
    if np.percentile(galat(tiruan), 95) <= 5:
        hasil.update(cara="lurus", cahaya=[{"sudut": sudut, "dari": hexa(warna[0]), "ke": hexa(warna[1])}])
        lapis = [f"linear-gradient({sudut}deg, {hexa(warna[0])}, {hexa(warna[1])})"]
        return hasil, medan, tiruan, lapis, galat(tiruan)
    q, tiruan = cocok_bercak(medan, topeng)
    e = galat(tiruan)
    if np.percentile(e, 95) <= 6:
        hasil.update(cara="bercak", dasar=hexa(q[:3]))
        lapis = []
        for cx, cy, sx, sy, *c in q[3:].reshape(-1, 7):
            g = {"x": round(float(cx) * 100, 1), "y": round(float(cy) * W / H * 100, 1),
                 "rx": round(float(sx) * 200), "ry": round(float(sy) * 200), "warna": hexa(c),
                 "kuat": round(float(np.abs(np.array(c) - q[:3]).max()))}
            hasil["cahaya"].append(g)
            henti = ", ".join(f"{rgba(c, np.exp(-4 * (i / 8) ** 2) if i < 8 else 0)} {i * 12.5:g}%" for i in range(9))
            lapis.append(f"radial-gradient(ellipse max({g['rx']}vw, {g['rx'] * 3.6:g}px) max({g['ry']}vw, {g['ry'] * 3.6:g}px) "
                         f"at {g['x']}% {g['y']}%, {henti})")
        return hasil, medan, tiruan, lapis[::-1], e  # CSS: lapisan pertama paling atas
    # bentuk cahayanya terlalu rumit untuk gradasi: simpan medan warnanya sebagai gambar sangat kecil
    lunak = Image.fromarray(np.clip(ndimage.gaussian_filter(medan, (2, 2, 0)), 0, 255).round().astype(np.uint8))
    lunak = lunak.resize((48, max(8, round(48 * H / W))), Image.BOX)
    wadah = io.BytesIO()
    lunak.save(wadah, "PNG", optimize=True)
    tiruan = np.asarray(lunak.resize((W, H), Image.BILINEAR), float)
    hasil.update(cara="gambar", cahaya=[{"gambar": f"{lunak.width}x{lunak.height}"}])
    lapis = [f"url(data:image/png;base64,{base64.b64encode(wadah.getvalue()).decode()})"]
    return hasil, medan, tiruan, lapis, galat(tiruan)


def css_latar(pilih, hasil, lapis):
    gambar = ""
    if lapis:
        ukuran = " background-size: 100% 100%;" if hasil["cara"] in ("lurus", "gambar") else ""
        gambar = f"\n{pilih} > [data-cahaya] {{ background-repeat: no-repeat;{ukuran}\n  background-image:\n    " \
                 + (",\n    ".join(lapis)) + "; }"
    return (f"{pilih} {{ position: relative; isolation: isolate; overflow: clip; background-color: {hasil['dasar']}; }}\n"
            f"{pilih} > [data-cahaya] {{ position: absolute; inset: 0; z-index: -1; pointer-events: none; }}{gambar}\n"
            f"{pilih} [data-section], {pilih} footer {{ background: transparent; }}\n")


def cahaya(args):
    sumber = buka(args.gambar)
    asli = potong_persen(sumber, args.persen)
    geser = (0, 0)
    if args.persen:
        x, y, *_ = (float(v) for v in args.persen.split(","))
        geser = (max(0, round(x * sumber.width / 100)), max(0, round(y * sumber.height / 100)))
    kecil = asli.resize((LEBAR, max(40, round(LEBAR * asli.height / asli.width))), Image.BOX)
    arr = np.asarray(kecil, float)
    H, W = arr.shape[:2]
    skala = W / asli.width

    tutup = np.zeros((H, W), bool)
    kotak = []  # piksel pada gambar potongan
    berkas = FOLDER / "tutup.json"
    if berkas.exists():
        for p in json.loads(berkas.read_text(encoding="utf-8")).values():
            if p.get("sumber") == Path(args.gambar).name and p.get("sidik") == sidik(args.gambar):
                a, b, c, d = p["kotak_px"]
                kotak.append((a - geser[0], b - geser[1], c - geser[0], d - geser[1]))
    for teks in args.abaikan or []:
        try:
            x, y, w, h = (float(v) for v in teks.split(","))
        except ValueError:
            raise SystemExit("--abaikan harus x,y,lebar,tinggi (persen)")
        kotak.append((x * asli.width / 100, y * asli.height / 100, (x + w) * asli.width / 100, (y + h) * asli.height / 100))
    for a, b, c, d in kotak:
        tutup[max(0, int(b * skala) - 1):max(0, int(np.ceil(d * skala)) + 1),
              max(0, int(a * skala) - 1):max(0, int(np.ceil(c * skala)) + 1)] = True

    arr, topeng, berbutir = topeng_latar(arr, tutup)
    batas = [0] + batas_blok(arr, H) + [H]
    jalur = [(a + (3 if a else 0), b - (3 if b < H else 0)) for a, b in zip(batas, batas[1:])]
    pakai = [(a, b) for a, b in jalur if b - a >= max(12, 0.06 * H) and topeng[a:b].mean() >= 0.15] or [(0, H)]

    FOLDER.mkdir(parents=True, exist_ok=True)
    css, blok, tiruan_semua = [], [], arr.copy()
    for n, (a, b) in enumerate(pakai, 1):
        nama = f"blok-{n}" if len(pakai) > 1 else ""
        hasil, medan, tiruan, lapis, e = ukur_latar(arr[a:b], topeng[a:b])
        tiruan_semua[a:b] = tiruan
        hasil.update(nama=nama, y=[round(a / H * 100, 1), round(b / H * 100, 1)],
                     galat_rata=round(float(e.mean()), 1), galat_p95=round(float(np.percentile(e, 95)), 1))
        blok.append(hasil)
        css.append(css_latar(f'[data-halaman="{nama}"]' if nama else "[data-halaman]", hasil, lapis))

    utama = max(blok, key=lambda g: g["rentang"])
    data = {"dasar": blok[0]["dasar"], "cara": utama["cara"], "rentang": utama["rentang"],
            "cahaya": [c for g in blok for c in g["cahaya"]], "blok": blok,
            "argumen": {"gambar": args.gambar, "persen": args.persen, "abaikan": args.abaikan}}
    (FOLDER / "cahaya.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    (FOLDER / "cahaya.css").write_text(
        "/* Satu lapisan latar. Jangan beri cahaya atau latar sendiri pada tiap section.\n"
        "   <div data-halaman><div data-cahaya aria-hidden=\"true\"></div> header, section..., footer </div> */\n"
        + "\n".join(css), encoding="utf-8")

    # pratinjau: referensi | tiruan | piksel yang dianggap latar (merah = tidak dipakai)
    dipakai = np.where(topeng[..., None], arr, np.array([255, 0, 90.0]))
    lembar = Image.new("RGB", (W * 6 + 24, H * 2), (255, 255, 255))
    for i, a in enumerate((np.asarray(kecil, float), tiruan_semua, dipakai)):
        lembar.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W * 2, H * 2)), (i * (W * 2 + 12), 0))
    lembar.save(FOLDER / "cahaya.png")

    for g in blok:
        judul = f"{g['nama']} (y {g['y'][0]}-{g['y'][1]}%)" if g["nama"] else "Latar"
        print(f"{judul}: cara {g['cara']}, dasar {g['dasar']}, {len(g['cahaya'])} lapisan, "
              f"selisih dengan referensi rata {g['galat_rata']}, p95 {g['galat_p95']} (skala 0-255)")
        if g["galat_p95"] > 10:
            print("  BELUM TEPAT: latar ini berpola, berfoto, atau bertepi keras. Buka pratinjau; tutup yang bukan "
                  "latar dengan --abaikan, atau buat pola/gambarnya sendiri")
    if len(blok) > 1:
        print("Referensi punya beberapa blok warna: bungkus tiap kelompok section dengan data-halaman=\"<nama blok>\".")
    if berbutir:
        print("Latar referensi berbutir atau bertekstur: yang diukur warnanya saja, teksturnya buat sendiri.")
    if all(g["cara"] == "polos" for g in blok) and len(blok) == 1:
        print(f"Latar polos {blok[0]['dasar']}, tidak ada cahaya. Isi \"cahaya\": \"tidak\" di bedah.json.")
    print(f"BUKA {FOLDER / 'cahaya.png'} (kiri referensi, tengah tiruan, kanan piksel yang dipakai, merah = dibuang): "
          f"warna harus mirip dan foto/card harus merah. Salin {FOLDER / 'cahaya.css'}.")


# ---------------------------------------------------------------- garis potong

def buang_bingkai(arr):
    """Screenshot browser: buang pinggiran putih dan scrollbar kalau halamannya gelap."""
    L = arr @ LUM
    if np.median(L) > 120:
        return arr, 0, 0
    kol, bar = np.nonzero(np.median(L, axis=0) < 180)[0], np.nonzero(np.median(L, axis=1) < 180)[0]
    x0, x1, y0, y1 = kol[0] + 2, kol[-1] - 1, bar[0] + 2, bar[-1] - 1
    return arr[y0:y1, x0:x1], x0, y0


def sambungan(arr, hanya_tepi=True):
    """Garis mendatar tempat warna latar meloncat (cahaya atau latar terpotong di batas section)."""
    H, W = arr.shape[:2]
    if H < 24:
        return []
    k = ndimage.uniform_filter1d(arr[:, ::max(1, W // 240)], 3, axis=0)
    geser = lambda d: np.roll(k, -d, axis=0)
    atas, bawah = geser(-2), geser(2)
    loncat = np.abs(bawah - atas).max(axis=2)
    landai = np.maximum(np.abs(atas - geser(-8)).max(axis=2), np.abs(geser(8) - bawah).max(axis=2))
    kena = (loncat >= 5) & (loncat <= 100) & (loncat >= 3 * landai + 3)  # >100 = blok warna yang disengaja
    kena[:12] = kena[-12:] = False
    n = kena.shape[1]
    temuan = []
    for y in np.nonzero(kena.sum(axis=1) >= 0.06 * n)[0]:
        label, jumlah = ndimage.label(ndimage.binary_closing(kena[y], np.ones(5)))
        for i in range(1, jumlah + 1):
            x = np.nonzero(label == i)[0]
            di_tepi = x[0] <= 0.03 * n or x[-1] >= 0.97 * n
            if len(x) >= 0.06 * n and (len(x) >= 0.6 * n or (di_tepi if hanya_tepi else di_tepi or len(x) >= 0.3 * n)):
                temuan.append((int(y), float(x[0] / n), float((x[-1] + 1) / n), float(np.median(loncat[y][x]))))
    hasil = []
    for y, a, b, s in temuan:
        if hasil and y - hasil[-1]["y_akhir"] <= 6:
            g = hasil[-1]
            g["y_akhir"] = y
            if s > g["loncat"]:
                g.update(y=y, loncat=s, dari=a, sampai=b)
        else:
            hasil.append({"y": y, "y_akhir": y, "dari": a, "sampai": b, "loncat": s})
    return hasil


def tulis_garis(g, geser_y=0):
    return (f"garis potong di y={g['y'] + geser_y}px, dari {g['dari'] * 100:.0f}% sampai {g['sampai'] * 100:.0f}% lebar "
            f"(warna meloncat {g['loncat']:.0f}): cahaya atau latar berhenti di batas section")


AMBIL = r"""() => {
  const kotak = e => { const r = e.getBoundingClientRect(); return [r.left + scrollX, r.top + scrollY, r.right + scrollX, r.bottom + scrollY]; };
  const card = [...document.querySelectorAll('[data-lebur]')].filter(e => e.checkVisibility()).map(e => {
    const s = getComputedStyle(e);
    const garis = ['Top', 'Right', 'Bottom', 'Left'].filter(n => parseFloat(s['border' + n + 'Width']) > 0 && s['border' + n + 'Style'] !== 'none')
      .map(n => s['border' + n + 'Color']).filter(w => !/,\s*0\)$|^transparent$/.test(w));
    return {nama: e.dataset.lebur, kotak: kotak(e), gambar: s.backgroundImage, latar: s.backgroundColor,
            garis: garis.length > 0 && !e.hasAttribute('data-tepi-sengaja')};
  });
  const sebab = [];
  for (const e of document.querySelectorAll('[data-section], section, footer')) {
    const lapis = [getComputedStyle(e), getComputedStyle(e, '::before'), getComputedStyle(e, '::after')];
    if (lapis.some(s => /gradient\(/.test(s.backgroundImage)))
      sebab.push(e.dataset.section || e.id || e.className || e.tagName.toLowerCase());
  }
  const sengaja = [...document.querySelectorAll('[data-tepi-sengaja]')].flatMap(e => [kotak(e)[1], kotak(e)[3]]);
  return {card, sebab, sengaja};
}"""


def pekat(warna):
    """True kalau ada warna CSS tanpa tembus pandang (alfa 1)."""
    for isi in re.findall(r"rgba?\(([^)]*)\)", warna):
        angka = [float(v) for v in re.findall(r"[\d.]+", isi)]
        if len(angka) < 4 or angka[3] >= 0.99:
            return True
    return False


def periksa(hal):
    """Kembalikan (salah, ingat). Halaman sudah dimuat di hal."""
    baca = lambda n: json.loads((FOLDER / n).read_text(encoding="utf-8")) if (FOLDER / n).exists() else None
    acuan, sinar = baca("kartu.json") or {}, baca("cahaya.json")
    hal.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important}")
    d = hal.evaluate(AMBIL)
    potret = lambda: np.asarray(Image.open(io.BytesIO(hal.screenshot(full_page=True))).convert("RGB"), float)
    salah, ingat = [], []

    gaya = hal.add_style_tag(content="[data-lebur] *{visibility:hidden!important}"
                                     "[data-lebur]{color:transparent!important;text-shadow:none!important}")
    arr = potret()
    gaya.evaluate("e => e.remove()")
    ada = set()
    for c in d["card"]:
        n = c["nama"]
        ref = acuan.get(n)
        if not ref:
            salah.append(f"card data-lebur=\"{n}\" belum diukur dari referensi (lebur.py kartu)")
            continue
        ada.add(n)
        latar_pekat = c["latar"] not in ("transparent", "rgba(0, 0, 0, 0)") and pekat(c["latar"])
        if latar_pekat or (c["gambar"] != "none" and pekat(c["gambar"])):
            salah.append(f"{n}: warnanya pekat, jadi tidak mengikuti latar di belakangnya. Pakai rgba dari kartu.css")
        x0, y0, x1, y1 = c["kotak"]
        if x0 < 0 or x1 > arr.shape[1] or y1 > arr.shape[0]:
            continue
        if "bentuk" not in ref:
            salah.append(f"{n}: diukur dengan versi lama, jalankan lebur.py kartu lagi")
            continue
        p = profil(arr, c["kotak"], ref)
        # yang dibandingkan bentuk pudarnya (kontras terhadap latar), jadi warna proyek boleh beda
        kuat, lemah = ("awal", "akhir") if ref["awal"] >= ref["akhir"] else ("akhir", "awal")
        if ref[lemah] < 0.5 * ref[kuat]:
            if p["beda_" + lemah] > max(6, ref["beda_" + lemah] + 4) and p["beda_" + lemah] > 0.6 * p["beda_" + kuat]:
                salah.append(f"{n}: ujung pudarnya masih kelihatan sebagai kotak (beda dengan latar {p['beda_' + lemah]:.0f}, "
                             f"referensi {ref['beda_' + lemah]:.0f}). Gradasinya harus memudar sampai alfa 0")
            if c["garis"]:
                salah.append(f"{n}: garis tepi memotong leburan; hapus border")
        if ref["beda_" + kuat] > 6 and not 0.4 <= p["beda_" + kuat] / ref["beda_" + kuat] <= 2.5:
            salah.append(f"{n}: sisi terangnya {'terlalu kontras' if p['beda_' + kuat] > ref['beda_' + kuat] else 'terlalu samar'} "
                         f"(beda dengan latar {p['beda_' + kuat]:.0f}, referensi {ref['beda_' + kuat]:.0f})")
    for n in acuan:
        if n not in ada:
            salah.append(f"card \"{n}\" dari referensi tidak ada di hasil (data-lebur=\"{n}\")")

    if sinar and sinar["cahaya"]:
        hal.add_style_tag(content="[data-komponen],[data-lebur],[data-slot],[data-ruang],img,picture,video,canvas,svg,iframe,"
                          "input,select,textarea,button,a,header,nav,table,hr{visibility:hidden!important}"
                          "*{color:transparent!important;text-shadow:none!important;border-color:transparent!important;"
                          "-webkit-text-fill-color:transparent!important}")
        arr = potret()
        FOLDER.mkdir(parents=True, exist_ok=True)
        Image.fromarray(arr.astype(np.uint8)).save(FOLDER / "hasil-latar.png")
        garis = [g for g in sambungan(arr, hanya_tepi=False) if not any(abs(g["y"] - y) <= 8 for y in d["sengaja"])]
        salah += [tulis_garis(g) for g in garis]
        if garis and d["sebab"]:
            salah.append("penyebab yang mungkin: section ini punya gradasi sendiri: " + ", ".join(dict.fromkeys(d["sebab"]))
                         + ". Hapus, pakai satu lapisan data-cahaya dari cahaya.css")
        rentang = float((np.percentile(arr, 99, axis=(0, 1)) - np.percentile(arr, 1, axis=(0, 1))).max())
        if sinar.get("rentang", 0) >= 10 and rentang < 0.35 * sinar["rentang"]:
            salah.append("cahaya atau gradasi latar hampir tidak ada, referensi memilikinya. Pasang cahaya.css")
        ingat.append(f"buka {FOLDER / 'hasil-latar.png'} (latar tanpa isi): terangnya harus menyambung tanpa garis")
    return list(dict.fromkeys(salah)), ingat


def cek(args):
    if Path(args.sasaran).is_file():
        arr, x0, y0 = buang_bingkai(muat(args.sasaran))
        salah, ingat = [tulis_garis(g, int(y0)) for g in sambungan(arr)], []
    else:
        from playwright.sync_api import sync_playwright
        if not ((FOLDER / "kartu.json").exists() or (FOLDER / "cahaya.json").exists()):
            sys.exit("Belum ada ukuran referensi. Jalankan lebur.py cahaya dan/atau lebur.py kartu dulu")
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            hal = br.new_page(viewport={"width": args.lebar, "height": 900}, reduced_motion="reduce")
            hal.goto(args.sasaran, wait_until="load")
            hal.wait_for_timeout(500)
            salah, ingat = periksa(hal)
            br.close()
    if ingat:
        print("PERIKSA LAGI:\n- " + "\n- ".join(ingat))
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("Tidak ada garis potong" + ("." if Path(args.sasaran).is_file() else ", card melebur sesuai referensi."))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("cahaya"); s.add_argument("gambar"); s.add_argument("--persen")
    s.add_argument("--abaikan", action="append"); s.set_defaults(f=cahaya)
    s = sub.add_parser("kartu"); s.add_argument("gambar"); s.add_argument("--persen")
    s.add_argument("--kartu", action="append", required=True); s.set_defaults(f=kartu)
    s = sub.add_parser("cek"); s.add_argument("sasaran"); s.add_argument("--lebar", type=int, default=1440); s.set_defaults(f=cek)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
