"""從本機影本找出 4 種口味的營養數字，印出來核對。"""

import re
from pathlib import Path

from bs4 import BeautifulSoup

PROJECT_DIR = Path(__file__).resolve().parent.parent
PAGE_FILE = PROJECT_DIR / "data" / "raw" / "ladyflavor_gravy_meal.html"

# 要抓的口味，文字要和官網的小標題一樣
FLAVOR_HEADINGS = [
    "雞肉莓果配方",
    "綜合海陸配方",
    "綜合蝦貝配方",
    "四種魚白肉配方",
]

# 欄位名稱和 products 表相同；半形括號 ( ) 圈住的就是要拿的數字
NUTRITION_PATTERNS = {
    "original_kcal_value": r"代謝能([\d.]+)大卡",
    "can_weight_g": r"每份([\d.]+)公克",
    "protein_pct": r"蛋白質[\d.]+公克（([\d.]+)%）",
    "fat_pct": r"脂肪[\d.]+公克（([\d.]+)%）",
    "moisture_pct": r"水份[\d.]+公克（([\d.]+)%）",
    "fiber_pct": r"纖維[\d.]+公克（([\d.]+)%）",
    "ash_pct": r"灰份[\d.]+公克（([\d.]+)%）",
}


# 動作：找到口味標題，拿出它下面那段文字
# 輸入：HTML 文字、口味標題
# 輸出：營養標示文字，交給 parse_nutrition 使用
def find_nutrition_text(html, flavor_heading):
    page = BeautifulSoup(html, "html.parser")
    heading = page.find("h4", string=flavor_heading)
    if heading is None:
        raise ValueError(f"找不到口味：{flavor_heading}")
    return heading.find_next_sibling("p").get_text()


# 動作：從文字裡挑出每一個營養數字
# 輸入：營養標示文字（來自 find_nutrition_text）
# 輸出：欄位名稱和數字；官網沒標的是 None，不寫 0
def parse_nutrition(nutrition_text):
    nutrition = {}
    for column_name, pattern in NUTRITION_PATTERNS.items():
        match = re.search(pattern, nutrition_text)
        nutrition[column_name] = float(match.group(1)) if match else None
    return nutrition


# 動作：找出一種口味的營養數字，印出來
# 輸入：HTML 文字、口味標題（main 一次給一個）
# 輸出：無（印在終端機）
def show_flavor(html, flavor_heading):
    nutrition_text = find_nutrition_text(html, flavor_heading)
    nutrition = parse_nutrition(nutrition_text)
    print()
    print(flavor_heading)
    for column_name, value in nutrition.items():
        print(f"{column_name}: {value}")


# 動作：打開影本，4 種口味一個一個輪流做
def main():
    html = PAGE_FILE.read_text(encoding="utf-8")
    for flavor_heading in FLAVOR_HEADINGS:
        show_flavor(html, flavor_heading)
    print()
    print(f"完成：{len(FLAVOR_HEADINGS)} 種口味")


if __name__ == "__main__":
    main()