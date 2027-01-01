"""檢查成分比對和營養燈號對不對。TC 編號對應 SRS V4.2 的測試案例。"""

import sys
import unittest
from pathlib import Path

# 告訴 Python 去 scripts 資料夾找要測試的程式
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "scripts"))

from ingredient_checker import RISKS_PATH, find_risks, load_json
from nutrition_checker import calculate_carb_percent, check_nutrition, choose_light

RISK_INGREDIENTS = load_json(RISKS_PATH)


# 動作：做一款測試用的假乾糧，只改這次要測的數字
# 輸入：要改的欄位，例如 fat_pct=8.9
# 輸出：一款產品；水分是 0，所以標示的數字就是去掉水分後的數字
def make_product(**changes):
    product = {
        "food_type": "dry", "is_prescription": False,
        "protein_pct": 40, "fat_pct": 20, "moisture_pct": 0,
        "fiber_pct": 3, "ash_pct": 7,
    }
    product.update(changes)
    return product


# 動作：找出成分表裡的風險成分，只留名稱
def find_risk_names(ingredients_text):
    return [risk["name_zh"] for risk in find_risks(ingredients_text, RISK_INGREDIENTS)]


# 動作：檢查一款產品，只留畫面文字
def get_messages(product, **options):
    return [note["message"] for note in check_nutrition(product, **options)]


class TestIngredients(unittest.TestCase):
    # TC-04：英文、括號都認得，紅燈排最前面
    def test_english_and_brackets(self):
        names = find_risk_names("Carrageenan(增稠劑)、Ethoxyquin、肉粉")
        self.assertEqual(names[0], "乙氧基喹")
        self.assertCountEqual(names, ["乙氧基喹", "卡拉膠", "肉粉"])

    # 「雞肉粉」有寫是雞，不能當成「肉粉」
    def test_chicken_meal_is_not_meat_meal(self):
        self.assertEqual(find_risk_names("雞肉粉、雞副產品粉"), [])

    # 百分比、星號和全形字不影響比對
    def test_extra_marks(self):
        self.assertEqual(find_risk_names("71% 禽肉（鴨肉至少 27%）"), ["禽肉"])
        self.assertCountEqual(find_risk_names("動物脂肪**、ＢＨＡ"), ["動物脂肪", "BHA"])


class TestNutrition(unittest.TestCase):
    # TC-18：低於最低標準才提醒，剛好等於不提醒
    def test_minimum_boundaries(self):
        self.assertEqual(get_messages(make_product(protein_pct=25.9, ash_pct=None)), ["蛋白質偏低"])
        self.assertEqual(get_messages(make_product(protein_pct=26, ash_pct=None)), [])
        self.assertEqual(get_messages(make_product(fat_pct=8.9, ash_pct=None)), ["脂肪偏低"])
        self.assertEqual(get_messages(make_product(fat_pct=9, ash_pct=None)), [])

    # 幼貓的蛋白質標準比較高：28% 成貓可以，幼貓偏低
    def test_kitten_needs_more_protein(self):
        product = make_product(protein_pct=28, ash_pct=None)
        self.assertEqual(get_messages(product), [])
        self.assertEqual(get_messages(product, is_kitten=True), ["蛋白質偏低"])

    # TC-18：處方糧數字偏低也不亮黃燈，只顯示說明
    def test_prescription_food(self):
        product = make_product(fat_pct=8.9, ash_pct=None, is_prescription=True)
        self.assertEqual(get_messages(product), ["這是處方糧，請依照獸醫師的指示餵食。"])

    # TC-21：碳水剛好 12% 不提醒，12.1% 才提醒
    def test_carb_boundary(self):
        at_12 = make_product(protein_pct=50, fat_pct=23.7, fiber_pct=None, ash_pct=11.6)
        above_12 = make_product(protein_pct=50, fat_pct=23.7, fiber_pct=None, ash_pct=11.5)
        self.assertEqual(calculate_carb_percent(at_12), 12.0)
        self.assertEqual(get_messages(at_12), [])
        self.assertEqual(calculate_carb_percent(above_12), 12.1)
        self.assertEqual(get_messages(above_12), ["碳水偏高，糖尿病貓請留意"])

    # 沒標灰分就算不出碳水，不能當成 0
    def test_missing_ash(self):
        self.assertIsNone(calculate_carb_percent(make_product(ash_pct=None)))

    # 罐頭水分：自己填的才提醒，資料庫的產品不提醒
    def test_wet_moisture(self):
        product = make_product(food_type="wet", protein_pct=14, fat_pct=8, moisture_pct=73, ash_pct=None)
        self.assertEqual(get_messages(product), [])
        self.assertEqual(get_messages(product, is_user_filled=True), ["罐頭水分通常是 75～82%，請再次確認。"])


class TestLight(unittest.TestCase):
    # 同時有好幾種時，亮最嚴重的；只有灰色說明時是綠燈
    def test_most_serious_light(self):
        red = [{"risk_level": "red"}]
        gray = [{"risk_level": "gray"}]
        yellow_note = [{"level": "yellow"}]
        self.assertEqual(choose_light(red, yellow_note), "red")
        self.assertEqual(choose_light(gray, yellow_note), "yellow")
        self.assertEqual(choose_light(gray, []), "green")


if __name__ == "__main__":
    unittest.main()
