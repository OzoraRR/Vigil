"""Task walkthroughs against the production build and disposable local storage."""

from playwright.sync_api import expect

from scripts.live_demo import live_browser
from vigil.live import sample


def walkthrough(page, port, touch=False):
    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def reach(target):
        expect(target).to_be_visible()
        for tabs in range(40):
            if target.evaluate("el => el === document.activeElement"):
                return tabs
            page.keyboard.press("Tab")
        raise AssertionError(f"Unreachable by Tab: {target}")

    def activate(target):
        if touch:
            target.tap()
        else:
            reach(target)
            page.keyboard.press("Enter")

    def upload(name, payload):
        with page.expect_file_chooser() as chooser:
            activate(button(name))
        chooser.value.set_files(
            {"name": "sample.csv", "mimeType": "text/csv", "buffer": payload}
        )
        activate(button("Validate CSV"))

    page.goto(f"http://127.0.0.1:{port}")
    activate(button("Import CSV"))
    upload("Choose local CSV", b"Foo\nbar")
    expect(page.get_by_role("alert")).to_contain_text("Missing columns")
    upload("Change CSV", sample().encode())
    activate(button("Run analysis"))
    expect(page.locator(".metrics strong")).to_have_text(["150", "6", "106", "38"])
    activate(page.locator(".metrics button").nth(2))
    row = page.locator(".queue button").first
    expect(row).to_be_visible()
    fid = row.inner_text()
    activate(row)
    panel = page.locator(".review-panel")
    expect(panel).to_be_focused()
    expect(panel.locator("h2").first).to_contain_text(fid)
    notes = panel.locator("textarea")
    verdict = page.get_by_label("Verdict", exact=True)
    if not touch:
        tabs = reach(notes)
        print(f"First anomaly to notes after Enter: {tabs} Tabs")
        assert tabs <= 5
        page.keyboard.type("   ")
        reach(verdict)
        page.keyboard.press("ArrowDown")
        expect(page.locator("#review-status")).to_contain_text("Notes required")
        expect(button("Save draft")).to_be_disabled()
        expect(button("Close review…")).to_have_count(0)
        page.keyboard.press("Home")
        page.keyboard.press("Shift+Tab")
        expect(notes).to_be_focused()
        page.keyboard.press("Control+a")
    note = "Synthetic PCA alert. Check related flows."
    if touch:
        notes.tap()
        notes.fill(note)
    else:
        page.keyboard.type(note)
    activate(button("Save draft"))
    expect(verdict).to_be_focused()
    expect(notes).to_have_value(note)
    if touch:
        verdict.select_option("Suspicious")
    else:
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
    expect(verdict).to_have_value("Suspicious")
    close = button("Close review…")
    activate(close)
    expect(page.get_by_role("dialog")).to_contain_text(note)
    if touch:
        activate(button("Cancel"))
    else:
        page.keyboard.press("Escape")
        expect(close).to_be_focused()
    expect(notes).to_be_editable()
    expect(page.get_by_text("Dataset annotation", exact=False)).to_have_count(0)
    activate(close)
    activate(button("Confirm closure"))
    expect(notes).to_be_focused()
    expect(notes).not_to_be_editable()
    page.reload()
    expect(panel.locator("h2").first).to_contain_text(fid)
    expect(panel).to_contain_text("Closed · Suspicious")
    expect(notes).to_have_value(note)
    expect(notes).not_to_be_editable()
    expect(panel).to_contain_text("Dataset annotation")
    if touch:
        activate(button("← Back to flows"))
        expect(row).to_be_focused()
        expect(row).to_have_attribute("aria-pressed", "true")
    print("Touch emulation passed" if touch else "Keyboard passed")


if __name__ == "__main__":
    for touch in (False, True):
        with live_browser() as (desktop, port, _):
            page = desktop
            if touch:
                page = desktop.context.browser.new_page(
                    viewport={"width": 390, "height": 844},
                    is_mobile=True,
                    has_touch=True,
                )
                page.set_default_timeout(5000)
            errors = []
            page.on("pageerror", errors.append)
            walkthrough(page, port, touch)
            assert not errors, errors
