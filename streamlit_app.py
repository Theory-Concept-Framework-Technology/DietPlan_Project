
import os
import streamlit as st
import psycopg2
import pandas as pd
import joblib

from dotenv import load_dotenv

# =====================================
# 1. PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="DietPlan",
    page_icon="🥗",
    layout="wide"
)

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

MODEL_PATH = os.path.join(
    "ml",
    "models",
    "bmr_regression_model.pkl"
)


# =====================================
# 2. DATABASE CONNECTION
# =====================================

def get_connection():

    if not DATABASE_URL:
        raise ValueError(
            "DATABASE_URL not found in .env"
        )

    return psycopg2.connect(DATABASE_URL)


@st.cache_data(ttl=60)
def get_users():

    conn = get_connection()

    try:
        df = pd.read_sql_query("""
            SELECT
                user_id,
                full_name,
                email,
                date_of_birth,
                gender,
                height_cm,
                current_weight_kg
            FROM users
            ORDER BY full_name
        """, conn)

    finally:
        conn.close()

    return df


def get_diet_plan(user_id):

    conn = get_connection()

    try:
        df = pd.read_sql_query("""
            SELECT
                plan_id,
                goal,
                daily_calories,
                target_weight_kg,
                start_date,
                end_date
            FROM diet_plans
            WHERE user_id = %s
            ORDER BY created_at DESC NULLS LAST, plan_id DESC
            LIMIT 1
        """, conn, params=(int(user_id),))

    finally:
        conn.close()

    return df


def get_meals(plan_id):

    conn = get_connection()

    try:
        df = pd.read_sql_query("""
            SELECT
                m.meal_id,
                m.meal_date,
                m.meal_type,
                m.status,
                f.food_name,
                mf.quantity_g,
                f.calories,
                f.protein_g,
                f.carbs_g,
                f.fats_g
            FROM meals m
            LEFT JOIN meal_foods mf
                ON m.meal_id = mf.meal_id
            LEFT JOIN food_items f
                ON mf.food_id = f.food_id
            WHERE m.plan_id = %s
            ORDER BY m.meal_date, m.meal_id
        """, conn, params=(int(plan_id),))

    finally:
        conn.close()

    return df


def get_weight_history(user_id):

    conn = get_connection()

    try:
        df = pd.read_sql_query("""
            SELECT
                recorded_at,
                weight_kg
            FROM weight_logs
            WHERE user_id = %s
            ORDER BY recorded_at
        """, conn, params=(int(user_id),))

    finally:
        conn.close()

    return df


# =====================================
# 3. ML MODEL LOADING
# =====================================

@st.cache_resource
def load_bmr_model():

    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            f"Model not found: {MODEL_PATH}"
        )

    return joblib.load(MODEL_PATH)


# =====================================
# 4. AGE CALCULATION
# =====================================

def calculate_age(date_of_birth):

    if pd.isna(date_of_birth):
        return None

    dob = pd.to_datetime(date_of_birth)

    today = pd.Timestamp.today()

    age = (
        today.year - dob.year
        - (
            (today.month, today.day)
            < (dob.month, dob.day)
        )
    )

    return int(age)


# =====================================
# 5. GENDER ENCODING
# =====================================

def encode_gender(gender):

    gender = str(gender).strip().lower()

    if gender in ["male", "m"]:
        return 1.0

    elif gender in ["female", "f"]:
        return 0.0

    return 0.5


# =====================================
# 6. BMR PREDICTION
# =====================================

def predict_bmr(age, height, weight, gender):

    model = load_bmr_model()

    input_data = pd.DataFrame([{
        "age": age,
        "height_cm": float(height),
        "current_weight_kg": float(weight),
        "gender_encoded": encode_gender(gender)
    }])

    prediction = model.predict(input_data)

    return float(prediction[0])


# =====================================
# 7. SIDEBAR NAVIGATION
# =====================================

st.sidebar.title("🥗 DietPlan")

st.sidebar.caption(
    "Smart Diet Planning System"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Diet Overview",
        "Meals & Progress"
    ]
)

st.sidebar.divider()


# =====================================
# 8. LOAD USER DATA
# =====================================

try:

    users = get_users()

    if users.empty:

        st.warning("No users found.")

        st.stop()

    selected_user_id = st.sidebar.selectbox(
        "Select User",
        users["user_id"].tolist(),
        format_func=lambda x: (
            users.loc[
                users["user_id"] == x,
                "full_name"
            ].iloc[0]
            + f" (ID: {x})"
        )
    )

    user = users[
        users["user_id"] == selected_user_id
    ].iloc[0]

    plan = get_diet_plan(selected_user_id)

    # =================================
    # PAGE 1: DIET OVERVIEW
    # =================================

    if page == "Diet Overview":

        st.title("Diet Overview")

        st.caption(
            "Your personal profile and diet goals"
        )

        st.divider()

        # USER PROFILE

        st.subheader("👤 User Profile")

        age = calculate_age(
            user["date_of_birth"]
        )

        height = user["height_cm"]

        weight = user["current_weight_kg"]

        bmi = None

        if (
            pd.notna(height)
            and pd.notna(weight)
            and height > 0
        ):

            bmi = weight / (
                (height / 100) ** 2
            )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Age",
            f"{age} years"
            if age is not None else "N/A"
        )

        c2.metric(
            "Height",
            f"{height} cm"
            if pd.notna(height) else "N/A"
        )

        c3.metric(
            "Current Weight",
            f"{weight} kg"
            if pd.notna(weight) else "N/A"
        )

        c4.metric(
            "BMI",
            f"{bmi:.2f}"
            if bmi is not None else "N/A"
        )

        st.write(
            f"**Name:** {user['full_name']}"
        )

        st.write(
            f"**Email:** {user['email']}"
        )

        st.write(
            f"**Gender:** {user['gender'] or 'Not available'}"
        )

        # =================================
        # ML MODEL: BMR ESTIMATION
        # =================================

        st.divider()

        st.subheader(
            "🤖 AI-Based BMR Estimation"
        )

        st.caption(
            "Linear Regression model powered by Scikit-learn"
        )

        valid_inputs = (
            age is not None
            and pd.notna(height)
            and pd.notna(weight)
            and 18 <= age <= 100
            and 100 <= height <= 250
            and 25 <= weight <= 300
        )

        if valid_inputs:

            try:

                bmr = predict_bmr(
                    age=age,
                    height=height,
                    weight=weight,
                    gender=user["gender"]
                )

                st.metric(
                    "Estimated BMR (Demo)",
                    f"{bmr:.2f} kcal/day"
                )

                st.success(
                    "BMR estimate generated successfully "
                    "using the trained Linear Regression model."
                )

                st.caption(
                    "Model: Linear Regression | "
                    "Features: Age, Gender, Height and Weight"
                )

            except FileNotFoundError as e:

                st.error(str(e))

            except Exception as e:

                st.error(
                    f"Model prediction failed: {e}"
                )

        else:

            st.warning(
                "Valid age, height and weight are required "
                "for the demo prediction."
            )

        st.info(
            "This is a synthetic-data MLOps demonstration. "
            "The BMR output is not a medically validated "
            "estimate and should not be used to set dietary targets."
        )

        # =================================
        # EXISTING DIET PLAN
        # =================================

        st.divider()

        st.subheader("🎯 My Diet Plan")

        if plan.empty:

            st.info(
                "No diet plan found."
            )

        else:

            p = plan.iloc[0]

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Daily Calories",
                f"{p['daily_calories']} kcal"
                if pd.notna(p['daily_calories'])
                else "N/A"
            )

            c2.metric(
                "Diet Goal",
                str(p["goal"])
            )

            c3.metric(
                "Target Weight",
                f"{p['target_weight_kg']} kg"
                if pd.notna(p['target_weight_kg'])
                else "N/A"
            )

            st.write(
                f"**Start Date:** {p['start_date']}"
            )

            st.write(
                f"**End Date:** {p['end_date']}"
            )

    # =================================
    # PAGE 2: MEALS & PROGRESS
    # =================================

    elif page == "Meals & Progress":

        st.title("Meals & Progress")

        st.caption(
            "Track your daily meals and weight history"
        )

        st.divider()

        if plan.empty:

            st.info(
                "No diet plan available for this user."
            )

        else:

            plan_id = plan.iloc[0]["plan_id"]

            # MEAL SCHEDULE

            st.subheader("🍽️ Meal Schedule")

            meals = get_meals(plan_id)

            if meals.empty:

                st.info(
                    "No meals available."
                )

            else:

                meal_dates = sorted(
                    meals["meal_date"]
                    .dropna()
                    .unique()
                )

                selected_date = st.selectbox(
                    "Select Date",
                    meal_dates
                )

                daily_meals = meals[
                    meals["meal_date"] == selected_date
                ]

                for meal_type, group in daily_meals.groupby(
                    "meal_type",
                    sort=False
                ):

                    with st.expander(
                        f"🍴 {meal_type}",
                        expanded=True
                    ):

                        st.caption(
                            f"Status: {group['status'].iloc[0]}"
                        )

                        columns = [
                            "food_name",
                            "quantity_g",
                            "calories",
                            "protein_g",
                            "carbs_g",
                            "fats_g"
                        ]

                        st.dataframe(
                            group[columns],
                            use_container_width=True,
                            hide_index=True
                        )

        # WEIGHT TRACKING

        st.divider()

        st.subheader("📈 Weight Tracking")

        weight_df = get_weight_history(
            selected_user_id
        )

        if weight_df.empty:

            st.info(
                "No weight history available."
            )

        else:

            weight_df["recorded_at"] = pd.to_datetime(
                weight_df["recorded_at"]
            )

            chart_df = weight_df.set_index(
                "recorded_at"
            )

            st.line_chart(
                chart_df["weight_kg"],
                y_label="Weight (kg)"
            )

            st.dataframe(
                weight_df,
                use_container_width=True,
                hide_index=True
            )


except Exception as e:

    st.error(
        "Something went wrong."
    )

    with st.expander("Technical Details"):

        st.exception(e)
