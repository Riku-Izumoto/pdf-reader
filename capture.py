#!/usr/bin/env python3
"""
PDFビューワーの全ページをスクリーンショットしてPDFにまとめるツール

事前準備:
  python inspect_viewer.py  # 初回ログイン＆認証状態保存

実行:
  python capture.py
"""

import os
import sys
import time
import glob
import img2pdf
from playwright.sync_api import sync_playwright

VIEWER_URL = "https://store.gizin.co.jp/ja/viewer/ai-collaboration-master?mode=pdf"
TOTAL_PAGES = 244
OUTPUT_DIR = "screenshots"
OUTPUT_PDF = "output.pdf"
STATE_FILE = "auth_state.json"


def capture_all_pages():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Check for existing screenshots to support resume
    existing = set()
    for f in glob.glob(os.path.join(OUTPUT_DIR, "page_*.png")):
        try:
            num = int(os.path.basename(f).replace("page_", "").replace(".png", ""))
            existing.add(num)
        except ValueError:
            pass
    start_page = 1
    if existing:
        start_page = max(existing) + 1
        if start_page > TOTAL_PAGES:
            print(f"全{TOTAL_PAGES}ページのスクリーンショットが既に存在します。PDF生成に進みます。")
            return
        print(f"ページ{start_page}から再開します（{len(existing)}ページ取得済み）")

    if not os.path.exists(STATE_FILE):
        print(f"認証状態ファイル {STATE_FILE} がありません。")
        print("先に python inspect_viewer.py を実行してログインしてください。")
        sys.exit(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            storage_state=STATE_FILE,
            viewport={"width": 1920, "height": 1080},
        )
        page = context.new_page()
        page.goto(VIEWER_URL, wait_until="domcontentloaded", timeout=30000)
        time.sleep(5)

        # Verify we're on the viewer (not login page)
        if "auth" in page.url or "ログイン" in page.title():
            print("認証が切れています。python inspect_viewer.py を再実行してログインしてください。")
            browser.close()
            sys.exit(1)

        # Wait for viewer to fully load - use the visible page counter button
        page_counter = page.locator("button.px-3:has-text('/ 244')").first
        page_counter.wait_for(state="visible", timeout=15000)
        print("ビューワーを読み込みました。")

        # Reduce zoom to 140% by clicking "−" 1 time (default 150%, -10% per click)
        zoom_down = page.locator("button:visible:has-text('−')").first
        zoom_down.click()
        time.sleep(1)
        print("倍率を140%に設定しました。")

        # The "next page" button
        next_btn = page.locator("button:visible:has-text('›')").first

        # Navigate to start_page if resuming
        if start_page > 1:
            print(f"ページ{start_page}まで移動中...")
            for i in range(1, start_page):
                next_btn.click()
                time.sleep(0.3)
            time.sleep(1)

        for page_num in range(start_page, TOTAL_PAGES + 1):
            filepath = os.path.join(OUTPUT_DIR, f"page_{page_num:04d}.png")

            # Wait for page render
            time.sleep(0.5)

            # Screenshot the viewer content area (below the toolbar)
            page.screenshot(
                path=filepath,
                clip={"x": 0, "y": 62, "width": 1920, "height": 1018},
            )

            print(f"[{page_num}/{TOTAL_PAGES}] {filepath}")

            if page_num < TOTAL_PAGES:
                next_btn.click()
                time.sleep(0.5)

        # Update auth state
        context.storage_state(path=STATE_FILE)
        browser.close()


def create_pdf():
    images = sorted(glob.glob(os.path.join(OUTPUT_DIR, "page_*.png")))
    if not images:
        print("スクリーンショットが見つかりません。")
        sys.exit(1)

    print(f"\n{len(images)}枚の画像をPDFに結合中...")
    with open(OUTPUT_PDF, "wb") as f:
        f.write(img2pdf.convert(images))
    print(f"完了: {OUTPUT_PDF} ({os.path.getsize(OUTPUT_PDF) / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    capture_all_pages()
    create_pdf()
