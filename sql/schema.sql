-- 貓咪精準混糧系統：建立 8 張表（MySQL 8.4）
-- 用途：在空的資料庫重新建立全部的表；已經建好的資料庫不需要再執行
-- 注意：這份檔案不會刪除任何表，表已存在時會停在錯誤 1050

-- 步驟 1：建立並切換到專案資料庫
CREATE DATABASE IF NOT EXISTS cat_food CHARACTER SET utf8mb4;
USE cat_food;

-- 步驟 2：依外鍵順序建表，被指向的表先建

-- 動作：建立品牌表，每個品牌一列
-- 交給誰：products、brand_incidents 用 brand_id 找到品牌
CREATE TABLE brands (
    brand_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
    brand_name VARCHAR(100) NOT NULL,
    PRIMARY KEY (brand_id),
    UNIQUE KEY uq_brands_brand_name (brand_name)
);

-- 動作：建立成分表，每種成分一列
-- 交給誰：成分別名、風險成分、產品成分對照用 ingredient_id 找到成分
CREATE TABLE ingredients (
    ingredient_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name_zh       VARCHAR(100) NOT NULL,
    name_en       VARCHAR(150) NULL,
    PRIMARY KEY (ingredient_id),
    UNIQUE KEY uq_ingredients_name_zh (name_zh)
);

-- 動作：建立產品表，每款貓糧一列
-- 資料從哪來：brand_id 來自 brands；其他欄位來自官網或包裝
-- 交給誰：Python 讀取後匯出 products.json，給網頁使用
CREATE TABLE products (
    -- 1. 這是哪一款
    product_id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    brand_id            INT UNSIGNED NOT NULL,
    product_name        VARCHAR(150) NOT NULL,
    food_type           ENUM('dry', 'wet') NOT NULL,
    prescription_type   VARCHAR(200) NULL,

    -- 2. 熱量：照抄原始標示，每 100 克熱量由 MySQL 換算；包裝沒標、用公式推算的要標記
    original_kcal_value DECIMAL(8,2) NOT NULL,
    original_kcal_unit  ENUM('kcal/100g', 'kcal/kg', 'kcal/can') NOT NULL,
    can_weight_g        DECIMAL(6,1) NULL,
    kcal_per_100g       DECIMAL(6,2) GENERATED ALWAYS AS (
        CASE original_kcal_unit
            WHEN 'kcal/100g' THEN original_kcal_value
            WHEN 'kcal/kg'   THEN original_kcal_value / 10
            WHEN 'kcal/can'  THEN original_kcal_value / can_weight_g * 100
        END
    ) STORED,
    kcal_is_estimated   BOOLEAN NOT NULL DEFAULT FALSE,

    -- 3. 營養成分（%）：纖維、灰分沒標示就留空，不填 0
    protein_pct         DECIMAL(5,2) NOT NULL,
    fat_pct             DECIMAL(5,2) NOT NULL,
    moisture_pct        DECIMAL(5,2) NOT NULL,
    fiber_pct           DECIMAL(5,2) NULL,
    ash_pct             DECIMAL(5,2) NULL,

    -- 4. 原文與出處：source_url 只放產品網址，文字說明放 source_note
    ingredients_text    TEXT NOT NULL,
    completeness_claim  VARCHAR(200) NULL,
    source_url          VARCHAR(500) NULL,
    source_note         VARCHAR(500) NULL,
    source_checked_date DATE NOT NULL,
    updated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP,

    -- 5. 規則：擋掉重複、不存在的品牌、不合理的數字
    PRIMARY KEY (product_id),
    UNIQUE KEY uq_products_brand_product (brand_id, product_name),
    CONSTRAINT fk_products_brand
        FOREIGN KEY (brand_id) REFERENCES brands (brand_id),
    CONSTRAINT chk_products_kcal CHECK (original_kcal_value > 0),
    CONSTRAINT chk_products_can_weight CHECK (
        (food_type = 'dry' AND can_weight_g IS NULL)
        OR (food_type = 'wet' AND can_weight_g IS NOT NULL AND can_weight_g > 0)
    ),
    CONSTRAINT chk_products_nutrition CHECK (
        protein_pct BETWEEN 0 AND 100
        AND fat_pct BETWEEN 0 AND 100
        AND moisture_pct BETWEEN 0 AND 100
        AND fiber_pct BETWEEN 0 AND 100
        AND ash_pct BETWEEN 0 AND 100
    )
);

-- 動作：建立成分別名表，一種成分可以有很多列
-- 資料從哪來：ingredient_id 來自 ingredients
-- 交給誰：Python 和網頁用 alias_name 比對成分表原文
CREATE TABLE ingredient_aliases (
    alias_id      INT UNSIGNED NOT NULL AUTO_INCREMENT,
    ingredient_id INT UNSIGNED NOT NULL,
    alias_name    VARCHAR(150) NOT NULL,
    match_mode    ENUM('contains', 'exact') NOT NULL DEFAULT 'contains',
    PRIMARY KEY (alias_id),
    UNIQUE KEY uq_ingredient_aliases_alias_name (alias_name),
    CONSTRAINT fk_ingredient_aliases_ingredient
        FOREIGN KEY (ingredient_id) REFERENCES ingredients (ingredient_id)
);

-- 動作：建立風險成分表，只收有疑慮的成分
-- 資料從哪來：ingredient_id 來自 ingredients；說明來自法規和文獻
-- 交給誰：成分檢測用 risk_level 決定顯示紅燈或灰色說明
CREATE TABLE risk_ingredients (
    ingredient_id     INT UNSIGNED NOT NULL,
    risk_level        ENUM('red', 'gray') NOT NULL,
    reason            VARCHAR(300) NOT NULL,
    legal_basis       VARCHAR(300) NULL,
    description       VARCHAR(1000) NOT NULL,
    ingestion_effects VARCHAR(1000) NOT NULL,
    source_url        VARCHAR(500) NOT NULL,
    PRIMARY KEY (ingredient_id),
    CONSTRAINT fk_risk_ingredients_ingredient
        FOREIGN KEY (ingredient_id) REFERENCES ingredients (ingredient_id)
);

-- 動作：建立品牌食安事件表，每個事件一列
-- 資料從哪來：brand_id 來自 brands；事件內容來自政府公告或新聞
-- 交給誰：檢測廠商紅燈時，用日期和三個是非欄位判斷
CREATE TABLE brand_incidents (
    incident_id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
    brand_id            INT UNSIGNED NOT NULL,
    product_keyword     VARCHAR(100) NULL,
    event_summary       VARCHAR(300) NOT NULL,
    event_date          DATE NOT NULL,
    involves_cat_staple BOOLEAN NOT NULL,
    government_action   BOOLEAN NOT NULL,
    improvement_stated  BOOLEAN NOT NULL,
    source_url          VARCHAR(500) NOT NULL,
    PRIMARY KEY (incident_id),
    CONSTRAINT fk_brand_incidents_brand
        FOREIGN KEY (brand_id) REFERENCES brands (brand_id)
);

-- 動作：建立產品成分對照表，記錄哪款產品有哪些成分
-- 資料從哪來：product_id 來自 products；ingredient_id 來自 ingredients
-- 交給誰：成分檢測和成分順序比對
CREATE TABLE product_ingredients (
    product_id    INT UNSIGNED NOT NULL,
    component     ENUM('main', 'supplement') NOT NULL DEFAULT 'main',
    ingredient_id INT UNSIGNED NOT NULL,
    sort_order    SMALLINT UNSIGNED NOT NULL,
    PRIMARY KEY (product_id, component, ingredient_id),
    UNIQUE KEY uq_product_ingredients_sort_order (product_id, component, sort_order),
    CONSTRAINT fk_product_ingredients_product
        FOREIGN KEY (product_id) REFERENCES products (product_id),
    CONSTRAINT fk_product_ingredients_ingredient
        FOREIGN KEY (ingredient_id) REFERENCES ingredients (ingredient_id)
);

-- 動作：建立系統異動紀錄表，每次動作一列
-- 資料從哪來：Python 新增、修改、退回、匯出資料時寫入
-- 交給誰：出問題時，用來查什麼時候動了哪一筆
CREATE TABLE system_audit_logs (
    log_id     INT UNSIGNED NOT NULL AUTO_INCREMENT,
    action     ENUM('INSERT', 'UPDATE', 'DELETE', 'REJECT', 'EXPORT') NOT NULL,
    table_name VARCHAR(50) NOT NULL,
    record_key VARCHAR(200) NULL,
    detail     VARCHAR(500) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (log_id)
);

-- 步驟 3：確認結果，應該列出 8 張表
SHOW TABLES;
