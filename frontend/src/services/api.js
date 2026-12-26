const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function sendChat(question, conversationId) {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, conversation_id: conversationId }),
  });
  if (!res.ok) {
    // Try to get detailed error message from response
    let errDetail = "Request failed";
    try {
      const errJson = await res.json();
      if (errJson && errJson.detail) {
        errDetail = errJson.detail;
      } else if (errJson && errJson.message) {
        errDetail = errJson.message;
      }
    } catch (e) {
      // ignore, use default
    }
    throw new Error(errDetail);
  }
  return res.json();
}