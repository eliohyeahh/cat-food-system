"""把 MySQL 的 cat_food 備份成一個 .sql 檔，換電腦或資料庫壞掉時可以還原。"""
from datetime import date

from export_products import PROJECT_FOLDER, connect_database

SCHEMA_PATH = PROJECT_FOLDER / "sql" / "schema.sql"

# 要備份的表和排序用的欄位；被別張表指向的要先放，還原時才找得到
TABLES = {
    "brands": "brand_id",
    "ingredients": "ingredient_id",
    "products": "product_id",
    "ingredient_aliases": "alias_id",
    "risk_ingredients": "ingredient_id",
    "brand_incidents": "incident_id",
    "product_ingredients": "product_id, component, sort_order",
}
# 不寫進備份的欄位：還原時 MySQL 會自己算熱量、自己填修改時間
SKIPPED_COLUMNS = {"kcal_per_100g", "updated_at"}


# 動作：讀出一張表的全部資料
# 輸入：資料庫連線、表的名字（來自 TABLES）
# 輸出：清單，每一列是一個 dict
def fetch_rows(connection, table_name):
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT * FROM {table_name} ORDER BY {TABLES[table_name]}")
        return cursor.fetchall()


# 動作：把一張表的資料寫成 INSERT
# 輸入：資料庫連線（用來處理引號）、表的名字、資料（來自 fetch_rows）
# 輸出：一段 SQL 文字；空的表只寫註解
def build_insert(connection, table_name, rows):
    if not rows:
        return f"-- {table_name}：目前沒有資料\n"
    columns = [name for name in rows[0] if name not in SKIPPED_COLUMNS]
    lines = []
    for row in rows:
        # escape 會加上引號，並處理文字裡的單引號，例如 Hill's
        values = ", ".join(connection.escape(row[name]) for name in columns)
        lines.append(f"({values})")
    return (f"-- {table_name}：{len(rows)} 筆\n"
            f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES\n"
            + ",\n".join(lines) + ";\n")


# 動作：照順序做完整個備份
def main():
    today = date.today().isoformat()
    backup_path = PROJECT_FOLDER / "sql" / f"cat_food_完整備份_{today}.sql"

    # 1. 建表的部分直接用 schema.sql
    schema = SCHEMA_PATH.read_text(encoding="utf-8").split("-- 步驟 3")[0]
    parts = [
        f"-- cat_food 完整備份，日期：{today}\n"
        "-- 用途：在沒有 cat_food 的 MySQL 執行，就能全部還原\n"
        "-- 沒有包含：system_audit_logs 的紀錄、產品的修改時間\n"
        "SET NAMES utf8mb4;\n",
        schema,
        "-- 步驟 3：放回資料\n",
    ]

    # 2. 一張表一張表寫成 INSERT
    connection = connect_database()
    try:
        for table_name in TABLES:
            rows = fetch_rows(connection, table_name)
            parts.append(build_insert(connection, table_name, rows))
            print(f"{table_name}：{len(rows)} 筆")
    finally:
        connection.close()

    # 3. 全部讀完才寫檔，中途出錯就不會留下半份備份
    backup_path.write_text("\n".join(parts), encoding="utf-8")
    print(f"備份完成：{backup_path.name}")


if __name__ == "__main__":
    main()
