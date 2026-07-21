import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";

const LOCAL_API_BASE = "http://127.0.0.1:8000";

const PHONE_API_BASE =
  "https://serves-images-clothes-organised.trycloudflare.com";

const API_BASE =
  window.location.hostname === "localhost" ||
  window.location.hostname === "127.0.0.1"
    ? LOCAL_API_BASE
    : PHONE_API_BASE;
const volunteerId = "demo-volunteer-1";

export default function Admin() {
  const role = localStorage.getItem("role");

  const [requests, setRequests] = useState([]);
  const [dashboard, setDashboard] = useState({
    totalRequests: 0,
    totalVolunteers: 1,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [helpTypeFilter, setHelpTypeFilter] = useState("all");
  const [locationFilter, setLocationFilter] = useState("all");
  const [recentOnly, setRecentOnly] = useState(false);

  if (role !== "admin") {
    return <Navigate to="/login" />;
  }

  useEffect(() => {
    loadAdminData();
  }, []);

  async function loadAdminData() {
    setLoading(true);
    setError("");

    try {
      const requestsRes = await fetch(`${API_BASE}/help-requests`);
      const requestsData = await requestsRes.json();
      const adminRequests = Array.isArray(requestsData)
        ? requestsData
        : requestsData.items || requestsData.requests || [];

      let recommendationItems = [];

      try {
        const recRes = await fetch(`${API_BASE}/admin/recommendations`);
        const recData = await recRes.json();
        recommendationItems = recData.items || [];
      } catch {
        recommendationItems = [];
      }

      const recommendationsMap = {};

      recommendationItems.forEach((item) => {
        recommendationsMap[item.requestId] = item.topVolunteers || [];
      });

      const mergedRequests = adminRequests.map((req) => {
        const topVolunteers = recommendationsMap[req.id] || [];
        const bestVolunteer = topVolunteers[0] || null;

        return {
          ...req,
          topVolunteers,
          aiScore: bestVolunteer?.aiScore ?? null,
          aiReason: bestVolunteer?.reason ?? null,
          aiDistanceKm: bestVolunteer?.distanceKm ?? null,
        };
      });

      setRequests(mergedRequests);
      setDashboard({
        totalRequests: mergedRequests.length,
        totalVolunteers: 1,
      });
    } catch (err) {
      console.error(err);
      setError("בעיה בטעינת נתוני מנהל");
    } finally {
      setLoading(false);
    }
  }

  function updateStatus(requestId, status) {
    fetch(`${API_BASE}/update-request-status`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ requestId, status }),
    })
      .then((res) => res.json())
      .then(() => loadAdminData())
      .catch(() => setError("בעיה בעדכון סטטוס"));
  }

  function autoAssign(requestId) {
    fetch(`${API_BASE}/admin/auto-assign-best/${requestId}`, {
      method: "POST",
    })
      .then((res) => res.json())
      .then(() => loadAdminData())
      .catch(() => setError("בעיה בשיוך אוטומטי"));
  }

  function assignVolunteer(requestId, volunteerId) {
    fetch(`${API_BASE}/admin/assign-volunteer`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ requestId, volunteerId }),
    })
      .then((res) => res.json())
      .then(() => loadAdminData())
      .catch(() => setError("בעיה בשיוך מתנדב"));
  }

  function getStatusColor(status) {
    if (status === "pending") return "#d97706";
    if (status === "approved") return "#2563eb";
    if (status === "assigned") return "#16a34a";
    if (status === "completed") return "#15803d";
    if (status === "rejected" || status === "cancelled") return "#dc2626";
    return "#334155";
  }

  function getStatusText(status) {
    if (status === "pending") return "ממתינה";
    if (status === "approved") return "מאושרת";
    if (status === "assigned") return "שויכה למתנדב";
    if (status === "completed") return "הושלמה";
    if (status === "rejected") return "נדחתה";
    if (status === "cancelled") return "בוטלה";
    return status || "ללא סטטוס";
  }

  function hasRequestLocation(req) {
    return (
      req.lat !== null &&
      req.lat !== undefined &&
      req.lng !== null &&
      req.lng !== undefined
    );
  }

  function getRequestDate(req) {
    const value =
      req.createdAt || req.createdAtTs || req.timestamp || req.request_datetime;

    if (!value) return null;

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return null;
    }

    return date;
  }

  function isFromLast24Hours(req) {
    const requestDate = getRequestDate(req);

    if (!requestDate) return false;

    const diffMs = Date.now() - requestDate.getTime();
    const diffHours = diffMs / (1000 * 60 * 60);

    return diffHours >= 0 && diffHours <= 24;
  }

  function getDistanceNumber(req) {
    const value = req.aiDistanceKm ?? req.distanceKm ?? req.distance_km;
    const numberValue = Number(value);

    if (!Number.isFinite(numberValue)) {
      return null;
    }

    return numberValue;
  }

  function formatAiScore(score) {
    if (score === null || score === undefined) return "לא זמין";
    return `${Math.round(score * 100)}%`;
  }

  function logout() {
    localStorage.removeItem("here4u_user");
    localStorage.removeItem("role");
    localStorage.removeItem("userName");
    window.location.href = "/login";
  }

  const helpTypeOptions = Array.from(
    new Set(requests.map((req) => req.helpType).filter(Boolean)),
  ).sort((a, b) => a.localeCompare(b, "he"));

  function getRequestDate(req) {
    const rawDate =
      req.createdAt ||
      req.createdAtTs ||
      req.created_at ||
      req.timestamp ||
      req.timestampTs ||
      req.updatedAt;

    if (!rawDate) return null;

    // אם זה כבר אובייקט Date
    if (rawDate instanceof Date) return rawDate;

    // אם זה timestamp של Firestore
    if (typeof rawDate === "object") {
      if (typeof rawDate.seconds === "number") {
        return new Date(rawDate.seconds * 1000);
      }

      if (typeof rawDate._seconds === "number") {
        return new Date(rawDate._seconds * 1000);
      }
    }

    // אם זה מספר
    if (typeof rawDate === "number") {
      return new Date(rawDate > 1000000000000 ? rawDate : rawDate * 1000);
    }

    // אם זה טקסט רגיל / ISO
    if (typeof rawDate === "string") {
      const parsedDate = new Date(rawDate);

      if (!Number.isNaN(parsedDate.getTime())) {
        return parsedDate;
      }
    }

    return null;
  }

  function isRequestFromLast24Hours(req) {
    const requestDate = getRequestDate(req);

    // כדי לא להפיל בקשות ישנות שאין להן תאריך תקין בדמו
    if (!requestDate) return true;

    const now = new Date();
    const diffInMs = now.getTime() - requestDate.getTime();
    const twentyFourHoursInMs = 24 * 60 * 60 * 1000;

    return diffInMs >= 0 && diffInMs <= twentyFourHoursInMs;
  }

  function displayHelpType(type) {
    const labels = {
      food: "קניות",
      shopping: "קניות",
      medicine: "תרופות",
      transport: "הסעה",
      emotional: "תמיכה רגשית",
      emotional_support: "תמיכה רגשית",
      other: "אחר",
      קניות: "קניות",
      תרופות: "תרופות",
      הסעה: "הסעה",
      אחר: "אחר",
    };

    return labels[type] || type || "לא צוין";
  }

  function displayUrgency(urgency) {
    const labels = {
      low: "רגילה",
      medium: "בינונית",
      high: "גבוהה",
      fast: "גבוהה",
      רגיל: "רגילה",
      רגילה: "רגילה",
      בינונית: "בינונית",
      גבוהה: "גבוהה",
    };

    return labels[urgency] || urgency || "לא צוינה";
  }

  function displayStatus(status) {
    const labels = {
      pending: "ממתינה",
      approved: "מאושרת",
      assigned: "שויכה למתנדב",
      completed: "הושלמה",
      rejected: "נדחתה",
      cancelled: "בוטלה",
    };

    return labels[status] || status || "ללא סטטוס";
  }

  const filteredRequests = requests.filter((req) => {
    const matchesHelpType =
      helpTypeFilter === "all" || req.helpType === helpTypeFilter;

    const hasLocation = hasRequestLocation(req);
    const distanceKm = getDistanceNumber(req);

    const isInvalidDemoRequest =
      req.helpType === "string" ||
      req.urgency === "string" ||
      req.description === "string";

    if (isInvalidDemoRequest) {
      return false;
    }

    let matchesLocation = true;

    if (locationFilter === "with-location") {
      matchesLocation = hasLocation;
    }

    if (locationFilter === "without-location") {
      matchesLocation = !hasLocation;
    }

    if (locationFilter === "near-5") {
      matchesLocation = distanceKm !== null && distanceKm <= 5;
    }

    if (locationFilter === "near-10") {
      matchesLocation = distanceKm !== null && distanceKm <= 10;
    }

    const matchesRecent = !recentOnly || isRequestFromLast24Hours(req);

    return matchesHelpType && matchesLocation && matchesRecent;
  });

  const pendingCount = requests.filter(
    (req) => req.status === "pending",
  ).length;
  const approvedCount = requests.filter(
    (req) => req.status === "approved",
  ).length;
  const assignedCount = requests.filter(
    (req) => req.status === "assigned",
  ).length;
  const completedCount = requests.filter(
    (req) => req.status === "completed",
  ).length;

  if (loading) {
    return (
      <div className="page" dir="rtl">
        <p>טוען נתוני מנהל...</p>
      </div>
    );
  }

  return (
    <div
      className="page"
      dir="rtl"
      style={{ maxWidth: "760px", margin: "0 auto", padding: "16px" }}
    >
      <h1
        style={{
          textAlign: "center",
          fontSize: "34px",
          margin: "22px 0 18px",
          color: "#1f3347",
        }}
      >
        מסך מנהל מערכת
      </h1>

      {error && (
        <p
          style={{ color: "crimson", textAlign: "center", fontWeight: "bold" }}
        >
          {error}
        </p>
      )}

      <div
        style={{
          display: "flex",
          justifyContent: "center",
          gap: "12px",
          marginBottom: "20px",
          flexWrap: "wrap",
        }}
      >
        {[
          ["סה״כ בקשות", dashboard.totalRequests, "#1f3347"],
          ["סה״כ מתנדבים", dashboard.totalVolunteers, "#1f3347"],
          ["ממתינות", pendingCount, "#d97706"],
          ["מאושרות", approvedCount, "#2563eb"],
          ["שויכו", assignedCount, "#16a34a"],
          ["הושלמו", completedCount, "#15803d"],
        ].map(([title, value, color]) => (
          <div
            key={title}
            style={{
              background: "white",
              borderRadius: "14px",
              padding: "14px 24px",
              minWidth: "130px",
              textAlign: "center",
              boxShadow: "0 4px 14px rgba(0,0,0,0.08)",
            }}
          >
            <div style={{ fontWeight: "bold", marginBottom: "6px" }}>
              {title}
            </div>
            <div style={{ fontSize: "24px", fontWeight: "bold", color }}>
              {value}
            </div>
          </div>
        ))}
      </div>

      <section
        style={{
          background: "white",
          borderRadius: "18px",
          padding: "18px",
          boxShadow: "0 4px 18px rgba(0,0,0,0.08)",
        }}
      >
        <h2
          style={{
            textAlign: "center",
            marginTop: 0,
            marginBottom: "16px",
            color: "#1f3347",
          }}
        >
          בקשות עזרה במערכת
        </h2>
        <div
          style={{
            display: "flex",
            gap: "10px",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "center",
            marginBottom: "16px",
            padding: "12px",
            borderRadius: "14px",
            background: "#f1f5f9",
            border: "1px solid #e2e8f0",
          }}
        >
          <label
            style={{ display: "flex", flexDirection: "column", gap: "4px" }}
          >
            <span style={{ fontWeight: "bold", fontSize: "13px" }}>
              סוג עזרה
            </span>
            <select
              value={helpTypeFilter}
              onChange={(e) => setHelpTypeFilter(e.target.value)}
            >
              <option value="all">כל סוגי העזרה</option>
              <option value="קניות">קניות</option>
              <option value="תרופות">תרופות</option>
              <option value="הסעה">הסעה</option>
              <option value="תמיכה רגשית">תמיכה רגשית</option>
              <option value="אחר">אחר</option>
            </select>
          </label>

          <label
            style={{ display: "flex", flexDirection: "column", gap: "4px" }}
          >
            <span style={{ fontWeight: "bold", fontSize: "13px" }}>מיקום</span>
            <select
              value={locationFilter}
              onChange={(e) => setLocationFilter(e.target.value)}
              style={{ padding: "8px", borderRadius: "8px" }}
            >
              <option value="all">כל הבקשות</option>
              <option value="with-location">רק בקשות עם מיקום</option>
              <option value="without-location">רק בקשות ללא מיקום</option>
              <option value="near-5">עד 5 ק״מ מהמתנדב</option>
              <option value="near-10">עד 10 ק״מ מהמתנדב</option>
            </select>
          </label>

          <label
            style={{
              display: "flex",
              alignItems: "center",
              gap: "6px",
              marginTop: "20px",
              fontWeight: "bold",
              fontSize: "14px",
            }}
          >
            <input
              type="checkbox"
              checked={recentOnly}
              onChange={(e) => setRecentOnly(e.target.checked)}
            />
            רק 24 שעות אחרונות
          </label>

          <button
            type="button"
            onClick={() => {
              setHelpTypeFilter("all");
              setLocationFilter("all");
              setRecentOnly(false);
            }}
            style={{ marginTop: "20px" }}
          >
            נקה פילטרים
          </button>

          <div
            style={{
              width: "100%",
              textAlign: "center",
              fontSize: "13px",
              color: "#64748b",
              marginTop: "4px",
            }}
          >
            מציג {filteredRequests.length} מתוך {requests.length} בקשות
          </div>
        </div>

        {filteredRequests.length === 0 && (
          <p style={{ textAlign: "center" }}>
            אין בקשות שמתאימות לפילטרים שנבחרו.
          </p>
        )}

        {filteredRequests.map((req) => (
          <div
            key={req.id}
            style={{
              border: "1px solid #e5e7eb",
              borderRadius: "14px",
              padding: "12px",
              marginBottom: "12px",
              background: "#f9fafb",
              fontSize: "14px",
              lineHeight: "1.8",
            }}
          >
            <div>
              <b>סוג:</b> {displayHelpType(req.helpType)}
            </div>
            <div>
              <b>דחיפות:</b> {displayUrgency(req.urgency)}
            </div>
            <div>
              <b>סטטוס:</b>{" "}
              <span
                style={{
                  color: getStatusColor(req.status),
                  fontWeight: "bold",
                }}
              >
                {getStatusText(req.status)}
              </span>
            </div>
            <div>
              <b>תיאור:</b> {req.description || "אין תיאור"}
            </div>
            <div>
              <b>מתנדב משויך:</b>{" "}
              {req.assignedVolunteerName || req.assignedVolunteerId || "אין"}
            </div>

            {(req.status === "pending" || req.status === "approved") && (
              <div
                style={{
                  marginTop: "10px",
                  padding: "10px",
                  borderRadius: "12px",
                  background: "#eef6ff",
                  border: "1px solid #bfdbfe",
                }}
              >
                <div
                  style={{
                    fontWeight: "bold",
                    color: "#1f3347",
                    marginBottom: "8px",
                  }}
                >
                  🤖 Explainable AI - שלושת המתנדבים המומלצים ביותר
                </div>

                {req.topVolunteers && req.topVolunteers.length > 0 ? (
                  <div
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      gap: "8px",
                    }}
                  >
                    {req.topVolunteers.map((volunteer, index) => (
                      <div
                        key={volunteer.volunteerId}
                        style={{
                          background: "white",
                          border: "1px solid #dbeafe",
                          borderRadius: "10px",
                          padding: "8px",
                        }}
                      >
                        <div style={{ fontWeight: "bold", color: "#0f172a" }}>
                          #{index + 1} {volunteer.volunteerName}
                        </div>

                        <div>
                          <b>ציון התאמה:</b> {formatAiScore(volunteer.aiScore)}
                          {volunteer.distanceKm !== null &&
                            volunteer.distanceKm !== undefined && (
                              <>
                                {" "}
                                | <b>מרחק:</b> {volunteer.distanceKm} ק״מ
                              </>
                            )}
                        </div>

                        <div>
                          <b>הסבר:</b> {volunteer.reason}
                        </div>

                        <button
                          type="button"
                          onClick={() =>
                            assignVolunteer(req.id, volunteer.volunteerId)
                          }
                          style={{
                            marginTop: "8px",
                            padding: "8px 12px",
                            borderRadius: "8px",
                            border: "none",
                            background: "#0f766e",
                            color: "white",
                            fontWeight: "bold",
                            cursor: "pointer",
                          }}
                        >
                          שייך ידנית את {volunteer.volunteerName}
                        </button>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div>לא נמצאו מתנדבים מומלצים לבקשה זו.</div>
                )}

                <div
                  style={{
                    marginTop: "8px",
                    fontSize: "12px",
                    color: "#64748b",
                  }}
                >
                  המנהל יכול לבחור מתנדב ידנית, או לאשר שיוך אוטומטי למתנדב
                  המדורג ראשון.
                </div>
              </div>
            )}

            <div
              style={{
                marginTop: "10px",
                display: "flex",
                justifyContent: "center",
                gap: "8px",
                flexWrap: "wrap",
              }}
            >
              <div
                style={{
                  marginTop: "10px",
                  display: "flex",
                  justifyContent: "center",
                  gap: "8px",
                  flexWrap: "wrap",
                }}
              >
                {(req.status === "pending" || req.status === "approved") && (
                  <button type="button" onClick={() => autoAssign(req.id)}>
                    🤖 שייך אוטומטית למומלץ ביותר
                  </button>
                )}

                {req.status === "assigned" && (
                  <button
                    type="button"
                    onClick={() => updateStatus(req.id, "completed")}
                  >
                    ✅ סמן כהושלם
                  </button>
                )}
              </div>

              {(req.status === "rejected" ||
                req.status === "completed" ||
                req.status === "cancelled") && (
                <span style={{ color: "#64748b" }}>אין פעולות זמינות</span>
              )}
            </div>
          </div>
        ))}

        <div style={{ textAlign: "center", marginTop: "14px" }}>
          <button type="button" onClick={loadAdminData}>
            רענון
          </button>
        </div>
      </section>
    </div>
  );
}
