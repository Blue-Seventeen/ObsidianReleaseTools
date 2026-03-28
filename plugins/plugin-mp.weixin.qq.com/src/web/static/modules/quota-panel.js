import { createResultPanel } from "../components/result-panel.js";
import { splitLines } from "../core/utils.js";

export function createQuotaPanel({ elements, apiRequest, saveRuntimeSessionSettings, runtimePayload }) {
  const resultPanel = createResultPanel(elements.quotaResult);

  async function queryQuota() {
    try {
      saveRuntimeSessionSettings();
      const payload = {
        ...runtimePayload(),
        cgi_paths: splitLines(document.getElementById("cgiPaths").value),
        from_md: document.getElementById("quotaMarkdownPath").value.trim(),
      };
      const data = await apiRequest("/api/metrics/quota", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  function bindEvents() {
    document.getElementById("quotaQueryBtn").addEventListener("click", queryQuota);
  }

  return {
    bindEvents,
  };
}
