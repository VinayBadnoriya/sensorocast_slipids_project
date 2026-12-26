import React from "react";

export default function ChatMessage({ role, text, sources = [], grounded = false, confidence = 0 }) {
  const isUser = role === "user";

  return (
    <div style={{ marginBottom: 12 }}>
      <strong>{role === "user" ? "You" : "Assistant"}:</strong> {text}
      {role === "assistant" && sources && sources.length > 0 && (
        <div style={{ marginTop: 8, fontSize: 12, color: "#555", borderTop: "1px solid #eee", paddingTop: 6 }}>
          <strong>Sources:</strong>
          {sources.map((s, i) => (
            <div key={i} style={{ marginLeft: 8 }}>
              [{i + 1}] {s.document}
              {s.section ? ` — ${s.section}` : ""}
              {s.page ? ` (p.${s.page})` : ""}
            </div>
          ))}
          {confidence > 0 && (
            <div style={{ marginTop: 4, fontSize: 11, color: "#888" }}>
              Confidence: {(confidence * 100).toFixed(0)}%
            </div>
          )}
        </div>
      )}
      {role === "assistant" && (!sources || sources.length === 0) && grounded && (
        <div style={{ marginTop: 8, fontSize: 12, color: "#888" }}>
          <em>No sources available for this answer.</em>
        </div>
      )}
    </div>
  );
}