"""Cek apakah semua halaman memakai warna, font, sudut, bayangan, dan motif dari .tema/token.json,
font judul hasil pencocokan (.tema/font.json), gaya penekanan kata yang terdaftar dan benar-benar terpasang,
serta kontras teks, nomor hiasan, link, serta gambar (<img> dan latar CSS) yang rusak, gepeng, atau pecah.
Juga: chip kategori atau status berlatar, kaca yang terlalu padat, pembuka halaman yang diulang-ulang, label kecil di atas judul, dan sudut sidebar admin sesuai jawaban user.
Soal gaya (warna, font, sudut, bayangan, nomor, label, pembuka) hanya masuk 'saran': tidak menggagalkan, supaya inovasi bebas.
Foto yang terpotong banyak masuk 'periksa_manual': tidak menggagalkan cek, tetapi wajib dilihat."""
import argparse, json, math, re, sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.sync_api import sync_playwright
from umum import gaya_tekan_sah, nama_halaman

CEK = r"""
async (token) => {
  const kanvas = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgba = (w) => {
    const m = w.match(/^rgba?\(([^)]+)\)$/);
    if (m) { const n = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [n[0], n[1], n[2], n[3] ?? 1]; }
    kanvas.clearRect(0, 0, 1, 1); kanvas.fillStyle = '#000'; kanvas.fillStyle = w;
    kanvas.fillRect(0, 0, 1, 1);
    const d = kanvas.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  };
  const hex = (c) => '#' + c.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  const boleh = (token.warna || []).map(rgba);
  const cocok = (c) => boleh.some(b => [0, 1, 2].every(i => Math.abs(b[i] - c[i]) <= 3));

  const uji = document.body.appendChild(document.createElement('div'));
  const bayang = (nilai) => {
    // buang lapisan bayangan transparan (sering ditambahkan framework CSS)
    const lapis = nilai === 'none' ? [] : nilai.split(/,(?![^(]*\))/).map(s => s.trim());
    return lapis.filter(s => !/rgba\([^)]*,\s*0\)/.test(s)).join(', ');
  };
  const bolehBayang = (token.bayangan || []).map(b => {
    uji.style.boxShadow = 'none'; uji.style.boxShadow = b;
    return bayang(getComputedStyle(uji).boxShadow);
  });
  const sudut = token.sudut || [];
  const bolehSudut = sudut.filter(s => s !== 'pill').map(s => {
    uji.style.borderRadius = '0'; uji.style.borderRadius = s;
    return getComputedStyle(uji).borderTopLeftRadius;
  });
  uji.remove();
  const bolehFont = (token.font || []).map(f => f.toLowerCase());

  const temuan = {warna: {}, font: {}, sudut: {}, bayangan: {}, tombol_tanpa_nama: {}, emoji: {}, kontras: {}, gambar_rusak: {}, nomor_hiasan: {}, foto_gepeng: {}, foto_resolusi_rendah: {}, label_berlatar: {}, kaca: {}, penekanan: {}, font_judul_beda: {}};
  const periksa = [];
  const terpotong = (el, nama, tampil) => {
    if (tampil < 0.55 && !el.closest('[data-potong-sengaja]'))
      periksa.push(`${nama}: hanya ${Math.round(tampil * 100)}% foto yang tampil, lihat apakah wajah atau subjek terpotong`);
  };
  const catat = (jenis, nilai, el) => {
    const t = temuan[jenis][nilai] ||= {jumlah: 0, contoh: []};
    t.jumlah++;
    const di = el.closest('[data-section]')?.dataset.section;
    const label = el.tagName.toLowerCase() + (el.classList.length ? '.' + el.classList[0] : '') + (di ? ' di ' + di : '');
    if (t.contoh.length < 3 && !t.contoh.includes(label)) t.contoh.push(label);
  };

  const campur = (atas, bawah) => [0, 1, 2].map(i => atas[i] * atas[3] + bawah[i] * (1 - atas[3]));
  const terang = (c) => {
    const [r, g, b] = [0, 1, 2].map(i => { const v = c[i] / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  // latar di belakang teks; null kalau ada gradien atau gambar (tidak bisa dihitung)
  const latarDi = (el) => {
    const lapis = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== 'none' || (s.backdropFilter && s.backdropFilter !== 'none')) return null;
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) lapis.push(c);
      if (c[3] >= 0.99) break;
    }
    return lapis.reverse().reduce((bawah, atas) => campur(atas, bawah), [255, 255, 255]);
  };

  for (const el of [document.body, ...document.body.querySelectorAll('*')]) {
    if (el.closest('svg') || el.matches('.gf-panah, [data-titik] > button') || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(el.tagName)) continue;
    if (!el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) continue;
    const s = getComputedStyle(el);
    const teks = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
    const isian = ['INPUT', 'SELECT', 'TEXTAREA'].includes(el.tagName) && !['checkbox', 'radio', 'range', 'color'].includes(el.type);
    // warna tembus card lebur diukur dari referensi (kartu.css), bukan dari daftar token
    const warna = el.matches('[data-lebur]') ? [] : [['latar', s.backgroundColor]];
    if (teks || isian) {
      warna.push(['teks', s.color]);
      const f = s.fontFamily.split(',')[0].replace(/["']/g, '').trim();
      if (bolehFont.length && !bolehFont.includes(f.toLowerCase())) catat('font', f, el);
    }
    for (const sisi of ['Top', 'Right', 'Bottom', 'Left'])
      if (parseFloat(s[`border${sisi}Width`]) > 0 && s[`border${sisi}Style`] !== 'none')
        warna.push(['border', s[`border${sisi}Color`]]);
    if (boleh.length) for (const [jenis, w] of new Map(warna.map(x => [x.join(), x])).values()) {
      const c = rgba(w);
      if (c[3] > 0.05 && !cocok(c)) catat('warna', `${jenis} ${hex(c)}`, el);
    }
    if (sudut.length) {
      const r = new Set(['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].map(k => s[`border${k}Radius`]));
      for (const v of r) {
        // sudut sidebar admin yang dipilih user diperiksa terpisah
        if (token.sidebar_admin === 'bulat' && el.matches('[data-sidebar]') && parseFloat(v) >= 8 && parseFloat(v) <= 16) continue;
        const bulat = sudut.includes('pill') && (parseFloat(v) >= 99 || v === '50%');
        if (parseFloat(v) > 0 && !bulat && !bolehSudut.includes(v)) catat('sudut', v, el);
      }
    }
    const b = bayang(s.boxShadow);
    if (token.bayangan && b && !bolehBayang.includes(b)) catat('bayangan', b, el);
    if ((teks || isian) && !el.closest(':disabled, [aria-disabled=true]')) {
      const depan = rgba(s.color), latar = latarDi(el);
      if (latar && depan[3] > 0.05) {
        const [a, b] = [terang(campur(depan, latar)), terang(latar)];
        const rasio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        const px = parseFloat(s.fontSize);
        const minimal = px >= 24 || (px >= 18.66 && Number(s.fontWeight) >= 700) ? 3 : 4.5;
        if (rasio < minimal)
          catat('kontras', `${hex(campur(depan, latar))} di ${hex(latar)} = ${rasio.toFixed(2)}, minimal ${minimal}`, el);
      }
    }
    if (el.matches('button, a[href], [role=button]')) {
      const nama = el.innerText.trim() || el.getAttribute('aria-label') || el.getAttribute('aria-labelledby')
        || el.getAttribute('title') || el.querySelector('img[alt]:not([alt=""])');
      if (!nama) catat('tombol_tanpa_nama', el.outerHTML.slice(0, 80), el);
    }
    if (!token.boleh_nomor && !el.closest('table, nav, button, a, time, select, [data-angka]')) {
      // "01", "2.", "03 / Judul", atau angka yang dibuat lewat CSS
      const semu = ['::before', '::after'].map(x => getComputedStyle(el, x).content)
        .find(c => /counter\(|^"0?\d{1,2}[.)]?"$/.test(c));
      if (/^(0\d|[1-9])[.)]?$/.test(teks) || /^0\d\s*[-\u2013\u2014\/.·|]/.test(teks)) catat('nomor_hiasan', teks.slice(0, 30), el);
      else if (semu) catat('nomor_hiasan', 'CSS ' + semu.slice(0, 30), el);
    }
    const e = teks.match(/\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F/u);
    if (e) catat('emoji', e[0], el);
  }
  const tampil = (e) => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true});

  // label kategori atau status berbentuk chip berlatar (chip di atas foto tidak dihitung)
  if (!token.label_pil) {
    const foto = [...document.body.querySelectorAll('*')].filter(e => e.clientWidth >= 120 && e.clientHeight >= 100
        && (e.tagName === 'IMG' || (e.clientHeight <= 900 && getComputedStyle(e).backgroundImage.includes('url('))))
      .map(e => e.getBoundingClientRect());
    const diFoto = (r) => foto.some(f => (r.left + r.right) / 2 > f.left && (r.left + r.right) / 2 < f.right
      && (r.top + r.bottom) / 2 > f.top && (r.top + r.bottom) / 2 < f.bottom);
    const chip = [...document.body.querySelectorAll('*')].filter(e => {
      if (e.closest('a, button, label, summary, nav, thead, th, svg, [role=button], [role=tab], [role=option], [data-sidebar], [data-tekan]')) return false;
      if (['INPUT', 'SELECT', 'TEXTAREA', 'OPTION', 'CODE', 'KBD', 'MARK'].includes(e.tagName) || !tampil(e)) return false;
      const s = getComputedStyle(e), r = e.getBoundingClientRect(), t = (e.innerText || '').trim();
      return t && t.length <= 20 && !t.includes('\n') && !/^[A-Z]{1,3}$/.test(t)
        && r.height >= 16 && r.height <= 40 && r.width <= 220
        && rgba(s.backgroundColor)[3] > 0.03 && parseFloat(s.borderTopLeftRadius) >= 4 && !diFoto(r);
    });
    if (chip.length >= 3) chip.forEach(e => catat('label_berlatar', e.innerText.trim(), e));
  }

  // penekanan kata: gaya terdaftar di token, benar-benar terpasang, dan terbaca. Tidak ada gaya bawaan.
  const bolehTekan = token.penekanan || [];
  const berbidang = ['blok', 'jajargenjang', 'pil', 'stiker', 'sapuan'];
  for (const el of document.querySelectorAll('[data-tekan], [data-coret]')) {
    if (!tampil(el)) continue;
    const g = el.dataset.tekan;
    if (el.hasAttribute('data-coret')) { catat('penekanan', 'data-coret sudah tidak dipakai, ganti data-tekan', el); continue; }
    if (!g) { catat('penekanan', 'data-tekan kosong: pilih gayanya (references/penekanan.md)', el); continue; }
    if (!bolehTekan.includes(g)) { catat('penekanan', `gaya "${g}" tidak ada di token.json 'penekanan'`, el); continue; }
    const terpasang = g.startsWith('tangan-') ? el.dataset.tekanTerpasang
      : getComputedStyle(el).getPropertyValue('--tekan-terpasang').trim();
    if (terpasang !== '1') { catat('penekanan', `gaya "${g}" belum terpasang: muat penekanan.css / penekanan.js`, el); continue; }
    if (berbidang.includes(g)) {
      const s = getComputedStyle(el);
      const bidang = rgba((s.getPropertyValue('--tekan') || s.getPropertyValue('--aksen')).trim() || 'transparent');
      if (bidang[3] < 0.05) { catat('penekanan', `gaya "${g}" tanpa warna: isi --tekan atau --aksen`, el); continue; }
      const [a, b] = [terang(rgba(s.color)), terang(bidang)];
      const rasio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      const minimal = parseFloat(s.fontSize) >= 24 ? 3 : 4.5;
      if (rasio < minimal) catat('penekanan', `huruf di atas bidang "${g}" kurang kontras (${rasio.toFixed(2)}, minimal ${minimal}): atur --tekan-teks`, el);
    }
  }

  // h1 memakai font judul hasil pencocokan
  if (token.font_judul) for (const h of document.querySelectorAll('h1')) {
    if (!tampil(h)) continue;
    const isi = [h, ...h.querySelectorAll('*:not([data-tekan])')]
      .find(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
    if (!isi) continue;
    const f = getComputedStyle(isi).fontFamily.split(',')[0].replace(/["']/g, '').trim();
    if (f.toLowerCase() !== token.font_judul.toLowerCase())
      catat('font_judul_beda', `${f}, seharusnya ${token.font_judul}`, h);
  }

  const kaca = [...document.querySelectorAll('[data-kaca]')].filter(tampil);
  for (const e of kaca) {
    const s = getComputedStyle(e);
    const blur = parseFloat((String(s.backdropFilter).match(/blur\(([\d.]+)px\)/) || [])[1] || 0);
    const alfa = rgba(s.backgroundColor)[3];
    if (blur < 8) catat('kaca', `blur ${blur}px, minimal 8px`, e);
    if (alfa > 0.85) catat('kaca', `latar terlalu padat (alfa ${alfa}), pakai 0.55-0.75`, e);
  }
  if (kaca.length) periksa.push(`${kaca.length} elemen kaca: pastikan teksnya terbaca di atas foto`);

  for (const g of document.images) {
    g.loading = 'eager';
    const gagal = !g.getAttribute('src') && !g.getAttribute('srcset') ? true : await Promise.race([
      g.decode().then(() => false, () => true),
      new Promise(selesai => setTimeout(() => selesai(true), 5000))]);
    if (gagal) catat('gambar_rusak', g.getAttribute('src') || '(tanpa src)', g);
    const sumber = g.currentSrc || g.src || '';
    if (gagal || /\.svg(\?|#|$)|^data:image\/svg/i.test(sumber)) continue;
    const s = getComputedStyle(g);
    const w = g.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    const h = g.clientHeight - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom);
    if (w < 32 || h < 32 || !g.naturalWidth || !g.naturalHeight) continue;
    const [sx, sy] = [w / g.naturalWidth, h / g.naturalHeight];
    const nama = sumber.startsWith('data:') ? '(data)' : sumber.split('/').pop();
    if (s.objectFit === 'fill' && Math.abs(sx / sy - 1) > 0.03)
      catat('foto_gepeng', `${nama}: asli ${g.naturalWidth}x${g.naturalHeight}, tampil ${Math.round(w)}x${Math.round(h)}`, g);
    const besar = s.objectFit === 'cover' || s.objectFit === 'fill' ? Math.max(sx, sy)
                : s.objectFit === 'none' ? 1 : Math.min(sx, sy);
    if (besar > 1.15)
      catat('foto_resolusi_rendah', `${nama}: ${g.naturalWidth}x${g.naturalHeight} diperbesar ${besar.toFixed(1)}x`, g);
    if (s.objectFit === 'cover') terpotong(g, nama, Math.min(sx, sy) / Math.max(sx, sy));
  }

  // foto yang dipasang sebagai latar CSS
  const pecah = (v) => {  // pisah di koma terluar saja
    const hasil = []; let dalam = 0, kutip = '', kini = '';
    for (const ch of v) {
      if (kutip) { if (ch === kutip) kutip = ''; }
      else if (ch === '"' || ch === "'") kutip = ch;
      else if (ch === '(') dalam++;
      else if (ch === ')') dalam--;
      else if (ch === ',' && !dalam) { hasil.push(kini.trim()); kini = ''; continue; }
      kini += ch;
    }
    hasil.push(kini.trim());
    return hasil;
  };
  const muat = new Map();
  const ukuranAsli = (url) => {
    if (!muat.has(url)) {
      const im = new Image(); im.src = url;
      muat.set(url, Promise.race([im.decode().then(() => im, () => null),
        new Promise(selesai => setTimeout(() => selesai(null), 5000))]));
    }
    return muat.get(url);
  };
  for (const el of [document.body, ...document.body.querySelectorAll('*')]) {
    if (el.closest('svg') || !el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) continue;
    const s = getComputedStyle(el);
    if (s.backgroundImage === 'none') continue;
    const ukuran = pecah(s.backgroundSize), lapis = pecah(s.backgroundImage);
    for (let i = 0; i < lapis.length; i++) {
      const m = lapis[i].match(/^url\(["']?(.*?)["']?\)$/);
      if (!m || /\.svg(\?|#|$)|^data:image\/svg/i.test(m[1])) continue;
      const nama = 'latar ' + (m[1].startsWith('data:') ? '(data)' : m[1].split('/').pop());
      const im = await ukuranAsli(m[1]);
      if (!im) { catat('gambar_rusak', nama, el); continue; }
      const [w, h, nw, nh] = [el.clientWidth, el.clientHeight, im.naturalWidth, im.naturalHeight];
      if (w < 32 || h < 32 || nw < 8 || nh < 8) continue;
      const mode = ukuran[i % ukuran.length];
      let sx, sy;
      if (mode === 'cover' || mode === 'contain') {
        sx = sy = (mode === 'cover' ? Math.max : Math.min)(w / nw, h / nh);
        if (mode === 'cover') terpotong(el, nama, Math.min(w / nw, h / nh) / sx);
      } else {
        const [a, b = 'auto'] = mode.split(' ');
        const px = (v, kotak) => v === 'auto' ? null : v.endsWith('%') ? parseFloat(v) / 100 * kotak
                               : v.endsWith('px') ? parseFloat(v) : NaN;
        const [pw, ph] = [px(a, w), px(b, h)];
        if (Number.isNaN(pw) || Number.isNaN(ph)) continue;  // calc(): tidak dihitung
        sx = pw !== null ? pw / nw : ph !== null ? ph / nh : 1;
        sy = ph !== null ? ph / nh : sx;
        if (Math.abs(sx / sy - 1) > 0.03)
          catat('foto_gepeng', `${nama}: asli ${nw}x${nh}, tampil ${Math.round(nw * sx)}x${Math.round(nh * sy)}`, el);
      }
      if (Math.max(sx, sy) > 1.15)
        catat('foto_resolusi_rendah', `${nama}: ${nw}x${nh} diperbesar ${Math.max(sx, sy).toFixed(1)}x`, el);
    }
  }

  const hilang = (token.motif_wajib || []).filter(n =>
    ![...document.querySelectorAll(`[data-motif="${n}"]`)].some(el =>
      el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) && el.getBoundingClientRect().width > 0));
  if (hilang.length) temuan.motif_hilang = hilang;

  const dimuat = new Set([...document.fonts].filter(f => f.status === 'loaded')
    .map(f => f.family.replace(/["']/g, '').toLowerCase()));
  return {temuan, periksa, kaca: kaca.length, dimuat: [...dimuat],
          geser: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1};
}
"""


# susunan pembuka halaman (posisi judul dan sekitarnya), diukur dari h1 yang tampil
PEMBUKA = r"""
() => {
  const tampak = (e) => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})
    && e.getBoundingClientRect().width > 1 && e.getBoundingClientRect().height > 1;
  const h = [...document.querySelectorAll('h1')].find(tampak);
  if (!h) return null;
  const jangkau = document.createRange();
  jangkau.selectNodeContents(h);
  const t = jangkau.getBoundingClientRect();
  const lebar = document.documentElement.clientWidth;
  const area = (h.closest('main') || document.body).getBoundingClientRect();
  const tengahArea = area.left + area.width / 2;
  const posisi = getComputedStyle(h).textAlign === 'center'
      || (Math.abs((t.left + t.right) / 2 - tengahArea) < area.width * 0.04 && t.left - area.left > area.width * 0.12)
    ? 'di tengah' : t.left > tengahArea ? 'di kanan' : 'di kiri';
  const ukuran = parseFloat(getComputedStyle(h).fontSize);

  let kartu = false;
  for (let e = h.parentElement; e && !['MAIN', 'BODY', 'HTML'].includes(e.tagName); e = e.parentElement) {
    const s = getComputedStyle(e);
    const garis = parseFloat(s.borderTopWidth) > 0 && parseFloat(s.borderLeftWidth) > 0;
    if (e.getBoundingClientRect().width < lebar * 0.9
        && (garis || parseFloat(s.borderTopLeftRadius) > 0 || s.boxShadow !== 'none')) { kartu = true; break; }
  }

  const lain = [...document.body.querySelectorAll('*')].filter(e =>
    !e.contains(h) && !h.contains(e) && !e.closest('nav, aside, footer, svg, [data-sidebar], [data-motif]') && tampak(e));
  const samping = lain.some(e => {
    const b = e.getBoundingClientRect();
    return b.height >= 160 && b.width >= 200 && (b.left >= t.right + 24 || b.right <= t.left - 24)
      && b.top < t.bottom && b.bottom > t.top;
  });
  const aksi = !samping && lain.some(e => {
    const b = e.getBoundingClientRect();
    return e.matches('button, a, input, select') && b.left > t.right + 16 && b.top < t.bottom && b.bottom > t.top;
  });

  // label kecil di atas judul; jejak navigasi (berisi link) tidak dihitung
  let label = null;
  for (const e of lain) {
    if (e.closest('a, button, header nav, [aria-label*=readcrumb i]')) continue;
    const teks = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
    if (!teks || teks.length > 30 || /[\/›>]/.test(teks)) continue;
    const b = e.getBoundingClientRect();
    const sejajar = Math.abs(b.left - t.left) < 48 || Math.abs((b.left + b.right) - (t.left + t.right)) < 48;
    if (sejajar && b.bottom <= t.top + 8 && b.bottom > t.top - 40
        && parseFloat(getComputedStyle(e).fontSize) <= ukuran * 0.6) {
      label = e.innerText.trim().slice(0, 30); break; }
  }

  const susunan = `judul ${ukuran >= 32 ? 'besar' : 'kecil'} ${posisi}` + (kartu ? ', di dalam card' : '')
    + (samping ? ', ada isi di sampingnya' : '') + (aksi ? ', aksi sebaris' : '');
  return {susunan, label};
}
"""

# sudut kotak sidebar (data-sidebar) yang benar-benar tampil
SIDEBAR = r"""
() => {
  const tampak = (e) => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) && e.getBoundingClientRect().width > 1;
  const s = [...document.querySelectorAll('[data-sidebar]')].find(tampak);
  const g = s && getComputedStyle(s);
  return {sudut: g ? ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].map(k => parseFloat(g[`border${k}Radius`]) || 0) : null,
          aside: [...document.querySelectorAll('aside')].some(tampak),
          sandi: !!document.querySelector('input[type=password]')};
}
"""


def cek_sidebar(info, jalur_admin, token):
    """Pesan masalah, atau None. Hanya untuk halaman admin atau halaman kerja yang memakai sidebar."""
    ada = info["sudut"] is not None
    if not ada and (info["sandi"] or not (jalur_admin or info["aside"])):
        return None
    pilihan = token.get("sidebar_admin")
    if pilihan not in ("bulat", "kotak", "tanpa") or not str(token.get("sidebar_jawaban", "")).strip():
        return ("bentuk sidebar belum ditanyakan: tanya user (bulat lembut atau kotak), tunggu jawabannya, "
                "lalu isi sidebar_admin dan sidebar_jawaban di token.json")
    if pilihan == "tanpa":
        return "token.json berisi 'tanpa', tetapi halaman ini punya sidebar" if ada else None
    if not ada:
        return "tandai kotak sidebar dengan atribut data-sidebar"
    sudut = info["sudut"]
    if pilihan == "kotak":
        return f"user memilih kotak, sudut sekarang {sudut} px" if any(sudut) else None
    kiri_atas, kanan_atas, kanan_bawah, kiri_bawah = sudut
    pas = lambda *v: all(8 <= x <= 16 for x in v)
    if all(x == 0 or pas(x) for x in sudut) and (pas(kanan_atas, kanan_bawah) or pas(kiri_atas, kiri_bawah)):
        return None
    return f"user memilih lengkung tipis (8-16px), sudut sekarang {sudut} px"


def pembuka_berulang(daftar):
    """daftar: {halaman: (kelompok, susunan)}. Susunan yang sama dibatasi per kelompok."""
    hasil = []
    for kelompok in ("publik", "admin"):
        sama = {}
        for halaman, (milik, susunan) in daftar.items():
            if milik == kelompok:
                sama.setdefault(susunan, []).append(halaman)
        batas = max(2, math.ceil(sum(map(len, sama.values())) / 3))
        hasil += [f"{len(h)} halaman {kelompok} dibuka sama ({s}), paling banyak {batas}: {', '.join(h)}"
                  for s, h in sama.items() if len(h) > batas]
    return hasil


GAYA = {"warna", "font", "sudut", "bayangan", "emoji", "nomor_hiasan", "label_berlatar", "kaca",
        "hero_di_halaman_lain", "isi_utama_belum_ditandai", "isi_utama_terlalu_bawah_desktop",
        "isi_utama_terlalu_bawah_ponsel"}


def pisahkan_saran(temuan):
    """Pindahkan temuan soal gaya keluar dari `temuan`; yang tersisa di sana benar-benar rusak atau kurang."""
    saran = {k: temuan.pop(k) for k in list(temuan) if k in GAYA}
    for mode in ("desktop", "ponsel"):
        for k in [k for k in temuan.get(mode, {}) if k in GAYA]:
            saran.setdefault(mode, {})[k] = temuan[mode].pop(k)
        if mode in temuan and not temuan[mode]:
            del temuan[mode]
    return saran


def cek_link(hal, sudah):
    """Link kosong, anchor tanpa tujuan, dan halaman internal yang membalas error."""
    daftar = hal.evaluate("""() => [...document.querySelectorAll('a')].map(a => {
        const h = a.getAttribute('href');
        if (h === null || h === '' || h === '#' || h.startsWith('javascript:')) return {kosong: a.innerText.trim() || a.outerHTML.slice(0, 60)};
        const u = new URL(a.href, location.href);
        if (u.origin !== location.origin || !u.protocol.startsWith('http')) return null;
        const id = decodeURIComponent(u.hash.slice(1));
        const sama = u.pathname === location.pathname && u.search === location.search;
        if (sama && id && !id.startsWith('/') && id !== 'top' && !document.getElementById(id) && !document.getElementsByName(id).length)
          return {anchor: h};
        return {url: u.origin + u.pathname + u.search, href: h};
    }).filter(Boolean)""")
    rusak = []
    for d in daftar:
        if "kosong" in d:
            rusak.append(f"link kosong: {d['kosong']}")
        elif "anchor" in d:
            rusak.append(f"anchor tidak ada: {d['anchor']}")
        else:
            if d["url"] not in sudah:
                try:
                    sudah[d["url"]] = hal.request.get(d["url"], timeout=10000).status
                except Exception:
                    sudah[d["url"]] = "gagal dibuka"
            status = sudah[d["url"]]
            if not isinstance(status, int) or status >= 400:
                rusak.append(f"link rusak: {d['href']} ({status})")
    return sorted(set(rusak))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url", nargs="+", help="alamat utama; halaman lain dibaca dari \"halaman\" di token.json")
    p.add_argument("--token", default=".tema/token.json")
    a = p.parse_args()
    berkas = Path(a.token)
    if not berkas.exists():
        sys.exit(f"{berkas} belum ada. Buat dulu dari TEMA.md.")
    token = json.loads(berkas.read_text(encoding="utf-8"))
    hasil_font = berkas.parent / "font.json"
    if hasil_font.exists():
        judul = json.loads(hasil_font.read_text(encoding="utf-8")).get("judul") or {}
        token["font_judul"] = judul.get("font")

    if not token.get("halaman"):
        sys.exit(f'Isi "halaman" di {berkas} dengan semua halaman yang diminta user.')
    semua = a.url + [urljoin(a.url[0], h) for h in token["halaman"]]
    semua.insert(0, urljoin(a.url[0], token["halaman"][0]))
    semua = list(dict.fromkeys(u if urlparse(u).path else u + "/" for u in semua))

    laporan, dimuat, ada_masalah, status_link, isi_halaman = {}, set(), False, {}, {}
    periksa, pembuka, label = {}, {}, {}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        kunci = lambda u: (urlparse(u).path or "/", urlparse(u).fragment)
        utama = kunci(urljoin(a.url[0], token["halaman"][0]))
        kerja = {kunci(urljoin(a.url[0], h)) for h in token.get("halaman_kerja", [])}
        besar = {kunci(urljoin(a.url[0], h)) for h in token.get("header_besar", [])}
        nav_utama = None
        for url, halaman in nama_halaman(semua):
            temuan = laporan[halaman] = {}
            for mode, lebar in (("desktop", 1440), ("ponsel", 390)):
                hal = br.new_page(viewport={"width": lebar, "height": 900}, reduced_motion="reduce")
                jawab = hal.goto(url, wait_until="load")
                if jawab and jawab.status >= 400:
                    temuan["error"] = f"HTTP {jawab.status}"
                    hal.close()
                    break
                try:
                    hal.wait_for_load_state("networkidle", timeout=5000)
                except Exception:
                    pass
                hal.evaluate("document.fonts.ready")
                if hal.query_selector('[data-tekan^="tangan-"]'):
                    hal.wait_for_timeout(700)  # coretan digambar setelah font siap
                if mode == "desktop":
                    # deteksi alamat yang hanya menampilkan ulang halaman lain
                    teks = " ".join(hal.inner_text("body").split())
                    if not teks:
                        temuan["kosong"] = True
                    elif teks in isi_halaman:
                        temuan["isi_sama_dengan"] = isi_halaman[teks]
                    else:
                        isi_halaman[teks] = halaman
                if (kunci(url) != utama or kunci(url) in kerja) and kunci(url) not in besar:
                    atas = hal.evaluate("""() => {
                        const e = document.querySelector('[data-isi]');
                        return e ? e.getBoundingClientRect().top + window.scrollY : null; }""")
                    batas = 420 if mode == "desktop" else 560
                    if atas is None:
                        temuan["isi_utama_belum_ditandai"] = 'beri data-isi pada form, tabel, daftar, atau cerita utama'
                    elif atas > batas:
                        temuan[f"isi_utama_terlalu_bawah_{mode}"] = f"mulai di {round(atas)}px, paling jauh {batas}px: kecilkan atau hapus header"
                if mode == "desktop":
                    jalur = urlparse(url).path + "#" + urlparse(url).fragment
                    jalur_admin = bool(re.search(r"admin|dashboard|dasbor", jalur, re.I))
                    masalah = None
                    if jalur_admin or kunci(url) in kerja:
                        masalah = cek_sidebar(hal.evaluate(SIDEBAR), jalur_admin, token)
                    if masalah:
                        temuan["sidebar"] = masalah
                    buka = hal.evaluate(PEMBUKA)
                    if buka:
                        pembuka[halaman] = ("admin" if jalur_admin or kunci(url) in kerja else "publik", buka["susunan"])
                        if buka["label"]:
                            label[halaman] = buka["label"]
                    k = hal.evaluate("""() => ({
                        hero: !!document.querySelector('[data-section="hero"]'),
                        nav: [...(document.querySelector('nav')?.querySelectorAll('a') ?? [])]
                             .map(a => a.innerText.trim()).join(' | ')})""")
                    if kunci(url) == utama:
                        nav_utama = k["nav"]
                    else:
                        if k["hero"]:
                            temuan["hero_di_halaman_lain"] = True
                        if kunci(url) not in kerja and nav_utama is not None and k["nav"] != nav_utama:
                            temuan["navigasi_beda"] = f"'{k['nav']}' padahal halaman utama '{nav_utama}'"
                h = hal.evaluate(CEK, token)
                dimuat.update(h["dimuat"])
                if token.get("kaca") and mode == "desktop" and kunci(url) == utama and not h["kaca"]:
                    temuan["kaca_tidak_ada"] = "referensi memakai kaca: buat card kaca di halaman utama dan beri data-kaca"
                if h["periksa"]:
                    periksa.setdefault(halaman, {})[mode] = sorted(set(h["periksa"]))
                isi = {k: v for k, v in h["temuan"].items() if v}
                link = cek_link(hal, status_link)
                if link:
                    isi["link"] = link
                if h["geser"]:
                    isi["geser_samping"] = True
                if isi:
                    temuan[mode] = isi
                hal.close()
        br.close()

    saran = {nama: s for nama, temuan in laporan.items() if (s := pisahkan_saran(temuan))}
    ada_masalah = any(laporan.values())
    hasil = {"halaman": {k: v or "lolos" for k, v in laporan.items()}}
    if pembuka:
        hasil["pembuka"] = {k: v[1] for k, v in pembuka.items()}
    if not token.get("pembuka_seragam"):
        berulang = pembuka_berulang(pembuka)
        if berulang:
            saran["pembuka_diulang"] = berulang
        if len(label) >= 2:
            saran["label_di_atas_judul"] = label
    if saran:
        hasil["saran"] = saran  # tidak menggagalkan cek
    belum = [f for f in token.get("font", []) if f.lower() not in dimuat]
    if belum:
        hasil["font_tidak_terdeteksi_dimuat"] = belum  # wajar untuk font sistem
    if periksa:
        hasil["periksa_manual"] = periksa  # tidak menggagalkan cek
    print(json.dumps(hasil, indent=2, ensure_ascii=False))
    sys.exit(1 if ada_masalah else 0)


if __name__ == "__main__":
    main()
