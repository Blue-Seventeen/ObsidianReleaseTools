import { createResultPanel } from "../components/result-panel.js";

export function createArticlePanel({ elements, apiRequest }) {
  const recordsPanel = createResultPanel(elements.articleRecordsResult);
  const draftsPanel = createResultPanel(elements.draftRecordsResult);
  const assetsPanel = createResultPanel(elements.assetRecordsResult);

  async function refreshArticles() {
    try {
      const data = await apiRequest("/api/articles", { method: "GET" });
      recordsPanel.set(data);
    } catch (error) {
      recordsPanel.set(error.message);
    }
  }

  async function refreshDrafts() {
    try {
      const data = await apiRequest("/api/drafts", { method: "GET" });
      draftsPanel.set(data);
    } catch (error) {
      draftsPanel.set(error.message);
    }
  }

  async function refreshAssets() {
    try {
      const data = await apiRequest("/api/assets", { method: "GET" });
      assetsPanel.set(data);
    } catch (error) {
      assetsPanel.set(error.message);
    }
  }

  function bindEvents() {
    document.getElementById("refreshArticlesBtn").addEventListener("click", refreshArticles);
    document.getElementById("refreshDraftsBtn").addEventListener("click", refreshDrafts);
    document.getElementById("refreshAssetsBtn").addEventListener("click", refreshAssets);
  }

  return {
    bindEvents,
  };
}
