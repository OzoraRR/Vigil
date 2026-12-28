"""Exercise the real model on synthetic records in a temporary workspace."""

import argparse
import json
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import uvicorn
from playwright.sync_api import expect, sync_playwright

from vigil.live import sample
from vigil.workbench import create_app


@contextmanager
def live_browser(*, assistant=None, record=False):
    """Serve the production build with a disposable database and browser."""
    with TemporaryDirectory() as folder, sync_playwright() as pw:
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(Path(folder) / "demo.sqlite", assistant=assistant),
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
        browser = pw.chromium.launch(slow_mo=350 if record else 0)
        viewport = {"width": 1280, "height": 900}
        options = (
            {"record_video_dir": folder, "record_video_size": viewport}
            if record
            else {}
        )
        p = browser.new_page(viewport=viewport, **options)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(5000)

        try:
            yield p, port, folder
            assert not errors, errors
        finally:
            browser.close()
            server.should_exit = True
            thread.join(5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validation",
        action="store_true",
        help="Also import the private validation split through Chromium.",
    )
    args = parser.parse_args()
    with live_browser() as (p, port, folder):

        def click(label):
            p.get_by_role("button", name=label, exact=True).click()

        p.goto(f"http://127.0.0.1:{port}")
        click("Import CSV")
        click("Use synthetic sample")
        click("Run analysis")
        expect(p.locator(".metrics strong")).to_have_text(["150", "6", "106", "38"])

        # Compare the rendered benchmark to the frozen report, never to import labels.
        reference = json.loads(Path("docs/evaluation_results.json").read_text())
        dialog = p.get_by_role("dialog", name="Model intelligence")
        click("Model intelligence")

        def check_dialog():
            for width in (320, 390, 768, 1280):
                p.set_viewport_size({"width": width, "height": 900})
                assert dialog.evaluate("d=>d.scrollWidth<=d.clientWidth+1"), width

        for split in ("Test", "Validation"):
            dialog.get_by_label("Evaluation split").select_option(split)
            results = reference[split.lower()]
            expect(dialog).to_contain_text(f"{results['flows']:,} flows")
            for i, metric in enumerate(
                ("precision", "recall", "fpr", "f1", "fp", "fn")
            ):
                values = [results[scope][metric] for scope in ("alerts", "queue")]
                expect(dialog.locator("tbody tr").nth(i).locator("td")).to_have_text(
                    [f"{value:.4%}" if i < 4 else f"{value:,}" for value in values]
                )
            check_dialog()
            click("Families")
            for family, stats in results["final_family"]["per_family"].items():
                expect(
                    dialog.locator("tbody tr")
                    .filter(has=p.get_by_role("rowheader", name=family, exact=True))
                    .locator("td")
                ).to_have_text(
                    [
                        f"{stats['support']:,}",
                        f"{stats['precision']:.2%}",
                        f"{stats['recall']:.2%}",
                    ]
                )
            check_dialog()
            click("Performance")
        click("Decision rules")
        expect(dialog.locator("h3")).to_have_count(4)
        check_dialog()
        p.keyboard.press("Escape")
        expect(dialog).not_to_be_visible()
        expect(p.locator(".metrics strong")).to_have_text(["150", "6", "106", "38"])

        def check_layout():
            for width in (320, 390, 768, 1024, 1090, 1280):
                p.set_viewport_size({"width": width, "height": 900})
                assert p.evaluate("""() =>
                    document.documentElement.scrollWidth <= innerWidth &&
                    [...document.querySelectorAll('.hour-scroll, .dashboard button, .flow-scroll')]
                    .every(el => el.scrollWidth <= el.clientWidth + 1)"""), width

        check_layout()
        for index, total in enumerate((2, 43, 60)):
            button = p.locator(".activity tbody tr").first.locator("button").nth(index)
            expect(button).to_have_text(str(total))
            button.press("Enter")
            expect(p.get_by_text(f"{total} matching flows", exact=True)).to_be_visible()
            expect(p.locator('select[aria-label="Hour"] option:checked')).to_have_text(
                "05 Jul 09:00"
            )
            click("Overview")
        p.locator(".family").first.click()
        expect(p.get_by_label("Family", exact=True)).to_have_value("DoS")
        expect(p.get_by_text("6 matching flows", exact=True)).to_be_visible()
        click("Overview")
        click("Continue investigation →")
        expect(p.get_by_text("112 matching flows", exact=True)).to_be_visible()
        click("Overview")
        for index, total in enumerate((150, 6, 106)):
            p.locator(".metrics button").nth(index).click()
            expect(p.get_by_text(f"{total} matching flows", exact=True)).to_be_visible()
            click("Overview")
        p.locator(".metrics button").nth(3).click()
        expect(p.get_by_text("38 matching flows", exact=True)).to_be_visible()
        click("Start investigation")
        expect(p.locator("textarea")).to_be_focused()
        p.locator("textarea").fill("Check host activity")
        click("Save draft")
        expect(p.get_by_text("Draft saved", exact=False)).to_be_visible()
        p.reload()
        expect(p.locator("textarea")).to_have_value("Check host activity")
        p.get_by_label("Verdict", exact=True).select_option("Inconclusive")
        click("Close review…")
        click("Confirm closure")
        expect(p.get_by_text("Dataset annotation", exact=False)).to_be_visible()
        click("Overview")
        expect(p.locator(".metrics strong")).to_have_text(["150", "6", "106", "38"])
        expect(p.locator(".dashboard-side code").first).to_have_text("112")
        expect(p.locator(".dashboard progress")).to_have_attribute("value", "1")
        expect(p.locator(".dashboard progress")).to_have_attribute("max", "113")
        click("View closed")
        expect(p.locator("textarea")).not_to_be_editable()
        click("Anomaly review")
        click("Next")
        expect(p.get_by_text("26–50 of 106")).to_be_visible()
        click("Attack alerts")
        expect(p.get_by_text("6 matching flows")).to_be_visible()
        fid = p.locator(".queue button").first.inner_text()
        p.get_by_label("Search", exact=True).fill(fid)
        expect(p.get_by_text("1 matching flows")).to_be_visible()
        p.get_by_text("Feature evidence", exact=True).click()
        expect(p.locator("details").last.locator("dt")).to_have_count(98)
        p.get_by_label("Search", exact=True).fill("")
        expect(p.get_by_text("6 matching flows")).to_be_visible()
        # Filters, scroll position and selection are independent for every queue.
        search = p.get_by_label("Search", exact=True)
        sort = p.get_by_label("Sort", exact=True)
        status = p.get_by_label("Status", exact=True)
        click("Anomaly review")
        expect(p.get_by_text("26–50 of 106")).to_be_visible()
        sort.select_option("PCA error")
        expect(p.get_by_text("1–25 of 106")).to_be_visible()
        expect(p.locator(".queue tbody tr").first).to_contain_text("Cutoff")
        queue = p.locator(".flow-scroll")
        queue.evaluate("el=>el.scrollTop=250")
        deadline = time.monotonic() + 5
        while p.evaluate("sessionStorage.getItem('scroll1Anomaly review')") != "250":
            assert time.monotonic() < deadline, "Queue position was not saved"
            time.sleep(0.05)
        click("Attack alerts")
        click("Anomaly review")
        expect(sort).to_have_value("PCA error")
        expect(queue).to_have_js_property("scrollTop", 250)
        click("All flows")
        click("Reset")
        search.fill("ip:198.51.100.8")
        expect(p.get_by_text("112 matching flows")).to_be_visible()
        assert "198.51.100.8" not in p.url
        search.fill("port:50000")
        expect(p.locator(".queue button")).to_have_text(["#1"])
        search.fill("#999999")
        expect(p.get_by_text("No flow selected")).to_be_visible()
        expect(p.locator(".queue tbody tr")).to_have_count(0)
        click("Clear filters")
        sort.select_option("Open first")
        expect(p.locator(".queue tbody tr").first).to_contain_text("Open")
        p.locator(".queue-filters summary").click()
        p.get_by_label("Reason", exact=True).select_option("PCA_ONLY")
        expect(p.get_by_text("106 matching flows")).to_be_visible()
        p.get_by_label("Protocol", exact=True).select_option("6")
        p.get_by_label("Hour", exact=True).select_option("129")
        expect(p.locator(".queue tbody tr").first).to_contain_text("TCP")
        check_layout()
        p.set_viewport_size({"width": 390, "height": 844})
        p.locator(".queue button").first.click()
        expect(p.locator(".review-panel textarea")).to_be_visible()
        p.get_by_text("Model details", exact=True).click()
        p.get_by_text("Feature evidence", exact=True).click()
        expect(p.locator(".contributions li")).to_have_count(5)
        for width in (320, 390, 768):
            p.set_viewport_size({"width": width, "height": 844})
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        click("← Back to flows")
        # Exercise the local file picker, validation and manual retention.
        click("+ Import CSV")
        picker = p.get_by_label("Local CSV", exact=True)

        def upload(name, content):
            picker.set_input_files(
                {"name": name, "mimeType": "text/csv", "buffer": content}
            )
            click("Validate CSV")

        upload("empty.csv", b"")
        expect(p.get_by_role("alert")).to_contain_text("empty")
        upload("bundle.zip", b"invalid")
        expect(p.get_by_role("alert")).to_contain_text("Extract ZIP")
        upload("bad.csv", b"Foo\nbar")
        expect(p.get_by_role("alert")).to_contain_text("Missing columns")
        check_layout()
        click("Cancel")
        expect(p.locator(".import-row")).to_have_count(1)
        click("Overview")
        expect(p.get_by_label("Active import")).to_have_value("1")
        expect(p.locator(".dashboard progress")).to_have_attribute("value", "1")
        click("+ Import CSV")
        lines = [
            row + (",Label" if i == 0 else ",PRIVATE_LABEL")
            for i, row in enumerate(sample().splitlines()[:4])
        ]
        upload("flows.csv", ("\n".join(lines) + ",extra").encode())
        expect(p.get_by_role("alert")).to_contain_text("Row 4")
        upload("flows.csv", "\n".join(lines).encode())
        expect(p.get_by_text("36 matched")).to_be_visible()
        click("Back")
        expect(p.get_by_role("button", name="Validate CSV")).to_be_disabled()
        upload("flows.csv", "\n".join(lines).encode())
        expect(p.get_by_text("36 matched")).to_be_visible()
        check_layout()
        click("Run analysis")
        expect(p.get_by_label("Active import")).to_have_value("2")
        expect(p.locator(".metrics strong").first).to_have_text("3")
        # A file label must stay outside the review until permanent closure.
        p.locator(".metrics button").first.click()
        search.fill("#2")
        expect(p.locator(".queue button")).to_have_text(["#2"])
        expect(p.locator(".flow-context")).to_contain_text("Import #2 · CSV record 3")
        expect(p.locator("body")).not_to_contain_text("PRIVATE_LABEL")
        expect(p.locator(".decision-summary")).to_contain_text("Only PCA")
        expect(p.locator(".evidence")).not_to_contain_text("Family confidence")
        p.get_by_text("Feature evidence", exact=True).click()
        expect(p.locator(".contributions li")).to_have_count(5)
        p.get_by_label("Find feature").fill("duration_s")
        expect(p.locator(".feature-info dt")).to_have_count(1)
        expect(p.locator(".feature-info dd small")).to_have_text("s")
        p.get_by_text("Feature evidence", exact=True).click()
        notes = p.locator("textarea")
        verdict = p.get_by_label("Verdict", exact=True)
        notes.fill("Unsaved local note")
        p.get_by_text("Model details", exact=True).click()
        click("Model intelligence")
        click("Decision rules")
        expect(dialog.get_by_text("Binary classifier", exact=False)).to_be_visible()
        click("Close")
        expect(notes).to_have_value("Unsaved local note")
        expect(p.locator("body")).not_to_contain_text("PRIVATE_LABEL")
        search.fill("#3")
        expect(p.locator(".queue button")).to_have_text(["#3"])
        expect(notes).to_have_value("")
        search.fill("#2")
        expect(notes).to_have_value("Unsaved local note")
        other = p.request.post(
            f"http://127.0.0.1:{port}/api/ml/2/flows/2",
            headers={"x-vigil": "local"},
            data={"revision": 0, "text": "Saved in another tab"},
        )
        assert other.ok
        click("Save draft")
        expect(p.get_by_role("alert")).to_contain_text("Saved in another tab")
        expect(notes).to_have_value("Unsaved local note")
        click("Keep my edits")
        notes.fill("Checked host context")
        verdict.select_option("Benign")
        click("Save draft")
        expect(p.get_by_text("Draft saved", exact=False)).to_be_visible()
        expect(verdict).to_have_value("Benign")
        expect(p.locator("body")).not_to_contain_text("PRIVATE_LABEL")
        click("Close review…")
        expect(p.get_by_role("dialog")).to_contain_text("Import #2 · Flow #2 · Benign")
        click("Cancel")
        expect(notes).to_be_editable()
        expect(p.locator("body")).not_to_contain_text("PRIVATE_LABEL")
        click("Close review…")
        click("Confirm closure")
        expect(p.get_by_text("Dataset annotation · PRIVATE_LABEL")).to_be_visible()
        p.reload()
        expect(notes).to_have_value("Checked host context")
        expect(notes).not_to_be_editable()
        expect(p.get_by_text("Closed · Benign")).to_be_visible()
        click("Imports")
        click("#1 · Synthetic.csv")
        click("Open overview")
        p.reload()
        expect(p.get_by_label("Active import")).to_have_value("1")
        expect(p.locator(".dashboard progress")).to_have_attribute("value", "1")
        click("Imports")
        click("#2 · flows.csv")
        check_layout()
        p.once("dialog", lambda d: d.dismiss())
        click("Delete import")
        expect(p.locator(".import-row")).to_have_count(2)
        p.once("dialog", lambda d: d.accept())
        click("Delete import")
        expect(p.locator(".import-row")).to_have_count(1)
        click("Overview")
        expect(p.get_by_label("Active import")).to_have_value("1")
        expect(p.locator(".dashboard progress")).to_have_attribute("value", "1")
        p.locator(".family").first.click()
        status.select_option("Open")
        sort.select_option("Oldest")
        expect(p.get_by_text("6 matching flows")).to_be_visible()
        p.locator(".queue button").nth(1).click()
        next_id = p.locator(".queue button").nth(2).inner_text()
        expect(p.locator(".evidence")).to_contain_text("Family confidence")
        expect(p.locator(".decision-summary")).to_contain_text("Both detectors")
        p.locator("textarea").fill("Checked synthetic alert")
        p.get_by_label("Verdict", exact=True).select_option("Inconclusive")
        click("Close review…")
        click("Confirm closure")
        expect(p.get_by_text("5 matching flows")).to_be_visible()
        expect(p.locator(".review-result")).to_contain_text("Review closed")
        expect(p.locator(".review-result button")).to_be_focused()
        expect(p.locator(".queue .current button")).to_have_text(next_id)
        expect(p.get_by_label("Family", exact=True)).to_have_value("DoS")
        expect(sort).to_have_value("Oldest")
        expect(status).to_have_value("Open")
        p.reload()
        expect(p.locator(".queue .current button")).to_have_text(next_id)
        status.select_option("Closed")
        expect(p.locator(".queue tbody tr")).to_have_count(1)
        expect(p.locator("textarea")).not_to_be_editable()
        click("Imports")
        click("#1 · Synthetic.csv")
        p.on("dialog", lambda d: d.accept())
        click("Delete import")
        expect(p.get_by_text("No imports yet.")).to_be_visible()
        if args.validation:
            from vigil.benchmark import export_validation

            path = Path(folder) / "validation.csv"
            export_validation(path)
            reference = json.loads(Path("docs/evaluation_results.json").read_text())[
                "validation"
            ]
            counts = [
                reference["alerts"]["tp"] + reference["alerts"]["fp"],
                reference["fusion"]["review_fp"] + reference["fusion"]["recovered"],
                reference["queue"]["tn"] + reference["queue"]["fn"],
            ]
            p.set_default_timeout(120000)
            click("+ Import CSV")
            picker.set_input_files(path)
            click("Validate CSV")
            expect(p.get_by_text(f"{sum(counts):,}", exact=True)).to_be_visible(
                timeout=120000
            )
            click("Run analysis")
            expect(p.locator(".metrics strong")).to_have_text(
                [f"{n:,}" for n in [sum(counts), *counts]], timeout=120000
            )
            check_layout()
            p.locator(".metrics button").first.click()
            expect(p.get_by_text("425,311 matching flows")).to_be_visible()
            sort.select_option("Open first")
            expect(p.locator(".queue tbody tr").first).to_contain_text("Open")
            click("Next")
            expect(p.get_by_text("26–50 of 425,311")).to_be_visible()
            check_layout()
            search.fill("#425311")
            expect(p.locator(".queue button")).to_have_text(["#425311"])
            click("Reset")
            p.locator(".queue-filters summary").click()
            for reason, description in [
                ("FUSION_ACCEPTED", "family rule accepted"),
                ("FUSION_SUPPRESSED", "family rule did not pass"),
            ]:
                p.get_by_label("Reason", exact=True).select_option(reason)
                expect(p.locator(".decision-summary")).to_contain_text(description)
                p.get_by_text("Model details", exact=True).click()
                expect(p.locator(".model-info")).to_contain_text("Binary fallback")
                p.get_by_text("Feature evidence", exact=True).click()
                expect(p.locator(".contributions li")).to_have_count(5)
            # Exercise persistence on validation without treating a test verdict as truth.
            click("Anomaly review")
            note = "Workflow test only. Insufficient context for attribution."
            notes = p.locator(".review-panel textarea")
            notes.fill(note)
            click("Save draft")
            expect(verdict).to_be_focused()
            p.reload()
            expect(notes).to_have_value(note)
            expect(p.get_by_text("Dataset annotation", exact=False)).to_have_count(0)
            verdict.select_option("Inconclusive")
            click("Close review…")
            click("Cancel")
            expect(notes).to_be_editable()
            click("Close review…")
            click("Confirm closure")
            expect(notes).to_be_focused()
            expect(notes).not_to_be_editable()
            p.reload()
            expect(p.get_by_text("Closed · Inconclusive", exact=True)).to_be_visible()
            click("Overview")
            expect(p.locator(".metrics strong")).to_have_text(
                [f"{n:,}" for n in [sum(counts), *counts]]
            )
            expect(p.locator(".dashboard progress")).to_have_attribute("value", "1")
            click("View closed")
            expect(notes).to_have_value(note)
            expect(notes).not_to_be_editable()
            p.locator(".ai-panel summary").click()
            click("Generate analysis")
            expect(p.locator(".ai-panel [role=status]")).to_have_text(
                "Measured facts only"
            )
            expect(p.locator(".ai-panel tbody tr")).to_have_count(4)
            click("Imports")
            click("#3 · validation.csv")
            click("Delete import")
            expect(p.get_by_text("No imports yet.")).to_be_visible()
            assert path.exists() and not list(Path(folder).rglob("*.parquet"))
            print("Validation browser parity and deletion passed", counts)
            p.set_default_timeout(5000)
        # Rendering fixture only. No large import or database mutation.
        first = 3 * 24 + 9
        last = 7 * 24 + 9
        hours = [
            {"hour": h, "decision": "UNFLAGGED", "len": 10000}
            for h in range(first, last + 1)
        ]
        total = sum(h["len"] for h in hours)
        fixture = {
            "id": 2,
            "name": "Long capture.csv",
            "rows": total,
            "closed": 0,
            "manual": 0,
            "stats": {
                "totals": {"UNFLAGGED": total},
                "families": {},
                "hours": hours,
                "start": first * 3600,
                "end": last * 3600,
            },
        }
        p.route("**/api/ml/imports", lambda route: route.fulfill(json=[fixture]))
        p.goto(f"http://127.0.0.1:{port}/")
        p.reload()
        expect(p.get_by_text("No attack alerts.")).to_be_visible()
        expect(p.get_by_text("No investigations started.")).to_be_visible()
        expect(p.locator(".activity tbody tr")).to_have_count(len(hours))
        expect(p.locator(".activity tbody tr").last).to_contain_text("07 Jul")
        check_layout()
        print("Live UI checks passed")


if __name__ == "__main__":
    main()
