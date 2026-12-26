import React from "react";

interface ErrorProps {
  message: string;
  retry?: () => void;
}

export default function ErrorMessage({ message, retry }: ErrorProps) {
  return (
    <div style={{
      background: #fee2e2,
      border: 1px solid #fca5a5,
      borderRadius: 8,
      padding: 12,
      margin: 12 0,
      color: #991b1b
    }}>
      <strong>Error:</strong> {message}
      {retry && (
        <button
          style={{ marginTop: 8, padding: 6 12, background: '#3b82f6', color: 'white', border: 'none', borderRadius: 4, cursor: 'pointer' }}
          onClick={retry}
        >
          Retry
        </button>
      )}
    </div>
  );
}