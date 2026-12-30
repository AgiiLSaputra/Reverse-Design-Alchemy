"""Inventaris aset raster dan SVG, dengan pratinjau transparansi yang diperbesar."""
import argparse
import io
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from hapus_latar import status_latar

try:
    import cairosvg
except Exception:  # SVG tetap masuk inventaris meski pratinjau tidak bisa dirender
    cairosvg = None

FORMAT_RASTER = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".avif", ".ico"}
FORMAT = FORMAT_RASTER | {".svg"}
LEWATI = {".git", "node_modules", "dist", "build", ".next", ".nuxt", ".tema", "__pycache__", ".venv", "venv"}


def warna_kotak(draw, kotak, ukuran=16):
    x1, y1, x2, y2 = kotak
    for y in range(y1, y2, ukuran):
        for x in range(x1, x2, ukuran):
            c = (235, 235, 235) if ((x - x1) // ukuran + (y - y1) // ukuran) % 2 == 0 else (205, 205, 205)
            draw.rectangle((x, y, min(x + ukuran - 1, x2), min(y + ukuran - 1, y2)), fill=c)


def nilai_latar(img):
    """Keadaan file sekarang. Perlu tidaknya dihapus ditentukan oleh slot di referensi (references/aset.md)."""
    if min(img.size) < 8:
        return "data terlalu kecil; periksa visual"
    status, _ = status_latar(img)
    return {"transparan": "file: sudah tanpa latar", "polos": "file: berlatar polos",
            "adegan": "file: berlatar adegan"}[status]


def jalur_tampil(path, akar):
    try:
        return path.relative_to(akar).as_posix()
    except ValueError:
        return str(path)


def ukuran_svg(root):
    def angka(nilai):
        cocok = re.match(r"\s*([0-9]*\.?[0-9]+)", str(nilai or ""))
        return float(cocok.group(1)) if cocok else None

    lebar, tinggi = angka(root.attrib.get("width")), angka(root.attrib.get("height"))
    view = root.attrib.get("viewBox", "").replace(",", " ").split()
    if (not lebar or not tinggi) and len(view) == 4:
        try:
            lebar = lebar or float(view[2])
            tinggi = tinggi or float(view[3])
        except ValueError:
            pass
    return (round(lebar) if lebar else None, round(tinggi) if tinggi else None)


def info_svg(path, akar, folder_preview, nomor):
    import xml.etree.ElementTree as ET

    try:
        root = ET.parse(path).getroot()
        w, h = ukuran_svg(root)
        tag = lambda el: el.tag.rsplit("}", 1)[-1].lower()
        latar_penuh = False
        petunjuk = "tidak ditemukan rect latar penuh; tetap periksa visual"
        for el in list(root):
            if tag(el) != "rect":
                continue
            x = el.attrib.get("x", "0").strip()
            y = el.attrib.get("y", "0").strip()
            rw = el.attrib.get("width", "").strip()
            rh = el.attrib.get("height", "").strip()
            fill = el.attrib.get("fill", "").strip().lower()
            style = el.attrib.get("style", "").lower()
            if x in {"0", "0px"} and y in {"0", "0px"} and rw in {"100%", str(w), f"{w}px"} and rh in {"100%", str(h), f"{h}px"} and fill not in {"none", "transparent"}:
                latar_penuh = True
                petunjuk = "ada rect seukuran kanvas; periksa apakah ini background desain atau bagian ilustrasi"
                break
            if "fill:" in style and "fill:none" not in style.replace(" ", "") and rw == "100%" and rh == "100%":
                latar_penuh = True
                petunjuk = "style rect mungkin menjadi latar penuh; periksa visual"
                break
        hasil = {
            "file": jalur_tampil(path, akar),
            "format": "SVG",
            "ukuran_px": [w, h] if w and h else None,
            "rasio": round(w / h, 3) if w and h else None,
            "ukuran_file_kb": round(path.stat().st_size / 1024, 1),
            "status_alpha": "SVG mendukung transparansi; pastikan dengan pratinjau",
            "persen_transparan": None,
            "indikasi_tepi": petunjuk,
            "indikasi_latar_penuh": latar_penuh,
        }
        if cairosvg:
            try:
                png = cairosvg.svg2png(url=str(path), output_width=640)
                img = Image.open(io.BytesIO(png)).convert("RGBA")
                img.thumbnail((640, 420), Image.Resampling.LANCZOS)
                preview = folder_preview / f"svg-{nomor:04d}.png"
                preview.parent.mkdir(parents=True, exist_ok=True)
                img.save(preview)
                hasil["preview"] = str(preview)
            except Exception as exc:
                hasil["gagal_preview"] = str(exc)[:180]
        else:
            hasil["gagal_preview"] = "CairoSVG tidak tersedia; lihat file SVG langsung"
        return hasil
    except Exception as exc:
        return {"file": str(path), "format": "SVG", "gagal_dibaca": str(exc)[:240]}


def info_raster(path, akar):
    with Image.open(path) as sumber:
        if getattr(sumber, "n_frames", 1) > 1:
            sumber.seek(0)
        img = ImageOps.exif_transpose(sumber.copy())
        fmt = sumber.format or path.suffix.lstrip(".").upper()
        w, h = img.size
        ada_alpha = "A" in img.getbands() or "transparency" in sumber.info
        persen = 0.0
        if ada_alpha:
            alpha = img.convert("RGBA").getchannel("A")
            hist = alpha.histogram()
            persen = sum(hist[:255]) / max(1, w * h) * 100
        if persen > 0.001:
            status_alpha = "transparan sebagian atau penuh"
        elif ada_alpha:
            status_alpha = "kanal alpha ada, tetapi semua piksel opak"
        else:
            status_alpha = "tidak memiliki kanal alpha"
        return {
            "file": jalur_tampil(path, akar),
            "format": fmt,
            "ukuran_px": [w, h],
            "rasio": round(w / h, 3) if h else None,
            "ukuran_file_kb": round(path.stat().st_size / 1024, 1),
            "status_alpha": status_alpha,
            "persen_transparan": round(persen, 2),
            "indikasi_tepi": nilai_latar(img),
        }


def buka_preview(meta, akar):
    if "preview" in meta:
        return Image.open(meta["preview"]).convert("RGBA")
    if "ukuran_px" not in meta:
        return None
    path = akar / meta["file"]
    with Image.open(path) as sumber:
        if getattr(sumber, "n_frames", 1) > 1:
            sumber.seek(0)
        return ImageOps.exif_transpose(sumber.copy()).convert("RGBA")


def gambar_kontak(data, akar, folder, per_lembar=24, zoom=8):
    lebar, tinggi, kolom = 420, 300, 2
    area_w, area_h = lebar - 24, 212
    for awal in range(0, len(data), per_lembar):
        bagian = data[awal:awal + per_lembar]
        baris = (len(bagian) + kolom - 1) // kolom
        kanvas = Image.new("RGB", (kolom * lebar, baris * tinggi), (248, 248, 248))
        d = ImageDraw.Draw(kanvas)
        for i, meta in enumerate(bagian):
            x, y = (i % kolom) * lebar, (i // kolom) * tinggi
            area = (x + 12, y + 10, x + lebar - 12, y + 10 + area_h)
            warna_kotak(d, area)
            try:
                img = buka_preview(meta, akar)
                if img is not None:
                    skala = min(max(1, zoom), area_w / max(1, img.width), area_h / max(1, img.height))
                    ukuran = (max(1, round(img.width * skala)), max(1, round(img.height * skala)))
                    img = img.resize(ukuran, Image.Resampling.LANCZOS)
                    pos = (x + (lebar - img.width) // 2, y + 10 + (area_h - img.height) // 2)
                    kanvas.paste(img, pos, img)
            except Exception as exc:
                d.text((x + 18, y + 30), f"GAGAL PREVIEW: {str(exc)[:70]}", fill=(170, 0, 0))
            nama = meta.get("file", "aset tidak diketahui")
            if len(nama) > 62:
                nama = "…" + nama[-61:]
            d.text((x + 12, y + 230), nama, fill=(20, 20, 20))
            ukuran = meta.get("ukuran_px") or ["?", "?"]
            d.text((x + 12, y + 251), f"{ukuran[0]}×{ukuran[1]} px · {meta.get('status_alpha', meta.get('gagal_dibaca', ''))}", fill=(65, 65, 65))
            d.text((x + 12, y + 272), meta.get("indikasi_tepi", ""), fill=(90, 90, 90))
        nomor = awal // per_lembar + 1
        tujuan = folder / f"lembar-aset-{nomor:02d}.png"
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        kanvas.save(tujuan)
        print(tujuan)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jalur", nargs="+", help="folder atau file gambar; folder dipindai rekursif")
    p.add_argument("--keluaran", default=".tema/aset", help="folder keluaran (default: .tema/aset)")
    p.add_argument("--per-lembar", type=int, default=24, help="jumlah aset per lembar kontak")
    p.add_argument("--zoom", type=int, default=8, help="pembesaran maksimal aset kecil pada lembar kontak")
    a = p.parse_args()

    akar = Path.cwd().resolve()
    temukan = set()
    for masukan in a.jalur:
        path = Path(masukan)
        if not path.exists():
            print(f"PERINGATAN: jalur tidak ditemukan: {masukan}")
            continue
        if path.is_file():
            if path.suffix.lower() in FORMAT:
                temukan.add(path.resolve())
            continue
        for f in path.rglob("*"):
            if any(bagian in LEWATI for bagian in f.parts):
                continue
            if f.is_file() and f.suffix.lower() in FORMAT:
                temukan.add(f.resolve())

    files = sorted(temukan)
    if not files:
        p.error("tidak menemukan file gambar raster atau SVG yang didukung di jalur yang diberikan")

    folder = Path(a.keluaran)
    folder.mkdir(parents=True, exist_ok=True)
    folder_preview = folder / "preview-svg"
    data = []
    for nomor, f in enumerate(files, start=1):
        try:
            if f.suffix.lower() == ".svg":
                meta = info_svg(f, akar, folder_preview, nomor)
            else:
                meta = info_raster(f, akar)
        except Exception as exc:
            meta = {"file": str(f), "gagal_dibaca": str(exc)[:240]}
        data.append(meta)

    laporan = folder / "inventaris.json"
    laporan.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    layak_preview = [x for x in data if "ukuran_px" in x or "preview" in x]
    gambar_kontak(layak_preview, akar, folder, max(1, a.per_lembar), max(1, a.zoom))
    print(f"{len(data)} aset dicatat di {laporan}")
    print("CATATAN: ukuran, alpha, dan indikasi rect/sudut hanya petunjuk. Tindakan ditentukan oleh slot referensi yang akan diisi (references/aset.md).")


if __name__ == "__main__":
    main()
