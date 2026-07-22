// כתובת השרת מוגדרת בקובץ סביבה, כדי לא לשמור קישורי Tunnel זמניים בתוך הקוד.
const LOCAL_API_BASE = "http://127.0.0.1:8000";

export const API_BASE = import.meta.env.VITE_API_BASE || LOCAL_API_BASE;
