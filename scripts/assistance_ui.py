"""Exercise AI disclosure using a disposable synthetic import. Optional real Ollama run."""

import argparse
import json
import os
from pathlib import Path
from threading import Event

from playwright.sync_api import expect

from scripts.assisted_workbench import local_assistant
from scripts.live_demo import live_browser


def close_sample(p, port, *, walkthrough=False):
    def pause():
        if walkthrough:
            p.wait_for_timeout(1700)

    def click(title):
        p.get_by_role("button", name=title, exact=True).click()

    p.goto(f"http://127.0.0.1:{port}")
    pause()
    click("Import CSV")
    click("Use synthetic sample")
    pause()
    click("Run analysis")
    pause()
    p.locator(".metrics button").nth(2).click()
    expect(p.locator(".queue button").first).to_have_text("#150")
    expect(p.locator(".ai-panel")).to_have_count(0)
    pause()
    p.locator("textarea").fill("Check application transfer logs.")
    click("Save draft")
    expect(p.get_by_label("Verdict", exact=True)).to_be_focused()
    expect(p.locator(".ai-panel")).to_have_count(0)
    p.get_by_label("Verdict", exact=True).select_option("Inconclusive")
    click("Close review…")
    pause()
    click("Confirm closure")
    expect(p.locator("textarea")).to_be_focused()
    expect(p.locator(".ai-panel summary")).to_be_visible()
    p.keyboard.press("Tab")
    expect(p.locator(".ai-panel summary")).to_be_focused()
    p.keyboard.press("Enter")
    p.keyboard.press("Tab")
    expect(p.get_by_role("button", name="Generate analysis")).to_be_focused()


def inspect(p, name):
    panel = p.locator(".ai-panel")
    for width in (1280, 1090, 1088, 768, 390, 320):
        p.set_viewport_size({"width": width, "height": 844})
        if width == 1088 and not panel.is_visible():
            p.locator(".queue .current button").click()
        expect(panel).to_be_visible()
        for percent in (100, 150, 200):
            assert p.evaluate(
                """size=>{
                document.documentElement.style.fontSize=size+"%";
                const caption=document.querySelector(".ai-panel caption");
                if (caption && caption.offsetHeight > parseFloat(getComputedStyle(caption).lineHeight)*2.1) return false;
                const nodes=[document.documentElement,...document.querySelectorAll('.ai-panel, .ai-panel *')];
                return nodes.every(el=>el.clientWidth===0 || el.scrollWidth<=el.clientWidth+1)
            }""",
                percent,
            ), (width, percent)
        p.evaluate("document.documentElement.style.fontSize=''")
        if os.getenv("VIGIL_CAPTURE") and width in (1280, 390):
            path = Path(os.environ["VIGIL_CAPTURE"]) / f"{name}-{width}.png"
            p.locator(".review-panel").screenshot(path=path)
        if width in (1280, 390) and os.getenv("VIGIL_AXE"):
            issues = p.evaluate(
                """async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])"""
            )
            assert not issues, issues
    p.set_viewport_size({"width": 1280, "height": 900})


def regression():
    release = Event()
    calls = []

    def assistant(text, schema):
        calls.append(text)
        assert release.wait(10)
        return json.dumps(
            {
                "source": "packets.observed",
                "value": 2005,
                "unit": "packets",
                "hypothesis": "transfer",
                "check": "transfer_logs",
            }
        )

    with live_browser(assistant=assistant) as (p, port, _):
        if os.getenv("VIGIL_AXE"):
            p.add_init_script(path=os.environ["VIGIL_AXE"])
        close_sample(p, port)
        assert not calls
        panel = p.locator(".ai-panel")
        status = panel.get_by_role("status")
        p.keyboard.press("Enter")
        expect(status).to_have_text("Running locally…")
        p.keyboard.press("Enter")
        release.set()
        expect(status).to_have_text("Local AI · Validated selection")
        assert len(calls) == 1
        expect(panel.get_by_text("Hypothesis")).to_be_in_viewport()
        expect(panel).to_contain_text("2,005 packets")
        expect(panel).to_contain_text("41 packets")
        expect(panel.get_by_role("button")).to_be_focused()
        panel.locator("summary").click()
        expect(status).not_to_be_visible()
        panel.locator("summary").click()
        expect(status).to_be_visible()
        assert len(calls) == 1
        inspect(p, "validated")
        url = "**/flows/*/advice"

        def override(partial=False, **changes):
            p.unroute(url)

            def handle(route):
                result = route.fetch().json()
                if partial:
                    for window in ("w300", "w900"):
                        result["evidence"][window]["partial"] = True
                    result["missing"] = (
                        "Incomplete history: w300, w900. Transfer context is unavailable."
                    )
                route.fulfill(json=result | changes)

            p.route(url, handle)

        def run():
            panel.get_by_role("button").click()

        override(partial=True)
        run()
        expect(panel).to_contain_text("Incomplete history · 5 min, 15 min")
        expect(panel).not_to_contain_text("w300")
        for reason in ("busy", "runtime", "semantic", "offline"):
            override(mode="backend_only", reasons=[reason])
            run()
            expect(status).to_have_text("Measured facts only")
            expect(panel.get_by_text("Hypothesis")).to_have_count(0)
            expect(panel.locator("tbody tr")).to_have_count(4)
            expect(panel).to_contain_text(
                {
                    "busy": "busy",
                    "runtime": "complete response",
                    "semantic": "pass validation",
                    "offline": "offline",
                }[reason]
            )
        inspect(p, "facts")
        for change in (
            {"flow": 149},
            {"revision": 77},
            {"batch": 4},
            {"sources": ["unknown"]},
            {"sources": ["w60.src.other"]},
        ):
            override(**change)
            run()
            expect(panel.get_by_role("alert")).to_be_visible()
            expect(panel.locator(".ai-findings")).to_have_count(0)
        p.unroute(url)
        p.route(url, lambda route: route.abort())
        run()
        expect(panel.get_by_role("alert")).to_contain_text("unavailable")
        p.unroute(url)
        run()
        expect(status).to_contain_text("Validated")
        release.clear()
        run()
        expect(status).to_have_text("Running locally…")
        p.locator(".queue button").nth(1).click()
        expect(panel).to_have_count(0)
        release.set()
        p.locator(".queue button").first.click()
        expect(panel.locator("summary")).to_be_visible()
        expect(panel.locator(".ai-findings")).to_have_count(0)
        expect(p.locator("textarea")).to_have_value("Check application transfer logs.")
        expect(p.get_by_text("Closed · Inconclusive")).to_be_visible()
        p.reload()
        expect(panel.locator("summary")).to_be_visible()
        expect(panel.locator(".ai-findings")).to_have_count(0)
        override(mode="backend_only", reasons=["no_match"], attempts=0)
        panel.locator("summary").click()
        run()
        expect(status).to_be_focused()
        expect(panel).to_contain_text("No supported hypothesis")
        expect(panel.get_by_role("button")).to_have_count(0)
        expect(panel.locator("tbody tr")).to_have_count(4)
    print(
        "UI regression passed, 36 layouts, axe:",
        bool(os.getenv("VIGIL_AXE")),
        flush=True,
    )


def real():
    with (
        local_assistant() as assistant,
        live_browser(assistant=assistant) as (p, port, _),
    ):
        requests = []
        p.on("request", lambda req: requests.append(req))
        close_sample(p, port)
        start = len(requests)
        storage = "[{...localStorage}, {...sessionStorage}]"
        before = p.evaluate(storage)
        with p.expect_response("**/flows/*/advice", timeout=50000) as response:
            p.keyboard.press("Enter")
        result = response.value.json()
        assert result["mode"] == "validated_selection" and result["attempts"] in (1, 2)
        panel = p.locator(".ai-panel")
        expect(panel).to_contain_text(result["hypothesis"])
        expect(panel).to_contain_text(result["check"])
        expect(p.locator("textarea")).not_to_be_editable()
        assert all(req.url.startswith(f"http://127.0.0.1:{port}/") for req in requests)
        sent = requests[start:]
        assert len(sent) == 1 and sent[0].method == "POST" and not sent[0].post_data
        assert sent[0].url.endswith("/api/ml/1/flows/150/advice")
        assert p.evaluate(storage) == before
        print("Local Qwen passed", result["attempts"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama", action="store_true")
    args = parser.parse_args()
    regression()
    if args.ollama:
        real()
