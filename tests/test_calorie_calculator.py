"""檢查 calorie_calculator.py 算得對不對。TC 編號對應 SRS V4.2 的測試案例。"""

import sys
import unittest
from pathlib import Path

# 告訴 Python 去 scripts 資料夾找 calorie_calculator.py
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "scripts"))

from calorie_calculator import calculate_daily_kcal, calculate_dry_grams, round_half_up

# 測試用的假乾糧：1 克 4 大卡占 60%，1 克 3.5 大卡占 40%
DRY_FOODS = [
    {"kcal_per_100g": 400, "ratio": 0.6},
    {"kcal_per_100g": 350, "ratio": 0.4},
]


class TestCalorieCalculator(unittest.TestCase):
    # TC-11：5 公斤已結紮成貓，約 281 大卡（相差 1 以內）
    def test_neutered_adult_5kg(self):
        self.assertAlmostEqual(calculate_daily_kcal(5, "adult_neutered"), 281, delta=1)

    # TC-09：體態 5 分照平常算，6 分才改用理想體重
    def test_body_score_5_and_6(self):
        score_5 = calculate_daily_kcal(6, "adult_neutered", 5, 5)
        score_6 = calculate_daily_kcal(6, "adult_neutered", 6, 5)
        self.assertAlmostEqual(score_5, 322.0, delta=1)
        self.assertAlmostEqual(score_6, 187.2, delta=1)

    # TC-12：偏重的幼貓不減重，和沒填體態時一樣
    def test_heavy_kitten_not_reduced(self):
        self.assertEqual(calculate_daily_kcal(2, "kitten", 7), calculate_daily_kcal(2, "kitten"))

    # TC-02：罐頭熱量超過需求，乾糧是 0 克，不會變負數
    def test_wet_food_covers_need(self):
        self.assertEqual(calculate_dry_grams(280.9, 287.1, DRY_FOODS), [0, 0])

        # 四捨五入：剛好 .5 要進位
    def test_round_half_up(self):
        self.assertEqual(round_half_up(2.5), 3)
        self.assertEqual(round_half_up(2.4), 2)

    # TC-13：0.29 和 18.1 公斤超出範圍，不可以算
    def test_weight_out_of_range(self):
        with self.assertRaises(ValueError):
            calculate_daily_kcal(0.29, "adult_neutered")
        with self.assertRaises(ValueError):
            calculate_daily_kcal(18.1, "adult_neutered")

    # TC-13：剛好 0.3 和 18 公斤，可以算
    def test_weight_on_boundary(self):
        self.assertGreater(calculate_daily_kcal(0.3, "adult_neutered"), 0)
        self.assertGreater(calculate_daily_kcal(18, "adult_neutered"), 0)

    # TC-14：理想體重沒有比現在輕，不可以算
    def test_ideal_weight_not_smaller(self):
        with self.assertRaises(ValueError):
            calculate_daily_kcal(6, "adult_neutered", 7, 6)


if __name__ == "__main__":
    unittest.main()