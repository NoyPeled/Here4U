import pandas as pd
import matplotlib.pyplot as plt

# ================================
# Load data
# ================================
df = pd.read_csv("historical_matches_features.csv")
feature_importance = pd.read_csv("feature_importance.csv")

# ================================
# Graph 1: Distance vs Target Rating
# ================================
plt.figure(figsize=(8, 5))
plt.scatter(df["distance_km"], df["target_rating_score"], alpha=0.6)
plt.xlabel("Distance (km)")
plt.ylabel("Target Rating Score")
plt.title("Distance vs Match Success Score")
plt.grid(True)
plt.savefig("graph_distance_vs_rating.png", bbox_inches="tight")
plt.close()

# ================================
# Graph 2: Volunteer Experience vs Target Rating
# ================================
plt.figure(figsize=(8, 5))
plt.scatter(df["volunteer_experience_months"], df["target_rating_score"], alpha=0.6)
plt.xlabel("Volunteer Experience (months)")
plt.ylabel("Target Rating Score")
plt.title("Volunteer Experience vs Match Success Score")
plt.grid(True)
plt.savefig("graph_experience_vs_rating.png", bbox_inches="tight")
plt.close()

# ================================
# Graph 3: Help Type Match vs Target Rating
# ================================
plt.figure(figsize=(6, 5))
df.boxplot(column="target_rating_score", by="help_type_match")
plt.xlabel("Help Type Match (0 = No, 1 = Yes)")
plt.ylabel("Target Rating Score")
plt.title("Help Type Match vs Match Success Score")
plt.suptitle("")
plt.savefig("graph_help_type_match.png", bbox_inches="tight")
plt.close()

# ================================
# Graph 4: Feature Importance
# ================================
top_features = feature_importance.head(10)

plt.figure(figsize=(10, 6))
plt.barh(top_features["feature"], top_features["importance"])
plt.xlabel("Importance")
plt.ylabel("Feature")
plt.title("Top 10 Feature Importance")
plt.gca().invert_yaxis()
plt.grid(axis="x")
plt.savefig("graph_feature_importance.png", bbox_inches="tight")
plt.close()

print("Graphs created successfully!")
print("Saved files:")
print("- graph_distance_vs_rating.png")
print("- graph_experience_vs_rating.png")
print("- graph_help_type_match.png")
print("- graph_feature_importance.png")
