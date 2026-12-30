"""State yang dipamerkan referensi (satu card/item tampil beda) harus jadi hover/focus/terpilih, bukan varian tetap.

Tanpa URL: ukur "kelompok" di .tema/bedah.json pada gambar referensi dan tunjukkan anggota yang beda sendiri.
Dengan URL: periksa halaman hasil (anggota diberi data-kelompok="<nama>"): saat diam, saat hover, saat fokus keyboard.
"""
import argparse, io, json, sys
from pathlib import Path

from PIL import Image, ImageChops

from umum import buka, jarak_warna, potong_persen

TAFSIRAN = {"sorot", "terpilih", "varian", "seragam"}


def dominan(img):
    """Warna yang paling luas: latar permukaan komponen."""
    kecil = img.convert("RGB")
    kecil.thumbnail((200, 200), Image.NEAREST)
    hitung = {}
    for n, c in kecil.getcolors(kecil.width * kecil.height):
        kunci = tuple(v // 24 for v in c)
        jumlah, total = hitung.get(kunci, (0, [0, 0, 0]))
        hitung[kunci] = (jumlah + n, [t + v * n for t, v in zip(total, c)])
    jumlah, total = max(hitung.values())
    return tuple(round(t / jumlah) for t in total)


def garis_bawah(img):
    """Porsi piksel berwarna pekat di seperlima bawah: penanda aktif berupa garis."""
    strip = img.crop((0, int(img.height * 0.8), img.width, img.height)).convert("HSV")
    hist = strip.split()[1].histogram()
    return sum(hist[160:]) / max(1, sum(hist))


def beda_sendiri(potongan):
    """Nomor anggota (mulai 1) yang warnanya atau garis penandanya lain dari mayoritas."""
    if len(potongan) < 2:
        return []
    warna = [dominan(p) for p in potongan]
    garis = [garis_bawah(p) for p in potongan]
    tengah = sorted(garis)[(len(garis) - 1) // 2]
    hasil = []
    for i, w in enumerate(warna):
        mirip = sum(jarak_warna(w, x) <= 12 for x in warna) - 1
        if mirip < (len(warna) - 1) / 2 or garis[i] - tengah > 0.04:
            hasil.append(i + 1)
    # dua anggota yang saling beda: tidak bisa diketahui mana yang disorot, laporkan keduanya
    return hasil


def periksa_kelompok(utuh, daftar):
    """Kembalikan (kesalahan, catatan) untuk bagian 'kelompok' di bedah.json."""
    salah, catatan = [], []
    for k in daftar:
        nama, anggota, tafsiran = k.get("nama"), k.get("anggota") or [], k.get("tafsiran")
        if not nama or len(anggota) < 2:
            salah.append(f"kelompok '{nama}': isi 'nama' dan minimal dua kotak di 'anggota'")
            continue
        try:
            beda = beda_sendiri([potong_persen(utuh, a) for a in anggota])
        except (SystemExit, ValueError) as e:
            salah.append(f"kelompok {nama}: kotak tidak sah ({e})")
            continue
        catatan.append(f"kelompok {nama}: " + (f"anggota {beda} tampil beda" if beda else "semua terukur seragam"))
        if tafsiran not in TAFSIRAN:
            salah.append(f"kelompok {nama}: 'tafsiran' harus salah satu dari {sorted(TAFSIRAN)}")
        elif tafsiran == "seragam" and beda:
            salah.append(f"kelompok {nama}: anggota {beda} tampil beda tetapi ditulis seragam. Lihat lagi (hover/terpilih?)")
        elif tafsiran == "varian" and len(str(k.get("alasan", "")).split()) < 8:
            salah.append(f"kelompok {nama}: 'varian' butuh alasan isi atau anatomi (minimal 8 kata); warna saja bukan alasan")
        elif tafsiran in ("sorot", "terpilih"):
            s = k.get("sorot")
            if not isinstance(s, int) or not 1 <= s <= len(anggota):
                salah.append(f"kelompok {nama}: 'sorot' harus nomor anggota yang tampil beda (mulai 1)")
    return salah, catatan


def cek_halaman(url, bedah, lebar):
    from playwright.sync_api import sync_playwright
    utuh = buka(bedah["referensi"])
    masalah = []
    bukti = Path(".tema/state")
    bukti.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        hal = br.new_page(viewport={"width": lebar, "height": 900}, reduced_motion="reduce")
        hal.goto(url, wait_until="load")
        try:
            hal.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass
        hal.add_style_tag(content="*,*::before,*::after{transition:none!important;animation:none!important;"
                                  "scroll-behavior:auto!important}")
        hal.evaluate("document.fonts.ready")

        def diam():
            hal.mouse.move(1, 1)
            hal.evaluate("document.activeElement && document.activeElement.blur()")

        def potret(el):
            el.evaluate("e => e.scrollIntoView({block: 'center', inline: 'nearest'})")
            hal.wait_for_timeout(60)
            r = el.bounding_box()
            klip = {"x": max(0, r["x"]), "y": max(0, r["y"]), "width": r["width"], "height": r["height"]}
            return Image.open(io.BytesIO(hal.screenshot(clip=klip))).convert("RGB")

        def berubah(a, b):
            if a.size != b.size:
                return True
            hist = ImageChops.difference(a, b).convert("L").histogram()
            return sum(hist[9:]) / sum(hist) > 0.004

        for k in bedah.get("kelompok") or []:
            nama, tafsiran = k["nama"], k.get("tafsiran")
            if k.get("tidak_dipakai") or tafsiran not in ("sorot", "terpilih"):
                continue
            els = [e for e in hal.query_selector_all(f'[data-kelompok="{nama}"]') if e.is_visible()]
            if len(els) < 2:
                masalah.append(f"{nama}: beri data-kelompok=\"{nama}\" pada semua anggota (ditemukan {len(els)})")
                continue
            potongan = [potong_persen(utuh, a) for a in k["anggota"]]
            warna_sorot = dominan(potongan[k["sorot"] - 1])
            lain = [dominan(p) for i, p in enumerate(potongan) if i != k["sorot"] - 1]
            pakai_warna = not k.get("sengaja_beda") and all(jarak_warna(warna_sorot, w) > 12 for w in lain)

            diam()
            awal = [potret(e) for e in els]
            terpilih = [i for i, e in enumerate(els) if e.evaluate(
                "e => !!(e.matches('[aria-selected=true],[aria-pressed=true],[aria-current]:not([aria-current=false])')"
                " || e.querySelector('[aria-selected=true],[aria-pressed=true],[aria-current]:not([aria-current=false])'))")]
            if tafsiran == "sorot":
                warna = [dominan(p) for p in awal]
                for i, w in enumerate(warna):
                    if sum(jarak_warna(w, x) <= 10 for x in warna) - 1 < (len(warna) - 1) / 2:
                        masalah.append(f"{nama} #{i + 1}: warnanya beda sendiri SAAT DIAM. Di referensi itu contoh "
                                       f"hover/focus: pindahkan gayanya ke :hover dan :focus-visible")
            elif len(terpilih) != 1:
                masalah.append(f"{nama}: harus tepat satu anggota beratribut aria-selected/aria-current/aria-pressed "
                               f"(sekarang {len(terpilih)})")

            for i, el in enumerate(els[:6]):
                if i in terpilih:
                    continue
                for cara in ("hover", "focus"):
                    diam()
                    if cara == "hover":
                        el.hover()
                    else:
                        sasaran = el if el.evaluate("e => e.matches('a[href],button,input,[tabindex]')") \
                            else el.query_selector("a[href],button,input,[tabindex]")
                        if not sasaran:
                            masalah.append(f"{nama} #{i + 1}: tidak bisa difokus keyboard (pakai <a>, <button>, atau tabindex)")
                            continue
                        hal.keyboard.press("Shift")  # tandai interaksi terakhir dari keyboard
                        sasaran.focus()
                    hal.wait_for_timeout(80)
                    kini = potret(el)
                    kini.save(bukti / f"{nama}-{i + 1}-{cara}.png")
                    if not berubah(awal[i], kini):
                        masalah.append(f"{nama} #{i + 1}: tidak berubah saat {cara}")
                    elif pakai_warna and tafsiran == "sorot" and jarak_warna(dominan(kini), warna_sorot) > 25:
                        masalah.append(f"{nama} #{i + 1}: saat {cara} warnanya tidak mengikuti contoh sorot di referensi "
                                       f"(#%02x%02x%02x)" % warna_sorot)
        br.close()
    return masalah


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url", nargs="*")
    p.add_argument("--bedah", default=".tema/bedah.json")
    p.add_argument("--lebar", type=int, default=1440)
    a = p.parse_args()
    bedah = json.loads(Path(a.bedah).read_text(encoding="utf-8"))
    salah, catatan = periksa_kelompok(buka(bedah["referensi"]), bedah.get("kelompok") or [])
    print("\n".join(catatan) or "bedah.json belum punya 'kelompok'")
    if not salah:
        for url in a.url:
            salah += cek_halaman(url, bedah, a.lebar)
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("State lolos." + (" Potret hover/focus di .tema/state/" if a.url else ""))


if __name__ == "__main__":
    main()
