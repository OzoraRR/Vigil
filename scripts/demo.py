"""Exercise the built UI with disposable, synthetic data only."""

import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import uvicorn
from playwright.sync_api import expect, sync_playwright

from vigil.workbench import create_app


def main():
    with TemporaryDirectory() as td, sync_playwright() as pw:
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(Path(td) / "demo.db"),
                host="127.0.0.1",
                port=0,
                log_level="error",
            )
        )
        thread = Thread(target=server.run, daemon=True)
        thread.start()
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        port = server.servers[0].sockets[0].getsockname()[1]
        browser = pw.chromium.launch(executable_path=os.getenv("VIGIL_BROWSER"))
        capture = os.getenv("VIGIL_CAPTURE")
        opts = (
            {
                "record_video_dir": td,
                "record_video_size": {"width": 1440, "height": 950},
            }
            if capture
            else {}
        )
        page = browser.new_page(viewport={"width": 1440, "height": 950}, **opts)
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def click(name):
            if capture:
                page.wait_for_timeout(650)
            page.get_by_role("button", name=name, exact=True).click()

        page.goto(f"http://127.0.0.1:{port}/")
        page.get_by_role("link", name="Try the sample without the ML bundle").click()
        expect(page).to_have_url(f"http://127.0.0.1:{port}/legacy.html")
        click("Explore sample")
        click("Preview mapping")
        click("Run investigation")
        expect(page.locator(".list button")).to_have_count(5)
        expect(page.get_by_text("Locked until", exact=False)).to_be_visible()
        click("Open")
        page.locator(".list button").nth(1).click()
        expect(page.locator(".selected")).to_have_count(1)
        expect(page.get_by_role("button", name="Open", exact=True)).to_have_attribute(
            "aria-pressed", "true"
        )
        if capture:
            page.screenshot(path="docs/workbench.png")
        page.get_by_label("Investigation notes").fill(
            "Packet counts exceed the reference range. Confirm the host role before escalation."
        )
        page.get_by_role("combobox", name="Verdict").select_option("Inconclusive")
        click("Save review")
        expect(page.get_by_text("Dataset annotation", exact=False)).to_be_visible()
        click("Closed")
        click("Simulation")
        expect(page.get_by_text("hypothesis", exact=True)).to_be_visible()
        if capture:
            page.wait_for_timeout(1500)
        page.reload()
        click("Closed")
        expect(page.locator(".list button")).to_have_count(1)
        page.locator(".list button").first.click()
        expect(page.get_by_text("Closed · Inconclusive", exact=False)).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        page.close()
        if capture:
            page.video.save_as("docs/demo.webm")
        browser.close()
        server.should_exit = True
        thread.join(5)
        print("Browser walkthrough passed")


if __name__ == "__main__":
    main()
