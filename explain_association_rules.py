import pandas as pd

rules = pd.read_csv("association_rules.csv")


def clean_item(item):
    item = item.strip().replace("'", "").replace('"', "")

    translations = {
        "success_high": "ההתאמה צפויה להצליח בציון גבוה",
        "success_low": "ההתאמה צפויה להצליח בציון נמוך",
        "distance_low": "המרחק בין המתנדב לפונה נמוך",
        "distance_medium": "המרחק בין המתנדב לפונה בינוני",
        "distance_high": "המרחק בין המתנדב לפונה גבוה",
        "travel_time_short": "זמן הנסיעה קצר",
        "travel_time_long": "זמן הנסיעה ארוך",
        "urgency_high": "הבקשה דחופה",
        "urgency_low": "הבקשה אינה דחופה",
        "experience_high": "למתנדב יש ניסיון גבוה",
        "experience_low": "למתנדב יש ניסיון נמוך",
        "cancel_rate_low": "למתנדב יש אחוז ביטולים נמוך",
        "cancel_rate_high": "למתנדב יש אחוז ביטולים גבוה",
        "response_fast": "המתנדב מגיב מהר",
        "response_slow": "המתנדב מגיב לאט",
        "historical_rating_high": "למתנדב יש דירוג היסטורי גבוה",
        "historical_rating_low": "למתנדב יש דירוג היסטורי נמוך",
        "help_type_match_yes": "יש התאמה בין סוג הבקשה לסוג ההתנדבות",
        "help_type_match_no": "אין התאמה בין סוג הבקשה לסוג ההתנדבות",
        "same_city_yes": "המתנדב והפונה מאותה עיר",
        "same_city_no": "המתנדב והפונה מערים שונות",
        "gender_match_yes": "יש התאמת מגדר בין הפונה למתנדב",
        "elderly_requester_yes": "הפונה הוא אדם מבוגר",
        "night_request_yes": "הבקשה נפתחה בשעות לילה",
        "weekend_yes": "הבקשה נפתחה בסוף שבוע",
        "completed_many": "למתנדב יש הרבה בקשות שהושלמו בעבר",
        "food_request": "הבקשה היא בקשת מזון",
        "medicine_request": "הבקשה היא בקשה רפואית",
        "shopping_request": "הבקשה היא בקשת קניות",
        "transport_request": "הבקשה היא בקשת הסעה",
        "emotional_support_request": "הבקשה היא בקשת תמיכה רגשית",
        "young_volunteer": "המתנדב צעיר יחסית",
        "older_volunteer": "המתנדב מבוגר יחסית",
        "morning_request": "הבקשה נפתחה בשעות הבוקר",
        "evening_request": "הבקשה נפתחה בשעות הערב",
    }

    return translations.get(item, item)


def parse_frozenset_text(text):
    text = str(text)
    text = text.replace("frozenset({", "")
    text = text.replace("})", "")
    text = text.replace("{", "").replace("}", "")

    if text.strip() == "":
        return []

    return [clean_item(x) for x in text.split(",")]


rules = rules.sort_values(by=["confidence", "lift"], ascending=False)

with open("association_rules_explained.txt", "w", encoding="utf-8") as f:
    f.write("הסבר קריא של Association Rules עבור Here4U\n")
    f.write("=========================================\n\n")

    for i, row in rules.head(15).iterrows():
        antecedents = parse_frozenset_text(row["antecedents"])
        consequents = parse_frozenset_text(row["consequents"])

        f.write(f"Rule {i + 1}\n")
        f.write("כאשר מתקיימים התנאים הבאים:\n")

        for item in antecedents:
            f.write(f"- {item}\n")

        f.write("\nהמודל מזהה כי לרוב מתקבלת התוצאה:\n")
        for item in consequents:
            f.write(f"- {item}\n")

        f.write("\nמדדים:\n")
        f.write(f"- Support: {row['support']:.3f}\n")
        f.write(f"- Confidence: {row['confidence']:.3f}\n")
        f.write(f"- Lift: {row['lift']:.3f}\n")
        f.write("\n-----------------------------------------\n\n")

print("Created association_rules_explained.txt successfully!")
