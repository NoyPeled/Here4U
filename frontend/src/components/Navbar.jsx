import { NavLink, useNavigate } from "react-router-dom";

export default function Navbar() {
  const navigate = useNavigate();

  const role = localStorage.getItem("role");
  const userName = localStorage.getItem("userName");

  function logout() {
    localStorage.removeItem("here4u_user");
    localStorage.removeItem("role");
    localStorage.removeItem("userName");

    navigate("/login");
  }

  return (
    <nav
      className="nav"
      style={{
        display: "flex",
        gap: "10px",
        alignItems: "center",
        flexWrap: "wrap",
      }}
    >
      <NavLink to="/" className="navItem">
        בית
      </NavLink>

      <NavLink to="/need-help" className="navItem">
        בקשת עזרה
      </NavLink>

      <NavLink to="/volunteer" className="navItem">
        התנדבות
      </NavLink>

      <NavLink to="/login" className="navItem">
        התחברות
      </NavLink>

      {role && (
        <>
          <span
            style={{
              marginRight: "10px",
              fontWeight: "bold",
              color: "#2563eb",
            }}
          >
            שלום {userName}
          </span>

          <button
            onClick={logout}
            style={{
              border: "none",
              background: "#dc2626",
              color: "white",
              padding: "8px 12px",
              borderRadius: "8px",
              cursor: "pointer",
            }}
          >
            יציאה
          </button>
        </>
      )}
    </nav>
  );
}
