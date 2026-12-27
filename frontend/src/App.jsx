import React, { useEffect, useRef, useState } from "react";
import { sendChat } from "./services/api.js";
import ChatMessage from "./components/ChatMessage.jsx";
import ErrorMessage from "./components/ErrorMessage.jsx";

const CHAT_STORAGE_KEY = "finbase_chat";
const THEME_STORAGE_KEY = "finbase_theme";
const FAQS = [
  "What is the minimum fixed deposit amount?",
  "What is the daily UPI limit?",
  "What is the credit card late payment fee?",
  "What is the personal loan processing fee?",
  "What documents are accepted for KYC?",
];

function createConversationId() {
  return globalThis.crypto?.randomUUID?.()
    ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function restoreChat() {
  try {
    const saved = sessionStorage.getItem(CHAT_STORAGE_KEY);
    if (!saved) {
      return { messages: [], conversationId: createConversationId() };
    }

    const parsed = JSON.parse(saved);
    if (
      typeof parsed.conversation_id !== "string"
      || !Array.isArray(parsed.messages)
      || !parsed.messages.every(
        (message) => message
          && (message.role === "user" || message.role === "assistant")
          && typeof message.text === "string",
      )
    ) {
      return { messages: [], conversationId: createConversationId() };
    }

    return {
      messages: parsed.messages,
      conversationId: parsed.conversation_id,
    };
  } catch {
    return { messages: [], conversationId: createConversationId() };
  }
}

function getReadableError(error) {
  const message = error instanceof Error ? error.message : String(error ?? "");
  if (message.toLowerCase() === "failed to fetch") {
    return "We couldn't reach FinBase. Check your internet connection and try again.";
  }
  return message.trim() || "Something went wrong. Please try again.";
}

export default function App() {
  const [chat, setChat] = useState(restoreChat);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [slowRequest, setSlowRequest] = useState(false);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState(
    () => document.documentElement.dataset.theme || "light",
  );
  const loadingRef = useRef(false);
  const messagesRef = useRef(null);

  useEffect(() => {
    try {
      if (chat.messages.length === 0) {
        sessionStorage.removeItem(CHAT_STORAGE_KEY);
      } else {
        sessionStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify({
          messages: chat.messages,
          conversation_id: chat.conversationId,
        }));
      }
    } catch (storageError) {
      console.warn("Unable to save chat history in this browser.", storageError);
    }
  }, [chat]);

  useEffect(() => {
    const node = messagesRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [chat.messages, loading, error]);

  useEffect(() => {
    if (!loading) {
      setSlowRequest(false);
      return undefined;
    }
    const timer = window.setTimeout(() => setSlowRequest(true), 8000);
    return () => window.clearTimeout(timer);
  }, [loading]);

  async function sendQuestion(question, appendUserMessage = true) {
    const cleanQuestion = question.trim();
    if (!cleanQuestion || loadingRef.current) return;

    loadingRef.current = true;
    setLoading(true);
    setError("");
    if (appendUserMessage) {
      setChat((current) => ({
        ...current,
        messages: [...current.messages, { role: "user", text: cleanQuestion }],
      }));
    }

    try {
      const data = await sendChat(cleanQuestion, chat.conversationId);
      setChat((current) => ({
        ...current,
        messages: [...current.messages, {
          role: "assistant",
          text: typeof data.answer === "string" ? data.answer : "",
          sources: Array.isArray(data.sources) ? data.sources : [],
          grounded: data.grounded === true,
          confidence: Number.isFinite(data.confidence) ? data.confidence : 0,
        }],
      }));
    } catch (requestError) {
      setError(getReadableError(requestError));
    } finally {
      loadingRef.current = false;
      setLoading(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    const question = input.trim();
    if (!question || loadingRef.current) return;
    setInput("");
    sendQuestion(question);
  }

  function handleInputKeyDown(event) {
    if (
      event.key === "Enter"
      && !event.shiftKey
      && !event.nativeEvent.isComposing
      && event.nativeEvent.keyCode !== 229
    ) {
      event.preventDefault();
      handleSubmit(event);
    }
  }

  function clearChat() {
    if (loadingRef.current) return;
    setChat({ messages: [], conversationId: createConversationId() });
    setInput("");
    setError("");
  }

  function toggleTheme() {
    const nextTheme = theme === "dark" ? "light" : "dark";
    setTheme(nextTheme);
    document.documentElement.dataset.theme = nextTheme;
    try {
      localStorage.setItem(THEME_STORAGE_KEY, nextTheme);
    } catch (storageError) {
      console.warn("Unable to save the theme preference in this browser.", storageError);
    }
  }

  const lastMessage = chat.messages[chat.messages.length - 1];
  const canRetry = !loading && lastMessage?.role === "user";

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M4 18.5h16M6.5 15V9.5M12 15V5.5M17.5 15v-3" />
            </svg>
          </span>
          <div className="brand-copy">
            <h1>FinBase support</h1>
            <p>Ask us about your banking</p>
          </div>
        </div>
        <div className="header-actions">
          <button className="text-button clear-button" type="button" onClick={clearChat} disabled={loading}>
            Clear chat
          </button>
          <button
            className="icon-button theme-button"
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? (
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="12" cy="12" r="4" />
                <path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
              </svg>
            ) : (
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M20.2 15.3A8.5 8.5 0 0 1 8.7 3.8 8.5 8.5 0 1 0 20.2 15.3Z" />
              </svg>
            )}
          </button>
        </div>
      </header>

      <main className="messages" ref={messagesRef} aria-label="Chat messages" aria-live="polite">
        {chat.messages.length === 0 ? (
          <section className="welcome">
            <p className="welcome-eyebrow">FINBASE CUSTOMER SUPPORT</p>
            <h2>How can we help?</h2>
            <p className="welcome-copy">Ask a question, or choose one of these common topics.</p>
            <div className="faq-list" aria-label="Frequently asked questions">
              {FAQS.map((question) => (
                <button
                  className="faq-chip"
                  type="button"
                  key={question}
                  disabled={loading}
                  onClick={() => {
                    if (!loadingRef.current) sendQuestion(question);
                  }}
                >
                  {question}
                  <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
                    <path d="M4 10h12m-5-5 5 5-5 5" />
                  </svg>
                </button>
              ))}
            </div>
          </section>
        ) : (
          <div className="message-list">
            {chat.messages.map((message, index) => (
              <ChatMessage
                key={`${index}-${message.role}`}
                role={message.role}
                text={message.text}
                sources={message.sources}
                grounded={message.grounded}
                confidence={message.confidence}
              />
            ))}
            {loading && (
              <div className="assistant-row" role="status" aria-label="Assistant is typing">
                <div className="typing-indicator" aria-hidden="true">
                  <span />
                  <span />
                  <span />
                </div>
                {slowRequest && (
                  <p className="waking-message">Server is waking up, this can take up to a minute.</p>
                )}
              </div>
            )}
            {(error || canRetry) && (
              <ErrorMessage
                message={error || "Your last question didn't receive an answer."}
                retry={() => sendQuestion(lastMessage.text, false)}
              />
            )}
          </div>
        )}
      </main>

      <footer className="composer">
        <form className="composer-form" onSubmit={handleSubmit}>
          <label className="visually-hidden" htmlFor="question-input">Your question</label>
          <textarea
            id="question-input"
            className="question-input"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={handleInputKeyDown}
            placeholder="Ask a question..."
            maxLength={1000}
            rows={1}
          />
          <button
            className="send-button"
            type="submit"
            aria-label="Send"
            disabled={!input.trim() || loading}
          >
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M12 19V5m-6 6 6-6 6 6" />
            </svg>
          </button>
        </form>
        <p className="composer-note">FinBase Support may make mistakes. Please verify important information.</p>
      </footer>
    </div>
  );
}
