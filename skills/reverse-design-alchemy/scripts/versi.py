"""Simpan, lihat, dan pulihkan versi folder tampilan (disimpan di .tema/versi)."""
import argparse, json, shutil, sys, time
from pathlib import Path
import umum  # noqa: F401  (menolak dijalankan dari folder skill)

GUDANG = Path(".tema/versi")
ABAIKAN = {"node_modules", ".git", ".tema", "dist", "build", ".next"}


def aman(nama):
    """Hanya folder atau file di dalam proyek, bukan proyek itu sendiri."""
    akar, t = Path.cwd().resolve(), Path(nama).resolve()
    if akar not in t.parents:
        sys.exit(f"'{nama}' harus berada di dalam folder proyek (bukan '.')")
    rel = t.relative_to(akar)
    if ABAIKAN & set(rel.parts):
        sys.exit(f"'{nama}' tidak boleh disimpan sebagai versi")
    if t.is_dir() and any(x.name in ABAIKAN or x.name.startswith(".env") for x in t.rglob("*")):
        sys.exit(f"'{nama}' berisi node_modules, .env, atau sejenisnya. Sebut folder yang lebih spesifik, mis. src")
    return rel


def semua():
    return sorted((d for d in GUDANG.glob("*") if (d / "info.json").exists()), key=lambda d: int(d.name))


def simpan(daftar, catatan):
    daftar = [aman(n) for n in daftar]
    hilang = [str(n) for n in daftar if not n.exists()]
    if hilang:
        sys.exit("Tidak ditemukan: " + ", ".join(hilang))
    nomor = int(semua()[-1].name) + 1 if semua() else 1
    tujuan = GUDANG / str(nomor)
    for n in daftar:
        ke = tujuan / "isi" / n
        ke.parent.mkdir(parents=True, exist_ok=True)
        if n.is_dir():
            shutil.copytree(n, ke)
        else:
            shutil.copy2(n, ke)
    info = {"waktu": time.strftime("%Y-%m-%d %H:%M"), "catatan": catatan,
            "daftar": [n.as_posix() for n in daftar]}
    (tujuan / "info.json").write_text(json.dumps(info), encoding="utf-8")
    print(f"Versi {nomor} disimpan")


def pulihkan(nomor):
    asal = GUDANG / str(nomor)
    if not (asal / "info.json").exists():
        sys.exit(f"Versi {nomor} tidak ada")
    daftar = json.loads((asal / "info.json").read_text(encoding="utf-8"))["daftar"]
    ada = [n for n in daftar if Path(n).exists()]
    if ada:
        simpan(ada, f"otomatis sebelum memulihkan versi {nomor}")
    for n in daftar:
        t, sumber = aman(n), asal / "isi" / n
        if t.is_dir():
            shutil.rmtree(t)
        t.parent.mkdir(parents=True, exist_ok=True)
        if sumber.is_dir():
            shutil.copytree(sumber, t)
        else:
            shutil.copy2(sumber, t)
    print(f"Versi {nomor} dipulihkan")


p = argparse.ArgumentParser(description=__doc__)
sub = p.add_subparsers(dest="aksi", required=True)
s = sub.add_parser("simpan")
s.add_argument("daftar", nargs="+")
s.add_argument("--catatan", default="")
sub.add_parser("daftar")
sub.add_parser("pulihkan").add_argument("nomor", type=int)
a = p.parse_args()

if a.aksi == "simpan":
    simpan(a.daftar, a.catatan)
elif a.aksi == "pulihkan":
    pulihkan(a.nomor)
else:
    for d in semua():
        i = json.loads((d / "info.json").read_text(encoding="utf-8"))
        print(d.name, i["waktu"], i["catatan"])
