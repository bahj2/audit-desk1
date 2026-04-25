import React from "react";
import ReactDOM from "react-dom/client";
import "@/index.css";
import App from "@/App";

// Suppress cross-origin "Script error." (commonly thrown by browser extensions,
// HLS.js, video player codec failures, or third-party scripts loaded over CORS).
// These have no source/lineno info and aren't actionable for us.
const isCrossOriginScriptError = (msg, source) =>
  (msg === 'Script error.' || msg === 'Script error') && !source;

const origError = window.onerror;
window.onerror = function (message, source, lineno, colno, error) {
  if (isCrossOriginScriptError(message, source)) return true;
  if (origError) return origError(message, source, lineno, colno, error);
};

// React's dev-mode overlay listens via window.addEventListener('error').
// Stop those events propagating when they're cross-origin Script errors.
window.addEventListener('error', (e) => {
  if (isCrossOriginScriptError(e.message, e.filename) || (!e.error && !e.filename)) {
    e.stopImmediatePropagation();
    e.preventDefault();
  }
}, true);

// Same for unhandled promise rejections from third-party scripts
window.addEventListener('unhandledrejection', (e) => {
  const reason = e.reason;
  const msg = (reason && (reason.message || String(reason))) || '';
  if (msg === 'Script error.' || msg.includes('NotAllowedError') || msg.includes('AbortError')) {
    e.preventDefault();
  }
});

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
