"""Animasi masuk: disarankan dari isi tiap section, lalu batasannya diperiksa di halaman jadi.

  animasi.py saran http://...     tiap section: animasi apa yang cocok, atau diam
  animasi.py cek http://...       tiap section sudah diputuskan, tidak berlebihan, dan isi tidak hilang
Panduan: references/animasi.md
"""
import argparse, sys

import umum  # noqa: F401  (penjaga: jangan jalan dari folder skill)

JENIS = ("naik", "muncul", "samping-kiri", "samping-kanan", "tumbuh", "tirai", "hitung", "garis")

SARAN = r"""() => [...document.querySelectorAll('[data-section]')].map((s, i) => {
  const teks = s.innerText.trim(), h = s.getBoundingClientRect().height;
  const besar = [...s.querySelectorAll('img, picture, video')].filter(g => g.getBoundingClientRect().width > innerWidth * .28);
  const kecil = s.querySelectorAll('img, svg').length;
  const deret = [...s.querySelectorAll('*')].find(w => { const a = [...w.children].filter(c => c.getBoundingClientRect().height > 70);
    return a.length >= 3 && a.length === w.children.length && new Set(a.map(c => c.tagName + Math.round(c.getBoundingClientRect().width / 20))).size === 1; });
  const angka = [...s.querySelectorAll('*')].filter(e => !e.children.length && /^\D{0,4}\d[\d.,]*\D{0,4}$/.test(e.textContent.trim())
    && parseFloat(getComputedStyle(e).fontSize) >= 28).length;
  let saran, sebab;
  if (document.querySelector('[data-sidebar]')) [saran, sebab] = ['diam', 'layar kerja: data harus langsung terbaca'];
  else if (s.querySelector('form, table, input, textarea, select')) [saran, sebab] = ['diam', 'orang datang untuk mengisi atau membandingkan'];
  else if (angka >= 2) [saran, sebab] = ['data-anim="hitung" pada tiap angka besar', 'angka pencapaian; pakai hanya kalau angkanya asli'];
  else if (teks.length > 700 && besar.length === 0) [saran, sebab] = ['diam', 'bacaan panjang, gerak mengganggu membaca'];
  else if (i === 0) [saran, sebab] = ['judul "naik"' + (besar.length ? ', foto utama "tumbuh"' : ''), 'pembuka: satu koreografi singkat'];
  else if (deret) [saran, sebab] = [`data-urut="${deret.querySelector('img') ? 'tumbuh' : 'naik'}" pada wadah deretan`, 'item sejenis masuk bergantian'];
  else if (besar.length === 1 && teks.length > 40) [saran, sebab] = ['foto "tirai" atau "samping-*", teks diam atau "muncul"', 'satu gambar besar mendampingi teks'];
  else if (kecil >= 4 && teks.length < 120) [saran, sebab] = ['diam (atau satu "muncul" untuk seluruh deretan)', 'deretan logo atau ikon hanyalah pendukung'];
  else [saran, sebab] = ['diam', 'tidak ada isi yang perlu ditonjolkan'];
  return {section: s.dataset.section || String(i + 1), saran, sebab};
})"""

PERIKSA = r"""(JENIS) => {
  const salah = [], kerja = !!document.querySelector('[data-sidebar]');
  const nama = e => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '')
    + (e.closest('[data-section]') ? ` di section ${e.closest('[data-section]').dataset.section}` : '');
  const semua = [...document.querySelectorAll('[data-anim], [data-urut]')];
  const butir = semua.flatMap(e => e.hasAttribute('data-urut') ? [...e.children].map(a => [a, e.getAttribute('data-urut') || 'naik', e])
    : [[e, e.getAttribute('data-anim') || 'naik', e]]);
  if (kerja && semua.length) salah.push('layar kerja (ada data-sidebar): jangan beri animasi masuk sama sekali');
  for (const [el, jenis, induk] of butir) {
    if (!JENIS.includes(jenis)) salah.push(`${nama(induk)}: jenis "${jenis}" tidak dikenal (${JENIS.join(', ')})`);
    const terlarang = el.closest('nav, footer, form, table, [data-sidebar], [data-cahaya], [role=alert], [role=dialog]')
      || el.querySelector('form, table, input, select, textarea, nav');
    if (terlarang) salah.push(`${nama(el)}: tidak boleh beranimasi (menu, form, tabel, footer, atau peringatan harus langsung ada)`);
    if (el.closest('[data-foto]')) salah.push(`${nama(el)}: bingkai foto ganti jangan dianimasikan satu-satu; gerakkan wadah data-ganti`);
    if (el.innerText && el.innerText.trim().length > 420) salah.push(`${nama(el)}: teks panjang (${el.innerText.trim().length} huruf) jangan digerakkan`);
    if (el.parentElement.closest('[data-anim], [data-urut] > *')) salah.push(`${nama(el)}: animasi di dalam animasi`);
    if (jenis === 'hitung' && !/\d/.test(el.textContent)) salah.push(`${nama(el)}: "hitung" hanya untuk angka`);
  }
  const sections = [...document.querySelectorAll('[data-section]')];
  if (!sections.length) salah.push('tidak ada data-section: beri tiap section atribut itu supaya keputusannya bisa diperiksa');
  const pakai = [];
  for (const s of sections) {
    const n = s.dataset.section || '?';
    const isi = butir.filter(([el]) => s === el || s.contains(el));
    const diam = s.getAttribute('data-diam');
    if (diam !== null && diam.trim().split(/\s+/).length < 3) salah.push(`section ${n}: data-diam harus berisi alasan minimal 3 kata`);
    if (diam !== null && isi.length) salah.push(`section ${n}: ditandai diam tetapi ada animasinya`);
    if (diam === null && !isi.length && !kerja) salah.push(`section ${n}: belum diputuskan. Beri data-anim/data-urut, atau data-diam="alasan"`);
    if (!isi.length) continue;
    const jenis = new Set(isi.map(x => x[1]));
    pakai.push([...jenis].sort().join('+'));
    if (isi.length > 9) salah.push(`section ${n}: ${isi.length} benda bergerak; gerakkan wadahnya saja (maksimal 9)`);
    if (jenis.size > 2) salah.push(`section ${n}: ${jenis.size} jenis gerak sekaligus (maksimal 2)`);
  }
  if (sections.length >= 4 && pakai.length === sections.length) salah.push('semua section bergerak: sisakan minimal satu yang diam');
  if (pakai.length >= 3 && new Set(pakai).size === 1) salah.push('semua section memakai gerak yang sama (ciri template): sesuaikan dengan isinya');
  const ragam = new Set(butir.map(x => x[1]).filter(j => j !== 'hitung' && j !== 'garis').map(j => j.split('-')[0]));
  if (ragam.size > 3) salah.push(`terlalu ramai: ${[...ragam].join(', ')}. Maksimal 3 jenis gerak per halaman`);
  return {salah: [...new Set(salah)], jumlah: butir.length};
}"""

# elemen yang masih tidak terlihat
TERSEMBUNYI = """() => [...document.querySelectorAll('[data-anim], [data-urut] > *')].filter(e => {
  let o = 1; for (let p = e; p; p = p.parentElement) o *= +getComputedStyle(p).opacity;
  return e.getClientRects().length && (o < .95 || e.hasAttribute('data-anim-tunggu')); }).length"""


def periksa(br, urls, lebar=(1440, 390)):
    """br = browser Playwright. Gerak dinyalakan di sini; script lain memotret dengan gerak dikurangi."""
    salah = []
    for url in urls:
        for w in lebar:
            di = f"{url.rsplit('/', 1)[-1] or url} ({w}px)"
            hal = br.new_page(viewport={"width": w, "height": 850}, reduced_motion="no-preference")
            hal.goto(url, wait_until="load")
            geser = hal.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            hal.wait_for_timeout(300)
            h = hal.evaluate(PERIKSA, list(JENIS))
            salah += [f"{di}: {m}" for m in h["salah"]]
            if h["jumlah"]:
                if not hal.evaluate("typeof window.pasangAnimasi === 'function'"):
                    salah.append(f"{di}: animasi ditulis tetapi animasi.js belum dimuat, jadi tidak bergerak")
                tinggi = hal.evaluate("document.documentElement.scrollHeight")
                for y in range(0, tinggi + 500, 500):
                    hal.evaluate(f"scrollTo({{top: {y}, behavior: 'instant'}})")
                    hal.wait_for_timeout(90)
                hal.wait_for_timeout(1500)
                n = hal.evaluate(TERSEMBUNYI)
                if n:
                    salah.append(f"{di}: {n} benda tetap tidak terlihat sesudah halaman digulir sampai bawah")
                if hal.evaluate("document.getAnimations().some(a => a.effect.getTiming().iterations === Infinity "
                                "&& a.effect.target?.closest('[data-anim], [data-urut]'))"):
                    salah.append(f"{di}: ada gerak tanpa henti pada benda beranimasi masuk")
            if geser <= 1 and hal.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") > 1:
                salah.append(f"{di}: animasi membuat halaman bisa digeser ke samping")
            hal.close()
        for keadaan, opsi in (("gerak dikurangi", {"reduced_motion": "reduce"}), ("JavaScript mati", {"java_script_enabled": False})):
            konteks = br.new_context(viewport={"width": 1440, "height": 850}, **opsi)
            hal = konteks.new_page()
            hal.goto(url, wait_until="load")
            if keadaan == "gerak dikurangi":
                hal.wait_for_timeout(300)
            n = hal.evaluate(TERSEMBUNYI)  # evaluate tetap jalan walau script halaman dimatikan
            if n:
                salah.append(f"{url.rsplit('/', 1)[-1]}: saat {keadaan}, {n} benda tidak terlihat")
            konteks.close()
    return salah


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("perintah", choices=("saran", "cek"))
    p.add_argument("url", nargs="+")
    a = p.parse_args()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        if a.perintah == "saran":
            for url in a.url:
                hal = br.new_page(viewport={"width": 1440, "height": 850}, reduced_motion="reduce")
                hal.goto(url, wait_until="load")
                daftar = hal.evaluate(SARAN)
                print(f"== {url}" + ("" if daftar else ": belum ada data-section"))
                for d in daftar:
                    print(f"  {d['section']}: {d['saran']}  ({d['sebab']})")
                hal.close()
            print('Ini usulan dari isinya; kamu yang memutuskan. Tulis di HTML; section tanpa gerak diberi data-diam="alasan".')
            br.close()
            return
        salah = periksa(br, a.url)
        br.close()
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("Animasi lolos.")


if __name__ == "__main__":
    main()
