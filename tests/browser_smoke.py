"""Exercise the Pages assets and the extracted ZIP in Chromium."""
import csv
import tempfile
from pathlib import Path
from random import Random
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]


def run():
    with sync_playwright() as engine, tempfile.TemporaryDirectory() as temp:
        with ZipFile(root / "ECGbeats.zip") as archive:
            dashboard = Path(archive.extract("dashboard.html", temp))
        browser = engine.chromium.launch()
        # Simulate a project page at a non-root URL, with no external requests.
        hosted = browser.new_page()
        base = "https://example.invalid/ecg-heartbeat-analysis/"
        assets = {"index.html", "explorer.css", "engine.js", "explorer.js"}

        def serve(route):
            name = route.request.url.removeprefix(base) or "index.html"
            if name in assets:
                route.fulfill(path=root / "docs" / name)
            else:
                route.abort()

        hosted.route("**/*", serve)
        hosted.goto(base)
        expect(hosted.locator("#count")).to_have_text("24")
        expect(hosted.locator("#startup")).to_be_hidden()
        hosted.close()

        preview = browser.new_page(java_script_enabled=False, offline=True)
        preview.goto(dashboard.as_uri())
        expect(preview.locator("#startup")).to_be_visible()
        expect(preview.locator("#app")).to_be_hidden()
        preview.close()

        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(dashboard.as_uri())
        expect(page.locator("#startup")).to_be_hidden()
        expect(page.locator("#count")).to_have_text("24")
        page.locator("#play").click()
        expect(page.locator("#playhead")).to_have_count(1, timeout=4000)
        page.locator("#play").click()
        expect(page.locator("#playhead")).to_have_count(0)
        page.locator("#trend circle").nth(4).click()
        expect(page.locator("#selection")).to_have_text("Peak 6 of 24")
        expect(page.locator("#rates .rate")).to_have_count(4)
        expect(page.locator("#rateText")).to_contain_text("beats per minute")
        page.locator("#rateWindow").select_option("10")
        expect(page.locator("#rates .rate")).to_have_count(2)
        page.locator("#zoom").select_option("20")
        page.locator("#trace circle").nth(1).click()
        expect(page.locator("#selection")).to_have_text("Peak 2 of 24")
        page.locator("#next").click()
        page.locator("#zoom").select_option("2")
        page.locator("#next").click()
        expect(page.locator("#selection")).to_have_text("Peak 4 of 24")
        page.locator("#rate").select_option("60")
        expect(page.locator("#selection")).to_have_text("Peak 4 of 24")
        page.locator("input[value=parabola]").check()
        with page.expect_download() as download:
            page.locator("#export").click()
        path = Path(temp) / "beats.csv"
        download.value.save_as(path)
        with path.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 24 and rows[0]["rr_ms"] == ""
        assert rows[3]["time_s"] + " s" == page.locator("#parabola").inner_text()

        with page.expect_download() as signal_download:
            page.locator("#example").click()
        sample = Path(temp) / "sample.csv"
        signal_download.value.save_as(sample)
        page.locator("#open").click()
        page.locator("#file").set_input_files(sample)
        page.locator("#fs").fill("60")
        page.locator("#submit").click()
        expect(page.locator("#source")).to_have_text("sample.csv")
        expect(page.locator("#count")).to_have_text("24")
        expect(page.locator("#quality")).to_be_hidden()
        expect(page.locator("#trace .unreliable")).to_have_count(0)
        random = Random(0)
        page.locator("#open").click()
        page.locator("#file").set_input_files({
            "name": "noise.csv", "mimeType": "text/csv",
            "buffer": "\n".join(["ecg", *(f"{random.gauss(0, 1):.6f}" for _ in range(3600))]).encode(),
        })
        page.locator("#fs").fill("360")
        page.locator("#submit").click()
        expect(page.locator("#quality")).to_contain_text("No reliable heartbeat found")
        expect(page.locator("#trace .unreliable")).to_have_count(1)
        expect(page.locator("#rateText")).to_contain_text("Too few reliable beats")
        expect(page.locator("#rates")).to_be_hidden()
        page.locator("#open").click()
        page.locator("#file").set_input_files({
            "name": "flat.csv", "mimeType": "text/csv",
            "buffer": b"time,ecg\n0,0\n1,0\n2,0\n",
        })
        page.locator("#fs").fill("360")
        page.locator("#submit").click()
        expect(page.locator("#count")).to_have_text("0")
        expect(page.locator("#quality")).to_be_hidden()
        expect(page.locator("#closeup")).to_be_hidden()
        expect(page.locator("#export")).to_be_disabled()
        # A watch-style export states its rate and has no column names.
        signal = [max(0, 1 - abs(i % 400 - 200) / 12) for i in range(512 * 10)]
        details = "Name,Example\nDevice,\"Watch0,1\"\nSample Rate,512 hertz\n\nLead,Lead I\nUnit,µV\n\n"
        page.locator("#open").click()
        page.locator("#file").set_input_files({
            "name": "watch.csv", "mimeType": "text/csv",
            "buffer": (details + "\n".join(map(str, signal))).encode(),
        })
        expect(page.locator("#fs")).to_have_value("512")
        expect(page.locator("#rateNote")).to_be_visible()
        # The rate must not carry over to a file that does not state one.
        page.locator("#file").set_input_files({
            "name": "comma.csv", "mimeType": "text/csv",
            "buffer": ("zeit;ekg\n" + "\n".join(f"{i};{v:.4f}".replace(".", ",") for i, v in enumerate(signal))).encode(),
        })
        expect(page.locator("#column option")).to_have_text(["zeit", "ekg"])
        expect(page.locator("#fs")).to_have_value("")
        expect(page.locator("#rateNote")).to_be_hidden()
        page.locator("#column").select_option("ekg")
        page.locator("#fs").fill("512")
        page.locator("#submit").click()
        expect(page.locator("#source")).to_have_text("comma.csv")
        expect(page.locator("#count")).to_have_text("13")
        page.locator("#reset").click()
        expect(page.locator("#count")).to_have_text("24")
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator("#prev").click()
        expect(page.locator("#selection")).to_have_text("Peak 2 of 24")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    run()
