// Gaya coretan tangan (data-tekan="tangan-*") memakai rough-notation. Gaya lain cukup penekanan.css.
// TIDAK ADA gaya bawaan: nilai kosong atau tidak dikenal tidak digambar apa pun.
const TANGAN = {
  "tangan-garis": "underline",
  "tangan-lingkaran": "circle",
  "tangan-kotak": "box",
  "tangan-stabilo": "highlight",
  "tangan-kurung": "bracket",
  "tangan-coret": "strike-through",
};

/** pasangPenekanan(annotate, akar) -> fungsi untuk melepas. `annotate` diimpor dari "rough-notation". */
export async function pasangPenekanan(annotate, akar = document) {
  await document.fonts.ready; // posisi coretan baru tepat setelah font selesai dimuat
  const diam = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const lepas = [];
  for (const el of akar.querySelectorAll('[data-tekan^="tangan-"]')) {
    const jenis = TANGAN[el.dataset.tekan];
    if (!jenis) {
      console.warn("data-tekan tidak dikenal:", el.dataset.tekan, el);
      continue;
    }
    const s = getComputedStyle(el);
    const a = annotate(el, {
      type: jenis,
      color: (s.getPropertyValue("--tekan") || s.getPropertyValue("--aksen")).trim(),
      strokeWidth: Math.max(1.5, parseFloat(s.fontSize) * 0.045),
      animate: !diam,
      multiline: true,
      ...(jenis === "bracket" && { brackets: ["left", "right"] }),
    });
    a.show();
    el.dataset.tekanTerpasang = "1";
    lepas.push(() => {
      a.remove();
      delete el.dataset.tekanTerpasang;
    });
  }
  return () => lepas.forEach((f) => f());
}
