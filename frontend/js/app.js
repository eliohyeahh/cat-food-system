// products.json 的位置：從 frontend 往上一層
const PRODUCTS_URL = "../products.json";

// 動作：讀取 products.json
// 輸入：無
// 輸出：產品清單，交給 showPage 使用
async function loadProducts() {
    const response = await fetch(PRODUCTS_URL);
    if (!response.ok) {
        throw new Error(`讀不到產品資料：${response.status}`);
    }
    return response.json();
}

// 動作：把品牌和產品名稱放上網頁
// 輸入：一款產品（來自 loadProducts）
// 輸出：無（網頁的大標題會改變）
function showProductName(product) {
    const title = document.getElementById("product-name");
    title.textContent = `${product.brand_name}｜${product.product_name}`;
}

// 動作：把數字變成看得懂的文字，沒有資料時不能寫成 0
// 輸入：數字或 null、單位
// 輸出：例如「13.1%」或「包裝未標示」
function formatValue(value, unit) {
    if (value === null) {
        return "包裝未標示";
    }
    return `${value}${unit}`;
}

// 動作：在清單裡加一行字
// 輸入：清單的 id、要顯示的文字
// 輸出：無（網頁上多一行）
function addListItem(listId, text) {
    const item = document.createElement("li");
    item.textContent = text;
    document.getElementById(listId).append(item);
}

// 動作：列出熱量和營養成分
// 輸入：一款產品（來自 loadProducts）
// 輸出：無（「營養標示」下面多出 6 行）
function showNutrition(product) {
    const rows = [
        ["每 100 公克熱量", product.kcal_per_100g, " 大卡"],
        ["蛋白質", product.protein_pct, "%"],
        ["脂肪", product.fat_pct, "%"],
        ["水分", product.moisture_pct, "%"],
        ["纖維", product.fiber_pct, "%"],
        ["灰分", product.ash_pct, "%"],
    ];
    for (const [label, value, unit] of rows) {
        addListItem("nutrition-list", `${label}：${formatValue(value, unit)}`);
    }
}

// 動作：把罐頭和營養粉的成分分開列出
// 輸入：一款產品（來自 loadProducts），成分已由 Python 排好順序
// 輸出：無（兩個成分清單會有內容）
function showIngredients(product) {
    for (const ingredient of product.ingredients) {
        // component 是 main 或 supplement，剛好對應 index.html 裡的兩個 id
        const listId = `${ingredient.component}-ingredients`;
        addListItem(listId, ingredient.name_zh);
    }
}

// 動作：照順序執行整個流程，失敗時告訴使用者
async function showPage() {
    try {
        const products = await loadProducts();
        const product = products[0];
        showProductName(product);
        showNutrition(product);
        showIngredients(product);
    } catch (error) {
        console.error(error);
        document.getElementById("product-name").textContent = "資料讀取失敗，請稍後再試";
    }
}

showPage();