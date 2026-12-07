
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
    # Fetch existing users
    cur.execute("SELECT user_id FROM users ORDER BY user_id")
    user_ids = [row[0] for row in cur.fetchall()]

    print("Existing users:", len(user_ids))

    if len(user_ids) != 1000:
        raise Exception("Expected exactly 1000 users. Stopping.")

    # Prevent duplicate plans
    cur.execute("SELECT COUNT(*) FROM diet_plans")
    existing_plans = cur.fetchone()[0]

    if existing_plans > 0:
        raise Exception("Diet plans already exist. Stopping.")

    plans_data = []
    today = date.today()

    goals = ["weight_loss", "weight_gain", "maintenance"]

    for user_id in user_ids:
        for _ in range(2):

            goal = random.choice(goals)

            if goal == "weight_loss":
                calories = random.randint(1500, 2100)
                target_weight = round(random.uniform(50, 80), 1)

            elif goal == "weight_gain":
                calories = random.randint(2300, 3000)
                target_weight = round(random.uniform(65, 100), 1)

            else:
                calories = random.randint(1800, 2500)
                target_weight = round(random.uniform(55, 90), 1)

            start_date = today - timedelta(
                days=random.randint(0, 90)
            )

            duration = random.choice([30, 60, 90])
            end_date = start_date + timedelta(days=duration)

            plans_data.append((
                user_id,
                goal,
                calories,
                target_weight,
                start_date,
                end_date
            ))

    result = execute_values(
        cur,
        """
        INSERT INTO diet_plans
        (user_id, goal, daily_calories,
         target_weight_kg, start_date, end_date)
        VALUES %s
        RETURNING plan_id
        """,
        plans_data,
        fetch=True
    )

    plan_ids = [row[0] for row in result]

    conn.commit()

    print("\n========== PLAN GENERATION ==========")
    print("Users:", len(user_ids))
    print("Plans generated:", len(plan_ids))

except Exception as e:
    conn.rollback()
    print("ERROR:", e)
    print("Transaction rolled back.")

finally:
    cur.close()
    conn.close()
