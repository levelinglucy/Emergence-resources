"""Optional full exported-viewer check, with Playwright and Chromium installed.

From sols-ember:
    PYTHONPATH=src python tests/browser_navigation_check.py --chromium /usr/bin/chromium
Omit --chromium to use Playwright's installed Chromium. No network required.
"""
import argparse
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright
from sols_ember.core import genesis, evolve
from sols_ember.ledger import ZERO_HASH, make_event
from sols_ember.render import render_html


def fixture(count):
    generation = genesis(root_seed=123, hearth_size=6, name="G0")
    events = []
    previous = ZERO_HASH
    for index in range(count):
        if index:
            generation = evolve(generation, name=f"G{index}", pressure=0.3,
                                witness=f"Synthetic witness {index}")
        event = make_event(generation, sequence=index, previous_hash=previous)
        events.append(event)
        previous = event["hash"]
    return events


def check(page, count, folder):
    path = folder / f"viewer-{count}.html"
    path.write_text(render_html(fixture(count)), encoding="utf-8")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(path.as_uri())
    buttons = page.locator("#generationNav button")
    assert buttons.count() == count
    page.evaluate("window.originalButtons = [...document.querySelectorAll('#generationNav button')]")

    def selection(index):
        assert page.locator("#generationName").inner_text() == f"G{index}"
        assert page.locator("#generationNav button.active").count() == 1
        assert buttons.nth(index).evaluate("b => b.classList.contains('active')")
        assert page.locator('#generationNav button[aria-current="true"]').count() == 1
        assert buttons.nth(index).get_attribute("aria-current") == "true"
        assert page.evaluate("""() => {
            const now = [...document.querySelectorAll('#generationNav button')];
            return now.length === window.originalButtons.length &&
                now.every((button, i) => button === window.originalButtons[i]);
        }""")

    selection(count - 1)
    for index, key in [(0, "Enter"), (count - 1, "Space"), (count // 2, "Enter"),
                       (count // 2, "Space"), (0, "Enter")]:
        button = buttons.nth(index)
        button.focus()
        page.keyboard.press(key)
        selection(index)
        assert button.evaluate("b => document.activeElement === b")
    if count > 1:
        page.keyboard.press("Tab")
        assert buttons.nth(1).evaluate("b => document.activeElement === b")
    assert not errors, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        try:
            for count in (1, 4, 8):
                page = browser.new_page(viewport={"width": 640, "height": 800})
                try:
                    check(page, count, Path(directory))
                finally:
                    page.close()
            print("Passed: three exported lineages, 15 keyboard activations and two Tab checks")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
