import { createQrDisplay } from "../components/qr-display.js";
import { createResultPanel } from "../components/result-panel.js";

export function createLoginPanel({ elements, state, apiRequest, saveRuntimeSessionSettings, runtimePayload }) {
  const resultPanel = createResultPanel(elements.loginResult);
  const qrDisplay = createQrDisplay({
    statusNode: elements.loginStatus,
    statusTextNode: elements.loginStatusText,
    qrImageNode: elements.qrImage,
    pageImageNode: elements.pageImage,
  });

  function startLoginPolling() {
    if (state.loginPollTimer) {
      clearInterval(state.loginPollTimer);
    }
    state.loginPollTimer = setInterval(async () => {
      try {
        const data = await apiRequest("/api/login/state", { method: "GET" });
        qrDisplay.renderState(data.state || {});
        resultPanel.set(data);
      } catch (error) {
        resultPanel.set(error.message);
      }
    }, 1800);
  }

  function stopLoginPolling() {
    if (state.loginPollTimer) {
      clearInterval(state.loginPollTimer);
      state.loginPollTimer = null;
    }
  }

  async function startLogin(loginMode = "auto") {
    try {
      saveRuntimeSessionSettings();
      const data = await apiRequest("/api/login/start", {
        method: "POST",
        body: JSON.stringify({
          ...runtimePayload(),
          login_mode: loginMode,
        }),
      });
      qrDisplay.renderState(data.state || {});
      resultPanel.set(data);
      startLoginPolling();
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function refreshQr() {
    try {
      const data = await apiRequest("/api/login/refresh-qr", {
        method: "POST",
        body: JSON.stringify({}),
      });
      qrDisplay.renderState(data.state || {});
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function stopLogin() {
    try {
      const data = await apiRequest("/api/login/stop", {
        method: "POST",
        body: JSON.stringify({}),
      });
      stopLoginPolling();
      qrDisplay.reset();
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  function bindEvents() {
    document.getElementById("startLoginBtn").addEventListener("click", () => startLogin("auto"));
    document.getElementById("loginByCookieBtn").addEventListener("click", () => startLogin("cookie"));
    document.getElementById("loginByPasswordBtn").addEventListener("click", () => startLogin("password"));
    document.getElementById("loginByQrcodeBtn").addEventListener("click", () => startLogin("qrcode"));
    document.getElementById("refreshLoginStateBtn").addEventListener("click", async () => {
      try {
        const data = await apiRequest("/api/login/state", { method: "GET" });
        qrDisplay.renderState(data.state || {});
        resultPanel.set(data);
      } catch (error) {
        resultPanel.set(error.message);
      }
    });
    document.getElementById("refreshQrBtn").addEventListener("click", refreshQr);
    document.getElementById("stopLoginBtn").addEventListener("click", stopLogin);
  }

  return {
    bindEvents,
    stopLoginPolling,
  };
}
