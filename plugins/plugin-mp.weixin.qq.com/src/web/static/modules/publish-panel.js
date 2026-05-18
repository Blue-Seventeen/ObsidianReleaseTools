import { createPublishConfigComponent } from "../components/publish-config.js";
import { createResultPanel, withButtonFeedback } from "../components/result-panel.js";

export function createPublishPanel({
  elements,
  apiRequest,
  saveRuntimeSessionSettings,
  runtimePayload,
  resolvePublishStyleId,
  refreshActiveMarktransStyle,
  parseJsonMaybe,
}) {
  const resultPanel = createResultPanel(elements.publishResult);
  const publishConfig = createPublishConfigComponent({
    elements,
    runtimePayload,
    resolvePublishStyleId,
    parseJsonMaybe,
  });

  async function loadMarkdownByPath() {
    try {
      const articlePath = document.getElementById("articlePath").value.trim();
      if (!articlePath) {
        throw new Error("请先填写文章路径");
      }
      saveRuntimeSessionSettings();
      const data = await apiRequest("/api/markdown/load", {
        method: "POST",
        body: JSON.stringify({ article_path: articlePath }),
      });
      publishConfig.applyLoadedMarkdown(data);
      resultPanel.set(data);
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function previewTransform() {
    try {
      const markdownValue = document.getElementById("articleMarkdown").value.trim();
      if (!markdownValue) {
        throw new Error("Markdown 内容为空，请先填写 Markdown 或点击“按路径读取”。");
      }

      saveRuntimeSessionSettings();
      const payload = publishConfig.buildPayload();
      payload.article_html = "";
      payload.article_ast = null;
      const data = await apiRequest("/api/markdown/transform", {
        method: "POST",
        body: JSON.stringify(payload),
      });

      publishConfig.applyPreviewResult(data.result);
      await refreshActiveMarktransStyle();
      resultPanel.set({
        ok: true,
        message: "已完成 Markdown -> AST -> HTML 预览转换",
        marktrans_style_id: payload.marktrans_style_id,
        active_marktrans_style: data.result.active_marktrans_style || {},
      });
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function publishDraft() {
    try {
      saveRuntimeSessionSettings();
      const payload = publishConfig.buildPayload();
      const data = await apiRequest("/api/publish/draft", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      await refreshActiveMarktransStyle();
      resultPanel.set({
        ...data,
        selected_marktrans_style_id: payload.marktrans_style_id,
      });
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  async function publishOneClick() {
    try {
      saveRuntimeSessionSettings();
      const payload = publishConfig.buildPayload();
      const data = await apiRequest("/api/publish/one-click", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      await refreshActiveMarktransStyle();
      resultPanel.set({
        ...data,
        selected_marktrans_style_id: payload.marktrans_style_id,
      });
    } catch (error) {
      resultPanel.set(error.message);
    }
  }

  function bindEvents() {
    document.getElementById("loadMarkdownByPathBtn")?.addEventListener("click", (event) => withButtonFeedback(event.currentTarget, "读取中...", loadMarkdownByPath));
    document.getElementById("previewTransformBtn")?.addEventListener("click", (event) => withButtonFeedback(event.currentTarget, "转换中...", previewTransform));
    document.getElementById("publishDraftBtn")?.addEventListener("click", (event) => withButtonFeedback(event.currentTarget, "保存中...", publishDraft));
    document.getElementById("publishOneClickBtn")?.addEventListener("click", (event) => withButtonFeedback(event.currentTarget, "发布中...", publishOneClick));
  }

  return {
    bindEvents,
    resultPanel,
  };
}
