/* Animasi masuk sekali jalan. Panduan: references/animasi.md
   Isi SELALU tampak kalau JS mati, gerak dikurangi, atau dicetak: yang disembunyikan hanya yang sudah dipasang di sini.
   <div data-anim="naik">            satu elemen
   <div data-urut="naik">            anak-anaknya masuk bergantian */
(function () {
  const kurangi = matchMedia('(prefers-reduced-motion: reduce)');
  const RASA = {
    tenang: { lama: 450, jarak: 12, lentur: 'cubic-bezier(.2,.7,.3,1)' },
    sedang: { lama: 560, jarak: 24, lentur: 'cubic-bezier(.16,.8,.24,1)' },
    lincah: { lama: 620, jarak: 32, lentur: 'cubic-bezier(.3,1.4,.5,1)' },
  };
  const awal = (jenis, j) => ({
    naik: { opacity: 0, translate: `0 ${j}px` },
    muncul: { opacity: 0 },
    'samping-kiri': { opacity: 0, translate: `${-j * 1.3}px 0` },
    'samping-kanan': { opacity: 0, translate: `${j * 1.3}px 0` },
    tumbuh: { opacity: 0, scale: String(1 - j / 300) },
    tirai: { clipPath: 'inset(100% -40px -40px -40px)' },
  })[jenis] || { opacity: 0 };

  function hitung(el, lama) {
    const asli = el.textContent, m = asli.match(/\d[\d.,]*/);
    if (!m) return;
    const desimal = (m[0].match(/,(\d+)$/) || ['', ''])[1].length, ribuan = /\.\d{3}/.test(m[0]);
    const angka = parseFloat(m[0].replace(/\./g, '').replace(',', '.'));
    const tulis = v => {
      let [a, b] = v.toFixed(desimal).split('.');
      if (ribuan) a = a.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
      return asli.replace(m[0], b ? a + ',' + b : a);
    };
    el.style.minWidth = el.offsetWidth + 'px';
    const mulai = performance.now();
    (function langkah(t) {
      const p = Math.min(1, (t - mulai) / (lama * 2));
      el.textContent = p < 1 ? tulis(angka * (1 - (1 - p) ** 3)) : asli;
      if (p < 1) requestAnimationFrame(langkah);
    })(mulai);
  }

  function main(el, jenis, tunda) {
    const r = RASA[document.documentElement.dataset.gerak] || RASA.sedang;
    el.removeAttribute('data-anim-tunggu');
    if (jenis === 'hitung') return hitung(el, r.lama);
    if (jenis === 'garis') {  // coretan atau motif SVG digambar
      el.querySelectorAll('path, line, polyline, circle').forEach(g => {
        const n = g.getTotalLength();
        g.animate([{ strokeDasharray: n, strokeDashoffset: n }, { strokeDasharray: n, strokeDashoffset: 0 }],
          { duration: r.lama * 1.6, delay: tunda, easing: 'ease-out', fill: 'backwards' });
      });
      return;
    }
    const dari = awal(jenis, r.jarak);
    const ke = jenis === 'tirai' ? [{ clipPath: 'inset(-40px -40px -40px -40px)', offset: 1 }] : [];
    el.animate([{ ...dari, offset: 0 }, ...ke], { duration: r.lama, delay: tunda, easing: r.lentur, fill: 'backwards' });
  }

  function pasang(akar = document) {
    if (kurangi.matches || !('IntersectionObserver' in window) || !Element.prototype.animate) return;
    const tugas = new Map();  // pemicu -> [[elemen, jenis, tunda]]
    akar.querySelectorAll('[data-anim], [data-urut]').forEach(el => {
      if (el.dataset.animSiap) return;
      el.dataset.animSiap = '1';
      const daftar = el.dataset.urut !== undefined
        ? [...el.children].map((a, i) => [a, el.dataset.urut || 'naik', Math.min(i, 6) * 80])
        : [[el, el.dataset.anim || 'naik', Math.min(Number(el.dataset.tunda) || 0, 400)]];
      daftar.forEach(([a, jenis]) => { if (jenis !== 'hitung') a.setAttribute('data-anim-tunggu', ''); });
      tugas.set(el, daftar);
    });
    const lepas = el => { (tugas.get(el) || []).forEach(t => main(...t)); tugas.delete(el); io.unobserve(el); };
    const io = new IntersectionObserver(daftar => daftar.forEach(d => d.isIntersecting && lepas(d.target)),
      { rootMargin: '0px 0px -8% 0px' });
    tugas.forEach((_, el) => io.observe(el));
    const semua = () => [...tugas.keys()].forEach(lepas);
    addEventListener('scroll', () => {  // isi paling bawah tidak boleh tertinggal tersembunyi
      if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) semua();
    }, { passive: true });
    addEventListener('beforeprint', semua);
    kurangi.addEventListener('change', semua);
    document.addEventListener('focusin', e => [...tugas.keys()].filter(k => k.contains(e.target)).forEach(lepas));
  }

  window.pasangAnimasi = pasang;  // di React/Vue panggil sesudah komponen terpasang
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => pasang());
  else pasang();
})();
