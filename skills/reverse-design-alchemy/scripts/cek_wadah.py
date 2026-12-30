"""Cegah card tambahan dan foto yang salah perlakuan.

1. Wadah: elemen berpermukaan sendiri (latar, border, atau bayangan) hanya boleh yang namanya tercantum di
   'wadah' pada konsep section itu (bedah.json). Daftar kosong berarti section itu tanpa card.
2. Aset: tiap 'slot_aset' harus ada (data-slot="<nama>"); slot LEPAS berisi gambar yang benar-benar transparan
   dan tidak dibungkus kotak; slot BINGKAI berisi foto berlatar.
3. Bentuk: slot JENDELA (satu foto, banyak bingkai) dan TIMBUL (subjek menyembul dari alas) dibandingkan
   dengan referensi lewat bingkai.py. JENDELA juga wajib punya sentuhan sendiri dan fotonya tidak dibalik.
Mode brief-first (tanpa bedah.json): daftar wadah dibaca dari "wadah" di .tema/token.json.
"""
import argparse, json, sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

import bingkai  # ikut memuat umum, yang menolak dijalankan dari folder skill
import animasi
import form
import ganti_foto
import lebur
import ruang

PERIKSA = r"""
async ({izin, umumIzin, slot}) => {
  const k = document.createElement('canvas'), c = k.getContext('2d', {willReadFrequently: true});
  k.width = k.height = 1;
  const rgba = w => { c.clearRect(0, 0, 1, 1); c.fillStyle = w; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data]; };
  const tampak = e => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) && e.getBoundingClientRect().width > 1;
  const latarDi = e => { for (; e; e = e.parentElement) { const w = rgba(getComputedStyle(e).backgroundColor); if (w[3] > 128) return w; } return [255, 255, 255, 255]; };
  const permukaan = e => {
    const s = getComputedStyle(e), ciri = [];
    const w = rgba(s.backgroundColor);
    if (w[3] > 20) {
      const b = latarDi(e.parentElement);
      const a = w[3] / 255, jarak = Math.hypot(...[0, 1, 2].map(i => (w[i] - b[i]) * a));
      if (jarak > 6) ciri.push('latar');
    }
    if (/gradient/.test(s.backgroundImage)) ciri.push('gradasi');
    if (s.boxShadow !== 'none' && !/^(rgba\(0, 0, 0, 0\)[^,]*,?\s*)+$/.test(s.boxShadow)) ciri.push('bayangan');
    const sisi = ['Top', 'Right', 'Bottom', 'Left'].filter(x => parseFloat(s[`border${x}Width`]) > 0
      && s[`border${x}Style`] !== 'none' && rgba(s[`border${x}Color`])[3] > 20).length;
    if (sisi >= 3) ciri.push('border');
    return ciri;
  };
  const nama = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '')
    + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  const lewati = 'img,svg,video,canvas,picture,iframe,input,select,textarea,table,thead,tbody,tr,td,th,dialog,header,nav,footer,body,html';
  const masalah = [], ingat = [];

  for (const e of document.body.querySelectorAll('*')) {
    if (e.matches(lewati) || e.closest('header,nav,footer,dialog,svg,[data-sidebar]') || e.matches('[data-section],[data-halaman],[data-cahaya]') || !tampak(e)) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 80 || r.height < 80 || r.width >= innerWidth * 0.96) continue;
    const ciri = permukaan(e);
    if (!ciri.length) continue;
    if (e.matches('[data-alas]')) {
      if (e.innerText.trim()) masalah.push(`${nama(e)}: data-alas hanya untuk bentuk hiasan di belakang foto, bukan kotak berisi teks`);
      continue;
    }
    const sec = e.closest('[data-section]'), konsep = (sec?.dataset.konsep || '').split(/\s+/);
    const boleh = new Set([...umumIzin, ...konsep.flatMap(n => izin[n] || [])]);
    const komp = (e.dataset.komponen || '').split(/\s+/);
    if (komp.some(n => boleh.has(n))) continue;
    masalah.push(`wadah tambahan di section ${sec?.dataset.section || '(tanpa data-section)'}: ${nama(e)} `
      + `${Math.round(r.width)}x${Math.round(r.height)} (${ciri.join(', ')}). Referensi tidak punya card di sini: `
      + `hapus permukaannya dan susun dengan jarak, skala, atau garis`);
  }

  const transparansi = async src => {
    const g = new Image(); g.crossOrigin = 'anonymous'; g.src = src;
    try { await g.decode(); } catch { return null; }
    const w = 120, h = Math.max(1, Math.round(120 * (g.naturalHeight || 120) / (g.naturalWidth || 120)));
    const kk = document.createElement('canvas'); kk.width = w; kk.height = h;
    const x = kk.getContext('2d', {willReadFrequently: true}); x.drawImage(g, 0, 0, w, h);
    try { const d = x.getImageData(0, 0, w, h).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] < 16) n++; return n / (w * h); }
    catch { return null; }
  };

  const ada = new Set(), lapisTembus = {};
  for (const e of document.querySelectorAll('[data-slot]')) {
    if (!tampak(e)) continue;
    const spek = slot[e.dataset.slot];
    if (!spek) continue;
    ada.add(e.dataset.slot);
    const gbr = e.matches('img') ? e : e.querySelector('img');
    if (spek.perlakuan === 'TEMBUS') {
      // dua lapis: bawah berlatar, atas transparan. Cukup salah satu yang transparan
      const semua = e.matches('img') ? [e] : [...e.querySelectorAll('img')];
      const hasilLapis = [];
      for (const g of semua) hasilLapis.push(await transparansi(g.currentSrc || g.src));
      (lapisTembus[e.dataset.slot] ||= []).push(...(semua.length ? hasilLapis : [null]));
      continue;
    }
    let src = gbr ? (gbr.currentSrc || gbr.src) : null;
    if (!src) { const m = getComputedStyle(e).backgroundImage.match(/url\(["']?(.*?)["']?\)/); if (m) src = m[1]; }
    const tembus = src ? await transparansi(src) : null;
    const lepas = ['LEPAS', 'LEPAS_ALAS', 'TIMBUL'].includes(spek.perlakuan);
    const file = src ? src.split('/').pop().slice(0, 60) : nama(e);
    if (src && tembus === null) ingat.push(`${e.dataset.slot}: transparansi ${file} tidak bisa diperiksa, lihat sendiri`);
    if (lepas && tembus !== null && tembus >= 0.002 && tembus < 0.03)
      ingat.push(`${e.dataset.slot}: ${file} transparannya sangat sedikit, lihat sendiri apakah masih berlatar`);
    if (lepas && tembus !== null && tembus < 0.002)
      masalah.push(`${e.dataset.slot}: ${file} masih berlatar, padahal referensi memakai foto tanpa latar di sini. Jalankan hapus_latar.py`);
    if (['BINGKAI', 'LATAR', 'JENDELA'].includes(spek.perlakuan) && tembus !== null && tembus > 0.25) {
      if (file.includes('-tanpa-latar'))
        masalah.push(`${e.dataset.slot}: latar ${file} dihapus, padahal referensi memakai foto berlatar di sini. Pakai file aslinya`);
      else ingat.push(`${e.dataset.slot}: ${file} tanpa latar, padahal referensi memakai foto berlatar di sini`);
    }
    const sasaran = gbr || e;
    if (lepas) {
      // dari gambar ke atas sampai card atau section: tidak boleh ada kotak pembungkus tambahan
      for (let p = sasaran; p && !p.matches('[data-section],[data-komponen],body'); p = p.parentElement) {
        if (p.matches('[data-alas]') || (p.matches('button,a[role=button]') && p.getBoundingClientRect().height < 80)) continue;
        const ciri = permukaan(p);
        if (ciri.length) { masalah.push(`${e.dataset.slot}: foto tanpa latar dibungkus kotak ${nama(p)} (${ciri.join(', ')}). Taruh langsung di permukaan section atau card`); break; }
      }
    }
    const induk = sasaran.closest('[data-komponen]');
    if (spek.keluar === false && induk && induk !== sasaran) {
      const a = sasaran.getBoundingClientRect(), b = induk.getBoundingClientRect();
      if (a.left < b.left - 6 || a.top < b.top - 6 || a.right > b.right + 6 || a.bottom > b.bottom + 6)
        masalah.push(`${e.dataset.slot}: gambar keluar dari ${induk.dataset.komponen}, di referensi tetap di dalam`);
    }
  }
  for (const [n, lapis] of Object.entries(lapisTembus))
    if (lapis.every(t => t !== null && t < 0.002))
      masalah.push(`${n}: belum ada lapisan transparan untuk bagian yang keluar bingkai. Tambah salinan dari hapus_latar.py di atas foto aslinya`);
  return {masalah, ingat, ada: [...ada]};
}
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url", nargs="+", help="alamat halaman utama dulu; halaman lain dibaca dari token.json")
    p.add_argument("--bedah", default=".tema/bedah.json")
    p.add_argument("--token", default=".tema/token.json")
    p.add_argument("--lebar", type=int, default=1440)
    a = p.parse_args()

    bedah = json.loads(Path(a.bedah).read_text(encoding="utf-8")) if Path(a.bedah).exists() else {}
    token = json.loads(Path(a.token).read_text(encoding="utf-8")) if Path(a.token).exists() else {}
    izin = {k["nama"]: k.get("wadah") or [] for k in bedah.get("konsep_section") or []}
    # halaman lanjutan tanpa data-konsep boleh memakai card yang memang ada di referensi
    semua = sorted({n for v in izin.values() for n in v})
    slot = {s["nama"]: s for s in bedah.get("slot_aset") or [] if not s.get("tidak_dipakai")}
    urls = list(dict.fromkeys(a.url + [urljoin(a.url[0], h) for h in token.get("halaman", [])]))

    masalah, ingat, ada = [], [], set()
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        hal = br.new_page(viewport={"width": a.lebar, "height": 900}, reduced_motion="reduce")
        for i, url in enumerate(urls):
            hal.goto(url, wait_until="load")
            try:
                hal.wait_for_load_state("networkidle", timeout=4000)
            except Exception:
                pass
            umum_izin = token.get("wadah") or ([] if i == 0 and izin else semua)
            h = hal.evaluate(PERIKSA, {"izin": izin, "umumIzin": umum_izin, "slot": slot})
            masalah += [f"{url}: {m}" for m in h["masalah"]]
            ingat += [f"{url}: {m}" for m in h["ingat"]]
            ada |= set(h["ada"])
            salah_bentuk, ingat_bentuk, _ = bingkai.periksa_halaman(hal, slot, bedah.get("referensi"), bedah.get("mirip_persis"))
            masalah += [f"{url}: {m}" for m in salah_bentuk]
            ingat += [f"{url}: {m}" for m in ingat_bentuk]
        if ruang.FOLDER.joinpath("hasil.json").exists():  # kartu melayang/miring/bergradasi dari referensi
            h2 = br.new_page(viewport={"width": a.lebar, "height": 900}, reduced_motion="reduce")
            h2.goto(urls[0], wait_until="load")
            h2.wait_for_timeout(700)
            salah_ruang, ingat_ruang = ruang.periksa(h2)
            masalah += [f"{urls[0]}: {m}" for m in salah_ruang]
            ingat += [f"{urls[0]}: {m}" for m in ingat_ruang]
        if any(lebur.FOLDER.joinpath(n).exists() for n in ("kartu.json", "cahaya.json")):  # card melebur, cahaya latar
            h3 = br.new_page(viewport={"width": a.lebar, "height": 900}, reduced_motion="reduce")
            h3.goto(urls[0], wait_until="load")
            h3.wait_for_timeout(700)
            salah_lebur, ingat_lebur = lebur.periksa(h3)
            masalah += [f"{urls[0]}: {m}" for m in salah_lebur]
            ingat += [f"{urls[0]}: {m}" for m in ingat_lebur]
        if bedah.get("ganti_foto"):  # foto bertumpuk/berjejer harus benar-benar bisa diganti
            masalah += ganti_foto.periksa(br, urls, bedah["ganti_foto"], a.lebar)
        masalah += animasi.periksa(br, urls)  # keputusan gerak tiap section dan batasannya
        masalah += form.periksa(br, urls)     # form ikut tema dan tetap enak diisi
        br.close()
    masalah += [f"slot '{n}' dari referensi tidak ada di hasil. Pasang gambarnya dengan data-slot=\"{n}\" "
                f"(jangan diganti card atau dihapus), atau isi 'tidak_dipakai' dengan alasannya"
                for n in slot if n not in ada]
    masalah, ingat = list(dict.fromkeys(masalah)), list(dict.fromkeys(ingat))
    if ingat:
        print("PERIKSA LAGI:\n- " + "\n- ".join(ingat))
    if masalah:
        print("BELUM LOLOS:\n- " + "\n- ".join(masalah))
        sys.exit(1)
    print("Wadah dan aset lolos.")


if __name__ == "__main__":
    main()
