#!/usr/bin/env python3
"""Inspect the PDF viewer page structure after manual login."""
import time
from playwright.sync_api import sync_playwright

VIEWER_URL = "https://store.gizin.co.jp/ja/viewer/ai-collaboration-master?mode=pdf"
STATE_FILE = "auth_state.json"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.goto(VIEWER_URL, wait_until="networkidle", timeout=30000)

    print("=" * 60)
    print("ブラウザが開きました。")
    print("1. メールアドレスを入力してログインリンクを送信")
    print("2. メールのリンクをクリック（このブラウザ内で開くこと！）")
    print("3. ビューワーページが表示されるまで待ちます")
    print("=" * 60)

    # Wait until the login button disappears (user logged in and page changed)
    # Poll every 2 seconds, checking if we're on the viewer page with actual content
    timeout = 600  # 10 minutes
    start = time.time()
    while time.time() - start < timeout:
        current_url = page.url
        title = page.title()
        # Check if we're past the login page
        if "viewer" in current_url and "auth" not in current_url and "ログイン" not in title:
            # Check if there's actual viewer content (not just "認証が必要です")
            body_text = page.inner_text("body")
            if "認証が必要です" not in body_text and "ログインリンクを送信" not in body_text:
                break
        time.sleep(2)
    else:
        print("タイムアウト: ログインが完了しませんでした")
        browser.close()
        exit(1)

    time.sleep(5)
    print(f"\nビューワーページを検出!")
    print(f"URL: {page.url}")
    print(f"Title: {page.title()}")

    # Save auth state
    context.storage_state(path=STATE_FILE)
    print(f"認証状態を {STATE_FILE} に保存しました。")

    # Find all buttons
    buttons = page.query_selector_all("button")
    print(f"\nFound {len(buttons)} buttons:")
    for i, btn in enumerate(buttons):
        try:
            text = btn.inner_text().strip()[:60]
        except Exception:
            text = "(no text)"
        aria = btn.get_attribute("aria-label") or ""
        cls = btn.get_attribute("class") or ""
        visible = btn.is_visible()
        bbox = btn.bounding_box()
        pos = f"x={bbox['x']:.0f} y={bbox['y']:.0f} w={bbox['width']:.0f} h={bbox['height']:.0f}" if bbox else "hidden"
        print(f"  [{i}] text='{text}' aria='{aria}' class='{cls[:100]}' visible={visible} {pos}")

    # Find clickable SVG elements
    svg_btns = page.query_selector_all("button:has(svg), a:has(svg), [role='button']")
    print(f"\nFound {len(svg_btns)} clickable elements with SVG/role:")
    for i, btn in enumerate(svg_btns):
        tag = btn.evaluate("e => e.tagName")
        bbox = btn.bounding_box()
        cls = btn.get_attribute("class") or ""
        aria = btn.get_attribute("aria-label") or ""
        pos = f"x={bbox['x']:.0f} y={bbox['y']:.0f} w={bbox['width']:.0f} h={bbox['height']:.0f}" if bbox else "hidden"
        print(f"  [{i}] <{tag}> {pos} class='{cls[:100]}' aria='{aria}'")

    # Also look for any anchor links or divs that might be navigation
    all_clickable = page.query_selector_all("a, [onclick], [class*='next'], [class*='prev'], [class*='forward'], [class*='back']")
    print(f"\nFound {len(all_clickable)} other clickable/nav elements:")
    for i, el in enumerate(all_clickable[:20]):
        tag = el.evaluate("e => e.tagName")
        cls = el.get_attribute("class") or ""
        href = el.get_attribute("href") or ""
        text = ""
        try:
            text = el.inner_text().strip()[:30]
        except Exception:
            pass
        print(f"  [{i}] <{tag}> class='{cls[:80]}' href='{href[:50]}' text='{text}'")

    # Dump HTML
    body_html = page.evaluate("document.body.innerHTML")
    with open("viewer_body.html", "w") as f:
        f.write(body_html)

    page.screenshot(path="viewer_inspect.png")
    print("\nScreenshot saved to viewer_inspect.png")
    print("HTML saved to viewer_body.html")

    browser.close()
