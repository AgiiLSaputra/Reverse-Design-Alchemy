"""Potret state normal, hover, focus, active, serta state setelah klik yang aman."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

SELECTOR_DEFAULT = (
    'a[href], button, input:not([type="hidden"]), select, textarea, summary, '
    '[role="button"], [role="tab"], [role="switch"], [role="checkbox"], '
    '[aria-pressed], [aria-selected], [aria-current], [aria-expanded], '
    '[data-interaction], [data-uji-interaksi], [data-kelompok], [onclick], '
    '[tabindex]:not([tabindex="-1"])'
)
STYLE_KEYS = (
    "background", "backgroundImage", "color", "border", "radius", "shadow",
    "outline", "outlineOffset", "transform", "opacity", "filter", "cursor",
    "fontWeight", "textDecoration", "visibility"
)


def aman(teks, batas=42):
    teks = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(teks or "").strip()).strip("-").lower()
    return (teks or "elemen")[:batas]


def gaya(locator):
    return locator.evaluate("""e => {
      const s = getComputedStyle(e);
      const pseudo = p => {
        const q = getComputedStyle(e, p);
        return { content: q.content, background: q.backgroundColor,
          color: q.color, border: q.border, shadow: q.boxShadow,
          transform: q.transform, opacity: q.opacity };
      };
      return {
        tag: e.tagName.toLowerCase(), role: e.getAttribute('role'),
        text: (e.innerText || e.getAttribute('aria-label') || e.getAttribute('title') || '').trim().slice(0, 100),
        className: (typeof e.className === 'string' ? e.className : '').slice(0, 180),
        disabled: !!e.disabled || e.getAttribute('aria-disabled') === 'true',
        ariaPressed: e.getAttribute('aria-pressed'), ariaSelected: e.getAttribute('aria-selected'),
        ariaExpanded: e.getAttribute('aria-expanded'), ariaCurrent: e.getAttribute('aria-current'),
        ariaChecked: e.getAttribute('aria-checked'), dataState: e.getAttribute('data-state'),
        checked: ('checked' in e) ? e.checked : null,
        focusVisible: e.matches(':focus-visible'), focused: document.activeElement === e,
        background: s.backgroundColor, backgroundImage: s.backgroundImage,
        color: s.color, border: s.border, radius: s.borderRadius,
        shadow: s.boxShadow, outline: s.outline, outlineOffset: s.outlineOffset,
        transform: s.transform, opacity: s.opacity, filter: s.filter,
        cursor: s.cursor, fontWeight: s.fontWeight, textDecoration: s.textDecoration,
        visibility: s.visibility,
        before: pseudo('::before'), after: pseudo('::after')
      };
    }""")


def perubahan(normal, state):
    if not state:
        return []
    beda = []
    for key in STYLE_KEYS:
        if normal.get(key) != state.get(key):
            beda.append(key)
    for key in ("ariaPressed", "ariaSelected", "ariaExpanded", "ariaCurrent", "ariaChecked", "dataState", "checked", "disabled"):
        if normal.get(key) != state.get(key):
            beda.append(key)
    for key in ("before", "after"):
        if normal.get(key) != state.get(key):
            beda.append(key)
    return beda


def tangkap(locator, tujuan):
    try:
        locator.screenshot(path=str(tujuan), animations="disabled", timeout=3000)
        return True
    except Exception:
        return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url", nargs="+", help="satu atau lebih URL halaman lokal")
    p.add_argument("--selector", default=SELECTOR_DEFAULT, help="selector tambahan/khusus untuk elemen yang diuji")
    p.add_argument("--maks", type=int, default=60, help="maksimum elemen per halaman")
    p.add_argument("--keluaran", default=".tema/interaksi")
    p.add_argument("--klik-aman", action="store_true", help="klik hanya elemen dengan data-uji-klik='true'; jangan gunakan untuk aksi destruktif")
    p.add_argument("--desktop", type=int, default=1440)
    a = p.parse_args()

    akar = Path(a.keluaran)
    akar.mkdir(parents=True, exist_ok=True)
    laporan = {}
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as exc:
            raise SystemExit(
                "Chromium Playwright belum tersedia. Jalankan `python -m playwright install chromium`, "
                f"lalu ulangi. Detail: {str(exc).splitlines()[0]}"
            )
        for url in a.url:
            bagian = aman(urlparse(url).path.strip("/") or "beranda")
            folder = akar / bagian
            folder.mkdir(parents=True, exist_ok=True)
            page = browser.new_page(viewport={"width": a.desktop, "height": 900}, reduced_motion="reduce")
            catatan = laporan[url] = {"elemen": [], "selector": a.selector}
            try:
                response = page.goto(url, wait_until="domcontentloaded", timeout=20000)
                if response and response.status >= 400:
                    catatan["error"] = f"HTTP {response.status}"
                    continue
                try:
                    page.wait_for_load_state("networkidle", timeout=3500)
                except Exception:
                    pass
                # Pindahkan pointer ke sudut kosong agar screenshot normal tidak tanpa sengaja berada di hover.
                page.mouse.move(a.desktop - 2, 898)
                daftar = page.locator(a.selector)
                jumlah = min(daftar.count(), max(0, a.maks))
                for i in range(jumlah):
                    el = daftar.nth(i)
                    try:
                        if not el.is_visible():
                            continue
                        el.scroll_into_view_if_needed(timeout=2000)
                        box = el.bounding_box(timeout=2000)
                        if not box or box["width"] < 2 or box["height"] < 2:
                            continue
                        awal = gaya(el)
                        nama = aman(f"{i+1:02d}-{awal.get('tag')}-{awal.get('text')}")
                        baris = {"nomor": i + 1, "file": nama, "normal": awal, "screenshot": {}, "perubahan": {}}
                        baris["screenshot"]["normal"] = tangkap(el, folder / f"{nama}-normal.png")

                        try:
                            el.hover(timeout=1800)
                            page.wait_for_timeout(120)
                            state = gaya(el)
                            baris["hover"] = state
                            baris["perubahan"]["hover"] = perubahan(awal, state)
                            baris["screenshot"]["hover"] = tangkap(el, folder / f"{nama}-hover.png")
                            page.mouse.move(a.desktop - 2, 898)
                        except Exception as exc:
                            baris["hover_error"] = str(exc)[:180]

                        try:
                            el.focus(timeout=1200)
                            page.wait_for_timeout(90)
                            state = gaya(el)
                            baris["focus"] = state
                            baris["perubahan"]["focus"] = perubahan(awal, state)
                            baris["screenshot"]["focus"] = tangkap(el, folder / f"{nama}-focus.png")
                        except Exception as exc:
                            baris["focus_error"] = str(exc)[:180]

                        try:
                            box = el.bounding_box(timeout=1000)
                            if box:
                                x = box["x"] + box["width"] / 2
                                y = box["y"] + box["height"] / 2
                                page.mouse.move(x, y)
                                page.mouse.down()
                                page.wait_for_timeout(90)
                                state = gaya(el)
                                baris["active"] = state
                                baris["perubahan"]["active"] = perubahan(awal, state)
                                baris["screenshot"]["active"] = tangkap(el, folder / f"{nama}-active.png")
                                page.mouse.up()
                        except Exception as exc:
                            try:
                                page.mouse.up()
                            except Exception:
                                pass
                            baris["active_error"] = str(exc)[:180]

                        if a.klik_aman:
                            boleh_tes = el.get_attribute("data-uji-klik") == "true"
                            tag = (awal.get("tag") or "").lower()
                            role = (awal.get("role") or "").lower()
                            tipe = (el.get_attribute("type") or "").lower()
                            boleh = tag == "button" or role in {"button", "switch", "tab", "checkbox"}
                            if boleh_tes and boleh and tipe not in {"submit", "reset"} and tag != "a":
                                try:
                                    el.click(timeout=1500)
                                    page.wait_for_timeout(140)
                                    if el.is_visible():
                                        state = gaya(el)
                                        baris["setelah_klik"] = state
                                        baris["perubahan"]["setelah_klik"] = perubahan(awal, state)
                                        baris["screenshot"]["setelah_klik"] = tangkap(el, folder / f"{nama}-setelah-klik.png")
                                    else:
                                        baris["setelah_klik"] = {"catatan": "elemen menghilang setelah klik"}
                                except Exception as exc:
                                    baris["klik_error"] = str(exc)[:180]
                        catatan["elemen"].append(baris)
                    except Exception as exc:
                        catatan["elemen"].append({"nomor": i + 1, "error": str(exc)[:180]})
            except Exception as exc:
                catatan["error"] = str(exc)[:300]
            finally:
                page.close()
        browser.close()

    berkas = akar / "laporan.json"
    berkas.write_text(json.dumps(laporan, ensure_ascii=False, indent=2), encoding="utf-8")
    for url, hasil in laporan.items():
        sukses = sum(1 for el in hasil.get("elemen", []) if el.get("screenshot", {}).get("normal"))
        print(f"{url}: {sukses} elemen dipotret")
    print(f"Laporan: {berkas}")
    print("Catatan: klik hanya dilakukan pada data-uji-klik='true' dan hanya jika --klik-aman dipakai. Fokus script bersifat programatik; uji fokus keyboard dengan Tab secara manual.")


if __name__ == "__main__":
    main()
