"""Periksa .tema/bedah.json: semua jenis elemen sudah dibedah, dan warna yang ditulis benar-benar ada di referensi."""
import argparse, json, sys
from pathlib import Path
from umum import GAYA_TEKAN, KELUARAN, buka, gaya_tekan_sah, jarak_warna, label_gambar, potong_persen, rgb
import ganti_foto
from cek_state import periksa_kelompok
from ukur import ukur_bentuk
from tepi import cari_tepi
from bingkai import periksa_rencana

PERAN_KOTAK = ["header", "navigasi", "hero", "card", "button-utama", "button-kedua", "input", "badge", "footer"]
PERAN_LAIN = ["judul-section", "ikon", "gambar"]
PERAN = PERAN_KOTAK + PERAN_LAIN
BAYANGAN = {"tidak ada", "lembut", "keras"}
MATERIAL = {"padat", "kaca", "transparan", "lebur"}
LABEL = {"DIUKUR", "TERLIHAT", "TEBAKAN"}
ARAH_TEPI = {"terang-ke-gelap", "gelap-ke-terang"}
BENTUK_TEPI = {"lurus", "membulat", "miring", "lengkung", "gelombang"}
PERLAKUAN = {"LEPAS", "LEPAS_ALAS", "BINGKAI", "TEMBUS", "LATAR", "IKON", "JENDELA", "TIMBUL"}


def porsi_warna(img, warna, toleransi=6):
    """Bagian piksel (0-1) yang sewarna dengan `warna`."""
    if max(img.size) > 600:
        img = img.copy()
        img.thumbnail((600, 600), resample=0)  # nearest: tidak membuat warna baru
    daftar = img.getcolors(img.width * img.height)
    return sum(n for n, c in daftar if jarak_warna(c, warna) <= toleransi) / (img.width * img.height)


def kelas_sudut(r, tinggi):
    if r == "pill" or r >= tinggi * 0.45:
        return "pil"
    return "tajam" if r < 3 else "membulat"


def nomor_kandidat(daftar):
    """[1, "4-9"] -> {1, 4, 5, ..., 9}"""
    hasil = set()
    for d in daftar or []:
        a, _, b = str(d).partition("-")
        if a.strip().isdigit():
            hasil.update(range(int(a), int(b or a) + 1))
    return hasil


def periksa_aset(b, utuh, folder):
    salah = []
    slot = b.get("slot_aset")
    if not isinstance(slot, list):
        return ["'slot_aset' belum diisi: satu entri per tempat gambar di referensi (references/aset.md); [] kalau tanpa gambar"]
    for i, s in enumerate(slot, 1):
        nama = s.get("nama")
        if not nama or s.get("perlakuan") not in PERLAKUAN:
            salah.append(f"slot_aset {i}: isi 'nama' dan 'perlakuan' salah satu dari {sorted(PERLAKUAN)}")
            continue
        try:
            potong_persen(utuh, s["kotak"]).save(folder / f"slot-{nama}.png")
        except (KeyError, SystemExit, ValueError):
            salah.append(f"slot_aset {nama}: 'kotak' kosong atau tidak sah")
        if s.get("tidak_dipakai"):
            continue
        if s["perlakuan"] == "JENDELA" and not (KELUARAN / "bingkai" / f"{nama}-siluet.png").exists():
            salah.append(f"slot_aset {nama}: bentuk bingkai belum diambil. Jalankan bingkai.py ambil ... --nama {nama} --teks <sisi judul>")
        if s["perlakuan"] == "JENDELA":
            salah += [f"slot_aset {m}" for m in periksa_rencana(s, b.get("mirip_persis"))]
        if s["perlakuan"] == "TIMBUL":
            if s.get("alas_bentuk") not in ("bulat", "kotak", "bebas"):
                salah.append(f"slot_aset {nama}: 'alas_bentuk' harus bulat, kotak, atau bebas")
            for kunci in ("alas", "subjek"):
                try:
                    potong_persen(utuh, s[kunci]).save(folder / f"slot-{nama}-{kunci}.png")
                except (KeyError, SystemExit, ValueError):
                    salah.append(f"slot_aset {nama}: kotak '{kunci}' kosong atau tidak sah")
    deteksi = KELUARAN / "deteksi" / label_gambar(b["referensi"]) / "kandidat.json"
    if not deteksi.exists():
        salah.append("deteksi_aset.py belum dijalankan pada referensi ini")
    else:
        semua = {k["id"] for k in json.loads(deteksi.read_text(encoding="utf-8"))}
        dipilah = nomor_kandidat(b.get("bukan_aset"))
        for s in slot:
            dipilah |= nomor_kandidat(s.get("kandidat"))
        sisa = sorted(semua - dipilah)
        if sisa:
            salah.append("calon gambar belum dipilah (masukkan ke 'kandidat' milik slot, atau 'bukan_aset'): "
                         + ", ".join(map(str, sisa[:40])) + (" ..." if len(sisa) > 40 else ""))
    return salah


def periksa(bedah_path=".tema/bedah.json", token_path=".tema/token.json"):
    """Kembalikan (kesalahan, peringatan)."""
    salah, ingat = [], []
    berkas = Path(bedah_path)
    if not berkas.exists():
        return [f"{berkas} belum ada. Bedah tiap elemen referensi dulu (references/bedah.md)."], ingat
    try:
        b = json.loads(berkas.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"{berkas} bukan JSON yang sah: {e}"], ingat
    if not Path(str(b.get("referensi"))).is_file():
        return [f"'referensi' harus menunjuk ke file gambar acuan, sekarang: {b.get('referensi')}"], ingat
    utuh = buka(b["referensi"])
    halaman = potong_persen(utuh, b.get("halaman"))
    komponen, kosong = b.get("komponen") or {}, b.get("tidak_ada") or []

    if b.get("ruang") not in ("ada", "tidak"):
        salah.append("isi 'ruang': lihat referensi, adakah card melayang, miring, berperspektif, mengorbit, atau "
                     "bergradasi/berkaca? Jawab \"ada\" atau \"tidak\" (references/ruang-kaca.md)")
    elif b["ruang"] == "ada" and not Path(".tema/ruang/hasil.json").exists():
        salah.append("'ruang' ada, tetapi belum diukur. Isi .tema/ruang/objek.json lalu jalankan ruang.py ukur")

    if b.get("cahaya") not in ("ada", "tidak"):
        salah.append("isi 'cahaya': apakah warna latar berubah lembut (glow, bercak pastel, gradasi) di mana pun? "
                     "Jawab \"ada\" atau \"tidak\" (references/lebur-cahaya.md)")
    elif b["cahaya"] == "ada" and not Path(".tema/lebur/cahaya.json").exists():
        salah.append("'cahaya' ada, tetapi belum diukur. Jalankan lebur.py cahaya")
    kartu = Path(".tema/lebur/kartu.json")
    terukur = set(json.loads(kartu.read_text(encoding="utf-8"))) if kartu.exists() else set()
    for n, k in komponen.items():
        if k.get("material") == "lebur" and n not in terukur:
            salah.append(f"{n}: material lebur belum diukur. Jalankan lebur.py kartu --kartu {n}=x,y,w,h")
        elif n in terukur and k.get("material") != "lebur":
            salah.append(f"{n}: sudah diukur dengan lebur.py, tulis \"material\": \"lebur\"")

    ada = {k.get("peran") for k in komponen.values()}
    lupa = [p for p in PERAN if p not in ada and p not in kosong]
    if lupa:
        salah.append("peran belum dibedah (isi, atau masukkan ke 'tidak_ada' kalau memang tidak terlihat): "
                     + ", ".join(lupa))
    if ada & set(kosong):
        salah.append("peran ada di 'komponen' sekaligus di 'tidak_ada': " + ", ".join(sorted(ada & set(kosong))))
    konsep = b.get("konsep_section")
    if not isinstance(konsep, list) or not konsep:
        salah.append("'konsep_section' masih kosong: tulis konsep tiap section referensi (references/bedah.md)")
    else:
        for i, k in enumerate(konsep, 1):
            if not k.get("nama") or len(str(k.get("konsep", "")).split()) < 8:
                salah.append(f"konsep_section {i}: isi 'nama', dan jelaskan 'konsep' minimal 8 kata")
            if not isinstance(k.get("wadah"), list):
                salah.append(f"konsep_section {i}: isi 'wadah' dengan nama komponen card di section itu, [] kalau tanpa card")
            else:
                for w in k["wadah"]:
                    if w not in komponen:
                        salah.append(f"konsep_section {i}: wadah '{w}' tidak ada di 'komponen'")
            try:
                potong_persen(utuh, k["kotak"])
            except (KeyError, SystemExit, ValueError):
                salah.append(f"konsep_section {i}: 'kotak' kosong atau tidak sah")
    if not isinstance(b.get("teks_referensi"), list):
        salah.append("'teks_referensi' belum diisi (tulis [] hanya kalau referensi tanpa teks)")
    if not isinstance(b.get("lebar_desain"), (int, float)) or not 320 <= b["lebar_desain"] <= 1920:
        salah.append("'lebar_desain' harus lebar layar yang diwakili referensi dalam px CSS (mis. 1440 atau 390)")

    folder = KELUARAN / "bedah"
    folder.mkdir(parents=True, exist_ok=True)
    for nama, k in komponen.items():
        peran, label = k.get("peran"), k.get("label")
        if peran not in PERAN:
            salah.append(f"{nama}: peran '{peran}' tidak dikenal. Pilihan: {', '.join(PERAN)}")
            continue
        if label not in LABEL:
            salah.append(f"{nama}: 'label' harus DIUKUR, TERLIHAT, atau TEBAKAN")
        for kunci in ("anatomi", "posisi"):
            if len(str(k.get(kunci, "")).split()) < 3:
                salah.append(f"{nama}: '{kunci}' terlalu pendek, jelaskan minimal 3 kata")
        if not k.get("kotak"):
            salah.append(f"{nama}: 'kotak' belum diisi (x,y,lebar,tinggi dalam persen)")
            continue
        try:
            potongan = potong_persen(utuh, k["kotak"])
        except (SystemExit, ValueError) as e:
            salah.append(f"{nama}: kotak tidak sah ({e})")
            continue
        potongan.save(folder / f"{nama}.png")
        if peran not in PERAN_KOTAK:
            continue

        for kunci in ("latar", "teks", "border", "sudut_px", "bayangan", "material"):
            if kunci not in k:
                salah.append(f"{nama}: '{kunci}' belum diisi (null kalau tidak ada)")
        if "bayangan" in k and k["bayangan"] not in BAYANGAN:
            salah.append(f"{nama}: 'bayangan' harus salah satu dari {sorted(BAYANGAN)}")
        if "material" in k and k["material"] not in MATERIAL:
            salah.append(f"{nama}: 'material' harus salah satu dari {sorted(MATERIAL)}")
        sudut = k.get("sudut_px")
        if "sudut_px" in k and sudut != "pill" and not isinstance(sudut, (int, float)):
            salah.append(f"{nama}: 'sudut_px' harus angka (piksel di gambar referensi) atau \"pill\"")
            sudut = None
        garis = k.get("border")
        if garis is not None and not (isinstance(garis, dict) and isinstance(garis.get("tebal_px"), (int, float))):
            salah.append(f"{nama}: 'border' harus null atau {{\"tebal_px\": angka, \"warna\": \"#...\"}}")
            garis = None
        if label == "TEBAKAN":
            continue

        # warna yang ditulis harus benar-benar ada di kotak itu: ini yang mencegah menebak
        klaim = [("latar", k.get("latar"), 0.05), ("teks", k.get("teks"), 0.002),
                 ("border", (garis or {}).get("warna") if (garis or {}).get("tebal_px") else None, 0.002)]
        for bagian, warna, minimal in klaim:
            if warna is None:
                continue
            if rgb(warna) is None:
                salah.append(f"{nama}: warna {bagian} '{warna}' bukan hex")
            elif k.get("material") != "kaca" and not (bagian == "latar" and k.get("material") == "lebur") and porsi_warna(potongan, rgb(warna)) < minimal:
                salah.append(f"{nama}: warna {bagian} {warna} tidak ditemukan di kotaknya. "
                             f"Ukur dengan ukur.py dan lihat .tema/bedah/{nama}.png, jangan menebak")

        ukuran = ukur_bentuk(potongan, 24)
        r = ukuran.get("radius_px")
        if r is not None and sudut is not None:
            tinggi = ukuran["ukuran_komponen"][1]
            if kelas_sudut(r, tinggi) != kelas_sudut(sudut, tinggi) or (
                    sudut != "pill" and abs(r - sudut) > max(6, 0.4 * r)):
                ingat.append(f"{nama}: ukur.py membaca sudut {r}px, kamu menulis {sudut}. Periksa lagi")
        if ukuran.get("bayangan_keras") and k.get("bayangan") != "keras":
            ingat.append(f"{nama}: ukur.py membaca bayangan keras, kamu menulis '{k.get('bayangan')}'. Periksa lagi")

    tepi = b.get("tepi_section")
    if not isinstance(tepi, list):
        salah.append("'tepi_section' belum diisi. Jalankan tepi.py pada referensi (tulis [] kalau tidak ada blok warna)")
    else:
        for i, t in enumerate(tepi, 1):
            if t.get("arah") not in ARAH_TEPI or t.get("bentuk") not in BENTUK_TEPI:
                salah.append(f"tepi_section {i}: 'arah' harus {sorted(ARAH_TEPI)}, 'bentuk' harus {sorted(BENTUK_TEPI)}")
            try:
                potong_persen(utuh, t["kotak"]).save(folder / f"tepi-{i}.png")
            except (KeyError, SystemExit, ValueError):
                salah.append(f"tepi_section {i}: 'kotak' kosong atau tidak sah")
        for d in cari_tepi(halaman):
            if d["lurus"]:
                continue
            sama = [t for t in tepi if t.get("arah") == d["arah"]]
            di = f"{d['arah']} di {100 * d['y'] / halaman.height:.0f}% tinggi halaman"
            if not sama:
                salah.append(f"tepi_section: ada tepi berbentuk ({di}) yang belum dicatat")
            elif all(t.get("bentuk") == "lurus" for t in sama):
                ingat.append(f"tepi.py membaca tepi berbentuk ({di}), kamu menulis lurus. Periksa lagi")

    tekan = b.get("penekanan")
    if not isinstance(tekan, list):
        salah.append("'penekanan' belum diisi: bagaimana referensi membedakan kata penting? "
                     "Satu entri {kotak, bentuk, warna} tiap bentuk, [] kalau tidak ada (references/penekanan.md)")
    else:
        for i, t in enumerate(tekan, 1):
            if not gaya_tekan_sah(t.get("bentuk")):
                salah.append(f"penekanan {i}: 'bentuk' harus salah satu dari {', '.join(GAYA_TEKAN)}, atau kustom-<nama>")
            try:
                potong_persen(utuh, t["kotak"]).save(folder / f"penekanan-{i}.png")
            except (KeyError, SystemExit, ValueError):
                salah.append(f"penekanan {i}: 'kotak' kosong atau tidak sah")

    salah += periksa_aset(b, utuh, folder)
    salah += ganti_foto.periksa_bedah(b)
    if not isinstance(b.get("kelompok"), list):
        salah.append("'kelompok' belum diisi: tiap deretan item sejenis (card, menu, tab); [] kalau tidak ada")
    else:
        s_kelompok, catatan = periksa_kelompok(utuh, b["kelompok"])
        salah += s_kelompok
        ingat += catatan

    token = Path(token_path)
    if token.exists():
        turunan = {str(w).lower() for w in (b.get("warna_turunan") or {})}
        for warna in json.loads(token.read_text(encoding="utf-8")).get("warna", []):
            c = rgb(warna)
            if c and str(warna).lower() not in turunan and porsi_warna(halaman, c) < 0.0005:
                ingat.append(f"token.json: warna {warna} tidak ada di referensi. Kalau warna turunan hasil inovasi, "
                             f"biarkan; kalau tebakan, ukur ulang")
    else:
        ingat.append(f"{token} belum ada, warna token belum dicek")
    return salah, ingat


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bedah", default=".tema/bedah.json")
    p.add_argument("--token", default=".tema/token.json")
    a = p.parse_args()
    salah, ingat = periksa(a.bedah, a.token)
    if ingat:
        print("PERIKSA LAGI:\n- " + "\n- ".join(ingat))
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("Bedah lengkap. Buka .tema/bedah/*.png dan pastikan tiap potongan berisi elemen yang benar.")


if __name__ == "__main__":
    main()
