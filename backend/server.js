const express = require("express");
const cors = require("cors");
const db = require("./db/database");

const app = express();
app.use(cors());
app.use(express.json());

// בדיקה שהשרת עובד
app.get("/", (req, res) => {
  res.send("Here4U backend is running ✅");
});

// בדיקת בריאות
app.get("/health", (req, res) => {
  res.json({ ok: true });
});
// יצירת משתמש מינימלי (בשביל בדיקות)
app.post("/users", (req, res) => {
  const { full_name, phone } = req.body;

  if (!full_name) {
    return res.status(400).json({ error: "full_name is required" });
  }

  db.run(
    "INSERT INTO users (full_name, phone) VALUES (?, ?)",
    [full_name, phone || null],
    function (err) {
      if (err) return res.status(500).json({ error: err.message });
      res
        .status(201)
        .json({ id: this.lastID, full_name, phone: phone || null });
    }
  );
});

// שמירת מיקום (זה בדיוק חלק ב' של ההערה: לא רק שולח — גם נשמר ב-DB)
app.post("/locations", (req, res) => {
  const { user_id, lat, lng } = req.body;

  if (!user_id || lat === undefined || lng === undefined) {
    return res.status(400).json({ error: "user_id, lat, lng are required" });
  }

  db.run(
    "INSERT INTO locations (user_id, lat, lng) VALUES (?, ?, ?)",
    [user_id, lat, lng],
    function (err) {
      if (err) return res.status(500).json({ error: err.message });
      res.status(201).json({ id: this.lastID, user_id, lat, lng });
    }
  );
});

const PORT = process.env.PORT || 3001;
app.listen(PORT, () => {
  console.log(`Server listening on http://localhost:${PORT}`);
});
