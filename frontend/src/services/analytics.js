import posthog from "posthog-js";

const POSTHOG_KEY = import.meta.env.VITE_POSTHOG_KEY || "";
const POSTHOG_HOST = import.meta.env.VITE_POSTHOG_HOST || "https://us.i.posthog.com";

const BLOCKED_PROPERTY_KEYS = new Set([
  "description",
  "caption",
  "caption_text",
  "hashtags",
  "password",
  "token",
  "access_token",
  "email",
  "image",
  "video",
  "prompt",
  "cta",
]);

let initialized = false;

export function initAnalytics() {
  if (initialized || !POSTHOG_KEY || typeof window === "undefined") {
    return;
  }
  posthog.init(POSTHOG_KEY, {
    api_host: POSTHOG_HOST,
    autocapture: false,
    capture_pageview: false,
    disable_session_recording: true,
    mask_all_text: true,
    person_profiles: "identified_only",
    persistence: "localStorage",
  });
  initialized = true;
}

export function sanitizeProperties(props = {}) {
  const clean = {};
  for (const [key, value] of Object.entries(props)) {
    if (!BLOCKED_PROPERTY_KEYS.has(key.toLowerCase())) {
      clean[key] = value;
    }
  }
  return clean;
}

export function trackPageView(pageName) {
  if (!initialized) return;
  posthog.capture("$pageview", { page: pageName });
}

export function trackEvent(eventName, properties = {}) {
  if (!initialized) return;
  posthog.capture(eventName, sanitizeProperties(properties));
}

export function identifyAnalyticsUser(userId) {
  if (!initialized || !userId) return;
  posthog.identify(userId);
}

export function resetAnalyticsUser() {
  if (!initialized) return;
  posthog.reset();
}
