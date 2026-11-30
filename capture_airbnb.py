import os
import sys
import time
from pathlib import Path

sys.path.insert(0, r"E:\PythonPackages")
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = r"E:\PlaywrightBrowsers"

from playwright.sync_api import sync_playwright

OUTPUT = Path(r"E:\Airbnb_Dashboard_Images")
OUTPUT.mkdir(parents=True, exist_ok=True)

pages = [
    "Executive Overview",
    "Country Analysis",
    "Ratings & Bedrooms",
    "Amenities Analysis",
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(
        viewport={"width": 1600, "height": 1000},
        device_scale_factor=1
    )

    page.goto("http://localhost:8501", wait_until="domcontentloaded")
    page.wait_for_timeout(5000)

    for i, name in enumerate(pages, 1):
        try:
            option = page.get_by_text(name, exact=True).first
            option.click(timeout=5000)
            page.wait_for_timeout(4000)

            filename = OUTPUT / f"{i}_{name.replace(' ', '_')}.png"
            page.screenshot(path=str(filename), full_page=True)
            print(f"Saved: {filename}")
        except Exception as e:
            print(f"Could not capture {name}: {e}")

    browser.close()

print(f"\nFinished. Images folder: {OUTPUT}")
