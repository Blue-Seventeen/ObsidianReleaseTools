export async function apiRequest(url, options = {}) {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
    },
    ...options,
  });

  const data = await response.json();
  if (!response.ok || data.ok === false) {
    throw new Error(data.message || data.error || `Request failed: ${response.status}`);
  }
  return data;
}
