"""Compile the offline guide, printable worksheet and CSV from the model catalog."""
import argparse
import csv
import json
from pathlib import Path

from catalog import catalog

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "print/H3C-guide.html"
PDF = ROOT / "output/pdf/H3C-map.pdf"


def generate():
    rows = [vars(s) for s in catalog()]
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    GUIDE.parent.mkdir(exist_ok=True)
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    GUIDE.write_text(template.replace("/*CATALOG*/", data), encoding="utf-8")
    with GUIDE.with_name("H3C-values.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Code", "Test", "Setting", "Value", "Inspect", "Symbol", "Row", "Column",
                    "Height (mm)", "Notes", "Bambu part overrides (JSON)"])
        for s in catalog():
            w.writerow([s.code, s.title, s.key, s.value, s.side, s.icon, s.row+1,
                        (1, 5, 10)[s.bank] + s.col, s.layers/5, s.note,
                        json.dumps(s.settings, sort_keys=True)])


def worksheet(browser):
    from playwright.sync_api import sync_playwright

    PDF.parent.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as p:
        chrome = p.chromium.launch(executable_path=browser)
        page = chrome.new_page()
        page.goto(GUIDE.as_uri())
        assert page.locator(".spot").count() == len(catalog())
        page.pdf(path=str(PDF), prefer_css_page_size=True, print_background=True)
        chrome.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="Also render the A4 map with Playwright")
    parser.add_argument("--browser", help="Optional Chromium executable")
    args = parser.parse_args()
    generate()
    if args.pdf:
        worksheet(args.browser)
