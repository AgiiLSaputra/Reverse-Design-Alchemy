# Arahan gambar

Tujuannya: gambar di hasil terasa satu tema dengan referensi, tetapi **subjeknya dari proyek user**. Orang, produk, dan adegan di referensi tidak ditiru.

Sumbernya dua: tabel Daftar periksa foto (perlakuan) dan Rencana isi (subjek). Isi satu baris per tempat gambar di hasil, termasuk kalau referensi tidak punya foto tetapi proyek membutuhkannya (beri label TEBAKAN).

```markdown
## Arahan gambar
| Tempat | Subjek (dari proyek) | Bingkai dan jarak | Latar dan cahaya | Rasio dan ukuran minimal | Perlakuan CSS | Fokus di ponsel |
|---|---|---|---|---|---|---|
| hero | ... | setengah badan, subjek di kanan, kiri kosong untuk judul | polos warna token, lembut dari kiri | 4:5, 1200x1500 | border-radius, filter | object-position: 70% 30% |
```

Di bawah tabel, untuk tiap tempat:
- **Kata kunci pencarian:** 3-6 kata (Inggris), untuk situs foto berlisensi bebas.
- **Prompt gambar AI:** subjek, bingkai, latar, cahaya, tone, rasio. Tanpa nama merek, nama orang, atau nama seniman.

## Latar foto
Perlu latar atau tidak ditentukan slot di referensi: ikuti `aset.md`. Untuk slot tanpa latar, prompt gambar AI meminta latar putih polos supaya mudah dihapus.

## Aturan
- Ukuran minimal = dua kali ukuran tampil terbesar.
- Ruang kosong untuk teks ditentukan dari letak teks di hasil, bukan di referensi.
- Semua foto satu tone. Foto user yang beda-beda disamakan lewat CSS, bukan diedit.
- Foto belum ada: pasang tempat bertanda dengan rasio dan bentuk potongan yang sama.
- Saat menyerahkan hasil, beri user daftar singkat foto yang perlu disiapkan, dalam bahasa sehari-hari.
