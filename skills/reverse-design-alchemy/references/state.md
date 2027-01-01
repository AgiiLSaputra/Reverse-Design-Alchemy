# State di referensi statis

Desainer memamerkan hover, focus, atau "setelah diklik" dengan membuat **satu dari beberapa item sejenis** tampil lain: warna pekat, terangkat, bayangan berwarna, garis bawah. Kursor biasanya tidak digambar. Maksudnya "beginilah tampilannya saat disentuh", bukan "card ini jenis lain".

## Cara memutuskan
1. Kumpulkan deretan item yang anatominya sama (urutan isi sama: judul, teks, harga, titik, gambar). Isi dan fotonya boleh beda.
2. Satu tampil lain (bandingkan latar, teks, bayangan, posisi naik, ukuran, garis): itu **pameran state**. Ini bawaannya, tidak perlu bukti kursor.
3. Tentukan jenisnya:

| Deretannya | `tafsiran` | Saat diam | Saat disentuh |
|---|---|---|---|
| card, ubin, atau baris yang membuka sesuatu | `sorot` | **semua sama**, gaya mayoritas | item mana pun memakai gaya contoh saat `:hover`, `:focus-visible`, dan ditekan |
| tab, kategori, menu, titik carousel, pilihan | `terpilih` | satu terpilih (`aria-selected`/`aria-current`) | klik memindahkan pilihan; hover memberi petunjuk |

4. `varian` (beda permanen) hanya kalau ada bukti di **isi**: anatomi atau fungsinya lain, ada label seperti "Paling laris", polanya berulang berselang-seling, atau user bilang begitu. Warna saja bukan bukti.

## Menerapkan
```css
.promo { transition: background-color .2s, color .2s, transform .2s, box-shadow .2s; }
.promo:hover, .promo:focus-visible, .promo:active {
  background: var(--aksen); color: var(--di-aksen);
  transform: translateY(-4px); box-shadow: var(--bayangan-aksen);
}
.promo:hover .harga, .promo:focus-visible .harga { color: inherit; }
@media (prefers-reduced-motion: reduce) { .promo { transition: none; transform: none !important; } }
```
Semua yang ikut berubah pada contoh ikut berubah di hasil (warna teks, harga, titik, tombol). Elemen harus bisa difokus: pakai `<a>` atau `<button>`. Ponsel tidak punya hover, jadi `:active` wajib ada.

## Catat dan periksa
```json
"kelompok": [
  {"nama": "promo", "anggota": ["13,34,23,8", "38,34,23,8", "63,34,23,8"], "tafsiran": "sorot", "sorot": 2}
]
```
`anggota` adalah kotak tiap item (persen gambar asli, sertakan garis bawahnya). Item di hasil diberi `data-kelompok="promo"`.

- `python SKILL_DIR/scripts/cek_state.py`: menunjukkan anggota yang beda menurut piksel. Pengukuran bisa meleset pada card berfoto penuh; yang terlihat tetap menang.
- `python SKILL_DIR/scripts/cek_state.py http://localhost:5173`: memeriksa saat diam, hover, dan fokus. Buka potretnya di `.tema/state/`.

Saat menyerahkan hasil, bilang satu kalimat, mis. "Card merah di referensi saya jadikan efek hover; kalau memang harus selalu merah, bilang saja."
