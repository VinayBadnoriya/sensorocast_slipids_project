import React from "react";

export default function ErrorMessage({ message, retry }) {
  return (
    <div className="error-message" role="alert">
      <p>{message}</p>
      <button className="retry-button" type="button" onClick={retry}>
        Retry
      </button>
    </div>
  );
}
