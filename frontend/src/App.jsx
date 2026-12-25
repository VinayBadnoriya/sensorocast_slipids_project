import React, { useState } from "react";
import { sendChat } from "./services/api.js";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [conversationId] = useState(() => crypto.randomUUID());

  async function submit(e) {
    e.preventDefault();
    if (!input.trim()) return;
    const q = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setLoading(true);
    setError("");
    try {
      const data = await sendChat(q, conversationId);
      setMessages((m) => [...m, { role: "assistant", text: data.answer, sources: data.sources, grounded: data.grounded }]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 720, margin: "0 auto", padding: 16, fontFamily: "sans-serif" }}>
      <h1>FinBase AI Customer Support</h1>
      <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12, minHeight: 300, marginBottom: 12 }}>
        {messages.map((m, i) => (
          <div key={i} style={{ marginBottom: 12 }}>
            <strong>{m.role === "user" ? "You" : "Assistant"}:</strong> {m.text}
            {m.role === "assistant" && m.sources && m.sources.length > 0 && (
              <div style={{ marginTop: 6, fontSize: 12, color: "#555" }}>
                Sources: {m.sources.map((s) => `${s.source} (p.${s.page})`).join(", ")}
              </div>
            )}
          </div>
        ))}
        {loading && <div>Loading...</div>}
        {error && <div style={{ color: "red" }}>{error}</div>}
      </div>
      <form onSubmit={submit} style={{ display: "flex", gap: 8 }}>
        <input value={input} onChange={(e) => setInput(e.target.value)} style={{ flex: 1, padding: 8 }} placeholder="Ask a question..." />
        <button type="submit" disabled={loading}>Send</button>
      </form>
    </div>
  );
}