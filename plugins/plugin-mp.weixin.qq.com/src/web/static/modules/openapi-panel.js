import { createResultPanel } from "../components/result-panel.js";
import { escapeHtml, splitLines } from "../core/utils.js";

function renderCatalogRow(item) {
  return `
    <article class="catalog-row">
      <div class="catalog-meta">
        <strong>${escapeHtml(item.name || "未命名接口")}</strong>
        <span>${escapeHtml(item.category || "uncategorized")}</span>
        <span>${escapeHtml(item.cgi_path || "")}</span>
      </div>
      <div class="catalog-meta">
        <span>Method: ${escapeHtml(item.method || "GET")}</span>
        <a class="catalog-link" href="${escapeHtml(item.doc_url || "#")}" target="_blank" rel="noreferrer">接口文档</a>
      </div>
      <div class="panel-actions">
        <button type="button" class="ghost-action" data-openapi-call="${escapeHtml(item.cgi_path || "")}">调用接口</button>
      </div>
    </article>
  `;
}

export function createOpenApiPanel({ elements, apiRequest, saveRuntimeSessionSettings, runtimePayload }) {
  const resultPanel = createResultPanel(elements.quotaResult);
  let catalogItems = [];

  function filterCatalog(keyword) {
    const normalized = String(keyword || "").trim().toLowerCase();
    if (!normalized) {
      return catalogItems;
    }
    return catalogItems.filter((item) => {
      const target = `${item.name || ""} ${item.category || ""} ${item.cgi_path || ""}`.toLowerCase();
      return target.includes(normalized);
    });
  }

  function renderCatalog(items) {
    if (!items.length) {
      elements.openApiCatalog.innerHTML = '<div class="catalog-row"><div class="catalog-meta"><strong>暂无接口</strong><span>当前没有可显示的接口记录。</span></div></div>';
      return;
    }
    elements.openApiCatalog.innerHTML = items.map(renderCatalogRow).join("");
    elements.openApiCatalog.querySelectorAll("[data-openapi-call]").forEach((button) => {
      button.addEventListener("click", () => {
        const cgiPath = button.getAttribute("data-openapi-call") || "";
        callOpenApi(cgiPath);
      });
    });
  }

  async function refreshCatalog() {
    try {
      const data = await apiRequest("/api/openapi/catalog", { method: "GET" });
      catalogItems = Array.isArray(data.result) ? data.result : [];
      renderCatalog(filterCatalog(elements.catalogSearch.value));
      resultPanel.set({
        ok: true,
        message: "接口列表已刷新",
        count: catalogItems.length,
      });
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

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

  async function resetQuota() {
    try {
      saveRuntimeSessionSettings();
      const payload = {
        ...runtimePayload(),
        cgi_paths: splitLines(document.getElementById("cgiPaths").value),
      };
      const data = await apiRequest("/api/openapi/quota/reset", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function callOpenApi(cgiPath) {
    try {
      saveRuntimeSessionSettings();
      const payload = {
        ...runtimePayload(),
        cgi_path: cgiPath,
      };
      const data = await apiRequest("/api/openapi/call", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  function bindEvents() {
    document.getElementById("refreshCatalogBtn").addEventListener("click", refreshCatalog);
    document.getElementById("quotaQueryBtn").addEventListener("click", queryQuota);
    document.getElementById("quotaResetBtn").addEventListener("click", resetQuota);
    document.getElementById("catalogSearch").addEventListener("input", () => {
      renderCatalog(filterCatalog(elements.catalogSearch.value));
    });
  }

  return {
    bindEvents,
    refreshCatalog,
  };
}
