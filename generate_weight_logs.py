
import os
import random
from datetime import date, datetime, time, timedelta, timezone

import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

load_dotenv()
random.seed(42)

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

try:
    # 1. Fetch users and their current weights
    cur.execute("""
        SELECT user_id, current_weight_kg
        FROM users
        ORDER BY user_id
    """)

    users = cur.fetchall()

    print("Existing users:", len(users))

    if len(users) != 1000:
        raise Exception("Expected exactly 1000 users.")

    # 2. Get each user's latest diet plan goal
    cur.execute("""
        SELECT DISTINCT ON (user_id)
            user_id, goal
        FROM diet_plans
        ORDER BY user_id, created_at DESC, plan_id DESC
    """)

    goals = {
        user_id: goal
        for user_id, goal in cur.fetchall()
    }

    # 3. Prevent duplicate generation
    cur.execute("SELECT COUNT(*) FROM weight_logs")
    existing = cur.fetchone()[0]

    if existing > 0:
        raise Exception(
            f"weight_logs already contains {existing} records."
        )

    logs_data = []
    today = date.today()

    # 4. Generate 15 records per user
    for user_id, current_weight in users:

        if current_weight is None or current_weight <= 0:
            raise Exception(
                f"Invalid current weight for user {user_id}"
            )

        goal = goals.get(user_id, "maintenance")

        if goal == "weight_loss":
            starting_difference = random.uniform(2, 5)

        elif goal == "weight_gain":
            starting_difference = -random.uniform(2, 5)

        else:
            starting_difference = random.uniform(-1.5, 1.5)

        starting_weight = float(current_weight) + starting_difference

        for i in range(15):

            progress = i / 14

            # Gradual movement towards current weight
            weight = (
                starting_weight
                + (float(current_weight) - starting_weight) * progress
            )

            # Small measurement variation
            if i != 14:
                weight += random.uniform(-0.25, 0.25)

            # Latest record matches users.current_weight_kg
            else:
                weight = float(current_weight)

            weight = round(weight, 2)

            recorded_date = today - timedelta(days=(14 - i) * 14)

            recorded_at = datetime.combine(
                recorded_date,
                time(8, 0),
                tzinfo=timezone.utc
            )

            logs_data.append((
                user_id,
                weight,
                recorded_at
            ))

    print("Prepared weight logs:", len(logs_data))

    # 5. Insert in batches
    execute_values(
        cur,
        """
        INSERT INTO weight_logs
        (user_id, weight_kg, recorded_at)
        VALUES %s
        """,
        logs_data,
        page_size=1000
    )

    conn.commit()

    # 6. Verify
    cur.execute("SELECT COUNT(*) FROM weight_logs")
    total = cur.fetchone()[0]

    print("\n========== WEIGHT LOG GENERATION ==========")
    print("Users:", len(users))
    print("Logs per user: 15")
    print("Expected records:", len(logs_data))
    print("Inserted records:", total)

except Exception as e:
    conn.rollback()
    print("\nERROR:", e)
    print("Transaction rolled back.")

finally:
    cur.close()
    conn.close()
