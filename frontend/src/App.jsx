import Navbar from "./components/Navbar";
import "./App.css";
import { BrowserRouter, Routes, Route, Link } from "react-router-dom";

import Welcome from "./pages/Welcome";
import NeedHelp from "./pages/NeedHelp";
import Volunteer from "./pages/Volunteer";
import Admin from "./pages/Admin";
import Login from "./pages/Login";

export default function App() {
  return (
    <BrowserRouter>
      <div className="page">
        <header className="topbar">
          <Navbar />
          <h1>
            <Link className="brand" to="/">
              Here4U
            </Link>
          </h1>
          <p className="subtitle">Help is closer than you think</p>
        </header>

        <main>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/" element={<Welcome />} />
            <Route path="/need-help" element={<NeedHelp />} />
            <Route path="/volunteer" element={<Volunteer />} />
            <Route path="/admin" element={<Admin />} />
          </Routes>
        </main>

        <footer className="footer">
          <small>Here4U • התאמה חכמה בין מתנדבים למבקשי עזרה</small>
        </footer>
      </div>
    </BrowserRouter>
  );
}
