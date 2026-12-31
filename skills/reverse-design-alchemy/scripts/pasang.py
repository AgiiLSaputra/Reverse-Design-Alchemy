"""Salin skill ini ke folder skill milik agent.

  python pasang.py                          untuk semua project (folder home)
  python pasang.py --proyek D:/web/toko     hanya untuk satu project
  python pasang.py --target claude          agents, claude, atau semua (bawaan)
  python pasang.py --proyek . --agents-md   tambah petunjuk di AGENTS.md (agent tanpa folder skill)
  python pasang.py --timpa                  ganti yang sudah ada (versi lama dicadangkan)
"""
import argparse, shutil, sys, time
from pathlib import Path

for aliran in (sys.stdout, sys.stderr):
    if hasattr(aliran, "reconfigure"):
        aliran.reconfigure(encoding="utf-8", errors="replace")

NAMA = "reverse-design-alchemy"
ASAL = Path(__file__).resolve().parent.parent
TARGET = {"agents": ".agents", "claude": ".claude"}
TANDA = f"<!-- skill:{NAMA} -->"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--target", choices=[*TARGET, "semua"], default="semua")
    p.add_argument("--proyek", help="folder project; kosong = folder home")
    p.add_argument("--agents-md", action="store_true", help="butuh --proyek")
    p.add_argument("--timpa", action="store_true")
    a = p.parse_args()
    if a.agents_md and not a.proyek:
        sys.exit("--agents-md butuh --proyek.")
    akar = (Path(a.proyek).expanduser() if a.proyek else Path.home()).resolve()
    if not akar.is_dir():
        sys.exit(f"Folder tidak ditemukan: {akar}")

    tersedia, dipasang = [], 0
    for kunci in (TARGET if a.target == "semua" else [a.target]):
        tujuan = akar / TARGET[kunci] / "skills" / NAMA
        if tujuan.resolve() == ASAL:
            print(f"Sudah di tempatnya: {tujuan}")
        elif tujuan.exists() and not a.timpa:
            print(f"Dilewati, sudah ada (pakai --timpa): {tujuan}")
        else:
            if tujuan.exists():
                # di luar folder skills, supaya cadangan tidak terbaca sebagai skill kedua
                cadangan = akar / TARGET[kunci] / "skills-cadangan" / f"{NAMA}-{time.strftime('%Y%m%d-%H%M%S')}"
                cadangan.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(tujuan), str(cadangan))
                print(f"Versi lama dicadangkan: {cadangan}")
            shutil.copytree(ASAL, tujuan, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            print(f"Dipasang: {tujuan}")
            dipasang += 1
        tersedia.append(tujuan)

    if a.agents_md:
        berkas = akar / "AGENTS.md"
        isi = berkas.read_text(encoding="utf-8") if berkas.exists() else ""
        if TANDA in isi:
            print(f"AGENTS.md sudah berisi petunjuk: {berkas}")
        else:
            jalur = (tersedia[0] / "SKILL.md").relative_to(akar).as_posix()
            blok = (f"{TANDA}\n## Desain dari referensi\nUntuk membuat atau mengubah tampilan dari referensi "
                    f"atau brief desain, baca `{jalur}` sampai habis lalu ikuti.\n")
            berkas.write_text((isi.rstrip() + "\n\n" if isi.strip() else "") + blok, encoding="utf-8")
            print(f"Petunjuk ditambahkan: {berkas}")
    if not dipasang and not a.agents_md:
        sys.exit(1)


if __name__ == "__main__":
    main()
