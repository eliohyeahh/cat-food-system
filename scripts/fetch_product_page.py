"""抓好味小姐的 1 個產品頁，存成本機檔案。"""

from pathlib import Path

import requests

PRODUCT_URL = "https://www.ladyflavor.com/products/feline-complete-gravy-meal"
PROJECT_DIR = Path(__file__).resolve().parent.parent
PAGE_FILE = PROJECT_DIR / "data" / "raw" / "ladyflavor_gravy_meal.html"


# 動作：向官網要一頁網頁
# 輸入：網址
# 輸出：網頁的 HTML 文字，交給 save_page 使用
def download_page(url):
    response = requests.get(url, timeout=20)
    response.raise_for_status()  # 官網回傳錯誤時停下來，不存壞掉的檔案
    response.encoding = "utf-8"
    return response.text


# 動作：把 HTML 存成檔案
# 輸入：HTML 文字（來自 download_page）、檔案位置
# 輸出：無（data/raw 裡多一個檔案）
def save_page(html, page_file):
    page_file.parent.mkdir(parents=True, exist_ok=True)
    page_file.write_text(html, encoding="utf-8")


# 動作：照順序執行；影本已經在就不再連線
def main():
    if PAGE_FILE.exists():
        print("已經有影本，不再連線：", PAGE_FILE.name)
        return
    html = download_page(PRODUCT_URL)
    save_page(html, PAGE_FILE)
    print(f"存好了：{PAGE_FILE.name}，共 {len(html)} 個字")


if __name__ == "__main__":
    main()