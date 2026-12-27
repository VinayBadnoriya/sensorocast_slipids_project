import React from "react";

export default function ChatMessage({
  role,
  text,
  sources = [],
  grounded = false,
  confidence = 0,
}) {
  const isUser = role === "user";

  return (
    <article className={`message-row ${isUser ? "message-row-user" : "message-row-assistant"}`}>
      <div className={`message-bubble ${isUser ? "message-user" : "message-assistant"}`}>
        <p className="message-role">{isUser ? "You" : "FinBase Support"}</p>
        <p className="message-text">{text}</p>
        {!isUser && (
          <details className="sources">
            <summary>Sources ({sources.length})</summary>
            {sources.length > 0 ? (
              <ol className="source-list">
                {sources.map((source, index) => (
                  <li key={`${source.document}-${source.section}-${source.page}-${index}`}>
                    {source.document}
                    {source.section !== null && source.section !== undefined && (
                      <span> — {source.section}</span>
                    )}
                    {source.page !== null && source.page !== undefined && (
                      <span> (p. {source.page})</span>
                    )}
                  </li>
                ))}
              </ol>
            ) : grounded ? (
              <p className="no-sources">No sources available for this answer.</p>
            ) : null}
            {confidence > 0 && (
              <p className="confidence">Confidence: {(confidence * 100).toFixed(0)}%</p>
            )}
          </details>
        )}
      </div>
    </article>
  );
}
