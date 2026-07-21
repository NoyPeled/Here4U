import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules

# ================================
# Load data
# ================================
df = pd.read_csv("historical_matches_features.csv")

# ================================
# Convert continuous features into categories
# ================================
rules_df = pd.DataFrame()

rules_df["success_high"] = df["target_rating_score"] >= 0.75
rules_df["success_low"] = df["target_rating_score"] <= 0.45

rules_df["distance_low"] = df["distance_km"] <= 8
rules_df["distance_medium"] = (df["distance_km"] > 8) & (df["distance_km"] <= 18)
rules_df["distance_high"] = df["distance_km"] > 18

rules_df["travel_time_short"] = df["estimated_travel_time_minutes"] <= 30
rules_df["travel_time_long"] = df["estimated_travel_time_minutes"] > 70

rules_df["urgency_high"] = df["urgency_numeric"] == 3
rules_df["urgency_low"] = df["urgency_numeric"] == 1

rules_df["experience_high"] = df["volunteer_experience_months"] >= 36
rules_df["experience_low"] = df["volunteer_experience_months"] < 18

rules_df["cancel_rate_low"] = df["volunteer_cancel_rate"] <= 0.15
rules_df["cancel_rate_high"] = df["volunteer_cancel_rate"] >= 0.25

rules_df["response_fast"] = df["response_speed_score"] >= 0.65
rules_df["response_slow"] = df["response_speed_score"] <= 0.35

rules_df["historical_rating_high"] = df["volunteer_historical_rating_score"] >= 0.75
rules_df["historical_rating_low"] = df["volunteer_historical_rating_score"] <= 0.55

rules_df["help_type_match_yes"] = df["help_type_match"] == 1
rules_df["help_type_match_no"] = df["help_type_match"] == 0

rules_df["same_city_yes"] = df["same_city"] == 1
rules_df["same_city_no"] = df["same_city"] == 0

rules_df["gender_match_yes"] = df["gender_match"] == 1
rules_df["elderly_requester_yes"] = df["is_elderly_requester"] == 1
rules_df["night_request_yes"] = df["is_night_request"] == 1
rules_df["weekend_yes"] = df["is_weekend"] == 1

rules_df["completed_many"] = df["volunteer_completed_requests"] >= 80
rules_df["food_request"] = df["is_food_request"] == 1
rules_df["medicine_request"] = df["is_medicine_request"] == 1
rules_df["shopping_request"] = df["is_shopping_request"] == 1
rules_df["transport_request"] = df["is_transport_request"] == 1
rules_df["emotional_support_request"] = df["is_emotional_support_request"] == 1

rules_df["young_volunteer"] = df["is_young_volunteer"] == 1
rules_df["older_volunteer"] = df["is_older_volunteer"] == 1

rules_df["morning_request"] = df["is_morning_request"] == 1
rules_df["evening_request"] = df["is_evening_request"] == 1

# ================================
# Find frequent itemsets
# ================================
frequent_itemsets = apriori(rules_df, min_support=0.04, use_colnames=True)

# ================================
# Generate association rules
# ================================
rules = association_rules(frequent_itemsets, metric="confidence", min_threshold=0.65)

# ================================
# Keep only rules that predict success_high or success_low
# ================================
rules = rules[
    rules["consequents"].apply(lambda x: "success_high" in x or "success_low" in x)
]

# Rules with 3-5 features in the antecedent
rules["num_conditions"] = rules["antecedents"].apply(len)
rules = rules[(rules["num_conditions"] >= 3) & (rules["num_conditions"] <= 5)]

# Sort by confidence and lift
rules = rules.sort_values(by=["confidence", "lift"], ascending=False)

# ================================
# Save clean rules
# ================================
with open("association_rules.txt", "w", encoding="utf-8") as f:
    f.write("ASSOCIATION RULES FOR HERE4U AI MATCHING\n")
    f.write("========================================\n\n")

    if rules.empty:
        f.write("No strong association rules were found with the current thresholds.\n")
    else:
        for i, (_, row) in enumerate(rules.head(30).iterrows(), start=1):
            antecedents = sorted(list(row["antecedents"]))
            consequents = sorted(list(row["consequents"]))

            f.write(f"Rule {i}\n")
            f.write("IF:\n")
            for item in antecedents:
                f.write(f"  - {item}\n")

            f.write("THEN:\n")
            for item in consequents:
                f.write(f"  - {item}\n")

            f.write(f"Support: {row['support']:.3f}\n")
            f.write(f"Confidence: {row['confidence']:.3f}\n")
            f.write(f"Lift: {row['lift']:.3f}\n")
            f.write("\n")

rules.to_csv("association_rules.csv", index=False)

print("Association rules generated successfully!")
print("Saved files:")
print("- association_rules.txt")
print("- association_rules.csv")
print("\nTop rules:")
if rules.empty:
    print("No strong rules found. We may need to lower thresholds.")
else:
    print(
        rules[
            [
                "antecedents",
                "consequents",
                "support",
                "confidence",
                "lift",
                "num_conditions",
            ]
        ].head(10)
    )
