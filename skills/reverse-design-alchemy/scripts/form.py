"""Form harus ikut tema (bukan tampilan bawaan atau tempelan) dan tetap enak diisi.

  form.py cek http://...
Panduan: references/form.md
"""
import argparse, sys

import umum  # noqa: F401  (penjaga: jangan jalan dari folder skill)

SENTUHAN = ("aset", "motif", "penekanan", "pilihan", "ringkasan", "langkah", "bentuk")
GAYA = ("kotak", "garis", "pil", "tebal", "kaca", "bidang")

FORM = """() => [...document.querySelectorAll('form')].map((f, i) => ({i, cari: f.getAttribute('role') === 'search'
  || !!f.closest('[role=search]') || (f.querySelectorAll('input, select, textarea').length === 1 && !!f.querySelector('[type=search]'))}))
  .filter(f => !f.cari).map(f => f.i)"""

PERIKSA = r"""([f, SENTUHAN, GAYA]) => {
  const salah = [], tampak = e => e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
  if (!GAYA.includes(f.dataset.form)) salah.push(`beri data-form dengan gaya isian dari referensi (${GAYA.join(', ')})`);
  const huruf = e => getComputedStyle(e).fontFamily.split(',')[0].replace(/["']/g, '').trim().toLowerCase();
  const tema = new Set([document.body, f, ...document.querySelectorAll('h1, h2')].map(huruf));
  for (const el of f.querySelectorAll('input, select, textarea')) {
    if (['hidden', 'submit', 'button', 'reset', 'image'].includes(el.type)) continue;
    const n = el.name || el.id || el.type, s = getComputedStyle(el);
    if (!el.labels?.length && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby'))
      salah.push(`${n}: tidak punya label (placeholder saja hilang begitu diketik)`);
    if (/radio|checkbox/.test(el.type)) {
      if (s.appearance !== 'none' && +s.opacity > 0 && el.getBoundingClientRect().width > 2 && s.accentColor === 'auto')
        salah.push(`${n}: ${el.type} masih bawaan browser (pakai .f-pilihan atau beri warna tema)`);
      continue;
    }
    if (!tampak(el) || el.type === 'range' || el.type === 'file') continue;
    if ((el.tagName === 'SELECT' && s.appearance !== 'none') || /inset|groove/.test(s.borderTopStyle) || s.borderTopColor === 'rgb(118, 118, 118)')
      salah.push(`${n}: masih tampilan bawaan browser`);
    if (!tema.has(huruf(el))) salah.push(`${n}: huruf isian (${huruf(el)}) bukan huruf tema; pakai font: inherit`);
    if (parseFloat(s.fontSize) < 16) salah.push(`${n}: huruf ${s.fontSize}; di bawah 16px ponsel membesarkan layar sendiri`);
    if (el.getBoundingClientRect().height < 43.5) salah.push(`${n}: tinggi ${Math.round(el.getBoundingClientRect().height)}px, minimal 44px`);
  }
  const tombol = f.querySelector('button[type=submit], button:not([type]), input[type=submit]');
  const teks = (tombol?.innerText || tombol?.value || '').trim();
  if (!tombol) salah.push('tidak ada tombol kirim');
  else if (/^(submit|kirim|send|ok)$/i.test(teks)) salah.push(`tombol "${teks}": sebut hasilnya, mis. "Pesan meja" atau "Daftar kelas"`);
  const mungil = !!f.closest('footer') || f.querySelectorAll('input:not([type=hidden]):not([type=submit]), select, textarea').length <= 1;
  if (!document.querySelector('[data-sidebar]') && !mungil) {  // halaman untuk pengunjung: form harus terasa bagian dari tema
    const daerah = f.closest('[data-section]') || f.parentElement;
    const ada = q => [...daerah.querySelectorAll(q)].find(tampak);
    const bukti = {
      aset: () => { const a = ada('[data-aset]'); if (!a) return false; const k = a.getBoundingClientRect();
        return k.width >= 120 && k.height >= 120 && (a.tagName !== 'IMG' || a.naturalWidth > 0); },
      motif: () => !!ada('[data-motif]'), penekanan: () => !!ada('[data-tekan]'), pilihan: () => !!ada('.f-pilihan, [data-pilihan]'),
      ringkasan: () => !!ada('[data-ringkas]'), langkah: () => f.querySelectorAll('[data-langkah]').length >= 2,
      bentuk: () => { const b = ada('[data-bentuk]'); if (!b) return false; const s = getComputedStyle(b);
        return s.clipPath !== 'none' || Math.max(parseFloat(s.borderTopLeftRadius), parseFloat(s.borderBottomRightRadius)) >= 24; },
    };
    const tulis = (f.dataset.sentuhan || '').split(/\s+/).filter(Boolean);
    const sah = tulis.filter(t => bukti[t] && bukti[t]());
    for (const t of tulis.filter(t => !sah.includes(t))) salah.push(`sentuhan "${t}" ditulis tetapi tidak ditemukan di halaman`);
    if (sah.length < 2) salah.push(`form masih polos: isi data-sentuhan dengan minimal 2 dari ${SENTUHAN.join(', ')} yang benar-benar terpasang`);
  }
  return salah;
}"""

GAYA_FOKUS = """e => [e, e.nextElementSibling, e.closest('label')].filter(Boolean).map(x => { const s = getComputedStyle(x);
  return [s.outlineStyle, s.outlineColor, s.outlineWidth, s.boxShadow, s.borderColor, s.borderBottomWidth, s.backgroundColor].join('~'); })"""
TANPA_PESAN = """f => [...f.querySelectorAll('[required]')].filter(e => e.getClientRects().length && !e.validity.valid).filter(e => {
  const p = e.getAttribute('aria-describedby') && document.getElementById(e.getAttribute('aria-describedby').split(' ')[0]);
  return e.getAttribute('aria-invalid') !== 'true' || !p || !p.getClientRects().length || !p.textContent.trim(); }).map(e => e.name || e.id)"""


def fokus(hal, f):
    salah, hal_ini = [], f.locator("input:not([type=hidden]):not([type=submit]), select, textarea")
    hal.keyboard.press("Shift")
    for i in range(min(hal_ini.count(), 8)):
        el = hal_ini.nth(i)
        if not el.is_visible():
            continue
        hal.evaluate("document.activeElement && document.activeElement.blur()")
        hal.wait_for_timeout(230)
        diam = el.evaluate(GAYA_FOKUS)
        el.focus()
        hal.wait_for_timeout(230)
        aktif = el.evaluate(GAYA_FOKUS)
        nama = el.get_attribute("name") or el.get_attribute("id") or f"isian ke-{i + 1}"
        if diam == aktif:
            salah.append(f"{nama}: saat difokus tidak ada tanda apa pun")
        elif any(a.split("~")[0] == "auto" for a in aktif):
            salah.append(f"{nama}: tanda fokus masih bawaan browser; beri warna aksen tema")
    return salah


def periksa(br, urls, lebar=(1440, 390)):
    salah = []
    for url in urls:
        for w in lebar:
            di = f"{url.rsplit('/', 1)[-1] or url} ({w}px)"
            hal = br.new_page(viewport={"width": w, "height": 900}, reduced_motion="reduce")
            hal.goto(url, wait_until="load")
            hal.wait_for_timeout(200)
            for i in hal.evaluate(FORM):
                f = hal.locator("form").nth(i)
                temuan = f.evaluate("(f, a) => (" + PERIKSA + ")([f, ...a])", [list(SENTUHAN), list(GAYA)])
                if w == lebar[0]:
                    temuan += fokus(hal, f)
                    if f.locator("[required]").count():
                        tombol = f.locator("[data-lanjut], button[type=submit], button:not([type]), input[type=submit]")
                        nyata = next((tombol.nth(n) for n in range(tombol.count()) if tombol.nth(n).is_visible()), None)
                        if nyata:
                            nyata.click(timeout=3000)
                            hal.wait_for_timeout(300)
                            bisu = f.evaluate(TANPA_PESAN)
                            if bisu:
                                temuan.append(f"dikirim kosong tidak ada pesan salah di: {', '.join(bisu)} (muat form.js)")
                salah += [f"{di} form {i + 1}: {m}" for m in temuan]
            if hal.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") > 1 and hal.evaluate(FORM):
                salah.append(f"{di}: halaman berform bisa digeser ke samping")
            hal.close()
    return salah


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("perintah", choices=("cek",))
    p.add_argument("url", nargs="+")
    a = p.parse_args()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        salah = periksa(br, a.url)
        br.close()
    if salah:
        print("BELUM LOLOS:\n- " + "\n- ".join(salah))
        sys.exit(1)
    print("Form lolos.")


if __name__ == "__main__":
    main()
