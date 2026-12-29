# Reverse Design Alchemy

**Bahasa Indonesia** · [English](README.en.md)

Skill untuk AI agent: membuat tampilan web dari **referensi desain** (screenshot/gambar) atau dari **brief teks**.

> **Konsepnya sama dengan referensi. Isinya dari proyekmu. Bukan jiplakan.**

Versi 2.9.0 · Lisensi [MIT](LICENSE) · Format [SKILL.md](skills/reverse-design-alchemy/SKILL.md)

## Apa yang dilakukan

- **Membedah referensi**: susunan tiap section, warna, sudut, bayangan, semua gambar (termasuk yang kecil), dan font yang dicocokkan lewat pengukuran.
- **Menerjemahkan konsep** ke isi proyekmu, ditambah variasi desain sendiri.
- **Mengurus foto**: menghapus latar bila perlu, mengenali satu foto yang dipecah ke beberapa bingkai, dan subjek yang menyembul dari bingkai.
- **Membuat banyak halaman** dari satu referensi dengan gaya yang seragam.
- **Menambah detail**: animasi, form sesuai tema, penekanan kata, foto yang bisa diklik atau digeser.
- **Memeriksa hasilnya** dengan script sebelum dinyatakan selesai.

## Bisa dipakai di AI apa?

Skill ini tidak terikat ke satu AI. Isinya teks (`SKILL.md`) dan script Python. Yang menentukan hasilnya adalah **kemampuan** AI yang dipakai:

| Jenis AI | Contoh | Yang bisa dilakukan | Cara pasang |
|---|---|---|---|
| Agent yang bisa menjalankan perintah di komputermu | Codex, Cursor, GitHub Copilot, Gemini CLI, Antigravity, OpenCode, Claude Code | Alur penuh: ukur, bangun, potret, periksa | A, B, atau C |
| Aplikasi chat yang menerima unggahan skill | ChatGPT, Gemini, Claude | Sebagian: script yang butuh browser atau internet bisa tidak jalan | D |
| AI chat lain tanpa fitur skill | chatbot yang bisa membaca file | Mode manual: mengikuti panduan, tanpa pengukuran script | E |

Alur penuh butuh AI yang **bisa melihat gambar**. Kalau tidak bisa, pakai mode brief-first (tanpa referensi gambar). Jalur cadangan lengkap ada di [`references/agen.md`](skills/reverse-design-alchemy/references/agen.md).

## Kebutuhan

Untuk alur penuh:

- Python 3.9+ dengan Pillow, numpy, scipy, Playwright
- Chromium (dipasang lewat Playwright)
- Opsional: `rembg` (latar foto rumit), `cairosvg` (pratinjau SVG), internet (mencocokkan font Google)

## Instalasi

Pilih **satu** cara.

### Untuk semua project atau satu project?

Berlaku untuk cara A dan B.

| Pilihan | Skill berlaku di | Lokasi pemasangan |
|---|---|---|
| Global | Semua project di komputermu | `.agents/skills/` atau `.claude/skills/` di folder **home** |
| Per project | Project itu saja | `.agents/skills/` atau `.claude/skills/` di dalam folder **project** |

Nama folder skill-nya `reverse-design-alchemy`.

### A. Satu perintah

Butuh [Node.js](https://nodejs.org) 22.20 atau lebih baru. Memakai [skills CLI](https://github.com/vercel-labs/skills), yang mendukung banyak agent.

**Per project:** buka terminal di folder project-mu, lalu jalankan:

```bash
npx skills add AgiiLSaputra/Reverse-Design-Alchemy
```

**Global:** tambahkan `-g`:

```bash
npx skills add AgiiLSaputra/Reverse-Design-Alchemy -g
```

Lalu pilih agent yang kamu pakai.

### B. Clone manual (tanpa Node.js)

```bash
git clone https://github.com/AgiiLSaputra/Reverse-Design-Alchemy.git
cd Reverse-Design-Alchemy
```

**Global:**

```bash
python skills/reverse-design-alchemy/scripts/pasang.py
```

**Per project:**

```bash
python skills/reverse-design-alchemy/scripts/pasang.py --proyek /path/ke/project
```

Di Windows contohnya `--proyek "D:\web\toko"`. Di Linux/macOS pakai `python3` kalau `python` tidak ada.

Skill disalin ke dua lokasi:

| Folder | Dibaca oleh |
|---|---|
| `.agents/skills/` | Codex, Cursor, GitHub Copilot, Gemini CLI, Antigravity, OpenCode |
| `.claude/skills/` | Claude Code |

Khusus Claude Code, bisa juga dipasang sebagai plugin:

```
/plugin marketplace add AgiiLSaputra/Reverse-Design-Alchemy
/plugin install reverse-design-alchemy@reverse-design-alchemy
```

### C. Agent yang tidak mengenal folder skill

Perintah ini menyalin skill ke project dan menambahkan petunjuknya ke `AGENTS.md`:

```bash
python skills/reverse-design-alchemy/scripts/pasang.py --proyek /path/ke/project --target agents --agents-md
```

Kalau agent-mu memakai file instruksi lain, salin baris petunjuk dari `AGENTS.md` ke file itu.

### D. Aplikasi chat: ChatGPT, Gemini, Claude

Unduh `reverse-design-alchemy.zip` dari halaman [Releases](https://github.com/AgiiLSaputra/Reverse-Design-Alchemy/releases), lalu unggah:

| Aplikasi | Langkah | Catatan |
|---|---|---|
| ChatGPT | **Plugins** > tab **Skills** > **Add** > **Upload from your computer**. Kalau zip ditolak, ekstrak lalu unggah foldernya. | Ketersediaan tergantung paket dan pengaturan workspace ([bantuan](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)) |
| Gemini | Buka menu skill, pilih **Upload** ([bantuan](https://support.google.com/gemini?p=pn_skills)) | Usia 18+. Script tidak bisa mengakses internet |
| Claude | **Plugins** > **Add** > **Upload plugin** | Nyalakan **Code execution and file creation** |

Menu aplikasi bisa berubah. Kalau berbeda, ikuti halaman bantuannya.

### E. AI lain tanpa fitur skill

Ekstrak zip-nya, lampirkan `SKILL.md`, `references/agen.md`, dan gambar referensimu, lalu kirim:

> Baca SKILL.md sampai habis, lalu ikuti mode manual di agen.md. Buat halaman dari referensi ini untuk proyek saya: ...

Kalau AI-nya minta file lain dari folder `references/` atau `assets/`, lampirkan juga.

## Menyiapkan alat (sekali saja)

Perlu untuk cara A, B, dan C. Cara termudah: minta agent-mu, *"siapkan alat untuk skill reverse-design-alchemy"*.

Atau manual, dari folder hasil clone:

```bash
python -m pip install -r skills/reverse-design-alchemy/requirements.txt
python -m playwright install chromium
python skills/reverse-design-alchemy/scripts/cek_siap.py
```

## Cara pakai

1. Buka folder project websitemu.
2. Taruh gambar referensi di folder `referensi/`.
3. Minta:

> Pakai skill reverse-design-alchemy, buat halaman beranda, katalog, dan kontak dari `referensi/a.png` untuk toko sepeda saya.

Tanpa gambar juga bisa:

> Pakai skill reverse-design-alchemy, rancang website untuk kedai kopi saya. Gayanya hangat dan sederhana.

Hasil catatan kerja disimpan di project-mu: `TEMA.md` dan folder `.tema/`.

## Memperbarui

| Cara pasang | Perintah |
|---|---|
| skills CLI | `npx skills update` |
| Plugin Claude Code | Di terminal: `claude plugin marketplace update reverse-design-alchemy`, lalu `claude plugin update reverse-design-alchemy@reverse-design-alchemy` |
| Clone manual | `git pull`, lalu `python skills/reverse-design-alchemy/scripts/pasang.py --timpa` (tambahkan `--proyek` untuk pemasangan per project) |
| Aplikasi chat | Unggah ulang zip terbaru |

## Masalah umum

| Gejala | Solusi |
|---|---|
| Skill tidak terbaca | Tutup lalu buka lagi agent-nya. Pastikan nama folder `reverse-design-alchemy`. |
| `Dilewati, sudah ada` | Tambahkan `--timpa`. Versi lama otomatis dicadangkan. |
| `Jangan jalankan script dari dalam folder skill` | Jalankan script dari folder project-mu. |
| Chromium belum tersedia | `python -m playwright install chromium` |

## Batasan

- Yang dibuat hanya **tampilan (front end)** dengan data contoh. Login, database, dan pembayaran belum berfungsi.
- Teks, logo, foto, dan ilustrasi dari referensi tidak disalin.
- Kamu tetap bertanggung jawab atas hak pakai referensi dan aset yang dipakai.

## Isi repo

```
skills/reverse-design-alchemy/
├── SKILL.md           aturan dan alur utama
├── references/        panduan per topik
├── scripts/           script Python untuk mengukur dan memeriksa
├── assets/            CSS dan JavaScript siap pakai
└── requirements.txt
.claude-plugin/        opsional, untuk plugin Claude Code
```

## Lisensi

[MIT](LICENSE)
