
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

tables = {
    "users": "user_id",
    "food_items": "food_id",
    "diet_plans": "plan_id",
    "meals": "meal_id",
    "meal_foods": "meal_food_id",
    "weight_logs": "weight_id"
}

print("\n========== ID SEQUENCE CHECK ==========")

for table, column in tables.items():
    cur.execute("""
        SELECT column_default, is_identity
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = %s
          AND column_name = %s;
    """, (table, column))

    result = cur.fetchone()
    print(f"{table}.{column}: {result}")

cur.close()
conn.close()
