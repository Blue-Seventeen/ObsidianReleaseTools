import { createResultPanel } from "../components/result-panel.js";
import { parseSelectInteger } from "../core/utils.js";
import { loadSessionPayload, saveSessionPayload } from "../core/session.js";

export function createSettingsPanel({ elements, state, apiRequest, styleCoordinator }) {
  const resultPanel = createResultPanel(elements.settingsResult);

  function readRuntimeFormState() {
    return {
      appid: document.getElementById("appid").value.trim(),
      appsecret: document.getElementById("appsecret").value.trim(),
      author: document.getElementById("author").value.trim(),
      browser_path: document.getElementById("browserPath").value.trim(),
      headless: document.getElementById("headless").checked,
      use_stable_token: document.getElementById("useStableToken").checked,
      stable_force_refresh: document.getElementById("stableForceRefresh").checked,
      thumb_image: document.getElementById("thumbImage").value.trim(),
      digest: document.getElementById("defaultDigest").value.trim(),
      attachment_directory_path: document.getElementById("attachmentDirectoryPath").value.trim(),
      marktrans_style_id: parseSelectInteger(elements.marktransStyleId, state.preferredSettingsStyleId),
    };
  }

  function runtimePayload() {
    return readRuntimeFormState();
  }

  function saveRuntimeSessionSettings() {
    saveSessionPayload(readRuntimeFormState());
    elements.sessionBadge.textContent = "已临时保存到浏览器";
    resultPanel.set({
      ok: true,
      message: "当前系统设置已临时保存到浏览器会话中，关闭浏览器后会自动失效。",
    });
  }

  function loadRuntimeSessionSettings() {
    const payload = loadSessionPayload();
    if (!payload) {
      elements.sessionBadge.textContent = "当前未恢复浏览器会话配置";
      return null;
    }
    elements.sessionBadge.textContent = "已恢复浏览器会话配置";
    return payload;
  }

  function applySettings(settings, persisted, persistedPath) {
    document.getElementById("appid").value = settings.appid || "";
    document.getElementById("appsecret").value = settings.appsecret || "";
    document.getElementById("author").value = settings.author || "";
    document.getElementById("browserPath").value = settings.browser_path || "";
    document.getElementById("headless").checked = Boolean(settings.headless);
    document.getElementById("useStableToken").checked = settings.use_stable_token !== false;
    document.getElementById("stableForceRefresh").checked = Boolean(settings.stable_force_refresh);
    document.getElementById("thumbImage").value = settings.thumb_image || "";
    document.getElementById("defaultDigest").value = settings.digest || "";
    document.getElementById("attachmentDirectoryPath").value = settings.attachment_directory_path || "";

    styleCoordinator.syncPreferredSettingsStyle(settings.marktrans_style_id);
    elements.persistBadge.textContent = persisted ? "已检测到本地持久化配置" : "未检测到本地持久化配置";
    elements.persistPath.textContent = persistedPath || elements.persistPath.textContent;
  }

  async function loadPersistedSettings() {
    try {
      const sessionSettings = loadRuntimeSessionSettings();
      const data = await apiRequest("/api/settings", { method: "GET" });
      const mergedSettings = sessionSettings ? { ...data.settings, ...sessionSettings } : data.settings;
      applySettings(mergedSettings, data.persisted, data.persisted_path);
      await styleCoordinator.refreshActiveMarktransStyle(true);
      resultPanel.set({
        ...data,
        session_restored: Boolean(sessionSettings),
      });
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function persistSettings() {
    try {
      const data = await apiRequest("/api/settings/persist", {
        method: "POST",
        body: JSON.stringify(runtimePayload()),
      });
      applySettings(data.settings, true, data.persisted_path);
      await styleCoordinator.refreshActiveMarktransStyle(true);
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function clearPersistedSettings() {
    try {
      const data = await apiRequest("/api/settings/clear", {
        method: "POST",
        body: JSON.stringify({}),
      });
      state.preferredSettingsStyleId = 0;
      if (!state.publishStyleDirty) {
        state.preferredPublishStyleId = 0;
      }
      await styleCoordinator.refreshActiveMarktransStyle(true);
      elements.persistBadge.textContent = "未检测到本地持久化配置";
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  function bindEvents() {
    document.getElementById("saveSessionSettingsBtn").addEventListener("click", saveRuntimeSessionSettings);
    document.getElementById("reloadSettingsBtn").addEventListener("click", loadPersistedSettings);
    document.getElementById("persistSettingsBtn").addEventListener("click", persistSettings);
    document.getElementById("clearSettingsBtn").addEventListener("click", clearPersistedSettings);
  }

  return {
    readRuntimeFormState,
    runtimePayload,
    saveRuntimeSessionSettings,
    loadPersistedSettings,
    bindEvents,
  };
}
