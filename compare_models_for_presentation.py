from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor

try:
    from xgboost import XGBRegressor

    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "historical_matches_features.csv"
TARGET_COLUMN = "target_rating_score"

OUTPUT_MODEL_COMPARISON = BASE_DIR / "model_comparison_results.csv"
OUTPUT_FEATURE_IMPORTANCE = BASE_DIR / "feature_importance_top25.csv"
OUTPUT_MAE_BY_HELP_TYPE = BASE_DIR / "mae_by_help_type.csv"

GRAPH_MODEL_COMPARISON = BASE_DIR / "graph_model_comparison_mae.png"
GRAPH_FEATURE_IMPORTANCE = BASE_DIR / "graph_feature_importance_top25.png"
GRAPH_MAE_BY_HELP_TYPE = BASE_DIR / "graph_mae_by_help_type.png"

ID_AND_TEXT_COLUMNS = [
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


def load_dataset():
    """
    טוענת את קובץ הפיצ׳רים ששימש להשוואת המודלים.
    """
    df = pd.read_csv(DATA_FILE)

    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Missing target column: {TARGET_COLUMN}")

    return df


def prepare_dataset(df):
    """
    מפרידה בין פיצ׳רים לעמודת המטרה ומסירה עמודות מזהים וטקסט חופשי.
    """
    drop_columns = [col for col in ID_AND_TEXT_COLUMNS if col in df.columns]

    X = df.drop(columns=drop_columns + [TARGET_COLUMN])
    y = df[TARGET_COLUMN]

    X = pd.get_dummies(X, drop_first=True)
    X = X.fillna(0)

    return X, y


def split_dataset(X, y, df):
    """
    מחלקת את הדאטה לאימון ובדיקה ושומרת גם את האינדקסים לצורך ניתוח לפי סוג בקשה.
    """
    return train_test_split(
        X,
        y,
        df.index,
        test_size=0.2,
        random_state=42,
    )


def create_models():
    """
    מגדירה את המודלים שנבדקו בפרויקט.
    """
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

    return models


def evaluate_models(models, X_train, X_test, y_train, y_test):
    """
    מאמנת את המודלים ומחשבת MAE, RMSE ו־R2 לכל מודל.
    """
    results = []
    predictions = {}

    for model_name, model in models.items():
        model.fit(X_train, y_train)
        predicted_values = model.predict(X_test)

        mae = mean_absolute_error(y_test, predicted_values)
        mse = mean_squared_error(y_test, predicted_values)
        rmse = mse**0.5
        r2 = r2_score(y_test, predicted_values)

        results.append(
            {
                "model": model_name,
                "MAE": round(mae, 4),
                "RMSE": round(rmse, 4),
                "R2": round(r2, 4),
            }
        )

        predictions[model_name] = predicted_values

    results_df = pd.DataFrame(results)
    results_df.to_csv(OUTPUT_MODEL_COMPARISON, index=False)

    return results_df, predictions


def save_model_comparison_graph(results_df):
    """
    יוצרת גרף השוואת מודלים לפי MAE.
    """
    plt.figure(figsize=(8, 5))
    plt.bar(results_df["model"], results_df["MAE"])
    plt.title("Model Comparison by MAE")
    plt.xlabel("Model")
    plt.ylabel("MAE - Lower is Better")
    plt.tight_layout()
    plt.savefig(GRAPH_MODEL_COMPARISON, dpi=200)
    plt.close()


def save_decision_tree_feature_importance(models, feature_names):
    """
    שומרת ומציגה את 25 הפיצ׳רים המשפיעים ביותר במודל Decision Tree.
    """
    decision_tree = models["Decision Tree"]

    feature_importance = pd.DataFrame(
        {
            "feature": feature_names,
            "importance": decision_tree.feature_importances_,
        }
    )

    feature_importance = feature_importance.sort_values(
        by="importance",
        ascending=False,
    )

    feature_importance.head(25).to_csv(OUTPUT_FEATURE_IMPORTANCE, index=False)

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
    plt.savefig(GRAPH_FEATURE_IMPORTANCE, dpi=220)
    plt.close()


def detect_help_type(row):
    """
    מזהה את סוג הבקשה לצורך ניתוח שגיאת חיזוי לפי קטגוריות.
    """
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


def save_prediction_error_by_help_type(df, y_test, idx_test, predictions):
    """
    מחשבת ושומרת את שגיאת החיזוי של Decision Tree לפי סוג בקשת עזרה.
    """
    test_df = df.loc[idx_test].copy()

    test_df["true_score"] = y_test.values
    test_df["predicted_score"] = predictions["Decision Tree"]
    test_df["absolute_error"] = (
        test_df["true_score"] - test_df["predicted_score"]
    ).abs()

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
    mae_by_help_type["avg_predicted_score"] = mae_by_help_type[
        "avg_predicted_score"
    ].round(4)

    mae_by_help_type = mae_by_help_type.sort_values(by="MAE", ascending=True)
    mae_by_help_type.to_csv(OUTPUT_MAE_BY_HELP_TYPE, index=False)

    plt.figure(figsize=(9, 5))
    plt.bar(mae_by_help_type["help_type_group"], mae_by_help_type["MAE"])
    plt.title("Prediction Error by Help Type")
    plt.xlabel("Help Type")
    plt.ylabel("MAE - Lower is Better")

    for index, row in mae_by_help_type.iterrows():
        position = list(mae_by_help_type.index).index(index)
        plt.text(
            position,
            row["MAE"],
            f'n={int(row["cases"])}',
            ha="center",
            va="bottom",
        )

    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(GRAPH_MAE_BY_HELP_TYPE, dpi=220)
    plt.close()


def main():
    df = load_dataset()
    X, y = prepare_dataset(df)

    X_train, X_test, y_train, y_test, idx_train, idx_test = split_dataset(X, y, df)

    models = create_models()
    results_df, predictions = evaluate_models(
        models,
        X_train,
        X_test,
        y_train,
        y_test,
    )

    save_model_comparison_graph(results_df)
    save_decision_tree_feature_importance(models, X.columns)
    save_prediction_error_by_help_type(df, y_test, idx_test, predictions)

    print("Model comparison completed")
    print(results_df.to_string(index=False))

    if not XGBOOST_AVAILABLE:
        print("Note: XGBoost is not installed, so it was skipped.")


if __name__ == "__main__":
    main()
