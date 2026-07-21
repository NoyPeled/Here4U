import { useEffect, useRef, useState } from "react";
import { Link, Navigate } from "react-router-dom";

const LOCAL_API_BASE = "http://127.0.0.1:8000";

const PHONE_API_BASE =
  "https://serves-images-clothes-organised.trycloudflare.com";

const API_BASE =
  window.location.hostname === "localhost" ||
  window.location.hostname === "127.0.0.1"
    ? LOCAL_API_BASE
    : PHONE_API_BASE;

export default function Volunteer() {
  const role = localStorage.getItem("role");
  const loggedUserName = localStorage.getItem("userName") || "";
  const loggedUserPhone = localStorage.getItem("userPhone") || "";

  if (role !== "volunteer" && role !== "admin") {
    return <Navigate to="/login" />;
  }
  // ====== טופס התנדבות ======
  const [fullName] = useState(loggedUserName);
  const [phone] = useState(loggedUserPhone);
  const [category, setCategory] = useState("קניות");
  const [availability, setAvailability] = useState("ערב");
  const [volunteerSubmitted, setVolunteerSubmitted] = useState(false);

  // ====== Matching / Requests ======
  const volunteerId = "demo-volunteer-1";

  const [helpRequests, setHelpRequests] = useState([]);
  const [loadingRequests, setLoadingRequests] = useState(true);
  const [requestsError, setRequestsError] = useState("");

  // ====== מיקום ======
  const [locationEnabled, setLocationEnabled] = useState(false);
  const [coords, setCoords] = useState(null); // { lat, lng, accuracy }
  const [lastSent, setLastSent] = useState("");
  const [locationError, setLocationError] = useState("");
  const intervalRef = useRef(null);

  // ====== פורמט מרחק יפה להצגה ======
  function formatDistance(distanceKm) {
    if (
      distanceKm === null ||
      distanceKm === undefined ||
      Number.isNaN(distanceKm)
    ) {
      return "לא ידוע";
    }

    const km = Number(distanceKm);

    if (km < 1) {
      const meters = Math.round(km * 1000);
      return `${meters} מטר`;
    }

    return `${km.toFixed(2)} ק״מ`;
  }

  async function loadMatches() {
    try {
      setLoadingRequests(true);
      setRequestsError("");

      const res = await fetch(`${API_BASE}/matches/${volunteerId}`);
      const data = await res.json();

      if (!res.ok || !data?.ok) {
        throw new Error(data?.error || "שגיאה בהבאת Matches מהשרת");
      }

      const items = Array.isArray(data?.items) ? data.items : [];
      setHelpRequests(items);
    } catch (err) {
      setRequestsError(err?.message || "שגיאה בהבאת בקשות עזרה (matching)");
    } finally {
      setLoadingRequests(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();

    const payload = {
      fullName,
      phone,
      category,
      availability,
      createdAt: new Date().toISOString(),
    };

    console.log("NEW VOLUNTEER:", payload);

    setVolunteerSubmitted(true);
    loadMatches();

    alert("✅ פרטי ההתנדבות נשלחו בהצלחה! כעת יוצגו בקשות עזרה מתאימות.");
  }

  async function sendLocationOnce() {
    if (!navigator.geolocation) {
      setLocationError("הדפדפן לא תומך במיקום (Geolocation).");
      return;
    }

    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = pos.coords.latitude;
        const lng = pos.coords.longitude;
        const accuracy = pos.coords.accuracy;

        setCoords({ lat, lng, accuracy });

        try {
          setLocationError("");

          const res = await fetch(`${API_BASE}/location-update`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              volunteerId,
              lat,
              lng,
              accuracy,
              timestamp: new Date().toISOString(),
            }),
          });

          if (!res.ok) throw new Error("השרת החזיר שגיאה (לא 200).");

          setLastSent(new Date().toLocaleTimeString());

          // אחרי עדכון מיקום - נרענן גם את ה-matching
          loadMatches();
        } catch (err) {
          setLocationError(err?.message || "שגיאה בשליחת המיקום לשרת");
        }
      },
      () => {
        setLocationError("לא אושר מיקום או שיש בעיה במיקום בדפדפן.");
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  }

  function startLocation() {
    sendLocationOnce();
    intervalRef.current = setInterval(sendLocationOnce, 10000);
    setLocationEnabled(true);
    setLocationError("");
  }

  function stopLocation() {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    setLocationEnabled(false);
  }

  useEffect(() => {
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);
  function getVolunteerFriendlyReason(req) {
    const rawReason = String(req.reason || req.aiReason || "");

    const managerOnlyReasons = [
      "מתנדב עם דירוג גבוה",
      "דירוג מתנדב גבוה",
      "זמין לעזרה",
      "זמין כרגע",
      "ניסיון גבוה",
      "ניסיון קודם משמעותי",
      "סיכוי גבוה להגעה מהירה",
      "זמן תגובה מהיר",
    ];

    const parts = rawReason
      .split(",")
      .map((part) => part.trim())
      .filter(Boolean)
      .filter(
        (part) => !managerOnlyReasons.some((blocked) => part.includes(blocked)),
      )
      .map((part) => {
        if (part.includes("התאמה לסוג העזרה")) {
          return "הבקשה מתאימה לתחום ההתנדבות שבחרת";
        }

        if (part.includes("קרוב מאוד למיקום הבקשה")) {
          return "הבקשה קרובה מאוד למיקום הנוכחי שלך";
        }

        if (part.includes("קרוב למיקום הבקשה")) {
          return "הבקשה קרובה למיקום הנוכחי שלך";
        }

        if (part.includes("מתאים לבקשה דחופה")) {
          return "הבקשה מוגדרת בדחיפות גבוהה";
        }

        return part;
      });

    const uniqueParts = [...new Set(parts)];

    if (uniqueParts.length === 0) {
      return "הבקשה מתאימה לתחום ההתנדבות ולמיקום שלך.";
    }

    return uniqueParts.join(", ");
  }

  return (
    <div
      className="page"
      dir="rtl"
      style={{
        maxWidth: "1400px",
        width: "100%",
        margin: "0 auto",
        padding: "20px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <h1 className="title">התנדבות</h1>

      {/* מיקום */}
      <div
        className="card"
        style={{
          marginBottom: 16,
          width: "100%",
          maxWidth: "760px",
          marginInline: "auto",
        }}
      >
        <h2 className="subtitle">עדכון מיקום מתנדב</h2>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {!locationEnabled ? (
            <button
              className="primaryBtn"
              type="button"
              onClick={startLocation}
            >
              הפעל מיקום
            </button>
          ) : (
            <button
              className="secondaryBtn"
              type="button"
              onClick={stopLocation}
            >
              עצור מיקום
            </button>
          )}

          <button
            className="secondaryBtn"
            type="button"
            onClick={sendLocationOnce}
            disabled={!locationEnabled}
            title={!locationEnabled ? "קודם הפעילי מיקום" : "שליחה ידנית"}
          >
            שלח מיקום עכשיו
          </button>

          <button className="secondaryBtn" type="button" onClick={loadMatches}>
            רענון התאמות
          </button>
        </div>

        <div style={{ marginTop: 12, lineHeight: 1.7 }}>
          {coords ? (
            <div
              style={{
                color: "#166534",
                background: "#dcfce7",
                padding: "8px",
                borderRadius: "8px",
                fontSize: "14px",
              }}
            >
              ✅ המיקום פעיל ונשלח למערכת לצורך חישוב התאמות קרובות.
            </div>
          ) : (
            <div
              style={{
                color: "#64748b",
                background: "#f1f5f9",
                padding: "8px",
                borderRadius: "8px",
                fontSize: "14px",
              }}
            >
              עדיין לא הופעל מיקום.
            </div>
          )}

          {lastSent && (
            <div
              style={{ marginTop: "8px", fontSize: "13px", color: "#475569" }}
            >
              <b>עודכן לאחרונה:</b> {lastSent}
            </div>
          )}

          {locationError && (
            <div style={{ color: "crimson", marginTop: "8px" }}>
              <b>שגיאה:</b> {locationError}
            </div>
          )}
        </div>
      </div>

      {/* טופס התנדבות */}
      <div
        className="card"
        style={{
          width: "100%",
          maxWidth: "760px",
          marginInline: "auto",
          marginBottom: 16,
        }}
      >
        <form onSubmit={handleSubmit}>
          <div
            style={{
              marginBottom: "12px",
              padding: "10px",
              borderRadius: "10px",
              background: "#eef6ff",
              color: "#1e3a5f",
              fontSize: "14px",
            }}
          >
            פרטי הזיהוי נלקחים מחשבון ההתחברות ולא ניתנים לשינוי במסך זה.
          </div>
          <label className="label">
            שם מלא
            <input
              className="input"
              value={fullName}
              readOnly
              placeholder="השם נלקח מפרטי ההתחברות"
              style={{ background: "#f1f5f9", cursor: "not-allowed" }}
              required
            />
          </label>

          <label className="label">
            טלפון
            <input
              className="input"
              value={phone}
              readOnly
              placeholder="הטלפון נלקח מפרטי ההתחברות"
              style={{ background: "#f1f5f9", cursor: "not-allowed" }}
              required
            />
          </label>

          <label className="label">
            תחום התנדבות
            <select
              className="input"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="קניות">קניות</option>
              <option value="בישול">בישול</option>
              <option value="ליווי">ליווי</option>
              <option value="אחר">אחר</option>
            </select>
          </label>

          <label className="label">
            זמינות
            <select
              className="input"
              value={availability}
              onChange={(e) => setAvailability(e.target.value)}
            >
              <option value="בוקר">בוקר</option>
              <option value="צהריים">צהריים</option>
              <option value="ערב">ערב</option>
              <option value="גמיש">גמיש</option>
            </select>
          </label>

          <button
            type="submit"
            style={{
              width: "100%",
              padding: "12px",
              marginTop: "14px",
              border: "none",
              borderRadius: "12px",
              background: "#2563eb",
              color: "white",
              fontWeight: "bold",
              fontSize: "15px",
              cursor: "pointer",
            }}
          >
            שליחת פרטי התנדבות
          </button>
        </form>
      </div>

      {/* Matching results */}
      {volunteerSubmitted && (
        <div
          className="card"
          style={{
            width: "100%",
            maxWidth: "760px",
            marginInline: "auto",
            marginBottom: 16,
          }}
        >
          <h2 className="subtitle"> בקשות עזרה מומלצות עבורך </h2>

          {loadingRequests && <p>טוען בקשות...</p>}

          {!loadingRequests && requestsError && (
            <p style={{ color: "crimson" }}>{requestsError}</p>
          )}

          {!loadingRequests && !requestsError && helpRequests.length === 0 && (
            <p>אין כרגע בקשות עזרה עם מיקום.</p>
          )}

          {!loadingRequests && !requestsError && helpRequests.length > 0 && (
            <div className="list">
              {helpRequests.map((req, index) => (
                <div key={req.id} className="listItem">
                  {index === 0 && (
                    <div
                      style={{
                        color: "green",
                        fontWeight: "bold",
                        marginBottom: 8,
                      }}
                    >
                      מומלץ על ידי AI 🤖
                    </div>
                  )}

                  <div>
                    <b>סוג:</b> {req.helpType || "לא צוין"}
                  </div>

                  <div>
                    <b>דחיפות:</b>{" "}
                    <span
                      style={{
                        color:
                          req.urgency === "גבוהה"
                            ? "red"
                            : req.urgency === "בינונית"
                              ? "orange"
                              : "green",
                        fontWeight: "bold",
                      }}
                    >
                      {req.urgency || "לא צויינה"}
                    </span>
                  </div>

                  <div>
                    <b>תיאור:</b> {req.description || "אין תיאור"}
                  </div>

                  <div>
                    <b>מרחק:</b> {formatDistance(req.distanceKm)}
                  </div>

                  <div
                    style={{
                      marginTop: "10px",
                      padding: "10px",
                      borderRadius: "12px",
                      background:
                        req.aiScore >= 0.7
                          ? "#ecfdf5"
                          : req.aiScore >= 0.5
                            ? "#eff6ff"
                            : "#fff7ed",
                      border:
                        req.aiScore >= 0.75
                          ? "1px solid #86efac"
                          : req.aiScore >= 0.5
                            ? "1px solid #bfdbfe"
                            : "1px solid #fed7aa",
                    }}
                  >
                    <div
                      style={{
                        marginTop: "10px",
                        background: "#eef6ff",
                        padding: "12px",
                        borderRadius: "12px",
                        textAlign: "center",
                        fontWeight: "bold",
                        color: "#2563eb",
                        fontSize: "20px",
                      }}
                    >
                      ציון התאמה עבורך:{" "}
                      {req.aiScore !== null && req.aiScore !== undefined
                        ? `${Math.round(req.aiScore * 100)}%`
                        : "לא זמין"}
                    </div>

                    <div>
                      <b>למה זה מתאים לך:</b> {getVolunteerFriendlyReason(req)}
                    </div>

                    {req.aiScore >= 0.75 && (
                      <div
                        style={{
                          color: "green",
                          fontWeight: "bold",
                          marginTop: "6px",
                        }}
                      >
                        ⭐התאמה גבוהה עבורך
                      </div>
                    )}

                    {req.aiScore < 0.5 && (
                      <div
                        style={{
                          color: "#c2410c",
                          fontWeight: "bold",
                          marginTop: "6px",
                        }}
                      >
                        ⚠️ התאמה אפשרית, אך פחות חזקה
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          <button
            className="secondaryBtn"
            style={{ marginTop: 12 }}
            onClick={loadMatches}
          >
            רענון
          </button>
        </div>
      )}
    </div>
  );
}
