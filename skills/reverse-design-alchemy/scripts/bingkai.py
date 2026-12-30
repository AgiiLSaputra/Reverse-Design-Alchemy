"""Bentuk foto yang tidak bisa dinilai dari nama perlakuan saja, lalu dibandingkan dengan hasil.

JENDELA: SATU foto dipotong oleh beberapa bingkai (split image mask / clipping mask multi-bentuk).
TIMBUL : foto tanpa latar di tengah alas kotak/bulat, sebagian menyembul keluar (efek pop-out, bukan ilustrasi 3D).

  bingkai.py ambil referensi/a.png --persen 53,21,31,18 --nama hero --teks kiri [--abaikan x,y,w,h]
  bingkai.py pratinjau --nama hero --foto public/img/tim.jpg --fokus 50,30
  bingkai.py banding http://localhost:5173
"""
import argparse, io, json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import ConvexHull

from umum import KELUARAN, buka, potong_persen, rgb

FOLDER = KELUARAN / "bingkai"
MIN_LUAS = 0.03  # komponen lebih kecil dari ini (stiker, bintang) bukan bingkai
JENIS_ELEMEN = ("motif", "lencana", "garis", "tipografi")  # sentuhan berupa elemen tambahan
JENIS_BONUS = ("bentuk", "gerak")  # boleh ditambah, tidak dihitung ke minimal 2


# ---------- bentuk ----------
def komponen(mask, min_luas=MIN_LUAS):
    """Daftar mask tiap bingkai, urut kiri ke kanan lalu atas ke bawah."""
    lab, n = ndimage.label(mask)
    if not n:
        return []
    luas = ndimage.sum(mask, lab, range(1, n + 1))
    hasil = [ndimage.binary_fill_holes(lab == i + 1) for i in range(n) if luas[i] >= min_luas * mask.sum()]
    return sorted(hasil, key=lambda m: (round(np.nonzero(m)[1].min() / mask.shape[1], 1), np.nonzero(m)[0].min()))


def rdp(titik, eps):
    """Sederhanakan garis (Ramer-Douglas-Peucker)."""
    if len(titik) < 3:
        return titik
    a, b = titik[0], titik[-1]
    d = b - a
    p = titik - a
    jarak = np.abs(d[0] * p[:, 1] - d[1] * p[:, 0]) / (np.hypot(*d) or 1) if np.any(d) else np.hypot(p[:, 0], p[:, 1])
    i = int(jarak.argmax())
    if jarak[i] <= eps:
        return np.array([a, b])
    return np.vstack([rdp(titik[:i + 1], eps)[:-1], rdp(titik[i:], eps)])


def jejak_tepi(m):
    """Telusuri tepi luar (Moore), untuk bentuk yang cekung."""
    m = np.pad(m, 1)
    ys, xs = np.nonzero(m)
    awal = (int(ys[0]), int(xs[0]))
    arah = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    titik, p, d = [awal], awal, 2
    for _ in range(8 * m.size):
        for k in range(8):
            j = (d + 6 + k) % 8
            q = (p[0] + arah[j][0], p[1] + arah[j][1])
            if m[q]:
                p, d = q, j
                break
        else:
            break
        if p == awal:
            break
        titik.append(p)
    return np.array([(x - 1, y - 1) for y, x in titik], float)


def poligon(m):
    """Titik-titik tepi satu bingkai. Bentuk yang hampir cembung memakai selubung cembung,
    supaya gigitan akibat bagian foto yang sewarna latar tertutup."""
    ys, xs = np.nonzero(m & ~ndimage.binary_erosion(m))
    sudut = np.vstack([np.column_stack([xs + dx, ys + dy]) for dx in (0, 1) for dy in (0, 1)]).astype(float)
    h = ConvexHull(sudut)
    eps = max(0.5, 0.0012 * max(m.shape))
    if m.sum() / h.volume >= 0.85:
        t = sudut[h.vertices]
    else:
        t = jejak_tepi(m)
    t = np.vstack([t, t[:1]])
    tengah = len(t) // 2
    return np.vstack([rdp(t[:tengah + 1], eps)[:-1], rdp(t[tengah:], eps)[:-1]])


def jalur_halus(titik, r):
    """Path SVG dari titik tepi, tiap belokan dilengkungkan supaya sudut tidak patah-patah."""
    t, n, d = np.array(titik, float), len(titik), []
    for i in range(n):
        v = t[i]
        masuk, keluar = t[i - 1] - v, t[(i + 1) % n] - v
        a, b = (v + e * min(0.5, r / (np.hypot(*e) or 1)) for e in (masuk, keluar))
        d.append(f"{'L' if d else 'M'}{a[0]:.1f} {a[1]:.1f} Q{v[0]:.1f} {v[1]:.1f} {b[0]:.1f} {b[1]:.1f}")
    return " ".join(d) + "Z"


def gambar_mask(data, skala):
    """Mask (L) dari data bentuk, dengan anti-alias."""
    w, h = data["viewBox"]
    besar = Image.new("L", (round(w * skala * 3), round(h * skala * 3)), 0)
    d = ImageDraw.Draw(besar)
    for j in data["jendela"]:
        d.polygon([(x * skala * 3, y * skala * 3) for x, y in j["titik"]], fill=255)
    return besar.resize((round(w * skala), round(h * skala)), Image.LANCZOS)


def letak(x, y):
    """Titik (0-1) menjadi kata: 'kiri bawah', 'tengah', dst."""
    k = "kiri" if x < 0.38 else "kanan" if x > 0.62 else ""
    b = "atas" if y < 0.38 else "bawah" if y > 0.62 else ""
    return f"{k} {b}".strip() or "tengah"


def hiasan_referensi(arr, gabung, abaikan_px, hitam_putih, latar):
    """Stiker/lencana/kilau di referensi: dicatat supaya TIDAK disalin."""
    H, W = gabung.shape
    daftar, sudah = [], np.zeros_like(gabung)
    for s in abaikan_px:
        if s.any():
            daftar.append(s)
            sudah |= s
    if hitam_putih:  # di foto berwarna, warna tidak bisa dipakai mencari stiker
        warna = (arr.max(axis=2) - arr.min(axis=2) > 60) & ~sudah
    else:
        warna = (np.abs(arr - latar).max(axis=2) > 30) & ~ndimage.binary_dilation(gabung, iterations=4) & ~sudah
    lab, _ = ndimage.label(ndimage.binary_dilation(warna, iterations=max(1, round(0.035 * W))))
    for i, kotak in enumerate(ndimage.find_objects(lab), 1):
        m = (lab == i) & warna
        if m.sum() >= 0.001 * H * W:
            daftar.append(m)
    hasil = []
    for m in daftar:
        ys, xs = np.nonzero(m)
        jenuh = arr[m][(arr[m].max(axis=1) - arr[m].min(axis=1)) > 30]
        hex_ = "#%02x%02x%02x" % tuple(int(v) for v in np.median(jenuh, axis=0)) if len(jenuh) else "netral"
        hasil.append({"letak": letak(xs.mean() / W, ys.mean() / H),
                      "lebar": round((xs.max() - xs.min() + 1) / W * 100), "warna": hex_})
    return hasil


def celah(bingkai, lebar):
    """Celah tersempit antar bingkai, persen lebar komposisi."""
    jarak = []
    for i, m in enumerate(bingkai[:-1]):
        d = ndimage.distance_transform_edt(~m)
        jarak += [float(d[n].min()) for n in bingkai[i + 1:]]
    return round(min(jarak) / lebar * 100, 1) if jarak else 0


def arah_hadap_resep(teks, w):
    cermin = f'transform="matrix(-1 0 0 1 {w} 0)" di tiap <path> (bukan di <image> atau <svg>)'
    if teks in ("atas", "bawah"):
        return f"- Di referensi judul ada di {teks}. Kalau di hasil judul di samping, pilih arah yang membuka ke judul."
    dasar = teks if teks in ("kiri", "kanan") else "kiri"
    lain = "kanan" if dasar == "kiri" else "kiri"
    tebakan = "" if teks == dasar else " (TEBAKAN: judul tidak terlihat di referensi)"
    return (f"- Di referensi judul di {dasar}{tebakan}.\n"
            f"- Judul hasil di {dasar}: pakai bingkai apa adanya. JANGAN dicermin.\n"
            f"- Judul hasil di {lain}: cermin bingkainya, {cermin}.")


def tulis_resep(nama, data, ciri):
    """Instruksi jadi untuk agent: semua angka diukur, tidak ada yang perlu ditebak."""
    w, h = data["viewBox"]
    n = len(data["jendela"])
    baris = []
    for i, (j, isi) in enumerate(zip(data["jendela"], ciri["isi"]), 1):
        x, y, lw, lh = (round(v * 100) for v in j["kotak"])
        bulat = 0.72 <= isi <= 0.83 and 0.85 <= (lw * w) / (lh * h) <= 1.18
        bentuk = "lingkaran/oval" if bulat else "kotak bersudut bulat" if isi >= 0.95 else "sisi miring/lengkung"
        baris.append(f"| {i} | {x}% | {y}% | {lw}% | {lh}% | {bentuk} |")
    hiasan = "\n".join(f"- {s['letak']}, lebar ±{s['lebar']}%, warna {s['warna']}" for s in ciri["hiasan"]) \
        or "- tidak terdeteksi otomatis; lihat sendiri potongan referensinya"
    tone = "hitam putih (sudah ada `filter:grayscale(1)` di SVG)" if ciri["hitam_putih"] else "berwarna, ikuti referensi"
    teks = f"""# Resep hero "{nama}": SATU foto, {n} bingkai

Semua angka di sini diukur dari referensi. Ikuti; jangan ditebak ulang.
Kalau pekerjaan diserahkan ke agent lain, kirim berkas ini apa adanya.

## 1. Yang dipertahankan
- Satu foto dipotong {n} bingkai. Celah = latar halaman yang tembus ({data['latar']}), bukan garis di atas foto.
- Rasio komposisi {w / h:.2f} (lebar:tinggi). Celah tersempit ±{ciri['celah']}% lebar komposisi.
- Tone foto: {tone}.
- Kode siap tempel: {FOLDER / f'{nama}.svg'} (jangan menggambar ulang bentuknya).

| Bingkai | kiri | atas | lebar | tinggi | bentuk |
|---|---|---|---|---|---|
""" + "\n".join(baris) + f"""

## 2. Foto
- Subjek besar, tiap bingkai ada isinya, wajah utuh di dalam satu bingkai (tidak terbelah celah).
- Subjek menghadap judul atau ke depan. Membelakangi judul: ganti foto (jangan dibalik).
- Cek dulu: bingkai.py pratinjau --nama {nama} --foto <file> --fokus 50,30
- JANGAN membalik foto (scaleX(-1), rotateY): tulisan dan logo di foto jadi terbalik.

## Arah hadap: ikuti posisi judul, bukan selera
{arah_hadap_resep(data.get("teks"), w)}
- Lencana/ajakan di sisi yang dekat judul; motif di sisi luar. Tidak ada hiasan yang memisahkan judul dari foto.

## 3. Hiasan di referensi: JANGAN disalin bentuk dan isinya (warnanya boleh ikut tema)
{hiasan}

## 4. Sentuhanmu sendiri (wajib, minimal 2 jenis berbeda)
| jenis | isinya |
|---|---|
| motif | hiasan kecil berbentuk benda dari dunia proyek |
| lencana | tanda ajakan dengan bentuk lain dan isi dari proyek |
| garis | jalur, garis luar bergeser, atau coretan yang bercerita tentang proyek |
| tipografi | kata besar, teks melengkung, atau label tegak yang berinteraksi dengan bingkai |

Tambahan opsional: `bentuk` (lengkung atau radius dibedakan), `gerak` (bingkai masuk bergantian).
Mencerminkan bingkai BUKAN sentuhan.
- SVG inline, warna dari token, data-sentuhan="<nama>", di LUAR elemen data-slot, menempel di komposisi.
- Total menutupi foto di bawah 8%, tidak menutupi wajah. Lingkaran atau bintang polos tanpa arti proyek tidak dihitung.

## 5. Catat di .tema/bedah.json (entri slot_aset "{nama}") SEBELUM menulis kode
"perlakuan": "JENDELA",
"arah_hadap": "ke-teks" atau "depan" (isi setelah MELIHAT fotonya),
"sentuhan": [
  {{"nama": "...", "jenis": "motif", "dari_proyek": "...", "beda": "..."}},
  {{"nama": "...", "jenis": "lencana", "dari_proyek": "...", "beda": "..."}}
]

## 6. Buktikan
bingkai.py banding http://localhost:5173  (harus lolos), lalu lihat potretnya sendiri.
Saat menyerahkan: sebut satu kalimat apa yang sama dengan referensi dan apa sentuhanmu.
"""
    (FOLDER / f"{nama}-resep.md").write_text(teks, encoding="utf-8")
    return teks


def model_latar(arr, tengah, toleransi):
    """Latar di belakang kolase. Polos: warna median tepi. Gradasi halus: bidang miring yang dicocokkan ke tepi.
    Kembalikan (latar, porsi piksel tepi yang benar-benar latar)."""
    h, w = arr.shape[:2]
    tepi = np.zeros((h, w), bool)
    tepi[:3] = tepi[-3:] = tepi[:, :3] = tepi[:, -3:] = True
    yy, xx = np.nonzero(tepi)
    A, nilai = np.column_stack([np.ones(len(xx)), xx / w, yy / h]), arr[tepi]
    pakai = np.abs(nilai - tengah).max(axis=1) <= 40
    for _ in range(3):
        if pakai.sum() < 20:
            break
        koef = np.linalg.lstsq(A[pakai], nilai[pakai], rcond=None)[0]
        pakai = np.abs(A @ koef - nilai).max(axis=1) <= toleransi
    latar = tengah
    if pakai.sum() >= 20 and np.abs(koef[1:]).sum(axis=0).max() > toleransi:  # memang bergradasi
        gy, gx = np.mgrid[0:h, 0:w]
        latar = koef[0] + gx[..., None] / w * koef[1] + gy[..., None] / h * koef[2]
    cocok = np.abs(nilai - (latar[tepi] if latar.ndim == 3 else latar)).max(axis=1) <= toleransi
    return latar, float(cocok.mean())


def ambil(a):
    utuh = buka(a.referensi)
    W, H = utuh.size
    x0, y0 = (round(float(v) * s / 100) for v, s in zip(a.persen.split(",")[:2], (W, H)))
    arr = np.asarray(potong_persen(utuh, a.persen), int)
    tepi = np.concatenate([arr[:3].reshape(-1, 3), arr[-3:].reshape(-1, 3),
                           arr[:, :3].reshape(-1, 3), arr[:, -3:].reshape(-1, 3)])
    latar = np.array(rgb(a.latar)) if a.latar else np.median(tepi, axis=0)
    warna_latar, porsi = latar, 1.0
    if not a.latar:
        latar, porsi = model_latar(arr, latar, a.toleransi)
    depan = np.abs(arr - latar).max(axis=2) > a.toleransi
    stiker, abaikan_px = [], []
    for kotak in a.abaikan:  # stiker/lencana yang menempel pada bingkai
        x, y, w, h = (float(v) for v in kotak.split(","))
        s = np.zeros_like(depan)
        s[max(0, round(y * H / 100) - y0):max(0, round((y + h) * H / 100) - y0),
          max(0, round(x * W / 100) - x0):max(0, round((x + w) * W / 100) - x0)] = True
        depan &= ~s
        stiker.append(s)
        abaikan_px.append(s.copy())
    if a.abaikan_berwarna:  # kolase hitam putih: stiker dan bintang berwarna bukan bagian bingkai
        depan &= ~ndimage.binary_dilation((arr.max(axis=2) - arr.min(axis=2)) > 40, iterations=2)
    depan = ndimage.binary_fill_holes(depan)
    if a.pisah:
        depan = ndimage.binary_opening(depan, iterations=a.pisah)
    bingkai = komponen(depan)
    if not bingkai:
        raise SystemExit("Tidak ada bingkai terdeteksi. Cek --persen, --latar, atau turunkan --toleransi.")
    for s in stiker:  # kembalikan sudut bingkai yang tertutup stiker
        for m in bingkai:
            if (ndimage.binary_dilation(m, iterations=4) & s).any():
                ys, xs = np.nonzero(m)
                m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] |= s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

    gabung = np.logical_or.reduce(bingkai)
    ys, xs = np.nonzero(gabung)
    bx, by, bw, bh = xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    data = {"teks": a.teks, "viewBox": [int(bw), int(bh)], "latar": "#%02x%02x%02x" % tuple(int(v) for v in warna_latar), "jendela": []}
    for m in bingkai:
        t = poligon(m) - (bx, by)
        my, mx = np.nonzero(m)
        data["jendela"].append({
            "kotak": [round(float(v), 3) for v in ((mx.min() - bx) / bw, (my.min() - by) / bh,
                                                    (mx.max() - mx.min() + 1) / bw, (my.max() - my.min() + 1) / bh)],
            "titik": [[round(float(x), 1), round(float(y), 1)] for x, y in t]})

    bersih = gabung.copy()
    for s in abaikan_px:
        bersih &= ~s
    jenuh = arr.max(axis=2) - arr.min(axis=2)
    hitam_putih = bool(np.percentile(jenuh[bersih], 75) < 16)
    ciri = {"hitam_putih": hitam_putih, "celah": celah(bingkai, bw),
            "isi": [float(m.sum()) / ((np.ptp(np.nonzero(m)[0]) + 1) * (np.ptp(np.nonzero(m)[1]) + 1)) for m in bingkai],
            "hiasan": hiasan_referensi(arr, gabung, abaikan_px, hitam_putih, latar)}

    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{a.nama}.json").write_text(json.dumps(data), encoding="utf-8")
    tone = ' style="filter:grayscale(1)"' if hitam_putih else ""
    jalur = "\n".join(f'      <path d="{jalur_halus(j["titik"], 0.035 * max(bw, bh))}"/>' for j in data["jendela"])
    (FOLDER / f"{a.nama}.svg").write_text(
        f'<svg data-slot="{a.nama}" viewBox="0 0 {bw} {bh}" style="width:100%;height:auto" role="img" aria-label="ISI: deskripsi foto">\n'
        f'  <defs>\n    <clipPath id="jendela-{a.nama}">\n{jalur}\n    </clipPath>\n  </defs>\n'
        f'  <image href="ISI-FOTO.jpg" width="{bw}" height="{bh}" preserveAspectRatio="xMidYMid slice"\n'
        f'         clip-path="url(#jendela-{a.nama})"{tone}/>\n</svg>\n', encoding="utf-8")

    siluet = Image.new("L", (W, H), 255)
    siluet.paste(Image.fromarray(np.where(gabung, 0, 255).astype(np.uint8)), (x0, y0))
    siluet.crop((x0 + bx, y0 + by, x0 + bx + bw, y0 + by + bh)).save(FOLDER / f"{a.nama}-siluet.png")

    s = max(1, 900 / bw)
    peta = utuh.crop((x0 + bx, y0 + by, x0 + bx + bw, y0 + by + bh)).resize((round(bw * s), round(bh * s)), Image.LANCZOS)
    d = ImageDraw.Draw(peta)
    for i, j in enumerate(data["jendela"], 1):
        d.line([(x * s, y * s) for x, y in j["titik"] + j["titik"][:1]], fill=(255, 0, 80), width=3)
        x, y, w, h = j["kotak"]
        d.text(((x + w / 2) * bw * s, (y + h / 2) * bh * s), str(i), fill=(255, 0, 80), font_size=36, anchor="mm")
    peta.save(FOLDER / f"{a.nama}-peta.png")
    print(f"{len(bingkai)} bingkai. Rasio {bw / bh:.2f}. Buka {FOLDER / f'{a.nama}-peta.png'}: garis merah harus pas "
          f"di tiap bingkai.\nKode siap pakai: {FOLDER / f'{a.nama}.svg'}")
    if porsi < 0.5:
        print("\nPERINGATAN: latar di sekeliling kolase tidak polos, hasil ukur kemungkinan SALAH. Buka peta dan hitung "
              "bingkainya. Kalau tidak cocok, atur --persen, --latar, atau --toleransi; jangan lanjut dengan peta yang salah.")
    print(f"\nBACA DAN IKUTI RESEP INI ({FOLDER / f'{a.nama}-resep.md'}):\n\n" + tulis_resep(a.nama, data, ciri))


def pratinjau(a):
    data = json.loads((FOLDER / f"{a.nama}.json").read_text(encoding="utf-8"))
    w, h = data["viewBox"]
    s = max(1, 900 / w)
    ukuran = (round(w * s), round(h * s))
    foto = buka(a.foto)
    k = max(ukuran[0] / foto.width, ukuran[1] / foto.height)
    foto = foto.resize((max(ukuran[0], round(foto.width * k)), max(ukuran[1], round(foto.height * k))), Image.LANCZOS)
    fx, fy = (float(v) / 100 for v in a.fokus.split(","))
    x, y = round((foto.width - ukuran[0]) * fx), round((foto.height - ukuran[1]) * fy)
    hasil = Image.new("RGB", ukuran, data["latar"])
    hasil.paste(foto.crop((x, y, x + ukuran[0], y + ukuran[1])), (0, 0), gambar_mask(data, s))
    tujuan = FOLDER / f"{a.nama}-pratinjau.png"
    hasil.save(tujuan)
    print(f"{tujuan}: buka. Wajah dan tangan tidak boleh terbelah celah; kalau terbelah, geser --fokus atau ganti foto.")


# ---------- perbandingan dengan hasil ----------
def gaya_isolasi(sel, hitam, tanpa_anak=False):
    css = ("html,body{background:#fff!important}"
           "html::before,html::after,body::before,body::after{display:none!important}"
           "body *,*::before,*::after{visibility:hidden!important}"
           f"{sel},{sel} *{{visibility:visible!important}}{sel} *{{box-shadow:none!important}}{sel}{{box-shadow:none!important}}")
    if tanpa_anak:
        css += f"{sel} *{{visibility:hidden!important}}"
    if hitam:
        css += f"{sel}{{filter:brightness(0)!important}}"
    return css


def potret(hal, el, css=""):
    tag = hal.add_style_tag(content="*{animation:none!important;transition:none!important}body *{opacity:1!important}" + css)
    img = Image.open(io.BytesIO(el.screenshot())).convert("RGB")
    tag.evaluate("e => e.remove()")
    return img


def siluet(hal, el, sel, tanpa_anak=False):
    return np.asarray(potret(hal, el, gaya_isolasi(sel, True, tanpa_anak)).convert("L")) < 128


def batas(mask):
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def seragam(mask, ukuran):
    x0, y0, x1, y1 = batas(mask)
    return np.asarray(Image.fromarray((mask[y0:y1, x0:x1] * 255).astype(np.uint8)).resize(ukuran)) > 127


def iou(a, b):
    return float((a & b).sum()) / max(1, (a | b).sum())


def periksa_rencana(spek, mirip_persis=False):
    """Rencana sentuhan di bedah.json. Dilewati hanya kalau user memintanya."""
    if mirip_persis or spek.get("tanpa_sentuhan") or spek.get("tidak_dipakai"):
        return []
    nama, daftar, salah = spek.get("nama"), spek.get("sentuhan") or [], []
    for i, s in enumerate(daftar, 1):
        if not s.get("nama") or s.get("jenis") not in JENIS_ELEMEN + JENIS_BONUS:
            salah.append(f"{nama}: sentuhan {i}: isi 'nama' dan 'jenis' salah satu dari {JENIS_ELEMEN + JENIS_BONUS}")
        for kunci, arti in (("dari_proyek", "benda atau data proyek asalnya"), ("beda", "bedanya dari referensi")):
            if len(str(s.get(kunci, "")).strip(" .").split()) < 3:
                salah.append(f"{nama}: sentuhan {s.get('nama') or i}: isi '{kunci}' ({arti}, minimal 3 kata)")
    if len({s.get("jenis") for s in daftar} & set(JENIS_ELEMEN)) < 2:
        salah.append(f"{nama}: hasil masih copas referensi. Tambah minimal 2 'sentuhan' beda jenis "
                     f"({', '.join(JENIS_ELEMEN)}); lihat references/hero-jendela.md")
    return salah


def cek_sentuhan(hal, sel, spek, mirip_persis=False):
    """Sentuhan yang direncanakan benar-benar tampak, di luar slot foto, dan menempel di komposisi."""
    salah = periksa_rencana(spek, mirip_persis)
    if mirip_persis or spek.get("tanpa_sentuhan"):
        return salah
    for s in spek.get("sentuhan") or []:
        if not s.get("nama") or s.get("jenis") not in JENIS_ELEMEN:
            continue
        keadaan = hal.evaluate("""({sel, nama}) => {
            const slot = document.querySelector(sel), a = slot.getBoundingClientRect();
            const tampak = [...document.querySelectorAll(`[data-sentuhan="${nama}"]`)].filter(e => {
              const r = e.getBoundingClientRect();
              return e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) && r.width >= 12 && r.height >= 12; });
            if (!tampak.length) return 'tidak ada atau tidak tampak di hasil';
            if (tampak.some(e => slot.contains(e))) return 'ada di dalam elemen data-slot; jadikan elemen saudara di luarnya';
            const dx = a.width * 0.25, dy = a.height * 0.25;
            return tampak.some(e => { const r = e.getBoundingClientRect();
              return r.right > a.left - dx && r.left < a.right + dx && r.bottom > a.top - dy && r.top < a.bottom + dy; })
              ? '' : 'jauh dari komposisi foto'; }""", {"sel": sel, "nama": s["nama"]})
        if keadaan:
            salah.append(f"{spek.get('nama')}: sentuhan '{s['nama']}' {keadaan}")
    return salah


def foto_dicermin(el):
    """True kalau fotonya (bukan bentuk bingkainya) dibalik lewat transform/scale."""
    return el.evaluate("""e => {
        const gambar = [e, ...e.querySelectorAll('*')].filter(n => n.tagName === 'IMG'
          || n.tagName.toLowerCase() === 'image' || /url\\(/.test(getComputedStyle(n).backgroundImage));
        const tanda = n => {
          const s = getComputedStyle(n); let t = 1;
          if (s.transform !== 'none') { const m = new DOMMatrix(s.transform); t *= Math.sign(m.a * m.d - m.b * m.c) || 1; }
          else if (n.transform && n.transform.baseVal && n.transform.baseVal.numberOfItems) {
            const m = n.transform.baseVal.consolidate().matrix; t *= Math.sign(m.a * m.d - m.b * m.c) || 1; }
          if (s.scale && s.scale !== 'none') { const [x, y = x] = s.scale.split(' ').map(Number); t *= Math.sign(x * y) || 1; }
          return t;
        };
        return gambar.some(n => { let t = 1; for (let p = n; p; p = p.parentElement) t *= tanda(p); return t < 0; });
    }""")


def posisi_judul(hal, sel):
    """Di sisi mana judul (h1 satu section, kalau tidak ada h1 pertama) terhadap kolase hasil."""
    return hal.evaluate("""sel => {
        const slot = document.querySelector(sel), a = slot.getBoundingClientRect();
        const tampak = h => h.checkVisibility({checkVisibilityCSS: true}) && h.getBoundingClientRect().width > 1;
        const sec = slot.closest('[data-section]');
        const h = [...(sec?.querySelectorAll('h1,h2') || [])].find(tampak) || [...document.querySelectorAll('h1')].find(tampak);
        if (!h) return null;
        const r = document.createRange(); r.selectNodeContents(h); const t = r.getBoundingClientRect();
        const dx = (t.left + t.right) / 2 - (a.left + a.right) / 2;
        if (Math.abs(dx) > a.width * 0.45) return dx < 0 ? 'kiri' : 'kanan';
        return t.top + t.height / 2 < a.top + a.height / 2 ? 'atas' : 'bawah'; }""", sel)


def arah_wajib(teks_ref, teks_hasil):
    """'sama' / 'cermin' kalau posisi judul menentukan arah bingkai; None kalau tidak."""
    dasar = "kiri" if teks_ref in (None, "tidak-ada") else teks_ref
    if dasar not in ("kiri", "kanan") or teks_hasil not in ("kiri", "kanan"):
        return None
    return "sama" if dasar == teks_hasil else "cermin"


def cek_jendela(hal, el, sel, nama):
    salah, ingat = [], []
    berkas = FOLDER / f"{nama}-siluet.png"
    if not berkas.exists():
        return [f"{nama}: belum ada bentuk referensi. Jalankan bingkai.py ambil ... --nama {nama} --teks <sisi judul>"], ingat

    sumber = el.evaluate("""e => [e, ...e.querySelectorAll('*')].flatMap(n => {
        const h = [];
        if (n.tagName === 'IMG') h.push(n.currentSrc || n.src);
        if (n.tagName.toLowerCase() === 'image') h.push(n.getAttribute('href') || n.getAttribute('xlink:href'));
        const m = getComputedStyle(n).backgroundImage.match(/url\\(["']?(.*?)["']?\\)/);
        if (m) h.push(m[1]);
        return h; })""")
    if not sumber:
        ingat.append(f"{nama}: belum ada foto di dalam bingkai")
    elif len(sumber) > 1:
        salah.append(f"{nama}: ada {len(sumber)} elemen gambar. Referensi = SATU foto yang menyambung: pakai satu <image>/<img> "
                     f"yang dipotong clipPath/mask, jangan satu gambar per kotak")

    if foto_dicermin(el):
        salah.append(f"{nama}: foto dicermin/dibalik (tulisan di foto jadi terbalik). Cermin bentuk bingkainya saja, "
                     f"di <path> clipPath")

    ref = np.asarray(Image.open(berkas).convert("L")) < 128
    hasil = siluet(hal, el, sel)
    if batas(hasil) is None:
        return salah + [f"{nama}: tidak ada yang tergambar"], ingat
    x0, y0, x1, y1 = batas(hasil)
    rasio_ref, rasio = ref.shape[1] / ref.shape[0], (x1 - x0) / (y1 - y0)
    ukuran = (600, round(600 / rasio_ref))
    r, h = seragam(ref, ukuran), seragam(hasil, ukuran)
    kr, kh = komponen(r), komponen(h)

    def cocok(daftar):
        sisa, nilai = list(kh), []
        for m in sorted(daftar, key=lambda m: -m.sum()):
            i = max(range(len(sisa)), key=lambda i: iou(m, sisa[i]), default=None)
            nilai.append(iou(m, sisa.pop(i)) if i is not None else 0.0)
        return nilai

    lurus, cermin = cocok(kr), cocok([np.fliplr(m) for m in kr])
    bentuk_json = FOLDER / f"{nama}.json"
    teks_ref = json.loads(bentuk_json.read_text(encoding="utf-8")).get("teks") if bentuk_json.exists() else None
    judul = posisi_judul(hal, sel)
    wajib = arah_wajib(teks_ref, judul)
    arah_salah = False
    if wajib:  # arah bingkai ditentukan posisi judul
        nilai, lawan = (lurus, cermin) if wajib == "sama" else (cermin, lurus)
        arah_salah = np.mean(lawan) > np.mean(nilai) + 0.05
    else:
        nilai = max(lurus, cermin, key=sum)
    if arah_salah:
        salah.append(f"{nama}: judul di {judul}, bingkai membelakangi judul. "
                     + ("Hapus cerminannya, pakai bingkai apa adanya" if wajib == "sama"
                        else "Cermin bentuk bingkainya (transform di tiap <path>), fotonya jangan"))
    if len(kr) != len(kh):
        salah.append(f"{nama}: referensi {len(kr)} bingkai, hasil {len(kh)}")
    if abs(rasio / rasio_ref - 1) > 0.2:
        salah.append(f"{nama}: rasio komposisi {rasio:.2f}, referensi {rasio_ref:.2f}")
    if not arah_salah and (min(nilai) < 0.55 or np.mean(nilai) < 0.65):
        salah.append(f"{nama}: letak/ukuran/bentuk bingkai meleset (kecocokan per bingkai "
                     f"{', '.join(f'{v:.0%}' for v in nilai)}). Pakai path dari .tema/bingkai/{nama}.svg")

    # elemen lain yang menutupi foto (garis "hiasan" yang sebenarnya celah, card melayang)
    normal = np.asarray(potret(hal, el), int)
    sendiri = np.asarray(potret(hal, el, gaya_isolasi(sel, False)), int)
    if normal.shape == sendiri.shape and normal.shape[:2] == hasil.shape:
        tertutup = ((np.abs(normal - sendiri).max(axis=2) > 25) & ndimage.binary_erosion(hasil, iterations=2)).sum()
        if tertutup / hasil.sum() > 0.08:
            salah.append(f"{nama}: {tertutup / hasil.sum():.0%} foto tertutup elemen lain. Celah antar bingkai adalah "
                         f"latar yang tembus, bukan garis yang ditaruh di atas foto")

    FOLDER.mkdir(parents=True, exist_ok=True)
    banding = Image.new("L", (ukuran[0] * 2 + 40, ukuran[1]), 255)
    for i, m in enumerate((r, h)):
        banding.paste(Image.fromarray(np.where(m, 0, 255).astype(np.uint8)), (i * (ukuran[0] + 40), 0))
    banding.save(FOLDER / f"{nama}-banding.png")
    return salah, ingat


def ukuran_timbul(subjek, alas):
    """Posisi subjek relatif terhadap alas, dari dua kotak (x0, y0, x1, y1)."""
    w, h = alas[2] - alas[0], alas[3] - alas[1]
    return {"geser": ((subjek[0] + subjek[2]) - (alas[0] + alas[2])) / 2 / w,
            "lebar": (subjek[2] - subjek[0]) / w,
            "keluar_atas": (alas[1] - subjek[1]) / h,
            "keluar_bawah": (subjek[3] - alas[3]) / h}


def cek_timbul(hal, el, sel, spek):
    nama, salah = spek["nama"], []
    try:
        ref_img = buka(spek["_referensi"])
        W, H = ref_img.size

        def px(teks):
            x, y, w, h = (float(v) for v in teks.split(","))
            return x * W / 100, y * H / 100, (x + w) * W / 100, (y + h) * H / 100
        ref = ukuran_timbul(px(spek["subjek"]), px(spek["alas"]))
    except (KeyError, ValueError, OSError):
        return [f"{nama}: isi 'alas' dan 'subjek' (x,y,lebar,tinggi persen gambar referensi) di slot_aset"], []
    sel_alas = f'[data-alas="{nama}"]'
    alas = hal.query_selector(sel_alas)
    if not alas:
        return [f"{nama}: belum ada elemen bentuk di belakang foto dengan data-alas=\"{nama}\""], []

    def kotak(e, s, tanpa_anak=False):
        m = siluet(hal, e, s, tanpa_anak)
        if batas(m) is None:
            return None, m
        e.scroll_into_view_if_needed()
        b = e.bounding_box()
        x0, y0, x1, y1 = batas(m)
        sy = hal.evaluate("scrollY")
        return (b["x"] + x0, b["y"] + sy + y0, b["x"] + x1, b["y"] + sy + y1), m

    ks, ms = kotak(el, sel)
    ka, ma = kotak(alas, sel_alas, True)
    if not ks or not ka:
        return [f"{nama}: foto atau alas tidak tergambar"], []
    x0, y0, x1, y1 = batas(ms)
    if ms[y0:y1, x0:x1].mean() > 0.93:
        salah.append(f"{nama}: foto masih berbentuk kotak penuh. Hapus latarnya dulu (hapus_latar.py)")
    hasil = ukuran_timbul(ks, ka)
    ket = {"geser": ("posisi mendatar terhadap tengah alas", 0.1), "lebar": ("lebar subjek dibanding alas", 0.25 * ref["lebar"]),
           "keluar_atas": ("bagian yang menyembul di atas", 0.12), "keluar_bawah": ("bagian yang melewati bawah", 0.1)}
    for k, (label, tol) in ket.items():
        if abs(hasil[k] - ref[k]) > tol or (k == "keluar_atas" and ref[k] > 0.05 and hasil[k] < 0.03):
            salah.append(f"{nama}: {label} {hasil[k]:+.0%}, referensi {ref[k]:+.0%}")
    x0, y0, x1, y1 = batas(ma)
    isi, rasio = ma[y0:y1, x0:x1].mean(), (x1 - x0) / (y1 - y0)
    bentuk = spek.get("alas_bentuk")
    if bentuk == "bulat" and not (0.72 <= isi <= 0.84 and 0.85 <= rasio <= 1.18):
        salah.append(f"{nama}: alas di referensi lingkaran, di hasil bukan")
    if bentuk == "kotak" and isi < 0.88:
        salah.append(f"{nama}: alas di referensi kotak, di hasil bukan")
    return salah, []


def periksa_halaman(hal, slot, referensi, mirip_persis=False):
    """Dipakai juga oleh cek_wadah.py. Kembalikan (masalah, ingat, nama slot yang ditemukan)."""
    salah, ingat, ada = [], [], set()
    for nama, spek in slot.items():
        if spek.get("perlakuan") not in ("JENDELA", "TIMBUL"):
            continue
        sel = f'[data-slot="{nama}"]'
        el = hal.query_selector(sel)
        if not el or not el.is_visible():
            continue
        ada.add(nama)
        if spek["perlakuan"] == "JENDELA":
            el.scroll_into_view_if_needed()
            hal.wait_for_timeout(600)
            salah += cek_sentuhan(hal, sel, spek, mirip_persis)
            if spek.get("arah_hadap") not in ("ke-teks", "depan"):
                salah.append(f"{nama}: lihat fotonya, lalu isi 'arah_hadap' dengan 'ke-teks' atau 'depan'. "
                             f"Kalau subjek membelakangi judul, ganti fotonya")
        if spek.get("sengaja_beda"):
            ingat.append(f"{nama}: bentuk sengaja beda ({spek['sengaja_beda']})")
            continue
        el.scroll_into_view_if_needed()
        hal.wait_for_timeout(600)
        if spek["perlakuan"] == "JENDELA":
            s, i = cek_jendela(hal, el, sel, nama)
        else:
            s, i = cek_timbul(hal, el, sel, {**spek, "_referensi": referensi})
        salah += s
        ingat += i
    return salah, ingat, ada


def banding(a):
    from playwright.sync_api import sync_playwright
    bedah = json.loads(Path(a.bedah).read_text(encoding="utf-8"))
    slot = {s["nama"]: s for s in bedah.get("slot_aset", [])
            if s.get("perlakuan") in ("JENDELA", "TIMBUL") and not s.get("tidak_dipakai")}
    if not slot:
        return print("Tidak ada slot JENDELA/TIMBUL di bedah.json.")
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        hal = br.new_page(viewport={"width": a.lebar, "height": 900}, reduced_motion="reduce")
        hal.goto(a.url, wait_until="load")
        salah, ingat, ada = periksa_halaman(hal, slot, bedah.get("referensi"), bedah.get("mirip_persis"))
        br.close()
    salah += [f"slot '{n}' tidak ada atau tidak tampak di hasil" for n in slot if n not in ada]
    if ingat:
        print("PERIKSA LAGI:\n- " + "\n- ".join(ingat))
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("Bentuk cocok dengan referensi dan syarat sentuhan terpenuhi. Nilai bagus-tidaknya tetap dilihat dari potret.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="perintah", required=True)
    s = sub.add_parser("ambil")
    s.add_argument("referensi")
    s.add_argument("--persen", required=True, help="area kolase saja: x,y,lebar,tinggi, latar polos di sekelilingnya")
    s.add_argument("--nama", required=True, help="nama slot di bedah.json")
    s.add_argument("--teks", required=True, choices=["kiri", "kanan", "atas", "bawah", "tidak-ada"],
                   help="LIHAT referensi: judul ada di sisi mana terhadap kolase")
    s.add_argument("--latar", help="warna latar hex; bawaan: median tepi area")
    s.add_argument("--toleransi", type=int, default=4)
    s.add_argument("--abaikan-berwarna", action="store_true", help="foto hitam putih: buang stiker/bintang berwarna")
    s.add_argument("--pisah", type=int, default=1, help="naikkan kalau dua bingkai terbaca menyatu; 0 untuk celah tipis")
    s.add_argument("--abaikan", action="append", default=[], help="x,y,lebar,tinggi stiker yang menempel; boleh berulang")
    s = sub.add_parser("pratinjau")
    s.add_argument("--nama", required=True)
    s.add_argument("--foto", required=True)
    s.add_argument("--fokus", default="50,50")
    s = sub.add_parser("banding")
    s.add_argument("url")
    s.add_argument("--bedah", default=".tema/bedah.json")
    s.add_argument("--lebar", type=int, default=1440)
    a = p.parse_args()
    {"ambil": ambil, "pratinjau": pratinjau, "banding": banding}[a.perintah](a)


if __name__ == "__main__":
    main()
