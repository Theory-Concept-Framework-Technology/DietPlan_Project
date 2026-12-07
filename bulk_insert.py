
import os
import pandas as pd
import psycopg2

from dotenv import load_dotenv
from psycopg2.extras import execute_values

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Read generated CSV
df = pd.read_csv("vegetarian_food_data.csv")

print("CSV loaded successfully!")
print("Total records:", len(df))

# Validate data
required_columns = [
    "food_name", "category", "calories",
    "protein_g", "carbs_g", "fats_g",
    "fibre_g", "serving_size_g",
    "is_vegetarian", "data_source"
]

if not all(col in df.columns for col in required_columns):
    raise ValueError("Missing required columns!")

if df[required_columns].isnull().any().any():
    raise ValueError("Missing values found!")

if not df["is_vegetarian"].all():
    raise ValueError("Non-vegetarian records found!")

# Prepare records
records = list(
    df[required_columns].itertuples(index=False, name=None)
)

conn = psycopg2.connect(DATABASE_URL)
cursor = conn.cursor()

query = """
    INSERT INTO public.food_items (
        food_name, category, calories,
        protein_g, carbs_g, fats_g,
        fibre_g, serving_size_g,
        is_vegetarian, data_source
    )
    VALUES %s
"""

try:
    batch_size = 500

    for start in range(0, len(records), batch_size):
        batch = records[start:start + batch_size]

        execute_values(
            cursor,
            query,
            batch,
            page_size=batch_size
        )

        print(
            f"Inserted {min(start + batch_size, len(records))}"
            f" / {len(records)} records"
        )

    conn.commit()

    print("\nBulk insertion completed successfully!")

except Exception as e:
    conn.rollback()
    print("Insertion failed:", e)

finally:
    cursor.close()
    conn.close()
