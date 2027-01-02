// 每一種題目怎麼畫，都放在這裡。
// 每個 draw 函式都會拿到 saveAnswer 和 goNext，由 app.js 提供。

// 動作：做出一個網頁元件
// 輸入：標籤名稱、樣式名稱、文字
// 輸出：元件，交給下面的函式放進畫面
function makeElement(tag, className = "", text = "") {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    return element;
}

// 動作：畫選項題，點了就到下一題
// 輸入：放題目的區塊、題目、目前答案、兩個動作
function drawChoice(content, question, answers, saveAnswer, goNext) {
    const list = makeElement("div", "option-list");
    for (const option of question.options) {
        const isSelected = answers[question.id] === option.value;
        const button = makeElement("button", isSelected ? "selected" : "", option.label);
        button.addEventListener("click", () => {
            saveAnswer(option.value);
            goNext();
        });
        list.append(button);
    }
    content.append(list);
}

// 動作：畫數字題，打字時就存起來
function drawNumber(content, question, answers, saveAnswer, goNext) {
    const input = makeElement("input", "number-input");
    input.type = "number";
    input.inputMode = "decimal";
    input.step = "any";
    input.setAttribute("aria-label", question.title);
    input.value = answers[question.id] ?? "";
    input.addEventListener("input", () => {
        // 空白不能當成 0，要當成沒填
        saveAnswer(input.value === "" ? undefined : Number(input.value));
    });
    input.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            goNext();
        }
    });
    content.append(input);
}

// 動作：把 1～9 分變成文字
function getBodyLabel(score) {
    if (score <= 3) {
        return "偏瘦";
    }
    return score <= 5 ? "理想" : "偏重";
}

// 動作：畫 9 張體態圖，選圖就是選數字
function drawBody(content, question, answers, saveAnswer, goNext) {
    const grid = makeElement("div", "body-grid");
    for (let score = 1; score <= 9; score += 1) {
        const isSelected = answers.body_score === score;
        const button = makeElement("button", isSelected ? "selected" : "");
        const image = makeElement("img");
        image.src = `images/body-${score}.webp`;
        image.alt = "";
        button.append(image, makeElement("div", "", score), makeElement("div", "", getBodyLabel(score)));
        button.addEventListener("click", () => {
            saveAnswer(score);
            goNext();
        });
        grid.append(button);
    }
    content.append(grid);
}

// 動作：畫產品題，可以搜尋品牌或品名
// 輸入：多一個 products，來自 products.json
function drawProducts(content, question, answers, saveAnswer, products) {
    const search = makeElement("input", "search-input");
    search.type = "search";
    search.placeholder = "搜尋品牌或品名";
    search.setAttribute("aria-label", "搜尋品牌或品名");
    const list = makeElement("div", "option-list product-list");

    // 動作：點一下選取，再點一下取消
    function toggleProduct(productId) {
        const selectedIds = answers[question.id] || [];
        if (selectedIds.includes(productId)) {
            saveAnswer(selectedIds.filter((id) => id !== productId));
        } else if (question.max_count === 1) {
            saveAnswer([productId]);
        } else {
            saveAnswer([...selectedIds, productId]);
        }
        drawList();
    }

    // 動作：依搜尋文字重畫清單，已選的產品一直看得到
    function drawList() {
        const keyword = search.value.trim().toLowerCase();
        const selectedIds = answers[question.id] || [];
        const isFull = question.max_count > 1 && selectedIds.length >= question.max_count;
        const scrollTop = list.scrollTop;
        let lastBrand = "";
        list.replaceChildren();
        for (const product of products) {
            const isSelected = selectedIds.includes(product.product_id);
            const fullName = `${product.brand_name} ${product.product_name}`.toLowerCase();
            if (product.food_type !== question.food_type || !(isSelected || fullName.includes(keyword))) {
                continue;
            }
            if (product.brand_name !== lastBrand) {
                list.append(makeElement("h2", "", product.brand_name));
                lastBrand = product.brand_name;
            }
            const button = makeElement("button", isSelected ? "selected" : "", product.product_name);
            button.setAttribute("aria-pressed", isSelected);
            button.disabled = isFull && !isSelected;
            button.addEventListener("click", () => toggleProduct(product.product_id));
            list.append(button);
        }
        if (list.children.length === 0) {
            list.append(makeElement("p", "", "找不到這款產品"));
        }
        list.scrollTop = scrollTop;
    }

    search.addEventListener("input", drawList);
    content.append(search, list);
    drawList();
}

// 動作：畫比例題；最後一款自動補到 100%
function drawRatios(content, question, answers, saveAnswer, products) {
    const count = answers.dry_food_ids.length;
    const evenRatios = count === 2 ? [50, 50] : [34, 33, 33];
    if (answers.dry_ratios === undefined) {
        saveAnswer(evenRatios);
    }

    // 動作：改了其中一款，重新分配後面的款
    function changeRatio(index, value) {
        const ratios = [...answers.dry_ratios];
        ratios[index] = value;
        if (count === 3) {
            // 都改成 10% 一格，第二款要留至少 10% 給第三款
            ratios[0] = Math.floor(ratios[0] / 10) * 10;
            const most = 90 - ratios[0];
            ratios[1] = Math.min(Math.floor(ratios[1] / 10) * 10, most);
            ratios[2] = 100 - ratios[0] - ratios[1];
        } else {
            ratios[1] = 100 - ratios[0];
        }
        saveAnswer(ratios);
        drawRows();
    }

    // 動作：畫出每款的品名和比例
    function drawRows() {
        content.replaceChildren();
        const ratios = answers.dry_ratios;
        answers.dry_food_ids.forEach((productId, index) => {
            const product = products.find((item) => item.product_id === productId);
            const row = makeElement("div", "ratio-row");
            row.append(makeElement("span", "", product.product_name));
            if (index === count - 1) {
                row.append(makeElement("strong", "", `${ratios[index]}%`));
            } else {
                const select = makeElement("select");
                select.setAttribute("aria-label", product.product_name);
                // 前面的款先選，後面每款至少留 10%
                const used = index === 0 ? 0 : ratios[0];
                const most = 100 - used - 10 * (count - 1 - index);
                for (let value = 10; value <= most; value += 10) {
                    select.append(new Option(`${value}%`, value));
                }
                if (ratios[index] % 10 !== 0) {
                    select.append(new Option(`${ratios[index]}%`, ratios[index]));
                }
                select.value = ratios[index];
                select.addEventListener("change", () => changeRatio(index, Number(select.value)));
                row.append(select);
            }
            content.append(row);
        });
        if (count === 3) {
            const evenButton = makeElement("button", "", "34／33／33");
            evenButton.addEventListener("click", () => {
                saveAnswer(evenRatios);
                drawRows();
            });
            content.append(evenButton);
        }
    }
    drawRows();
}
