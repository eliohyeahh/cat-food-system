"""計算貓咪每天需要多少熱量，乾糧要餵幾克。公式依 SRS V4.2 第 3.3 節。"""

import math

# 每種貓咪的係數：基本熱量要乘上多少
LIFE_STAGE_FACTORS = {
    "kitten": 2.5,          # 1 歲以下
    "adult_intact": 1.4,    # 1–6 歲，未結紮
    "adult_neutered": 1.2,  # 1–6 歲，已結紮
    "mature": 1.0,          # 7–10 歲
    "senior": 1.1,          # 11 歲以上
}
WEIGHT_LOSS_FACTOR = 0.8    # 偏重的成貓改用這個係數


# 動作：檢查體重合不合理，不合理就停下來
# 輸入：體重（公斤）
# 輸出：無；超出範圍會報錯，畫面之後用這句話提醒使用者
def check_weight(weight_kg):
    if weight_kg < 0.3 or weight_kg > 18:
        raise ValueError("體重要在 0.3 到 18 公斤之間")


# 動作：算出貓咪整天躺著休息，也會用掉的熱量（RER）
# 輸入：體重（公斤）
# 輸出：大卡，交給 calculate_daily_kcal 使用
def calculate_rer(weight_kg):
    return 70 * weight_kg ** 0.75


# 動作：把體態分數（1–9 分）分成偏瘦、理想、偏重
# 輸入：體態分數；沒有選就是 None
# 輸出：體態的名字，交給 calculate_daily_kcal 使用
def classify_body_condition(body_score):
    if body_score is None:
        return "ideal"
    if body_score <= 3:
        return "underweight"
    if body_score >= 6:
        return "overweight"
    return "ideal"


# 動作：算出一天總共需要的熱量
# 輸入：體重、貓咪種類、體態分數、理想體重（偏重的成貓才需要）
# 輸出：大卡，之後用來算要餵幾克
def calculate_daily_kcal(weight_kg, life_stage, body_score=None, ideal_weight_kg=None):
    check_weight(weight_kg)
    body_condition = classify_body_condition(body_score)

    # 只有偏重的成貓要減重；幼貓還在長大，不減
    if body_condition == "overweight" and life_stage != "kitten":
        if ideal_weight_kg is None or ideal_weight_kg >= weight_kg:
            raise ValueError("理想體重要比現在的體重輕")
        check_weight(ideal_weight_kg)
        return calculate_rer(ideal_weight_kg) * WEIGHT_LOSS_FACTOR

    return calculate_rer(weight_kg) * LIFE_STAGE_FACTORS[life_stage]


# 動作：四捨五入到整數
# 輸入：有小數的數字
# 輸出：整數
def round_half_up(value):
    return math.floor(value + 0.5)


# 動作：算出罐頭提供多少熱量
# 輸入：每 100 克熱量、一罐幾克、一天幾罐
# 輸出：大卡，交給 calculate_dry_grams 使用
def calculate_wet_kcal(kcal_per_100g, can_weight_g, can_count):
    return kcal_per_100g * can_weight_g / 100 * can_count


# 動作：算出每款乾糧一天要餵幾克
# 輸入：每日熱量、罐頭熱量、乾糧清單（每款有 kcal_per_100g 和 ratio 比例）
# 輸出：每款的克數，順序和乾糧清單一樣
def calculate_dry_grams(daily_kcal, wet_kcal, dry_foods):
    # 1. 扣掉罐頭，剩下的才由乾糧補；不夠扣就當作 0
    remaining_kcal = max(0, daily_kcal - wet_kcal)

    # 2. 混好的乾糧，平均 1 克有幾大卡
    kcal_per_gram = 0
    for food in dry_foods:
        kcal_per_gram += food["kcal_per_100g"] / 100 * food["ratio"]

    # 3. 先算總共幾克，再照比例分給每一款
    total_grams = remaining_kcal / kcal_per_gram
    return [round_half_up(total_grams * food["ratio"]) for food in dry_foods]


# 動作：5 公斤已結紮成貓，一天 1 罐雞肉莓果，加兩款乾糧（6 比 4）
def main():
    daily_kcal = calculate_daily_kcal(5, "adult_neutered")
    wet_kcal = calculate_wet_kcal(118.15, 81, 1)
    dry_foods = [
        {"kcal_per_100g": 400, "ratio": 0.6},
        {"kcal_per_100g": 350, "ratio": 0.4},
    ]
    dry_grams = calculate_dry_grams(daily_kcal, wet_kcal, dry_foods)
    print(f"每日熱量：{daily_kcal:.1f} 大卡")
    print(f"罐頭熱量：{wet_kcal:.1f} 大卡")
    print(f"兩款乾糧：{dry_grams} 克")


if __name__ == "__main__":
    main()