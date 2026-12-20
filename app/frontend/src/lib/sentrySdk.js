// OBS-1: the only Sentry functions the app uses. Loaded lazily by
// observability.js; naming them here lets webpack drop the rest of the SDK
// (session replay, feedback widget, …) from the chunk.
export { browserTracingIntegration, captureException, init, setUser } from "@sentry/react";
