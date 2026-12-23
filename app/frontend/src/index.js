import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import "./index.css";
import App from "./App";
// Policy: framer-motion imports are allowed only inside lazy-loaded route subtrees.
// Keep / and /login motion-free in initial bundles; do not import framer-motion from eagerly loaded modules.
import { AuthProvider } from "./lib/authContext";
import { queryClient } from "./shared/api/queryClient";
import { ToastProvider } from "./shared/ui/core";
import RateLimitToastHost from "./shared/ui/RateLimitToastHost";
import { initSentry } from "./lib/observability";

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <ToastProvider>
            <RateLimitToastHost />
            <App />
          </ToastProvider>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>
);

// OBS-1: error monitoring loads after first paint, in its own chunk, and only
// when REACT_APP_SENTRY_DSN is set. Unset = nothing is downloaded or sent.
const scheduleIdle = window.requestIdleCallback || ((cb) => window.setTimeout(cb, 1));
scheduleIdle(() => {
  initSentry();
});
