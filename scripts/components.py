"""Run against the isolated Vite component study on localhost."""

from playwright.sync_api import expect, sync_playwright


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(3000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:5193/components.html")

        def click(name):
            page.get_by_role("button", name=name, exact=True).click()

        expect(page.locator("h1")).to_have_text("Investigations")
        notes = page.get_by_label("Investigation notes")
        notes.fill("Compare this destination with previous activity.")
        click("Save draft")
        click("#1046")
        expect(notes).to_have_value("")
        click("#1047")
        expect(notes).to_have_value("Compare this destination with previous activity.")
        page.get_by_label("Review status").select_option("Closed")
        expect(page.locator("textarea")).to_have_count(0)
        click("Clear filters")
        click("Anomaly review")
        expect(page.locator(".split")).not_to_contain_text("Predicted family")
        click("All flows")
        page.get_by_label("Review status").select_option("Unreviewed")
        click("Start investigation")
        expect(page.locator("h2")).to_have_text("Flow #1043")
        notes.fill("Manual review")
        page.get_by_label("Verdict").select_option("Benign")
        click("Close review…")
        click("Cancel")
        expect(notes).to_be_editable()
        click("Close review…")
        click("Confirm closure")
        expect(notes).not_to_be_editable()
        page.reload()
        expect(page.locator("h1")).to_be_visible()
        for width in [320, 360, 390, 430, 768, 1024, 1088, 1090, 1280, 1440, 1920]:
            page.set_viewport_size({"width": width, "height": 900})
            for size in (100, 150, 200):
                page.evaluate("n=>document.documentElement.style.fontSize=n+'%'", size)
                for choice in (
                    "Investigation",
                    "All flows",
                    "Anomaly review",
                    "Attack alerts",
                    "Controls",
                    "States",
                ):
                    click(choice)
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    ), (width, size, choice)
                    assert page.evaluate(
                        """()=>[...document.querySelectorAll('.row,.split,tr')].every(e=>[...e.children].every((a,i)=>[...e.children].slice(i+1).every(b=>{const r=a.getBoundingClientRect(),s=b.getBoundingClientRect();return Math.min(r.right,s.right)-Math.max(r.left,s.left)<1||Math.min(r.bottom,s.bottom)-Math.max(r.top,s.top)<1})))"""
                    ), (width, size, choice)
        assert not errors, errors
        browser.close()
        print("Component checks passed")


if __name__ == "__main__":
    check()
