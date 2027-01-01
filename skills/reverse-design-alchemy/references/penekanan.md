# Penekanan kata penting

**Tidak ada gaya bawaan.** Garis bawah bukan cadangan. Gaya dipilih dari desainnya, tiap proyek dinilai ulang.

## Cara memilih
1. **Lihat referensi dulu.** Cari bagaimana kata penting dibedakan: bidang di belakang kata, garis, lingkaran, warna lain, huruf lain, huruf garis tepi. Perbesar dengan `potong.py --skala 5`, catat di `penekanan` pada bedah.json. Ada contohnya: **pakai bentuk itu**, termasuk arah miring, tebal, sudut, putaran, dan warnanya.
2. **Referensi tidak punya contoh:** turunkan dari bahasa bentuk desainnya. Perhatikan sudut tombol dan panel, garis atau potongan miring, ada tidaknya coretan tangan, dan cara warna pekat dipakai. Penekanan memakai bentuk yang sudah ada di desain.

| Yang terlihat di desain | Gaya yang cocok |
|---|---|
| potongan miring, sporty, otomotif, energik | `jajargenjang` |
| sudut tajam, blok warna pekat, poster, neo-brutalist | `blok` atau `stiker` |
| tombol dan panel serba bulat, aplikasi ramah | `pil` |
| tempelan, kolase, manga | `stiker` atau `sapuan` |
| kertas, catatan, doodle, gambar tangan | `tangan-lingkaran`, `tangan-stabilo`, `tangan-garis`, `tangan-kurung` |
| organik, artisan, alam, kuliner rumahan | `sapuan` atau `tangan-lingkaran` |
| editorial, majalah, fashion | `huruf` atau `warna` |
| tata letak bergaris pemisah, laporan | `garis` atau `stabilo` |
| anak-anak, ceria, bentuk bergelombang | `gelombang` atau `stiker` |
| teknologi, arsitektur, grid, blueprint | `sudut` atau `blok` |
| streetwear, huruf raksasa | `kontur` |
| mewah, minimal, tenang | `warna`, `huruf`, atau tanpa penekanan sama sekali |

Tabel ini titik awal. Bentuk lain yang lebih pas dengan desainnya (pita, tiket, cap, awan, dan sebagainya) dibuat sendiri dengan nama `kustom-<nama>`; beri `--tekan-terpasang: 1` di CSS-nya.

3. **Masih ragu di antara dua:** pasang keduanya bergantian di judul utama, potret, pilih yang paling menyatu.

## Daftar gaya

| Gaya | Bentuk |
|---|---|
| `blok` | kotak latar penuh |
| `jajargenjang` | latar miring; `--tekan-arah: 104deg` condong `/`, `76deg` condong `\` |
| `pil` | latar ujung bulat |
| `stiker` | label berbingkai sedikit miring (`--tekan-putar`) |
| `sapuan` | sapuan kuas |
| `stabilo` | pita warna di separuh bawah huruf |
| `sudut` | siku di dua pojok |
| `garis` / `gelombang` | garis bawah rata / bergelombang |
| `warna` | warna huruf saja |
| `huruf` | ganti font (`--font-aksen`, cocokkan dengan `cocok_font.py cari --peran aksen`) |
| `kontur` | huruf garis tepi, hanya untuk judul besar |
| `gradasi` | huruf bergradasi (`--tekan-gradasi`), hanya kalau referensi memakainya |
| `tangan-garis`, `tangan-lingkaran`, `tangan-kotak`, `tangan-stabilo`, `tangan-kurung`, `tangan-coret` | coretan tangan (rough-notation). `tangan-coret` hanya untuk hal yang memang dicoret, mis. harga lama |

## Takaran
- 1-3 kata, paling banyak satu penekanan per judul, dan tidak di setiap judul.
- Satu gaya utama per proyek. Desain yang ramai boleh punya 1-2 gaya pendamping yang serumpun (mis. `tangan-lingkaran` di hero dan `tangan-garis` di section lain; `jajargenjang` di hero dan `warna` di dalam teks). Referensi yang jelas memakai beberapa bentuk: ikuti.
- Tidak di tombol, menu, form, dan tabel.
- Warna dari token. `--tekan-teks` di atas `--tekan` harus kontras (minimal 3 untuk judul besar, 4.5 untuk teks kecil).

## Catat
Di token.json: `"penekanan": ["jajargenjang", "warna"]` dan `"penekanan_alasan": "<apa yang terlihat di referensi atau desain>"`. Tanpa penekanan: `"penekanan": []` dengan alasannya.

## Kode
Salin `SKILL_DIR/assets/penekanan.css` ke proyek dan impor sekali. `penekanan.js` hanya perlu untuk gaya `tangan-*`.

```html
<h1>Kopi <span data-tekan="jajargenjang">paling segar</span> hari ini</h1>
```
```css
:root { --aksen: #e8542a; --tekan-teks: #ffffff; }
```

HTML biasa:
```html
<link rel="stylesheet" href="penekanan.css">
<script type="module">
  import { annotate } from "https://cdn.jsdelivr.net/npm/rough-notation@0.5.1/lib/rough-notation.esm.js";
  import { pasangPenekanan } from "./penekanan.js";
  pasangPenekanan(annotate);
</script>
```

React (Vue: sama, di `onMounted` dan `onUnmounted`):
```js
import { annotate } from "rough-notation";
import { pasangPenekanan } from "./penekanan.js";

useEffect(() => {
  let lepas, batal = false;
  pasangPenekanan(annotate, ref.current).then((f) => (batal ? f() : (lepas = f)));
  return () => { batal = true; lepas?.(); };
}, []);
```
