"""Record only the built-in synthetic sample in a disposable workspace."""

from pathlib import Path

from playwright.sync_api import expect

from scripts.assistance_ui import close_sample
from scripts.assisted_workbench import local_assistant
from scripts.live_demo import live_browser


def main():
    with (
        local_assistant() as assistant,
        live_browser(assistant=assistant, record=True) as (p, port, _),
    ):
        close_sample(p, port, walkthrough=True)
        p.keyboard.press("Enter")
        panel = p.locator(".ai-panel")
        expect(panel.get_by_role("status")).to_have_text(
            "Local AI · Validated selection", timeout=50000
        )
        expect(panel).to_contain_text("2,005 packets")
        expect(p.locator("textarea")).not_to_be_editable()
        panel.evaluate("el=>el.scrollIntoView({block:'center'})")
        p.wait_for_timeout(4200)
        video = p.video
        p.close()
        video.save_as(Path("docs/investigation.webm"))


if __name__ == "__main__":
    main()
