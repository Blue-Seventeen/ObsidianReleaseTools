import { createResultPanel } from "../components/result-panel.js";

export function createAccountPanel({ elements, apiRequest }) {
  const activePanel = createResultPanel(elements.accountActiveResult);
  const schemaPanel = createResultPanel(elements.accountSchemaResult);
  const sessionsPanel = createResultPanel(elements.accountSessionsResult);

  function accountPayload() {
    return {
      account_id: document.getElementById("accountId").value.trim(),
      display_name: document.getElementById("accountDisplayName").value.trim(),
      appid: document.getElementById("accountAppId").value.trim(),
      appsecret: document.getElementById("accountAppSecret").value.trim(),
      cookie: document.getElementById("accountCookie").value.trim(),
    };
  }

  async function activateAccount() {
    try {
      const data = await apiRequest("/api/account/activate", {
        method: "POST",
        body: JSON.stringify(accountPayload()),
      });
      activePanel.set(data);
      await refreshSessions();
    } catch (error) {
      activePanel.set(error.message);
    }
  }

  async function refreshSchema() {
    try {
      const data = await apiRequest("/api/account/schema", { method: "GET" });
      schemaPanel.set(data);
    } catch (error) {
      schemaPanel.set(error.message);
    }
  }

  async function refreshSessions() {
    try {
      const [active, sessions] = await Promise.all([
        apiRequest("/api/account/active", { method: "GET" }),
        apiRequest("/api/account/sessions", { method: "GET" }),
      ]);
      activePanel.set(active);
      sessionsPanel.set(sessions);
    } catch (error) {
      sessionsPanel.set(error.message);
    }
  }

  function bindEvents() {
    document.getElementById("activateAccountBtn").addEventListener("click", activateAccount);
    document.getElementById("refreshAccountSchemaBtn").addEventListener("click", refreshSchema);
    document.getElementById("refreshAccountSessionsBtn").addEventListener("click", refreshSessions);
  }

  return {
    bindEvents,
    refreshSchema,
    refreshSessions,
  };
}
