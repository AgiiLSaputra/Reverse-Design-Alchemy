/* Perilaku form tampilan: pesan salah berbahasa Indonesia, langkah, ringkasan, dan layar berhasil. Data tidak dikirim. */
(function () {
  const pesan = el => {
    const v = el.validity;
    if (v.valueMissing) return /radio|checkbox/.test(el.type) || el.tagName === 'SELECT' ? 'Pilih salah satu dulu.' : 'Bagian ini perlu diisi.';
    if (v.typeMismatch) return el.type === 'email' ? 'Tulis email lengkap, contoh nama@domain.com.' : 'Formatnya belum sesuai.';
    if (v.patternMismatch) return el.title || 'Formatnya belum sesuai.';
    if (v.tooShort) return `Minimal ${el.minLength} huruf.`;
    if (v.rangeUnderflow) return `Paling sedikit ${el.min}.`;
    if (v.rangeOverflow) return `Paling banyak ${el.max}.`;
    return v.valid ? '' : 'Isian ini belum bisa dipakai.';
  };
  let nomor = 0;

  function tandai(el) {
    const wadah = el.closest('fieldset, .f-baris') || el.parentElement;
    let p = wadah.querySelector(':scope > .f-galat');
    const isi = pesan(el);
    if (isi && !p) { p = document.createElement('p'); p.className = 'f-galat'; p.id = 'f-galat-' + ++nomor; wadah.append(p); }
    if (p) { p.textContent = isi; p.hidden = !isi; }
    if (isi) { el.setAttribute('aria-invalid', 'true'); el.setAttribute('aria-describedby', p.id); }
    else { el.removeAttribute('aria-invalid'); el.removeAttribute('aria-describedby'); }
    return !isi;
  }
  const periksa = akar => {
    const salah = [...akar.querySelectorAll('input, select, textarea')].filter(el => el.willValidate && !tandai(el));
    salah[0]?.focus();
    return !salah.length;
  };

  function pasang(form) {
    if (form.dataset.formSiap) return;
    form.dataset.formSiap = '1';
    form.noValidate = true;
    const langkah = [...form.querySelectorAll('[data-langkah]')];
    let kini = 0;
    const buka = n => {
      kini = n;
      langkah.forEach((l, i) => { l.hidden = i !== n; });
      form.querySelectorAll('[data-kemajuan]').forEach(e => { e.textContent = `Langkah ${n + 1} dari ${langkah.length}`; });
    };
    if (langkah.length) buka(0);
    const ringkas = () => document.querySelectorAll('[data-ringkas]').forEach(t => {
      const isian = [...form.elements].filter(e => e.name === t.dataset.ringkas && (!/radio|checkbox/.test(e.type) || e.checked));
      if (![...form.elements].some(e => e.name === t.dataset.ringkas)) return;
      t.textContent = isian.map(e => e.tagName === 'SELECT' ? (e.value ? e.selectedOptions[0].text : '') : e.value).filter(Boolean).join(', ')
        || t.dataset.kosong || '-';
    });
    form.addEventListener('input', e => { if (e.target.getAttribute('aria-invalid')) tandai(e.target); ringkas(); });
    form.addEventListener('change', e => { if (e.target.getAttribute('aria-invalid')) tandai(e.target); ringkas(); });
    form.addEventListener('click', e => {
      if (e.target.closest('[data-lanjut]') && periksa(langkah[kini])) buka(Math.min(kini + 1, langkah.length - 1));
      if (e.target.closest('[data-kembali]')) buka(Math.max(kini - 1, 0));
    });
    form.addEventListener('submit', e => {
      if (!periksa(langkah.length ? langkah[kini] : form)) return e.preventDefault();
      if (langkah.length && kini < langkah.length - 1) { e.preventDefault(); return buka(kini + 1); }
      const tujuan = form.getAttribute('action');
      if (tujuan && tujuan !== '#') return;  // sudah ada backend: biarkan terkirim
      e.preventDefault();
      const sukses = form.querySelector('[data-sukses]');
      if (sukses) { sukses.hidden = false; form.classList.add('terkirim'); sukses.tabIndex = -1; sukses.focus(); }
    });
    ringkas();
  }

  const semua = (akar = document) => akar.querySelectorAll('form[data-form]').forEach(pasang);
  window.pasangForm = semua;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => semua());
  else semua();
})();
