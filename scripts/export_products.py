"""把 MySQL 的產品資料匯出成 products.json，給網頁使用。"""
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

import pymysql
from dotenv import load_dotenv

# 這個檔案在 scripts 裡，往上兩層就是專案資料夾
PROJECT_FOLDER = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_FOLDER / "products.json"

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

# 動作：把產品清單寫成 products.json
# 輸入：產品清單（來自 build_export_data）
# 輸出：專案資料夾裡的 products.json，交給網頁讀取
def write_json(products):
    text = json.dumps(products, ensure_ascii=False, indent=2, default=convert_for_json)
    OUTPUT_PATH.write_text(text + "\n", encoding="utf-8")

# 動作：在 system_audit_logs 記下這次匯出
# 輸入：資料庫連線、匯出的產品數量
# 輸出：無（MySQL 會多一列紀錄）
def log_export(connection, product_count):
    sql = """
        INSERT INTO system_audit_logs (action, table_name, detail)
        VALUES ('EXPORT', 'products', %s)
    """
    detail = f"匯出 {product_count} 款產品到 {OUTPUT_PATH.name}"
    with connection.cursor() as cursor:
        cursor.execute(sql, (detail,))
    connection.commit()

# 動作：照順序執行整個匯出流程
def main():
    connection = connect_database()
    try:
        products = build_export_data(connection)
        write_json(products)
        log_export(connection, len(products))
        print(f"匯出完成：{len(products)} 款產品")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
    