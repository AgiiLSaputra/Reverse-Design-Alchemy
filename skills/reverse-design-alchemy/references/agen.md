# Menjalankan skill di berbagai agent

Alur penuh di SKILL.md menganggap agent bisa melihat gambar, menjalankan perintah, dan membuka browser. Kalau salah satunya tidak ada, pakai jalur di bawah. Aturan desain tetap berlaku; yang berubah hanya cara mengukur dan membuktikan.

## Kalau ada yang tidak bisa

| Yang tidak ada | Cara tahu | Yang dilakukan |
|---|---|---|
| Melihat gambar | Buka satu gambar referensi: bisakah kamu menyebut detail spesifiknya? | Mode referensi tidak bisa. Katakan terus terang. Tawarkan: user menjelaskan referensinya (pakai Mode brief-first, label `ARAHAN`), atau ganti ke model yang bisa melihat. Jangan membuat `bedah.json` dan jangan menjalankan `cocok_tema.py`. |
| Menjalankan perintah | `python --version` tidak bisa dijalankan | **Mode manual:** bedah referensi dengan mata, tulis TEMA.md lalu kode. Label hanya `TERLIHAT` atau `TEBAKAN`, tidak pernah `DIUKUR`. Font dipilih dengan mata dan disebut "belum diukur". Beri user perintah script yang perlu dijalankan dan minta hasilnya ditempel. |
| Playwright atau Chromium | `cek_siap.py` | Script gambar (`lembar.py`, `potong.py`, `ukur.py`, `tepi.py`) tetap jalan. Sesudah membangun, minta screenshot desktop dan ponsel dari user, lalu bandingkan dengan mata. |
| Internet | `cek_siap.py` | `cocok_font.py cari ... --folder-font <folder>` membandingkan font lokal saja. Tanpa font lokal: `cocok_font.py tanpa --peran judul --font "<nama>" --alasan "tidak ada internet"`. Katakan ke user bahwa font belum dicocokkan. |
| Alat tanya | Tidak ada tool untuk bertanya | Tulis pertanyaannya sebagai teks biasa, akhiri giliran, tunggu jawaban. |
| Proses latar (dev server mati sesudah perintah selesai) | Server tidak bisa diakses di perintah berikutnya | Minta user menjalankan dev server di terminalnya, atau jalankan server dan script cek dalam satu perintah. |

"Belum selesai selama BELUM LOLOS" berlaku untuk pemeriksa yang bisa dijalankan. Pemeriksa yang tidak bisa dijalankan disebut satu per satu saat menyerahkan hasil, sebagai "belum diperiksa".

Memasang paket (`pip install`, `playwright install`) mengubah komputer user: beri tahu dulu.

## Menyiapkan alat

```
python -m pip install -r "SKILL_DIR/requirements.txt"
python -m playwright install chromium
python "SKILL_DIR/scripts/cek_siap.py"
```

## Memasang di agent

Lokasi folder skill (dicek Desember 2026; kalau tidak terbaca, lihat dokumentasi agent-nya):

| Agent | Di project | Untuk semua project |
|---|---|---|
| Codex, Cursor, GitHub Copilot, Gemini CLI, OpenCode | `.agents/skills/` | `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |

Nama folder harus `reverse-design-alchemy`, sama dengan `name` di SKILL.md. `scripts/pasang.py` menyalin ke lokasi di atas.

**Aplikasi Claude (web/desktop):** unggah file zip-nya di halaman Plugins (atau Customize > Skills) dan nyalakan eksekusi kode.

**Agent lain yang tidak mengenal folder skill:** taruh folder ini di project, lalu tulis di file instruksinya (mis. `AGENTS.md`): "Untuk mendesain dari referensi, baca `<path>/reverse-design-alchemy/SKILL.md` sampai habis lalu ikuti." `pasang.py --agents-md` menuliskannya untuk `AGENTS.md`.
