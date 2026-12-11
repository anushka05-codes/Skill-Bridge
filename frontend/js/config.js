/**
 * SkillBridge Runtime API Configuration
 *
 * - Local Flask development (localhost / 127.0.0.1): uses same-origin relative "/api/..."
 * - Production (Vercel Frontend -> Render Backend API):
 *   Set RENDER_API_URL below to your deployed Render Web Service URL,
 *   e.g. "https://skillbridge-api.onrender.com" (no trailing slash).
 *   You can also override it temporarily via "?api=https://your-service.onrender.com".
 */
(function () {
  var RENDER_API_URL = "https://skillbridge-api-nb5g.onrender.com";

  var params = new URLSearchParams(window.location.search);
  var queryOverride = params.get("api");
  if (queryOverride) {
    var cleanOverride = queryOverride.replace(/\/+$/, "");
    localStorage.setItem("skillbridge_api_url", cleanOverride);
  }

  var host = window.location.hostname;
  var isLocal = host === "localhost" || host === "127.0.0.1" || host === "";
  var storedOverride = localStorage.getItem("skillbridge_api_url");

  var resolvedBase = "";
  if (storedOverride) {
    resolvedBase = storedOverride.replace(/\/+$/, "");
  } else if (!isLocal) {
    resolvedBase = RENDER_API_URL.replace(/\/+$/, "");
  }

  window.SKILLBRIDGE_CONFIG = {
    API_BASE_URL: resolvedBase,
  };
})();
