"""Foto yang seharusnya bisa diklik atau digeser: dikenali dari susunannya, lalu dibuktikan di halaman hasil.

  ganti_foto.py saran                 baca .tema/bedah.json: mana foto bertumpuk, sederet, atau galeri
  ganti_foto.py cek http://...        klik, panah, geser, dan keyboard benar-benar dicoba
Panduan: references/ganti-foto.md
"""
import argparse, json, sys
from pathlib import Path

from umum import buka

POLA = ("tumpuk", "geser", "galeri", "slide", "diam")
FOTO = {"LEPAS", "LEPAS_ALAS", "BINGKAI", "TEMBUS", "TIMBUL"}  # JENDELA satu foto, LATAR dan IKON bukan isi


def kotak_px(teks, W, H):
    try:
        x, y, w, h = (float(v) for v in str(teks).split(","))
    except ValueError:
        return None
    return (x * W / 100, y * H / 100, (x + w) * W / 100, (y + h) * H / 100) if w > 0 and h > 0 else None


luas = lambda k: (k[2] - k[0]) * (k[3] - k[1])
iris = lambda a, b: max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
jarak = lambda a, b: max(0, a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])
mirip = lambda a, b: all(abs((a[i + 2] - a[i]) - (b[i + 2] - b[i])) <= 0.18 * max(a[i + 2] - a[i], b[i + 2] - b[i]) for i in (0, 1))
sebaris = lambda a, b: abs((a[1] + a[3]) - (b[1] + b[3])) / 2 <= 0.35 * min(a[3] - a[1], b[3] - b[1])


def gerombol(nama, kotak, sambung):
    sisa, hasil = list(nama), []
    while sisa:
        g = [sisa.pop(0)]
        for a in g:
            for b in [b for b in sisa if sambung(kotak[a], kotak[b])]:
                sisa.remove(b)
                g.append(b)
        hasil.append(g)
    return hasil


def saran(b):
    """Calon dari geometri saja. Penanda yang hanya terlihat mata (titik, panah, angka 01/05) ditambahkan AI sendiri."""
    W, H = buka(b["referensi"]).size
    hal = kotak_px(b.get("halaman") or "0,0,100,100", W, H) or (0, 0, W, H)
    lebar = hal[2] - hal[0]
    kotak = {}
    for s in b.get("slot_aset") or []:
        k = kotak_px(s.get("kotak"), W, H)
        if k and s.get("perlakuan") in FOTO and not s.get("tidak_dipakai") and luas(k) >= 0.0015 * luas(hal):
            kotak[s.get("nama")] = k
    hasil, pakai = [], set()

    def tambah(pola, anggota, bukti):
        hasil.append({"pola": pola, "anggota": anggota, "bukti": bukti})
        pakai.update(anggota)

    for besar in sorted(kotak, key=lambda n: -luas(kotak[n])):  # satu besar + beberapa kecil di dekatnya
        kecil = [n for n in kotak if n != besar and n not in pakai and luas(kotak[n]) <= luas(kotak[besar]) / 3
                 and jarak(kotak[n], kotak[besar]) <= 0.08 * lebar]
        deret = max(gerombol(kecil, kotak, mirip), key=len, default=[])
        if len(deret) >= 2 and besar not in pakai:
            tambah("galeri", [besar] + deret, f"satu foto besar dengan {len(deret)} foto kecil seukuran di dekatnya")

    def bertimpa(a, c):
        bagian = iris(a, c) / min(luas(a), luas(c))
        return 0.06 <= bagian <= 0.9 and min(luas(a), luas(c)) >= 0.25 * max(luas(a), luas(c))  # bukan lencana

    for g in gerombol([n for n in kotak if n not in pakai], kotak, bertimpa):
        if len(g) >= 2:
            tambah("tumpuk", g, f"{len(g)} foto saling menimpa")

    terpotong = lambda k: k[0] <= hal[0] + 0.01 * lebar or k[2] >= hal[2] - 0.01 * lebar
    def satu_deret(a, c):  # seukuran, atau lebih sempit karena terpotong tepi halaman
        tinggi = abs((a[3] - a[1]) - (c[3] - c[1])) <= 0.18 * max(a[3] - a[1], c[3] - c[1])
        sempit = min(a, c, key=lambda k: k[2] - k[0])
        return sebaris(a, c) and (mirip(a, c) or (tinggi and terpotong(sempit)))

    for g in gerombol([n for n in kotak if n not in pakai], kotak, satu_deret):
        tepi = len(g) >= 2 and any(terpotong(kotak[n]) for n in g) and not all(terpotong(kotak[n]) for n in g)
        if len(g) >= 3 or tepi:
            g.sort(key=lambda n: kotak[n][0])
            tambah("geser", g, f"{len(g)} foto seukuran sederet" + (", ada yang terpotong di tepi halaman" if tepi else ""))

    for kel in b.get("kelompok") or []:  # deretan card: hanya kalau jelas berlanjut ke luar halaman
        ks = [k for k in (kotak_px(a, W, H) for a in kel.get("anggota") or []) if k]
        if len(ks) >= 2 and any(terpotong(k) for k in ks) and not all(terpotong(k) for k in ks):
            hasil.append({"pola": "geser", "anggota": [f"kelompok:{kel.get('nama')}"], "bukti": "deretan terpotong di tepi halaman"})
    return hasil


def periksa_bedah(b):
    """Dipakai cek_bedah.py: tiap calon wajib diputuskan, tanpa menunggu user menyuruh."""
    daftar = b.get("ganti_foto")
    try:
        calon = saran(b)
    except (OSError, KeyError, TypeError) as e:
        return [f"ganti_foto belum bisa diperiksa ({e})"]
    if not isinstance(daftar, list):
        return ["'ganti_foto' belum diisi: jalankan ganti_foto.py saran, lalu putuskan tiap calon dan tambahkan yang "
                "terlihat mata (titik, panah, foto terpotong); [] kalau tidak ada"]
    salah = []
    jendela = {s.get("nama") for s in b.get("slot_aset") or [] if s.get("perlakuan") == "JENDELA"}
    for i, e in enumerate(daftar, 1):
        nama = e.get("nama") or i
        if not e.get("nama") or e.get("pola") not in POLA or not e.get("anggota"):
            salah.append(f"ganti_foto {nama}: isi 'nama', 'anggota', dan 'pola' salah satu dari {', '.join(POLA)}")
        kunci = "alasan" if e.get("pola") == "diam" else "bukti"
        if len(str(e.get(kunci) or "").split()) < 4:
            salah.append(f"ganti_foto {nama}: tulis '{kunci}' minimal 4 kata")
        if e.get("pola") != "diam" and jendela & set(e.get("anggota") or []):
            salah.append(f"ganti_foto {nama}: JENDELA itu satu foto di banyak bingkai, tidak boleh ditukar (pola 'diam')")
    for c in calon:
        perlu = min(2, len(c["anggota"]))
        if not any(len(set(c["anggota"]) & set(e.get("anggota") or [])) >= perlu for e in daftar):
            salah.append(f"ganti_foto: {', '.join(c['anggota'])} ({c['bukti']}) belum diputuskan. Saran: \"{c['pola']}\"; "
                         "kalau hanya hiasan, tulis \"diam\" dengan alasan")
    return salah


KEADAAN = """w => [...w.querySelectorAll('[data-foto]')].map(s => { const i = s.matches('img') ? s : s.querySelector('img');
  return i ? i.getAttribute('src') : getComputedStyle(s).backgroundImage; }).join('|')
  + '#' + Math.round((w.querySelector('[data-rel]') || {}).scrollLeft || 0)"""
TITIK_KLIK = """w => { const utama = w.querySelector('[data-utama]');
  for (const s of w.querySelectorAll('[data-foto]')) { if (s === utama) continue;
    s.scrollIntoView({block: 'center', behavior: 'instant'}); const k = s.getBoundingClientRect();
    for (const fy of [.5, .15, .85, .3, .7]) for (const fx of [.5, .1, .9, .3, .7]) {
      const x = k.left + k.width * fx, y = k.top + k.height * fy, e = document.elementFromPoint(x, y);
      if (e && s.contains(e)) return [x, y]; } }
  return null; }"""
RUSAK = "w => [...w.querySelectorAll('[data-foto] img, img[data-foto]')].filter(i => !i.complete || !i.naturalWidth).length"


def coba(hal, w, pola):
    salah = []
    w.scroll_into_view_if_needed()
    jumlah = w.locator("[data-foto]").count()
    if jumlah < (1 if pola == "slide" else 2):
        return [f"hanya {jumlah} elemen data-foto"]
    bisa_klik = pola in ("tumpuk", "galeri")
    if bisa_klik and not w.locator("[data-utama]").count():
        return ["foto depan/besar belum diberi data-utama"]
    sebelum = w.evaluate(KEADAAN)

    def berubah(dari, cara):
        hal.wait_for_timeout(650)
        if w.evaluate(KEADAAN) == dari:
            salah.append(f"{cara} tidak mengubah apa pun (pasang ganti-foto.js, dan pakai foto yang berbeda-beda)")

    if bisa_klik:
        titik = w.evaluate(TITIK_KLIK)
        if not titik:
            return ["foto belakang/kecil tertutup seluruhnya, tidak bisa diklik"]
        hal.mouse.click(*titik)
        berubah(sebelum, "klik foto")
        tombol = w.locator("[data-foto]:not([data-utama])").first
    else:
        tombol = w.locator("[data-maju]").first
        if not tombol.count():
            return ["tidak ada tombol panah (data-maju)"]
        w.hover()
        tombol.click(timeout=3000)
        berubah(sebelum, "klik panah")
    dari = w.evaluate(KEADAAN)
    tombol.focus()
    if not tombol.evaluate("e => document.activeElement === e"):
        salah.append("tidak bisa difokus dengan keyboard")
    else:
        hal.keyboard.press("Enter")
        berubah(dari, "tombol Enter")
    rel = w.locator("[data-rel]")
    if rel.count() and rel.first.evaluate("r => r.scrollWidth > r.clientWidth + 4"):
        if rel.first.evaluate("r => !/auto|scroll/.test(getComputedStyle(r).overflowX)"):
            salah.append("deretan lebih lebar dari bingkainya tetapi tidak bisa digeser: beri overflow-x: auto pada data-rel")
    else:  # geser dengan kursor, sama dengan usapan jari
        dari = w.evaluate(KEADAAN)
        sasaran = (w.locator("[data-utama]") if bisa_klik else w.locator("[data-foto]")).first
        sasaran.evaluate("e => e.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'})")
        k = sasaran.bounding_box()
        y = k["y"] + k["height"] / 2
        hal.mouse.move(k["x"] + k["width"] / 2 + 40, y); hal.mouse.down()
        hal.mouse.move(k["x"] + k["width"] / 2 - 50, y, steps=6); hal.mouse.up()
        berubah(dari, "usap ke samping")
    if w.evaluate(RUSAK):
        salah.append("ada foto rusak sesudah diganti")
    return salah


def periksa(br, urls, daftar, lebar=1440):
    """br = browser Playwright. Tiap entri selain 'diam' harus ada dan bekerja di salah satu halaman."""
    perlu = [e for e in daftar or [] if e.get("pola") != "diam"]
    salah, ketemu = [], set()
    for url in urls:
        for e in perlu:
            if e["nama"] in ketemu:
                continue
            hal = br.new_page(viewport={"width": lebar, "height": 900}, reduced_motion="reduce")
            hal.goto(url, wait_until="load")
            hal.wait_for_timeout(300)
            w = hal.locator(f'[data-ganti="{e["pola"]}"][data-nama="{e["nama"]}"]')
            if w.count():
                ketemu.add(e["nama"])
                try:
                    salah += [f"{e['nama']} ({e['pola']}): {m}" for m in coba(hal, w.first, e["pola"])]
                except Exception as x:  # tombol tertutup, di luar layar, dan sejenisnya
                    salah.append(f"{e['nama']} ({e['pola']}): tidak bisa dicoba: {str(x).splitlines()[0][:150]}")
            hal.close()
    salah += [f"{e['nama']}: belum dibuat. Beri wadahnya data-ganti=\"{e['pola']}\" data-nama=\"{e['nama']}\""
              for e in perlu if e["nama"] not in ketemu]
    return salah


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="perintah", required=True)
    s = sub.add_parser("saran")
    c = sub.add_parser("cek"); c.add_argument("url", nargs="+"); c.add_argument("--lebar", type=int, default=1440)
    for x in (s, c):
        x.add_argument("--bedah", default=".tema/bedah.json")
    a = p.parse_args()
    if not Path(a.bedah).exists():
        raise SystemExit(f"{a.bedah} belum ada. Isi slot_aset dulu (references/bedah.md)")
    b = json.loads(Path(a.bedah).read_text(encoding="utf-8"))
    if a.perintah == "saran":
        calon = saran(b)
        for c_ in calon:
            print(f"{c_['pola']}: {', '.join(c_['anggota'])} ({c_['bukti']})")
        if not calon:
            print("Tidak ada calon dari susunan kotak. Tetap periksa dengan mata: titik, panah, angka 01/05, foto terpotong.")
        print("Catat keputusan di \"ganti_foto\" pada bedah.json (references/ganti-foto.md).")
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        salah = periksa(br, a.url, b.get("ganti_foto"), a.lebar)
        br.close()
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("Ganti foto lolos.")


if __name__ == "__main__":
    main()
