"""Fungsi bersama untuk script reverse-design-alchemy."""
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image, ImageOps

# Agent biasanya menangkap keluaran lewat pipa; di Windows pipa memakai cp1252 dan print() bisa gagal.
for _aliran in (sys.stdout, sys.stderr):
    if hasattr(_aliran, "reconfigure"):
        _aliran.reconfigure(encoding="utf-8", errors="replace")

KELUARAN = Path(".tema")

# gaya penekanan kata (references/penekanan.md); bentuk buatan sendiri memakai nama kustom-<nama>
GAYA_TEKAN = ("blok", "jajargenjang", "pil", "stiker", "sapuan", "stabilo", "sudut", "garis", "gelombang",
              "warna", "huruf", "kontur", "gradasi", "tangan-garis", "tangan-lingkaran", "tangan-kotak",
              "tangan-stabilo", "tangan-kurung", "tangan-coret")


def gaya_tekan_sah(gaya):
    return isinstance(gaya, str) and (gaya in GAYA_TEKAN or bool(re.fullmatch(r"kustom-[a-z0-9-]+", gaya)))

_skill, _di = Path(__file__).resolve().parent.parent, Path.cwd().resolve()
if _di == _skill or _skill in _di.parents:
    raise SystemExit("Jangan jalankan script dari dalam folder skill. Pindah ke folder project: keluaran disimpan di sana.")


def buka(path):
    img = ImageOps.exif_transpose(Image.open(path))
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        putih = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(putih, rgba).convert("RGB")
    return img.convert("RGB")


def potong_persen(img, persen):
    if not persen:
        return img
    try:
        x, y, w, h = (float(v) for v in persen.split(","))
    except ValueError:
        raise SystemExit("--persen harus berbentuk x,y,lebar,tinggi (0-100)")
    W, H = img.size
    kotak = (max(0, round(x * W / 100)), max(0, round(y * H / 100)),
             min(W, round((x + w) * W / 100)), min(H, round((y + h) * H / 100)))
    if kotak[2] - kotak[0] < 8 or kotak[3] - kotak[1] < 8:
        raise SystemExit("Kotak terlalu kecil atau di luar gambar")
    return img.crop(kotak)


def simpan(img, nama):
    KELUARAN.mkdir(exist_ok=True)
    tujuan = KELUARAN / f"{nama}.png"
    img.save(tujuan)
    return tujuan


def label_gambar(path):
    """Nama folder keluaran: folder induk + nama file, supaya potret antar halaman tidak saling menimpa."""
    p = Path(path).resolve()
    mentah = f"{p.parent.name}-{p.stem}" if p.parent.name else p.stem
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in mentah).strip("-") or "gambar"


def nama_halaman(daftar_url):
    """Pasangkan tiap URL dengan nama folder yang unik."""
    dipakai = set()
    for url in daftar_url:
        u = urlparse(url)
        mentah = "-".join(x for x in (u.path, u.query, u.fragment) if x)
        mentah = mentah.replace(".html", "")
        dasar = "".join(c if c.isalnum() else "-" for c in mentah).strip("-") or "beranda"
        nama, n = dasar, 2
        while nama in dipakai:
            nama, n = f"{dasar}-{n}", n + 1
        dipakai.add(nama)
        yield url, nama


def rgb(teks):
    """'#RGB' atau '#RRGGBB' menjadi (r, g, b); None kalau bukan warna hex."""
    t = str(teks or "").strip().lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    try:
        return tuple(int(t[i:i + 2], 16) for i in (0, 2, 4)) if len(t) == 6 else None
    except ValueError:
        return None


def _lab(c):
    r, g, b = [((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10.31 else v / 255 / 12.92 for v in c[:3]]
    xyz = ((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b,
           (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883)
    x, y, z = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in xyz]
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def jarak_warna(a, b):
    """Jarak warna menurut mata (CIE76). Di bawah ~10 terlihat sewarna."""
    return sum((i - j) ** 2 for i, j in zip(_lab(a), _lab(b))) ** 0.5
