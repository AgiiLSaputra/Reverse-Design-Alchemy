"""Potret satu atau banyak halaman (desktop dan ponsel) beserta tiap section."""
import argparse, json
from playwright.sync_api import sync_playwright
from umum import KELUARAN, nama_halaman

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("url", nargs="+", help="mis. http://localhost:5173 http://localhost:5173/halaman-2")
p.add_argument("--section", default="[data-section]", help="selector CSS tiap section")
p.add_argument("--desktop", type=int, default=1440)
p.add_argument("--ponsel", type=int, default=390)
a = p.parse_args()

# gulir sampai bawah dan tunggu gambar, supaya foto lazy tidak kosong di potret penuh
MUAT = """async () => {
  const jeda = (ms) => new Promise(selesai => setTimeout(selesai, ms));
  for (const g of document.images) g.loading = 'eager';
  for (let y = 0; y < Math.min(document.documentElement.scrollHeight, 60000); y += innerHeight) {
    scrollTo({top: y, behavior: 'instant'});
    await jeda(60);
  }
  await Promise.race([Promise.all([...document.images].map(g => g.decode().catch(() => {}))), jeda(5000)]);
  scrollTo({top: 0, behavior: 'instant'});
  await jeda(200);
}"""

laporan = {}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for url, halaman in nama_halaman(a.url):
        folder = KELUARAN / "potret" / halaman
        folder.mkdir(parents=True, exist_ok=True)
        hasil = laporan[halaman] = {"url": url}
        for mode, lebar in (("desktop", a.desktop), ("ponsel", a.ponsel)):
            hal = br.new_page(viewport={"width": lebar, "height": 900}, reduced_motion="reduce")
            jawab = hal.goto(url, wait_until="load")
            if jawab and jawab.status >= 400:
                hasil[mode] = {"error": f"HTTP {jawab.status}"}
                hal.close()
                continue
            try:
                hal.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                pass
            hal.evaluate("document.fonts.ready")
            hal.evaluate(MUAT)
            hal.screenshot(path=str(folder / f"{mode}-penuh.png"), full_page=True)
            dok = hal.evaluate("({lihat: document.documentElement.clientWidth,"
                               " isi: document.documentElement.scrollWidth})")
            data = {"geser_samping": dok["isi"] > dok["lihat"] + 1, "section": []}
            for i, el in enumerate(hal.query_selector_all(a.section)):
                if not el.is_visible():
                    continue
                nama = el.get_attribute("data-section") or f"section{i + 1}"
                aman = "".join(c if c.isalnum() or c in "-_" else "-" for c in nama)
                el.scroll_into_view_if_needed()
                k = el.bounding_box()
                kiri, kanan = round(k["x"]), round(dok["lihat"] - k["x"] - k["width"])
                el.screenshot(path=str(folder / f"{mode}-{aman}.png"))
                data["section"].append({
                    "nama": nama, "jarak_kiri_px": kiri, "jarak_kanan_px": kanan,
                    "bentuk": "selebar halaman" if max(abs(kiri), abs(kanan)) <= 1 else "berjarak (card)",
                    "sudut": el.evaluate("e => getComputedStyle(e).borderRadius")})
            if not data["section"]:
                data["peringatan"] = f"tidak ada elemen yang cocok dengan '{a.section}'"
            hasil[mode] = data
            hal.close()
    br.close()
print(json.dumps(laporan, indent=2))
