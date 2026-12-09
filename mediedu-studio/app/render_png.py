"""有 Playwright 時把已經排好的網頁截成 1080×1350。沒有就留在網頁上。"""

from __future__ import annotations

from pathlib import Path


def shoot(url: str, dest: Path) -> str:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return "這台還沒安裝 Playwright，圖卡先用網頁看。"
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1080, "height": 1350})
            page.goto(url, wait_until="networkidle")
            page.locator("#card").screenshot(path=str(dest))
            browser.close()
    except Exception as exc:
        return f"截圖沒有完成：{exc.__class__.__name__}"
    return ""
