"""Kartu melayang / miring / berperspektif / kaca bergradasi: diukur, bukan ditebak.

  ruang.py petak referensi/a.jpg [--persen x,y,w,h]   -> gambar berkisi untuk membaca titik sudut (px gambar asli)
  ruang.py ukur                                        -> baca .tema/ruang/objek.json, tulis peta.png, resep.md, ruang.css
  ruang.py banding http://localhost:5173               -> bandingkan hasil dengan referensi
"""
import argparse, io, json, math, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import umum  # menolak dijalankan dari folder skill

FOLDER = Path(".tema/ruang")
TERANG = np.array([0.299, 0.587, 0.114])


def petak(a):
    im = Image.open(a.gambar).convert("RGB")
    x, y, w, h = (float(v) for v in a.persen.split(","))
    x0, y0 = int(x / 100 * im.width), int(y / 100 * im.height)
    x1, y1 = int((x + w) / 100 * im.width), int((y + h) / 100 * im.height)
    s = max(1, round(1600 / (x1 - x0)))
    k = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * s, (y1 - y0) * s), Image.LANCZOS)
    d = ImageDraw.Draw(k)
    langkah = 10 if x1 - x0 <= 320 else 25 if x1 - x0 <= 800 else 50
    for gx in range(x0 // langkah * langkah + langkah, x1, langkah):
        d.line([((gx - x0) * s, 0), ((gx - x0) * s, k.height)], fill=(90, 170, 255), width=1)
        d.text(((gx - x0) * s + 2, 2), str(gx), fill=(0, 70, 200))
    for gy in range(y0 // langkah * langkah + langkah, y1, langkah):
        d.line([(0, (gy - y0) * s), (k.width, (gy - y0) * s)], fill=(90, 170, 255), width=1)
        d.text((2, (gy - y0) * s + 2), str(gy), fill=(0, 70, 200))
    FOLDER.mkdir(parents=True, exist_ok=True)
    keluar = FOLDER / f"petak-{x0}-{y0}.png"
    k.save(keluar)
    print(f"{keluar}: angka di garis = piksel gambar asli. Catat sudut tiap kartu: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah.")


def titik(q, u, v):
    """Titik (u,v) 0-1 di dalam segi empat q."""
    atas = q[0] + (q[1] - q[0]) * u[..., None]
    bawah = q[3] + (q[2] - q[3]) * u[..., None]
    return atas + (bawah - atas) * v[..., None]


def ambil_warna(arr, p):
    x = np.clip(p[..., 0].round().astype(int), 0, arr.shape[1] - 1)
    y = np.clip(p[..., 1].round().astype(int), 0, arr.shape[0] - 1)
    return arr[y, x]


def hex_(c):
    return "#%02x%02x%02x" % tuple(int(round(float(v))) for v in np.clip(c, 0, 255))


def permukaan(arr, q):
    """Isi kartu tanpa teks/ikon (dibuang sebagai pencilan): gradasi, tepi terang, bayangan, latar halaman."""
    u, v = np.meshgrid(np.linspace(0.05, 0.95, 40), np.linspace(0.07, 0.93, 28))
    u, v = u.ravel(), v.ravel()
    isi = ambil_warna(arr, titik(q, u, v)).astype(float)
    L = isi @ TERANG
    A = np.column_stack([np.ones_like(u), u, v])
    pakai = np.abs(L - np.median(L)) < 30
    for _ in range(6):
        koef = np.linalg.lstsq(A[pakai], L[pakai], rcond=None)[0]
        sisa = np.abs(A @ koef - L)
        pakai = sisa <= max(2.5, 2.0 * np.median(sisa[pakai]))
    rgb = np.linalg.lstsq(A[pakai], isi[pakai], rcond=None)[0]
    lebar = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
    tinggi = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    pojok = np.array([[1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1]], float)
    warna4 = pojok @ rgb  # warna di keempat sudut menurut bidang linear
    utama = int(np.argmax(np.ptp(warna4, axis=0)))  # kanal yang paling berubah
    acuan = koef if np.ptp(pojok @ koef) >= 3 else rgb[:, utama]
    gx, gy = -acuan[1] / lebar, -acuan[2] / tinggi  # dari terang (atau kanal utama tinggi) ke sebaliknya
    sudut = math.degrees(math.atan2(gx, -gy)) % 360 if abs(gx) + abs(gy) > 1e-6 else 180
    nilai = pojok @ acuan
    terang, gelap = warna4[nilai.argmax()], warna4[nilai.argmin()]
    # banyak piksel tidak cocok dengan bidang linear = radial, banyak warna, atau foto
    rumit = float((np.abs(A @ rgb - isi).max(axis=1) <= 10).mean()) < 0.6
    tengah = np.median(isi[pakai], axis=0)

    pusat = q.mean(axis=0)

    def luar(jarak, sisi):  # piksel di luar tepi: sisi 0 atas, 1 kanan, 2 bawah, 3 kiri
        p0, p1 = q[sisi], q[(sisi + 1) % 4]
        t = np.linspace(0.15, 0.85, 30)[:, None]
        p = p0 + (p1 - p0) * t
        arah = p - pusat
        normal = np.array([p1[1] - p0[1], p0[0] - p1[0]], float)
        normal /= np.linalg.norm(normal) or 1
        normal *= np.sign(np.median(arah @ normal)) or 1
        return np.median(ambil_warna(arr, p + normal * jarak), axis=0)

    halaman = np.median(np.concatenate([arr[:3].reshape(-1, 3), arr[-3:].reshape(-1, 3),
                                        arr[:, :3].reshape(-1, 3), arr[:, -3:].reshape(-1, 3)]), axis=0)
    sekitar = [luar(max(14, tinggi * 0.35), s) for s in (0, 1, 2, 3)]
    sekitar = [c for c in sekitar if np.abs(c - halaman).max() <= 25]  # buang yang kena subjek atau kartu lain
    # bayangan di sekitar kartu menipu; ambil sisi yang paling dekat dengan warna halaman
    jauh = min(sekitar, key=lambda c: np.abs(c - halaman).sum()) if sekitar else halaman
    bayang = float(jauh @ TERANG - luar(4, 2) @ TERANG)
    bayang = bayang if bayang < 40 else 0.0
    pinggir = np.concatenate([ambil_warna(arr, titik(q, np.linspace(0.15, 0.85, 30), np.full(30, b)))
                              for b in (0.012, 0.988)]).astype(float)
    kilau = float(np.median(pinggir @ TERANG) - np.median(L[pakai]))
    return {"sudut": round(sudut), "terang": hex_(terang), "tengah": hex_(tengah), "gelap": hex_(gelap),
            "kontras": round(float(np.ptp(warna4, axis=0).max()), 1), "rumit": rumit,
            "pojok": np.round(warna4, 1).tolist(), "latar": hex_(jauh),
            "selisih": round(float(tengah @ TERANG - jauh @ TERANG), 1),
            "kilau": round(kilau, 1), "bayangan": round(bayang, 1)}


def geometri(q):
    atas, kanan, bawah, kiri = q[1] - q[0], q[2] - q[1], q[2] - q[3], q[3] - q[0]
    sudut = math.degrees((math.atan2(atas[1], atas[0]) + math.atan2(bawah[1], bawah[0])) / 2)
    n = np.linalg.norm
    return {"putar": round(sudut, 1), "r": float(n(kanan) / n(kiri)), "q": float(n(bawah) / n(atas)),
            "lebar": float((n(atas) + n(bawah)) / 2), "tinggi": float((n(kiri) + n(kanan)) / 2),
            "pusat": [float(v) for v in q.mean(axis=0)]}


def css_objek(nama, g, asal):
    w, h = g["lebar"], g["tinggi"]
    d = 2.5 * max(w, h)
    miring = lambda r, sisi: abs(r - 1) > 0.05 and abs(r - 1) * sisi >= 2.5  # selisih 1-2 px = salah baca
    sy = max(-0.9, min(0.9, d * (1 - g["r"]) / (1 + g["r"]) / (w / 2))) if miring(g["r"], h) else 0
    sx = max(-0.9, min(0.9, d * (g["q"] - 1) / (g["q"] + 1) / (h / 2))) if miring(g["q"], w) else 0
    ry, rx = math.degrees(math.asin(sy)), math.degrees(math.asin(sx))
    w0, h0 = w / math.cos(math.radians(ry)), h / math.cos(math.radians(rx))
    x, y = g["pusat"][0] - asal[0] - w0 / 2, g["pusat"][1] - asal[1] - h0 / 2
    t = [f"rotate({g['putar']}deg)"] if abs(g["putar"]) > 1.5 else []
    if ry or rx:
        t.append(f"perspective(calc({d:.0f} * var(--u)))")
        t += [f"rotateY({ry:.1f}deg)"] if ry else []
        t += [f"rotateX({rx:.1f}deg)"] if rx else []
    ubah = f" transform: {' '.join(t)};" if t else ""
    return (f'[data-ruang="{nama}"] {{ position: absolute; box-sizing: border-box; left: calc({x:.1f} * var(--u)); '
            f'top: calc({y:.1f} * var(--u)); width: calc({w0:.1f} * var(--u)); height: calc({h0:.1f} * var(--u));{ubah} }}')


def css_permukaan(nama, p, kaca):
    warna = [p["terang"], p["tengah"], p["gelap"]]
    if kaca:  # warna tembus yang, di atas latar halaman, menghasilkan warna terukur
        bg = np.array([int(p["latar"][i:i + 2], 16) for i in (1, 3, 5)], float)
        rgb = [np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) for c in warna]
        a = 0.7
        while a < 1 and any(((c - (1 - a) * bg) / a).min() < 0 or ((c - (1 - a) * bg) / a).max() > 255 for c in rgb):
            a = round(a + 0.05, 2)
        warna = ["rgba({}, {}, {}, {})".format(*(int(round(v)) for v in np.clip((c - (1 - a) * bg) / a, 0, 255)), a)
                 for c in rgb]
    if p["kontras"] >= 8:
        isi = f"linear-gradient({p['sudut']}deg, {warna[0]}, {warna[1]} 50%, {warna[2]})"
    else:
        isi = warna[1]
    baris = [f"background: {isi};"]
    if kaca:
        baris += ["-webkit-backdrop-filter: blur(14px) saturate(1.4);", "backdrop-filter: blur(14px) saturate(1.4);",
                  f"border: 1px solid rgba(255, 255, 255, {0.75 if p['kilau'] > 3 else 0.45 if p['kilau'] > 1.5 else 0});"]
    bayang = []
    if p["bayangan"] > 2.5:
        bayang.append(f"0 calc(8 * var(--u)) calc(20 * var(--u)) rgba(40, 30, 25, {min(0.2, p['bayangan'] / 130):.2f})")
    if kaca:
        bayang.append("inset 0 1px 0 rgba(255, 255, 255, 0.7)")
    if bayang:
        baris.append(f"box-shadow: {', '.join(bayang)};")
    return f'[data-ruang="{nama}"] {{ ' + " ".join(baris) + " }"


def lengkung(t):
    """Titik-titik garis menjadi kurva halus (Catmull-Rom ke Bezier)."""
    d = f"M{t[0][0]},{t[0][1]}"
    for i in range(len(t) - 1):
        a, b, c, e = t[max(i - 1, 0)], t[i], t[i + 1], t[min(i + 2, len(t) - 1)]
        d += (f"C{b[0] + (c[0] - a[0]) / 6:.1f},{b[1] + (c[1] - a[1]) / 6:.1f} "
              f"{c[0] - (e[0] - b[0]) / 6:.1f},{c[1] - (e[1] - b[1]) / 6:.1f} {c[0]},{c[1]}")
    return d


def ukur(a):
    spek = json.loads((FOLDER / "objek.json").read_text(encoding="utf-8"))
    im = Image.open(spek["referensi"]).convert("RGB")
    arr = np.asarray(im)
    px, py, pw, ph = spek.get("panggung") or [0, 0, im.width, im.height]
    peta, css, baris, hasil = im.copy(), [], [], []
    d = ImageDraw.Draw(peta)
    for o in spek["objek"]:
        q = np.array(o["sudut"], float)
        g, p = geometri(q), permukaan(arr, q)
        kaca = o.get("material") == "kaca"
        hasil.append({"nama": o["nama"], "lapis": o.get("lapis"), "material": o.get("material", "padat"),
                      "quad": o["sudut"], "geo": g, "permukaan": p})
        d.line([tuple(v) for v in q] + [tuple(q[0])], fill=(235, 0, 90), width=1)
        d.text(tuple(q[0] + [2, -11]), o["nama"], fill=(235, 0, 90))
        css += [css_objek(o["nama"], g, (px, py)), css_permukaan(o["nama"], p, kaca)]
        if p["rumit"]:
            css.append(f'/* PERINGATAN {o["nama"]}: permukaan bukan gradasi linear. Baris latar di atas TIDAK akurat: '
                       f'lihat potongannya dan tulis radial/conic/banyak-warna sendiri. */')
        cekung = "" if abs(g["r"] - 1) <= 0.04 else f", sisi {'kanan' if g['r'] < 1 else 'kiri'} menjauh"
        if abs(g["q"] - 1) > 0.04:
            cekung += f", sisi {'atas' if g['q'] > 1 else 'bawah'} menjauh"
        rupa = "RUMIT: tulis sendiri dari potongan" if p["rumit"] else (f"GRADASI {p['sudut']}deg {p['terang']} -> {p['gelap']}" if p["kontras"] >= 8 else f"polos {p['tengah']}")
        baris.append(f"| {o['nama']} | {o.get('lapis') or '-'} | {g['putar']:+}°{cekung} | "
                     f"{g['lebar'] / pw * 100:.0f}% | {o.get('material', 'padat')} | {rupa} |")
    orbit_svg = ""
    o = spek.get("orbit")
    if o:
        cx, cy = (o["kiri"][0] + o["kanan"][0]) / 2, (o["atas"][1] + o["bawah"][1]) / 2
        rx, ry = (o["kanan"][0] - o["kiri"][0]) / 2, (o["bawah"][1] - o["atas"][1]) / 2
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(235, 0, 90))
        garis = "".join(f'<path d="{lengkung([(x - px, y - py) for x, y in g])}"/>' for g in spek.get("garis", []))
        orbit_svg = (f'<svg data-orbit viewBox="0 0 {pw} {ph}" style="position:absolute;inset:0;width:100%;height:100%" '
                     f'fill="none" stroke="currentColor" stroke-opacity=".18" aria-hidden="true">'
                     f'<ellipse cx="{cx - px}" cy="{cy - py}" rx="{rx}" ry="{ry}"/>{garis}</svg>')
    FOLDER.mkdir(parents=True, exist_ok=True)
    peta = peta.resize((peta.width * 2, peta.height * 2), Image.LANCZOS)
    peta.save(FOLDER / "peta.png")
    (FOLDER / "hasil.json").write_text(json.dumps({"panggung": [px, py, pw, ph], "subjek": spek.get("subjek"),
                                                   "orbit": o, "objek": hasil}, indent=1), encoding="utf-8")
    awal = (f"[data-panggung] {{ position: relative; width: 100%; aspect-ratio: {pw} / {ph}; container-type: inline-size; "
            f"--u: calc(100cqw / {pw}); }}")
    if spek.get("subjek"):
        sx, sy, sw, sh = spek["subjek"]
        awal += (f"\n[data-subjek] {{ position: absolute; left: calc({sx - px} * var(--u)); top: calc({sy - py} * var(--u)); "
                 f"width: calc({sw} * var(--u)); height: calc({sh} * var(--u)); object-fit: contain; "
                 f"object-position: bottom; z-index: 2; }}\n[data-orbit] {{ z-index: 1; }}")
    for o_ in hasil:
        css.append(f'[data-ruang="{o_["nama"]}"] {{ z-index: {1 if o_["lapis"] == "belakang" else 3}; }}')
    (FOLDER / "ruang.css").write_text(awal + "\n" + "\n".join(css) + "\n", encoding="utf-8")
    teks = f"""# Resep ruang: komposisi melayang

Diukur dari referensi. Susunan, kemiringan, lapisan, dan permukaan diikuti; ISI tiap kartu dari proyek sendiri.

| kartu | lapis | miring | lebar | material | isi permukaan |
|---|---|---|---|---|---|
""" + "\n".join(baris) + f"""

## Cara membangun
- Sudut membulat (`border-radius`) tidak diukur: samakan dengan referensi.
- Salin {FOLDER / 'ruang.css'} apa adanya. Jangan mengganti latar kartu dengan putih polos.
- Struktur: <div data-panggung> berisi {'<img data-subjek> (foto tanpa latar), ' if spek.get('subjek') else ''}tiap <div data-ruang="nama" data-komponen="..."> (nama komponennya dicantumkan di 'wadah' konsep section){', dan SVG orbit di bawah' if o else ''}.
- Ukuran huruf dan jarak di dalam kartu juga pakai var(--u), supaya ikut mengecil. Isi tidak boleh meluber.
- "belakang" = di balik subjek (sebagian boleh tertutup), "depan" = menimpa subjek. Wajah tidak tertutup.
- Kartu tidak menimpa judul atau tombol.
- Di layar sempit (<700px) lepas posisi absolut dan transform: subjek lalu 2-3 kartu bersusun.
{chr(10) + '## Orbit' + chr(10) + orbit_svg + chr(10) if orbit_svg else ''}
## Buktikan
ruang.py banding <url>
"""
    (FOLDER / "resep.md").write_text(teks, encoding="utf-8")
    print(f"BUKA {FOLDER / 'peta.png'}: garis merah harus menempel di tepi tiap kartu. Kalau meleset, betulkan objek.json.\n\n{teks}")


JS_UKUR = r"""() => {
  const panggung = document.querySelector('[data-panggung]');
  if (!panggung) return null;
  panggung.scrollIntoView({block: 'start'});
  const P = panggung.getBoundingClientRect(), kotak = r => [r.left, r.top, r.width, r.height];
  const objek = {};
  for (const e of panggung.querySelectorAll('[data-ruang]')) {
    const tanda = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([x, y]) => {
      const t = document.createElement('i');
      t.style.cssText = `position:absolute;left:${x * e.offsetWidth - e.clientLeft}px;top:${y * e.offsetHeight - e.clientTop}px;width:0;height:0;margin:0;padding:0`;
      e.appendChild(t); return t; });
    const quad = tanda.map(t => { const r = t.getBoundingClientRect(); return [r.left, r.top]; });
    tanda.forEach(t => t.remove());
    objek[e.dataset.ruang] = {quad, kotak: kotak(e.getBoundingClientRect()),
      luber: e.scrollHeight > e.clientHeight + 3 || e.scrollWidth > e.clientWidth + 3,
      blur: /blur/.test(getComputedStyle(e).backdropFilter || '')};
  }
  const s = panggung.querySelector('[data-subjek]'), o = panggung.querySelector('[data-orbit] ellipse, ellipse[data-orbit]');
  const teks = [...(panggung.closest('[data-section]') || document.body).querySelectorAll('h1,h2,p,a,button')]
    .filter(e => !e.closest('[data-ruang]') && e.checkVisibility({checkOpacity: true}))
    .map(e => { const r = document.createRange(); r.selectNodeContents(e);
      const b = /^(A|BUTTON)$/.test(e.tagName) ? e.getBoundingClientRect() : r.getBoundingClientRect();
      return {tag: e.tagName, isi: e.textContent.trim().slice(0, 30), kotak: kotak(b)}; });
  return {panggung: kotak(P), objek, teks, subjek: s && kotak(s.getBoundingClientRect()),
          orbit: o && kotak(o.getBoundingClientRect())};
}"""

JS_LAPIS = r"""({nama, titik}) => {
  const k = document.querySelector(`[data-ruang="${nama}"]`), s = document.querySelector('[data-subjek]');
  for (const [x, y] of titik) {
    const tumpuk = document.elementsFromPoint(x, y);
    const i = tumpuk.findIndex(e => k === e || k.contains(e)), j = tumpuk.indexOf(s);
    if (i >= 0 && j >= 0) return i < j ? 'depan' : 'belakang';
  }
  return null;
}"""


def potong_luas(a, b):
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)


def periksa(hal):
    """Kembalikan (salah, ingat). Halaman sudah dimuat di hal."""
    ref = json.loads((FOLDER / "hasil.json").read_text(encoding="utf-8"))
    px, py, pw, ph = ref["panggung"]
    hal.add_style_tag(content="*{animation:none!important;transition:none!important}")
    tinggi = hal.evaluate("() => document.querySelector('[data-panggung]')?.getBoundingClientRect().height || 0")
    lebar_layar = hal.viewport_size["width"]
    hal.set_viewport_size({"width": lebar_layar, "height": int(max(900, tinggi + 120))})  # semua kartu harus terpotret
    d = hal.evaluate(JS_UKUR)
    if not d:
        return ["tidak ada elemen data-panggung: komposisi melayang dari referensi belum dibangun (lihat .tema/ruang/resep.md)"], []
    X, Y, W, H = d["panggung"]
    s = pw / W  # px hasil -> px referensi
    keref = lambda x, y: [(x - X) * s + px, (y - Y) * s + py]
    salah, ingat = [], []
    hal.add_style_tag(content="[data-ruang],[data-subjek]{pointer-events:auto!important}")
    for o in ref["objek"]:
        n, g = o["nama"], o["geo"]
        r = d["objek"].get(n)
        if not r:
            salah.append(f"{n}: kartu dari referensi tidak ada (data-ruang=\"{n}\")")
            continue
        q = np.array([keref(*p) for p in r["quad"]])
        h = geometri(q)
        geser = math.dist(h["pusat"], g["pusat"]) / pw
        if geser > 0.05:
            salah.append(f"{n}: posisi meleset {geser * 100:.0f}% lebar panggung")
        if not 0.75 <= h["lebar"] / g["lebar"] <= 1.25:
            salah.append(f"{n}: lebar {h['lebar'] / g['lebar']:.2f}x referensi")
        if abs(h["putar"] - g["putar"]) > 3.5:
            salah.append(f"{n}: putaran {h['putar']:+.0f}°, referensi {g['putar']:+.0f}°")
        for kunci, arti in (("r", "kiri-kanan"), ("q", "atas-bawah")):
            a, b = g[kunci] - 1, h[kunci] - 1
            if abs(a) > 0.06 and (a * b <= 0 or abs(b) < abs(a) * 0.5):
                salah.append(f"{n}: datar. Referensi miring ke dalam ({arti}); pakai perspective + rotate dari ruang.css")
        if r["luber"]:
            salah.append(f"{n}: isinya meluber dari kartu; kecilkan huruf dengan var(--u)")
        if o["lapis"] and ref.get("subjek") and d["subjek"]:
            u, v = np.meshgrid(np.linspace(0.08, 0.92, 9), np.linspace(0.1, 0.9, 7))
            titik_ = titik(np.array(r["quad"], float), u.ravel(), v.ravel()).tolist()
            dapat = hal.evaluate(JS_LAPIS, {"nama": n, "titik": titik_})
            luas = o["geo"]["lebar"] * o["geo"]["tinggi"]
            xs, ys = [p[0] for p in o["quad"]], [p[1] for p in o["quad"]]
            tindih = potong_luas([min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)], ref["subjek"])
            if dapat and dapat != o["lapis"]:
                salah.append(f"{n}: harusnya di {o['lapis']} subjek, sekarang di {dapat}")
            elif not dapat and tindih > 0.15 * luas:
                ingat.append(f"{n}: di referensi bersinggungan dengan subjek, di hasil tidak; lihat potretnya")
        for t in d["teks"]:
            luas = potong_luas(r["kotak"], t["kotak"])
            if luas > 0.08 * min(r["kotak"][2] * r["kotak"][3], t["kotak"][2] * t["kotak"][3]):
                salah.append(f"{n}: menimpa {t['tag'].lower()} \"{t['isi']}\"")
        if o["material"] == "kaca" and not r["blur"]:
            salah.append(f"{n}: material kaca tanpa backdrop-filter blur")
    if ref.get("subjek"):
        if not d["subjek"]:
            salah.append("subjek (data-subjek) tidak ada")
        else:
            sx, sy, sw, sh = ref["subjek"]
            a = keref(d["subjek"][0], d["subjek"][1])
            lebar = d["subjek"][2] * s
            if abs(a[0] + lebar / 2 - sx - sw / 2) > 0.06 * pw or abs(a[1] - sy) > 0.08 * ph or not 0.8 <= lebar / sw <= 1.25:
                salah.append("subjek: posisi atau besarnya beda jauh dari referensi")
    if ref.get("orbit"):
        o = ref["orbit"]
        if not d["orbit"]:
            salah.append("orbit: garis elips yang mengikat kartu belum ada (data-orbit, SVG di resep)")
        else:
            lebar, tinggi = d["orbit"][2] * s, d["orbit"][3] * s
            if not 0.85 <= lebar / (o["kanan"][0] - o["kiri"][0]) <= 1.15 or \
                    not 0.65 <= tinggi / (o["bawah"][1] - o["atas"][1]) <= 1.45:
                salah.append("orbit: ukuran atau kepipihan elips beda dari referensi")

    # permukaan: isi kartu disembunyikan, lalu diukur dengan cara yang sama seperti referensi
    hal.add_style_tag(content="[data-ruang] *{visibility:hidden!important}[data-ruang]{color:transparent!important;text-shadow:none!important}"
                              "[data-subjek],[data-orbit]{visibility:hidden!important}")
    for o in ref["objek"]:
        n, p = o["nama"], o["permukaan"]
        r = d["objek"].get(n)
        if not r:
            continue
        hal.evaluate("""n => { for (const e of document.querySelectorAll('[data-ruang]'))
            e.style.setProperty('visibility', e.dataset.ruang === n ? 'visible' : 'hidden', 'important'); }""", n)
        hal.evaluate("() => document.querySelector('[data-panggung]').scrollIntoView({block: 'start'})")
        baru = hal.evaluate("n => { const P = document.querySelector('[data-panggung]').getBoundingClientRect(); return [P.left, P.top]; }", n)
        arr = np.asarray(Image.open(io.BytesIO(hal.screenshot(full_page=False))).convert("RGB"))
        q = np.array(r["quad"], float) - [X - baru[0], Y - baru[1]]
        h = permukaan(arr, q)
        if p["rumit"]:
            if not h["rumit"] and h["kontras"] < 8:
                salah.append(f"{n}: permukaan masih polos, referensi bergradasi rumit")
            else:
                ingat.append(f"{n}: gradasi rumit tidak bisa dibandingkan angka; bandingkan dengan mata")
            continue
        if p["kontras"] >= 8:
            relatif = lambda s: np.array(s["pojok"]) - np.mean(s["pojok"], axis=0)
            if h["kontras"] < 0.5 * p["kontras"]:
                salah.append(f"{n}: permukaan masih polos (gradasi {h['kontras']:.0f}, referensi {p['kontras']:.0f}). "
                             f"Pakai latar dari ruang.css")
            elif np.abs(relatif(h) - relatif(p)).max() > 0.5 * p["kontras"]:
                salah.append(f"{n}: arah atau warna gradasi beda (referensi {p['sudut']}° {p['terang']} ke {p['gelap']})")
        warna = lambda s: np.array([int(s["tengah"][i:i + 2], 16) for i in (1, 3, 5)])
        if abs(h["selisih"] - p["selisih"]) <= 8 and np.abs(warna(h) - warna(p)).max() > 35:
            salah.append(f"{n}: warna kartu beda ({h['tengah']}, referensi {p['tengah']})")
        if abs(h["selisih"] - p["selisih"]) > 8:
            salah.append(f"{n}: warna kartu dibanding latar {h['selisih']:+.0f}, referensi {p['selisih']:+.0f} "
                         f"({'terlalu terang' if h['selisih'] > p['selisih'] else 'terlalu gelap'})")
    return salah, ingat


def banding(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        hal = br.new_page(viewport={"width": a.lebar, "height": 1100}, reduced_motion="reduce")
        hal.goto(a.url, wait_until="load")
        hal.wait_for_timeout(700)
        salah, ingat = periksa(hal)
        br.close()
    if ingat:
        print("PERIKSA LAGI:\n- " + "\n- ".join(ingat))
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("Susunan, kemiringan, lapisan, dan permukaan kartu sesuai referensi. Tetap lihat potretnya.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("petak"); s.add_argument("gambar"); s.add_argument("--persen", default="0,0,100,100"); s.set_defaults(f=petak)
    s = sub.add_parser("ukur"); s.set_defaults(f=ukur)
    s = sub.add_parser("banding"); s.add_argument("url"); s.add_argument("--lebar", type=int, default=1440); s.set_defaults(f=banding)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
