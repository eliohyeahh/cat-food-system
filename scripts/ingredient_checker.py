"""比對貓糧的成分表，找出要亮紅燈或顯示灰色說明的成分。規則依 SRS V4.2 第 3.5 節。"""

import json
import re
import unicodedata
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = PROJECT_FOLDER / "products.json"
RISKS_PATH = PROJECT_FOLDER / "risk_ingredients.json"

# 看到這些就切開：頓號、逗號、分號、冒號、句號、括號、直線、換行，還有「鴨肉與禽肉」的「與」
SEPARATORS = r"[、,;:。()\[\]|\n與]"
# 這些不是成分名稱，要拿掉：百分比（例如 71%）和星號
EXTRA_MARKS = r"\d+(\.\d+)?\s*%|\*"


# 動作：讀取 JSON 檔案
# 輸入：檔案位置（檔案由 export_products.py 匯出）
# 輸出：清單，交給下面的函式使用
def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


# 動作：把全形變半形、大寫變小寫，兩邊寫法一致才比得到
# 輸入：一段文字，例如「ＢＨＡ」
# 輸出：例如「bha」
def normalize_text(text):
    return unicodedata.normalize("NFKC", text).lower().strip()


# 動作：把整段成分表切成一個一個成分
# 輸入：成分表原文
# 輸出：成分清單，交給 find_risks 使用
def split_ingredients(ingredients_text):
    # 1. 先統一寫法，再拿掉百分比和星號
    text = re.sub(EXTRA_MARKS, "", normalize_text(ingredients_text))
    # 2. 切開，去掉頭尾空格，空的不要
    parts = re.split(SEPARATORS, text)
    return [part.strip() for part in parts if part.strip()]


# 動作：看一個成分和一個要比對的字合不合
# 輸入：成分、要比對的字、比對方式
# 輸出：True 是符合，False 是不符合
def is_match(ingredient, word, match_mode):
    if match_mode == "exact":
        return ingredient == word
    return word in ingredient


# 動作：找出成分表裡所有的風險成分，紅燈排在前面
# 輸入：成分表原文、風險成分清單（來自 risk_ingredients.json）
# 輸出：找到的風險成分清單；沒找到就是空清單
def find_risks(ingredients_text, risk_ingredients):
    ingredients = split_ingredients(ingredients_text)
    found_risks = []
    for risk in risk_ingredients:
        # 一種風險成分有好幾個寫法，只要有一個符合就算找到
        for match_word in risk["match_words"]:
            word = normalize_text(match_word["alias_name"])
            if any(is_match(item, word, match_word["match_mode"]) for item in ingredients):
                found_risks.append(risk)
                break
    return sorted(found_risks, key=lambda risk: risk["risk_level"] != "red")


# 動作：檢查全部產品，印出每種風險成分有幾款
def main():
    products = load_json(PRODUCTS_PATH)
    risk_ingredients = load_json(RISKS_PATH)
    product_counts = {}
    for product in products:
        for risk in find_risks(product["ingredients_text"], risk_ingredients):
            label = f"{risk['risk_level']} {risk['name_zh']}"
            product_counts[label] = product_counts.get(label, 0) + 1

    print(f"檢查了 {len(products)} 款產品")
    for label, count in product_counts.items():
        print(f"{label}：{count} 款")


if __name__ == "__main__":
    main()