// 全部的題目都放在這裡，由上往下就是提問的順序。
// id：答案存檔時的名字　type：要畫哪一種畫面
// optional：可以略過　showWhen：符合條件才問（沒寫就是一定會問）
const QUESTIONS = [
    {
        id: "age_group", type: "choice", title: "貓咪幾歲？",
        options: [
            { value: "kitten", label: "未滿 1 歲" },
            { value: "adult", label: "1～6 歲" },
            { value: "mature", label: "7～10 歲" },
            { value: "senior", label: "11 歲以上" },
        ],
    },
    {
        id: "is_neutered", type: "choice", title: "貓咪結紮了嗎？",
        options: [
            { value: true, label: "已結紮" },
            { value: false, label: "未結紮" },
        ],
        showWhen: (answers) => answers.age_group === "adult",
    },
    { id: "weight_kg", type: "number", title: "貓咪現在幾公斤？" },
    {
        id: "body_score", type: "body", title: "哪張圖最像你的貓咪？",
        hint: "不確定可以略過", optional: true,
    },
    {
        id: "ideal_weight_kg", type: "number", title: "貓咪的理想體重是幾公斤？",
        showWhen: (answers) => answers.body_score >= 6 && answers.age_group !== "kitten",
    },
    {
        id: "dry_food_ids", type: "product", title: "貓咪吃哪些乾糧？",
        hint: "選 1～3 款", food_type: "dry", max_count: 3,
    },
    {
        id: "dry_ratios", type: "ratio", title: "每款乾糧各佔多少？",
        hint: "依重量，合計 100%",
        showWhen: (answers) => (answers.dry_food_ids || []).length >= 2,
    },
    {
        id: "wet_food_ids", type: "product", title: "會搭配罐頭嗎？",
        hint: "可以不選", food_type: "wet", max_count: 1, optional: true,
    },
    {
        id: "can_count", type: "choice", title: "一天吃幾罐？", hint: "0.5～3 罐",
        options: [0.5, 1, 1.5, 2, 2.5, 3].map((count) => ({ value: count, label: `${count} 罐` })),
        showWhen: (answers) => (answers.wet_food_ids || []).length === 1,
    },
    {
        id: "current_dry_grams", type: "number", title: "現在一天吃幾公克乾糧？",
        hint: "不確定可以略過", optional: true,
    },
];

// 動作：挑出這隻貓需要回答的題目
// 輸入：目前的答案
// 輸出：題目清單，交給 app.js 決定上一題和下一題
function getVisibleQuestions(answers) {
    return QUESTIONS.filter((question) => !question.showWhen || question.showWhen(answers));
}

// 動作：檢查這一題的答案
// 輸入：題目、全部的答案
// 輸出：錯誤提示；沒有問題就是空字串
function checkAnswer(question, answers) {
    const value = answers[question.id];

    // 1. 可以略過的題目，沒填就通過
    const isEmpty = value === undefined || (Array.isArray(value) && value.length === 0);
    if (isEmpty && question.optional) {
        return "";
    }

    // 2. 其他題目各有自己的規則
    if (question.id === "weight_kg" && !(value >= 0.3 && value <= 18)) {
        return "請輸入 0.3～18 公斤";
    }
    if (question.id === "ideal_weight_kg") {
        if (!(value >= 0.3 && value <= 18)) {
            return "請輸入 0.3～18 公斤";
        }
        if (value >= answers.weight_kg) {
            return "理想體重公斤數需低於目前體重";
        }
    }
    if (question.id === "dry_food_ids" && isEmpty) {
        return "請至少選 1 款乾糧";
    }
    if (question.id === "current_dry_grams" && !(value > 0)) {
        return "請輸入大於 0 的數字";
    }
    return "";
}
