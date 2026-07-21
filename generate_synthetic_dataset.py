import random
import pandas as pd

NUM_ROWS = 300

HELP_TYPES = ["food", "medicine", "transport", "shopping", "emotional_support"]
GENDERS = ["male", "female"]
CITIES = ["Beer Sheva", "Omer", "Lehavim", "Dimona", "Netivot"]
URGENCY_LEVELS = ["low", "medium", "high"]


def urgency_to_number(urgency):
    if urgency == "high":
        return 3
    if urgency == "medium":
        return 2
    return 1


rows = []

for _ in range(NUM_ROWS):
    # ===== Requester features =====
    requester_age = random.randint(18, 90)
    requester_gender = random.choice(GENDERS)
    requester_city = random.choice(CITIES)
    requester_past_requests_count = random.randint(0, 30)
    requester_completed_requests_count = random.randint(
        0, requester_past_requests_count
    )
    requester_cancelled_requests_count = (
        requester_past_requests_count - requester_completed_requests_count
    )
    requester_avg_satisfaction_given = round(random.uniform(2.5, 5.0), 2)
    requester_avg_urgency_level = round(random.uniform(1.0, 3.0), 2)

    # ===== Volunteer features =====
    volunteer_age = random.randint(18, 75)
    volunteer_gender = random.choice(GENDERS)
    volunteer_city = random.choice(CITIES)
    volunteer_availability_status = random.choice([0, 1])
    volunteer_current_load = random.randint(0, 5)
    volunteer_completed_requests_count = random.randint(0, 80)
    volunteer_cancelled_requests_count = random.randint(0, 20)

    total_volunteer_requests = (
        volunteer_completed_requests_count + volunteer_cancelled_requests_count
    )

    if total_volunteer_requests == 0:
        volunteer_success_rate = 0.5
    else:
        volunteer_success_rate = round(
            volunteer_completed_requests_count / total_volunteer_requests, 2
        )

    volunteer_avg_rating = round(random.uniform(2.5, 5.0), 2)
    volunteer_avg_response_time_minutes = random.randint(2, 60)
    volunteer_experience_months = random.randint(0, 60)
    volunteer_supported_help_types_count = random.randint(1, 5)

    # ===== Request / Match features =====
    help_type = random.choice(HELP_TYPES)
    urgency_level = random.choice(URGENCY_LEVELS)
    distance_km = round(random.uniform(0.1, 25.0), 2)
    estimated_travel_time_minutes = int(distance_km * random.uniform(2.0, 5.0))
    request_hour = random.randint(0, 23)
    request_day_of_week = random.randint(0, 6)
    is_weekend = 1 if request_day_of_week in [5, 6] else 0
    help_type_match = random.choice([0, 1])
    gender_match = 1 if requester_gender == volunteer_gender else 0
    previous_same_type_success_rate = round(random.uniform(0.0, 1.0), 2)

    # ===== Target logic =====
    success_probability = 0.0

    success_probability += 0.20 * volunteer_availability_status
    success_probability += 0.15 * volunteer_success_rate
    success_probability += 0.15 * (volunteer_avg_rating / 5)
    success_probability += 0.15 * help_type_match
    success_probability += 0.10 * previous_same_type_success_rate

    # Distance influence
    if distance_km <= 3:
        success_probability += 0.15
    elif distance_km <= 10:
        success_probability += 0.08

    # Load influence
    if volunteer_current_load == 0:
        success_probability += 0.07
    elif volunteer_current_load <= 2:
        success_probability += 0.04

    # Urgency influence
    if urgency_level == "high":
        success_probability += 0.03

    # Response time influence
    if volunteer_avg_response_time_minutes <= 10:
        success_probability += 0.05
    elif volunteer_avg_response_time_minutes <= 30:
        success_probability += 0.02

    success_probability = min(success_probability, 1.0)

    target_success_match = 1 if random.random() < success_probability else 0

    rows.append(
        {
            "requester_age": requester_age,
            "requester_gender": requester_gender,
            "requester_city": requester_city,
            "requester_past_requests_count": requester_past_requests_count,
            "requester_completed_requests_count": requester_completed_requests_count,
            "requester_cancelled_requests_count": requester_cancelled_requests_count,
            "requester_avg_satisfaction_given": requester_avg_satisfaction_given,
            "requester_avg_urgency_level": requester_avg_urgency_level,
            "volunteer_age": volunteer_age,
            "volunteer_gender": volunteer_gender,
            "volunteer_city": volunteer_city,
            "volunteer_availability_status": volunteer_availability_status,
            "volunteer_current_load": volunteer_current_load,
            "volunteer_completed_requests_count": volunteer_completed_requests_count,
            "volunteer_cancelled_requests_count": volunteer_cancelled_requests_count,
            "volunteer_success_rate": volunteer_success_rate,
            "volunteer_avg_rating": volunteer_avg_rating,
            "volunteer_avg_response_time_minutes": volunteer_avg_response_time_minutes,
            "volunteer_experience_months": volunteer_experience_months,
            "volunteer_supported_help_types_count": volunteer_supported_help_types_count,
            "help_type": help_type,
            "urgency_level": urgency_level,
            "distance_km": distance_km,
            "estimated_travel_time_minutes": estimated_travel_time_minutes,
            "request_hour": request_hour,
            "request_day_of_week": request_day_of_week,
            "is_weekend": is_weekend,
            "help_type_match": help_type_match,
            "gender_match": gender_match,
            "previous_same_type_success_rate": previous_same_type_success_rate,
            "target_success_match": target_success_match,
        }
    )

df = pd.DataFrame(rows)
df.to_csv("synthetic_matches.csv", index=False)

print("Synthetic dataset created successfully!")
print(df.head())
print("Rows:", len(df))
print("Columns:", len(df.columns))
