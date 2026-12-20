"""End-to-end checks for the standalone file. Requires Playwright and Chromium."""
import csv
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

dashboard = Path(__file__).resolve().parents[1] / "dashboard.html"


def run():
    with sync_playwright() as engine, tempfile.TemporaryDirectory() as temp:
        browser = engine.chromium.launch()
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(dashboard.as_uri())
        expect(page.locator("#count")).to_have_text("24")
        page.locator("#zoom").select_option("2")
        page.locator("#next").click()
        expect(page.locator("#selection")).to_have_text("Peak 4 of 24")
        page.locator("#rate").select_option("60")
        page.locator("input[value=parabola]").check()
        with page.expect_download() as download:
            page.locator("#export").click()
        path = Path(temp) / "beats.csv"
        download.value.save_as(path)
        with path.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 24 and rows[0]["rr_ms"] == ""
        assert rows[2]["time_s"] + " s" == page.locator("#parabola").inner_text()

        page.locator("#open").click()
        page.locator("#file").set_input_files({
            "name": "flat.csv", "mimeType": "text/csv",
            "buffer": b"time,ecg\n0,0\n1,0\n2,0\n",
        })
        page.locator("#fs").fill("360")
        page.locator("#submit").click()
        expect(page.locator("#count")).to_have_text("0")
        expect(page.locator("#closeup")).to_be_hidden()
        expect(page.locator("#export")).to_be_disabled()
        page.locator("#reset").click()
        expect(page.locator("#count")).to_have_text("24")
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    run()
