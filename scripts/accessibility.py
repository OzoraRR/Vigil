"""Check the built local workbench with synthetic flows and optional local axe-core."""

import os

from playwright.sync_api import expect

from scripts.live_demo import live_browser

SIZES = [
    (320, 640),
    (390, 844),
    (768, 1024),
    (844, 390),
    (1088, 768),
    (1090, 768),
    (1440, 900),
    (1920, 1080),
]


def main():
    with live_browser() as (p, port, _):
        axe = os.getenv("VIGIL_AXE")
        p.goto(f"http://127.0.0.1:{port}/")
        if axe:
            p.add_script_tag(path=axe)
        errors = []
        checks = 0

        def click(label):
            p.get_by_role("button", name=label, exact=True).click()

        def inspect(name, *, mobile=False):
            nonlocal checks
            for width, height in SIZES:
                if mobile and width > 1088:
                    continue
                p.set_viewport_size({"width": width, "height": height})
                for percent in (100, 150, 200):
                    checks += 1
                    bad = p.evaluate(
                        """size=>{
                    document.documentElement.style.fontSize=size+"%";
                    const nodes=[document.documentElement,...document.querySelectorAll(
                      'dialog[open],.flow-scroll,.hour-scroll,.metrics button,.wizard,.review-panel,main, .queue, .feature-info dl')];
                    return nodes.filter(e=>e.clientWidth && e.scrollWidth>e.clientWidth+2)
                        .map(e=>e.tagName+"."+e.className)
                    }""",
                        percent,
                    )
                    if bad:
                        errors.append((name, width, percent, bad))
            p.evaluate("document.documentElement.style.fontSize=''")
            p.set_viewport_size({"width": 390 if mobile else 1280, "height": 900})
            if axe:
                violations = p.evaluate(
                    """async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes.slice(0,3).map(n=>n.target)])"""
                )
                if violations:
                    errors.append((name, "axe", violations))
            print(
                name,
                checks,
                errors[-1:] if errors and errors[-1][0] == name else "ok",
                flush=True,
            )

        expect(p.get_by_text("No network flows imported")).to_be_visible()
        p.keyboard.press("Tab")
        expect(p.get_by_role("link", name="Skip to content")).to_be_focused()
        p.keyboard.press("Enter")
        expect(p.locator("main")).to_be_focused()
        inspect("empty")
        click("Import CSV")
        expect(p).to_have_title("Vigil · Import CSV")
        expect(p.locator("h1")).to_be_focused()
        p.locator(".wizard summary").click()
        inspect("upload")
        p.get_by_label("Local CSV", exact=True).set_input_files(
            {
                "name": "long-" + "a" * 150 + ".csv",
                "mimeType": "text/csv",
                "buffer": b"Bad header\n0",
            }
        )
        click("Validate CSV")
        expect(p.get_by_role("alert")).to_be_focused()
        inspect("validation error")
        click("Use synthetic sample")
        expect(p.get_by_text("36 matched")).to_be_visible()
        expect(p.locator(".wizard h2")).to_be_focused()
        inspect("preflight")
        click("Run analysis")
        expect(p.locator(".metrics strong").first).to_have_text("150")
        inspect("overview")
        click("Model intelligence")
        inspect("performance")
        click("Families")
        inspect("families")
        click("Decision rules")
        inspect("rules")
        p.keyboard.press("Escape")
        expect(p.locator(".model-trigger")).to_be_focused()
        click("Imports")
        click("#1 · Synthetic.csv")
        inspect("catalog")
        click("Open investigations")
        expect(p.locator("textarea")).to_be_visible()
        p.locator(".queue-filters summary").click()
        inspect("queue")
        search = p.get_by_label("Search", exact=True)
        search.fill("#999999")
        expect(p.get_by_text("No flow selected")).to_be_visible()
        inspect("empty search")
        click("Clear filters")
        expect(search).to_be_focused()
        buttons = p.locator(".queue button")
        buttons.first.press("ArrowDown")
        expect(buttons.nth(1)).to_be_focused()
        expect(buttons.nth(1)).to_have_attribute("aria-pressed", "true")
        p.locator(".skip-review").press("Enter")
        expect(p.locator(".review-panel")).to_be_focused()
        p.keyboard.press("ArrowDown")
        expect(buttons.nth(1)).to_have_attribute("aria-pressed", "true")
        expect(p.locator("textarea")).to_be_visible()
        p.get_by_text("Model details", exact=True).click()
        p.get_by_text("Feature evidence", exact=True).click()
        inspect("evidence")
        p.locator(".feature-info dl").press("End")
        p.wait_for_function("document.querySelector('.feature-info dl').scrollTop>0")
        expect(buttons.nth(1)).to_have_attribute("aria-pressed", "true")
        p.locator("textarea").fill("Checking a long note. " + "X" * 200)
        p.get_by_label("Verdict", exact=True).select_option("Suspicious")
        click("Close review…")
        inspect("confirmation")
        p.keyboard.press("Escape")
        expect(p.get_by_role("button", name="Close review…")).to_be_focused()
        p.set_viewport_size({"width": 390, "height": 844})
        p.locator(".queue button").first.press("Enter")
        expect(p.locator(".back")).to_be_visible()
        expect(p.locator(".review-panel")).to_be_focused()
        inspect("phone detail", mobile=True)
        click("← Back to flows")
        expect(buttons.first).to_be_focused()
        buttons.nth(1).press("Enter")
        expect(p.locator(".back")).to_be_visible()
        p.go_back()
        expect(buttons.nth(1)).to_be_focused()
        p.emulate_media(forced_colors="active")
        inspect("forced colors")
        p.emulate_media(forced_colors="none")
        click("Close review…")
        click("Confirm closure")
        expect(p.locator("textarea")).not_to_be_editable()
        expect(p.get_by_text("Dataset annotation", exact=False)).to_be_visible()
        inspect("closed")
        p.goto(f"http://127.0.0.1:{port}/legacy.html")
        if axe:
            p.add_script_tag(path=axe)
        click("Explore sample")
        expect(p.get_by_role("dialog")).to_be_visible()
        inspect("legacy import")
        click("Preview mapping")
        click("Run investigation")
        expect(p.locator(".list button")).to_have_count(5)
        inspect("legacy review")
        assert not errors, errors
        print(
            f"{checks} layout checks passed. axe-core {'enabled' if axe else 'skipped'}."
        )


if __name__ == "__main__":
    main()
