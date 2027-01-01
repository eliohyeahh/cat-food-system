"""把 MySQL 的產品和風險成分匯出成兩個 JSON，給網頁和檢測程式使用。"""
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

import pymysql
from dotenv import load_dotenv

# 這個檔案在 scripts 裡，往上兩層就是專案資料夾
PROJECT_FOLDER = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = PROJECT_FOLDER / "products.json"
RISKS_PATH = PROJECT_FOLDER / "risk_ingredients.json"


# 動作：用 .env 的設定連上 MySQL
# 輸入：無（設定從 .env 來）
# 輸出：資料庫連線，交給後面的查詢使用
def connect_database():
    load_dotenv(PROJECT_FOLDER / ".env")
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


# 動作：讀出所有產品，並用 JOIN 查出品牌名稱
# 輸入：資料庫連線（來自 connect_database）
# 輸出：產品清單，每款產品是一個 dict
def fetch_products(connection):
    sql = """
        SELECT brands.brand_name, products.*
        FROM products
        JOIN brands ON brands.brand_id = products.brand_id
        ORDER BY products.product_id
    """
    with connection.cursor() as cursor:
        cursor.execute(sql)
        return cursor.fetchall()


# 動作：讀出一款產品的成分，罐頭和營養粉各自照順序排
# 輸入：資料庫連線、產品編號（來自 fetch_products）
# 輸出：成分清單，交給下一步放進產品裡
def fetch_ingredients(connection, product_id):
    sql = """
        SELECT product_ingredients.component,
               product_ingredients.sort_order,
               ingredients.name_zh
        FROM product_ingredients
        JOIN ingredients
            ON ingredients.ingredient_id = product_ingredients.ingredient_id
        WHERE product_ingredients.product_id = %s
        ORDER BY product_ingredients.component, product_ingredients.sort_order
    """
    with connection.cursor() as cursor:
        cursor.execute(sql, (product_id,))
        return cursor.fetchall()


# 動作：讀出風險成分，並附上每種成分要比對的字
# 輸入：資料庫連線
# 輸出：風險成分清單，交給 write_json 寫成檔案
def fetch_risk_ingredients(connection):
    risk_sql = """
        SELECT ingredients.name_zh, risk_ingredients.*
        FROM risk_ingredients
        JOIN ingredients
            ON ingredients.ingredient_id = risk_ingredients.ingredient_id
        ORDER BY risk_ingredients.risk_level, risk_ingredients.ingredient_id
    """
    word_sql = """
        SELECT alias_name, match_mode
        FROM ingredient_aliases
        WHERE ingredient_id = %s
        ORDER BY alias_id
    """
    with connection.cursor() as cursor:
        # 1. 先讀出全部的風險成分
        cursor.execute(risk_sql)
        risks = cursor.fetchall()
        # 2. 再一種一種找出要比對的字
        for risk in risks:
            cursor.execute(word_sql, (risk["ingredient_id"],))
            risk["match_words"] = cursor.fetchall()
    return risks


# 動作：把 JSON 不認得的東西翻譯成它看得懂的
# 輸入：一個值，例如 Decimal('118.15')
# 輸出：小數變成一般數字，日期變成文字
def convert_for_json(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"無法轉成 JSON：{type(value)}")


# 動作：把成分放進產品，並標示是不是處方糧
# 輸入：資料庫連線
# 輸出：完整的產品清單，交給下一步寫成檔案
def build_export_data(connection):
    products = fetch_products(connection)
    for product in products:
        product["is_prescription"] = product["prescription_type"] is not None
        product["kcal_is_estimated"] = bool(product["kcal_is_estimated"])
        product["ingredients"] = fetch_ingredients(connection, product["product_id"])
    return products


# 動作：把清單寫成 JSON 檔案
# 輸入：清單、要存的位置
# 輸出：專案資料夾裡的 JSON 檔，交給網頁和檢測程式讀取
def write_json(rows, output_path):
    text = json.dumps(rows, ensure_ascii=False, indent=2, default=convert_for_json)
    output_path.write_text(text + "\n", encoding="utf-8")


# 動作：在 system_audit_logs 記下這次匯出
# 輸入：資料庫連線、匯出的表、匯出的說明
# 輸出：無（MySQL 會多一列紀錄）
def log_export(connection, table_name, detail):
    sql = """
        INSERT INTO system_audit_logs (action, table_name, detail)
        VALUES ('EXPORT', %s, %s)
    """
    with connection.cursor() as cursor:
        cursor.execute(sql, (table_name, detail))
    connection.commit()


# 動作：照順序執行整個匯出流程
def main():
    connection = connect_database()
    try:
        # 1. 產品
        products = build_export_data(connection)
        write_json(products, PRODUCTS_PATH)
        log_export(connection, "products", f"匯出 {len(products)} 款產品")
        print(f"匯出完成：{len(products)} 款產品")

        # 2. 風險成分
        risks = fetch_risk_ingredients(connection)
        write_json(risks, RISKS_PATH)
        log_export(connection, "risk_ingredients", f"匯出 {len(risks)} 種風險成分")
        print(f"匯出完成：{len(risks)} 種風險成分")
    finally:
        connection.close()


if __name__ == "__main__":
    main()