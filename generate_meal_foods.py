
import os
import random

import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

load_dotenv()
random.seed(42)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env")

conn = psycopg2.connect(DATABASE_URL)
cur = conn.cursor()

try:
    # 1. Fetch existing meals
    cur.execute("""
        SELECT meal_id
        FROM meals
        ORDER BY meal_id
    """)

    meals = [row[0] for row in cur.fetchall()]

    print("Existing meals:", len(meals))

    if len(meals) != 20000:
        raise Exception("Expected exactly 20000 meals.")

    # 2. Fetch existing food IDs
    cur.execute("""
        SELECT food_id
        FROM food_items
    """)

    food_ids = [row[0] for row in cur.fetchall()]

    print("Available food items:", len(food_ids))

    if len(food_ids) < 2:
        raise Exception("At least 2 food items are required.")

    # 3. Prevent duplicate generation
    cur.execute("SELECT COUNT(*) FROM meal_foods")
    existing = cur.fetchone()[0]

    if existing > 0:
        raise Exception(
            f"meal_foods already contains {existing} records."
        )

    # 4. Generate 2 food entries per meal
    meal_foods_data = []

    for meal_id in meals:

        selected_foods = random.sample(food_ids, 2)

        for food_id in selected_foods:

            quantity = random.choice([
                50, 75, 100, 125, 150, 200, 250
            ])

            meal_foods_data.append((
                meal_id,
                food_id,
                quantity
            ))

    print("Prepared meal-food records:", len(meal_foods_data))

    # 5. Insert records in batches
    execute_values(
        cur,
        """
        INSERT INTO meal_foods
        (meal_id, food_id, quantity_g)
        VALUES %s
        """,
        meal_foods_data,
        page_size=1000
    )

    conn.commit()

    # 6. Verify insertion
    cur.execute("SELECT COUNT(*) FROM meal_foods")
    total = cur.fetchone()[0]

    print("\n========== MEAL FOODS GENERATION ==========")
    print("Meals:", len(meals))
    print("Available foods:", len(food_ids))
    print("Expected records:", len(meal_foods_data))
    print("Inserted records:", total)

except Exception as e:
    conn.rollback()
    print("\nERROR:", e)
    print("Transaction rolled back.")

finally:
    cur.close()
    conn.close()
