תרשים 1: יצירת משתמש (Sign Up)

מטרה: ליצור משתמש חדש במערכת.

Flow (שלבים):

המשתמש ממלא פרטים: full_name, phone, role

האפליקציה שולחת בקשה לשרת: POST /users

השרת בודק שחובה יש full_name

השרת שומר את המשתמש ב־DB: INSERT INTO users

השרת מחזיר תשובה: 201 Created + id

האפליקציה שומרת את user_id לשימוש בהמשך (למשל בזיכרון/Storage)

DB write: users ✅

תרשים 2: שליחת מיקום תקופתית (Periodic Location Update)

זה בדיוק מה שהמרצה העיר עליו: יש שני חלקים — שליחה וגם שמירה ב־DB.

Flow (שלבים):

האפליקציה אוספת מיקום (lat, lng) מהמכשיר

כל X זמן (למשל כל 30 שניות/דקה) היא שולחת לשרת: POST /locations

השרת בודק שיש: user_id, lat, lng

השרת שומר ב־DB: INSERT INTO locations

השרת מחזיר 201 Created

(אופציונלי למינימום) האפליקציה מציגה “מיקום עודכן”

DB write: locations ✅
הערת מרצה: “שליחה” = שלב 2, “שמירה” = שלב 4 (מצוין להדגיש בדוח)

תרשים 3: פתיחת בקשה לעזרה (Create Request)

Flow (שלבים):

משתמש נזקק ממלא: category, description

האפליקציה שולחת: POST /requests (נוסיף endpoint בהמשך, אבל התרשים כבר קיים)

השרת בודק needy_user_id תקין והסטטוס מתחיל כ־open

השרת שומר ב־DB: INSERT INTO requests

השרת מחזיר 201 Created עם request_id

האפליקציה מציגה שהבקשה נפתחה

DB write: requests ✅

טקסט מוכן להדבקה ל־FLOWS.md

תדביקי את זה לקובץ FLOWS.md:

# Flowcharts (MVP) – Here4U

מסמך זה מתאר תרשימי זרימה (Flowcharts) עבור ה-MVP של מערכת Here4U.
בכל תרשים מצוינים שלבי הבקשה מהאפליקציה לשרת וכן נקודות שבהן מתבצעת שמירה בבסיס הנתונים.

---

## Flow 1: Sign Up – יצירת משתמש

1. המשתמש מזין: full_name, phone, role
2. האפליקציה שולחת POST /users
3. השרת מאמת ש-full_name קיים
4. השרת מבצע INSERT INTO users (שמירה ב-DB)
5. השרת מחזיר 201 + id
6. האפליקציה שומרת user_id לשימוש עתידי

DB write: users

---

## Flow 2: Periodic Location Update – שליחת מיקום תקופתית

1. האפליקציה קוראת lat,lng מהמכשיר
2. אחת ל-X זמן האפליקציה שולחת POST /locations
3. השרת מאמת: user_id, lat, lng
4. השרת מבצע INSERT INTO locations (שמירה ב-DB)
5. השרת מחזיר 201
6. האפליקציה יכולה להציג “מיקום עודכן”

DB write: locations  
הערה: התהליך כולל שני חלקים: (א) שליחת עדכון (שלב 2) ו-(ב) שמירת העדכון בבסיס הנתונים (שלב 4).

---

## Flow 3: Create Request – פתיחת בקשה לעזרה

1. משתמש נזקק מזין category, description
2. האפליקציה שולחת POST /requests
3. השרת מאמת שהמשתמש קיים ומגדיר status=open
4. השרת מבצע INSERT INTO requests (שמירה ב-DB)
5. השרת מחזיר 201 + request_id
6. האפליקציה מציגה שהבקשה נפתחה

DB write: requests
