export const SESSION_SETTINGS_COOKIE = "plugin_mp_runtime_session";
export const ACTIVE_SECTION_KEY = "plugin_mp_active_section";

export function getCookie(name) {
  const target = `${name}=`;
  const cookies = document.cookie ? document.cookie.split("; ") : [];
  for (const item of cookies) {
    if (item.startsWith(target)) {
      return decodeURIComponent(item.slice(target.length));
    }
  }
  return "";
}

export function setSessionCookie(name, value) {
  document.cookie = `${name}=${encodeURIComponent(value)}; path=/; SameSite=Strict`;
}

export function saveSessionPayload(payload) {
  setSessionCookie(SESSION_SETTINGS_COOKIE, JSON.stringify(payload));
}

export function loadSessionPayload() {
  const raw = getCookie(SESSION_SETTINGS_COOKIE);
  if (!raw) {
    return null;
  }

  try {
    return JSON.parse(raw);
  } catch (error) {
    return null;
  }
}
