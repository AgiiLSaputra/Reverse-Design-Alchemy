/* Foto yang bisa diganti: tumpuk, geser, galeri, slide. Tanpa pustaka. Panduan: references/ganti-foto.md
   Bingkai (data-foto) tetap di tempatnya, ISINYA yang berpindah, jadi saat diam tampilannya sama dengan referensi.
   Elemen tidak dipindah-pindah: yang diubah hanya atribut img, teks [data-teks], dan href. */
(function () {
  const tenang = matchMedia('(prefers-reduced-motion: reduce)');
  const gambar = s => s.matches('img') ? s : s.querySelector('img');
  const tautan = s => s.matches && s.matches('a[href]') ? s : s.querySelector('a[href]');
  const ATRIBUT = ['src', 'srcset', 'alt'];

  function baca(s) {
    const im = s.querySelector ? gambar(s.nodeType === 11 ? s.firstElementChild : s) || s.querySelector('img') : null;
    const a = s.nodeType === 11 ? s.querySelector('a[href]') : tautan(s);
    const latar = s.nodeType === 11 ? s.firstElementChild?.style.backgroundImage : getComputedStyle(s).backgroundImage;
    return {
      img: im && ATRIBUT.map(n => im.getAttribute(n)), posisi: im?.style.objectPosition || '',
      latar: im ? null : latar, href: a?.getAttribute('href'),
      teks: [...s.querySelectorAll('[data-teks]')].map(e => e.textContent),
    };
  }

  function tulis(s, isi) {
    const im = gambar(s), a = tautan(s);
    if (im && isi.img) {
      ATRIBUT.forEach((n, i) => isi.img[i] == null ? im.removeAttribute(n) : im.setAttribute(n, isi.img[i]));
      im.style.objectPosition = isi.posisi;
    } else if (!im && isi.latar) s.style.backgroundImage = isi.latar;
    s.querySelectorAll('[data-teks]').forEach((e, i) => { if (isi.teks[i] != null) e.textContent = isi.teks[i]; });
    if (a && isi.href != null) a.setAttribute('href', isi.href);
  }

  function pasang(wadah) {
    if (wadah.gantiFoto) return;
    const pola = wadah.dataset.ganti;
    const slot = [...wadah.querySelectorAll('[data-foto]')];
    if (!slot.length) return;
    const z = e => parseInt(getComputedStyle(e).zIndex, 10) || 0;
    const utama = wadah.querySelector('[data-utama]') || slot[0];
    // urutan giliran: tumpuk dari depan ke belakang, lainnya menurut urutan di HTML
    let urut = slot;
    if (pola === 'tumpuk') urut = [utama, ...slot.filter(s => s !== utama).sort((a, b) => z(b) - z(a) || slot.indexOf(b) - slot.indexOf(a))];
    if (pola === 'galeri') urut = [utama, ...slot.filter(s => s !== utama)];
    const awal = [...urut.map(baca), ...[...wadah.querySelectorAll('template[data-cadangan]')].map(t => baca(t.content))];
    let dek = awal.map((_, i) => i);  // dek[i] = nomor foto yang tampil di urut[i]
    const rel = wadah.querySelector('[data-rel]');
    const bergulir = () => !!rel && rel.scrollWidth > rel.clientWidth + 4;
    const titik = wadah.querySelector('[data-titik]');
    const bisaKlik = pola === 'tumpuk' || pola === 'galeri';
    let posisi = 0;

    function tampil() {
      urut.forEach((s, i) => {
        const sebelum = gambar(s)?.getAttribute('src');
        tulis(s, awal[dek[i]]);
        const im = gambar(s);
        if (im && im.getAttribute('src') !== sebelum && !tenang.matches)
          im.animate([{ opacity: 0, scale: '0.96' }, { opacity: 1, scale: '1' }], { duration: 320, easing: 'ease-out' });
        namai(s);
      });
      tandai(bergulir() ? posisi : dek[0]);
      wadah.dispatchEvent(new CustomEvent('ganti', { bubbles: true }));
    }
    function namai(s) {
      if (bisaKlik && !tautan(s)) s.setAttribute('aria-label', 'Tampilkan foto ' + (gambar(s)?.alt || slot.indexOf(s) + 1));
    }
    function tandai(n) {
      titik?.querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-current', i === n ? 'true' : 'false'));
    }
    function gulir(n) {
      posisi = (n + slot.length) % slot.length;
      const kiri = slot[posisi].offsetLeft - slot[0].offsetLeft;
      rel.scrollTo({ left: kiri, behavior: tenang.matches ? 'auto' : 'smooth' });
      tandai(posisi);
    }
    function maju(arah) {
      if (bergulir()) {
        const habis = arah > 0 && rel.scrollLeft + rel.clientWidth >= rel.scrollWidth - 4;
        const awalRel = arah < 0 && rel.scrollLeft <= 4;
        return gulir(habis ? 0 : awalRel ? slot.length - 1 : posisi + arah);
      }
      dek = arah > 0 ? [...dek.slice(1), dek[0]] : [dek[dek.length - 1], ...dek.slice(0, -1)];
      tampil();
    }
    function tukar(s) {  // foto yang diklik ke depan, yang di depan menempati tempatnya
      const i = urut.indexOf(s), j = urut.indexOf(utama);
      [dek[i], dek[j]] = [dek[j], dek[i]];
      tampil();
    }

    if ((pola === 'geser' || pola === 'slide' || wadah.dataset.panah === 'ya') && !wadah.querySelector('[data-maju]')) {
      for (const [nama, label, tanda] of [['mundur', 'Foto sebelumnya', '‹'], ['maju', 'Foto berikutnya', '›']]) {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'gf-panah gf-' + nama; b.setAttribute('data-' + nama, '');
        b.setAttribute('aria-label', label); b.textContent = tanda;
        wadah.append(b);
      }
      if (getComputedStyle(wadah).position === 'static') wadah.style.position = 'relative';
    }
    if (titik && !titik.children.length) {
      (bergulir() ? slot : awal).forEach((_, i) => {
        const b = document.createElement('button');
        b.type = 'button'; b.setAttribute('aria-label', 'Foto ' + (i + 1));
        b.addEventListener('click', () => {
          if (bergulir()) return gulir(i);
          while (dek[0] !== i) dek.push(dek.shift());
          tampil();
        });
        titik.append(b);
      });
      tandai(0);
    }
    if (bisaKlik) slot.forEach(s => {
      if (tautan(s)) return;
      s.tabIndex = 0; s.setAttribute('role', 'button'); namai(s);
    });
    wadah.querySelectorAll('img').forEach(im => { im.draggable = false; });
    const sentuh = () => slot.forEach(s => { s.style.touchAction = bergulir() ? '' : 'pan-y'; });
    sentuh(); addEventListener('resize', sentuh);

    let mulai = null, digeser = false;
    wadah.addEventListener('pointerdown', e => { mulai = [e.clientX, e.clientY]; digeser = false; });
    wadah.addEventListener('pointerup', e => {
      if (!mulai || bergulir() || e.target.closest('button')) return;
      const dx = e.clientX - mulai[0], dy = e.clientY - mulai[1];
      mulai = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.5) { digeser = true; maju(dx < 0 ? 1 : -1); }
    });
    wadah.addEventListener('click', e => {
      if (digeser) { digeser = false; e.preventDefault(); return; }
      if (e.target.closest('[data-maju]')) return maju(1);
      if (e.target.closest('[data-mundur]')) return maju(-1);
      if (!bisaKlik || e.target.closest('button, input, select, textarea, [data-titik]')) return;
      const s = e.target.closest('[data-foto]');
      if (!s) return;
      if (s !== utama) { e.preventDefault(); tukar(s); }
      else if (pola === 'tumpuk' && !e.target.closest('a')) maju(1);
    });
    wadah.addEventListener('keydown', e => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); maju(e.key === 'ArrowRight' ? 1 : -1); }
      else if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('[data-foto][role="button"]')) {
        e.preventDefault(); e.target.click();
      }
    });
    wadah.gantiFoto = { maju: () => maju(1), mundur: () => maju(-1) };
  }

  const semua = (akar = document) => akar.querySelectorAll('[data-ganti]').forEach(pasang);
  window.pasangGantiFoto = semua;  // di React/Vue panggil sesudah komponen terpasang
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => semua());
  else semua();
})();
