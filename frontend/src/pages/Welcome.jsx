import { Link } from "react-router-dom";

export default function Welcome() {
  const role = localStorage.getItem("role");
  const userName = localStorage.getItem("userName");

  function getRoleText() {
    if (role === "admin") return "מנהל מערכת";
    if (role === "volunteer") return "מתנדבת";
    if (role === "requester") return "מבקשת עזרה";
    return "אורחת";
  }

  return (
    <div className="card">
      {userName && (
        <div
          style={{
            marginBottom: "20px",
            padding: "12px",
            background: "#eef4ff",
            borderRadius: "12px",
            textAlign: "center",
          }}
        >
          <h3 style={{ margin: 0 }}>שלום {userName} 👋</h3>

          <p style={{ marginTop: "8px", color: "#2563eb" }}>
            מחוברת כ־{getRoleText()}
          </p>
        </div>
      )}

      <h2>ברוכה הבאה 👋</h2>

      <p>
        זו האפליקציה שמחברת בין אנשים שצריכים עזרה לבין מתנדבים קרובים בזמן אמת.
      </p>

      <div className="actions">
        <Link className="btn primary" to="/need-help">
          אני צריכה עזרה
        </Link>

        <Link className="btn" to="/volunteer">
          אני רוצה להתנדב
        </Link>
      </div>
    </div>
  );
}
