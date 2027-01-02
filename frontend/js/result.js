// 結果頁的畫法。公式在 calorie.js，成分和營養的檢查在 checker.js。

// 動作：畫一張份量卡片，上面是總公克數，下面是每款產品
// 輸入：放卡片的元件、標題、每款的品名和份量
function drawPortionCard(content, title, rows) {
    const card = makeElement("section", "card");
    card.append(makeElement("h2", "", title));
    for (const row of rows) {
        const line = makeElement("div", "portion-row");
        line.append(makeElement("span", "", row.name), makeElement("strong", "", row.amount));
        card.append(line);
    }
    content.append(card);
}

// 動作：畫結果頁的罐頭和乾糧份量
// 輸入：放內容的元件、全部的答案、選到的乾糧和罐頭
// 輸出：乾糧總公克數，交給 getReminders 使用
function drawPortions(content, answers, dryFoods, wetFood) {
    // 1. 公式在 calorie.js
    const ratios = answers.dry_ratios || [100]; // 只選 1 款就是 100%
    const dailyKcal = calculateDailyKcal(answers);
    const wetKcal = calculateWetKcal(wetFood, answers.can_count);
    const dryGrams = calculateDryGrams(dailyKcal, wetKcal, dryFoods, ratios);
    const totalDryGrams = dryGrams.reduce((total, grams) => total + grams, 0);

    // 2. 有選罐頭才畫罐頭卡片
    if (wetFood !== undefined) {
        const wetGrams = Math.round(wetFood.can_weight_g * answers.can_count);
        drawPortionCard(content, `罐頭總共 ${wetGrams} 公克`, [
            { name: wetFood.product_name, amount: `${answers.can_count} 罐` },
        ]);
    }

    // 3. 乾糧卡片；罐頭熱量已經足夠時，多顯示提醒
    drawPortionCard(content, `乾糧總共 ${totalDryGrams} 公克`, dryFoods.map((food, index) => (
        { name: food.product_name, amount: `${dryGrams[index]} 公克` }
    )));
    if (wetKcal >= dailyKcal) {
        content.append(makeElement("p", "", "罐頭的熱量已經足夠，不需要再加乾糧。"));
    }
    return totalDryGrams;
}

// 動作：畫一行文字；有說明時，點「？」才展開
// 輸入：樣式名稱（red、yellow、green、gray 會有圓點）、文字、說明（可以沒有）
// 輸出：做好的元件
function makeNote(level, text, detail = "") {
    if (detail === "") {
        return makeElement("p", `note ${level}`, text);
    }
    const note = makeElement("details", `note ${level}`);
    const summary = makeElement("summary", "", text);
    summary.append(makeElement("span", "help-mark", "？"));
    note.append(summary, makeElement("p", "", detail));
    return note;
}

// 動作：依貓咪的體態，選出要顯示的提醒
// 輸入：全部的答案、選到的全部產品、建議的乾糧總公克數
// 輸出：提醒清單，交給 drawResult 放進卡片
function getReminders(answers, foods, totalDryGrams) {
    const reminders = [];
    const isOverweight = answers.body_score >= 6;
    if (answers.body_score <= 3) {
        reminders.push(makeNote("", "過瘦可能與疾病相關，建議讓獸醫師進行更精確的評估。"));
    } else if (isOverweight && answers.age_group === "kitten") {
        reminders.push(makeNote("", "成長期不建議減重。若想控制體重，請詢問獸醫師。"));
    } else if (isOverweight && foods.some((food) => food.is_prescription)) {
        reminders.push(makeNote("", "處方糧的份量調整，請依照獸醫師的指示。"));
    } else if (isOverweight) {
        reminders.push(makeNote("",
            "逐漸減量，每次減量約 10%。每 2～4 週量一次體重，瘦太快可能引發脂肪肝。",
            "每週減少體重的 0.5～2% 比較安全。"));
        // 現在吃得比建議多，才需要減；一次減 10%，但不會減到比建議還少
        const extraGrams = (answers.current_dry_grams || 0) - totalDryGrams;
        if (extraGrams > 0) {
            const cutGrams = Math.min(answers.current_dry_grams * 0.1, extraGrams);
            reminders.push(makeNote("", `每次約減少 ${Math.max(1, Math.round(cutGrams))} 公克乾糧。`));
        }
    }
    reminders.push(makeNote("", "每隻貓的代謝不同，這是參考份量。換食後請觀察體重，再慢慢調整。"));
    return reminders;
}

// 動作：找出一款產品的燈號和全部說明
// 輸入：一款產品、是不是幼貓、風險成分清單
// 輸出：做好的每一行，最嚴重的在最上面
function getProductNotes(product, isKitten, riskIngredients) {
    const risks = findRisks(product.ingredients_text, riskIngredients);
    const lowNutrients = findLowNutrients(product, isKitten);
    const notes = [];

    // 1. 綠燈
    if (chooseLight(risks, lowNutrients) === "green") {
        notes.push(makeNote("green", "目前無危險成分",
            "依據歐盟法規（2021/2090 號 & 2022/1375 號）判斷，目前無危險成分"));
    }

    // 2. 紅燈成分、黃燈營養、灰色成分
    const riskNotes = risks.map((risk) => {
        let detail = risk.description;
        if (risk.risk_level === "red" && product.is_prescription) {
            detail += "使用處方罐頭請先和獸醫師討論，請勿自行停用。";
        }
        return makeNote(risk.risk_level, `${risk.name_zh}：${risk.reason}`, detail);
    });
    const redCount = risks.filter((risk) => risk.risk_level === "red").length;
    const catName = isKitten ? "幼貓" : "成貓";
    const lowNotes = lowNutrients.map((low) => makeNote("yellow", `${low.name}偏低`,
        `扣掉水分後，這款${low.name}是 ${low.percent}%。`
        + `美國飼料管理協會（AAFCO）的${catName}標準是至少 ${low.standard}%。`));
    notes.push(...riskNotes.slice(0, redCount), ...lowNotes);
    if (product.is_prescription) {
        notes.push(makeNote("gray", "這是處方糧，請依照獸醫師的指示餵食。"));
    }
    notes.push(...riskNotes.slice(redCount));

    // 3. 碳水
    const carbPercent = calculateCarbPercent(product);
    if (carbPercent === null) {
        notes.push(makeNote("gray", "缺乏灰分數值，無法計算碳水含量。",
            "要有「灰分」才能計算，可以詢問品牌客服。"));
    } else {
        if (product.fiber_pct === null) {
            notes.push(makeNote("gray", `碳水：最多約佔熱量 ${carbPercent}%`,
                "包裝未標示纖維含量，此為推算的最高值。"));
        }
        if (carbPercent > CARB_REMINDER_PERCENT) {
            notes.push(makeNote("gray", "碳水偏高，糖尿病貓請留意",
                `這款約 ${carbPercent}% 的熱量來自碳水。`
                + "美國動物醫院協會（AAHA）建議糖尿病貓約 12% 以下。"));
        }
    }

    // 4. 推算的熱量、查詢日期
    if (product.kcal_is_estimated) {
        notes.push(makeNote("gray", `${Math.round(product.kcal_per_100g)} 大卡／100 公克（推算）`,
            "官方無標示明確熱量，此熱量依據營養成分推算。"));
    }
    const checkedDate = product.source_checked_date.replaceAll("-", "/");
    notes.push(makeElement("p", "checked-date", `查詢日期：${checkedDate}。成分以包裝標示為準。`));
    return notes;
}

// 動作：畫整個結果頁：份量、提醒、每款產品的燈號
// 輸入：放內容的元件、全部的答案、產品清單、風險成分清單（都來自 app.js）
function drawResult(content, answers, products, riskIngredients) {
    // 1. 用產品編號，找回選到的產品
    const findProduct = (id) => products.find((product) => product.product_id === id);
    const dryFoods = answers.dry_food_ids.map(findProduct);
    const wetFood = findProduct((answers.wet_food_ids || [])[0]);
    const foods = wetFood === undefined ? dryFoods : [wetFood, ...dryFoods];

    // 2. 份量和提醒
    content.replaceChildren();
    const totalDryGrams = drawPortions(content, answers, dryFoods, wetFood);
    const reminderCard = makeElement("section", "card");
    reminderCard.append(...getReminders(answers, foods, totalDryGrams));
    content.append(reminderCard);

    // 3. 每款產品一張卡片
    for (const food of foods) {
        const card = makeElement("section", "card");
        card.append(makeElement("h2", "", food.product_name));
        card.append(...getProductNotes(food, answers.age_group === "kitten", riskIngredients));
        content.append(card);
    }
}
