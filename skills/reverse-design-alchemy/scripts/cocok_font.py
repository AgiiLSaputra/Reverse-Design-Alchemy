"""Cari font yang paling mirip dengan tulisan di referensi: diukur dari bentuk hurufnya, bukan ditebak.

  cari  : cocok_font.py cari  --peran judul --ref referensi/a.png --persen 10,12,40,8 --teks "Explore The City"
  pilih : cocok_font.py pilih --peran judul --font "Syne" --alasan "huruf g dua tingkat seperti referensi"
  tanpa : cocok_font.py tanpa --peran isi --font "Inter" --alasan "referensi tidak punya teks isi"

Kotak --persen berisi SATU baris tulisan yang sewarna; --teks disalin persis dari referensi (huruf besar-kecil ikut).
Hasil: .tema/font.json, .tema/font/<peran>-banding.png, .tema/font/<peran>-huruf.png."""
import argparse, hashlib, json, math, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, quote_plus

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from umum import KELUARAN, buka, potong_persen, rgb

DAFTAR = Path(__file__).resolve().parent.parent / "references" / "daftar-font.json"
CACHE = Path(os.environ.get("TEMA_FONT_CACHE") or Path.home() / ".cache" / "tema-font")
RAW = "https://raw.githubusercontent.com/google/fonts/main/"
TINGGI = 96      # tinggi huruf setelah disamakan
UKURAN = 150     # ukuran render kandidat
TOP_TAHAP_2 = 30


# ---------------------------------------------------------------- unduh font
def unduh(url, tujuan):
    if tujuan.exists() and tujuan.stat().st_size > 500:
        return tujuan
    data = urllib.request.urlopen(url, timeout=30).read()
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    sementara = tujuan.with_suffix(f".{os.getpid()}-{id(data)}.tmp")
    sementara.write_bytes(data)
    sementara.replace(tujuan)
    return tujuan


def alamat_css(nama, berat, lebar, teks):
    sumbu = f"wdth,wght@{lebar:g},{berat}" if lebar else f"wght@{berat}"
    return (f"https://fonts.googleapis.com/css2?family={quote_plus(nama)}:{sumbu}"
            f"&text={quote(''.join(sorted(set(teks))))}")


def alamat_dari_css(css):
    """URL berkas TTF/OTF di dalam CSS Google Fonts (tanpa User-Agent browser, Google memberi TTF)."""
    m = (re.search(r"url\((https://[^)]+)\)\s*format\(['\"](?:truetype|opentype)['\"]\)", css)
         or re.search(r"url\((https://[^)]+\.(?:ttf|otf))\)", css))
    return m[1] if m else None


class Sumber:
    """Google Fonts CSS API (kecil: hanya huruf yang dipakai); cadangan repositori google/fonts di GitHub."""

    def __init__(self, teks, paksa=None):
        self.teks, self.css = teks, paksa != "github"
        if self.css:
            try:
                urllib.request.urlopen(alamat_css("Anton", 400, None, teks), timeout=8).read()
            except Exception:
                self.css = False

    def berkas(self, nama, e, berat, lebar):
        """(jalur berkas, apakah sumbu variabel masih harus diatur)."""
        if e.get("lokal"):
            return Path(e["lokal"]), True
        aman = re.sub(r"[^A-Za-z0-9]", "", nama)
        if self.css:
            kunci = hashlib.md5("".join(sorted(set(self.teks))).encode()).hexdigest()[:10]
            tujuan = CACHE / "css" / f"{aman}-{berat}-{lebar or 0:g}-{kunci}.ttf"
            if tujuan.exists():
                return tujuan, False
            try:
                css = urllib.request.urlopen(alamat_css(nama, berat, lebar, self.teks), timeout=20).read().decode()
                return unduh(alamat_dari_css(css), tujuan), False
            except Exception:
                pass  # lanjut ke cadangan GitHub
        file = e.get("var") or e["f"][str(berat)]
        return unduh(f"{RAW}{e['dir']}/{quote(file)}", CACHE / "gh" / f"{aman}-{file}"), bool(e.get("var"))

    def font(self, nama, e, berat, lebar=None, ukuran=UKURAN, optik=None):
        jalur, atur = self.berkas(nama, e, berat, lebar)
        f = ImageFont.truetype(str(jalur), ukuran)
        if atur:
            try:
                sumbu = f.get_variation_axes()
            except Exception:
                return f
            nilai = []
            for s in sumbu:
                n = s.get("name", b"")
                n = (n.decode(errors="ignore") if isinstance(n, bytes) else str(n)).lower()
                v = berat if n == "weight" else lebar if n == "width" else optik if n.startswith("optical") else None
                nilai.append(s["default"] if v is None else min(max(v, s["minimum"]), s["maximum"]))
            f.set_variation_by_axes(nilai)
        return f


def entri_luar(nama):
    """Font di luar daftar-font.json: baca METADATA dari repositori google/fonts."""
    slug = re.sub(r"[^a-z0-9]", "", nama.lower())
    for lisensi in ("ofl", "apache", "ufl"):
        try:
            t = urllib.request.urlopen(f"{RAW}{lisensi}/{slug}/METADATA.pb", timeout=15).read().decode()
        except Exception:
            continue
        berkas = {re.search(r"weight: (\d+)", b)[1]: re.search(r'filename: "(.*?)"', b)[1]
                  for b in re.findall(r"^fonts \{(.*?)^\}", t, re.M | re.S) if 'style: "normal"' in b}
        sumbu = {tag: [float(a), float(z)] for tag, a, z in re.findall(
            r'axes \{\s*tag: "(\w+)"\s*min_value: ([\d.\-]+)\s*max_value: ([\d.\-]+)', t)}
        if not berkas:
            break
        e = {"k": "tambahan", "dir": f"{lisensi}/{slug}"}
        variabel = next((f for f in berkas.values() if "[" in f), None)
        if variabel:
            e["var"] = variabel
            e.update({"wght": [int(v) for v in sumbu["wght"]]} if "wght" in sumbu else {"b": [400]})
            if "wdth" in sumbu:
                e["wdth"] = sumbu["wdth"]
        else:
            e["f"] = berkas
        return e
    return {"k": "tambahan", "b": [400, 700], "dir": f"ofl/{slug}", "f": {}}  # hanya bisa lewat CSS API


def entri_lokal(jalur):
    e = {"k": "lokal", "lokal": str(jalur), "b": [400]}
    try:
        for s in ImageFont.truetype(str(jalur), 40).get_variation_axes():
            n = s["name"].decode(errors="ignore").lower()
            if n == "weight":
                e["wght"] = [int(s["minimum"]), int(s["maximum"])]
            elif n == "width":
                e["wdth"] = [s["minimum"], s["maximum"]]
    except Exception:
        pass
    return e


def berat_tersedia(e):
    if "wght" in e:
        a, z = e["wght"]
        return [w for w in range(100, 1001, 100) if a <= w <= z] or [a]
    if e.get("f"):
        return sorted(int(k) for k in e["f"])
    return e.get("b", [400])


# ---------------------------------------------------------------- ambil huruf dari referensi
def topeng_referensi(potongan, warna=None, toleransi=90):
    """Topeng huruf (0..1) dari potongan referensi, dan tinggi huruf asli dalam piksel."""
    skala = max(1, min(8, math.ceil(240 / potongan.height)))
    besar = potongan.resize((potongan.width * skala, potongan.height * skala), Image.LANCZOS)
    a = np.asarray(besar, float)
    t = max(2, skala * 2)
    tepi = np.concatenate([a[:t].reshape(-1, 3), a[-t:].reshape(-1, 3), a[:, :t].reshape(-1, 3), a[:, -t:].reshape(-1, 3)])
    latar = np.median(tepi, axis=0)
    if warna:
        d = np.linalg.norm(a - np.array(warna, float), axis=2)
        alfa = np.clip((toleransi - d) / (toleransi / 2), 0, 1)
    else:
        d = np.linalg.norm(a - latar, axis=2)
        jauh = d >= max(np.percentile(d, 99) * 0.7, 25)
        if not jauh.any():
            sys.exit("Tidak ada tulisan yang kontras di kotak itu. Perbaiki --persen atau isi --warna '#rrggbb' huruf.")
        v = np.median(a[jauh], axis=0) - latar
        alfa = np.clip(((a - latar) @ v) / (v @ v), 0, 1)
        # piksel berwarna lain (mis. kotak hiasan) tidak ikut: jauh dari garis latar->huruf
        sisa = np.linalg.norm((a - latar) - alfa[..., None] * v, axis=2)
        alfa[sisa > 0.45 * np.linalg.norm(v)] = 0
    m = alfa > 0.5
    label, n = ndimage.label(m)
    for i, kotak in enumerate(ndimage.find_objects(label), 1):
        tinggi, lebar = (k.stop - k.start for k in kotak)
        luas = int((label[kotak] == i).sum())
        remah = luas < max(6, 0.00015 * m.size)
        garis = lebar > 0.6 * m.shape[1] and tinggi < 0.08 * m.shape[0]   # garis bawah atau pemisah
        if remah or garis:
            m[label == i] = False
    if m.sum() < 40:
        sys.exit("Huruf tidak terbaca di kotak itu. Perbesar kotak atau isi --warna '#rrggbb' huruf.")
    alfa = alfa * ndimage.binary_dilation(m, iterations=skala)
    ys, xs = np.where(m)
    alfa = alfa[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    isi = (alfa > 0.5).any(axis=1)
    blok, panjang = [], 0
    for ada in list(isi) + [False]:
        if ada:
            panjang += 1
        elif panjang:
            blok.append(panjang)
            panjang = 0
    if sum(b > 0.28 * alfa.shape[0] for b in blok) >= 2:
        sys.exit("Kotak berisi lebih dari satu baris tulisan. Potong SATU baris saja.")
    return alfa, alfa.shape[0] / skala


# ---------------------------------------------------------------- render dan nilai
def render(f, teks, sela=0.0):
    atas, bawah = f.getmetrics()
    s = f.size
    lebar = int(f.getlength(teks) + abs(sela) * len(teks) + s * 2)
    kanvas = Image.new("L", (lebar, int(atas + bawah + s)), 0)
    d = ImageDraw.Draw(kanvas)
    y = s * 0.5 + atas
    if abs(sela) < s * 0.004:
        d.text((s, y), teks, font=f, fill=255, anchor="ls")
    else:
        for i, h in enumerate(teks):
            x = f.getlength(teks[:i + 1]) - f.getlength(h) + i * sela
            d.text((s + x, y), h, font=f, fill=255, anchor="ls")
    kotak = kanvas.getbbox()
    return kanvas.crop(kotak) if kotak else None


def samakan(alfa_img, lebar):
    return np.asarray(alfa_img.resize((lebar, TINGGI), Image.BILINEAR), np.float32) / 255


def ciri(a):
    m = a > 0.5
    dt = ndimage.distance_transform_edt(np.pad(m, 1))
    puncak = dt[(dt > 0) & (dt >= ndimage.maximum_filter(dt, 3) - 1e-6)]
    if puncak.size == 0:
        return None
    tebal = 2 * float(np.percentile(puncak, 60))
    kontras = float((np.percentile(puncak, 90) + 0.5) / (np.percentile(puncak, 15) + 0.5))
    tepi = m & ~ndimage.binary_erosion(m)
    return {"lunak": ndimage.gaussian_filter(a, 1.0), "tepi": tepi,
            "jarak": ndimage.distance_transform_edt(~tepi), "tebal": tebal, "kontras": kontras}


def banding(ref, kand):
    """(tumpang tindih 0..1, jarak tepi rata-rata dalam px). Dicocokkan per jendela supaya geser kecil dimaafkan."""
    A, B = ref["lunak"], kand["lunak"]
    lebar = A.shape[1]
    gx, gy = 8, 4
    Bp = np.pad(B, ((gy, gy), (gx, gx)))
    Ep = np.pad(kand["tepi"], ((gy, gy), (gx, gx)))
    Dp = np.pad(kand["jarak"], ((gy, gy), (gx, gx)), mode="edge")
    jumlah = bobot_total = jarak = 0.0
    for x0 in range(0, lebar, 72):
        x1 = min(lebar, x0 + 96)
        wa = A[:, x0:x1]
        bobot = float(wa.sum())
        if bobot < 20:
            continue
        terbaik, geser = -1.0, (0, 0)
        for dx in range(-gx, gx + 1, 2):
            for dy in (-gy, -2, 0, 2, gy):
                wb = Bp[gy + dy:gy + dy + TINGGI, gx + dx + x0:gx + dx + x1]
                iou = np.minimum(wa, wb).sum() / max(np.maximum(wa, wb).sum(), 1e-6)
                if iou > terbaik:
                    terbaik, geser = float(iou), (dx, dy)
        dx, dy = geser
        potong = np.s_[gy + dy:gy + dy + TINGGI, gx + dx + x0:gx + dx + x1]
        ea, eb = ref["tepi"][:, x0:x1], Ep[potong]
        ke_ref = ref["jarak"][:, x0:x1][eb].mean() if eb.any() else 12
        ke_kand = Dp[potong][ea].mean() if ea.any() else 12
        jumlah += terbaik * bobot
        jarak += (ke_ref + ke_kand) / 2 * bobot
        bobot_total += bobot
    if not bobot_total:
        return 0.0, 12.0
    return jumlah / bobot_total, jarak / bobot_total


def nilai(sumber, ref, nama, e, berat, lebar_font, teks, optik, bobot_tebal=0.14):
    try:
        f = sumber.font(nama, e, berat, lebar_font, optik=optik)
        polos = render(f, teks)
    except Exception:
        return None
    if polos is None:
        return None
    R = ref["rasio"]
    sela, gambar = 0.0, polos
    if len(teks) > 1 and e["k"] not in ("skrip",):   # huruf sambung tidak diberi jarak: sambungannya putus
        sela = (R * polos.height - polos.width) / (len(teks) - 1) / f.size
        sela = min(max(sela, -0.08), 0.5)
        if abs(sela) >= 0.004:
            gambar = render(f, teks, sela * f.size)
        else:
            sela = 0.0
    meleset = abs(math.log((gambar.width / gambar.height) / R))
    kand = ciri(samakan(gambar, ref["lebar"]))
    if kand is None:
        return None
    iou, jarak = banding(ref, kand)
    skor = (0.45 * iou + 0.55 * math.exp(-jarak / 3.0)
            - bobot_tebal * min(1, abs(math.log(kand["tebal"] / ref["tebal"])))
            - 0.05 * min(1, abs(math.log(kand["kontras"] / ref["kontras"])))
            - 0.55 * max(0, abs(sela) - 0.025)
            - 0.6 * meleset)
    return {"font": nama, "berat": berat, "lebar": lebar_font, "sela": round(sela, 3), "skor": skor, "gambar": gambar}


def perkiraan_berat(tebal):
    x = [0.04, 0.09, 0.14, 0.18, 0.23, 0.30]
    y = [200, 400, 600, 700, 850, 950]
    return float(np.interp(tebal / TINGGI, x, y))


def lebar_variabel(sumber, nama, e, berat, teks, R, optik):
    """Nilai sumbu wdth yang rasionya paling dekat referensi, untuk font variabel berlebar."""
    if "wdth" not in e:
        return [None]
    a, z = e["wdth"]
    normal = min(max(100, a), z)
    try:
        ra = render(sumber.font(nama, e, berat, a, optik=optik), teks)
        rz = render(sumber.font(nama, e, berat, z, optik=optik), teks)
        pas = float(np.interp(R, [ra.width / ra.height, rz.width / rz.height], [a, z]))
    except Exception:
        return [normal]
    return sorted({normal, round(pas)})


# ---------------------------------------------------------------- keluaran
def lembar(potongan, ref_alfa, hasil, tujuan):
    lebar_ref = ref_alfa.shape[1]
    skala = min(1.0, 620 / lebar_ref)
    W, H = max(1, int(lebar_ref * skala)), TINGGI
    skala_h = min(H, int(ref_alfa.shape[0] * skala) or 1)
    W = max(1, int(lebar_ref * skala_h / ref_alfa.shape[0]))
    A = np.asarray(Image.fromarray((ref_alfa * 255).astype(np.uint8)).resize((W, skala_h), Image.BILINEAR), float) / 255
    huruf = ImageFont.load_default(15)
    lebar_kolom = max(W, 300)
    baris_t = skala_h + 34
    asli = potongan.copy()
    asli.thumbnail((lebar_kolom * 2 + 30, 200))
    kanvas = Image.new("RGB", (lebar_kolom * 2 + 40, asli.height + 40 + baris_t * len(hasil)), "white")
    d = ImageDraw.Draw(kanvas)
    d.text((10, 6), "REFERENSI    (tumpukan: merah = hanya referensi, biru = hanya font, hitam = berimpit)",
           fill=(190, 0, 100), font=huruf)
    kanvas.paste(asli, (10, 28))
    y = asli.height + 40
    for i, h in enumerate(hasil, 1):
        d.text((10, y), f"{i}. {h['font']}  {h['berat']}" + (f"  wdth {h['lebar']:g}" if h["lebar"] else "")
               + f"  letter-spacing {h['sela']}em  skor {h['persen']}", fill=(190, 0, 100), font=huruf)
        B = np.asarray(h["gambar"].resize((W, skala_h), Image.BILINEAR), float) / 255
        kanvas.paste(Image.fromarray((255 - B * 255).astype(np.uint8)).convert("RGB"), (10, y + 22))
        tumpuk = np.stack([255 * (1 - B), 255 * (1 - np.maximum(A, B)), 255 * (1 - A)], axis=2)
        kanvas.paste(Image.fromarray(tumpuk.clip(0, 255).astype(np.uint8), "RGB"), (lebar_kolom + 30, y + 22))
        y += baris_t
    kanvas.save(tujuan)


def baca_font_json():
    p = KELUARAN / "font.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def tulis_font_json(data):
    KELUARAN.mkdir(exist_ok=True)
    (KELUARAN / "font.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def saran_css(h):
    s = f'font-family: "{h["font"]}"; font-weight: {h["berat"]};'
    if h.get("lebar") and h["lebar"] != 100:
        s += f' font-stretch: {h["lebar"]:g}%;'
    if h.get("letter_spacing_em"):
        s += f' letter-spacing: {h["letter_spacing_em"]}em;'
    return s


def cari(a):
    teks = " ".join(a.teks.split())
    potongan = potong_persen(buka(a.ref), a.persen)
    warna = rgb(a.warna) if a.warna else None
    if a.warna and warna is None:
        sys.exit("--warna harus hex, mis. #14110f")
    alfa, tinggi_asli = topeng_referensi(potongan, warna, a.toleransi)
    lebar = max(8, round(alfa.shape[1] * TINGGI / alfa.shape[0]))
    ref = ciri(samakan(Image.fromarray((alfa * 255).astype(np.uint8)), lebar))
    ref.update(lebar=lebar, rasio=alfa.shape[1] / alfa.shape[0])

    daftar = json.loads(DAFTAR.read_text(encoding="utf-8"))
    if a.gaya:
        pilihan = {g.strip() for g in a.gaya.split(",")}
        dikenal = {e["k"] for e in daftar.values()}
        if pilihan - dikenal:
            sys.exit(f"--gaya tidak dikenal: {', '.join(sorted(pilihan - dikenal))}. Pilihan: {', '.join(sorted(dikenal))}")
        daftar = {n: e for n, e in daftar.items() if e["k"] in pilihan}
    for nama in a.font or []:
        if nama not in daftar:
            daftar[nama] = entri_luar(nama)
    lokal = [Path(x) for x in a.berkas or []]
    if a.folder_font:
        lokal += [p for p in Path(a.folder_font).rglob("*") if p.suffix.lower() in (".ttf", ".otf", ".woff")]
    for jalur in lokal:
        daftar[jalur.stem] = entri_lokal(jalur)

    sumber = Sumber(teks, a.sumber)
    optik = tinggi_asli * 1.35
    target = perkiraan_berat(ref["tebal"])
    awal = {n: min(berat_tersedia(e), key=lambda w: abs(w - target)) for n, e in daftar.items()}

    def siapkan(item):
        try:
            sumber.berkas(item[0], daftar[item[0]], item[1], None)
            return None
        except Exception:
            return item[0]

    print(f"Mencocokkan {len(daftar)} font ({'Google Fonts' if sumber.css else 'GitHub google/fonts'})...", flush=True)
    with ThreadPoolExecutor(16) as ex:
        gagal = [n for n in ex.map(siapkan, awal.items()) if n]
    if len(gagal) > len(daftar) * 0.5:
        lokal_siap = {n: e for n, e in daftar.items() if e.get("lokal") and n not in gagal}
        if not lokal_siap:
            sys.exit(f"{len(gagal)} dari {len(daftar)} font gagal diunduh: periksa internet. Jangan menebak font; "
                     "isi --folder-font dengan berkas font lokal, atau katakan ke user bahwa font belum dicocokkan.")
        daftar, gagal = lokal_siap, []
        awal = {n: awal[n] for n in daftar}
        print(f"Google Fonts tidak terjangkau: hanya {len(daftar)} font lokal yang dibandingkan. Sampaikan ke user.", flush=True)

    tahap1 = []
    for nama, e in daftar.items():
        if nama in gagal:
            continue
        h = nilai(sumber, ref, nama, e, awal[nama], None, teks, optik, bobot_tebal=0.06)
        if h:
            tahap1.append(h)
    tahap1.sort(key=lambda h: -h["skor"])
    finalis = [h["font"] for h in tahap1[:TOP_TAHAP_2]]
    finalis += [n for n in (a.font or []) if n in daftar and n not in finalis and n not in gagal]

    with ThreadPoolExecutor(16) as ex:   # unduh semua berat finalis sekaligus
        def satu(t):
            try:
                sumber.berkas(t[0], daftar[t[0]], t[1], None)
            except Exception:
                pass
        list(ex.map(satu, [(n, w) for n in finalis for w in berat_tersedia(daftar[n])]))

    hasil = []
    for nama in finalis:
        e, terbaik = daftar[nama], None
        lebar2 = lebar_variabel(sumber, nama, e, awal[nama], teks, ref["rasio"], optik)
        for berat in berat_tersedia(e):
            for lb in lebar2:
                h = nilai(sumber, ref, nama, e, berat, lb, teks, optik)
                if h and (not terbaik or h["skor"] > terbaik["skor"]):
                    terbaik = h
        if terbaik:
            hasil.append(terbaik)
    if not hasil:
        sys.exit("Tidak ada font yang berhasil dirender.")
    hasil.sort(key=lambda h: -h["skor"])
    hasil = hasil[:a.maks]
    for h in hasil:
        h["persen"] = max(0, min(100, round(h["skor"] * 100)))

    atas = hasil[0]
    selisih = atas["skor"] - hasil[1]["skor"] if len(hasil) > 1 else 1
    if tinggi_asli < 14 or atas["persen"] < 62:
        yakin = "rendah"
    elif tinggi_asli >= 24 and atas["persen"] >= 84 and selisih >= 0.04:
        yakin = "tinggi"
    else:
        yakin = "sedang"

    folder = KELUARAN / "font"
    folder.mkdir(parents=True, exist_ok=True)
    Image.fromarray((255 - alfa * 255).astype(np.uint8)).save(folder / f"{a.peran}-huruf.png")
    lembar(potongan, alfa, hasil, folder / f"{a.peran}-banding.png")

    catatan = {"font": atas["font"], "berat": atas["berat"], "lebar": atas["lebar"],
               "letter_spacing_em": atas["sela"], "skor": atas["persen"], "keyakinan": yakin,
               "teks": teks, "ref": a.ref, "persen": a.persen, "dipilih_oleh": "pengukuran",
               "kandidat": [{"font": h["font"], "berat": h["berat"], "lebar": h["lebar"],
                             "letter_spacing_em": h["sela"], "skor": h["persen"]} for h in hasil]}
    data = baca_font_json()
    data[a.peran] = catatan
    tulis_font_json(data)

    for i, h in enumerate(hasil, 1):
        print(f"{i}. {h['font']:28s} berat {h['berat']:<4} spasi {h['sela']:+.3f}em  skor {h['persen']}")
    print(f"\nTerpilih ({a.peran}): {saran_css(catatan)}\nKeyakinan: {yakin}. Tinggi huruf di referensi {tinggi_asli:.0f}px.")
    if yakin == "sedang":
        print("Keyakinan sedang: bisa jadi font pengganti yang mirip, bukan font aslinya. Bandingkan huruf khas "
              "(a, g, R, t, ujung huruf); kalau nomor lain lebih pas, pakai 'pilih'.")
    if tinggi_asli < 22:
        print("Huruf kecil: minta gambar referensi beresolusi lebih besar, atau pakai baris yang lebih besar.")
    if atas["persen"] < 62:
        print("Skor rendah: periksa -huruf.png (harus hanya huruf) dan teksnya. Kalau sudah benar, font aslinya "
              "mungkin tidak ada di daftar (font berbayar atau lettering). Katakan itu ke user.")
    print(f"WAJIB buka {folder}/{a.peran}-huruf.png dan {folder}/{a.peran}-banding.png sebelum memakai hasilnya.")


def pilih(a):
    data = baca_font_json()
    c = data.get(a.peran)
    if not c or not c.get("kandidat"):
        sys.exit(f"Belum ada hasil 'cari' untuk peran {a.peran}. Jalankan cari dulu.")
    if len(a.alasan.split()) < 3:
        sys.exit("--alasan minimal 3 kata: sebut huruf atau ciri yang membuat pilihan ini lebih mirip.")
    k = next((k for k in c["kandidat"] if k["font"].lower() == a.font.lower()), None)
    if not k:
        sys.exit(f"'{a.font}' tidak ada di kandidat. Jalankan cari lagi dengan --font \"{a.font}\" supaya ikut diukur.")
    c.update(font=k["font"], berat=a.berat or k["berat"], lebar=k["lebar"], letter_spacing_em=k["letter_spacing_em"],
             skor=k["skor"], dipilih_oleh="mata", alasan=a.alasan)
    tulis_font_json(data)
    print(f"Dipakai ({a.peran}): {saran_css(c)}")


def tanpa(a):
    if len(a.alasan.split()) < 3:
        sys.exit("--alasan minimal 3 kata.")
    data = baca_font_json()
    data[a.peran] = {"font": a.font, "tanpa_referensi": a.alasan}
    tulis_font_json(data)
    print(f"Dicatat: peran {a.peran} tidak dicocokkan ({a.alasan}).")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="perintah", required=True)
    c = s.add_parser("cari")
    c.add_argument("--peran", required=True, help="judul, isi, aksen, angka, ...")
    c.add_argument("--ref", required=True)
    c.add_argument("--persen", help="x,y,lebar,tinggi (0-100): satu baris tulisan")
    c.add_argument("--teks", required=True, help="tulisan di kotak itu, disalin persis")
    c.add_argument("--warna", help="warna huruf (#rrggbb) kalau latarnya foto atau ramai")
    c.add_argument("--toleransi", type=float, default=90, help="dipakai bersama --warna")
    c.add_argument("--gaya", help="batasi kategori, dipisah koma; kosong = semua")
    c.add_argument("--font", action="append", help="kandidat tambahan dari Google Fonts")
    c.add_argument("--berkas", action="append", help="berkas font lokal (ttf/otf/woff)")
    c.add_argument("--folder-font", help="folder berisi berkas font milik user")
    c.add_argument("--maks", type=int, default=8)
    c.add_argument("--sumber", choices=["css", "github"], help=argparse.SUPPRESS)
    for nama in ("pilih", "tanpa"):
        q = s.add_parser(nama)
        q.add_argument("--peran", required=True)
        q.add_argument("--font", required=True)
        q.add_argument("--alasan", required=True)
        if nama == "pilih":
            q.add_argument("--berat", type=int)
    a = p.parse_args()
    {"cari": cari, "pilih": pilih, "tanpa": tanpa}[a.perintah](a)


if __name__ == "__main__":
    main()
