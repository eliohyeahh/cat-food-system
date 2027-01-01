"""檢查貓糧的營養數字，並決定整款產品亮什麼燈。規則依 SRS V4.2 第 3.5 節。"""

import math

from ingredient_checker import PRODUCTS_PATH, RISKS_PATH, find_risks, load_json

# AAFCO 最低標準：去掉水分後的百分比
ADULT_MINIMUMS = {"protein_pct": 26, "fat_pct": 9}
KITTEN_MINIMUMS = {"protein_pct": 30, "fat_pct": 9}
NUTRIENT_NAMES = {"protein_pct": "蛋白質", "fat_pct": "脂肪"}
CARB_REMINDER_PERCENT = 12     # 碳水超過熱量的 12%，提醒糖尿病貓
WET_MOISTURE_RANGE = (75, 82)  # 罐頭常見的水分範圍


# 動作：四捨五入到小數第一位，讓比較的數字和畫面上看到的一樣
# 輸入：數字，例如 53.25
# 輸出：例如 53.3
def round_one_decimal(value):
    return math.floor(value * 10 + 0.5) / 10


# 動作：算出「去掉水分後」的百分比，乾糧和罐頭才能公平比較
# 輸入：標示的百分比、水分的百分比
# 輸出：去掉水分後的百分比，交給 check_minimums 使用
def calculate_dry_matter(nutrient_pct, moisture_pct):
    return round_one_decimal(nutrient_pct / (100 - moisture_pct) * 100)


# 動作：算出熱量裡有多少來自碳水
# 輸入：一款產品
# 輸出：百分比；沒標灰分就算不出來，回傳 None
def calculate_carb_percent(product):
    if product["ash_pct"] is None:
        return None
    # 沒標纖維就先當 0，算出來的是最高可能的數字
    fiber_pct = product["fiber_pct"] or 0
    carb_pct = max(0, 100 - product["protein_pct"] - product["fat_pct"]
                   - product["moisture_pct"] - fiber_pct - product["ash_pct"])
    # 1 克蛋白質和碳水約 3.5 大卡，脂肪約 8.5 大卡
    carb_kcal = carb_pct * 3.5
    total_kcal = product["protein_pct"] * 3.5 + product["fat_pct"] * 8.5 + carb_kcal
    return round_one_decimal(carb_kcal / total_kcal * 100)


# 動作：檢查蛋白質和脂肪有沒有達到 AAFCO 最低標準
# 輸入：一款產品、是不是幼貓
# 輸出：黃燈提醒清單；percent 和 standard 是之後「？」要用的數字
def check_minimums(product, is_kitten):
    minimums = KITTEN_MINIMUMS if is_kitten else ADULT_MINIMUMS
    notes = []
    for field, minimum in minimums.items():
        percent = calculate_dry_matter(product[field], product["moisture_pct"])
        if percent < minimum:
            message = f"{NUTRIENT_NAMES[field]}偏低"
            notes.append({"level": "yellow", "message": message, "percent": percent, "standard": minimum})
    return notes


# 動作：檢查一款產品的全部營養數字
# 輸入：一款產品、是不是幼貓、是不是使用者自己填的資料
# 輸出：提醒清單，每一項有燈號和畫面文字
def check_nutrition(product, is_kitten=False, is_user_filled=False):
    # 1. 處方糧只顯示說明；一般糧才檢查最低標準
    if product["is_prescription"]:
        notes = [{"level": "gray", "message": "這是處方糧，請依照獸醫師的指示餵食。"}]
    else:
        notes = check_minimums(product, is_kitten)

    # 2. 碳水偏高時，提醒有糖尿病的貓
    carb_percent = calculate_carb_percent(product)
    if carb_percent is not None and carb_percent > CARB_REMINDER_PERCENT:
        notes.append({"level": "gray", "message": "碳水偏高，糖尿病貓請留意",
                      "percent": carb_percent, "standard": CARB_REMINDER_PERCENT})

    # 3. 使用者自己填的罐頭，水分不在常見範圍就請他再確認
    lowest, highest = WET_MOISTURE_RANGE
    is_unusual = not lowest <= product["moisture_pct"] <= highest
    if is_user_filled and product["food_type"] == "wet" and is_unusual:
        notes.append({"level": "yellow", "message": "罐頭水分通常是 75～82%，請再次確認。"})
    return notes


# 動作：決定整款產品亮什麼燈，有好幾種時選最嚴重的
# 輸入：風險成分清單（來自 find_risks）、提醒清單（來自 check_nutrition）
# 輸出：red、yellow 或 green；灰色說明不算燈
def choose_light(risks, notes):
    if any(risk["risk_level"] == "red" for risk in risks):
        return "red"
    if any(note["level"] == "yellow" for note in notes):
        return "yellow"
    return "green"


# 動作：檢查全部產品，印出各種燈有幾款，並列出不是綠燈的產品
def main():
    risk_ingredients = load_json(RISKS_PATH)
    light_counts = {"red": 0, "yellow": 0, "green": 0}
    for product in load_json(PRODUCTS_PATH):
        risks = find_risks(product["ingredients_text"], risk_ingredients)
        light = choose_light(risks, check_nutrition(product))
        light_counts[light] += 1
        if light != "green":
            print(f"{light}：{product['product_name']}")
    print(light_counts)


if __name__ == "__main__":
    main()
