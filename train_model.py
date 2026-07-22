from pathlib import Path

import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor, export_text
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "historical_matches_features.csv"
MODEL_OUTPUT = BASE_DIR / "backend" / "backend_fastapi" / "app" / "match_model.pkl"

TARGET_COLUMN = "target_rating_score"

ID_COLUMNS = [
    "match_id",
    "request_id",
    "requester_id",
    "volunteer_id",
]


def load_dataset():
    """
    טוענת את קובץ הדאטה לאחר Feature Engineering.
    """
    df = pd.read_csv(DATA_FILE)

    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Missing target column: {TARGET_COLUMN}")

    return df


def prepare_features(df):
    """
    מפרידה בין פיצ׳רים לבין עמודת המטרה ומסירה מזהים שאינם אמורים להיכנס למודל.
    """
    drop_columns = [col for col in ID_COLUMNS if col in df.columns]

    X = df.drop(columns=drop_columns + [TARGET_COLUMN])
    y = df[TARGET_COLUMN]

    X = pd.get_dummies(X, drop_first=True)
    X = X.fillna(0)

    return X, y


def train_decision_tree(X_train, y_train):
    """
    מאמנת Decision Tree שנבחר בגלל יכולת ההסבר שלו למנהל המערכת.
    """
    model = DecisionTreeRegressor(
        max_depth=5,
        random_state=42,
    )

    model.fit(X_train, y_train)
    return model


def evaluate_model(model, X_test, y_test):
    """
    מחשבת מדדי הערכה בסיסיים עבור המודל.
    """
    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    mse = mean_squared_error(y_test, predictions)
    rmse = mse**0.5
    r2 = r2_score(y_test, predictions)

    results_df = pd.DataFrame(
        {
            "actual_target_rating_score": y_test.values,
            "predicted_target_rating_score": predictions,
        }
    )

    results_df["absolute_error"] = (
        results_df["actual_target_rating_score"]
        - results_df["predicted_target_rating_score"]
    ).abs()

    results_df.to_csv(BASE_DIR / "model_evaluation_results.csv", index=False)

    return mae, rmse, r2


def save_feature_importance(model, feature_names):
    """
    שומרת את חשיבות הפיצ׳רים של עץ ההחלטה לצורך ניתוח והצגה.
    """
    feature_importance = pd.DataFrame(
        {
            "feature": feature_names,
            "importance": model.feature_importances_,
        }
    )

    feature_importance = feature_importance.sort_values(
        by="importance",
        ascending=False,
    )

    feature_importance.to_csv(BASE_DIR / "feature_importance.csv", index=False)
    feature_importance.head(25).to_csv(
        BASE_DIR / "feature_importance_top25.csv",
        index=False,
    )

    return feature_importance


def save_tree_rules(model, feature_names):
    """
    שומרת את כללי עץ ההחלטה לקובץ טקסט, כדי שאפשר יהיה להסביר את המודל.
    """
    tree_rules = export_text(
        model,
        feature_names=list(feature_names),
    )

    with open(BASE_DIR / "decision_tree_rules.txt", "w", encoding="utf-8") as file:
        file.write(tree_rules)


def main():
    df = load_dataset()
    X, y = prepare_features(df)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
    )

    model = train_decision_tree(X_train, y_train)
    mae, rmse, r2 = evaluate_model(model, X_test, y_test)

    feature_importance = save_feature_importance(model, X.columns)
    save_tree_rules(model, X.columns)

    MODEL_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_OUTPUT)

    print("Model training completed")
    print(f"Rows: {len(df)}")
    print(f"Features: {len(X.columns)}")
    print(f"MAE: {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")
    print(f"R2: {r2:.4f}")
    print(f"Model saved to: {MODEL_OUTPUT}")
    print("\nTop 10 features:")
    print(feature_importance.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
