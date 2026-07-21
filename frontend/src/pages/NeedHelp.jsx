import { useState } from "react";
import { Link } from "react-router-dom";
import { createHelpRequest } from "../api/helpRequests";

export default function NeedHelp() {
  const [category, setCategory] = useState("קניות");
  const [description, setDescription] = useState("");
  const [urgency, setUrgency] = useState("רגיל");

  // ====== מיקום לבקשת עזרה ======
  const [coords, setCoords] = useState(null); // { lat, lng, accuracy }
  const [locationError, setLocationError] = useState("");
  const [gettingLocation, setGettingLocation] = useState(false);

  function getLocationOnce() {
    setLocationError("");

    if (!navigator.geolocation) {
      setLocationError("הדפדפן לא תומך במיקום (Geolocation).");
      return;
    }

    setGettingLocation(true);

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = pos.coords.latitude;
        const lng = pos.coords.longitude;
        const accuracy = pos.coords.accuracy;

        setCoords({ lat, lng, accuracy });
        setGettingLocation(false);
      },
      () => {
        setLocationError("לא אושר מיקום או שיש בעיה במיקום בדפדפן.");
        setGettingLocation(false);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();

    // חובה מיקום כדי שנוכל לעשות matching
    if (!coords) {
      alert("חייבים לקחת מיקום לפני שליחת בקשה (לחצי 'הפעל מיקום').");
      return;
    }

    const payload = {
      helpType: category,
      urgency,
      description,
      status: "pending",

      lat: coords.lat,
      lng: coords.lng,
      accuracy: coords.accuracy,
    };

    console.log("NEW HELP REQUEST:", payload);

    try {
      const result = await createHelpRequest(payload);
      console.log("SAVED:", result);
      alert("✅ בקשת העזרה נשלחה בהצלחה!");

      // ניקוי הטופס אחרי שמירה
      setDescription("");
      setCategory("קניות");
      setUrgency("רגיל");
      setCoords(null);
      setLocationError("");
    } catch (err) {
      console.error("ERROR:", err);
      alert("משהו נכשל בשמירה ❌ תראי Console");
    }
  }

  return (
    <div className="card" dir="rtl">
      <h2>בקשת עזרה</h2>

      {/* כרטיס קטן למיקום */}
      <div
        style={{
          marginBottom: 12,
          padding: 10,
          border: "1px solid #ddd",
          borderRadius: 8,
        }}
      >
        <div
          style={{
            display: "flex",
            gap: 8,
            flexWrap: "wrap",
            alignItems: "center",
          }}
        >
          <button
            className="btn"
            type="button"
            onClick={getLocationOnce}
            disabled={gettingLocation}
          >
            {gettingLocation ? "לוקח מיקום..." : "הפעל מיקום"}
          </button>

          {coords ? (
            <span style={{ fontSize: 13, opacity: 0.9 }}>מיקום נקלט ✅</span>
          ) : (
            <span style={{ fontSize: 13, opacity: 0.9 }}>עדיין אין מיקום</span>
          )}
        </div>

        {coords && (
          <div
            style={{
              marginTop: 8,
              fontSize: 13,
              color: "#166534",
              background: "#dcfce7",
              padding: "8px",
              borderRadius: "8px",
            }}
          >
            ✅ המיקום נקלט בהצלחה וישמש למציאת מתנדבים קרובים.
          </div>
        )}

        {locationError && (
          <div style={{ marginTop: 8, color: "crimson", fontSize: 13 }}>
            <b>שגיאה:</b> {locationError}
          </div>
        )}
      </div>

      <form onSubmit={handleSubmit} className="form">
        <label className="label">
          סוג עזרה
          <select
            className="input"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="קניות">קניות</option>
            <option value="הסעה">הסעה</option>
            <option value="תיקון קטן בבית">תיקון קטן בבית</option>
            <option value="ליווי">ליווי</option>
            <option value="אחר">אחר</option>
          </select>
        </label>

        <label className="label">
          תיאור קצר
          <textarea
            className="input"
            rows="4"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="לדוגמה: צריכה עזרה בקניות בסופר היום בערב..."
            required
          />
        </label>

        <label className="label">
          דחיפות
          <select
            className="input"
            value={urgency}
            onChange={(e) => setUrgency(e.target.value)}
          >
            <option value="נמוכה">נמוכה</option>
            <option value="רגילה">רגילה</option>
            <option value="גבוהה">גבוהה</option>
          </select>
        </label>

        <div className="actions">
          <button className="btn primary" type="submit">
            שליחת בקשה
          </button>

          <Link className="btn" to="/">
            חזרה
          </Link>
        </div>
      </form>
    </div>
  );
}
