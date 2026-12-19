"""Optional full exported-viewer check, with Playwright and Chromium installed.

From sols-ember:
    PYTHONPATH=src python tests/browser_navigation_check.py --chromium /usr/bin/chromium
Omit --chromium to use Playwright's installed Chromium. No network required.
Use --mixed-schema only with the versioned replay implementation present.
"""
import argparse
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright
from sols_ember.core import genesis, evolve
from sols_ember.ledger import ZERO_HASH, make_event, verify_events
from sols_ember.render import render_html


def fixture(count, *, mixed_schema=False):
    generation = genesis(root_seed=123, hearth_size=6, name="G0")
    events = []
    previous = ZERO_HASH
    for index in range(count):
        options = {}
        if mixed_schema and index >= 1:
            from sols_ember.core import REFERENCE_SCHEMA
            options["schema"] = REFERENCE_SCHEMA
        if index:
            generation = evolve(generation, name=f"G{index}", pressure=0.3,
                                witness=f"Synthetic witness {index}", **options)
        event = make_event(generation, sequence=index, previous_hash=previous, **options)
        events.append(event)
        previous = event["hash"]
    verify_events(events)
    return events


def check(page, count, folder, *, mixed_schema=False):
    path = folder / f"viewer-{count}-{mixed_schema}.html"
    events = fixture(count, mixed_schema=mixed_schema)
    path.write_text(render_html(events), encoding="utf-8")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(path.as_uri())
    buttons = page.locator("#generationNav button")
    assert buttons.count() == count
    page.evaluate("window.originalButtons = [...document.querySelectorAll('#generationNav button')]")

    def selection(index):
        assert page.locator("#generationName").inner_text() == f"G{index}"
        event = events[index]
        state = event["generation"]["state_hash"][:16]
        assert page.locator("#signature").text_content() == (
            f"state {state}… · replay {event['schema']} · event {event['hash']}"
        )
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
    # Check only the signature's geometry, not unrelated viewer content.
    signature = page.locator("#signature")
    for width in (320, 375, 768, 1180):
        page.set_viewport_size({"width": width, "height": 800})
        for root_size in (16, 32):
            page.evaluate("(size) => document.documentElement.style.fontSize = size + 'px'", root_size)
            for index in (0, count - 1):
                buttons.nth(index).click()
                selection(index)
                assert signature.evaluate("""node => {
                    const box = node.getBoundingClientRect();
                    const parent = node.parentElement.getBoundingClientRect();
                    return node.scrollWidth <= node.clientWidth + 1 &&
                        box.left >= parent.left - 1 && box.right <= parent.right + 1;
                }""")
    assert not errors, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium")
    parser.add_argument("--mixed-schema", action="store_true")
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
            print("Passed: three verified v1 lineages, keyboard navigation, selected event identity and signature reflow")
            if args.mixed_schema:
                page = browser.new_page(viewport={"width": 640, "height": 800})
                try:
                    check(page, 4, Path(directory), mixed_schema=True)
                finally:
                    page.close()
                print("Passed: verified mixed-schema lineage, historical selection and signature reflow")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
