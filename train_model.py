import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.tree import export_text

# ==========================================
# Load dataset
# ==========================================

df = pd.read_csv("historical_matches_features.csv")

print("Dataset loaded successfully")
print("Rows:", len(df))
print("Columns:", len(df.columns))

# ==========================================
# Drop non-numeric columns
# ==========================================

df = df.drop(
    columns=[
        "match_id",
        "request_id",
        "requester_id",
        "volunteer_id",
    ]
)

# ==========================================
# Define X and y
# ==========================================

X = df.drop(columns=["target_rating_score"])
y = df["target_rating_score"]

# ==========================================
# Train/Test split
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
)

# ==========================================
# Main model
# ==========================================

model = RandomForestRegressor(
    n_estimators=250,
    max_depth=10,
    random_state=42,
)

model.fit(X_train, y_train)

# ==========================================
# Predict
# ==========================================

y_pred = model.predict(X_test)

# ==========================================
# Evaluation
# ==========================================

mae = mean_absolute_error(y_test, y_pred)
mse = mean_squared_error(y_test, y_pred)
rmse = mse**0.5
r2 = r2_score(y_test, y_pred)

print("\n==============================")
print("MODEL EVALUATION RESULTS")
print("==============================")

print(f"MAE:  {mae:.4f}")
print(f"MSE:  {mse:.4f}")
print(f"RMSE: {rmse:.4f}")
print(f"R2:   {r2:.4f}")

# ==========================================
# Save evaluation results
# ==========================================

results_df = pd.DataFrame(
    {
        "actual_target_rating_score": y_test.values,
        "predicted_target_rating_score": y_pred,
    }
)

results_df["absolute_error"] = (
    results_df["actual_target_rating_score"]
    - results_df["predicted_target_rating_score"]
).abs()

results_df.to_csv("model_evaluation_results.csv", index=False)

print("\nSaved evaluation results to:")
print("model_evaluation_results.csv")

# ==========================================
# Feature Importance
# ==========================================

feature_importance = pd.DataFrame(
    {
        "feature": X.columns,
        "importance": model.feature_importances_,
    }
)

feature_importance = feature_importance.sort_values(
    by="importance",
    ascending=False,
)

feature_importance.to_csv("feature_importance.csv", index=False)

print("\nSaved feature importance to:")
print("feature_importance.csv")

print("\n==============================")
print("TOP FEATURE IMPORTANCE")
print("==============================")
print(feature_importance.head(15).to_string(index=False))

# ==========================================
# Decision Tree for explainability
# ==========================================

tree_model = DecisionTreeRegressor(
    max_depth=5,
    random_state=42,
)

tree_model.fit(X_train, y_train)

tree_rules = export_text(
    tree_model,
    feature_names=list(X.columns),
)

with open("decision_tree_rules.txt", "w", encoding="utf-8") as f:
    f.write(tree_rules)

print("\nSaved decision tree rules to:")
print("decision_tree_rules.txt")

print("\n==============================")
print("DECISION TREE RULES")
print("==============================")
print(tree_rules)

# ==========================================
# Save model
# ==========================================

joblib.dump(model, "match_model.pkl")

print("\nModel trained and saved successfully!")
print("Saved model to: match_model.pkl")
