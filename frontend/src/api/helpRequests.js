const LOCAL_API_BASE = "http://127.0.0.1:8000";

const PHONE_API_BASE =
  "https://serves-images-clothes-organised.trycloudflare.com";

const API_BASE =
  window.location.hostname === "localhost" ||
  window.location.hostname === "127.0.0.1"
    ? LOCAL_API_BASE
    : PHONE_API_BASE;

export async function createHelpRequest(payload) {
  const res = await fetch(`${API_BASE}/help-request`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`POST /help-request failed: ${res.status} ${text}`);
  }

  return res.json();
}

export async function fetchHelpRequests() {
  const res = await fetch(`${API_BASE}/help-requests`);

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`GET /help-requests failed: ${res.status} ${text}`);
  }

  return res.json(); // מחזיר { ok: true, items: [...] }
}
