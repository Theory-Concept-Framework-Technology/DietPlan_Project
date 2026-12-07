
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

cur.execute("""
    SELECT
        food_id,
        food_name,
        calories,
        protein_g,
        carbs_g,
        fats_g,
        category
    FROM food_items
    WHERE category IS NULL
""")

rows = cur.fetchall()

print("\n========== NULL FOOD CATEGORY ==========")

for row in rows:
    print(row)

print("\nTotal NULL records:", len(rows))

cur.close()
conn.close()
