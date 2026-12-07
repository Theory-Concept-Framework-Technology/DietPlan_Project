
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

print("\n========== DATA AUDIT REPORT ==========")

# 1. Check record counts and NULL values
for table in tables:

    cur.execute(f'SELECT COUNT(*) FROM public."{table}"')
    total = cur.fetchone()[0]

    print(f"\nTable: {table}")
    print(f"Total Records: {total:,}")

    # Get all columns of the table
    cur.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = %s
        ORDER BY ordinal_position
    """, (table,))

    columns = [row[0] for row in cur.fetchall()]

    # Check NULL values column by column
    for column in columns:

        cur.execute(
            f'SELECT COUNT(*) FROM public."{table}" '
            f'WHERE "{column}" IS NULL'
        )

        null_count = cur.fetchone()[0]

        if null_count > 0:
            print(f"  {column} NULL values: {null_count}")

# 2. Check foreign key relationships
print("\n========== RELATIONSHIP CHECK ==========")

checks = {
    "Plans without users": """
        SELECT COUNT(*)
        FROM diet_plans dp
        LEFT JOIN users u ON dp.user_id = u.user_id
        WHERE u.user_id IS NULL
    """,

    "Meals without plans": """
        SELECT COUNT(*)
        FROM meals m
        LEFT JOIN diet_plans dp ON m.plan_id = dp.plan_id
        WHERE dp.plan_id IS NULL
    """,

    "Meal foods without meals": """
        SELECT COUNT(*)
        FROM meal_foods mf
        LEFT JOIN meals m ON mf.meal_id = m.meal_id
        WHERE m.meal_id IS NULL
    """,

    "Meal foods without food items": """
        SELECT COUNT(*)
        FROM meal_foods mf
        LEFT JOIN food_items f ON mf.food_id = f.food_id
        WHERE f.food_id IS NULL
    """,

    "Weight logs without users": """
        SELECT COUNT(*)
        FROM weight_logs wl
        LEFT JOIN users u ON wl.user_id = u.user_id
        WHERE u.user_id IS NULL
    """
}

for name, query in checks.items():

    cur.execute(query)
    result = cur.fetchone()[0]

    print(f"{name}: {result}")

# 3. Close database connection
cur.close()
conn.close()

print("\n========== AUDIT COMPLETED ==========")
