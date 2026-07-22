from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "historical_matches_features.csv"
FEATURE_IMPORTANCE_FILE = BASE_DIR / "feature_importance.csv"

GRAPH_DISTANCE_VS_RATING = BASE_DIR / "graph_distance_vs_rating.png"
GRAPH_EXPERIENCE_VS_RATING = BASE_DIR / "graph_experience_vs_rating.png"
GRAPH_HELP_TYPE_MATCH = BASE_DIR / "graph_help_type_match.png"
GRAPH_FEATURE_IMPORTANCE = BASE_DIR / "graph_feature_importance.png"


def load_data():
    """
    טוענת את קובצי הנתונים הנדרשים ליצירת הגרפים.
    """
    df = pd.read_csv(DATA_FILE)
    feature_importance = pd.read_csv(FEATURE_IMPORTANCE_FILE)

    required_columns = [
        "distance_km",
        "volunteer_experience_months",
        "help_type_match",
        "target_rating_score",
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Missing columns in dataset: {missing_columns}")

    if (
        "feature" not in feature_importance.columns
        or "importance" not in feature_importance.columns
    ):
        raise ValueError(
            "Feature importance file must contain 'feature' and 'importance' columns"
        )

    return df, feature_importance


def save_distance_vs_rating_graph(df):
    """
    יוצרת גרף שמציג את הקשר בין מרחק לבין ציון ההתאמה ההיסטורי.
    """
    plt.figure(figsize=(8, 5))
    plt.scatter(df["distance_km"], df["target_rating_score"], alpha=0.6)
    plt.xlabel("Distance (km)")
    plt.ylabel("Target Rating Score")
    plt.title("Distance vs Match Score")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(GRAPH_DISTANCE_VS_RATING, dpi=200)
    plt.close()


def save_experience_vs_rating_graph(df):
    """
    יוצרת גרף שמציג את הקשר בין ניסיון המתנדב לבין ציון ההתאמה.
    """
    plt.figure(figsize=(8, 5))
    plt.scatter(
        df["volunteer_experience_months"],
        df["target_rating_score"],
        alpha=0.6,
    )
    plt.xlabel("Volunteer Experience (months)")
    plt.ylabel("Target Rating Score")
    plt.title("Volunteer Experience vs Match Score")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(GRAPH_EXPERIENCE_VS_RATING, dpi=200)
    plt.close()


def save_help_type_match_graph(df):
    """
    יוצרת גרף שמראה האם התאמה בסוג העזרה קשורה לציון התאמה גבוה יותר.
    """
    plt.figure(figsize=(6, 5))
    df.boxplot(column="target_rating_score", by="help_type_match")
    plt.xlabel("Help Type Match (0 = No, 1 = Yes)")
    plt.ylabel("Target Rating Score")
    plt.title("Help Type Match vs Match Score")
    plt.suptitle("")
    plt.tight_layout()
    plt.savefig(GRAPH_HELP_TYPE_MATCH, dpi=200)
    plt.close()


def save_feature_importance_graph(feature_importance):
    """
    יוצרת גרף של עשרת הפיצ׳רים המשמעותיים ביותר במודל.
    """
    top_features = feature_importance.head(10).sort_values(
        by="importance",
        ascending=True,
    )

    plt.figure(figsize=(10, 6))
    plt.barh(top_features["feature"], top_features["importance"])
    plt.xlabel("Importance")
    plt.ylabel("Feature")
    plt.title("Top 10 Feature Importance")
    plt.grid(axis="x")
    plt.tight_layout()
    plt.savefig(GRAPH_FEATURE_IMPORTANCE, dpi=200)
    plt.close()


def main():
    df, feature_importance = load_data()

    save_distance_vs_rating_graph(df)
    save_experience_vs_rating_graph(df)
    save_help_type_match_graph(df)
    save_feature_importance_graph(feature_importance)

    print("Graphs were created successfully:")
    print(f"- {GRAPH_DISTANCE_VS_RATING.name}")
    print(f"- {GRAPH_EXPERIENCE_VS_RATING.name}")
    print(f"- {GRAPH_HELP_TYPE_MATCH.name}")
    print(f"- {GRAPH_FEATURE_IMPORTANCE.name}")


if __name__ == "__main__":
    main()
