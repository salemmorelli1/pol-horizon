"""Exercise the offline bundle, local server, or a released GitHub Pages deployment."""

import csv
import os
import sys
from pathlib import Path

from controller_smoke import controller
from playwright.sync_api import Page, expect, sync_playwright

SITE = Path(__file__).resolve().parents[1] / "dist/site/index.html"
PAD = """
window.pads = [null,{
  connected: true, mapping:"standard", index:1, axes:[0,0,0,0],
  buttons: Array.from({length:17},()=>({pressed:false,value:0})),
}];
Object.defineProperty(navigator, "getGamepads", {value:()=>window.pads});
"""


def tick(page: Page) -> None:
    page.evaluate(
        "()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))"
    )


def button(page: Page, index: int) -> None:
    for pressed in (True, False):
        page.evaluate("([n,p])=>{window.pads[1].buttons[n].pressed=p}", [index, pressed])
        tick(page)


def check_controller(page: Page) -> None:
    expect(page.locator("#connected")).to_be_visible()
    original = page.locator("#north svg").get_attribute("style")
    page.evaluate("window.pads[1].axes = [0.8,0,0.8,-0.2]")
    tick(page)
    page.evaluate("window.pads[1].axes = [0,0,0,0]")
    tick(page)
    assert original != page.locator("#north svg").get_attribute("style")
    button(page, 1)
    assert original == page.locator("#north svg").get_attribute("style")
    button(page, 5)
    expect(page.locator("#code")).to_have_text("M02")
    button(page, 7)
    expect(page.locator("#lead")).to_have_text("+10h")
    button(page, 3)
    expect(page.locator("#code")).to_have_text("A01")
    button(page, 9)
    expect(page.locator("#modal")).to_contain_text("standard gamepad is connected")
    button(page, 1)
    expect(page.locator("#modal")).not_to_be_visible()
    page.evaluate("window.pads[1].mapping=''")
    tick(page)
    expect(page.locator("#connected")).to_be_visible()
    page.click("#controls")
    expect(page.locator("#padState")).to_contain_text("Raw gamepad")
    page.click("#padConfigure")
    expect(page.locator("#padPanel")).to_be_visible()
    page.keyboard.press("Escape")
    page.evaluate("window.pads=[]")
    expect(page.locator("#connected")).to_be_hidden()


def check_export(page: Page, domain: str) -> None:
    with page.expect_download() as download:
        page.click("#export")
    with download.value.path().open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 72 * 7
    assert {r["domain"] for r in rows} == {domain}
    assert len({(r["timestamp_utc"], r["sector"]) for r in rows}) == 504
    assert rows[0]["timestamp_utc"] == "2026-12-21T00:00:00.000Z"
    assert rows[-1]["timestamp_utc"] == "2026-12-23T23:00:00.000Z"
    assert all(0 <= float(r["p_at_capacity_or_above"]) <= 1 for r in rows)


def check_dashboard(page: Page) -> None:
    expect(page.locator("#source")).to_have_text("Synthetic")
    expect(page.locator("#bars b")).to_have_count(72)
    expect(page.locator("#list button")).to_have_count(7)
    expect(page.locator("#mean")).to_have_text("46.5")
    expect(page.locator("#interval")).to_have_text("35–58")
    expect(page.locator("#lead")).to_have_text("+9h")
    tick(page)
    check_controller(page)
    check_export(page, "aviation")
    page.click("#report")
    expect(page.locator("#body")).to_contain_text("Brier score")
    expect(page.locator("#body")).to_contain_text("47,040")
    page.click("#close")
    page.click("#maritime")
    check_export(page, "maritime")
    # Click the North Sound column at the default camera position.
    page.locator("#coast").click(position={"x": 492, "y": 174})
    expect(page.locator("#code")).to_have_text("M02")
    page.click("#list3")
    expect(page.locator("#list3")).to_be_focused()
    expect(page.locator("#code")).to_have_text("M04")
    page.click("#sort")
    expect(page.locator("#sort")).to_contain_text("Probability")
    page.click("#focus")
    page.click("#tilt")
    expect(page.locator("#tilt")).to_have_text("3D")
    page.click("#reset")
    expect(page.locator("#tilt")).to_have_text("2D")
    page.keyboard.press("]")
    expect(page.locator("#code")).to_have_text("M05")
    page.click("#chart")
    assert 32 <= int(page.input_value("#hour")) <= 38
    page.locator("#hour").press("End")
    expect(page.locator("#lead")).to_have_text("+72h")
    expect(page.locator("#time")).to_contain_text("23:00")
    page.click("#forward")
    expect(page.locator("#lead")).to_have_text("+72h")
    page.click("#play")
    expect(page.locator("#lead")).to_have_text("+1h")
    expect(page.locator("#time")).to_contain_text("00:00")
    expect(page.locator("#lead")).to_have_text("+2h")
    page.click("#play")
    expect(page.locator("#play")).to_have_attribute("aria-label", "Play forecast")
    for width, height in [
        (1440, 900),
        (1366, 768),
        (1024, 768),
        (961, 700),
        (820, 970),
        (710, 900),
        (390, 844),
        (320, 690),
    ]:
        page.set_viewport_size({"width": width, "height": height})
        tick(page)
        assert page.evaluate("document.documentElement.scrollWidth") <= width, width
    page.click("#aviation")
    page.click("#list6")
    expect(page.locator("#sectorName")).to_have_text("Channel Gate")
    page.click("#mapHelp")
    expect(page.locator("#modal")).to_contain_text("Reading the map")


def smoke(url: str) -> None:
    errors: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("GAME_CHROMIUM") or None, args=["--disable-gpu"]
        )
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.add_init_script(PAD)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.goto(url, wait_until="load")
        assert not errors, errors
        check_dashboard(page)
        assert not errors, errors
        controller(browser.new_page(), url)
        browser.close()
    print(f"Verified {url} — map, forecasts, exports, emulated gamepad and 8 viewport sizes.")


if __name__ == "__main__":
    smoke(sys.argv[1] if len(sys.argv) > 1 else SITE.as_uri())
