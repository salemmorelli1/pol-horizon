"""Deterministic Gamepad API input through the public controls in Chromium."""

from playwright.sync_api import Page, expect

PAD = """
window.pro = {index:2, id:"Nintendo Switch Pro Controller (057e)", connected:true,
  mapping:"standard", axes:[0,0,0,0], buttons:Array.from({length:18},()=>({pressed:false,value:0}))};
window.pro.buttons[1].pressed=true;
Object.defineProperty(navigator,"getGamepads",{value:()=>[null,null,window.pro]});
"""


def sample(page: Page, expression: str = "") -> None:
    page.evaluate(
        "()=>{"
        + expression
        + ";return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))}"
    )


def tap(page: Page, index: int) -> None:
    sample(page, f"pro.buttons[{index}].pressed=true")
    sample(page, f"pro.buttons[{index}].pressed=false")


def controller(page: Page, url: str) -> None:
    faults: list[str] = []
    page.on("pageerror", lambda exc: faults.append(str(exc)))
    page.set_default_timeout(30000)
    page.add_init_script(PAD)
    page.goto(url)
    loc = page.locator
    expect(loc("#padName")).to_have_text("Switch Pro connected")
    sample(page)
    expect(loc("#padPanel")).to_be_hidden()
    sample(page, "pro.buttons[1].pressed=false")
    tap(page, 8)
    expect(loc("#padPanel")).to_be_visible()
    expect(loc("[data-bind=ok] small")).to_have_text("#1")
    expect(loc("[data-bind=back] small")).to_have_text("#0")
    tap(page, 0)
    expect(loc("#padPanel")).to_be_hidden()
    tap(page, 8)
    expect(loc("#padName")).to_have_text("Switch Pro connected")
    for width in (320, 390, 820, 1366):
        page.set_viewport_size({"width": width, "height": 800})
        assert loc("#padPanel").evaluate("e=>e.scrollWidth<=e.clientWidth"), width
    tap(page, 7)
    expect(loc("#padLayout")).to_be_focused()
    tap(page, 15)
    expect(loc("#padLayout")).to_have_value("switch")
    tap(page, 14)
    expect(loc("#padLayout")).to_have_value("auto")
    # Calibrate and remap through the settings UI. Never inject dashboard state.
    sample(page, "pro.axes[0]=0.23")
    loc("#padCenter").click()
    expect(loc("#padLeft")).to_have_attribute("style", "transform: translate(0px, 0px);")
    loc("#padDead").fill("25")
    loc("[data-bind=top]").click()
    tap(page, 2)
    expect(loc("[data-bind=top] small")).to_have_text("#2")
    expect(loc("[data-bind=left] small")).to_have_text("#3")
    loc("[data-bind=horizontal]").click()
    sample(page, "pro.axes[2]=-1")
    sample(page, "pro.axes.fill(0)")
    expect(loc("[data-bind=horizontal] small")).to_contain_text("Axis 2 \u2212")
    page.reload()
    expect(loc("#padName")).to_have_text("Switch Pro connected")
    sample(page, "pro.buttons[1].pressed=false")
    tap(page, 8)
    expect(loc("#padPercent")).to_have_text("25%")
    expect(loc("[data-bind=top] small")).to_have_text("#2")
    expect(loc("[data-bind=horizontal] small")).to_contain_text("Axis 2 \u2212")
    loc("#padReset").click()
    expect(loc("[data-bind=top] small")).to_have_text("#3")
    loc("[data-bind=ok]").click()
    sample(page, "pro.connected=false")
    expect(loc("#padCapture")).to_be_hidden()
    expect(loc("#padName")).to_have_text("No controller connected")
    # Reconnect a non-standard controller with a held button in a sparse slot.
    sample(page, 'pro.mapping=""; pro.connected=true; pro.buttons[1].pressed=true')
    expect(loc("#padTip")).to_contain_text("Raw input")
    expect(loc("#padPanel")).to_be_visible()
    sample(page, "pro.buttons[1].pressed=false")
    tap(page, 0)
    expect(loc("#padPanel")).to_be_hidden()

    expect(loc("#lead")).to_have_text("+9h")
    expect(loc("#code")).to_have_text("M01")
    original = loc("#north svg").get_attribute("style")
    sample(page, "pro.axes[2]=.10")
    sample(page, "pro.axes.fill(0)")
    assert loc("#north svg").get_attribute("style") == original
    sample(page, "pro.axes[2]=.85")
    sample(page, "pro.axes.fill(0)")
    assert loc("#north svg").get_attribute("style") != original
    tap(page, 10)
    assert loc("#north svg").get_attribute("style") == original
    tap(page, 11)
    expect(loc("#tilt")).to_have_text("3D")
    tap(page, 0)
    expect(loc("#tilt")).to_have_text("2D")
    tap(page, 5)
    expect(loc("#code")).to_have_text("M02")
    tap(page, 1)
    tap(page, 7)
    expect(loc("#lead")).to_have_text("+10h")
    tap(page, 3)
    expect(loc("#code")).to_have_text("A01")
    tap(page, 9)
    expect(loc("#modal")).to_be_visible()
    tap(page, 7)
    expect(loc("#lead")).to_have_text("+10h")
    tap(page, 1)
    expect(loc("#padPanel")).to_be_visible()
    expect(loc("#modal")).to_be_hidden()
    tap(page, 0)
    sample(page, "pro.buttons[2].pressed=true")
    sample(page)
    expect(loc("#play")).to_have_attribute("aria-label", "Pause forecast")
    sample(page, "pro.connected=false")
    expect(loc("#play")).to_have_attribute("aria-label", "Play forecast")

    assert not faults, faults
    print("Switch Pro passed mapping, calibration, reconnect and dashboard controls")
    page.close()
