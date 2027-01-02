// 控制整個流程：現在在哪個畫面、上一題、下一題、存答案。
const PRODUCTS_URL = "../products.json";
const RISKS_URL = "../risk_ingredients.json";
const STORAGE_KEY = "cat-food-answers";

let products = [];       // 來自 products.json
let riskIngredients = []; // 來自 risk_ingredients.json
let answers = {};        // 使用者的答案
let currentId = "home";  // 現在的畫面：home、題目的 id，或 result

// 動作：用 id 找到網頁上的元件
function getElement(id) {
    return document.getElementById(id);
}

// 動作：把答案存在這個分頁，重新整理還在，關掉分頁就清除
function saveProgress() {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ answers, currentId }));
}

// 動作：讀回之前的答案
function loadProgress() {
    const saved = sessionStorage.getItem(STORAGE_KEY);
    if (saved !== null) {
        ({ answers, currentId } = JSON.parse(saved));
    }
}

// 動作：存一題的答案，並清掉已經不用問的題目
// 輸入：題目的 id、答案
function saveAnswer(questionId, value) {
    answers[questionId] = value;
    getElement("question-error").textContent = "";
    // 換了乾糧，原本的比例就不能用了
    if (questionId === "dry_food_ids") {
        delete answers.dry_ratios;
    }
    const visibleIds = getVisibleQuestions(answers).map((question) => question.id);
    for (const question of QUESTIONS) {
        if (!visibleIds.includes(question.id)) {
            delete answers[question.id];
        }
    }
    saveProgress();
}

// 動作：換到另一個畫面
// 輸入：home、題目的 id，或 result
function goTo(screenId) {
    currentId = screenId;
    saveProgress();
    showScreen();
}

// 動作：往前或往後一題
// 輸入：1 是下一題，-1 是上一題
function move(step) {
    const ids = ["home", ...getVisibleQuestions(answers).map((question) => question.id), "result"];
    goTo(ids[ids.indexOf(currentId) + step]);
}

// 動作：檢查答案，沒問題才到下一題
function goNext() {
    const question = QUESTIONS.find((item) => item.id === currentId);
    const error = checkAnswer(question, answers);
    getElement("question-error").textContent = error;
    if (error === "") {
        move(1);
    }
}

// 動作：略過這一題，原本填的答案也清掉
function skipQuestion() {
    saveAnswer(currentId, undefined);
    move(1);
}

// 動作：依題目種類，畫出現在這一題
function showQuestion(question) {
    // 1. 標題、說明和進度
    const visibleQuestions = getVisibleQuestions(answers);
    const position = visibleQuestions.indexOf(question) + 1;
    getElement("question-title").textContent = question.title;
    getElement("question-hint").textContent = question.hint || "";
    getElement("question-error").textContent = "";
    getElement("progress-bar").style.width = `${position / visibleQuestions.length * 100}%`;

    // 2. 按鈕：點選就會前進的題目，不需要「下一步」
    const isAutoNext = question.type === "choice" || question.type === "body";
    getElement("next-button").hidden = isAutoNext;
    getElement("next-button").textContent = position === visibleQuestions.length ? "看結果" : "下一步";
    getElement("skip-button").hidden = !question.optional;

    // 3. 題目內容，畫法在 screens.js
    const content = getElement("question-content");
    const save = (value) => saveAnswer(question.id, value);
    content.replaceChildren();
    if (question.type === "choice") {
        drawChoice(content, question, answers, save, goNext);
    } else if (question.type === "number") {
        drawNumber(content, question, answers, save, goNext);
    } else if (question.type === "body") {
        drawBody(content, question, answers, save, goNext);
    } else if (question.type === "product") {
        drawProducts(content, question, answers, save, products);
    } else if (question.type === "ratio") {
        drawRatios(content, question, answers, save, products);
    }
}

// 動作：三個畫面只顯示其中一個
function showScreen() {
    const question = QUESTIONS.find((item) => item.id === currentId);
    getElement("home-screen").hidden = currentId !== "home";
    getElement("question-screen").hidden = question === undefined;
    getElement("result-screen").hidden = currentId !== "result";
    if (question !== undefined) {
        showQuestion(question);
    }
    if (currentId === "result") {
        const dailyKcal = Math.round(calculateDailyKcal(answers));
        getElement("daily-kcal").textContent = `每天需求約 ${dailyKcal} 大卡`;
        drawResult(getElement("result-content"), answers, products, riskIngredients);
    }
    window.scrollTo(0, 0);
}

// 動作：讀取一個 JSON 檔案
// 輸入：檔案的位置
// 輸出：檔案裡的清單
async function loadJson(url) {
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`讀不到 ${url}：${response.status}`);
    }
    return response.json();
}

// 動作：讀取產品清單，交給題目和結果頁使用
async function loadProducts() {
    const allProducts = await loadJson(PRODUCTS_URL);
    // 同品牌排在一起，清單才不會重複出現品牌名
    return allProducts.sort((a, b) => a.brand_name.localeCompare(b.brand_name));
}

// 動作：網頁打開時，先準備資料和按鈕，再顯示畫面
async function startApp() {
    getElement("start-button").addEventListener("click", () => move(1));
    getElement("back-button").addEventListener("click", () => move(-1));
    getElement("result-back-button").addEventListener("click", () => move(-1));
    getElement("next-button").addEventListener("click", goNext);
    getElement("skip-button").addEventListener("click", skipQuestion);
    try {
        products = await loadProducts();
        riskIngredients = await loadJson(RISKS_URL);
        loadProgress();
        showScreen();
    } catch (error) {
        console.error(error);
        getElement("start-button").disabled = true;
        getElement("start-button").textContent = "資料讀取失敗，請稍後再試";
    }
}

startApp();
