import { API_BASE } from "./config";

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
