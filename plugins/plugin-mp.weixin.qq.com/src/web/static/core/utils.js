export function setResult(node, value) {
  node.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
}

export function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export function parseJsonMaybe(text) {
  const raw = (text || "").trim();
  if (!raw) {
    return null;
  }
  return JSON.parse(raw);
}

export function splitLines(text) {
  return (text || "")
    .split(/\r?\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export function parseIntegerMaybe(value) {
  const raw = String(value || "").trim();
  if (!raw) {
    return 0;
  }
  const number = Number.parseInt(raw, 10);
  return Number.isFinite(number) ? number : 0;
}

export function parseSelectInteger(node, fallback = 0) {
  const raw = String(node?.value ?? "").trim();
  if (!raw) {
    return fallback;
  }
  return parseIntegerMaybe(raw);
}
