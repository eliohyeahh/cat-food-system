// 每日熱量的公式，和 scripts/calorie_calculator.py 相同（SRS V4.2 第 3.3 節）。
const LIFE_STAGE_FACTORS = {
    kitten: 2.5,         // 未滿 1 歲
    adult_intact: 1.4,   // 1～6 歲，未結紮
    adult_neutered: 1.2, // 1～6 歲，已結紮
    mature: 1.0,         // 7～10 歲
    senior: 1.1,         // 11 歲以上
};
const WEIGHT_LOSS_FACTOR = 0.8; // 偏重的成貓改用這個係數

// 動作：算出貓咪整天休息也會用掉的熱量（RER）
// 輸入：體重（公斤）
// 輸出：大卡，交給 calculateDailyKcal 使用
function calculateRer(weightKg) {
    return 70 * weightKg ** 0.75;
}

// 動作：把年齡和結紮兩個答案，合成一種貓咪類別
// 輸入：全部的答案
// 輸出：LIFE_STAGE_FACTORS 裡的名字
function getLifeStage(answers) {
    if (answers.age_group === "adult") {
        return answers.is_neutered ? "adult_neutered" : "adult_intact";
    }
    return answers.age_group;
}

// 動作：算出一天需要的熱量
// 輸入：全部的答案（來自 app.js）
// 輸出：大卡，交給結果頁顯示
function calculateDailyKcal(answers) {
    // 偏重的成貓才會有理想體重；幼貓還在長大，不減重
    if (answers.ideal_weight_kg !== undefined) {
        return calculateRer(answers.ideal_weight_kg) * WEIGHT_LOSS_FACTOR;
    }
    return calculateRer(answers.weight_kg) * LIFE_STAGE_FACTORS[getLifeStage(answers)];
}

// 動作：算出罐頭提供多少熱量
// 輸入：罐頭（來自 products.json；沒選就是 undefined）、一天幾罐
// 輸出：大卡，交給 calculateDryGrams 使用
function calculateWetKcal(wetFood, canCount) {
    if (wetFood === undefined) {
        return 0;
    }
    return wetFood.kcal_per_100g * wetFood.can_weight_g / 100 * canCount;
}

// 動作：算出每款乾糧一天要吃幾公克
// 輸入：每日熱量、罐頭熱量、乾糧清單、每款的比例（例如 [60, 40]）
// 輸出：每款的公克數，順序和乾糧清單一樣
function calculateDryGrams(dailyKcal, wetKcal, dryFoods, ratios) {
    // 1. 扣掉罐頭，剩下的才由乾糧補；罐頭已經超過就當作 0
    const remainingKcal = Math.max(0, dailyKcal - wetKcal);

    // 2. 混好的乾糧，平均 1 公克有幾大卡
    let kcalPerGram = 0;
    dryFoods.forEach((food, index) => {
        kcalPerGram += food.kcal_per_100g / 100 * ratios[index] / 100;
    });

    // 3. 先算總共幾公克，再照比例分給每一款
    const totalGrams = remainingKcal / kcalPerGram;
    return ratios.map((ratio) => Math.round(totalGrams * ratio / 100));
}
