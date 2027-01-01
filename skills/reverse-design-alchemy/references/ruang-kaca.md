# Card melayang, miring, dan kaca bergradasi

Berlaku untuk **semua** referensi, bukan satu desain. Baca kalau melihat salah satu:
- card diputar, atau sisi kiri dan kanannya tidak sama tinggi (perspektif);
- ukuran card berbeda-beda sehingga ada yang terasa jauh, sebagian tertutup subjek, sebagian menimpanya;
- garis elips atau kurva yang mengikat card (orbit);
- permukaan card tidak rata warnanya: gradasi, kaca, kilau di tepi.

Card datar berwarna putih **bukan** versi sederhana dari itu. Itu desain lain.

**Card tegak yang hanya memudar ke latar** (terang di satu sisi, hilang di sisi lain) bukan urusan file ini: pakai `lebur.py` (lebur-cahaya.md), karena `ruang.py` menghasilkan warna pekat.

## Urutan
1. `python SKILL_DIR/scripts/ruang.py petak referensi/a.jpg --persen 0,15,50,70` (beberapa potongan sampai semua card terbaca besar). Angka di kisi = piksel gambar asli.
2. Tulis `.tema/ruang/objek.json`:
```json
{"referensi": "referensi/a.jpg",
 "panggung": [0, 0, 735, 555],
 "subjek": [227, 263, 277, 286],
 "orbit": {"kiri": [80, 384], "kanan": [652, 384], "atas": [366, 326], "bawah": [366, 442]},
 "garis": [[[101, 182], [80, 320], [80, 383]]],
 "objek": [
   {"nama": "suara", "material": "kaca", "sudut": [[37,110],[164,103],[168,173],[41,181]]},
   {"nama": "papan", "lapis": "depan", "sudut": [[113,338],[243,342],[242,405],[113,409]]}
 ]}
```
`sudut` urut kiri-atas, kanan-atas, kanan-bawah, kiri-bawah; ikuti tepi card yang miring, jangan kotak tegak. Sudut yang tertutup subjek diperkirakan. `lapis`: `belakang` atau `depan` terhadap subjek; kosongkan kalau tidak bersentuhan. `material`: `kaca` atau `padat`. `subjek`, `orbit`, `garis`, `panggung` hanya kalau ada.
3. `ruang.py ukur`. Buka `.tema/ruang/peta.png`: **garis merah harus menempel di tepi tiap card**. Meleset berarti angkamu salah.
4. Ikuti `.tema/ruang/resep.md` dan salin `ruang.css`. Isi card diambil dari data proyek, bukan dari referensi.
5. `ruang.py banding <url>`, lalu potret dan lihat sendiri. `cek_wadah.py` menjalankan pemeriksaan yang sama.

## Hal kecil yang sering rusak di komposisi ini
- Tombol atau judul menimpa card: beri jarak sesuai referensi.
- Teks melingkar (cap) menabrak dirinya sendiri: pakai `textLength` sama dengan keliling lingkaran.
- Gerak melayang: geser elemen pembungkus di dalam card atau pakai `translate`, jangan menimpa `transform` dari `ruang.css`. Matikan saat `prefers-reduced-motion`.

## Batas
- Ketepatan bergantung pada titik sudut yang kamu baca. Selisih 1-2 px pada card kecil diabaikan.
- Script hanya meniru gradasi **linear** (termasuk beda warna yang sama terangnya). Radial, conic, banyak warna, atau foto ditandai `RUMIT`: tulis CSS-nya sendiri dan bandingkan dengan mata. Kilau berbentuk bercak juga ditambahkan sendiri.
- Bentuk card dianggap segi empat bersudut bulat. Lingkaran, blob, atau card melengkung tidak diukur bentuknya.
- Urutan tumpang antar card mengikuti urutan elemen di HTML dan tidak diperiksa.
- Satu panggung per halaman (biasanya hero). Card kaca di grid biasa: ukur dengan cara sama, pakai hanya baris latarnya dari `ruang.css`.
- Blur di belakang kaca tidak bisa diukur dari gambar.
