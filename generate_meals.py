
import os
import random
from datetime import date, timedelta

import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

load_dotenv()
random.seed(42)

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

try:
    # Fetch existing diet plans
    cur.execute("""
        SELECT plan_id, start_date, end_date
        FROM diet_plans
        ORDER BY plan_id
    """)

    plans = cur.fetchall()

    print("Existing diet plans:", len(plans))

    if len(plans) != 2000:
        raise Exception("Expected 2000 diet plans. Stopping.")

    # Check whether meals already exist
    cur.execute("SELECT COUNT(*) FROM meals")
    existing = cur.fetchone()[0]

    if existing > 0:
        raise Exception(
            f"Meals already exist: {existing}. Stopping."
        )

    meal_types = [
        "breakfast",
        "lunch",
        "dinner",
        "snack"
    ]

    meals_data = []

    for plan_id, start_date, end_date in plans:

        if not start_date or not end_date:
            raise Exception(
                f"Missing dates for plan_id {plan_id}"
            )

        # 10 meals for each diet plan
        for _ in range(10):

            total_days = (end_date - start_date).days

            meal_date = start_date + timedelta(
                days=random.randint(0, total_days)
            )

            meal_type = random.choice(meal_types)

            status = (
                "completed"
                if meal_date < date.today()
                else "planned"
            )

            meals_data.append((
                plan_id,
                meal_date,
                meal_type,
                status
            ))

    print("Meals prepared:", len(meals_data))

    # Insert in batches
    execute_values(
        cur,
        """
        INSERT INTO meals
        (plan_id, meal_date, meal_type, status)
        VALUES %s
        """,
        meals_data,
        page_size=1000
    )

    conn.commit()

    cur.execute("SELECT COUNT(*) FROM meals")
    total = cur.fetchone()[0]

    print("\n========== MEAL GENERATION ==========")
    print("Diet plans:", len(plans))
    print("Expected meals:", len(meals_data))
    print("Database meal count:", total)

except Exception as e:
    conn.rollback()
    print("\nERROR:", e)
    print("Transaction rolled back.")

finally:
    cur.close()
    conn.close()
