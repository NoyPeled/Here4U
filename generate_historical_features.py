import random
import pandas as pd
from datetime import datetime, timedelta

random.seed(42)

NUM_ROWS = 800

HELP_TYPES = ["food", "medicine", "shopping", "transport", "emotional_support"]
GENDERS = ["female", "male"]
CITIES = ["BeerSheba", "Omer", "Ofakim", "Netivot", "Dimona"]


def clamp(value, min_value=0.0, max_value=1.0):
    return max(min_value, min(max_value, value))


def random_date():
    base_date = datetime(2026, 1, 1)
    return base_date + timedelta(
        days=random.randint(0, 180),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )


def distance_to_score(distance_km):
    return clamp(1 - (distance_km / 35))


def response_time_to_score(minutes):
    return clamp(1 - (minutes / 90))


# ==========================================
# Volunteers
# ==========================================

volunteers = []

for i in range(1, 51):
    age = random.randint(18, 75)
    experience_months = random.randint(1, 72)
    completed_requests = random.randint(0, 180)
    primary_help_type = random.choice(HELP_TYPES)

    historical_rating = 3.0
    historical_rating += min(experience_months / 72, 1) * 0.8
    historical_rating += random.uniform(-0.6, 0.6)
    historical_rating = clamp(historical_rating / 5, 0.35, 1.0)

    avg_response_time = random.uniform(10, 80)

    # צעירים מגיבים מהר יותר
    if age < 35:
        avg_response_time -= random.uniform(5, 18)

    # ניסיון גם עוזר לזמן תגובה, אבל פחות דומיננטי
    if experience_months > 36:
        avg_response_time -= random.uniform(2, 8)

    avg_response_time = clamp(avg_response_time, 4, 90)

    cancel_rate = random.uniform(0.04, 0.40)

    # ניסיון מקטין ביטולים, אבל לא בצורה מוחלטת
    cancel_rate -= min(experience_months / 72, 1) * 0.12

    # מתנדבים צעירים מאוד לפעמים פחות יציבים
    if age < 24:
        cancel_rate += random.uniform(0.02, 0.08)

    cancel_rate += random.uniform(-0.04, 0.04)
    cancel_rate = clamp(cancel_rate, 0.01, 0.45)

    volunteers.append(
        {
            "volunteer_id": f"volunteer_{i}",
            "volunteer_age": age,
            "volunteer_gender": random.choice(GENDERS),
            "volunteer_city": random.choice(CITIES),
            "volunteer_primary_help_type": primary_help_type,
            "volunteer_experience_months": experience_months,
            "volunteer_completed_requests": completed_requests,
            "volunteer_cancel_rate": round(cancel_rate, 3),
            "volunteer_avg_response_time": round(avg_response_time, 2),
            "volunteer_historical_rating_score": round(historical_rating, 3),
        }
    )


# ==========================================
# Raw synthetic data
# ==========================================

raw_rows = []

for match_index in range(1, NUM_ROWS + 1):
    volunteer = random.choice(volunteers)

    match_id = f"match_{match_index}"
    request_id = f"request_{match_index}"
    requester_id = f"requester_{random.randint(1, 160)}"

    requester_age = random.randint(18, 95)
    requester_gender = random.choice(GENDERS)
    requester_city = random.choice(CITIES)

    help_type = random.choice(HELP_TYPES)
    urgency_numeric = random.choice([1, 2, 3])

    request_time = random_date()
    request_hour = request_time.hour
    request_day_of_week = request_time.weekday()

    is_weekend = 1 if request_day_of_week in [4, 5] else 0
    is_night_request = 1 if request_hour >= 19 or request_hour <= 5 else 0
    is_elderly_requester = 1 if requester_age >= 70 else 0

    distance_km = round(random.uniform(0.3, 35.0), 2)
    estimated_travel_time_minutes = round(distance_km * random.uniform(2.4, 5.2), 1)

    same_city = 1 if requester_city == volunteer["volunteer_city"] else 0
    gender_match = 1 if requester_gender == volunteer["volunteer_gender"] else 0
    help_type_match = 1 if help_type == volunteer["volunteer_primary_help_type"] else 0

    distance_score = distance_to_score(distance_km)
    response_speed_score = response_time_to_score(
        volunteer["volunteer_avg_response_time"]
    )

    volunteer_age = volunteer["volunteer_age"]
    experience = volunteer["volunteer_experience_months"]
    cancel_rate = volunteer["volunteer_cancel_rate"]
    historical_rating = volunteer["volunteer_historical_rating_score"]
    completed = volunteer["volunteer_completed_requests"]
    response_time = volunteer["volunteer_avg_response_time"]

    # ==========================================
    # Complex contextual stories
    # ==========================================

    score = 0.50

    # בסיס כללי, לא חזק מדי
    score += distance_score * 0.04
    score += response_speed_score * 0.04
    score += historical_rating * 0.03
    score -= cancel_rate * 0.06

    # Story 1:
    # בלילה/ערב מתנדבים צעירים ומהירים מצליחים יותר
    if is_night_request and volunteer_age <= 35 and response_speed_score >= 0.60:
        score += 0.18
    elif is_night_request and volunteer_age > 55 and response_speed_score < 0.45:
        score -= 0.16

    # Story 2:
    # בבקשות רפואיות, מתנדבים מבוגרים/מדורגים מצליחים יותר
    if help_type == "medicine":
        if volunteer_age >= 40 and historical_rating >= 0.70:
            score += 0.16
        elif volunteer_age < 25 and experience < 18:
            score -= 0.14

    # Story 3:
    # בבקשות קניות, צעירים עם תגובה מהירה מצליחים יותר
    if help_type == "shopping":
        if volunteer_age <= 35 and response_speed_score >= 0.65:
            score += 0.13
        elif response_time > 60:
            score -= 0.10

    # Story 4:
    # בבקשות רגשיות, התאמת מגדר ודירוג היסטורי חשובים יותר ממרחק
    if help_type == "emotional_support":
        score += 0.03
        if gender_match and historical_rating >= 0.70:
            score += 0.17
        if distance_km > 20:
            score -= 0.03

    # Story 5:
    # בקשות קשישים מצליחות יותר עם ניסיון + התאמת מגדר + תגובה מהירה
    if (
        is_elderly_requester
        and experience >= 30
        and gender_match
        and response_speed_score >= 0.55
    ):
        score += 0.18
    elif is_elderly_requester and experience < 18 and response_speed_score < 0.45:
        score -= 0.17

    # Story 6:
    # בדחיפות גבוהה, ניסיון גבוה יכול לפצות על מרחק
    if urgency_numeric == 3 and distance_km > 18:
        score -= 0.10
        if experience >= 48 and historical_rating >= 0.70:
            score += 0.16

    # Story 7:
    # בדחיפות גבוהה + מתנדב קרוב + ביטולים נמוכים = התאמה חזקה
    if urgency_numeric == 3 and distance_km <= 8 and cancel_rate <= 0.15:
        score += 0.16

    # Story 8:
    # בסופ״ש התאמת סוג עזרה חשובה יותר
    if is_weekend and help_type_match:
        score += 0.15
    elif is_weekend and not help_type_match:
        score -= 0.08

    # Story 9:
    # מתנדב עם הרבה completed requests מצליח יותר, אבל לא בלילה אם התגובה איטית
    if completed >= 100 and not is_night_request:
        score += 0.08

    if completed >= 100 and is_night_request and response_time > 55:
        score -= 0.10

    # Story 10:
    # transport תלוי חזק בשילוב של מרחק, עיר וזמן נסיעה
    if help_type == "transport":
        if same_city and estimated_travel_time_minutes <= 35:
            score += 0.14
        elif distance_km > 20 and estimated_travel_time_minutes > 70:
            score -= 0.18

    # Story 11:
    # food מצליח יותר אם יש התאמת סוג עזרה + אותה עיר
    if help_type == "food" and help_type_match and same_city:
        score += 0.14

    # Story 12:
    # התאמת סוג עזרה לבד לא מספיקה אם יש הרבה ביטולים
    if help_type_match and cancel_rate > 0.30:
        score -= 0.11

    # Story 13:
    # בקשה לא דחופה יכולה להצליח גם עם מרחק בינוני אם יש דירוג גבוה
    if urgency_numeric == 1 and 10 <= distance_km <= 22 and historical_rating >= 0.75:
        score += 0.10

    # Story 14:
    # בקשות בוקר מוקדם: תגובה מהירה חשובה יותר מניסיון
    if 5 <= request_hour <= 9:
        if response_speed_score >= 0.70:
            score += 0.11
        elif response_speed_score < 0.35:
            score -= 0.10

    # Story 15:
    # בקשות ערב: צעירים עדיפים, אבל רק אם cancel rate נמוך
    if 18 <= request_hour <= 23:
        if volunteer_age <= 35 and cancel_rate <= 0.20:
            score += 0.13
        elif volunteer_age <= 35 and cancel_rate > 0.30:
            score -= 0.08

    # Story 16:
    # אותה עיר עוזרת בעיקר כאשר אין התאמה בסוג העזרה
    if same_city and not help_type_match:
        score += 0.07

    # Story 17:
    # elderly + medicine הוא תרחיש מורכב שדורש ניסיון ודירוג
    if is_elderly_requester and help_type == "medicine":
        if experience >= 36 and historical_rating >= 0.72:
            score += 0.18
        else:
            score -= 0.12

    # Story 18:
    # shopping בסופ״ש קשה יותר אם אין תגובה מהירה
    if help_type == "shopping" and is_weekend:
        if response_speed_score >= 0.65:
            score += 0.10
        else:
            score -= 0.12

    # Story 19:
    # rule חיובי עם 5 תכונות
    if (
        help_type_match
        and same_city
        and cancel_rate < 0.18
        and response_speed_score > 0.60
        and experience > 24
    ):
        score += 0.16

    # Story 20:
    # rule שלילי עם 5 תכונות
    if (
        is_night_request
        and urgency_numeric == 3
        and distance_km > 20
        and response_time > 55
        and cancel_rate > 0.25
    ):
        score -= 0.22

    # Story 21:
    # לא תמיד הכי מנוסה הכי טוב - משימות קלות עם צעירים עובדות טוב
    if (
        urgency_numeric == 1
        and help_type in ["shopping", "food"]
        and volunteer_age < 30
    ):
        score += 0.09

    # Story 22:
    # מתנדבים מבוגרים טובים יותר בתמיכה רגשית ותרופות
    if volunteer_age >= 50 and help_type in ["medicine", "emotional_support"]:
        score += 0.10

    # Story 23:
    # מתנדבים צעירים פחות טובים בתרחישים רפואיים דחופים
    if volunteer_age < 25 and help_type == "medicine" and urgency_numeric == 3:
        score -= 0.15

    # Story 24:
    # אם אין התאמת סוג עזרה אבל יש ניסיון גבוה ודירוג גבוה, עדיין יכול להצליח
    if not help_type_match and experience >= 55 and historical_rating >= 0.80:
        score += 0.11

    # Story 25:
    # אם הכל נראה טוב אבל הבקשה בלילה ודחופה — עדיין יש סיכון
    if (
        is_night_request
        and urgency_numeric == 3
        and help_type_match
        and distance_km <= 8
        and response_speed_score >= 0.65
    ):
        score += 0.06
    # Story 26:
    # emotional support בלילה מצליח יותר עם מתנדב/ת צעיר/ה ומהיר/ה
    if help_type == "emotional_support" and is_night_request:
        if volunteer_age <= 35 and response_speed_score >= 0.60 and gender_match:
            score += 0.17
        elif volunteer_age > 55 and response_speed_score < 0.45:
            score -= 0.12

    # Story 27:
    # transport בסופ"ש נפגע חזק כשמרחק וזמן נסיעה גבוהים
    if help_type == "transport" and is_weekend:
        if distance_km > 18 and estimated_travel_time_minutes > 65:
            score -= 0.18
        elif same_city and estimated_travel_time_minutes <= 30:
            score += 0.11

    # Story 28:
    # מתנדבים מבוגרים טובים עם קשישים, אבל פחות טובים בבקשות לילה דחופות
    if is_elderly_requester and volunteer_age >= 50 and historical_rating >= 0.70:
        score += 0.13

    if is_night_request and urgency_numeric == 3 and volunteer_age >= 55:
        score -= 0.11

    # Story 29:
    # מתנדבים צעירים טובים בבקשות food דחופות, רק אם הם קרובים
    if help_type == "food" and urgency_numeric == 3:
        if volunteer_age <= 32 and distance_km <= 10 and response_speed_score >= 0.55:
            score += 0.15
        elif volunteer_age <= 32 and distance_km > 20:
            score -= 0.08

    # Story 30:
    # אם אין התאמת סוג עזרה, ניסיון גבוה + אותה עיר יכולים לפצות
    if not help_type_match and experience >= 50 and same_city and cancel_rate <= 0.18:
        score += 0.13

    # Story 31:
    # אותה עיר חשובה יותר בבקשות לא דחופות מאשר בבקשות דחופות
    if urgency_numeric == 1 and same_city:
        score += 0.10

    if urgency_numeric == 3 and same_city and distance_km > 15:
        score -= 0.04

    # Story 32:
    # בקשות medicine של קשישים דורשות שילוב של גיל מתאים, דירוג וניסיון
    if help_type == "medicine" and is_elderly_requester:
        if volunteer_age >= 40 and experience >= 36 and historical_rating >= 0.72:
            score += 0.20
        elif volunteer_age < 30 and experience < 24:
            score -= 0.18

    # Story 33:
    # בקשות shopping בבוקר מצליחות יותר עם מתנדבים צעירים ומהירים
    if help_type == "shopping" and 6 <= request_hour <= 11:
        if volunteer_age <= 35 and response_speed_score >= 0.65:
            score += 0.14
        elif response_speed_score < 0.40:
            score -= 0.10

    # Story 34:
    # דפוס מורכב: בלילה + תמיכה רגשית + התאמת מגדר + דירוג גבוה
    if (
        is_night_request
        and help_type == "emotional_support"
        and gender_match
        and historical_rating >= 0.75
    ):
        score += 0.18

    # Story 35:
    # דפוס שלילי מורכב: דחוף + רחוק + אין התאמת סוג + ביטולים גבוהים
    if (
        urgency_numeric == 3
        and distance_km > 20
        and not help_type_match
        and cancel_rate > 0.25
    ):
        score -= 0.18
    # הוספת שונות קטנה כדי לדמות נתוני שטח
    score += random.uniform(-0.14, 0.14)

    # חריגים חיוביים
    if random.random() < 0.05:
        score += random.uniform(0.08, 0.18)

    # חריגים שליליים
    if random.random() < 0.05:
        score -= random.uniform(0.08, 0.18)

    target_rating_score = round(clamp(score), 3)
    requester_satisfaction_rating = round(target_rating_score * 5, 1)

    raw_rows.append(
        {
            "match_id": match_id,
            "request_id": request_id,
            "requester_id": requester_id,
            "volunteer_id": volunteer["volunteer_id"],
            "requester_age": requester_age,
            "requester_gender": requester_gender,
            "requester_city": requester_city,
            "volunteer_age": volunteer_age,
            "volunteer_gender": volunteer["volunteer_gender"],
            "volunteer_city": volunteer["volunteer_city"],
            "help_type": help_type,
            "urgency_numeric": urgency_numeric,
            "distance_km": distance_km,
            "estimated_travel_time_minutes": estimated_travel_time_minutes,
            "request_hour": request_hour,
            "request_day_of_week": request_day_of_week,
            "request_datetime": request_time.isoformat(),
            "requester_satisfaction_rating": requester_satisfaction_rating,
            "target_rating_score": target_rating_score,
        }
    )


raw_df = pd.DataFrame(raw_rows)

# ==========================================
# real SAHI cases
# ==========================================

real_df = pd.read_csv("real_sahi_cases.csv")

# התאמת עמודות בסיסית
real_df["requester_age"] = 65
real_df["requester_gender"] = "female"
real_df["requester_city"] = "BeerSheba"

real_df["volunteer_age"] = 30
real_df["volunteer_gender"] = "male"
real_df["volunteer_city"] = "BeerSheba"

real_df["estimated_travel_time_minutes"] = real_df["response_time_minutes"]

real_df["request_day_of_week"] = 2

real_df["request_datetime"] = datetime.now().isoformat()

real_df["requester_satisfaction_rating"] = real_df["volunteer_rating"]

real_df["target_rating_score"] = real_df["volunteer_rating"] / 5

# שינוי שמות עמודות
real_df = real_df.rename(
    columns={
        "request_type": "help_type",
        "hour": "request_hour",
    }
)

# חיבור הדאטה האמיתי לסינתטי
raw_df = pd.concat([raw_df, real_df], ignore_index=True)
print(f"Number of raw rows after combining data: {len(raw_df)}")

# ==========================================
# Feature Engineering
# ==========================================

feature_rows = []
for _, row in raw_df.iterrows():
    volunteer = next(
        (v for v in volunteers if v["volunteer_id"] == row["volunteer_id"]),
        None,
    )

    if volunteer is None:
        volunteer = {
            "volunteer_id": row["volunteer_id"],
            "volunteer_age": row["volunteer_age"],
            "volunteer_gender": row["volunteer_gender"],
            "volunteer_city": row["volunteer_city"],
            "volunteer_primary_help_type": row["help_type"],
            "volunteer_experience_months": 24,
            "volunteer_completed_requests": 20,
            "volunteer_cancel_rate": 0.10,
            "volunteer_avg_response_time": row["estimated_travel_time_minutes"],
            "volunteer_historical_rating_score": row["target_rating_score"],
        }

    same_city = 1 if row["requester_city"] == row["volunteer_city"] else 0
    gender_match = 1 if row["requester_gender"] == row["volunteer_gender"] else 0
    help_type_match = (
        1 if row["help_type"] == volunteer["volunteer_primary_help_type"] else 0
    )
    is_elderly_requester = 1 if row["requester_age"] >= 70 else 0
    is_weekend = 1 if row["request_day_of_week"] in [4, 5] else 0
    is_night_request = 1 if row["request_hour"] >= 19 or row["request_hour"] <= 5 else 0

    distance_score = distance_to_score(row["distance_km"])
    response_speed_score = response_time_to_score(
        volunteer["volunteer_avg_response_time"]
    )

    feature_rows.append(
        {
            "match_id": row["match_id"],
            "request_id": row["request_id"],
            "requester_id": row["requester_id"],
            "volunteer_id": row["volunteer_id"],
            "requester_age": row["requester_age"],
            "volunteer_age": row["volunteer_age"],
            "urgency_numeric": row["urgency_numeric"],
            "distance_km": row["distance_km"],
            "estimated_travel_time_minutes": row["estimated_travel_time_minutes"],
            "request_hour": row["request_hour"],
            "request_day_of_week": row["request_day_of_week"],
            "is_weekend": is_weekend,
            "is_night_request": is_night_request,
            "is_elderly_requester": is_elderly_requester,
            "same_city": same_city,
            "gender_match": gender_match,
            "help_type_match": help_type_match,
            "volunteer_experience_months": volunteer["volunteer_experience_months"],
            "volunteer_completed_requests": volunteer["volunteer_completed_requests"],
            "volunteer_cancel_rate": volunteer["volunteer_cancel_rate"],
            "volunteer_avg_response_time": volunteer["volunteer_avg_response_time"],
            "volunteer_historical_rating_score": volunteer[
                "volunteer_historical_rating_score"
            ],
            "distance_score": round(distance_score, 3),
            "response_speed_score": round(response_speed_score, 3),
            # ==========================================
            # Advanced generated features
            # ==========================================
            "volunteer_reliability_score": round(
                (
                    (1 - volunteer["volunteer_cancel_rate"]) * 0.5
                    + volunteer["volunteer_historical_rating_score"] * 0.3
                    + response_speed_score * 0.2
                ),
                3,
            ),
            "request_complexity_score": round(
                (
                    row["urgency_numeric"] * 0.35
                    + (1 if is_elderly_requester else 0) * 0.25
                    + (1 if is_night_request else 0) * 0.20
                    + min(row["distance_km"] / 35, 1) * 0.20
                ),
                3,
            ),
            "urgency_distance_risk": round(
                (row["urgency_numeric"] / 3) * (row["distance_km"] / 35),
                3,
            ),
            "night_availability_score": round(
                (
                    response_speed_score * 0.5
                    + (1 if row["volunteer_age"] <= 35 else 0) * 0.3
                    + (1 - volunteer["volunteer_cancel_rate"]) * 0.2
                ),
                3,
            ),
            "elderly_support_score": round(
                (
                    volunteer["volunteer_historical_rating_score"] * 0.4
                    + min(volunteer["volunteer_experience_months"] / 72, 1) * 0.4
                    + gender_match * 0.2
                ),
                3,
            ),
            "contextual_match_score": round(
                (
                    help_type_match * 0.35
                    + same_city * 0.20
                    + response_speed_score * 0.20
                    + distance_score * 0.15
                    + (1 - volunteer["volunteer_cancel_rate"]) * 0.10
                ),
                3,
            ),
            "weekend_transport_risk": round(
                (
                    is_weekend
                    * (1 if row["help_type"] == "transport" else 0)
                    * min(row["distance_km"] / 35, 1)
                ),
                3,
            ),
            "emotional_support_fit": round(
                (
                    (1 if row["help_type"] == "emotional_support" else 0) * 0.4
                    + gender_match * 0.2
                    + volunteer["volunteer_historical_rating_score"] * 0.2
                    + response_speed_score * 0.2
                ),
                3,
            ),
            "is_food_request": 1 if row["help_type"] == "food" else 0,
            "is_medicine_request": 1 if row["help_type"] == "medicine" else 0,
            "is_shopping_request": 1 if row["help_type"] == "shopping" else 0,
            "is_transport_request": 1 if row["help_type"] == "transport" else 0,
            "is_emotional_support_request": (
                1 if row["help_type"] == "emotional_support" else 0
            ),
            "is_young_volunteer": 1 if row["volunteer_age"] <= 35 else 0,
            "is_older_volunteer": 1 if row["volunteer_age"] >= 50 else 0,
            "is_morning_request": 1 if 6 <= row["request_hour"] <= 11 else 0,
            "is_evening_request": 1 if 18 <= row["request_hour"] <= 23 else 0,
            "target_rating_score": row["target_rating_score"],
        }
    )


features_df = pd.DataFrame(feature_rows)

raw_df.to_csv("historical_matches_raw.csv", index=False)
features_df.to_csv("historical_matches_features.csv", index=False)

print("Historical dataset and feature dataset were generated successfully.")
print(f"Rows: {len(features_df)}")
print("Saved file: historical_matches_raw.csv")
print("Saved file: historical_matches_features.csv")
