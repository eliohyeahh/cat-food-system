// 檢查產品的成分和營養，規則和 scripts/ingredient_checker.py、nutrition_checker.py 相同。

// 看到這些就切開：頓號、逗號、分號、冒號、句號、括號、直線、換行，還有「與」
const SEPARATORS = /[、,;:。()\[\]|\n與]/;
// 這些不是成分名稱，要拿掉：百分比（例如 71%）和星號
const EXTRA_MARKS = /\d+(\.\d+)?\s*%|\*/g;

// AAFCO 最低標準：扣掉水分後的百分比
const ADULT_MINIMUMS = { protein_pct: 26, fat_pct: 9 };
const KITTEN_MINIMUMS = { protein_pct: 30, fat_pct: 9 };
const CARB_REMINDER_PERCENT = 12; // 碳水超過熱量的 12%，提醒糖尿病貓

// 動作：全形變半形、大寫變小寫，兩邊寫法一致才比得到
function normalizeText(text) {
    return text.normalize("NFKC").toLowerCase().trim();
}

// 動作：把整段成分表切成一個一個成分
// 輸入：成分表原文
// 輸出：成分清單，交給 findRisks 使用
function splitIngredients(ingredientsText) {
    const text = normalizeText(ingredientsText).replace(EXTRA_MARKS, "");
    return text.split(SEPARATORS).map((part) => part.trim()).filter((part) => part !== "");
}

// 動作：找出成分表裡所有的風險成分，紅燈排在前面
// 輸入：成分表原文、風險成分清單（來自 risk_ingredients.json）
// 輸出：找到的風險成分；沒找到就是空清單
function findRisks(ingredientsText, riskIngredients) {
    const ingredients = splitIngredients(ingredientsText);
    const foundRisks = riskIngredients.filter((risk) => risk.match_words.some((matchWord) => {
        const word = normalizeText(matchWord.alias_name);
        // exact 要完全一樣，所以「雞肉粉」不會被當成「肉粉」
        return ingredients.some((item) => (
            matchWord.match_mode === "exact" ? item === word : item.includes(word)
        ));
    }));
    return [
        ...foundRisks.filter((risk) => risk.risk_level === "red"),
        ...foundRisks.filter((risk) => risk.risk_level !== "red"),
    ];
}

// 動作：四捨五入到小數第一位
function roundOneDecimal(value) {
    return Math.floor(value * 10 + 0.5) / 10;
}

// 動作：找出低於 AAFCO 最低標準的營養素
// 輸入：一款產品、是不是幼貓
// 輸出：偏低的項目；處方糧不檢查，所以是空清單
function findLowNutrients(product, isKitten) {
    if (product.is_prescription) {
        return [];
    }
    const minimums = isKitten ? KITTEN_MINIMUMS : ADULT_MINIMUMS;
    return Object.keys(minimums).map((field) => ({
        name: field === "protein_pct" ? "蛋白質" : "脂肪",
        // 扣掉水分再比，乾糧和罐頭才公平
        percent: roundOneDecimal(product[field] / (100 - product.moisture_pct) * 100),
        standard: minimums[field],
    })).filter((nutrient) => nutrient.percent < nutrient.standard);
}

// 動作：算出熱量裡有多少來自碳水
// 輸入：一款產品
// 輸出：百分比；沒標灰分就算不出來，回傳 null
function calculateCarbPercent(product) {
    if (product.ash_pct === null) {
        return null;
    }
    // 沒標纖維就先當 0，算出來的是最高可能的數字
    const fiberPct = product.fiber_pct || 0;
    const carbPct = Math.max(0, 100 - product.protein_pct - product.fat_pct
        - product.moisture_pct - fiberPct - product.ash_pct);
    // 1 公克蛋白質和碳水約 3.5 大卡，脂肪約 8.5 大卡
    const carbKcal = carbPct * 3.5;
    const totalKcal = product.protein_pct * 3.5 + product.fat_pct * 8.5 + carbKcal;
    return roundOneDecimal(carbKcal / totalKcal * 100);
}

// 動作：決定整款產品亮什麼燈，有好幾種時選最嚴重的
// 輸入：風險成分、偏低的營養素
// 輸出：red、yellow 或 green；灰色說明不算燈
function chooseLight(risks, lowNutrients) {
    if (risks.some((risk) => risk.risk_level === "red")) {
        return "red";
    }
    return lowNutrients.length > 0 ? "yellow" : "green";
}
