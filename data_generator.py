
import random
import numpy as np
import pandas as pd
from faker import Faker

fake = Faker("en_IN")
random.seed(42)
np.random.seed(42)

food_catalog = {
    "Vegetables": [
        "Spinach", "Broccoli", "Carrot", "Potato",
        "Tomato", "Cabbage", "Cauliflower", "Beetroot"
    ],
    "Fruits": [
        "Apple", "Banana", "Mango", "Orange",
        "Papaya", "Guava", "Pineapple", "Watermelon"
    ],
    "Pulses": [
        "Chickpeas", "Moong Dal", "Masoor Dal",
        "Toor Dal", "Rajma", "Black Gram"
    ],
    "Dairy": [
        "Paneer", "Milk", "Curd", "Greek Yogurt",
        "Buttermilk", "Cheese"
    ],
    "Grains": [
        "Brown Rice", "White Rice", "Oats",
        "Wheat", "Quinoa", "Ragi", "Jowar"
    ],
    "Nuts & Seeds": [
        "Almonds", "Walnuts", "Cashews",
        "Chia Seeds", "Flax Seeds", "Pumpkin Seeds"
    ],
    "Vegetarian Dishes": [
        "Poha", "Upma", "Khichdi", "Idli",
        "Dosa", "Vegetable Pulao", "Palak Paneer"
    ]
}

# Illustrative per-100g synthetic nutrition ranges
nutrition_ranges = {
    "Vegetables": (15, 100, 0.5, 4, 0.1, 0.5),
    "Fruits": (30, 120, 0.2, 2, 0.1, 5),
    "Pulses": (90, 370, 5, 25, 0.5, 15),
    "Dairy": (35, 300, 2, 25, 0.5, 2),
    "Grains": (100, 380, 2, 15, 0.5, 12),
    "Nuts & Seeds": (450, 650, 10, 30, 30, 12),
    "Vegetarian Dishes": (80, 300, 2, 15, 2, 5)
}

records = []

for i in range(10000):

    category = random.choice(list(food_catalog.keys()))
    food_name = random.choice(food_catalog[category])

    cal_min, cal_max, protein_min, protein_max, fat_min, fat_max = (
        nutrition_ranges[category]
    )

    calories = round(random.uniform(cal_min, cal_max), 2)
    protein = round(random.uniform(protein_min, protein_max), 2)
    fats = round(random.uniform(fat_min, fat_max), 2)

    # Keep carbohydrate estimates within calorie budget
    carbs = round(max(
        0,
        (calories - 4 * protein - 9 * fats) / 4
    ), 2)

    fibre = round(random.uniform(0, min(15, carbs)), 2)

    records.append({
        "food_name": food_name,
        "category": category,
        "calories": calories,
        "protein_g": protein,
        "carbs_g": carbs,
        "fats_g": fats,
        "fibre_g": fibre,
        "serving_size_g": 100,
        "is_vegetarian": True,
        "data_source": "synthetic"
    })

df = pd.DataFrame(records)

# Export generated dataset
df.to_csv("vegetarian_food_data.csv", index=False)

print("Dataset generated successfully!")
print("Total records:", len(df))
print("\nCategory distribution:")
print(df["category"].value_counts())
print("\nPreview:")
print(df.head())
