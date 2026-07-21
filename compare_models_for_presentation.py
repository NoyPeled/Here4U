import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor

try:
    from xgboost import XGBRegressor

    XGBOOST_AVAILABLE = True
except Exception:
    XGBOOST_AVAILABLE = False


DATA_FILE = "historical_matches_features.csv"
TARGET_COL = "target_rating_score"


df = pd.read_csv(DATA_FILE)

print("Dataset loaded")
print("Rows:", len(df))
print("Columns:", len(df.columns))

# Keep group columns for later analysis
group_help_type = df["help_type"] if "help_type" in df.columns else None
group_urgency = df["urgency"] if "urgency" in df.columns else None

# Remove non-feature columns
drop_cols = [
    TARGET_COL,
    "match_id",
    "request_id",
    "requester_id",
    "volunteer_id",
    "request_datetime",
    "createdAt",
    "createdAtTs",
    "description",
    "notes",
]

drop_cols = [col for col in drop_cols if col in df.columns]

X = df.drop(columns=drop_cols)
y = df[TARGET_COL]

# Convert categorical columns to numeric
X = pd.get_dummies(X, drop_first=True)

# Fill missing values
X = X.fillna(0)

X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
    X,
    y,
    df.index,
    test_size=0.2,
    random_state=42,
)

models = {
    "Decision Tree": DecisionTreeRegressor(
        max_depth=5,
        random_state=42,
    ),
    "Random Forest": RandomForestRegressor(
        n_estimators=100,
        max_depth=6,
        random_state=42,
    ),
}

if XGBOOST_AVAILABLE:
    models["XGBoost"] = XGBRegressor(
        n_estimators=120,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=42,
        objective="reg:squarederror",
    )
else:
    print("XGBoost is not installed. Run: pip install xgboost")


results = []
predictions = {}

for name, model in models.items():
    model.fit(X_train, y_train)
    preds = model.predict(X_test)

    mae = mean_absolute_error(y_test, preds)
    mse = mean_squared_error(y_test, preds)
    rmse = mse**0.5
    r2 = r2_score(y_test, preds)

    results.append(
        {
            "model": name,
            "MAE": round(mae, 4),
            "RMSE": round(rmse, 4),
            "R2": round(r2, 4),
        }
    )

    predictions[name] = preds

results_df = pd.DataFrame(results)
results_df.to_csv("model_comparison_results.csv", index=False)

print("\nMODEL COMPARISON")
print(results_df)


# ==============================
# Graph 1: Model Comparison by MAE
# ==============================

plt.figure(figsize=(8, 5))
plt.bar(results_df["model"], results_df["MAE"])
plt.title("Model Comparison by MAE")
plt.xlabel("Model")
plt.ylabel("MAE - Lower is Better")
plt.tight_layout()
plt.savefig("graph_model_comparison_mae.png", dpi=200)
plt.close()


# ==============================
# Graph 2: Top 25 Feature Importance
# Decision Tree model
# ==============================

decision_tree = models["Decision Tree"]

feature_importance = pd.DataFrame(
    {
        "feature": X.columns,
        "importance": decision_tree.feature_importances_,
    }
)

feature_importance = feature_importance.sort_values(
    by="importance",
    ascending=False,
)

feature_importance.to_csv("feature_importance_top25.csv", index=False)

top_features = feature_importance.head(25).sort_values(
    by="importance",
    ascending=True,
)

plt.figure(figsize=(9, 8))
plt.barh(top_features["feature"], top_features["importance"])
plt.title("Top 25 Feature Importance - Decision Tree")
plt.xlabel("Importance")
plt.ylabel("Feature")
plt.tight_layout()
plt.savefig("graph_feature_importance_top25.png", dpi=220)
plt.close()


# ==============================
# Graph 3: Prediction Error by Help Type
# using Decision Tree
# ==============================

saved_help_type_graph = False

test_df = df.loc[idx_test].copy()
test_df["true_score"] = y_test.values
test_df["predicted_score"] = predictions["Decision Tree"]
test_df["absolute_error"] = abs(test_df["true_score"] - test_df["predicted_score"])


def detect_help_type(row):
    if "help_type" in row and pd.notna(row["help_type"]):
        return str(row["help_type"])

    if row.get("is_food_request", 0) == 1:
        return "Food"

    if row.get("is_medicine_request", 0) == 1:
        return "Medicine"

    if row.get("is_shopping_request", 0) == 1:
        return "Shopping"

    if row.get("is_transport_request", 0) == 1:
        return "Transport"

    if row.get("is_emotional_support_request", 0) == 1:
        return "Emotional Support"

    return "Other"


test_df["help_type_group"] = test_df.apply(detect_help_type, axis=1)

mae_by_help_type = (
    test_df.groupby("help_type_group", observed=True)
    .agg(
        MAE=("absolute_error", "mean"),
        cases=("absolute_error", "count"),
        avg_true_score=("true_score", "mean"),
        avg_predicted_score=("predicted_score", "mean"),
    )
    .reset_index()
)

mae_by_help_type["MAE"] = mae_by_help_type["MAE"].round(4)
mae_by_help_type["avg_true_score"] = mae_by_help_type["avg_true_score"].round(4)
mae_by_help_type["avg_predicted_score"] = mae_by_help_type["avg_predicted_score"].round(
    4
)

# Sort from lowest error to highest error
mae_by_help_type = mae_by_help_type.sort_values(by="MAE", ascending=True)

mae_by_help_type.to_csv("mae_by_help_type.csv", index=False)

plt.figure(figsize=(9, 5))

plt.bar(
    mae_by_help_type["help_type_group"],
    mae_by_help_type["MAE"],
)

plt.title("Prediction Error by Help Type")
plt.xlabel("Help Type")
plt.ylabel("MAE - Lower is Better")

for i, row in mae_by_help_type.iterrows():
    plt.text(
        list(mae_by_help_type.index).index(i),
        row["MAE"],
        f'n={int(row["cases"])}',
        ha="center",
        va="bottom",
    )

plt.xticks(rotation=20)
plt.tight_layout()
plt.savefig("graph_mae_by_help_type.png", dpi=220)
plt.close()

saved_help_type_graph = True


print("\nSaved files:")
print("- model_comparison_results.csv")
print("- graph_model_comparison_mae.png")
print("- feature_importance_top25.csv")
print("- graph_feature_importance_top25.png")

if saved_help_type_graph:
    print("- mae_by_help_type.csv")
    print("- graph_mae_by_help_type.png")
