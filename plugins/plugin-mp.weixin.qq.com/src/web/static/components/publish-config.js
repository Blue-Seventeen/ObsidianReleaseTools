export function createPublishConfigComponent({ elements, runtimePayload, resolvePublishStyleId, parseJsonMaybe }) {
  return {
    buildPayload() {
      const runtime = runtimePayload();
      const articleAttachmentDirectoryPath = document.getElementById("articleAttachmentDirectoryPath").value.trim();

      return {
        ...runtime,
        article_path: document.getElementById("articlePath").value.trim(),
        title: document.getElementById("articleTitle").value.trim(),
        digest: document.getElementById("articleDigest").value.trim() || runtime.digest,
        thumb_image: document.getElementById("articleThumbImage").value.trim() || runtime.thumb_image,
        article_markdown: document.getElementById("articleMarkdown").value,
        article_html: document.getElementById("articleHtml").value,
        article_ast: parseJsonMaybe(document.getElementById("articleAst").value),
        attachment_directory_path: articleAttachmentDirectoryPath || runtime.attachment_directory_path,
        marktrans_style_id: resolvePublishStyleId(),
      };
    },

    applyLoadedMarkdown(data) {
      document.getElementById("articleMarkdown").value = data.result.article_markdown || "";
      document.getElementById("articleAttachmentDirectoryPath").value =
        document.getElementById("articleAttachmentDirectoryPath").value.trim() || data.result.attachment_directory_path || "";
      document.getElementById("articleAst").value = "";
      document.getElementById("articleHtml").value = "";
    },

    applyPreviewResult(result) {
      document.getElementById("articleAst").value = JSON.stringify(result.ast || [], null, 2);
      document.getElementById("articleHtml").value = result.html || "";
    },
  };
}
