"""Cocokkan hasil dengan referensi: TEMA harus sama (warna, sudut, border, bayangan, material per komponen),
konsep tiap section harus ada dan ditaruh berdampingan untuk dinilai mata;
komponen baru bebas (hanya jadi saran); teks dan gambar referensi tidak boleh disalin. Membuat .tema/cocok/banding-tema.png."""
import argparse, hashlib, io, json, re, sys, textwrap
from pathlib import Path
from urllib.parse import urljoin, urlparse
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
from umum import KELUARAN, buka, jarak_warna, potong_persen
from cek_bedah import PERAN_KOTAK
from tepi import cari_tepi, potong_tepi

AMBIL = r"""
() => {
  const kanvas = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgba = (w) => {
    kanvas.clearRect(0, 0, 1, 1); kanvas.fillStyle = '#000'; kanvas.fillStyle = w; kanvas.fillRect(0, 0, 1, 1);
    const d = kanvas.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  };
  const tampak = (e) => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})
    && e.getBoundingClientRect().width > 1 && e.getBoundingClientRect().height > 1;
  const latar = (e) => {
    const lapis = [];  // warna tembus dicampur dengan induknya, bukan diganti warna induk
    for (; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== 'none') return null;
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) lapis.push(c);
      if (c[3] >= 0.99) break;
    }
    return lapis.reverse().reduce((b, a) => b.map((v, i) => a[i] * a[3] + v * (1 - a[3])), [255, 255, 255]);
  };
  const komponen = [...document.querySelectorAll('[data-komponen]')].filter(tampak).map((e, i) => {
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    e.dataset.cocokId = i;
    let tebal = 0, garis = null;
    for (const sisi of ['Top', 'Right', 'Bottom', 'Left']) {
      const t = parseFloat(s[`border${sisi}Width`]) || 0, c = rgba(s[`border${sisi}Color`]);
      if (s[`border${sisi}Style`] !== 'none' && c[3] > 0.05 && t > tebal) { tebal = t; garis = c.slice(0, 3); }
    }
    let keras = false, lembut = false;
    for (const lapis of s.boxShadow === 'none' ? [] : s.boxShadow.split(/,(?![^(]*\))/)) {
      const warna = (lapis.match(/(rgba?|color|oklch|oklab|hsl)\([^)]*\)/) || [])[0];
      if (warna && rgba(warna)[3] < 0.02) continue;
      const [x = 0, y = 0, blur = 0, sebar = 0] = (lapis.replace(warna || '', '').match(/-?[\d.]+px/g) || []).map(parseFloat);
      if (blur > 1) lembut = true;
      else if (Math.abs(x) >= 2 || Math.abs(y) >= 2) keras = true;
      else if (sebar > 0 && sebar > tebal) { tebal = sebar; garis = rgba(warna).slice(0, 3); }  // ring
    }
    const mentah = s.borderTopLeftRadius;
    const sudut = mentah.includes('%') ? parseFloat(mentah) / 100 * Math.min(r.width, r.height) : parseFloat(mentah) || 0;
    // warna teks diambil dari teks pertama di dalamnya, bukan dari wadahnya
    const jalan = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
    let simpul, pemilik = null;
    while ((simpul = jalan.nextNode())) if (simpul.textContent.trim()) { pemilik = simpul.parentElement; break; }
    return {id: i, nama: e.dataset.komponen, atas: r.top + scrollY, lebar: r.width, tinggi: r.height, latar: latar(e),
            teks: pemilik ? rgba(getComputedStyle(pemilik).color).slice(0, 3) : null,
            tebal, garis, sudut, bayangan: keras ? 'keras' : lembut ? 'lembut' : 'tidak ada',
            kaca: /blur\(/.test(s.backdropFilter || ''), lebur: e.hasAttribute('data-lebur')};
  });
  const section = [...document.querySelectorAll('[data-section]')].filter(tampak)
    .map(e => ({nama: e.dataset.section, konsep: e.dataset.konsep || null}));
  const konsep = [...document.querySelectorAll('[data-konsep]')].filter(tampak).map(e => {
    const r = e.getBoundingClientRect();
    let atas = r.top, bawah = r.bottom;  // ikutkan isi yang keluar dari batas section
    for (const d of e.querySelectorAll('*')) {
      const k = d.getBoundingClientRect();
      if (k.width > 1 && k.height > 1 && tampak(d)) { atas = Math.min(atas, k.top); bawah = Math.max(bawah, k.bottom); }
    }
    return {nama: e.dataset.konsep, kiri: r.left + scrollX, atas: atas + scrollY, lebar: r.width, tinggi: bawah - atas};
  });
  const gambar = [...document.images].map(g => g.currentSrc || g.src).filter(Boolean);
  for (const e of document.querySelectorAll('*')) {
    const m = getComputedStyle(e).backgroundImage.match(/url\(["']?(.*?)["']?\)/);
    if (m) gambar.push(new URL(m[1], location.href).href);
  }
  const teks = [document.title, document.body.innerText, ...[...document.images].map(g => g.alt)].join('\n');
  return {komponen, section, konsep, gambar, teks};
}
"""


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(v) for v in c[:3])


def kelas_sudut(r, tinggi):
    if r == "pill" or r >= tinggi * 0.45:
        return "pil"
    return "tajam" if r < 3 else "membulat"


def bandingkan(acuan, hasil, skala, lingkup):
    """Daftar (bagian, pesan) untuk tiap perbedaan tema antara komponen referensi dan satu elemen hasil."""
    beda = []

    def warna(bagian, a, h):
        if a and h:
            a = tuple(int(a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            if jarak_warna(a, h) > 10:
                beda.append((bagian, f"referensi {hexa(a)}, hasil {hexa(h)}"))

    garis = acuan.get("border") or {}
    tebal = (garis.get("tebal_px") or 0) * skala
    if acuan.get("material") not in ("kaca", "lebur"):  # warnanya ikut apa yang ada di belakang (lebur.py cek)
        warna("latar", acuan.get("latar"), hasil["latar"])
    warna("teks", acuan.get("teks"), hasil["teks"])
    if tebal and hasil["tebal"]:
        warna("warna border", garis.get("warna"), hasil["garis"])
    if lingkup == "warna":
        return beda
    if bool(tebal) != bool(hasil["tebal"]) or (tebal and abs(hasil["tebal"] - tebal) > max(1, 0.5 * tebal)):
        beda.append(("border", f"referensi {tebal:.1f}px, hasil {hasil['tebal']:.1f}px"))
    sudut = acuan.get("sudut_px")
    if sudut is not None:
        r = sudut if sudut == "pill" else sudut * skala
        ka, kh = kelas_sudut(r, hasil["tinggi"]), kelas_sudut(hasil["sudut"], hasil["tinggi"])
        jauh = ka == kh == "membulat" and abs(r - hasil["sudut"]) > max(4, 0.35 * r)
        if ka != kh or jauh:
            tulis = "pil" if r == "pill" else f"{r:.0f}px ({ka})"
            beda.append(("sudut", f"referensi {tulis}, hasil {hasil['sudut']:.0f}px ({kh})"))
    if acuan.get("bayangan") and acuan["bayangan"] != hasil["bayangan"]:
        beda.append(("bayangan", f"referensi {acuan['bayangan']}, hasil {hasil['bayangan']}"))
    if acuan.get("material") == "lebur" and not hasil["lebur"]:
        beda.append(("material", "referensi lebur, hasil belum memakai data-lebur dan kartu.css"))
    if (acuan.get("material") == "kaca") != hasil["kaca"]:
        beda.append(("material", f"referensi {acuan.get('material')}, hasil {'kaca' if hasil['kaca'] else 'bukan kaca'}"))
    return beda


def huruf(ukuran):
    try:
        return ImageFont.load_default(ukuran)
    except TypeError:  # Pillow lama
        return ImageFont.load_default()


def syarat_tepi(tepi_ref, arah):
    """Bentuk yang wajib dipakai hasil untuk satu arah pergantian warna; None kalau boleh lurus."""
    sama = [t for t in tepi_ref if t.get("arah") == arah]
    if any(t.get("sengaja_beda") for t in sama):
        return None
    calon = sama or tepi_ref  # arah yang tidak ada di referensi diturunkan dari tepi lain
    bentuk = [t["bentuk"] for t in calon if t.get("bentuk") != "lurus" and not t.get("sengaja_beda")]
    return " atau ".join(dict.fromkeys(bentuk)) or None


def muat(img, lebar, tinggi):
    s = min(1, lebar / img.width, tinggi / img.height)
    return img if s == 1 else img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)


def lembar_banding(baris, tujuan):
    """baris: [(judul, gambar_referensi, gambar_hasil, lolos)]"""
    L, jarak = 700, 24
    susun = [(textwrap.wrap(j, 165), muat(r, L, 700), muat(h, L, 700) if h else None, ok) for j, r, h, ok in baris]
    tinggi = sum(max(r.height, h.height if h else 40) + 42 + 22 * len(j) for j, r, h, _ in susun) + 50
    kanvas = Image.new("RGB", (L * 2 + jarak * 3, tinggi), (128, 128, 128))
    d = ImageDraw.Draw(kanvas)
    d.text((jarak, 14), "REFERENSI", fill=(255, 255, 255), font=huruf(20))
    d.text((L + jarak * 2, 14), "HASIL", fill=(255, 255, 255), font=huruf(20))
    y = 50
    for judul, r, h, ok in susun:
        warna = (50, 50, 50) if ok is None else (25, 110, 60) if ok else (170, 40, 40)
        d.rectangle([0, y, kanvas.width, y + 14 + 22 * len(judul)], fill=warna)
        for i, potongan in enumerate(judul):
            d.text((jarak, y + 8 + 22 * i), potongan, fill=(255, 255, 255), font=huruf(16))
        y += 24 + 22 * len(judul)
        kanvas.paste(r, (jarak, y))
        if h:
            kanvas.paste(h, (L + jarak * 2, y))
        else:
            d.text((L + jarak * 2, y + 10), "(tidak ada di hasil)", fill=(255, 255, 255), font=huruf(16))
        y += max(r.height, h.height if h else 40) + 16
    kanvas.save(tujuan)


def sidik(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url", nargs="+", help="alamat utama; halaman lain dibaca dari \"halaman\" di token.json")
    p.add_argument("--bedah", default=".tema/bedah.json")
    p.add_argument("--token", default=".tema/token.json")
    p.add_argument("--lebar", type=int, default=1440, help="lebar layar saat memeriksa; samakan dengan lebar_desain")
    a = p.parse_args()
    for berkas in (a.bedah, a.token):
        if not Path(berkas).exists():
            sys.exit(f"{berkas} belum ada")
    b = json.loads(Path(a.bedah).read_text(encoding="utf-8"))
    token = json.loads(Path(a.token).read_text(encoding="utf-8"))
    acuan, lingkup = b["komponen"], b.get("lingkup", "penuh")
    halaman = potong_persen(buka(b["referensi"]), b.get("halaman"))
    lebar = 390 if b.get("lebar_desain", 1440) <= 500 else a.lebar
    skala = b.get("lebar_desain", 1440) / halaman.width  # px gambar referensi -> px CSS

    daftar = list(a.url) + [urljoin(a.url[0], h) for h in token.get("halaman", [])]
    daftar.insert(0, urljoin(a.url[0], (token.get("halaman") or ["/"])[0]))
    daftar = list(dict.fromkeys(u if urlparse(u).path else u + "/" for u in daftar))

    KELUARAN.joinpath("cocok").mkdir(parents=True, exist_ok=True)
    temuan, potret, masalah, sidik_ref = {}, {}, [], sidik(Path(b["referensi"]).read_bytes())
    saran = []
    utama, penuh = None, None
    tepi_ref = [] if lingkup == "warna" else b.get("tepi_section") or []
    tepi_utama = []
    kerja = set(token.get("halaman_kerja", []))
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        hal = br.new_page(viewport={"width": lebar, "height": 900}, reduced_motion="reduce")
        sudah_gambar = {}
        for i, url in enumerate(daftar):
            jawab = hal.goto(url, wait_until="load")
            if jawab and jawab.status >= 400:
                masalah.append(f"{url}: HTTP {jawab.status}")
                continue
            try:
                hal.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                pass
            hal.evaluate("document.fonts.ready")
            isi = hal.evaluate(AMBIL)
            layar = Image.open(io.BytesIO(hal.screenshot(full_page=True))).convert("RGB")
            if i == 0:
                utama, penuh = isi, layar
            jalur = urlparse(url).path or "/"
            if tepi_ref and jalur not in kerja:
                batas = cari_tepi(layar)
                if i == 0:
                    tepi_utama = batas
                for t in batas:
                    bentuk = syarat_tepi(tepi_ref, t["arah"])
                    if bentuk and t["lurus"]:
                        masalah.append(f"tepi section lurus (kotak) di {jalur}, {t['arah']} pada y={t['y']}px; "
                                       f"referensi: {bentuk}. Bentuk blok warnanya (references/bedah.md)")
            for e in isi["komponen"]:
                nama = e["nama"]
                if nama not in acuan:
                    saran.append(f"komponen baru (tidak dicocokkan): {nama}")
                    continue
                t = temuan.setdefault(nama, {"jumlah": 0, "beda": {}})
                t["jumlah"] += 1
                for bagian, pesan in bandingkan(acuan[nama], e, skala, lingkup):
                    if bagian not in (acuan[nama].get("sengaja_beda") or {}):
                        di = urlparse(url).path or "/"
                        t["beda"].setdefault(f"{bagian}: {pesan}", set()).add(di)
                if nama not in potret:
                    el = hal.query_selector(f'[data-cocok-id="{e["id"]}"]')
                    el.scroll_into_view_if_needed()
                    k = el.bounding_box()
                    geser = hal.evaluate("[scrollX, scrollY]")
                    # beri ruang di sekeliling, supaya bayangan dan hiasan di luar kotak ikut terlihat
                    x, y = max(0, k["x"] + geser[0] - 18), max(0, k["y"] + geser[1] - 18)
                    klip = {"x": x, "y": y, "width": k["width"] + 36, "height": min(k["height"] + 36, 4000)}
                    potret[nama] = Image.open(io.BytesIO(hal.screenshot(clip=klip, full_page=True))).convert("RGB")
            # teks dan gambar referensi tidak boleh ikut
            isi_teks = " ".join(isi["teks"].lower().split())
            for t in b.get("teks_referensi", []):
                if len(t) >= 4 and re.search(rf"(?<!\w){re.escape(' '.join(t.lower().split()))}(?!\w)", isi_teks):
                    masalah.append(f"teks referensi tersalin: \"{t}\" di {url}")
            for src in set(isi["gambar"]):
                if src not in sudah_gambar:
                    sama = "/referensi/" in src or urlparse(src).path.endswith("/" + Path(b["referensi"]).name)
                    if not sama and src.startswith("http"):
                        try:
                            sama = sidik(hal.request.get(src, timeout=10000).body()) == sidik_ref
                        except Exception:
                            pass
                    sudah_gambar[src] = sama
                if sudah_gambar[src]:
                    masalah.append(f"gambar referensi dipakai di hasil: {src[:100]} di {url}")
        br.close()

    baris, sengaja = [], []
    if penuh:
        baris.append(("KESELURUHAN: konsepnya harus terbaca sama, tetapi bukan jiplakan", halaman, penuh, None))
    for nama, k in acuan.items():
        for bagian, alasan in (k.get("sengaja_beda") or {}).items():
            sengaja.append(f"{nama}: {bagian} sengaja beda ({alasan})")
        if k.get("tidak_dipakai"):
            sengaja.append(f"{nama}: tidak dipakai ({k['tidak_dipakai']})")
            continue
        wajib = k.get("peran") in PERAN_KOTAK
        if nama not in temuan:
            if not wajib:
                continue
            masalah.append(f"{nama}: ada di referensi tetapi tidak ditemukan di hasil. Beri data-komponen=\"{nama}\", "
                           f"atau isi 'tidak_dipakai' dengan alasannya")
        beda = temuan.get(nama, {}).get("beda", {})
        judul = f"{nama}: " + ("BELUM ADA" if nama not in temuan else
                               "BEDA " + "; ".join(beda) if beda else "SAMA")
        baris.append((judul, potong_persen(buka(b["referensi"]), k["kotak"]), potret.get(nama),
                      nama in temuan and not beda))

    if lingkup != "warna" and "tepi_section" not in b:  # project lama: jangan diam-diam lolos
        masalah.append("'tepi_section' belum ada di bedah.json. Jalankan tepi.py pada referensi (references/bedah.md)")
    urutan = {}
    for t in tepi_ref:
        ke = urutan[t["arah"]] = urutan.get(t["arah"], -1) + 1  # tepi ke-n searah dipasangkan berurutan
        if t.get("sengaja_beda"):
            sengaja.append(f"tepi {t['arah']}: sengaja beda ({t['sengaja_beda']})")
            continue
        if t.get("bentuk") == "lurus":
            continue
        searah = [d for d in tepi_utama if d["arah"] == t["arah"]]
        hasil_tepi = searah[min(ke, len(searah) - 1)] if searah else None
        ok = bool(hasil_tepi) and not hasil_tepi["lurus"]
        judul = f"tepi {t['arah']} ({t['bentuk']}): " + (
            "BELUM ADA" if not hasil_tepi else "BERBENTUK, cocokkan bentuknya dengan mata" if ok else "BEDA lurus (kotak)")
        baris.append((judul, potong_persen(buka(b["referensi"]), t["kotak"]),
                      potong_tepi(penuh, hasil_tepi["y"]) if hasil_tepi else None, ok))
        if not hasil_tepi:
            masalah.append(f"tepi {t['arah']} ({t['bentuk']}) ada di referensi tetapi tidak ada di halaman utama")

    if utama and any(t.get("menimpa") and not t.get("sengaja_beda") for t in tepi_ref):
        if not any(e["lebar"] < lebar * 0.95 and e["atas"] < d["y"] - 24 and e["atas"] + e["tinggi"] > d["y"] + 24
                   for e in utama["komponen"] for d in tepi_utama):
            masalah.append("di referensi ada elemen yang menimpa batas dua section; di halaman utama belum ada "
                           "(beri data-komponen pada elemen yang menimpa; bentuknya ikut referensi, tidak harus card)")

    konsep_ref = [] if lingkup == "warna" else b.get("konsep_section")
    if not konsep_ref and lingkup != "warna":
        masalah.append("'konsep_section' belum ada di bedah.json (references/bedah.md)")
    ada = []
    if utama and konsep_ref:
        for n in konsep_ref:
            if n.get("tidak_dipakai"):
                sengaja.append(f"konsep {n['nama']}: tidak dipakai ({n['tidak_dipakai']})")
                continue
            el = next((e for e in utama["konsep"] if n["nama"] in e["nama"].split()), None)
            potongan = None
            if el:
                ada.append(n["nama"])
                potongan = penuh.crop((max(0, int(el["kiri"])), max(0, int(el["atas"])),
                                       min(penuh.width, int(el["kiri"] + el["lebar"])),
                                       min(penuh.height, int(el["atas"] + el["tinggi"]))))
            else:
                masalah.append(f"konsep '{n['nama']}' dari referensi belum ada di halaman utama "
                               f"(beri data-konsep=\"{n['nama']}\"): {n['konsep']}")
            # warna judul netral: sekonsep atau tidak hanya bisa dinilai mata
            judul = f"konsep {n['nama']}: {n['konsep']}" + ("" if el else " (BELUM ADA)")
            baris.append((judul, potong_persen(buka(b["referensi"]), n["kotak"]), potongan, None if el else False))
        tanpa = [s["nama"] for s in utama["section"]
                 if not s["konsep"] and s["nama"] not in ("header", "navigasi", "footer")]
        if tanpa:
            saran.append("section tanpa konsep referensi: " + ", ".join(tanpa))

    lembar_banding(baris, KELUARAN / "cocok" / "banding-tema.png")
    komponen = {n: {"jumlah": t["jumlah"],
                    "beda": {k: sorted(v) for k, v in t["beda"].items()} or "sama"} for n, t in temuan.items()}
    lolos = not masalah and not any(t["beda"] for t in temuan.values()) and bool(temuan)
    if not temuan:
        masalah.append("tidak ada elemen ber-atribut data-komponen, jadi tema tidak bisa dicocokkan")
    hasil = {"lolos": lolos, "komponen": komponen, "masalah": sorted(set(masalah)),
             "sengaja": sengaja, "saran": sorted(set(saran)), "konsep_halaman_utama": ada}
    teks = json.dumps(hasil, indent=2, ensure_ascii=False)
    (KELUARAN / "cocok" / "hasil.json").write_text(teks, encoding="utf-8")
    print(teks)
    print(f"Lembar banding untuk dilihat dan ditunjukkan ke user: {KELUARAN / 'cocok' / 'banding-tema.png'}")
    sys.exit(0 if lolos else 1)


if __name__ == "__main__":
    main()
