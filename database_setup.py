
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

conn = psycopg2.connect(DATABASE_URL)
cursor = conn.cursor()

# Create food_items table if it doesn't exist
cursor.execute("""
    CREATE TABLE IF NOT EXISTS public.food_items (
        food_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        food_name VARCHAR(150) NOT NULL,
        category VARCHAR(80),
        calories DECIMAL(8,2) DEFAULT 0,
        protein_g DECIMAL(8,2) DEFAULT 0,
        carbs_g DECIMAL(8,2) DEFAULT 0,
        fats_g DECIMAL(8,2) DEFAULT 0,
        fibre_g DECIMAL(8,2) DEFAULT 0,
        serving_size_g DECIMAL(8,2) DEFAULT 100,
        is_vegetarian BOOLEAN DEFAULT TRUE,
        data_source VARCHAR(30) DEFAULT 'synthetic',
        created_at TIMESTAMPTZ DEFAULT NOW()
    );
""")

# Add missing columns to an existing table
cursor.execute("""
    ALTER TABLE public.food_items
    ADD COLUMN IF NOT EXISTS category VARCHAR(80),
    ADD COLUMN IF NOT EXISTS fibre_g DECIMAL(8,2) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS is_vegetarian BOOLEAN DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS data_source VARCHAR(30) DEFAULT 'synthetic',
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();
""")

conn.commit()

print("Neon table structure updated successfully!")

cursor.close()
conn.close()
