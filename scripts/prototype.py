"""Exercise the isolated prototype with synthetic inputs only."""

import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from vigil.pipeline import COLUMNS


def check():
    assert list(COLUMNS.values()) == json.loads(Path("web/columns.json").read_text())
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        p = b.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(3000)

        def click(label):
            p.get_by_role("button", name=label, exact=True).click()

        p.goto(
            Path("artifacts/Vigil-Prototype.html").resolve().as_uri()
            if os.getenv("VIGIL_STANDALONE")
            else "http://127.0.0.1:5193/prototype.html"
        )
        expect(p.locator(".metrics strong")).to_have_text(["240", "67", "21", "152"])
        p.locator(".metrics button").nth(3).click()
        expect(p.get_by_text("152 matching flows")).to_be_visible()
        click("Next")
        p.locator(".queue button").nth(2).click()
        ident = p.locator("h2").inner_text()
        click("Start investigation")
        expect(p.locator("h2")).to_have_text(ident)
        notes = p.locator("textarea")
        notes.fill("Review sample")
        click("Save draft")
        click("Overview")
        click("Investigations")
        p.reload()
        expect(notes).to_have_value("Review sample")
        p.get_by_label("Verdict", exact=True).select_option("Benign")
        click("Close review…")
        click("Cancel")
        click("Close review…")
        click("Confirm closure")
        click("Overview")
        click("View closed")
        expect(notes).to_have_value("Review sample")
        expect(notes).not_to_be_editable()
        click("Request assistance")
        expect(p.get_by_text("Local AI is offline", exact=False)).to_be_visible()
        click("Anomaly review")
        expect(p.locator(".split")).not_to_contain_text("Predicted ")
        p.get_by_label("Search", exact=True).fill("zzzzz")
        expect(notes).to_have_count(0)
        click("Clear filters")
        click("+ Import CSV")
        click("Try invalid sample")
        click("Record failed import")
        expect(p.get_by_role("alert")).to_be_visible()
        click("+ Import CSV")
        click("Use synthetic sample")
        click("Review import")
        click("Run simulation")
        expect(p.locator(".metrics strong").first).to_have_text("180")
        click("View closed")
        expect(notes).to_have_count(0)
        click("+ Import CSV")
        fields = dict.fromkeys(COLUMNS.values(), "1")
        fields["Source IP"] = "192.0.2.1"
        fields["Destination IP"] = "198.51.100.1"
        fields["Timestamp"] = "03/07/2017 09:10"
        csv = ",".join(fields) + "\n" + ",".join(fields.values())
        p.locator("input[type=file]").set_input_files(
            {"name": "Local.csv", "mimeType": "text/csv", "buffer": csv.encode()}
        )
        click("Review import")
        click("Run simulation")
        expect(p.locator(".metrics strong").first).to_have_text("1")
        click("Imports")
        click("+ Local.csv")
        p.on("dialog", lambda d: d.accept())
        click("Delete preview import")
        click("Overview")
        p.set_viewport_size({"width": 390, "height": 844})
        click("Investigations")
        click("All flows")
        p.get_by_label("Status", exact=True).select_option("All")
        click("Next")
        p.locator(".queue button").nth(2).click()
        click("← Back to flows")
        expect(p.get_by_text("11–20 of 180")).to_be_visible()
        for width in [320, 390, 768, 1024, 1280, 1440]:
            p.set_viewport_size({"width": width, "height": 844})
            for s in [100, 150, 200]:
                p.evaluate("s=>document.documentElement.style.fontSize=s+'%'", s)
                for name in ["Overview", "Investigations", "Imports", "+ Import CSV"]:
                    click(name)
                    assert p.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    ), (width, s, name)
        assert not errors, errors
        print("Prototype walkthrough passed")
        b.close()


if __name__ == "__main__":
    check()
