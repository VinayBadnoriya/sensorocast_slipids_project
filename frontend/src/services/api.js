const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

function readableDetail(detail) {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item.msg === "string") return item.msg;
        return null;
      })
      .filter(Boolean);
    if (messages.length > 0) return messages.join(" ");
  }
  if (detail && typeof detail === "object") {
    if (typeof detail.message === "string") return detail.message;
    if (typeof detail.msg === "string") return detail.msg;
  }
  return "The request couldn't be processed. Please try again.";
}

export async function sendChat(question, conversationId) {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, conversation_id: conversationId }),
  });
  if (!res.ok) {
    let errMessage = "The request couldn't be completed. Please try again.";
    try {
      const errJson = await res.json();
      if (errJson && errJson.detail !== undefined) {
        errMessage = readableDetail(errJson.detail);
      } else if (errJson && typeof errJson.message === "string") {
        errMessage = errJson.message;
      }
    } catch {
      // Keep the readable fallback when the response has no JSON body.
    }
    throw new Error(errMessage);
  }
  return res.json();
}