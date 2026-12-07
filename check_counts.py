
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

tables = [
    "users",
    "food_items",
    "diet_plans",
    "meals",
    "meal_foods",
    "weight_logs"
]

print("\n========== TABLE RECORD COUNTS ==========")

for table in tables:
    cur.execute(f"SELECT COUNT(*) FROM public.{table}")
    count = cur.fetchone()[0]
    print(f"{table:<15} : {count:>10,}")

cur.close()
conn.close()
