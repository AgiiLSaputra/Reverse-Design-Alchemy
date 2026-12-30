"""Tunjukkan apa yang tersedia di komputer ini untuk skill, dan jalur cadangan kalau tidak ada."""
import importlib.util, sys, urllib.request

for aliran in (sys.stdout, sys.stderr):
    if hasattr(aliran, "reconfigure"):
        aliran.reconfigure(encoding="utf-8", errors="replace")


def chromium():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        pw.chromium.launch().close()


def internet():
    urllib.request.urlopen("https://fonts.googleapis.com/css2?family=Anton", timeout=8).read()


def coba(fungsi):
    try:
        fungsi()
        return True
    except Exception:
        return False


def main():
    ada = lambda modul: importlib.util.find_spec(modul) is not None
    hasil = [
        ("Python 3.9+", sys.version_info >= (3, 9), "pasang Python yang lebih baru"),
        ("Pillow", ada("PIL"), "pip install Pillow"),
        ("numpy", ada("numpy"), "pip install numpy"),
        ("scipy", ada("scipy"), "pip install scipy"),
        ("Playwright + Chromium", coba(chromium), "python -m pip install playwright, lalu python -m playwright install chromium"),
        ("Google Fonts", coba(internet), "font dicocokkan dari folder lokal atau dicatat belum dicocokkan"),
        ("rembg (opsional)", ada("rembg"), "latar foto yang rumit tidak bisa dihapus otomatis"),
        ("CairoSVG (opsional)", ada("cairosvg"), "preview SVG dilewati"),
    ]
    for nama, ok, kalau_tidak in hasil:
        print(f"{'ADA  ' if ok else 'TIDAK'} {nama}" + ("" if ok else f" -> {kalau_tidak}"))
    print("Kemampuan melihat gambar tidak bisa dicek script: lihat references/agen.md.")


if __name__ == "__main__":
    main()
