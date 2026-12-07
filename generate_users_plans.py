
import os
import random
from datetime import date, timedelta

import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from faker import Faker

load_dotenv()
fake = Faker("en_IN")

random.seed(42)
Faker.seed(42)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")

conn = psycopg2.connect(DATABASE_URL)
cur = conn.cursor()

try:
    # Safety check: don't accidentally generate duplicates
    tables = [
        "users",
        "diet_plans",
        "meals",
        "meal_foods",
        "weight_logs"
    ]

    for table in tables:
        cur.execute(f"SELECT COUNT(*) FROM public.{table}")
        count = cur.fetchone()[0]

        if count > 0:
            raise Exception(
                f"{table} already contains {count} records. "
                "Stopping to prevent duplicate generation."
            )

    print("Safety check passed.")

    # -------------------------
    # 1. GENERATE USERS
    # -------------------------

    users_data = []

    for i in range(1000):
        gender = random.choice(["Male", "Female", "Other"])

        height = round(random.uniform(150, 195), 1)
        weight = round(random.uniform(45, 110), 1)

        dob = fake.date_of_birth(
            minimum_age=18,
            maximum_age=65
        )

        email = f"diet_user_{i+1}@example.com"

        users_data.append((
            fake.name(),
            email,
            dob,
            gender,
            height,
            weight
        ))

    execute_values(
        cur,
        """
        INSERT INTO users
        (full_name, email, date_of_birth,
         gender, height_cm, current_weight_kg)
        VALUES %s
        RETURNING user_id
        """,
        users_data,
        fetch=True
    )

    user_ids = [
        row[0] for row in cur.fetchall()
    ]

    print(f"Users inserted: {len(user_ids)}")

    # -------------------------
    # 2. GENERATE DIET PLANS
    # -------------------------

    plans_data = []

    goals = [
        "weight_loss",
        "weight_gain",
        "maintenance"
    ]

    today = date.today()

    for user_id in user_ids:

        # Two plans per user
        for plan_number in range(2):

            goal = random.choice(goals)

            if goal == "weight_loss":
                calorie_target = random.randint(1500, 2100)
                target_weight = round(
                    random.uniform(50, 80), 1
                )

            elif goal == "weight_gain":
                calorie_target = random.randint(2300, 3000)
                target_weight = round(
                    random.uniform(65, 100), 1
                )

            else:
                calorie_target = random.randint(1800, 2500)
                target_weight = round(
                    random.uniform(55, 90), 1
                )

            start_date = today - timedelta(
                days=random.randint(0, 90)
            )

            duration = random.choice([30, 60, 90])
            end_date = start_date + timedelta(days=duration)

            plans_data.append((
                user_id,
                goal,
                calorie_target,
                target_weight,
                start_date,
                end_date
            ))

    execute_values(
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

    plan_ids = [
        row[0] for row in cur.fetchall()
    ]

    print(f"Diet plans inserted: {len(plan_ids)}")

    conn.commit()

    print("\n========== PHASE 1 COMPLETED ==========")
    print("Users       :", len(user_ids))
    print("Diet Plans  :", len(plan_ids))
    print("Database changes committed successfully.")

except Exception as e:
    conn.rollback()
    print("\nERROR:", e)
    print("All changes in this run have been rolled back.")

finally:
    cur.close()
    conn.close()
