import { useState } from "react";
import { useNavigate } from "react-router-dom";
const ADMIN_CODE = import.meta.env.VITE_DEMO_ADMIN_CODE || "";
const VOLUNTEER_CODE = import.meta.env.VITE_DEMO_VOLUNTEER_CODE || "";

export default function Login() {
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [role, setRole] = useState("requester");
  const [adminCode, setAdminCode] = useState("");
  const [volunteerCode, setVolunteerCode] = useState("");

  const handleLogin = () => {
    if (!name.trim()) {
      alert("יש להזין שם");
      return;
    }

    if ((role === "volunteer" || role === "requester") && !phone.trim()) {
      alert("יש להזין מספר טלפון");
      return;
    }

    if (role === "admin" && adminCode.trim() !== ADMIN_CODE) {
      alert("קוד מנהל שגוי");
      return;
    }

    if (role === "volunteer" && volunteerCode.trim() !== VOLUNTEER_CODE) {
      alert("קוד מתנדב שגוי");
      return;
    }

    localStorage.setItem(
      "here4u_user",
      JSON.stringify({
        name: name.trim(),
        phone: phone.trim(),
        role,
      }),
    );

    localStorage.setItem("role", role);
    localStorage.setItem("userName", name.trim());
    localStorage.setItem("userPhone", phone.trim());

    if (role === "admin") {
      navigate("/admin");
    } else if (role === "volunteer") {
      navigate("/volunteer");
    } else {
      navigate("/need-help");
    }
  };

  const inputStyle = {
    width: "100%",
    padding: "12px",
    marginTop: "8px",
    borderRadius: "10px",
    border: "1px solid #d1d5db",
    boxSizing: "border-box",
    fontSize: "15px",
    background: "white",
  };

  const labelStyle = {
    fontWeight: "bold",
    color: "#111827",
    fontSize: "15px",
  };

  return (
    <div
      dir="rtl"
      style={{
        width: "100%",
        display: "flex",
        justifyContent: "center",
        alignItems: "flex-start",
        padding: "28px 16px 60px",
      }}
    >
      <div
        style={{
          background: "white",
          padding: "30px",
          borderRadius: "22px",
          width: "100%",
          maxWidth: "420px",
          boxShadow: "0 12px 35px rgba(15, 23, 42, 0.08)",
        }}
      >
        <h1
          style={{
            textAlign: "center",
            margin: "0 0 8px",
            color: "#111827",
            fontSize: "32px",
          }}
        >
          התחברות למערכת
        </h1>

        <p
          style={{
            textAlign: "center",
            margin: "0 0 24px",
            color: "#64748b",
            fontSize: "15px",
          }}
        ></p>

        <div style={{ marginBottom: "16px" }}>
          <label style={labelStyle}>שם מלא</label>

          <input
            type="text"
            placeholder=""
            value={name}
            onChange={(e) => setName(e.target.value)}
            style={inputStyle}
          />
        </div>

        {(role === "volunteer" || role === "requester") && (
          <div style={{ marginBottom: "16px" }}>
            <label style={labelStyle}>טלפון</label>

            <input
              type="tel"
              placeholder="05XXXXXXXX"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              style={inputStyle}
            />
          </div>
        )}

        <div style={{ marginBottom: "16px" }}>
          <label style={labelStyle}>תפקיד</label>

          <select
            value={role}
            onChange={(e) => setRole(e.target.value)}
            style={inputStyle}
          >
            <option value="requester">מבקש/ת עזרה</option>
            <option value="volunteer">מתנדב/ת</option>
            <option value="admin">מנהל/ת מערכת</option>
          </select>
        </div>

        {role === "volunteer" && (
          <div style={{ marginBottom: "16px" }}>
            <label style={labelStyle}>קוד מתנדב</label>

            <input
              type="password"
              placeholder="הכניסי קוד מתנדב"
              value={volunteerCode}
              onChange={(e) => setVolunteerCode(e.target.value)}
              style={inputStyle}
            />
          </div>
        )}

        {role === "admin" && (
          <div style={{ marginBottom: "16px" }}>
            <label style={labelStyle}>קוד מנהל</label>

            <input
              type="password"
              placeholder="הכניסי קוד מנהל"
              value={adminCode}
              onChange={(e) => setAdminCode(e.target.value)}
              style={inputStyle}
            />
          </div>
        )}

        <button
          type="button"
          onClick={handleLogin}
          style={{
            width: "100%",
            padding: "14px",
            border: "none",
            borderRadius: "12px",
            background: "#2563eb",
            color: "white",
            fontSize: "16px",
            fontWeight: "bold",
            cursor: "pointer",
            marginTop: "8px",
          }}
        >
          התחברות
        </button>
      </div>
    </div>
  );
}
