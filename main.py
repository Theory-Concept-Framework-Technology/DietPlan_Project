
import os
import psycopg2
from dotenv import load_dotenv

# Load Neon credentials
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

try:
    # Connect to Neon
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()

    print("Connected to Neon successfully!")

    # Insert a new food item
    query = """
        INSERT INTO public.food_items
        (food_name, calories, protein_g, carbs_g, fats_g, serving_size_g)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING food_id, food_name;
    """

    values = ("Chicken Breast", 165, 31, 0, 3.6, 100)

    cursor.execute(query, values)

    result = cursor.fetchone()

    # Save changes to cloud database
    conn.commit()

    print("\nNew Food Added!")
    print("Food ID:", result[0])
    print("Food Name:", result[1])

    # Display all food items
    cursor.execute("""
        SELECT food_id, food_name, calories, protein_g
        FROM public.food_items
        ORDER BY food_id;
    """)

    print("\nFood Items in Neon:")

    for food in cursor.fetchall():
        print(food)

    cursor.close()
    conn.close()

except Exception as e:
    print("Error:", e)
