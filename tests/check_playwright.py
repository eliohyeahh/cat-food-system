"""確認 Playwright 能在這台電腦上操作瀏覽器。"""
from playwright.sync_api import sync_playwright

REPOSITORY_URL = "https://github.com/eliohyeahh/cat-food-system"
EXPECTED_TEXT = "cat-food-system"


def read_page_title(page_url):
    """動作：用瀏覽器打開網頁，讀取標題。
    輸入：page_url（網址）
    輸出：網頁標題（文字）
    """
    with sync_playwright() as playwright:
        # 1. 打開看得見的瀏覽器
        browser = playwright.chromium.launch(headless=False)
        # 2. 前往網頁，讀取標題
        page = browser.new_page()
        page.goto(page_url)
        page_title = page.title()
        # 3. 關閉瀏覽器
        browser.close()
    # 4. 標題交給下方的主程式比對
    return page_title


if __name__ == "__main__":
    actual_title = read_page_title(REPOSITORY_URL)
    print("網頁標題：", actual_title)
    print("結果：", "通過" if EXPECTED_TEXT in actual_title else "失敗")