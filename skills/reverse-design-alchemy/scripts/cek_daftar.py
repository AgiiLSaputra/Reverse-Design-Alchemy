"""Tolak daftar periksa di TEMA.md yang masih bolong, terlalu umum, atau melewatkan potongan."""
import argparse, json, re, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from umum import gaya_tekan_sah  # impor umum juga menolak dijalankan dari folder skill

UMUM = {"", "-", "—", "ok", "oke", "mirip", "kurang mirip", "beda", "beda sedikit", "sudah sesuai", "sesuai", "sama"}
KOLOM_FOTO = ["Foto", "Warna dan tone", "Bentuk potongan", "Bingkai dan bayangan", "Lapisan di atasnya",
              "Posisi subjek", "Arah cahaya", "Di hasil", "Alasan atau perbaikan"]


def bagian(teks, judul):
    m = re.search(rf"^##\s+{re.escape(judul)}\s*$(.*?)(?=^##\s|\Z)", teks, re.M | re.S)
    return m.group(1) if m else None


def baris_tabel(isi):
    baris = [b.strip() for b in isi.splitlines() if b.strip().startswith("|")]
    baris = [b for b in baris if not re.fullmatch(r"[|:\-\s]+", b)]
    return [[s.strip() for s in b.strip("|").split("|")] for b in baris[1:]]  # baris 1 = judul kolom


def nomor(sel):
    hasil = set()
    for a, b in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", sel):
        hasil.update(range(int(a), int(b or a) + 1))
    return hasil


def kabur(sel):
    return sel.lower().strip(" .") in UMUM or len(sel.split()) < 3


def benar_polos(berkas):
    """Potongan polos: hampir semua pikselnya satu warna."""
    img = Image.open(berkas).convert("RGB")
    img.thumbnail((300, 300), Image.NEAREST)
    latar = Image.new("RGB", img.size, tuple(int(v) for v in ImageStat.Stat(img).median))
    hist = ImageChops.difference(img, latar).convert("L").histogram()
    return sum(hist[21:]) / sum(hist) < 0.005


def cek_hasil(di_mana, status, alasan, salah):
    s = status.lower()
    if not s.startswith(("sama", "beda", "sengaja")):
        salah.append(f"{di_mana}: kolom hasil harus 'sama', 'beda', atau 'sengaja tidak dipakai'")
    elif not s.startswith("sama") and kabur(alasan):
        salah.append(f"{di_mana}: sebutkan bedanya atau alasannya secara spesifik (minimal 3 kata)")


def baca_json(jalur):
    try:
        return json.loads(Path(jalur).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def cek_font_dan_penekanan():
    """Font harus hasil pengukuran, dan gaya penekanan harus diputuskan dari referensi."""
    token = baca_json(".tema/token.json")
    if token is None:
        return [".tema/token.json belum ada atau bukan JSON yang sah"]
    salah, font = [], baca_json(".tema/font.json") or {}
    bedah = baca_json(".tema/bedah.json") or {}
    contoh = [t for t in bedah.get("penekanan") or [] if not t.get("sengaja_beda")]
    wajib = ["judul", "isi"] + (["aksen"] if any(t.get("bentuk") == "huruf" for t in contoh) else [])
    for peran in wajib:
        if peran not in font:
            salah.append(f"font peran '{peran}' belum dicocokkan: jalankan cocok_font.py cari (references/font.md)")
    dipakai = {str(f).lower() for f in token.get("font") or []}
    for peran, c in font.items():
        if str(c.get("font", "")).lower() not in dipakai:
            salah.append(f"token.json 'font' tidak memuat '{c.get('font')}' (hasil pencocokan peran {peran})")

    gaya = token.get("penekanan")
    if not isinstance(gaya, list):
        return salah + ["token.json 'penekanan' belum diisi (references/penekanan.md); [] kalau tanpa penekanan"]
    salah += [f"token.json 'penekanan': gaya '{g}' tidak dikenal" for g in gaya if not gaya_tekan_sah(g)]
    if len(str(token.get("penekanan_alasan", "")).split()) < 5:
        salah.append("token.json 'penekanan_alasan': sebut apa di referensi atau desain yang membuat gaya itu cocok")
    for t in contoh:
        if t.get("bentuk") not in gaya:
            salah.append(f"referensi memakai penekanan '{t.get('bentuk')}' tetapi tidak ada di token.json 'penekanan'")
    return salah


def cek_bukti(tahap, teks):
    """Bedah elemen (tahap analisis) atau hasil pencocokan tema (tahap hasil) harus ada dan lolos."""
    salah = []
    if tahap == "analisis":
        from cek_bedah import periksa
        salah += periksa()[0]
        salah += cek_font_dan_penekanan()
        if not (bagian(teks, "Arahan gambar") or "").strip():
            salah.append("bagian 'Arahan gambar' belum ada (kalau proyek tanpa gambar, tulis: Tidak perlu gambar.)")
        return salah
    hasil, bedah = Path(".tema/cocok/hasil.json"), Path(".tema/bedah.json")
    if not hasil.exists():
        return ["tema belum dicocokkan: jalankan cocok_tema.py dulu"]
    if bedah.exists() and bedah.stat().st_mtime > hasil.stat().st_mtime:
        salah.append("bedah.json berubah setelah pencocokan terakhir: jalankan cocok_tema.py lagi")
    if not json.loads(hasil.read_text(encoding="utf-8")).get("lolos"):
        salah.append("cocok_tema.py belum lolos: lihat .tema/cocok/banding-tema.png")
    return salah


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tema", default="TEMA.md")
    p.add_argument("--tahap", choices=["analisis", "hasil"], required=True)
    p.add_argument("--lembar", action="append", default=[],
                   help="folder potongan referensi (.tema/lembar/...), untuk cek tidak ada yang terlewat")
    a = p.parse_args()
    teks = Path(a.tema).read_text(encoding="utf-8")
    salah = cek_bukti(a.tahap, teks)

    isi = bagian(teks, "Daftar periksa referensi")
    baris = baris_tabel(isi) if isi else []
    if not baris:
        salah.append("tabel 'Daftar periksa referensi' belum ada atau kosong")
    tercatat, dirinci, ditulis_polos = set(), set(), set()
    for i, r in enumerate(baris, 1):
        r += [""] * (4 - len(r))
        di = f"periksa referensi baris {i}"
        no, polos = nomor(r[0]), r[1].lower().strip(" .") == "polos"
        tercatat |= no
        (ditulis_polos if polos else dirinci).update(no)
        if not no:
            salah.append(f"{di}: nomor potongan kosong")
        if len(no) > 4 and not polos:
            salah.append(f"{di}: satu baris paling banyak 4 potongan, pecah barisnya")
        if not polos and kabur(r[1]):
            salah.append(f"{di}: detail terlalu pendek (tulis 'polos' kalau memang hanya latar)")
        if a.tahap == "hasil" and not polos:
            cek_hasil(di, r[2], r[3], salah)

    for folder in a.lembar:
        ada = {int(f.stem) for f in Path(folder).glob("*.png") if f.stem.isdigit()}
        if not ada:
            salah.append(f"{folder}: tidak ada potongan, jalankan lembar.py dulu")
        elif ada - tercatat:
            salah.append("potongan belum dicatat: " + ", ".join(map(str, sorted(ada - tercatat))))
        berisi = [n for n in sorted(ada & (ditulis_polos - dirinci))
                  if not benar_polos(Path(folder) / f"{n:02d}.png")]
        if berisi:
            salah.append("potongan ditulis polos padahal ada isinya: " + ", ".join(map(str, berisi)))

    isi = bagian(teks, "Daftar periksa foto")
    if isi is None:
        salah.append("bagian 'Daftar periksa foto' belum ada (kalau tanpa foto, tulis: Tidak ada foto di referensi.)")
    elif "tidak ada foto di referensi" not in isi.lower():
        baris = baris_tabel(isi)
        if not baris:
            salah.append("tabel 'Daftar periksa foto' kosong")
        for i, r in enumerate(baris, 1):
            r += [""] * (len(KOLOM_FOTO) - len(r))
            di = f"periksa foto baris {i}"
            for kolom, sel in zip(KOLOM_FOTO[:7], r[:7]):
                if not sel:
                    salah.append(f"{di}: kolom '{kolom}' kosong (tulis 'tidak ada' atau 'tidak jelas')")
            if a.tahap == "hasil":
                cek_hasil(di, r[7], r[8], salah)

    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print(f"Daftar periksa lengkap (tahap {a.tahap}).")


if __name__ == "__main__":
    main()
